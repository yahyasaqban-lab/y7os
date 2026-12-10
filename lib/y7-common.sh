#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  lib/y7-common.sh — Shared library for all Y7 OS CLI tools
#  github.com/yahyasaqban-lab/y7os  |  MIT License
# ─────────────────────────────────────────────────────────────

# Guard against multiple sourcing
if [[ -n "${_Y7_COMMON_LOADED:-}" ]]; then
  return 0
fi
_Y7_COMMON_LOADED=1

# ── Paths & Version ──────────────────────────────────────────
_y7_resolve_root() {
  local src="${BASH_SOURCE[0]:-}"
  if [[ -n "$src" && -f "$src" ]]; then
    (cd "$(dirname "$src")/.." && pwd)
  elif [[ -d "/usr/local/lib/y7os" ]]; then
    echo "/usr/local/lib/y7os"
  else
    echo "/opt/y7"
  fi
}

Y7_ROOT="${Y7_ROOT:-$(_y7_resolve_root)}"
Y7_CONFIG_SYS="${Y7_CONFIG_SYS:-/etc/y7/y7.conf}"
Y7_CONFIG_USER="${Y7_CONFIG_USER:-${XDG_CONFIG_HOME:-$HOME/.config}/y7/config}"
Y7_OLLAMA_HOST="${Y7_OLLAMA_HOST:-http://127.0.0.1:11434}"
Y7_WEBUI_URL="${Y7_WEBUI_URL:-http://127.0.0.1:3000}"

if [[ -f "${Y7_ROOT}/VERSION" ]]; then
  Y7_VERSION="$(tr -d '[:space:]' < "${Y7_ROOT}/VERSION")"
elif [[ -f "/etc/y7/VERSION" ]]; then
  Y7_VERSION="$(tr -d '[:space:]' < /etc/y7/VERSION)"
else
  Y7_VERSION="0.4.0"
fi
export Y7_VERSION Y7_ROOT Y7_OLLAMA_HOST Y7_WEBUI_URL

# ── Colors (disabled when stdout is not a TTY or NO_COLOR set) ─
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
  Y7_RED='\033[0;31m'
  Y7_GREEN='\033[0;32m'
  Y7_YELLOW='\033[1;33m'
  Y7_BLUE='\033[0;34m'
  Y7_CYAN='\033[0;36m'
  Y7_BOLD='\033[1m'
  Y7_DIM='\033[2m'
  Y7_NC='\033[0m'
else
  Y7_RED='' Y7_GREEN='' Y7_YELLOW='' Y7_BLUE='' Y7_CYAN='' Y7_BOLD='' Y7_DIM='' Y7_NC=''
fi
export Y7_RED Y7_GREEN Y7_YELLOW Y7_BLUE Y7_CYAN Y7_BOLD Y7_DIM Y7_NC

# ── Language Detection & Localization ────────────────────────
y7_detect_lang() {
  if [[ -n "${Y7_LANG:-}" ]]; then
    echo "$Y7_LANG"
    return
  fi

  local conf_file=""
  for conf_file in "${XDG_CONFIG_HOME:-$HOME/.config}/y7/lang.conf" "/etc/y7/lang.conf"; do
    if [[ -r "$conf_file" ]]; then
      local saved
      saved="$(grep -E '^Y7_LANG=' "$conf_file" 2>/dev/null | head -n1 | cut -d= -f2 | tr -d "\"'[:space:]")"
      if [[ "$saved" == "ar" || "$saved" == "en" ]]; then
        echo "$saved"
        return
      fi
    fi
  done

  if [[ "${LC_ALL:-}" == ar* || "${LANG:-}" == ar* ]]; then
    echo "ar"
  else
    echo "en"
  fi
}

Y7_LANG="$(y7_detect_lang)"
export Y7_LANG

y7_load_locale() {
  local lang="${1:-$Y7_LANG}"
  local locale_dir=""
  if [[ -d "${Y7_ROOT}/locales" ]]; then
    locale_dir="${Y7_ROOT}/locales"
  elif [[ -d "/usr/local/lib/y7os/locales" ]]; then
    locale_dir="/usr/local/lib/y7os/locales"
  fi

  if [[ -n "$locale_dir" ]]; then
    # shellcheck disable=SC1090,SC1091
    [[ -f "${locale_dir}/en.sh" ]] && source "${locale_dir}/en.sh"
    if [[ "$lang" == "ar" && -f "${locale_dir}/ar.sh" ]]; then
      # shellcheck disable=SC1090,SC1091
      source "${locale_dir}/ar.sh"
    fi
  fi
}

y7_load_locale "$Y7_LANG"

