#!/usr/bin/env bash
# Instala o ecrã de boas-vindas Peppery como MOTD do sistema: aparece uma
# vez por login (consola ou SSH), para todos os utilizadores.
#
# Uso: sudo bash scripts/install-peppery-motd.sh
set -euo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "Executa como root: sudo bash scripts/install-peppery-motd.sh" >&2
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SRC="${ROOT_DIR}/apps/peppery-welcome"
DEST=/usr/local/share/peppery/welcome

mkdir -p "${DEST}"
install -m 0644 "${SRC}/peppery_motd.py" "${DEST}/peppery_motd.py"
install -m 0644 "${SRC}/system_info.py" "${DEST}/system_info.py"

cat > /etc/update-motd.d/10-peppery <<EOF
#!/bin/sh
exec /usr/bin/python3 ${DEST}/peppery_motd.py
EOF
chmod 0755 /etc/update-motd.d/10-peppery

echo "[Peppery] MOTD instalado. Aparece no próximo login (consola ou SSH)."
echo "Testar já, sem precisar de reiniciar sessão:"
echo "  /etc/update-motd.d/10-peppery"
echo
echo "Peças do MOTD padrão do Ubuntu (news, ESM, etc.) continuam a aparecer"
echo "por baixo. Para as desligar: sudo chmod -x /etc/update-motd.d/NN-nome"
