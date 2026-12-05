#!/usr/bin/env bash
# Instala Elasticsearch + Kibana + Logstash a partir do repositório
# OFICIAL da Elastic (não existe pacote Ubuntu destes três).
#
# Este script NÃO corre dentro da imagem Peppery. Corre numa VM Proxmox
# dedicada (Ubuntu Server, sem GUI) que serve de "central de logs" para
# todo o laboratório: Windows, Ubuntu dual-boot e as VMs Peppery.
#
# Uso (na VM, como root):
#   sudo bash scripts/provision-elastic-vm.sh
#
# Requisitos recomendados da VM no Proxmox:
#   4 vCPU, 8-16 GB RAM, disco 80-120 GB (thin), rede na vmbr do laboratório.
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Executa como root: sudo bash scripts/provision-elastic-vm.sh"
  exit 1
fi
if ! command -v apt-get >/dev/null 2>&1; then
  echo "Este script foi escrito para Ubuntu/Debian Server."
  exit 1
fi

ELASTIC_MAJOR="8.x"
KEYRING=/usr/share/keyrings/elastic.gpg
LIST=/etc/apt/sources.list.d/elastic-${ELASTIC_MAJOR}.list

echo "[SOC Stack] A importar a chave GPG oficial da Elastic..."
curl -fsSL https://artifacts.elastic.co/GPG-KEY-elasticsearch \
  | gpg --dearmor -o "${KEYRING}"

echo "[SOC Stack] A adicionar o repositório oficial Elastic ${ELASTIC_MAJOR}..."
echo "deb [signed-by=${KEYRING}] https://artifacts.elastic.co/packages/${ELASTIC_MAJOR}/apt stable main" \
  > "${LIST}"

export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y elasticsearch kibana logstash

LAN_IP="$(hostname -I | awk '{print $1}')"

echo "[SOC Stack] A configurar o Elasticsearch para a rede do laboratório..."
sed -i \
  -e "s/^#\?network.host:.*/network.host: ${LAN_IP}/" \
  -e "s/^#\?discovery.type:.*//" \
  /etc/elasticsearch/elasticsearch.yml
if ! grep -q '^discovery.type: single-node' /etc/elasticsearch/elasticsearch.yml; then
  echo "discovery.type: single-node" >> /etc/elasticsearch/elasticsearch.yml
fi

echo "[SOC Stack] A configurar o Kibana para ouvir em todas as interfaces..."
sed -i \
  -e 's/^#\?server.host:.*/server.host: "0.0.0.0"/' \
  /etc/kibana/kibana.yml

echo "[SOC Stack] A iniciar os serviços..."
systemctl daemon-reload
systemctl enable --now elasticsearch
# O Elasticsearch demora uns segundos a aceitar ligações na primeira vez.
for _ in $(seq 1 30); do
  curl -sk "https://${LAN_IP}:9200" >/dev/null 2>&1 && break
  sleep 2
done
systemctl enable --now kibana
systemctl enable --now logstash

echo
echo "[SOC Stack] Instalado. Próximos passos:"
echo "  1. Token de registo do Kibana (válido 30 min):"
echo "       /usr/share/elasticsearch/bin/elasticsearch-create-enrollment-token -s kibana"
echo "  2. Abrir no browser (Windows ou onde for): https://${LAN_IP}:5601"
echo "  3. Palavra-passe do utilizador 'elastic' (se precisares de a repor):"
echo "       /usr/share/elasticsearch/bin/elasticsearch-reset-password -u elastic"
echo "  4. Ligar as fontes de log: ver docs/SOC_STACK.md -> 'Ligar fontes de log'."
