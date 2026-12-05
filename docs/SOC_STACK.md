# SOC Stack — Elasticsearch, Kibana e Logstash no Proxmox

## O problema que isto resolve

Até agora o Elastic Stack (Elasticsearch + Kibana + Logstash) estava instalado
na partição Ubuntu de um portátil em dual-boot com Windows. Isso traz três
problemas:

1. **Só existe quando arrancas em Ubuntu.** Se trabalhas em Windows durante as
   aulas (como é o caso), o stack fica desligado e não recebe logs de mais
   nenhuma máquina do laboratório.
2. **Disco limitado e partilhado.** O Elasticsearch cresce depressa (índices
   novos todos os dias). Num portátil em dual-boot, esse espaço compete com
   o Windows, o WSL e tudo o resto.
3. **WSL agrava o problema.** O disco virtual do WSL2 (`ext4.vhdx`) só cresce,
   nunca encolhe sozinho, mesmo depois de apagares ficheiros lá dentro.

## Solução: uma VM dedicada no Proxmox

Em vez de dual-boot + WSL, o Elastic Stack passa a viver numa única VM no
Proxmox, sempre ligada, com o seu próprio disco. Windows, a partição Ubuntu
(se ainda a usares) e as VMs Peppery passam a ser todos **clientes** dessa VM:
mandam logs para lá e abres o Kibana por browser, de qualquer sítio da rede
do laboratório.

```text
                      Proxmox (laboratório)
                 ┌─────────────────────────────┐
                 │  VM: soc-elastic             │
                 │  Elasticsearch + Kibana       │
                 │  + Logstash                   │
                 └───────────────▲───────────────┘
                                 │ rede do laboratório (vmbr)
        ┌────────────────────────┼────────────────────────┐
        │                        │                        │
 Windows (portátil)       Peppery (VM)              Ubuntu dual-boot
 browser -> :5601         Filebeat/auditd            Filebeat (se ainda usado)
 (classes)                 -> Logstash :5044
```

## 1. Criar a VM no Proxmox

- Nome: `soc-elastic`.
- SO: Ubuntu Server 24.04/26.04 **sem** interface gráfica (menos recursos).
- Recursos recomendados: 4 vCPU, 8–16 GB RAM, disco 80–120 GB (thin
  provisioning), rede na mesma vmbr que as outras VMs do laboratório.
- IP fixo (ou reserva DHCP) para o Kibana ter sempre o mesmo endereço.

## 2. Instalar o stack

Dentro da VM, com o Claude Code já ligado a esta pasta do laboratório:

```bash
sudo bash scripts/provision-elastic-vm.sh
```

O script:
- importa a chave GPG oficial da Elastic e adiciona o repositório oficial
  (`artifacts.elastic.co`) — não existe pacote destes três no Ubuntu;
- instala `elasticsearch`, `kibana` e `logstash`;
- configura o Elasticsearch e o Kibana para ouvir na rede do laboratório,
  não só em `localhost`;
- arranca e ativa os três serviços.

No fim, mostra os comandos para gerar o token de registo do Kibana e repor a
palavra-passe do utilizador `elastic`.

## 3. Migrar o que já tens na instalação Ubuntu antiga

### Dashboards e index patterns do Kibana (rápido)

No Kibana antigo: **Stack Management → Saved Objects → Export**. No Kibana
novo: **Saved Objects → Import**. Isto migra dashboards, visualizações e
index patterns sem migrar os dados em si.

### Dados do Elasticsearch (snapshot/restore — método oficial)

Se quiseres levar o histórico de dados (não só os dashboards):

```bash
# No Elasticsearch ANTIGO: criar um repositório de snapshot partilhado
# (uma pasta de rede ou uma pen só para isto) e tirar o snapshot.
# Depois registar o MESMO repositório no Elasticsearch NOVO e fazer restore.
```

Para um laboratório de formação, é normalmente mais simples e mais limpo
começar com índices vazios no `soc-elastic` e deixar o histórico antigo na
máquina Ubuntu antiga só como referência, em vez de arrastar meses de dados
de teste.

## 4. Ligar fontes de log

Cada fonte envia para `soc-elastic` com o **Filebeat** (agente oficial da
Elastic, leve, mesmo repositório que o `provision-elastic-vm.sh` já
adicionou):

```bash
sudo apt-get install -y filebeat
sudo filebeat modules enable system auditd suricata
# Editar /etc/filebeat/filebeat.yml:
#   output.elasticsearch.hosts: ["<ip-do-soc-elastic>:9200"]
sudo filebeat setup
sudo systemctl enable --now filebeat
```

Isto aplica-se às VMs Peppery (perfil `blue`: `auditd`, `suricata`) e, mais
tarde, a um agente Wazuh a apontar para o mesmo Elasticsearch. Consulta
`docs/SECURITY_LAB.md`.

## 5. Desligar o Elastic antigo

Depois de confirmares que o `soc-elastic` recebe logs e o Kibana novo abre
bem, na máquina com o dual-boot:

```bash
sudo systemctl disable --now elasticsearch kibana logstash
sudo apt-get purge -y elasticsearch kibana logstash
sudo rm -rf /var/lib/elasticsearch /var/log/elasticsearch
```

Isto liberta de imediato o espaço que o Elasticsearch ocupava na partição
Ubuntu.

## 6. WSL: lidar com o disco virtual (já que ainda precisas dele)

Mesmo sem o Elastic, o WSL2 continua a crescer e a não encolher sozinho.
No **PowerShell como Administrador**, no Windows:

```powershell
# 1. Ver que distros existem e onde está o disco virtual de cada uma
wsl --list --verbose

# 2. Desligar o WSL antes de compactar (obrigatório)
wsl --shutdown

# 3. Compactar o disco virtual (recupera o espaço de ficheiros já apagados)
diskpart
# dentro do diskpart:
select vdisk file="C:\Users\<o teu utilizador>\AppData\Local\Packages\<pasta-da-distro>\LocalState\ext4.vhdx"
compact vdisk
exit
```

Para não voltar a acontecer, duas práticas:

- **Ativar sparse VHD** (reivindica espaço automaticamente em versões
  recentes do Windows 11):
  ```powershell
  wsl --manage <NomeDaDistro> --set-sparse true
  ```
- **Mudar o WSL para outro disco**, se o `C:` estiver apertado:
  ```powershell
  wsl --shutdown
  wsl --export <NomeDaDistro> D:\wsl-backup\distro.tar
  wsl --unregister <NomeDaDistro>
  wsl --import <NomeDaDistro> D:\WSL\<NomeDaDistro> D:\wsl-backup\distro.tar
  ```

Com o Elastic fora do WSL/dual-boot, o que sobra lá dentro (Docker Desktop,
ferramentas de aulas) é muito mais pequeno e fácil de manter.

## Resultado

- Kibana acessível em `https://<ip-do-soc-elastic>:5601`, a partir do
  Windows, sem precisares de arrancar em Ubuntu nem de WSL.
- Uma única central de logs para todo o laboratório (Peppery incluído),
  consistente com o perfil `blue`/`purple` descrito em `docs/SECURITY_LAB.md`.
- Portátil com mais espaço livre, WSL mais pequeno e sem crescer sem
  controlo.
