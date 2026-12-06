#!/bin/sh
# Corre dentro do chroot da imagem (ubuntu-image: customization.manual.execute).
# Sem isto, o kernel só escreve no ecrã gráfico (VGA), nunca na porta
# série — por isso o teste automático de arranque no CI (e a consola
# série do Proxmox, "qm terminal <vmid>") não mostram nada.
set -e

GRUB_DEFAULT=/etc/default/grub

if ! grep -q '^GRUB_CMDLINE_LINUX=' "${GRUB_DEFAULT}" 2>/dev/null; then
  echo 'GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8 ignore_loglevel"' >> "${GRUB_DEFAULT}"
else
  sed -i 's/^GRUB_CMDLINE_LINUX=.*/GRUB_CMDLINE_LINUX="console=tty0 console=ttyS0,115200n8 ignore_loglevel"/' "${GRUB_DEFAULT}"
fi

# GRUB_CMDLINE_LINUX_DEFAULT (tipicamente "quiet splash") é concatenado
# ANTES de GRUB_CMDLINE_LINUX na linha "linux" final do grub.cfg, por isso
# o "quiet" baixava o console_loglevel e escondia o próprio banner do
# kernel ("Linux version ..."), mesmo com a consola série já ligada.
# "ignore_loglevel" acima garante isso independentemente da ordem, mas
# limpamos também o quiet/splash: esta é uma distro de laboratório SOC,
# não um desktop, por isso o arranque verboso é o comportamento desejado.
if grep -q '^GRUB_CMDLINE_LINUX_DEFAULT=' "${GRUB_DEFAULT}" 2>/dev/null; then
  sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT=.*/GRUB_CMDLINE_LINUX_DEFAULT=""/' "${GRUB_DEFAULT}"
else
  echo 'GRUB_CMDLINE_LINUX_DEFAULT=""' >> "${GRUB_DEFAULT}"
fi

if ! grep -q '^GRUB_TERMINAL=' "${GRUB_DEFAULT}" 2>/dev/null; then
  echo 'GRUB_TERMINAL="console serial"' >> "${GRUB_DEFAULT}"
else
  sed -i 's/^GRUB_TERMINAL=.*/GRUB_TERMINAL="console serial"/' "${GRUB_DEFAULT}"
fi

if ! grep -q '^GRUB_SERIAL_COMMAND=' "${GRUB_DEFAULT}" 2>/dev/null; then
  echo 'GRUB_SERIAL_COMMAND="serial --speed=115200 --unit=0 --word=8 --parity=no --stop=1"' >> "${GRUB_DEFAULT}"
fi

# update-grub precisa de /proc e /boot/efi montados; o ubuntu-image já
# trata disto no passo de bootloader. Aqui só atualizamos o ficheiro de
# configuração; o grub.cfg final é gerado depois, pelo próprio processo
# de build (ver bootloader_helper no ubuntu-image).
echo "[Peppery] Consola série ativada em ${GRUB_DEFAULT}."
