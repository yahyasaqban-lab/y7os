#!/usr/bin/env bash
# Y7 OS Login MOTD — displays concise system & AI status on interactive shells
[[ $- == *i* ]] || return 0

Y7_VER="0.4.0"
[[ -r /etc/y7/VERSION ]] && Y7_VER="$(tr -d '[:space:]' < /etc/y7/VERSION)"

RAM="$(free -h 2>/dev/null | awk '/^Mem:/{print $3"/"$2}')"
DISK="$(df -h / 2>/dev/null | awk 'NR==2{print $3"/"$2}')"
UP="$(uptime -p 2>/dev/null | sed 's/^up //' || echo "n/a")"

O="OFF"; D="OFF"
curl -fsS --max-time 1 http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && O="ON"
curl -fsS --max-time 1 http://127.0.0.1:3000 >/dev/null 2>&1 && D="ON"

cat <<MOTD

  Y7 OS v${Y7_VER} — Local-First AI Linux
  RAM: ${RAM:-n/a} | Disk: ${DISK:-n/a} | Up: ${UP}
  Ollama: ${O} | Open WebUI: ${D}
  CLI: y7 status | y7 ai | y7 models | y7 doctor
  Web: http://127.0.0.1:3000 (Chat) | http://127.0.0.1:9090 (Dashboard)

MOTD
