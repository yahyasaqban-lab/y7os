#!/usr/bin/env bash
# Y7 OS ISO Builder — Creates a Debian-based live ISO with y7os tools
set -euo pipefail

VERSION="7.0.0"
ISO_NAME="y7os-${VERSION}-$(date +%Y%m%d)"
WORK_DIR="/tmp/y7os-iso-build"
OUTPUT_DIR="$(dirname "$0")"

echo "========================================"
echo "  Y7 OS ISO Builder v${VERSION}"
echo "========================================"

# Check dependencies
for cmd in lb mkisofs xorriso; do
    if ! command -v "$cmd" &>/dev/null; then
        echo "Missing: $cmd"
        echo "Install: sudo apt install live-build xorriso isolinux"
        exit 1
    fi
done

# Clean previous builds
rm -rf "$WORK_DIR"
mkdir -p "$WORK_DIR"

cd "$WORK_DIR"

# Configure live-build
lb config \
    --distribution bookworm \
    --architectures amd64 \
    --bootappend-live "boot=live components quiet splash username=y7" \
    --archive-areas "main contrib non-free non-free-firmware" \
    --debian-installer false \
    --iso-application "Y7 OS ${VERSION}" \
    --iso-publisher "Yahya Saqban" \
    --iso-volume "Y7_OS_${VERSION}" \
    --chroot-filesystem squashfs \
    --mode debian \
    --apt aptitude \
    --apt-options "--yes" \
    --systemd-default enable

# Add y7os packages
cat >> config/package-lists/y7os.list.chroot << 'PACKAGES'
# Y7 OS Core
task-desktop
task-lxde
firefox-esr
xserver-xorg
lightdm

# Development
git
curl
wget
build-essential
python3
python3-pip
nodejs
npm
docker.io
docker-compose

# AI & Tools
ollama
podman

# Utilities
htop
neofetch
tmux
zellij
PACKAGES

# Add y7os tools
mkdir -p config/includes.chroot/usr/local/bin
cp -r "$(dirname "$0")/../tools/"* config/includes.chroot/usr/local/bin/ 2>/dev/null || true

# Add Uta binary if available
if [ -f "$(dirname "$0")/../packages/uta/bin/uta" ]; then
    cp "$(dirname "$0")/../packages/uta/bin/uta" config/includes.chroot/usr/local/bin/uta
    chmod +x config/includes.chroot/usr/local/bin/uta
fi

# Add Orphanim
if [ -f "$(dirname "$0")/../packages/orphanim/orphanim.py" ]; then
    mkdir -p config/includes.chroot/opt/orphanim
    cp "$(dirname "$0")/../packages/orphanim/orphanim.py" config/includes.chroot/opt/orphanim/
    cat > config/includes.chroot/usr/local/bin/orphanim << 'ORPH'
#!/bin/bash
exec python3 /opt/orphanim/orphanim.py "$@"
ORPH
    chmod +x config/includes.chroot/usr/local/bin/orphanim
fi

# Create y7 user
mkdir -p config/includes.chroot/etc/skel
cat > config/includes.chroot/etc/skel/.bashrc << 'BASHRC'
export PATH="$HOME/.local/bin:$PATH"
alias y7-status='/usr/local/bin/y7-status'
alias y7-ai='/usr/local/bin/y7-ai'
echo "🐉 Welcome to Y7 OS!"
BASHRC

# Build the ISO
echo ""
echo "Building ISO (this may take 10-30 minutes)..."
sudo lb build 2>&1 | tee build.log

# Find the ISO
if [ -f live-image-amd64.hybrid.iso ]; then
    mv live-image-amd64.hybrid.iso "${OUTPUT_DIR}/${ISO_NAME}.iso"
    echo ""
    echo "========================================"
    echo "  ✅ ISO Created!"
    echo "  File: ${OUTPUT_DIR}/${ISO_NAME}.iso"
    echo "  Size: $(du -h ${OUTPUT_DIR}/${ISO_NAME}.iso | cut -f1)"
    echo "========================================"
else
    echo "❌ ISO build failed. Check $WORK_DIR/build.log"
    exit 1
fi
