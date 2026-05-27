# CLI Reference

Complete reference for Y7 OS command-line tools.

---

## y7-ai

Interactive AI chat and single-query mode.

### Usage

```bash
y7-ai [OPTIONS] [QUERY]
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--model`, `-m` | Model to use | auto-detected |
| `--system`, `-s` | System prompt | none |
| `--lang`, `-l` | Language (en/ar) | en |
| `--temp`, `-t` | Temperature (0.0-2.0) | 0.7 |
| `--format`, `-f` | Output format (text/json) | text |
| `--no-stream` | Disable streaming output | streaming on |
| `--help`, `-h` | Show help | |
| `--version`, `-v` | Show version | |

### Examples

```bash
# Interactive chat
y7-ai

# Single question
y7-ai "what is kubernetes?"

# With specific model
y7-ai -m llama3.1:8b "explain docker"

# Arabic mode
y7-ai --lang ar "ما هو الذكاء الاصطناعي؟"

# Custom system prompt
y7-ai -s "You are a Python expert" "how to read a CSV file?"

# Pipe input
cat code.py | y7-ai "review this code"

# JSON output
y7-ai -f json "list 3 Linux distros"

# Low creativity (precise answers)
y7-ai -t 0.1 "what is 2+2?"

# High creativity
y7-ai -t 1.5 "write a haiku about code"
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `Y7_MODEL` | Default model |
| `Y7_LANG` | Default language |
| `OLLAMA_HOST` | Ollama server URL |

---

## y7-models

Model management tool.

### Usage

```bash
y7-models <command> [OPTIONS]
```

### Commands

| Command | Description |
|---------|-------------|
| `list` | List downloaded models |
| `recommend` | Suggest best model for your RAM |
| `download <model>` | Download a model |
| `remove <model>` | Delete a model |
| `search <query>` | Search available models |
| `info <model>` | Show model details |
| `update` | Update model list |

### Examples

```bash
# List downloaded models
y7-models list

# Get RAM-based recommendation
y7-models recommend

# Download a model
y7-models download qwen2.5:7b

# Download specific quantization
y7-models download llama3.1:8b-q4_0

# Remove a model
y7-models remove tinyllama

# Search for code models
y7-models search code

# Show model info
y7-models info phi3:mini
```

### Model Naming

Models use the format: `name:variant`

- `llama3.1:8b` — Llama 3.1, 8 billion parameters
- `phi3:mini` — Phi-3, mini variant
- `qwen2.5:7b-q4` — Qwen 2.5, 7B parameters, Q4 quantization

### Quantization Guide

| Suffix | Size | Quality | Speed |
|--------|------|---------|-------|
| (none) | Large | Best | Slow |
| `-q8` | Medium | Great | Medium |
| `-q5` | Small | Good | Fast |
| `-q4` | Tiny | OK | Fastest |

---

## y7-status

System status dashboard.

### Usage

```bash
y7-status [OPTIONS]
```

### Options

| Option | Description | Default |
|--------|-------------|---------|
| `--compact`, `-c` | Compact single-line output | full |
| `--watch`, `-w` | Continuous update mode | off |
| `--json`, `-j` | JSON output | off |
| `--lang`, `-l` | Language (en/ar) | en |

### Examples

```bash
# Full status
y7-status

# Compact mode
y7-status --compact

# Watch mode (updates every 2s)
y7-status --watch

# JSON for scripting
y7-status --json | jq '.ram_used'

# Arabic
y7-status --lang ar
```

### Output Sections

1. **System** — Hostname, uptime, kernel
2. **Resources** — CPU, RAM, disk usage
3. **AI Stack** — Ollama status, loaded models
4. **Services** — Docker, Open WebUI, first-boot
5. **Network** — IP addresses, connectivity

---

## y7-bench

AI inference benchmarking tool. Measures LLM performance on your hardware — tokens/sec, memory usage, load time, and overall score.

### Usage

```bash
y7-bench [OPTIONS]
```

### Options

| Option | Description |
|--------|-------------|
| `--quick` | Quick benchmark (default) — tests 1 model with 3 prompts |
| `--full` | Full benchmark — tests all installed models with 5 prompts each |
| `--model <name>` | Test a specific model (e.g. `--model llama3.2`) |
| `--prompts <N>` | Number of test prompts to run (default: 3 quick, 5 full) |
| `--save` | Save results to `~/.y7os/benchmarks/` as JSON |
| `--json` | Output results as JSON (for scripting/automation) |
| `--lang ar` | Arabic interface |
| `--help, -h` | Show help |
| `--version, -v` | Show version |

### What's Measured

- **Tokens/sec** — inference speed
- **Load time** — model loading latency (ms)
- **Memory delta** — RAM consumed by the model (MB)
- **Overall Score** — weighted: 40% speed + 20% load + 20% memory + 20% output quality

### Examples

```bash
# Quick benchmark (default model, 3 prompts)
y7-bench

