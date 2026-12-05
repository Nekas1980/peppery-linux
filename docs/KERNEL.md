# Kernel Peppery

## Resumo

Até à versão 0.1.0-dev, o Peppery usava o kernel do Ubuntu (`linux-image-generic`).
A partir de agora, usa um **kernel próprio**, compilado a partir do código-fonte
oficial do [kernel.org](https://kernel.org), **sem os patches do Ubuntu**.

| | Antes | Agora |
|---|---|---|
| Origem | Arquivo Ubuntu | kernel.org (vanilla) |
| Versão | a que o Ubuntu escolhe | 6.18 LTS fixada em `kernel/kernel.env` |
| Configuração | a do Ubuntu (milhares de módulos) | `x86_64_defconfig` + fragmentos Peppery |
| Hardening | o do Ubuntu | KSPP, documentado e verificado em cada build |
| Atualizações | `apt upgrade` do Ubuntu | controladas pelo projeto |

O espaço de utilizador (apt, systemd, GNOME) continua a vir do Ubuntu 26.04.
Só o kernel deixa de depender do Ubuntu.

## Porquê a série 6.18 LTS

- É uma versão *longterm* do kernel.org, com correções de segurança previstas até dezembro de 2028.
- Cobre todo o período da formação e o primeiro ano depois dela.
- Atualizar dentro da série (6.18.66 → 6.18.70) é só mudar um número.

## Estrutura

```text
kernel/
├── kernel.env              versão fixada (6.18.66) e sufixo -peppery
├── verify_config.py        confirma que cada opção pedida ficou no .config final
└── config/
    ├── 00-base.config       boot UEFI, initramfs, requisitos do systemd
    ├── 10-virt.config       Proxmox/KVM (VirtIO), VirtualBox, VMware
    ├── 20-desktop.config    gráficos de VM, teclado/rato, som
    ├── 30-forensics.config  NTFS, exFAT, HFS+, LDM, dm-crypt, loop, /proc/kcore
    ├── 40-network-soc.config nftables, AF_PACKET, AF_XDP, auditd, bridges
    ├── 50-containers.config namespaces e cgroups (Docker/Podman/snaps)
    ├── 60-lsm.config        AppArmor, Yama, Landlock, Lockdown, BPF LSM
    └── 90-hardening.config  proteções KSPP e redução de superfície
config/kernel/peppery-install-kernel.sh   instala o kernel dentro da imagem
config/apt/peppery-no-ubuntu-kernel.pref  impede o apt de reinstalar kernels Ubuntu
scripts/build-kernel.sh                   descarrega, verifica, configura e compila
```

## Como funciona o build

1. **Download e verificação:** descarrega `linux-6.18.66.tar.xz` e a assinatura `.tar.sign`
   do kernel.org. Obtém por WKD as chaves PGP de Linus Torvalds e de Greg Kroah-Hartman,
   num chaveiro isolado, e verifica a assinatura. Se a assinatura for inválida, o build para.
2. **Configuração:** parte de `x86_64_defconfig` e `kvm_guest.config`, que são configurações
   neutras do próprio kernel, e junta os fragmentos Peppery com `merge_config.sh`.
3. **Verificação da configuração:** o Kconfig ignora sem avisar as opções cujas dependências
   faltam. O `verify_config.py` compara as 236 opções pedidas com o `.config` final e falha
   se alguma divergir. Assim, nenhuma proteção desaparece sem darmos por isso.
4. **Compilação:** `make bindeb-pkg` gera `linux-image-6.18.66-peppery` e
   `linux-headers-6.18.66-peppery`. O build é reprodutível: utilizador, máquina e data
   são fixos.
5. **Imagem:** a definição `ubuntu-image` já não tem `kernel:`. O script
   `peppery-install-kernel` instala os `.deb` no chroot, gera o initramfs, remove qualquer
   kernel Ubuntu que tenha entrado por dependência e regista `PEPPERY_KERNEL=` em
   `/etc/peppery-release`.

## Comandos

```bash
sudo bash scripts/bootstrap-host.sh   # instala as dependências (uma vez)
make kernel-config                    # só gera e verifica a configuração (~1 min)
make kernel                           # compila o kernel (20-60 min)
make build                            # constrói a imagem com o kernel Peppery
make kernel-clean                     # apaga build/kernel
```

Os pacotes ficam em `build/kernel/out/`.

Para usar uma árvore de código já descarregada, sem a verificação PGP:

```bash
PEPPERY_KERNEL_SRC=~/linux-6.18.66 make kernel
```

## Decisões de segurança (para o relatório)

| Decisão | Motivo |
|---|---|
| Só `iptables-nft`, sem tabelas legadas | O Ubuntu 26.04, o ufw e o Docker usam nftables. Menos código no kernel. |
| SELinux desligado, AppArmor por omissão | O snapd e os perfis do Ubuntu dependem do AppArmor. |
| Lockdown compilado, mas desligado | Ativa-se com `lockdown=integrity` sem recompilar. Ligado por omissão, impediria módulos como o LiME. |
| `/proc/kcore` mantido | É necessário para aquisição de memória (forense). Só o root lhe acede. |
| `kexec` e hibernação desligados | O kexec permite carregar outro kernel. A hibernação contorna o lockdown. |
| Módulos assinados (SHA-512) | A chave é gerada em cada build e nunca vai para o Git. |
| `dmesg` restrito, `/dev/mem` restrito, vsyscall desligado | São recomendações do KSPP. |
| Sem drivers de GPU física (i915, amdgpu) | Primeiro VM, depois hardware (regra do projeto). Reduz o tempo de build. |

## Proxmox: configuração da VM

- **BIOS:** OVMF (UEFI). Ao criar o disco EFI, **desmarcar "Pre-Enroll keys"**.
  O kernel Peppery não está assinado pela Canonical, por isso **o Secure Boot tem de estar
  desligado**. A assinatura própria com MOK fica no roadmap.
- **Disco:** VirtIO SCSI ou VirtIO Block.
- **Rede:** VirtIO.
- **Ecrã:** Default (std), VirtIO-GPU ou SPICE (qxl). Os três são suportados.
- **Consola série:** opcional. Ajuda a ver o arranque com `qm terminal <vmid>`.

Para confirmar dentro da VM:

```bash
uname -r                          # 6.18.66-peppery
cat /etc/peppery-release
zcat /proc/config.gz | grep -E 'CONFIG_(SECURITY_APPARMOR|INIT_ON_ALLOC_DEFAULT_ON)='
cat /sys/kernel/security/lsm
```

## Atualizar o kernel

1. Alterar `PEPPERY_KERNEL_VERSION` em `kernel/kernel.env` (por exemplo, para 6.18.70).
2. Executar `make kernel-config`. Se o `verify_config.py` acusar divergências, corrigir os fragmentos.
3. Executar `make kernel && make build` e testar numa VM.
4. Fazer commit. O CI recompila, porque a chave da cache muda.

## Limitações conhecidas

- Secure Boot: requer assinatura própria (MOK) ou desligar o Secure Boot.
- Hardware físico: faltam drivers de GPU e Wi-Fi e o `linux-firmware`.
- O instalador e a ISO Live ainda não existem (Fase 8 do roadmap).
