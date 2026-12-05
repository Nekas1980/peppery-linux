# Testar o Peppery Linux (guia para colegas)

Obrigado por ajudares a testar o Peppery. É um projeto pessoal de
laboratório, para a formação CET de nível 5 em Cibersegurança, e qualquer
feedback ajuda.

## O que está pronto para testar agora

| PR | O que é | Como testar |
| --- | --- | --- |
| [#1 — Kernel Peppery](https://github.com/Nekas1980/peppery-linux/pull/1) | Kernel próprio (kernel.org 6.18 LTS), em vez do kernel Ubuntu | Ver `docs/KERNEL.md`. Se tiveres uma VM Ubuntu/Debian disponível, `make kernel-config` confirma a configuração em minutos sem precisar de compilar tudo. |
| [#2 — Red/Blue/Purple + SOC Stack](https://github.com/Nekas1980/peppery-linux/pull/2) | Perfis de segurança reorganizados + central de logs Elastic | Ver `docs/SECURITY_LAB.md` e `docs/SOC_STACK.md`. `bash scripts/peppery-profile.sh show red` (ou `blue`) lista os pacotes sem instalar nada. |

## Preparar uma máquina de teste (5 minutos)

```bash
git clone https://github.com/Nekas1980/peppery-linux.git
cd peppery-linux
git fetch origin

# Testar o PR do kernel:
git checkout feat/kernel-peppery

# OU testar o PR dos perfis:
git checkout feat/purple-team-soc-stack

bash scripts/check.sh
```

`scripts/check.sh` não precisa de root e não instala nada — só valida a
estrutura do repositório, o YAML da imagem e os scripts (ShellCheck).

## Testar sem instalar nada no teu sistema

```bash
bash scripts/peppery-profile.sh list
bash scripts/peppery-profile.sh show red
bash scripts/peppery-profile.sh show blue
bash scripts/peppery-profile.sh show forensics
```

## Testar a sério, numa VM descartável

Usa sempre uma VM (VirtualBox, VMware, Proxmox/KVM), nunca o teu sistema
principal — isto ainda está em desenvolvimento (`0.1.0-dev`).

```bash
sudo bash scripts/bootstrap-host.sh
sudo bash scripts/peppery-profile.sh install dev red blue purple forensics
```

Para construir e arrancar a própria imagem (mais demorado, precisa de
`make kernel` primeiro — ver `docs/KERNEL.md`):

```bash
make kernel   # ~20-40 min
make build    # gera build/out/*.img
```

O GitHub Actions já faz isto automaticamente em cada PR — podes ver o
resultado (incluindo um screenshot do arranque) em **Actions** →
*Build Peppery Linux Image* → artefactos, sem precisares de compilar nada
localmente.

## Dar feedback

- Encontraste um erro ou um pacote que falha? Abre uma *Issue* no
  repositório ou comenta diretamente no PR relevante.
- Achas que falta alguma ferramenta num perfil, ou que algo não devia lá
  estar? Comenta no PR #2 — ainda está aberto.
- Lembra-te: ferramentas de red team são só para VMs próprias ou alvos
  com autorização explícita (ver `docs/SECURITY_LAB.md`).
