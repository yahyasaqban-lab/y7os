# ANOLISA → Y7 OS Integration
*Generated: 2026-05-29*

Components ported from [Alibaba's ANOLISA](https://github.com/alibaba/ANOLISA) into [Y7 OS](https://github.com/yahyasaqban-lab/y7os).

## Built Components (67 MB total)

| Component | File | Size | Source |
|-----------|------|------|--------|
| Agent Memory MCP | `bin/agent-memory` | 11 MB | `src/agent-memory/` |
| Agent Sec Core | `lib/agent_sec_cli-*.whl` | 436 KB | `src/agent-sec-core/` |
| AgentSight eBPF | `bin/agentsight` | 29 MB | `src/agentsight/` |
| Copilot Shell → y7-shell | `bin/y7-shell` | 17 MB | `src/copilot-shell/` |
| Token-Less | `bin/tokenless` | 4.4 MB | `src/tokenless/` |
| ws-ckpt snapshots | `bin/ws-ckpt` | 6.9 MB | `src/ws-ckpt/` |

## All 6 ANOLISA Components Ported ✅

## Arabic OS Skills

20 skills translated under `skills-ar/` — covers AI, DevOps, system-admin, and general skills.

## Quick Install

```bash
# Binaries
sudo cp bin/* /usr/local/bin/

# Agent Sec Core (Python)
pip install lib/agent_sec_cli-0.5.0-cp311-cp311-manylinux_2_34_x86_64.whl

# Arabic skills
cp -r skills-ar/* /opt/y7/skills/
```


