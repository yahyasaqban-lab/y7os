# Y7 OS Changelog

## v0.4.0 — Security Hardening, Unified Architecture & P0 Fixes

### Critical Fixes (P0)
- **`y7-install`**: Fixed piped `curl | sudo bash` execution (`BASH_SOURCE` unbound crash & `/dev/tty` prompts), fixed `--light` skipping Docker while still installing the chosen AI backend, fixed `--backend llama` being overwritten by auto-detection, made `--dry-run` strictly side-effect-free, fixed Debian/Ubuntu/RPi OS Docker repo detection, added Rocky/Fedora/RHEL `dnf` support, fixed PEP 668 Python venv compliance, updated `llama.cpp` to CMake (`llama-cli` + `llama-server`), replaced ephemeral ZRAM with persistent `systemd-zram-generator`, and installed the full CLI suite instead of placeholder stubs.
- **`docker-compose.yml` & `y7-serve`**: Resolved `network_mode: host` + `ports` conflict; Open WebUI now binds safely to `127.0.0.1:3000` with `host.docker.internal:host-gateway` across Docker Compose, `y7-install`, and `y7-serve`.
- **`y7-doctor` & `test-installer.sh`**: Fixed `((var++))` post-increment early exit under `set -euo pipefail`.
- **`iso/build.sh`**: Resolved `REPO_ROOT` before `cd`, removed non-existent Debian apt packages (`ollama`, `zellij`), added chroot Ollama hook, ARM64 support, and SHA-256 output.
- **CI/CD**: Fixed broken root paths in `.github/workflows/test-installer.yml`, upgraded to `actions/upload-artifact@v4`, replaced EOL CentOS 8 with Rocky Linux 9 + Ubuntu 24.04, added Python web security tests, and enabled strict ShellCheck.

### Security Hardening
- **`y7-web` + `lib/y7_web_server.py`**: Replaced inline `python3 -c` shell-interpolated server with a hardened stdlib-only Python Control Center featuring localhost-only binding (`127.0.0.1:9090`), strict CSP nonces, `X-Frame-Options: DENY`, `nosniff`, rate limiting, HttpOnly session cookie + HMAC CSRF protection, allow-listed model names, zero `shell=True`, and Arabic/English RTL UI toggle.
- **`etc/systemd/system/y7-web.service`**: Hardened with `DynamicUser=yes`, `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, and `PrivateTmp=yes`.
- **`y7-update`**: Replaced predictable `/tmp` writes with `mktemp -d`, syntax verification, and pinned `--ref` support.
- **`y7-agents`**: Installed user-local launchers in `~/.local/bin` (no root required).

### Architecture, RAG, Packaging & Repo Hygiene
- Unified **`VERSION`** file (`0.4.0`), shared **`lib/y7-common.sh`**, **`locales/{en,ar}.sh`**, and **`tools/y7`** hub dispatcher.
- Upgraded **`y7-rag`** with isolated venv, real Ollama embeddings (`nomic-embed-text` / `bge-m3`), overlapping sentence-aware chunking, SHA-256 upserts, and interactive cited `chat`.
- Updated model catalog with modern Arabic + English models (`qwen2.5:1.5b/3b/7b/14b`, `qwen3:8b`, `gemma3:1b/4b`, `phi4-mini`, `llama3.2:3b`, `llama3.1:8b`, `deepseek-r1:7b`, `bge-m3`).
- Added Debian `.deb` package builder (`make deb` / `packaging/deb/build-deb.sh`).
- Removed duplicate root files, resolved `CONTRIBUTING.md` vs `contributing.md` macOS/Windows case-collision, and removed ~46 MB of committed `packages/uta` binaries (fetched from GitHub Releases with SHA-256 verification).

---

## v0.3.0 — Solid AI Distro (May 18, 2026)

### New Tools
- **y7-bench**: AI inference benchmarking tool — measures tokens/sec, memory usage, load time, and overall score across all installed models. Supports quick/full modes, JSON output, Arabic, and result saving. (#PR)

### New Infrastructure
- y7-web systemd service: Dashboard auto-starts on boot
- Watchdog timer: Auto-restarts crashed services every 60s
- First-boot service: Auto-downloads models based on RAM
- MOTD: Terminal greeting with live system status
- Docker Compose stack: Open WebUI + optional ChromaDB
- y7-driver tool: GPU detection + driver installer
- opt/y7/ directory with scripts + systemd configs

### Improved
- Installer enables all systemd services automatically
- Self-healing: watchdog restarts anything that crashes
- First-time UX: models download automatically on first boot
- Makefile includes all 13 tools

---

## v0.2.0 — Light Mode + New Tools (May 18, 2026)
...
