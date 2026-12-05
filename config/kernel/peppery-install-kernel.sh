#!/usr/bin/env bash
# Corre DENTRO do chroot da imagem (ubuntu-image: customization.manual.execute).
# Instala o kernel Peppery e garante que nenhum kernel Ubuntu fica instalado.
set -euo pipefail

PKG_DIR=/tmp/peppery-kernel
export DEBIAN_FRONTEND=noninteractive

# O ubuntu-image corre este script com um `chroot` simples, sem /proc, /sys
# nem /dev montados. O dpkg e o update-initramfs precisam deles.
mounted=()
mount_if_missing() {
  local fstype="$1" target="$2"
  if ! mountpoint -q "${target}"; then
    mkdir -p "${target}"
    mount -t "${fstype}" "${fstype}" "${target}"
    mounted=("${target}" "${mounted[@]}")
  fi
}
cleanup() {
  for target in "${mounted[@]}"; do
    umount -l "${target}" || true
  done
}
trap cleanup EXIT
mount_if_missing proc /proc
mount_if_missing sysfs /sys
mount_if_missing devtmpfs /dev

echo "[Peppery] A instalar o kernel Peppery"
dpkg -i "${PKG_DIR}/linux-image-peppery.deb" "${PKG_DIR}/linux-headers-peppery.deb"

KREL="$(dpkg-deb -f "${PKG_DIR}/linux-image-peppery.deb" Package | sed 's/^linux-image-//')"
echo "[Peppery] Kernel instalado: ${KREL}"

# O initramfs é gerado pelo hook do pacote; se o chroot o impediu, gera agora.
if [[ ! -e "/boot/initrd.img-${KREL}" ]]; then
  update-initramfs -c -k "${KREL}"
fi

# Remover qualquer kernel Ubuntu que tenha entrado por dependência.
mapfile -t ubuntu_kernels < <(
  dpkg-query -W -f='${Package} ${Status}\n' 'linux-image-*' 'linux-modules-*' \
      'linux-generic*' 'linux-headers-generic*' 'linux-signed-*' 2>/dev/null \
    | awk '$NF == "installed" {print $1}' \
    | grep -v -- '-peppery$' || true
)
if [[ "${#ubuntu_kernels[@]}" -gt 0 ]]; then
  echo "[Peppery] A remover kernels Ubuntu: ${ubuntu_kernels[*]}"
  apt-get purge -y "${ubuntu_kernels[@]}"
fi

# Registar a versão do kernel na identidade do sistema.
if ! grep -q '^PEPPERY_KERNEL=' /etc/peppery-release 2>/dev/null; then
  echo "PEPPERY_KERNEL=${KREL}" >> /etc/peppery-release
fi

if command -v update-grub >/dev/null 2>&1 && [[ -e /boot/grub/grub.cfg ]]; then
  update-grub
fi

rm -rf "${PKG_DIR}"
echo "[Peppery] Kernel Peppery pronto."