# ── Logging Helpers ──────────────────────────────────────────
y7_msg() {
  local en="$1" ar="${2:-$1}"
  if [[ "$Y7_LANG" == "ar" ]]; then
    echo -e "$ar"
  else
    echo -e "$en"
  fi
}

y7_info() { echo -e "${Y7_CYAN}[y7]${Y7_NC} $(y7_msg "$1" "${2:-$1}")" >&2; }
y7_ok()   { echo -e "${Y7_GREEN}[y7]${Y7_NC} $(y7_msg "$1" "${2:-$1}")" >&2; }
y7_warn() { echo -e "${Y7_YELLOW}[y7]${Y7_NC} $(y7_msg "$1" "${2:-$1}")" >&2; }
y7_err()  { echo -e "${Y7_RED}[y7]${Y7_NC} $(y7_msg "$1" "${2:-$1}")" >&2; }
y7_die()  { y7_err "$1" "${2:-$1}"; exit 1; }

# ── Hardware Detection (Linux + macOS fallback) ──────────────
y7_ram_total_mb() {
  if command -v free >/dev/null 2>&1; then
    free -m | awk '/^Mem:/ {print $2}'
  elif [[ -r /proc/meminfo ]]; then
    awk '/^MemTotal:/ {print int($2/1024)}' /proc/meminfo
  elif command -v sysctl >/dev/null 2>&1; then
    local bytes
    bytes="$(sysctl -n hw.memsize 2>/dev/null || echo 0)"
    echo $((bytes / 1024 / 1024))
  else
    echo 0
  fi
}

y7_ram_avail_mb() {
  if command -v free >/dev/null 2>&1; then
    free -m | awk '/^Mem:/ {print ($7 != "" ? $7 : $4)}'
  elif [[ -r /proc/meminfo ]]; then
    awk '/^MemAvailable:/ {print int($2/1024)}' /proc/meminfo
  elif command -v vm_stat >/dev/null 2>&1; then
    local pagesize free_pages inactive_pages
    pagesize="$(sysctl -n hw.pagesize 2>/dev/null || echo 4096)"
    free_pages="$(vm_stat | awk '/Pages free:/ {gsub(/\./,"",$3); print $3}')"
    inactive_pages="$(vm_stat | awk '/Pages inactive:/ {gsub(/\./,"",$3); print $3}')"
    echo $(( ( (${free_pages:-0} + ${inactive_pages:-0}) * pagesize ) / 1024 / 1024 ))
  else
    y7_ram_total_mb
  fi
}

y7_cpu_cores() {
  if command -v nproc >/dev/null 2>&1; then
    nproc
  elif command -v sysctl >/dev/null 2>&1; then
    sysctl -n hw.ncpu 2>/dev/null || echo 1
  else
    echo 1
  fi
}

y7_disk_avail_gb() {
  local target="${1:-/}"
  df -k "$target" 2>/dev/null | awk 'NR==2 {print int($4 / 1048576)}'
}

y7_gpu_detect() {
  if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi >/dev/null 2>&1; then
    echo "nvidia"
  elif command -v rocm-smi >/dev/null 2>&1 && rocm-smi >/dev/null 2>&1; then
    echo "amd"
  elif [[ "$(uname -s)" == "Darwin" && "$(uname -m)" == "arm64" ]]; then
    echo "apple-silicon"
  else
    echo "none"
  fi
}

y7_gpu_vram_mb() {
  local gpu
  gpu="$(y7_gpu_detect)"
  if [[ "$gpu" == "nvidia" ]]; then
    nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -n1 | tr -d '[:space:]'
  else
    echo 0
  fi
}

