# Peppery Security Lab — Red, Blue e Purple no mesmo sistema

## Objetivo

O Peppery é uma única workstation técnica com três vertentes de segurança
que normalmente vivem em máquinas separadas — e com um ambiente de
programação completo, tudo ao mesmo tempo:

- **Red Team** (`profiles/red.list`): reconhecimento, testes de aplicações
  web, ataques de senha, pós-exploração.
- **Blue Team** (`profiles/blue.list`): captura e análise de rede, IDS,
  logs, auditoria, hardening, deteção de intrusão em host.
- **Purple Team** (`profiles/purple.list`): a camada que liga as duas
  anteriores — correr um ataque com as ferramentas red e confirmar, no
  lado blue, se foi detetado.
- **Dev** (`profiles/dev.list`): Python, Node, Go, Rust, Java, Docker — para
  programar as próprias ferramentas e scripts de automação do laboratório.

Instalar os quatro no mesmo sistema não é um compromisso: é o ponto do
Peppery. Um analista purple precisa de ver o ataque e a deteção no mesmo
sítio, e precisa de poder programar as suas próprias ferramentas sem mudar
de máquina.

## Instalar

```bash
sudo bash scripts/peppery-profile.sh install dev red blue purple
```

Ou individualmente, consultando primeiro o que cada um instala:

```bash
bash scripts/peppery-profile.sh show red
bash scripts/peppery-profile.sh show blue
```

## Fluxo de trabalho Purple Team

1. **Preparar o alvo.** Nunca um sistema de terceiros sem autorização
   explícita — ver "Regra de utilização" abaixo. Para praticar sozinho,
   usa outra VM no mesmo Proxmox (por exemplo, uma VM "alvo" vulnerável
   de propósito, como Metasploitable ou DVWA).
2. **Atacar (red).** Por exemplo: `nmap -sV <ip-alvo>`, depois
   `hydra`/`sqlmap`/`gobuster` conforme o que o nmap encontrar.
3. **Observar (blue).** No mesmo sistema, em paralelo (`tmux` é instalado
   pelo perfil `purple` exatamente para isto):
   - `sudo tcpdump -i any -w captura.pcap` ou o Wireshark, a ver o tráfego
     do ataque ao vivo;
   - `sudo tail -f /var/log/suricata/eve.json | jq` para ver os alertas;
   - se o alvo também correr `auditd`, ver `ausearch` do lado do alvo.
4. **Centralizar (purple → SOC Stack).** Para um laboratório a sério, os
   logs de todas as VMs (incluindo o Peppery) vão para uma central comum
   em Elasticsearch/Kibana, não ficam espalhados por cada máquina. Ver
   `docs/SOC_STACK.md`.
5. **Documentar o gap.** O objetivo do purple não é "ganhar"; é perceber
   que regra do Suricata, que alerta do auditd ou que dashboard do Kibana
   faltava para apanhar aquele ataque específico — e corrigir.

## Relação com o kernel e com o Ubuntu

O Peppery usa espaço de utilizador Ubuntu 26.04 e kernel próprio
(kernel.org 6.18 LTS, sem patches Ubuntu — ver `docs/KERNEL.md`). Os
perfis red/blue/purple instalam-se por cima de qualquer um dos dois; não
dependem de detalhes do kernel.

## Ferramentas de fonte oficial (fora da imagem base)

Algumas ferramentas conhecidas não têm pacote no repositório Ubuntu.
Seguindo a política do projeto (`profiles/README.md`), instalam-se a
partir da fonte oficial do próprio projeto, não dos repositórios Kali:

| Ferramenta | Vertente | Fonte oficial |
| --- | --- | --- |
| Metasploit Framework | Red | `curl https://raw.githubusercontent.com/rapid7/metasploit-omnibus/master/config/templates/metasploit-framework-wrappers/msfupdate.erb > msfinstall && chmod +x msfinstall && sudo ./msfinstall` (script oficial documentado em docs.metasploit.com) |
| SecLists | Red | `git clone --depth 1 https://github.com/danielmiessler/SecLists.git /opt/peppery/SecLists` |
| exploitdb / searchsploit | Red | `git clone https://gitlab.com/exploit-database/exploitdb.git /opt/peppery/exploitdb` e criar o link `searchsploit` conforme o `INSTALL.md` do próprio projeto |
| BloodHound CE | Red | `curl -L https://ghst.ly/getbhce -o docker-compose.yml && docker compose up -d` (quickstart oficial, usa o perfil `dev` para Docker) |
| Zeek | Blue | repositório oficial OBS `security:zeek` em `download.opensuse.org` (ver `zeek.org/get-zeek`); pode não ter build para uma série Ubuntu muito recente — nesse caso usar o repositório da série LTS anterior ou compilar |
| Wazuh Agent | Blue | repositório apt oficial `packages.wazuh.com`, a apontar para um Wazuh Manager próprio (fora do âmbito deste repositório) |
| Elasticsearch / Kibana / Logstash | Blue/Purple | repositório oficial `artifacts.elastic.co` — ver `scripts/provision-elastic-vm.sh` e `docs/SOC_STACK.md` (correm numa VM Proxmox dedicada, não na imagem Peppery) |

Nenhuma destas entra na imagem base automaticamente: são passos manuais e
documentados, para quem precisar delas.

## Perfis antigos (`pentest`, `soc`)

Antes da reorganização em red/blue/purple, existiam os perfis `pentest` e
`soc`. Ficam no repositório por compatibilidade, mas `red` e `blue` são
mais completos e são os recomendados a partir de agora.

## Wazuh e laboratório de segurança

A integração com Wazuh (manager + dashboard) fica para uma fase posterior,
a correr também como VM dedicada no Proxmox, ao lado da `soc-elastic`.

## Regra de utilização

Ferramentas de red team e pentest destinam-se exclusivamente a formação,
sistemas próprios e ambientes com autorização explícita (outras VMs do
mesmo laboratório, CTFs, ou alvos com autorização escrita). Nunca usar
contra sistemas de terceiros sem autorização.
