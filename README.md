<p align="center">
  <img src="branding/y7os-logo.svg" alt="Y7 OS" width="200"/>
</p>

<h1 align="center">Y7 OS</h1>

<p align="center">
  <strong>AI Stack for Linux — runs on any hardware</strong><br/>
  <em>مكدس الذكاء الاصطناعي للينكس — يعمل على أي جهاز</em>
</p>

<p align="center">
  <a href="https://github.com/yahyasaqban-lab/y7os/releases/latest"><img src="https://img.shields.io/github/v/release/yahyasaqban-lab/y7os?style=flat-square&color=blue" alt="Release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg?style=flat-square" alt="License"></a>
  <a href="https://github.com/yahyasaqban-lab/y7os/stargazers"><img src="https://img.shields.io/github/stars/yahyasaqban-lab/y7os?style=flat-square" alt="Stars"></a>
  <a href="https://y7os.dev"><img src="https://img.shields.io/badge/Website-y7os.dev-purple?style=flat-square" alt="Website"></a>
  <a href=".github/workflows/test-installer.yml"><img src="https://github.com/yahyasaqban-lab/y7os/actions/workflows/test-installer.yml/badge.svg" alt="Installer Tests"></a>
  <a href=".github/workflows/shellcheck.yml"><img src="https://github.com/yahyasaqban-lab/y7os/actions/workflows/shellcheck.yml/badge.svg" alt="ShellCheck"></a>
  <a href="https://pre-commit.com/"><img src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?style=flat-square&logo=pre-commit" alt="pre-commit"></a>
</p>

<p align="center">
  <a href="#quick-install">⚡ Quick Install</a> •
  <a href="#download">Download ISO</a> •
  <a href="#features">Features</a> •
  <a href="#quick-start">Quick Start</a> •
  <a href="#documentation">Docs</a> •
  <a href="#roadmap">Roadmap</a>
</p>

---

## ⚡ Quick Install (v0.4.0)

**Turn any Linux machine into a private AI workstation in one command:**

```bash
curl -fsSL https://raw.githubusercontent.com/yahyasaqban-lab/y7os/main/tools/y7-install | sudo bash
```

Or build/install locally (including `.deb` packaging):
```bash
git clone https://github.com/yahyasaqban-lab/y7os.git
cd y7os
sudo make install      # Install CLI tools, libs & locales
make deb               # Optional: build dist/y7os-tools_0.4.0_all.deb
```

### What the installer does:
- ✅ Auto-detects hardware (RAM, CPU, GPU VRAM, architecture, OS)
- ✅ Picks the best AI backend — **Ollama** (6GB+ RAM) or **llama.cpp** via CMake + `llama-server` (<6GB / Raspberry Pi)
- ✅ Installs isolated Python venv (PEP 668 compliant), Docker (official Debian/Ubuntu/DNF repos), and Open WebUI (`http://127.0.0.1:3000`)
- ✅ Sets up the unified `y7` CLI hub, hardened `y7-web` Control Center (`http://127.0.0.1:9090`), and shared `lib/y7-common.sh`
- ✅ Configures persistent `zstd` ZRAM via `systemd-zram-generator` for low-RAM devices
- ✅ Native **Arabic & English** support — auto-detects system language or `--lang ar`

### Options
```bash
sudo ./tools/y7-install --lang ar              # Force Arabic
sudo ./tools/y7-install --light                # Minimal: AI backend + CLI tools (no Docker/WebUI)
sudo ./tools/y7-install --backend llama        # Force llama.cpp + llama-server
./tools/y7-install --dry-run --verbose         # Simulate safely (no root required)
sudo ./tools/y7-install --no-ask               # Headless install
```

**Compatible with:** Debian 11+, Ubuntu 20.04/22.04/24.04, Raspberry Pi OS, Rocky/Fedora/RHEL 9+
**Minimum:** 4GB RAM, 8GB storage (`--light`) or 20GB (full stack)

> 📖 Full installer docs: [docs/INSTALLING.md](docs/INSTALLING.md)
> 🧪 Test suite: `make test` ([tools/test-installer.sh](tools/test-installer.sh) + [tests/test_y7_web.py](tests/test_y7_web.py))
> 🔧 CI/CD: [.github/workflows/test-installer.yml](.github/workflows/test-installer.yml)

---

## What is Y7 OS?

Y7 OS is a **Linux distribution and AI stack built for local AI**. It turns any computer — even older laptops or Raspberry Pis with 4GB RAM — into a private AI workstation. No cloud. No subscriptions. No data leaving your device.

