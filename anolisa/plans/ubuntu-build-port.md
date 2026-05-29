# ANOLISA Ubuntu/Debian Build Port Plan

> Generated from survey of `scripts/build-all.sh` (2334 lines), 12 Makefiles, and 7 `.spec.in` RPM templates.
> Rust toolchain on host: **rustc 1.95.0**, **cargo 1.95.0** (satisfies all requirements).

---

## 1. Distro Detection (Already Done)

`build-all.sh` lines 489–517 already detect Ubuntu/Debian:

```
DISTRO_ID = ubuntu → PKG_BASE = "deb" → PKG_INSTALL = "apt-get install -y"
```

No change needed. The script already supports both `deb` and `rpm` paths.

---

## 2. RPM-to-Deb Package Name Mapping

### 2.1 Build Dependencies (from spec.in files)

| RPM Name | Ubuntu/Debian Equivalent | Used By |
|---|---|---|
| `gcc-c++` | `g++` | build tools (line 736–738) |
| `libbpf-devel` | `libbpf-dev` | agentsight eBPF |
| `libbpf-static` | (not needed separately on Debian) | agentsight |
| `elfutils-libelf-devel` | `libelf-dev` | agentsight |
| `zlib-devel` | `zlib1g-dev` | agentsight, agent-memory |
| `openssl-devel` | `libssl-dev` | agentsight, agent-memory |
| `systemd-devel` | `libsystemd-dev` | agent-memory (sys journald) |
| `systemd-rpm-macros` | (not needed on Debian) | ws-ckpt, agent-memory |
| `perl`, `perl-core`, `perl-IPC-Cmd`, `perl-FindBin` | `perl` (Debian ships a unified perl) | agentsight |
| `pkgconfig` | `pkg-config` | ws-ckpt, agent-memory |
| `bubblewrap` | `bubblewrap` (same name) | sec-core linux-sandbox |
| `gnupg2` | `gnupg` | sec-core signature verification |
| `nodejs` (>= 18 or 20) | `nodejs` (same name, check version) | copilot-shell, tokenless, ws-ckpt, agent-memory |
| `npm` | `npm` (same name) | tokenless, ws-ckpt |
| `jq` | `jq` (same name) | sec-core, tokenless |
| `rsync` | `rsync` (same name) | ws-ckpt |
| `make` | `make` (same name) | all C/Rust components |
| `cmake` | `cmake` (same name) | agent-memory (git2/libgit2) |
| `gcc` | `gcc` (same name) | agent-memory, ws-ckpt |
| `clang` | `clang` (same name) | agentsight eBPF |
| `llvm` | `llvm` (same name) | agentsight eBPF |
| `linux-headers-$(uname -r)` | `linux-headers-$(uname -r)` (same concept) | agentsight |

### 2.2 Already Mapped in build-all.sh

The script already handles these RPM→Deb differences:

| Context | RPM name | Debian name | Line |
|---|---|---|---|
| C++ compiler | `gcc-c++` | `g++` | 736–738 |
| Rust package | `rust` | `rustc` | 757 |
| GPG package | `gnupg2` | `gnupg` | 1718 |

### 2.3 Agent-Sec-Core Non-Transferable RPM Dependencies

The spec file lists `loongshield >= 1.2.0` as a requirement — this is an Alibaba/LoongArch-specific security module that does **not** exist on Ubuntu. The deb package must omit or replace this dependency.

---

## 3. Path Differences (alinux/RHEL vs Ubuntu/Debian)

### 3.1 FHS Paths (Already Distro-Agnostic)

The build script's paths (`/usr/local/bin`, `/usr/share/anolisa`, `/etc`, `/usr/lib/systemd/system`) are standard FHS and work identically on both distro families. **No path changes are needed** for the build system itself.

### 3.2 Systemd Unit Service Directory

`system_service_dir()` at line 418–424 checks for `/usr/lib/systemd/system`. This path exists on both:
- RHEL/Fedora: `/usr/lib/systemd/system`
- Ubuntu/Debian: `/lib/systemd/system` (symlinked from `/usr/lib/systemd/system` on modern versions)

Both work. No change needed.

### 3.3 Rust Toolchain File

`rust-toolchain.toml` at `src/agent-sec-core/linux-sandbox/rust-toolchain.toml`:
```toml
[toolchain]
channel = "1.93.0"
components = ["clippy", "rustfmt", "rust-src"]
```