# Full benchmark (all models, 5 prompts)
y7-bench --full

# Test specific model with 10 prompts
y7-bench --model phi3:mini --prompts 10

# Full benchmark, save results as JSON
y7-bench --full --save --json

# Compare models programmatically
y7-bench --full --json | jq '.summary'
```

### Output

#### Terminal (default)
```
═══ Y7 OS AI Benchmark v1.0.0 ═══

System Information:
  CPU:                 Intel i7-1165G7 (8 cores)
  RAM:                 16G (free: 12G)
  GPU:                 Iris Xe Graphics

Testing Model: llama3.2
  ⏳ Loading model...
  ✓ Loaded in 1200ms
  Prompt 1/3: Explain recursion with Python...
  Prompt 2/3: Write a bash one-liner...
  Prompt 3/3: What is a thread vs process...

Results:
  Tokens/sec:          45.2 tokens/sec
  Total Time:          2100ms avg (per prompt)
  Tokens Generated:    285 (3 prompts)
  Load Time:           1200ms avg
  Memory Used:         512MB avg delta
  Score:               78.5/100
```

#### JSON (`--json`)
```json
{
  "version": "1.0.0",
  "mode": "quick",
  "timestamp": "2026-05-27T22:00:00+03:00",
  "system": {
    "cpu": "Intel i7-1165G7",
    "cores": 8,
    "ram_total": "16G",
    "gpu": "Iris Xe Graphics"
  },
  "results": [{
    "model": "llama3.2",
    "tokens_per_sec": 45.2,
    "load_time_ms": 1200,
    "memory_delta_mb": 512,
    "total_tokens": 285,
    "prompts_run": 3,
    "score": 78.5
  }],
  "summary": {
    "duration_seconds": 18,
    "fastest_model": "llama3.2",
    "fastest_tps": 45.2,
    "best_overall": "llama3.2",
    "best_score": 78.5
  }
}
```

---

## y7-install

On-demand tool installer.

### Usage

```bash
y7-install <tool>
```

### Available Tools

```bash
y7-install vllm          # High-throughput serving
y7-install jupyter       # JupyterLab
y7-install tabby         # Self-hosted Copilot
y7-install librechat     # Multi-provider UI
y7-install anythingllm   # Document chat
y7-install mergekit      # Model merging
```

### Examples

```bash
# Install JupyterLab
y7-install jupyter

# List available tools
y7-install --list
```

---

## Ollama (Direct)

Y7 OS includes Ollama. You can use it directly:

```bash
# Run a model
ollama run llama3.1:8b

# Pull a model
ollama pull mistral:7b

# List models
ollama list

# Remove a model
ollama rm tinyllama

# Model info
ollama show phi3:mini

# Serve API (already running as service)
ollama serve

# API endpoint
curl http://localhost:11434/api/generate -d '{
  "model": "phi3:mini",
  "prompt": "Hello"
}'
```

---

## Docker Commands

Common Docker operations:

```bash
# List containers
docker ps

# Restart Open WebUI
docker restart open-webui

# View logs
docker logs -f open-webui

# Stop all containers
docker stop $(docker ps -q)

# Pull latest Open WebUI
docker pull ghcr.io/open-webui/open-webui:main
```

---

## Aliases

Pre-configured in `~/.bashrc`:

```bash
ai        → y7-ai
models    → y7-models
status    → y7-status

# Enhanced CLI
ls        → exa --icons
ll        → exa -la --icons
cat       → bat
grep      → rg
find      → fd
```

---

## Configuration

### Y7 OS Config

```bash
~/.config/y7os/config.yaml
```

### Ollama Config

```bash
# Service config
/etc/systemd/system/ollama.service

# Model storage
~/.ollama/models/
```

### Environment

Add to `~/.bashrc`:

```bash
export Y7_MODEL="qwen2.5:7b"
export Y7_LANG="ar"
export OLLAMA_HOST="http://localhost:11434"
```

---

*Y7 OS v0.2.6 — CLI Reference*