```
┌─────────────────────────────────────────────────────────────┐
│  Y7 OS v0.4.0                                               │
│                                                             │
│  ┌──────────────────┐  ┌──────────────────┐  ┌───────────┐ │
│  │ Ollama/llama.cpp │  │   Open WebUI     │  │  y7-web   │ │
│  │ (127.0.0.1:11434)│  │ (127.0.0.1:3000) │  │ (9090 RTL)│ │
│  └──────────────────┘  └──────────────────┘  └───────────┘ │
│                                                             │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ y7 (hub) │ y7-ai │ y7-models │ y7-rag │ y7-doctor ...  │ │
│  └────────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌────────────────────────────────────────────────────────┐ │
│  │  Debian Bookworm / Ubuntu / RPi OS / Rocky (AMD64+ARM) │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
```

---

## Download

### Latest Release: v0.4.0 (ISO v0.3.0 available on Releases)

| Architecture | Download | Size | Use Case |
|--------------|----------|------|----------|
| **AMD64** | [y7os-0.3.0-amd64.iso](https://github.com/yahyasaqban-lab/y7os/releases/download/v0.3.0/y7os-0.3.0-amd64.iso) | ~1.5 GB | Intel/AMD PCs, laptops |
| **ARM64** | [y7os-0.3.0-arm64.iso](https://github.com/yahyasaqban-lab/y7os/releases/download/v0.3.0/y7os-0.3.0-arm64.iso) | ~1.5 GB | Raspberry Pi 4/5, Pine64 |

**Checksums:** [AMD64](https://github.com/yahyasaqban-lab/y7os/releases/download/v0.3.0/y7os-0.3.0-amd64.iso.sha256) | [ARM64](https://github.com/yahyasaqban-lab/y7os/releases/download/v0.3.0/y7os-0.3.0-arm64.iso.sha256)

### What's New in v0.4.0
- **Unified `y7` CLI Hub + Shared Library** (`lib/y7-common.sh`, `locales/{en,ar}.sh`)
- **Hardened `y7-web` Control Center** — localhost-only, CSP nonces, CSRF protection, live ZRAM/RAM/model management, Arabic RTL toggle
- **Upgraded `y7-rag`** — isolated venv, real Ollama embeddings (`nomic-embed-text` / `bge-m3`), sentence-aware overlapping chunking, and interactive cited `chat`
- **Modern Bilingual Model Catalog** — `qwen2.5`, `qwen3`, `gemma3`, `phi4-mini`, `llama3.2`, `deepseek-r1`
- **Debian `.deb` Packaging** — `make deb` builds `y7os-tools_0.4.0_all.deb`

### Flash to USB

```bash
# Linux/macOS
sudo dd if=y7os-0.3.0-amd64.iso of=/dev/sdX bs=4M status=progress

# Or use Balena Etcher, Rufus, Ventoy
```

---

## Features

### Pre-installed AI Stack
- **Ollama** — Local LLM inference (auto-selected for 6GB+ RAM)
- **llama.cpp (`llama-cli` + `llama-server`)** — Lightweight CMake backend (auto-selected for <6GB / Raspberry Pi)
- **Open WebUI** — ChatGPT-like interface at `http://127.0.0.1:3000`
- **Y7 Control Center (`y7-web`)** — Hardened bilingual RTL dashboard at `http://127.0.0.1:9090`

### Optimized for Low Resources
- Auto-detects free RAM, GPU VRAM, CPU cores, and architecture
- Persistent `zstd` ZRAM compression via `systemd-zram-generator` for `<8GB` RAM devices
- Light mode (`--light`) skips Docker & Open WebUI while installing your AI backend + CLI suite

### Privacy & Security First
- Everything runs locally — all web services bind to `127.0.0.1` by default
- No accounts, no subscriptions, no telemetry
- Hardened systemd units (`DynamicUser`, `ProtectSystem=strict`), CSRF & CSP nonces on `y7-web`

### Arabic + English Native
- Auto-detects system language or switch permanently with `y7 lang ar` / `y7 lang en`
- Arabic-first model recommendations (`qwen2.5`, `qwen3`, `bge-m3`)
- Full RTL support in `y7-web`

## CLI Tools (v0.4.0)

| Tool | Description |
|------|-------------|
| `y7` | Unified hub (`y7 ai`, `y7 models`, `y7 rag`, `y7 doctor`, `y7 web`, `y7 status`, `y7 lang`) |
| `y7-ai` | AI chat launcher (Ollama + llama.cpp), auto-picks best model for RAM/VRAM |
| `y7-models` | Bilingual model manager (`list`, `available`, `recommend`, `download`, `delete`, `search`) |
| `y7-rag` | Local RAG pipeline with isolated venv, Ollama embeddings, and cited `chat` |
| `y7-web` | Hardened local web control center with Arabic RTL toggle (`127.0.0.1:9090`) |
| `y7-serve` | Ollama API & Open WebUI container manager (`127.0.0.1:3000`) |
| `y7-status` | Real-time terminal resource & service dashboard (`--json` supported) |
| `y7-doctor` | System health diagnostics (`--json` supported) |
| `y7-lang` | Switch persistent Arabic / English interface language |
| `y7-code` | Code review, generation, and explanation |
| `y7-agents` | Manage local AI agents (`zeus`, `uta`, `orphanim`, `dragon`) in `~/.local/bin` |
| `y7-bench` | Local LLM inference benchmark |
| `y7-backup` | Backup models, configs, and user data |
| `y7-voice` | Local voice command interface |
| `y7-update` | Verified atomic updater (`--ref` tag support) |

---

## Quick Start

### 1. Boot & Login
```
Username: y7
Password: y7
```

### 2. Start Chatting
```bash
y7-ai                      # Interactive chat
y7-ai "explain kubernetes" # Single question
```

### 3. Open Web UI
```
http://localhost:3000
```

### 4. Manage Models
```bash
y7-models list            # Show downloaded models
y7-models recommend       # Best model for your RAM
y7-models download phi3   # Download a model
```

### 5. System Status
```bash
y7-status                 # Dashboard
y7-bench                  # Benchmark your system
```

---

## System Requirements

| Spec | Minimum | Recommended |
|------|---------|-------------|
| **RAM** | 4 GB | 8 GB+ |
| **Storage** | 20 GB | 50 GB+ |
| **CPU** | 64-bit x86 | 4+ cores |
| **Internet** | Required for first boot | Optional after setup |

### Model RAM Guide

| Model | RAM Required | Quality |
|-------|--------------|---------|
| TinyLlama | 2 GB | Basic |
| Phi-3 Mini | 4 GB | Good |
| Qwen 2.5 7B | 6 GB | Great (Arabic) |
| Llama 3.1 8B | 8 GB | Best |

---

## Documentation

- [Installation Guide](docs/guides/installation.md)
- [Getting Started](docs/guides/getting-started.md)
- [Model Guide](docs/models.md)
- [CLI Reference](docs/guides/cli-reference.md)
- [Architecture](docs/architecture.md)
- [FAQ](docs/guides/faq.md)

---

## Roadmap

### v0.3.0 — Q2 2026
- [ ] ARM64 support (Raspberry Pi, Apple Silicon)
- [ ] GPU acceleration (NVIDIA, AMD)
- [ ] Persistence mode for live USB
- [ ] Auto-update system

### v0.4.0 — Q3 2026
- [ ] Fine-tuning tools (Unsloth, Axolotl)
- [ ] RAG pipeline (ChromaDB, LlamaIndex)
- [ ] Voice interface (Whisper, TTS)
- [ ] Mobile companion app

### v1.0.0 — Q4 2026
- [ ] Stable release
- [ ] Enterprise support
- [ ] Certified hardware partners

See [ROADMAP.md](ROADMAP.md) for details.

---

## العربية

### التحميل

قم بتحميل ملف ISO من [صفحة الإصدارات](https://github.com/yahyasaqban-lab/y7os/releases/latest)

### البدء السريع

```bash
# تسجيل الدخول
المستخدم: y7
كلمة المرور: y7

# محادثة بالعربية
y7-ai --lang ar

# لوحة الحالة
y7-status --lang ar

# أفضل نموذج لجهازك
y7-models recommend
```

### النماذج المدعومة للعربية

| النموذج | الذاكرة | جودة العربية |
|---------|---------|--------------|
| qwen2.5:7b | 6 GB | ممتازة |
| llama3.1:8b | 8 GB | جيدة جداً |
| phi3:mini | 4 GB | جيدة |

---

## Contributing

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md).

```bash
git clone https://github.com/yahyasaqban-lab/y7os.git
cd y7os
make build
```

---

## Community

- **Website:** [y7os.dev](https://y7os.dev)
- **GitHub:** [github.com/yahyasaqban-lab/y7os](https://github.com/yahyasaqban-lab/y7os)
- **Twitter/X:** [@y7os_ai](https://twitter.com/y7os_ai)

---

## Security

Found a vulnerability? Please report it responsibly. See [SECURITY.md](SECURITY.md).

---

## License

MIT License — free forever. See [LICENSE](LICENSE).

---

<p align="center">
  <strong>Built by <a href="https://github.com/yahyasaqban">Yahya Saqban</a> — Kuwait 🇰🇼</strong><br/>
  <em>For everyone who deserves access to AI</em>
</p>

<p align="center">
  🧠 <strong>AI Contributors:</strong> DeepSeek AI • Claude (Anthropic)
</p>