The system has **rustc 1.95.0** — newer than 1.93.0. No issue.
The existing mirror logic (`_pick_rustup_mirror`) already handles China network conditions.
On Ubuntu, `build-all.sh` will look for `rustc` (Debian pkg name) or `rustc-1.XX` versioned packages.

### 3.4 Alibaba-Specific Infrastructure

The build script has extensive Alibaba/Netease/China mirror infrastructure:
- npm registry: `https://registry.npmmirror.com`
- Rust mirrors: Aliyun internal, Aliyun public, rsproxy.cn, SJTU, USTC
- Pip/PyPI mirrors: Aliyun
- GitHub mirrors: gh-proxy.com, ghps.cc, etc.
- Git mirror: Gitee for nvm

For **Ubuntu on non-Chinese infrastructure**, these mirrors can be skipped (revert to official defaults). The script already checks reachability before using them.

---

## 4. Component-by-Component Build Analysis

### 4.1 copilot-shell (cosh) — Node.js / TypeScript

- **Makefile**: `/src/copilot-shell/Makefile` (140 lines)
- **Build**: `npm run bundle` then `npm run prepare:package`
- **Install**: Copies `dist/cli.js`, `node_modules` (pruned for platform), locales, vendor binaries (ripgrep), and wrapper scripts to `PREFIX`
- **Dependencies**: `nodejs >= 20`, `make`, `npm`
- **Port notes**: No RPM-specific constructs. Works as-is on Ubuntu.
- **Install profile**: `user` → `~/.local` path, `system` → `/usr`, `/usr/local/bin`

### 4.2 os-skills (skills) — Markdown only

- **Makefile**: `/src/os-skills/Makefile` (55 lines)
- **Build**: No compile step (`@echo "os-skills has no compile step"`)
- **Install**: Finds `SKILL.md` files, copies skill directories flattened to `SKILLS_DIR`
- **Dependencies**: None beyond coreutils
- **Port notes**: Trivial. Works as-is.

### 4.3 agent-sec-core (sec-core) — Python + Rust

- **Makefile**: `/src/agent-sec-core/Makefile` (394 lines)
- **Subcomponents**: linux-sandbox (Rust), agent-sec-cli (Python+PyO3), cosh-extension (Python hooks), openclaw-plugin (TypeScript), hermes-plugin (Python), skills
- **Build**: `make build-all` calls:
  1. `build-sandbox`: `cargo build --release` (linux-sandbox Rust binary)
  2. `build-cli`: `uv sync` + `maturin build --release -i python3.11 --manylinux off`
  3. `build-openclaw-plugin`: `npm install && npm run build`
  4. `stage-*` targets for hermes-plugin, cosh-extension, skills, tools, adapter-manifest
- **Python**: Strictly requires **Python 3.11.6** (pinned in `pyproject.toml`)
- **Package manager**: `uv` (not pip) — installs Python 3.11 via `UV_PYTHON_INSTALL_MIRROR`
- **Rust**: `rust-toolchain.toml` pins `1.93.0` (system has 1.95.0 — fine)
- **RPM-specific ops**: `install-cli-site` target copies to `/opt/agent-sec/` (RPM private dir) — ignored on Ubuntu
- **Port notes**: The sec-core CLI installation uses `uv venv + uv sync` (user mode) or `CLI_STAGED_SITE + wrapper` (RPM system mode). For Ubuntu deb packaging, use the **user-install path** (`install-cli-venv`) or create a deb-equivalent of the RPM wrapper. The `loongshield` dependency is Alibaba-specific and must be omitted on Ubuntu.

### 4.4 tokenless — Rust + TypeScript

- **Makefile**: `/src/tokenless/Makefile` (288 lines)
- **Subcomponents**: tokenless CLI (Rust), rtk (Rust, third_party/), toon (installed via `cargo install toon-format`), openclaw-plugin (TypeScript)
- **Build (user/source)**:
  1. `build-tokenless`: `just setup-rtk` (clones+patches rtk), then `cargo build --release` (workspace), then `cargo build --release --manifest-path third_party/rtk/Cargo.toml`
  2. `build-toon`: `cargo install toon-format --version 0.4.6 --locked`
  3. `build-openclaw-plugin`: `npm install` + `npm run build`
  4. `stamp-adapter-templates`: generates JSON from `.in` templates with `VERSION` from `Cargo.toml`
