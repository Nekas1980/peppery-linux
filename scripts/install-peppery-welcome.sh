#!/usr/bin/env bash
set -euo pipefail

if [[ "$EUID" -eq 0 ]]; then
  echo 'Executa este instalador como utilizador normal, sem sudo.' >&2
  exit 1
fi

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_dir="${repo_root}/apps/peppery-welcome"
target="${HOME}/.local/share/peppery/welcome"
applications="${HOME}/.local/share/applications"

if ! /usr/bin/python3 -c 'import gi; gi.require_version("Gtk","4.0"); from gi.repository import Gtk' 2>/dev/null; then
  echo 'Falta GTK 4/PyGObject: sudo apt install python3-gi gir1.2-gtk-4.0' >&2
  exit 1
fi

mkdir -p "${target}/assets" "${applications}"
install -m 0644 "${source_dir}/peppery_welcome.py" "${target}/peppery_welcome.py"
install -m 0644 "${source_dir}/system_info.py" "${target}/system_info.py"
install -m 0644 "${source_dir}/style.css" "${target}/style.css"
install -m 0644 "${source_dir}/assets/peppery-mascot.png" "${target}/assets/peppery-mascot.png"

# O caminho sob HOME é expandido na instalação; aspas protegem espaços.
cat > "${applications}/peppery-welcome.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Peppery Welcome
Comment=Painel Peppery Linux para PC
Exec=/usr/bin/python3 "${target}/peppery_welcome.py"
Icon=utilities-terminal
Terminal=false
Categories=System;Utility;
StartupNotify=true
EOF
chmod 0644 "${applications}/peppery-welcome.desktop"

echo 'Peppery Welcome instalado apenas para este utilizador.'
echo 'Abre pelo menu de aplicações: Peppery Welcome'
echo "Ou executa: /usr/bin/python3 '${target}/peppery_welcome.py'"
