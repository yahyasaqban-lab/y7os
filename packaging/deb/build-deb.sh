#!/usr/bin/env bash
# Build a Debian (.deb) package for Y7 OS CLI tools, libraries, and systemd units.
# Output: dist/y7os-tools_<VERSION>_all.deb

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
VERSION="$(tr -d '[:space:]' < "${REPO_ROOT}/VERSION")"

if ! command -v dpkg-deb >/dev/null 2>&1; then
  echo "Error: dpkg-deb is required (available on Debian/Ubuntu or via 'brew install dpkg')." >&2
  exit 1
fi

STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

PKG_ROOT="${STAGE}/y7os-tools_${VERSION}_all"
mkdir -p \
  "${PKG_ROOT}/DEBIAN" \
  "${PKG_ROOT}/usr/local/bin" \
  "${PKG_ROOT}/usr/local/lib/y7os/lib" \
  "${PKG_ROOT}/usr/local/lib/y7os/locales" \
  "${PKG_ROOT}/etc/y7" \
  "${PKG_ROOT}/etc/systemd/system" \
  "${PKG_ROOT}/etc/profile.d"

for tool in "${REPO_ROOT}"/tools/y7*; do
  [[ -f "$tool" ]] || continue
  install -m 0755 "$tool" "${PKG_ROOT}/usr/local/bin/$(basename "$tool")"
done

install -m 0644 "${REPO_ROOT}/VERSION" "${PKG_ROOT}/etc/y7/VERSION"
install -m 0644 "${REPO_ROOT}/VERSION" "${PKG_ROOT}/usr/local/lib/y7os/VERSION"
install -m 0644 "${REPO_ROOT}/lib/y7-common.sh" "${PKG_ROOT}/usr/local/lib/y7os/lib/y7-common.sh"
install -m 0644 "${REPO_ROOT}/lib/y7_web_server.py" "${PKG_ROOT}/usr/local/lib/y7os/lib/y7_web_server.py"
install -m 0644 "${REPO_ROOT}/locales/en.sh" "${PKG_ROOT}/usr/local/lib/y7os/locales/en.sh"
install -m 0644 "${REPO_ROOT}/locales/ar.sh" "${PKG_ROOT}/usr/local/lib/y7os/locales/ar.sh"
install -m 0644 "${REPO_ROOT}/etc/systemd/system/y7-web.service" "${PKG_ROOT}/etc/systemd/system/y7-web.service"
install -m 0644 "${REPO_ROOT}/etc/systemd/system/y7-llama-server.service" "${PKG_ROOT}/etc/systemd/system/y7-llama-server.service"
install -m 0755 "${REPO_ROOT}/etc/profile.d/y7-motd.sh" "${PKG_ROOT}/etc/profile.d/y7-motd.sh"

cat > "${PKG_ROOT}/DEBIAN/control" << EOF
Package: y7os-tools
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: all
Depends: bash (>= 4.4), curl, jq, python3 (>= 3.10)
Recommends: python3-venv, systemd-zram-generator
Maintainer: Yahya Saqban <https://github.com/yahyasaqban-lab/y7os>
Homepage: https://github.com/yahyasaqban-lab/y7os
Description: Y7 OS local-first AI CLI tools and web control center
 Bilingual (Arabic & English) local AI stack tools for low-resource Linux
 hardware, including y7, y7-ai, y7-models, y7-rag, y7-web, y7-doctor,
 y7-status, y7-serve, and hardened systemd services.
EOF

cat > "${PKG_ROOT}/DEBIAN/postinst" << 'EOF'
#!/bin/sh
set -e
if command -v systemctl >/dev/null 2>&1; then
  systemctl daemon-reload 2>/dev/null || true
fi
EOF
chmod 0755 "${PKG_ROOT}/DEBIAN/postinst"

mkdir -p "${REPO_ROOT}/dist"
OUT_DEB="${REPO_ROOT}/dist/y7os-tools_${VERSION}_all.deb"
dpkg-deb --build --root-owner-group "$PKG_ROOT" "$OUT_DEB"
echo "Built Debian package: ${OUT_DEB}"