# ── Modern Bilingual Model Selector (RAM + VRAM aware) ───────
# Format: "short_name|ollama_tag|size_gb|min_ram_gb|arabic|description"
Y7_MODEL_REGISTRY=(
  "qwen2.5-1.5b|qwen2.5:1.5b|1.0|2|good|Fast bilingual (Arabic + English) for 4GB RAM devices."
  "gemma3-1b|gemma3:1b|0.8|2|good|Google Gemma 3 1B — ultra-lightweight local model."
  "llama3.2-1b|llama3.2:1b|1.3|2|partial|Meta Llama 3.2 1B — fast edge assistant."
  "qwen2.5-3b|qwen2.5:3b|1.9|4|best|Balanced Arabic & English quality for 4-8GB RAM."
  "llama3.2-3b|llama3.2:3b|2.0|4|good|Strong general-purpose 3B assistant."
  "phi4-mini|phi4-mini|2.5|4|partial|Microsoft Phi-4 Mini — strong reasoning & coding."
  "gemma3-4b|gemma3:4b|3.3|6|good|Google Gemma 3 4B — multimodal & strong multilingual."
  "qwen2.5-7b|qwen2.5:7b|4.7|8|best|Best-in-class Arabic & English 7B all-rounder."
  "qwen3-8b|qwen3:8b|5.2|8|best|Qwen 3 8B — top-tier Arabic, reasoning, and coding."
  "llama3.1-8b|llama3.1:8b|4.9|8|good|Meta Llama 3.1 8B — reliable general assistant."
  "mistral-7b|mistral:7b|4.1|8|partial|Mistral 7B — crisp English & structured tasks."
  "deepseek-r1-7b|deepseek-r1:7b|4.7|8|good|DeepSeek R1 Distill 7B — step-by-step reasoning."
  "qwen2.5-coder|qwen2.5-coder:7b|4.7|8|good|Specialized local coding & code-review model."
  "qwen2.5-14b|qwen2.5:14b|9.0|16|best|High-accuracy 14B model for 16GB+ workstations."
  "nomic-embed|nomic-embed-text|0.3|1|partial|Fast local embeddings for y7-rag (English)."
  "bge-m3|bge-m3|1.2|2|best|Multilingual embeddings for y7-rag (Arabic + English)."
  "tinyllama|tinyllama|0.6|1|no|Legacy 1.1B fallback for <2GB RAM hardware."
)

y7_resolve_model_tag() {
  local input="$1"
  case "$input" in
    qwen|qwen2|qwen2.5) echo "qwen2.5:7b"; return ;;
    qwen3)              echo "qwen3:8b"; return ;;
    qwen-small|qwen2b)  echo "qwen2.5:1.5b"; return ;;
    qwen3b)             echo "qwen2.5:3b"; return ;;
    arabic)             echo "qwen2.5:7b"; return ;;
    llama|llama3)       echo "llama3.1:8b"; return ;;
    llama3.2)           echo "llama3.2:3b"; return ;;
    phi|phi3|phi4)      echo "phi4-mini"; return ;;
    gemma|gemma3)       echo "gemma3:4b"; return ;;
    mistral)            echo "mistral:7b"; return ;;
    coder|code)         echo "qwen2.5-coder:7b"; return ;;
    deepseek)           echo "deepseek-r1:7b"; return ;;
    tiny|tinyllama)     echo "tinyllama"; return ;;
  esac

  local entry sname tag
  for entry in "${Y7_MODEL_REGISTRY[@]}"; do
    IFS='|' read -r sname tag _ _ _ _ <<< "$entry"
    if [[ "$sname" == "$input" ]]; then
      echo "$tag"
      return
    fi
  done

  echo "$input"
}

y7_recommend_model() {
  local avail_mb vram_mb budget_mb lang
  avail_mb="$(y7_ram_avail_mb)"
  vram_mb="$(y7_gpu_vram_mb)"
  lang="${1:-$Y7_LANG}"

  # Effective memory budget = max(avail RAM, GPU VRAM)
  budget_mb="$avail_mb"
  if [[ "${vram_mb:-0}" -gt "${budget_mb:-0}" ]]; then
    budget_mb="$vram_mb"
  fi

  if [[ "$budget_mb" -ge 14000 ]]; then
    echo "qwen2.5:14b"
  elif [[ "$budget_mb" -ge 7000 ]]; then
    if [[ "$lang" == "ar" ]]; then
      echo "qwen2.5:7b"
    else
      echo "qwen2.5:7b"
    fi
  elif [[ "$budget_mb" -ge 3500 ]]; then
    echo "qwen2.5:3b"
  elif [[ "$budget_mb" -ge 1800 ]]; then
    echo "qwen2.5:1.5b"
  else
    echo "tinyllama"
  fi
}

# ── Ollama Service Helper ────────────────────────────────────
y7_ollama_is_up() {
  curl -fsS --max-time 2 "${Y7_OLLAMA_HOST}/api/tags" >/dev/null 2>&1
}

y7_ensure_ollama() {
  if ! command -v ollama >/dev/null 2>&1; then
    y7_die \
      "Ollama is not installed. Run: sudo y7-install --light" \
      "Ollama غير مثبت. شغّل: sudo y7-install --light"
  fi

  if y7_ollama_is_up; then
    return 0
  fi

  y7_info "Starting Ollama..." "جاري تشغيل Ollama..."
  if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files ollama.service >/dev/null 2>&1; then
    systemctl start ollama >/dev/null 2>&1 || (ollama serve >/dev/null 2>&1 &)
  else
    ollama serve >/dev/null 2>&1 &
  fi

  local waited=0
  while ! y7_ollama_is_up; do
    sleep 1
    ((++waited))
    if [[ "$waited" -ge 15 ]]; then
      y7_die "Ollama failed to start within 15s" "فشل تشغيل Ollama خلال 15 ثانية"
    fi
  done
}
