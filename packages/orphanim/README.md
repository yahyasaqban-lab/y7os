
**AI-powered security research agent.** Inspired by's advanced security models — aims to automate vulnerability discovery, reverse engineering, fuzzing, and exploit development.


## What it does

Orphanim is a terminal agent with security-specific tools:

- **Source code analysis** — hunts for vulnerabilities in codebases
- **Binary reverse engineering** — disassembly, strings, symbol analysis
- **Security mitigation checks** — PIE, NX, RELRO, stack canary
- **Fuzzing orchestration** — AFL or built-in random fuzzing
- **Network scanning** — port scans using nc or raw sockets
- **Syscall tracing** — strace integration
- **String analysis** — automated extraction and categorization

## 🛡️ Built-in Security Guardrails

Orphanim has **hard-coded safety gates** to prevent accidental credential leaks:

| Gate | What it does |
|------|-------------|
| **Write gate** | Auto-scans file content for secrets before writing. Blocks hardcoded passwords, API keys, tokens, and private keys. |
| **Read gate** | Redacts credentials from output automatically. Blocks `.env` files entirely. |
| **Bash gate** | Blocks dangerous commands (`git push`, `git commit`, `rm -rf`, `chmod 777`). |
| **Prompt gate** | System prompt instructs the agent to never output, hardcode, or commit secrets. |
| **Done gate** | Forces a self-audit check before every "DONE" signal. |

## Usage

```bash
# Single task
orphanim "Analyze this binary for vulnerabilities"

# Interactive
orphanim -i
```

## Models

| Backend | Env Var |
|---------|---------|
| DeepSeek | `DEEPSEEK_API_KEY` |
| OpenRouter | `OPENROUTER_API_KEY` |
| Ollama (local) | Auto-detect |
