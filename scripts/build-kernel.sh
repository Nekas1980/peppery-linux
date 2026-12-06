#!/usr/bin/env bash
# Compila o kernel Peppery a partir do código-fonte oficial do kernel.org
# (vanilla, sem patches Ubuntu) e gera pacotes .deb instaláveis.
#
# Uso:
#   bash scripts/build-kernel.sh [fetch|config|build|all]
#
# Variáveis opcionais:
#   PEPPERY_KERNEL_SRC=/caminho  usar uma árvore de código já existente
#                                (salta o download e a verificação PGP)
#   JOBS=N                       número de compilações em paralelo
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

# shellcheck source=SCRIPTDIR/../kernel/kernel.env
source kernel/kernel.env

KVER="${PEPPERY_KERNEL_VERSION}"
KMAJOR="${KVER%%.*}"
WORK_DIR="${ROOT_DIR}/build/kernel"
OBJ_DIR="${WORK_DIR}/obj"
OUT_DIR="${WORK_DIR}/out"
SRC_DIR="${PEPPERY_KERNEL_SRC:-${WORK_DIR}/linux-${KVER}}"
JOBS="${JOBS:-$(nproc)}"
CDN="https://cdn.kernel.org/pub/linux/kernel/v${KMAJOR}.x"
FRAGMENTS=(kernel/config/*.config)

log() { printf '[Peppery kernel] %s\n' "$*"; }

fetch() {
  if [[ -n "${PEPPERY_KERNEL_SRC:-}" ]]; then
    log "A usar código existente em ${SRC_DIR} (sem verificação PGP)."
    test -f "${SRC_DIR}/Makefile"
    return
  fi
  if [[ -f "${SRC_DIR}/Makefile" ]]; then
    log "Código ${KVER} já extraído em ${SRC_DIR}."
    return
  fi

  mkdir -p "${WORK_DIR}"
  local tarball="${WORK_DIR}/linux-${KVER}.tar.xz"
  local signature="${WORK_DIR}/linux-${KVER}.tar.sign"

  log "A descarregar Linux ${KVER} de ${CDN}"
  curl -fL --retry 3 -o "${tarball}" "${CDN}/linux-${KVER}.tar.xz"
  curl -fL --retry 3 -o "${signature}" "${CDN}/linux-${KVER}.tar.sign"

  # Chaveiro isolado: só confia nas chaves dos mantenedores oficiais,
  # obtidas por WKD a partir de kernel.org (método documentado pelo kernel.org).
  local gnupg_home
  gnupg_home="$(mktemp -d)"
  chmod 700 "${gnupg_home}"
  log "A obter chaves PGP de Linus Torvalds e Greg Kroah-Hartman (WKD)"
  GNUPGHOME="${gnupg_home}" gpg --batch --quiet \
    --auto-key-locate clear,nodefault,wkd \
    --locate-keys torvalds@kernel.org gregkh@kernel.org

  log "A verificar a assinatura PGP do código-fonte"
  if ! xz -cd "${tarball}" \
      | GNUPGHOME="${gnupg_home}" gpg --batch --status-fd 1 --verify "${signature}" - \
      | grep -q '^\[GNUPG:\] VALIDSIG'; then
    rm -rf "${gnupg_home}"
    log "ERRO: assinatura inválida. O ficheiro foi apagado."
    rm -f "${tarball}"
    exit 1
  fi
  rm -rf "${gnupg_home}"
  log "Assinatura válida."

  tar -C "${WORK_DIR}" -xf "${tarball}"
  sha256sum "${tarball}" > "${WORK_DIR}/source.sha256"
}

configure() {
  mkdir -p "${OBJ_DIR}"
  log "Base: x86_64_defconfig + kvm_guest.config (sem configuração Ubuntu)"
  make -C "${SRC_DIR}" O="${OBJ_DIR}" -s x86_64_defconfig
  make -C "${SRC_DIR}" O="${OBJ_DIR}" -s kvm_guest.config

  log "A aplicar fragmentos Peppery: ${FRAGMENTS[*]}"
  "${SRC_DIR}/scripts/kconfig/merge_config.sh" -m -O "${OBJ_DIR}" \
    "${OBJ_DIR}/.config" "${FRAGMENTS[@]}" >"${WORK_DIR}/merge_config.log"
  make -C "${SRC_DIR}" O="${OBJ_DIR}" -s olddefconfig

  python3 kernel/verify_config.py "${OBJ_DIR}/.config" "${FRAGMENTS[@]}"
  mkdir -p "${OUT_DIR}"
  cp "${OBJ_DIR}/.config" "${OUT_DIR}/config-${KVER}${PEPPERY_KERNEL_LOCALVERSION}"
}

build() {
  test -f "${OBJ_DIR}/.config" || configure

  # Build reprodutível: utilizador, máquina e data fixos.
  export KBUILD_BUILD_USER=peppery
  export KBUILD_BUILD_HOST=peppery-build
  KBUILD_BUILD_TIMESTAMP="$(git log -1 --format=%cd --date=rfc2822 2>/dev/null || date -R)"
  export KBUILD_BUILD_TIMESTAMP

  local pkgver="${KVER}-${PEPPERY_KERNEL_REVISION}peppery"
  log "A compilar Linux ${KVER}${PEPPERY_KERNEL_LOCALVERSION} com ${JOBS} jobs (pode demorar 20-60 min)"
  rm -f "${WORK_DIR}"/*.deb "${WORK_DIR}"/*.buildinfo "${WORK_DIR}"/*.changes
  make -C "${SRC_DIR}" O="${OBJ_DIR}" -j"${JOBS}" \
    LOCALVERSION="${PEPPERY_KERNEL_LOCALVERSION}" \
    KDEB_PKGVERSION="${pkgver}" \
    bindeb-pkg

  # O bindeb-pkg coloca os .deb na pasta acima de O=.
  local image headers
  image="$(find "${WORK_DIR}" -maxdepth 1 -name "linux-image-${KVER}${PEPPERY_KERNEL_LOCALVERSION}_*.deb" ! -name '*-dbg_*' | head -n 1)"
  headers="$(find "${WORK_DIR}" -maxdepth 1 -name "linux-headers-${KVER}${PEPPERY_KERNEL_LOCALVERSION}_*.deb" | head -n 1)"
  test -n "${image}" && test -n "${headers}"

  mkdir -p "${OUT_DIR}"
  # Nomes fixos para a definição da imagem (ubuntu-image copy-file).
  cp "${image}" "${OUT_DIR}/linux-image-peppery.deb"
  cp "${headers}" "${OUT_DIR}/linux-headers-peppery.deb"
  echo "${KVER}${PEPPERY_KERNEL_LOCALVERSION}" > "${OUT_DIR}/KERNEL_RELEASE"
  (cd "${OUT_DIR}" && sha256sum ./*.deb > SHA256SUMS)

  log "Pacotes prontos em ${OUT_DIR}:"
  ls -lh "${OUT_DIR}"
}

case "${1:-all}" in
  fetch) fetch ;;
  config) fetch; configure ;;
  build) fetch; build ;;
  all) fetch; configure; build ;;
  *) echo "Uso: $0 [fetch|config|build|all]"; exit 2 ;;
esac
