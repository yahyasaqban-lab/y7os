#!/usr/bin/env bash
set -euo pipefail

# Uta Install Script for y7os
# Usage: bash install.sh [--prefix=/usr/local] [--linux|--macos]

PREFIX="${1:-/usr/local}"
PLATFORM="$(uname -s)"

echo "🔧 Installing Uta v7.0.0..."

# Detect platform
if [ "$PLATFORM" = "Linux" ]; then
    if command -v dpkg &>/dev/null; then
        echo "📦 Installing via .deb..."
        sudo dpkg -i "$(dirname "$0")/Uta_7.0.0_amd64.deb"
    elif command -v rpm &>/dev/null; then
        echo "📦 Installing via .rpm..."
        sudo rpm -i "$(dirname "$0")/Uta-7.0.0-1.x86_64.rpm"
    else
        echo "📦 Installing binary to $PREFIX/bin..."
        mkdir -p "$PREFIX/bin"
        cp "$(dirname "$0")/bin/uta" "$PREFIX/bin/uta"
        chmod +x "$PREFIX/bin/uta"
    fi
elif [ "$PLATFORM" = "Darwin" ]; then
    echo "🍎 Mounting universal DMG..."
    hdiutil attach "$(dirname "$0")/Uta_7.0.0_universal.dmg" -mountpoint /tmp/uta_mount 2>/dev/null || true
    if [ -d /tmp/uta_mount ]; then
        cp -R /tmp/uta_mount/Uta.app /Applications/
        hdiutil detach /tmp/uta_mount 2>/dev/null || true
        echo "✅ Installed to /Applications/Uta.app"
    else
        echo "📦 Copying binary to $PREFIX/bin..."
        cp "$(dirname "$0")/bin/uta" "$PREFIX/bin/uta"
        chmod +x "$PREFIX/bin/uta"
    fi
else
    echo "❌ Unsupported platform: $PLATFORM"
    exit 1
fi

# Create config directory
mkdir -p "$HOME/.uta/plugins"

# Create default config if not exists
if [ ! -f "$HOME/.utarc" ]; then
    cat > "$HOME/.utarc" << 'EOF'
# Uta Configuration
UTA_BACKEND_URL=http://localhost:8080
UTA_PLUGIN_DIR=$HOME/.uta/plugins
UTA_MCP_SERVERS=[]
EOF
    echo "✅ Created ~/.utarc"
fi

echo ""
echo "🎉 Uta v7.0.0 installed!"
echo "   Run: uta"
echo "   Docs: https://github.com/yahyasaqban-lab/uta"