- **Dependencies**: `cargo`, `rust >= 1.89`, `nodejs`, `npm`, `python3`, `jq`, `bash`, `just` (build tool via `cargo install just`)
- **Install**: Binaries to `BINDIR`, helpers to `LIBEXECDIR` (rtk, toon symlinked), adapter resources to `SHARE_DIR`, cosh extension
- **Port notes**: `just` is required for rtk submodule setup — install via `cargo install just` or Ubuntu package `just`. Works as-is.

### 4.5 ws-ckpt — Rust (daemon)

- **Makefile**: `/src/ws-ckpt/Makefile` (127 lines)
- **Build**: `cargo build --release --workspace` + `npm install && npm run build` for OpenClaw plugin
- **System requirements**: `cargo >= 1.70`, `rust >= 1.70`, `gcc`, `make`, `pkg-config`, `nodejs >= 18`, `npm`
- **Runtime**: `rsync`, `btrfs-progs`, systemd service
- **User mode**: Refuses to install (requires systemd/root daemon)
- **System mode**: Installs binary, skills, adapter manifests, OpenClaw/Hermes plugins, systemd service unit, config
- **Port notes**: No RPM-specific code. `systemd-rpm-macros` is RPM-only — not needed on Debian. Systemd files install to `$(LIBDIR)/systemd/system` which works on both distros.

### 4.6 agent-memory — Rust (MCP server)

- **Makefile**: `/src/agent-memory/Makefile` (295 lines)
- **Build**: `cargo build --release --locked` + OpenClaw plugin TS build
- **Build dependencies**: `cargo >= 1.85`, `rust >= 1.85`, `gcc`, `make`, `cmake`, `pkg-config`, `nodejs >= 18`, `jq`, `systemd-devel`
- **Runtime dependencies**: `systemd` (for journald audit fan-out), `libsystemd`
- **Debian equivalents**: `systemd-devel` → `libsystemd-dev`, `pkgconfig` → `pkg-config`
- **RPM-specific**: Has full RPM build pipeline (`dist` + `spec` + `rpm` + `srpm` targets) — skip for deb packaging
- **Port notes**: `systemd-rpm-macros` is unused on Debian. Otherwise works as-is.

### 4.7 agentsight (sight) — eBPF + Rust (optional)

- **Makefile**: `/src/agentsight/Makefile` (76 lines)
- **Build**: `cargo build --release` (eBPF via `build.rs` + `libbpf-cargo`)
- **Build dependencies**: `clang`, `llvm`, `libbpf-dev`, `libelf-dev`, `zlib1g-dev`, `libssl-dev`, `linux-headers-$(uname -r)`, `perl`
- **Runtime**: `elfutils-libelf` (RPM) → `libelf-dev` (Debian). Kernel BTF required (`CONFIG_DEBUG_INFO_BTF=y`).
- **Already mapped in build-all.sh**: `check_ebpf_deps()` lines 1243–1311 have a complete Debian branch.
- **Port notes**: Works as-is. The `deb` branch in `check_ebpf_deps()` already uses `libbpf-dev`, `libelf-dev`, `zlib1g-dev`, `libssl-dev`, `perl`, and `linux-headers-$(uname -r)`.

---

## 5. Rust Toolchain Summary

| Component | Minimum Rust | Uses `rust-toolchain.toml` | Status on Host (1.95.0) |
|---|---|---|---|
| agent-sec-core (linux-sandbox) | 1.93.0 | YES (pinned to 1.93.0) | OK (rustup auto-downloads) |
| tokenless | 1.89 | NO | OK |
| ws-ckpt | 1.70 | NO | OK |
| agent-memory | 1.85 | NO | OK |
| agentsight | 1.80 | NO | OK |

The host rustc 1.95.0 satisfies all minimum requirements. The pinned `rust-toolchain.toml` at `agent-sec-core/linux-sandbox/` will trigger rustup to download 1.93.0 if not cached — the build script already handles this with mirror fallback.

---

## 6. Ubuntu-Specific Adaptations Needed

### 6.1 install_rust() — Package Name Handling (Already Done)

Line 757: `if [[ "$PKG_BASE" == "deb" ]]; then rust_pkg="rustc"; fi`
Lines 806–826: Searches for versioned `rustc-1.XX` Debian packages via `apt-cache search`.
Already handles the Debian naming convention.

