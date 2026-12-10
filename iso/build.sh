#!/usr/bin/env bash
# Y7 OS ISO Builder — Creates a reproducible Debian Bookworm live ISO (AMD64 / ARM64)
# Usage: bash iso/build.sh [--arch amd64|arm64] [--output /path/to/dir]

set -euo pipefail

# Resolve REPO_ROOT *before* changing working directories
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "${REPO_ROOT}/VERSION")"

ARCH="amd64"
OUTPUT_DIR="${SCRIPT_DIR}"
WORK_DIR="/tmp/y7os-iso-build"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --arch)
      ARCH="$2"
      shift 2
      ;;
    --output)
      OUTPUT_DIR="$2"
      shift 2
      ;;
    -h|--help)
      echo "Usage: bash iso/build.sh [--arch amd64|arm64] [--output DIR]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if [[ "$ARCH" != "amd64" && "$ARCH" != "arm64" ]]; then
  echo "Unsupported architecture: $ARCH (expected amd64 or arm64)" >&2
  exit 1
fi

ISO_NAME="y7os-${VERSION}-${ARCH}-$(date +%Y%m%d)"

echo "========================================"
echo "  Y7 OS ISO Builder v${VERSION} (${ARCH})"
echo "========================================"

for cmd in lb xorriso; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    echo "Missing dependency: $cmd" >&2
    echo "Install: sudo apt-get install -y live-build xorriso isolinux squashfs-tools" >&2
    exit 1
  fi
done

rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR" "$OUTPUT_DIR"
cd "$WORK_DIR"

LINUX_FLAVOUR="amd64"
[[ "$ARCH" == "arm64" ]] && LINUX_FLAVOUR="arm64"

lb config \
  --distribution bookworm \
  --architectures "$ARCH" \
  --linux-flavours "$LINUX_FLAVOUR" \
  --bootappend-live "boot=live components quiet splash username=y7 persistence" \
  --archive-areas "main contrib non-free non-free-firmware" \
  --debian-installer false \
  --iso-application "Y7 OS ${VERSION}" \
  --iso-publisher "Yahya Saqban" \
  --iso-volume "Y7_OS_${VERSION}" \
  --chroot-filesystem squashfs \
  --mode debian \
  --apt-options "--yes"

# Valid Debian Bookworm official packages only (Ollama is installed via chroot hook below)
cat > config/package-lists/y7os.list.chroot << 'PACKAGES'
# Desktop & Display
task-desktop
task-lxde-desktop
firefox-esr
xserver-xorg
lightdm

# Development & Containers
git
curl
wget
ca-certificates
gnupg
build-essential
cmake
python3
python3-pip
python3-venv
docker.io
docker-compose

# Low-resource memory & utilities
systemd-zram-generator
htop
tmux
jq
nano
PACKAGES

# Install Ollama inside the chroot via official hook (since ollama is not in Debian apt)
mkdir -p config/hooks/live
cat > config/hooks/live/0100-install-ollama.hook.chroot << 'HOOK'
#!/bin/sh
set -e
curl -fsSL https://ollama.com/install.sh | sh || true
systemctl enable ollama 2>/dev/null || true
systemctl enable y7-web.service 2>/dev/null || true
HOOK
chmod 0755 config/hooks/live/0100-install-ollama.hook.chroot

# Stage Y7 OS CLI tools, shared libraries, locales, systemd units, and configs from REPO_ROOT
mkdir -p \
  config/includes.chroot/usr/local/bin \
  config/includes.chroot/usr/local/lib/y7os/lib \
  config/includes.chroot/usr/local/lib/y7os/locales \
  config/includes.chroot/etc/y7 \
  config/includes.chroot/etc/systemd/system \
  config/includes.chroot/etc/profile.d \
  config/includes.chroot/opt/y7

for tool in "${REPO_ROOT}"/tools/y7*; do
  [[ -f "$tool" ]] || continue
  install -m 0755 "$tool" "config/includes.chroot/usr/local/bin/$(basename "$tool")"
done

install -m 0644 "${REPO_ROOT}/VERSION" config/includes.chroot/etc/y7/VERSION
install -m 0644 "${REPO_ROOT}/VERSION" config/includes.chroot/usr/local/lib/y7os/VERSION
install -m 0644 "${REPO_ROOT}/lib/y7-common.sh" config/includes.chroot/usr/local/lib/y7os/lib/y7-common.sh
install -m 0644 "${REPO_ROOT}/lib/y7_web_server.py" config/includes.chroot/usr/local/lib/y7os/lib/y7_web_server.py
install -m 0644 "${REPO_ROOT}/locales/en.sh" config/includes.chroot/usr/local/lib/y7os/locales/en.sh
install -m 0644 "${REPO_ROOT}/locales/ar.sh" config/includes.chroot/usr/local/lib/y7os/locales/ar.sh
install -m 0644 "${REPO_ROOT}/etc/systemd/system/y7-web.service" config/includes.chroot/etc/systemd/system/y7-web.service
install -m 0644 "${REPO_ROOT}/etc/systemd/system/y7-llama-server.service" config/includes.chroot/etc/systemd/system/y7-llama-server.service
install -m 0644 "${REPO_ROOT}/etc/systemd/zram-generator.conf" config/includes.chroot/etc/systemd/zram-generator.conf
install -m 0755 "${REPO_ROOT}/etc/profile.d/y7-motd.sh" config/includes.chroot/etc/profile.d/y7-motd.sh
install -m 0644 "${REPO_ROOT}/docker-compose.yml" config/includes.chroot/opt/y7/docker-compose.yml

# Add Orphanim if present
if [[ -f "${REPO_ROOT}/packages/orphanim/orphanim.py" ]]; then
  mkdir -p config/includes.chroot/opt/orphanim
  install -m 0755 "${REPO_ROOT}/packages/orphanim/orphanim.py" config/includes.chroot/opt/orphanim/orphanim.py
  cat > config/includes.chroot/usr/local/bin/orphanim << 'ORPH'
#!/usr/bin/env bash
exec python3 /opt/orphanim/orphanim.py "$@"
ORPH
  chmod 0755 config/includes.chroot/usr/local/bin/orphanim
fi

echo ""
echo "Building ISO (this may take 10-30 minutes)..."
sudo lb build 2>&1 | tee build.log

BUILT_ISO="live-image-${ARCH}.hybrid.iso"
if [[ -f "$BUILT_ISO" ]]; then
  mv "$BUILT_ISO" "${OUTPUT_DIR}/${ISO_NAME}.iso"
  (cd "$OUTPUT_DIR" && sha256sum "${ISO_NAME}.iso" > "${ISO_NAME}.iso.sha256")
  echo ""
  echo "========================================"
  echo "  ISO Created: ${OUTPUT_DIR}/${ISO_NAME}.iso"
  echo "  SHA-256:     ${OUTPUT_DIR}/${ISO_NAME}.iso.sha256"
  echo "  Size:        $(du -h "${OUTPUT_DIR}/${ISO_NAME}.iso" | cut -f1)"
  echo "========================================"
else
  echo "ISO build failed. Check ${WORK_DIR}/build.log" >&2
  exit 1
fi
