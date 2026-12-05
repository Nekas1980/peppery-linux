#!/bin/sh
# Corre dentro do chroot da imagem (ubuntu-image: customization.manual.execute).
# peppery_motd.py e system_info.py já foram colocados em
# /usr/local/share/peppery/welcome por customization.manual.copy-file.
set -e

cat > /etc/update-motd.d/10-peppery <<'EOF'
#!/bin/sh
exec /usr/bin/python3 /usr/local/share/peppery/welcome/peppery_motd.py
EOF
chmod 0755 /etc/update-motd.d/10-peppery

echo "[Peppery] MOTD do terminal instalado."