### 6.2 install_build_tools() — C++ Compiler (Already Done)

Lines 736–739: Maps `gcc-c++` (RPM) → `g++` (Debian). Already handled.

### 6.3 install_sec_core_runtime_deps() — GPG Package (Already Done)

Line 1718: Maps `gnupg2` (RPM) → `gnupg` (Debian). Already handled.

### 6.4 loongshield Dependency

`agent-sec-core.spec.in` requires `loongshield >= 1.2.0` — an Alibaba security module. There is no Debian/Ubuntu equivalent. The debian `control` file or deb build must omit this.

### 6.5 systemd-rpm-macros

`ws-ckpt.spec.in` and `agent-memory.spec.in` both list `BuildRequires: systemd-rpm-macros`. This is an RPM-only macro package. Not needed for Debian.

### 6.6 perl-IPC-Cmd, perl-FindBin

`agentsight.spec.in` lists `BuildRequires: perl-IPC-Cmd` and `perl-core`. On Debian, the `perl` base package includes these modules. The `check_ebpf_deps` function already lists just `perl` for the Debian branch.

### 6.7 Mirror Configuration

The script configures Alibaba mirrors for cargo, npm, uv, and git. On Ubuntu outside China:
- **npm**: Default npmjs.org mirror is fine (script only configures if current registry is `npmjs.org`)
- **cargo**: The `_configure_cargo_mirror` function sets up Aliyun crates.io mirror. For Ubuntu, skip or use `rsproxy.cn` as fallback.
- **git**: `_configure_git_mirror` only acts when GitHub is unreachable — no-op on reachable connections.
- **uv**: Sets Aliyun PyPI mirror. Ubuntu can use official PyPI or a local mirror.

---

## 7. Suggestion: Minimal Build Flow for Ubuntu

```bash
# Quick-start from source on Ubuntu (bypassing mirror config):
cd /path/to/anolisa

# 1. Install system dependencies
sudo apt-get update
sudo apt-get install -y make g++ git curl ca-certificates \
    bubblewrap gnupg jq cmake pkg-config rsync \
    python3 python3-pip python3-venv

# Optional: agentsight eBPF
sudo apt-get install -y clang llvm libbpf-dev libelf-dev \
    zlib1g-dev libssl-dev linux-headers-$(uname -r) perl

# Optional: agent-memory systemd
sudo apt-get install -y libsystemd-dev

# 2. Rust toolchain (if not installed)
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# 3. Node.js >= 20 via NodeSource or nvm
curl -fsSL https://deb.nodesource.com/setup_20.x | sudo -E bash -
sudo apt-get install -y nodejs

# 4. uv (Python package manager)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 5. Build and install (user mode)
NVM_DIR="$HOME/.nvm" \
./scripts/build-all.sh --install-mode user --non-interactive
```

---

## 8. Key Files for Deb Packaging

| Purpose | File Path |
|---|---|
| Build orchestrator | `/scripts/build-all.sh` |
| RPM build script (reference) | `/scripts/rpm-build.sh` |
| Component Makefiles | `/src/*/Makefile` |
| Rust toolchain pin | `/src/agent-sec-core/linux-sandbox/rust-toolchain.toml` |
| RPM spec templates | `/src/*/*.spec.in` |

---

## 9. Summary

**What works on Ubuntu as-is:**
- Distro detection (already supports `ubuntu` + `deb`)
- All package name mappings (gcc-c++→g++, rust→rustc, gnupg2→gnupg)
- All eBPF dependency detection (complete Debian branch in `check_ebpf_deps()`)
- All Rust build pipelines
- All Node.js/TypeScript build pipelines
- Python `uv`-based build and venv installation
- FHS paths (all distro-agnostic)

**What needs attention for Ubuntu:**
- **loongshield**: Omit from debian dependencies (Alibaba-specific)
- **systemd-rpm-macros**: Skip (not needed on Debian)
- **Mirror configuration**: Script auto-detects reachability; Ubuntu outside China will skip/fail-over gracefully
- **Python 3.11**: Ubuntu 24.04 ships Python 3.12; agent-sec-core requires 3.11.6 exactly. The script handles this via `uv python install` which downloads a standalone Python 3.11 build.
- **btrfs-progs**: ws-ckpt runtime dep — `apt-get install btrfs-progs` (same name)
