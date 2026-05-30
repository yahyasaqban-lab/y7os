#!/usr/bin/env bash
set -euo pipefail
echo "🔒 Installing Orphanim Security Agent..."
pip install orphanim 2>/dev/null || pip install -r requirements.txt 2>/dev/null || true
mkdir -p /usr/local/bin
cp orphanim.py /usr/local/bin/orphanim.py
chmod +x /usr/local/bin/orphanim.py
echo 'export ORPHANIM_PATH=/usr/local/bin/orphanim.py' >> ~/.bashrc
echo "✅ Orphanim installed. Run: orphanim.py --help"
