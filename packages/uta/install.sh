#!/usr/bin/env bash
# Uta Install Script for Y7 OS (downloads release artifacts instead of bundling binaries in Git)
# Usage: bash install.sh [--prefix /usr/local] [--version 7.0.0]

set -euo pipefail

UTA_VERSION="7.0.0"
PREFIX="/usr/local"
REPO="yahyasaqban-lab/uta"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --prefix)
      PREFIX="$2"
      shift 2
      ;;
    --prefix=*)
      PREFIX="${1#*=}"
      shift
      ;;
    --version)
      UTA_VERSION="$2"
      shift 2
      ;;
    --version=*)
      UTA_VERSION="${1#*=}"
      shift
      ;;
    -h|--help)
      echo "Usage: bash install.sh [--prefix /usr/local] [--version 7.0.0]"
      exit 0
      ;;
    *)
      shift
      ;;
  esac
done

PLATFORM="$(uname -s)"
ARCH="$(uname -m)"
RELEASE_BASE="https://github.com/${REPO}/releases/download/v${UTA_VERSION}"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

echo "Installing Uta v${UTA_VERSION} (${PLATFORM}/${ARCH})..."

download_and_verify() {
  local asset="$1"
  local dest="${TMP_DIR}/${asset}"
  local sums="${TMP_DIR}/SHA256SUMS"

  curl -fsSL "${RELEASE_BASE}/${asset}" -o "$dest"

  if curl -fsSL "${RELEASE_BASE}/SHA256SUMS" -o "$sums" 2>/dev/null; then
    local expected actual
    expected="$(awk -v f="$asset" '$2 == f || $2 == "*"f {print $1}' "$sums" | head -n1)"
    if [[ -n "$expected" ]]; then
      if command -v sha256sum >/dev/null 2>&1; then
        actual="$(sha256sum "$dest" | awk '{print $1}')"
      else
        actual="$(shasum -a 256 "$dest" | awk '{print $1}')"
      fi
      if [[ "$actual" != "$expected" ]]; then
        echo "Checksum verification failed for ${asset}" >&2
        exit 1
      fi
      echo "Verified SHA-256 for ${asset}"
    fi
  fi
}

if [[ "$PLATFORM" == "Linux" ]]; then
  if command -v dpkg >/dev/null 2>&1 && [[ "$ARCH" == "x86_64" ]]; then
    asset="Uta_${UTA_VERSION}_amd64.deb"
    download_and_verify "$asset"
    sudo dpkg -i "${TMP_DIR}/${asset}"
  elif command -v rpm >/dev/null 2>&1 && [[ "$ARCH" == "x86_64" ]]; then
    asset="Uta-${UTA_VERSION}-1.x86_64.rpm"
    download_and_verify "$asset"
    sudo rpm -Uvh "${TMP_DIR}/${asset}"
  else
    download_and_verify "uta"
    install -d "${PREFIX}/bin"
    install -m 0755 "${TMP_DIR}/uta" "${PREFIX}/bin/uta"
  fi
elif [[ "$PLATFORM" == "Darwin" ]]; then
  asset="Uta_${UTA_VERSION}_universal.dmg"
  download_and_verify "$asset"
  MOUNT_DIR="${TMP_DIR}/mount"
  mkdir -p "$MOUNT_DIR"
  hdiutil attach "${TMP_DIR}/${asset}" -mountpoint "$MOUNT_DIR" -nobrowse -quiet
  trap 'hdiutil detach "$MOUNT_DIR" -quiet 2>/dev/null || true; rm -rf "$TMP_DIR"' EXIT
  cp -R "${MOUNT_DIR}/Uta.app" /Applications/
  echo "Installed to /Applications/Uta.app"
else
  echo "Unsupported platform: $PLATFORM" >&2
  exit 1
fi

mkdir -p "$HOME/.uta/plugins"
if [[ ! -f "$HOME/.utarc" ]]; then
  cat > "$HOME/.utarc" << 'EOF'
# Uta Configuration
UTA_BACKEND_URL=http://127.0.0.1:11434
UTA_PLUGIN_DIR=$HOME/.uta/plugins
UTA_MCP_SERVERS=[]
EOF
  echo "Created ~/.utarc"
fi

echo "Uta v${UTA_VERSION} installed! Run: uta"
