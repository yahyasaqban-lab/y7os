#!/usr/bin/env python3
"""
Y7 OS Local Web Control Center (stdlib-only, hardened).

Security properties:
- Binds 127.0.0.1 by default (never 0.0.0.0 unless explicitly configured).
- Zero shell=True calls; collects telemetry via /proc, shutil, and local Ollama HTTP API.
- Strict CSP with per-request cryptographic nonces, X-Frame-Options: DENY, nosniff, no-store.
- Allow-listed HTTP methods (GET, POST), per-IP sliding-window rate limiting.
- HttpOnly/SameSite=Strict session cookie + HMAC-bound CSRF synchronizer token for mutations.
- Strict allow-list validation on model names; zero innerHTML/alert/confirm in frontend.
"""

from __future__ import annotations

import argparse
import collections
import hmac
import hashlib
import json
import logging
import os
import platform
import re
import secrets
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

logging.basicConfig(
    level=logging.INFO,
    format="[y7-web] %(levelname)s: %(message)s",
)
LOGGER = logging.getLogger("y7-web")

MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
ALLOWED_OLLAMA_HOSTS = ("http://127.0.0.1:11434", "http://localhost:11434")
MAX_BODY_BYTES = 16 * 1024
RATE_LIMIT_WINDOW_SEC = 60.0
RATE_LIMIT_MAX_REQ = 120
SESSION_TTL_SEC = 8 * 3600


def load_version() -> str:
    for candidate in (
        Path(__file__).resolve().parent.parent / "VERSION",
        Path("/etc/y7/VERSION"),
        Path("/usr/local/lib/y7os/VERSION"),
    ):
        try:
            if candidate.is_file():
                return candidate.read_text(encoding="utf-8").strip()
        except OSError:
            continue
    return "0.4.0"


def load_server_secret() -> bytes:
    env_secret = os.environ.get("Y7_WEB_SECRET", "").strip()
    if env_secret:
        return env_secret.encode("utf-8")
    # Ephemeral per-process CSPRNG secret for local single-instance dashboard.
    # TODO(security): For multi-instance or remote deployments, provide Y7_WEB_SECRET via KMS/env and terminate TLS.
    LOGGER.warning("Y7_WEB_SECRET not set; generating ephemeral instance-isolated session secret.")
    return secrets.token_bytes(32)


def get_ollama_base() -> str:
    raw = os.environ.get("Y7_OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")
    # Restrict outbound Ollama calls to localhost to prevent SSRF.
    if raw not in ALLOWED_OLLAMA_HOSTS:
        return "http://127.0.0.1:11434"
    return raw


class RateLimiter:
    """Thread-safe per-IP sliding-window rate limiter."""

    def __init__(self, max_requests: int = RATE_LIMIT_MAX_REQ, window_sec: float = RATE_LIMIT_WINDOW_SEC) -> None:
        self._max = max_requests
        self._window = window_sec
        self._lock = threading.Lock()
        self._hits: dict[str, collections.deque[float]] = collections.defaultdict(collections.deque)

    def allow(self, client_ip: str) -> bool:
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            q = self._hits[client_ip]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self._max:
                return False
            q.append(now)
            return True


class SessionStore:
    """In-memory expiring session store with HMAC-bound CSRF tokens."""

    def __init__(self, secret: bytes, ttl_sec: int = SESSION_TTL_SEC) -> None:
        self._secret = secret
        self._ttl = ttl_sec
        self._lock = threading.Lock()
        self._sessions: dict[str, float] = {}

    def create(self) -> str:
        sid = secrets.token_urlsafe(32)
        now = time.time()
        with self._lock:
            self._prune_locked(now)
            self._sessions[sid] = now + self._ttl
        return sid

    def is_valid(self, sid: str | None) -> bool:
        if not sid:
            return False
        now = time.time()
        with self._lock:
            exp = self._sessions.get(sid)
            if exp is None or exp < now:
                self._sessions.pop(sid, None)
                return False
            return True

    def csrf_token_for(self, sid: str) -> str:
        return hmac.new(self._secret, sid.encode("utf-8"), hashlib.sha256).hexdigest()

    def verify_csrf(self, sid: str | None, token: str | None) -> bool:
        if not sid or not token or not self.is_valid(sid):
            return False
        expected = self.csrf_token_for(sid)
        return hmac.compare_digest(expected, token)

    def _prune_locked(self, now: float) -> None:
        expired = [k for k, exp in self._sessions.items() if exp < now]
        for k in expired:
            del self._sessions[k]


def read_memory_stats() -> dict[str, Any]:
    meminfo = Path("/proc/meminfo")
    if meminfo.is_file():
        data: dict[str, int] = {}
        try:
            for line in meminfo.read_text(encoding="utf-8").splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[1].isdigit():
                    data[parts[0].rstrip(":")] = int(parts[1])
            total_kb = data.get("MemTotal", 0)
            avail_kb = data.get("MemAvailable", data.get("MemFree", 0))
            used_kb = max(total_kb - avail_kb, 0)
            pct = int(round((used_kb / total_kb) * 100)) if total_kb > 0 else 0
            return {
                "used_gb": round(used_kb / 1048576, 1),
                "total_gb": round(total_kb / 1048576, 1),
                "avail_gb": round(avail_kb / 1048576, 1),
                "percent": pct,
                "label": f"{used_kb / 1048576:.1f}/{total_kb / 1048576:.1f} GB",
            }
        except OSError:
            pass
    return {"used_gb": 0.0, "total_gb": 0.0, "avail_gb": 0.0, "percent": 0, "label": "N/A"}


def read_zram_stats() -> dict[str, Any]:
    swaps = Path("/proc/swaps")
    if swaps.is_file():
        try:
            total_kb = 0
            used_kb = 0
            for line in swaps.read_text(encoding="utf-8").splitlines()[1:]:
                cols = line.split()
                if len(cols) >= 4 and "zram" in cols[0]:
                    total_kb += int(cols[2])
                    used_kb += int(cols[3])
            if total_kb > 0:
                return {
                    "enabled": True,
                    "label": f"{used_kb // 1024}/{total_kb // 1024} MB",
                }
        except (OSError, ValueError):
            pass
    return {"enabled": False, "label": "Off"}


def read_disk_stats() -> dict[str, Any]:
    try:
        usage = shutil.disk_usage("/")
        used_gb = usage.used / (1024**3)
        total_gb = usage.total / (1024**3)
        pct = int(round((usage.used / usage.total) * 100)) if usage.total > 0 else 0
        return {
            "used_gb": round(used_gb, 1),
            "total_gb": round(total_gb, 1),
            "percent": pct,
            "label": f"{used_gb:.1f}/{total_gb:.1f} GB",
        }
    except OSError:
        return {"used_gb": 0.0, "total_gb": 0.0, "percent": 0, "label": "N/A"}


def read_uptime_label() -> str:
    uptime_path = Path("/proc/uptime")
    if uptime_path.is_file():
        try:
            secs = int(float(uptime_path.read_text(encoding="utf-8").split()[0]))
            days, rem = divmod(secs, 86400)
            hours, rem = divmod(rem, 3600)
            mins = rem // 60
            parts = []
            if days:
                parts.append(f"{days}d")
            if hours:
                parts.append(f"{hours}h")
            parts.append(f"{mins}m")
            return " ".join(parts)
        except (OSError, ValueError):
            pass
    return platform.system()


def query_ollama_models() -> tuple[bool, list[dict[str, Any]]]:
    url = f"{get_ollama_base()}/api/tags"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=2.0) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            models = []
            for item in payload.get("models", []):
                size_bytes = int(item.get("size", 0) or 0)
                models.append(
                    {
                        "name": str(item.get("name", "")),
                        "size_gb": round(size_bytes / (1024**3), 2),
                        "modified_at": str(item.get("modified_at", ""))[:19].replace("T", " "),
                    }
                )
            return True, models
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return False, []


def check_webui_up() -> bool:
    req = urllib.request.Request("http://127.0.0.1:3000", method="GET")
    try:
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            return 200 <= resp.status < 400
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def ollama_post_json(path: str, body: dict[str, Any], method: str = "POST", timeout: float = 30.0) -> tuple[bool, str]:
    url = f"{get_ollama_base()}{path}"
    encoded = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=encoded,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return (200 <= resp.status < 300), "ok"
    except urllib.error.HTTPError as exc:
        return False, f"Ollama returned HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, OSError):
        return False, "Ollama service unavailable"


def render_dashboard_html(nonce: str, csrf_token: str, version: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en" dir="ltr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width,initial-scale=1.0">
  <meta name="y7-csrf" content="{csrf_token}">
  <title>Y7 OS Control Center</title>
  <style nonce="{nonce}">
    :root {{
      --bg: #0b0f14;
      --surface: #131922;
      --surface-alt: #1b2432;
      --border: #2a374b;
      --accent: #38bdf8;
      --accent-2: #34d399;
      --warn: #fbbf24;
      --danger: #f87171;
      --text: #e6edf3;
      --muted: #8b9bb4;
    }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif;
      background: var(--bg);
      color: var(--text);
      min-height: 100vh;
      line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, #101827, #16243a);
      border-bottom: 1px solid var(--border);
      padding: 1.25rem 2rem;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 1rem;
    }}
    .brand h1 {{ font-size: 1.5rem; color: var(--accent); }}
    .brand p {{ font-size: 0.9rem; color: var(--muted); }}
    .controls {{ display: flex; gap: 0.6rem; align-items: center; }}
    button {{
      background: var(--surface-alt);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 0.45rem 0.9rem;
      border-radius: 6px;
      cursor: pointer;
      font-size: 0.88rem;
    }}
    button:hover {{ border-color: var(--accent); }}
    button.primary {{ background: #0369a1; border-color: #0284c7; }}
    button.danger {{ background: #7f1d1d; border-color: #991b1b; }}
    main {{ max-width: 1120px; margin: 0 auto; padding: 1.75rem 1.25rem; }}
    .stats {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 1rem;
      margin-bottom: 1.75rem;
    }}
    .stat {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
    }}
    .stat-label {{ font-size: 0.8rem; color: var(--muted); }}
    .stat-value {{ font-size: 1.35rem; font-weight: 700; margin-top: 0.3rem; }}
    .ok {{ color: var(--accent-2); }}
    .warn {{ color: var(--warn); }}
    .err {{ color: var(--danger); }}
    section {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.25rem;
      margin-bottom: 1.5rem;
    }}
    section h2 {{ font-size: 1.1rem; margin-bottom: 0.9rem; color: var(--accent); }}
    .pull-row {{ display: flex; gap: 0.6rem; flex-wrap: wrap; margin-bottom: 1rem; }}
    input[type="text"] {{
      flex: 1;
      min-width: 220px;
      background: var(--bg);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 0.5rem 0.75rem;
      font-size: 0.92rem;
    }}
    .toast {{
      padding: 0.65rem 0.9rem;
      border-radius: 6px;
      margin-bottom: 1rem;
      display: none;
      font-size: 0.9rem;
      background: var(--surface-alt);
      border: 1px solid var(--border);
    }}
    .toast.visible {{ display: block; }}
    table {{ width: 100%; border-collapse: collapse; font-size: 0.9rem; }}
    th, td {{ text-align: start; padding: 0.65rem 0.5rem; border-bottom: 1px solid var(--border); }}
    th {{ color: var(--muted); font-weight: 600; }}
    .tools-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
      gap: 0.85rem;
    }}
    .tool-card {{
      background: var(--surface-alt);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.85rem;
    }}
    .tool-card h3 {{ font-size: 0.95rem; color: var(--accent); margin-bottom: 0.25rem; }}
    .tool-card p {{ font-size: 0.82rem; color: var(--muted); margin-bottom: 0.5rem; }}
    code {{
      background: var(--bg);
      padding: 0.15rem 0.45rem;
      border-radius: 4px;
      font-size: 0.82rem;
    }}
    .modal-backdrop {{
      position: fixed;
      inset: 0;
      background: rgba(0, 0, 0, 0.7);
      display: none;
      align-items: center;
      justify-content: center;
      z-index: 50;
    }}
    .modal-backdrop.open {{ display: flex; }}
    .modal {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1.4rem;
      max-width: 400px;
      width: 90%;
    }}
    .modal p {{ margin: 0.75rem 0 1.15rem; color: var(--muted); }}
    .modal-actions {{ display: flex; justify-content: flex-end; gap: 0.6rem; }}
    footer {{ text-align: center; padding: 1.5rem; color: var(--muted); font-size: 0.82rem; }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1 id="title">Y7 OS Control Center</h1>
      <p id="subtitle">Local-first AI Linux Workstation (v{version})</p>
    </div>
    <div class="controls">
      <button id="lang-toggle" type="button">العربية</button>
      <button id="refresh-btn" type="button">Refresh</button>
    </div>
  </header>

  <main>
    <div id="toast" class="toast" role="status" aria-live="polite"></div>

    <div class="stats">
      <div class="stat"><div class="stat-label" id="lbl-ram">RAM</div><div class="stat-value ok" id="val-ram">-</div></div>
      <div class="stat"><div class="stat-label" id="lbl-zram">ZRAM</div><div class="stat-value" id="val-zram">-</div></div>
      <div class="stat"><div class="stat-label" id="lbl-disk">Disk</div><div class="stat-value" id="val-disk">-</div></div>
      <div class="stat"><div class="stat-label" id="lbl-ollama">Ollama</div><div class="stat-value" id="val-ollama">...</div></div>
      <div class="stat"><div class="stat-label" id="lbl-webui">Open WebUI</div><div class="stat-value" id="val-webui">...</div></div>
      <div class="stat"><div class="stat-label" id="lbl-uptime">Uptime</div><div class="stat-value" id="val-uptime">-</div></div>
    </div>

    <section>
      <h2 id="hdr-models">Installed Local Models</h2>
      <div class="pull-row">
        <input id="pull-input" type="text" placeholder="e.g. qwen2.5:3b, gemma3:4b, phi4-mini" autocomplete="off">
        <button id="pull-btn" class="primary" type="button">Pull Model</button>
      </div>
      <table>
        <thead>
          <tr>
            <th id="th-model">Model</th>
            <th id="th-size">Size</th>
            <th id="th-updated">Updated</th>
            <th id="th-actions">Action</th>
          </tr>
        </thead>
        <tbody id="models-body"></tbody>
      </table>
    </section>

    <section>
      <h2 id="hdr-tools">Y7 CLI Quick Reference</h2>
      <div class="tools-grid" id="tools-grid"></div>
    </section>
  </main>

  <div id="confirm-modal" class="modal-backdrop" role="dialog" aria-modal="true">
    <div class="modal">
      <h3 id="modal-title">Delete model?</h3>
      <p id="modal-text"></p>
      <div class="modal-actions">
        <button id="modal-cancel" type="button">Cancel</button>
        <button id="modal-confirm" class="danger" type="button">Delete</button>
      </div>
    </div>
  </div>

  <footer>Y7 OS v{version} &bull; Localhost-only &bull; MIT License</footer>

  <script nonce="{nonce}">
  (() => {{
    const csrfToken = document.querySelector('meta[name="y7-csrf"]').getAttribute('content');
    let currentLang = 'en';
    let pendingDeleteModel = null;

    const I18N = {{
      en: {{
        dir: 'ltr',
        langBtn: 'العربية',
        title: 'Y7 OS Control Center',
        subtitle: 'Local-first AI Linux Workstation (v{version})',
        refresh: 'Refresh',
        ram: 'RAM', zram: 'ZRAM', disk: 'Disk', ollama: 'Ollama', webui: 'Open WebUI', uptime: 'Uptime',
        modelsHdr: 'Installed Local Models',
        pullBtn: 'Pull Model',
        thModel: 'Model', thSize: 'Size', thUpdated: 'Updated', thActions: 'Action',
        toolsHdr: 'Y7 CLI Quick Reference',
        running: 'Running', stopped: 'Stopped',
        noModels: 'No models installed yet. Pull qwen2.5:3b above to get started.',
        deleteBtn: 'Delete', cancelBtn: 'Cancel', modalTitle: 'Delete Model',
        modalConfirmText: (m) => `Remove local model "${{m}}"? You can re-download it later.`,
        pullStarted: (m) => `Pulled model "${{m}}" successfully.`,
        deletedMsg: (m) => `Deleted model "${{m}}".`,
        invalidModel: 'Enter a valid model tag (e.g. qwen2.5:3b).',
        tools: [
          ['y7 ai', 'Auto-selects best model for your RAM', 'y7 ai "explain linux"'],
          ['y7 models', 'List, recommend, download & remove models', 'y7 models recommend'],
          ['y7 rag', 'Local document Q&A with Ollama embeddings', 'y7 rag query "summary"'],
          ['y7 doctor', 'Diagnose RAM, ZRAM, Ollama & Docker health', 'y7 doctor'],
          ['y7 status', 'Terminal system & AI resource monitor', 'y7 status'],
          ['y7 serve', 'Manage Ollama API & Open WebUI container', 'y7 serve webui']
        ]
      }},
      ar: {{
        dir: 'rtl',
        langBtn: 'English',
        title: 'لوحة تحكم Y7 OS',
        subtitle: 'محطة ذكاء اصطناعي محلية للينكس (v{version})',
        refresh: 'تحديث',
        ram: 'الذاكرة', zram: 'ضغط ZRAM', disk: 'القرص', ollama: 'Ollama', webui: 'واجهة المحادثة', uptime: 'وقت التشغيل',
        modelsHdr: 'النماذج المحلية المثبتة',
        pullBtn: 'تحميل نموذج',
        thModel: 'النموذج', thSize: 'الحجم', thUpdated: 'آخر تحديث', thActions: 'إجراء',
        toolsHdr: 'أوامر Y7 السريعة',
        running: 'يعمل', stopped: 'متوقف',
        noModels: 'لا توجد نماذج مثبتة بعد. حمّل qwen2.5:3b للبدء.',
        deleteBtn: 'حذف', cancelBtn: 'إلغاء', modalTitle: 'حذف النموذج',
        modalConfirmText: (m) => `هل تريد حذف النموذج المحلي "${{m}}"؟`,
        pullStarted: (m) => `تم تحميل النموذج "${{m}}" بنجاح.`,
        deletedMsg: (m) => `تم حذف النموذج "${{m}}".`,
        invalidModel: 'أدخل اسم نموذج صالح (مثل qwen2.5:3b).',
        tools: [
          ['y7 ai', 'يختار أفضل نموذج تلقائياً حسب الذاكرة', 'y7 ai --lang ar "مرحباً"'],
          ['y7 models', 'عرض وتحميل وتوصية النماذج', 'y7 models recommend'],
          ['y7 rag', 'البحث الذكي في مستنداتك محلياً', 'y7 rag query "ملخص"'],
          ['y7 doctor', 'تشخيص صحة النظام والخدمات', 'y7 doctor'],
          ['y7 status', 'مراقبة الموارد في الطرفية', 'y7 status --lang ar'],
          ['y7 serve', 'إدارة خادم API و Open WebUI', 'y7 serve webui']
        ]
      }}
    }};

    function showToast(message) {{
      const el = document.getElementById('toast');
      el.textContent = message;
      el.classList.add('visible');
      window.setTimeout(() => el.classList.remove('visible'), 5000);
    }}

    function renderTools() {{
      const t = I18N[currentLang];
      const grid = document.getElementById('tools-grid');
      grid.replaceChildren();
      for (const [name, desc, cmd] of t.tools) {{
        const card = document.createElement('div');
        card.className = 'tool-card';
        const h3 = document.createElement('h3');
        h3.textContent = name;
        const p = document.createElement('p');
        p.textContent = desc;
        const code = document.createElement('code');
        code.textContent = cmd;
        card.appendChild(h3);
        card.appendChild(p);
        card.appendChild(code);
        grid.appendChild(card);
      }}
    }}

    function applyLanguage() {{
      const t = I18N[currentLang];
      document.documentElement.lang = currentLang;
      document.documentElement.dir = t.dir;
      document.getElementById('lang-toggle').textContent = t.langBtn;
      document.getElementById('title').textContent = t.title;
      document.getElementById('subtitle').textContent = t.subtitle;
      document.getElementById('refresh-btn').textContent = t.refresh;
      document.getElementById('lbl-ram').textContent = t.ram;
      document.getElementById('lbl-zram').textContent = t.zram;
      document.getElementById('lbl-disk').textContent = t.disk;
      document.getElementById('lbl-ollama').textContent = t.ollama;
      document.getElementById('lbl-webui').textContent = t.webui;
      document.getElementById('lbl-uptime').textContent = t.uptime;
      document.getElementById('hdr-models').textContent = t.modelsHdr;
      document.getElementById('pull-btn').textContent = t.pullBtn;
      document.getElementById('th-model').textContent = t.thModel;
      document.getElementById('th-size').textContent = t.thSize;
      document.getElementById('th-updated').textContent = t.thUpdated;
      document.getElementById('th-actions').textContent = t.thActions;
      document.getElementById('hdr-tools').textContent = t.toolsHdr;
      document.getElementById('modal-title').textContent = t.modalTitle;
      document.getElementById('modal-cancel').textContent = t.cancelBtn;
      document.getElementById('modal-confirm').textContent = t.deleteBtn;
      renderTools();
    }}

    function openDeleteModal(modelName) {{
      pendingDeleteModel = modelName;
      document.getElementById('modal-text').textContent = I18N[currentLang].modalConfirmText(modelName);
      document.getElementById('confirm-modal').classList.add('open');
    }}

    function closeDeleteModal() {{
      pendingDeleteModel = null;
      document.getElementById('confirm-modal').classList.remove('open');
    }}

    function renderModels(models) {{
      const tbody = document.getElementById('models-body');
      const t = I18N[currentLang];
      tbody.replaceChildren();
      if (!models || models.length === 0) {{
        const tr = document.createElement('tr');
        const td = document.createElement('td');
        td.colSpan = 4;
        td.textContent = t.noModels;
        tr.appendChild(td);
        tbody.appendChild(tr);
        return;
      }}
      for (const m of models) {{
        const tr = document.createElement('tr');
        const tdName = document.createElement('td');
        tdName.textContent = m.name;
        const tdSize = document.createElement('td');
        tdSize.textContent = `${{m.size_gb}} GB`;
        const tdUpd = document.createElement('td');
        tdUpd.textContent = m.modified_at || '-';
        const tdAct = document.createElement('td');
        const delBtn = document.createElement('button');
        delBtn.type = 'button';
        delBtn.className = 'danger';
        delBtn.textContent = t.deleteBtn;
        delBtn.addEventListener('click', () => openDeleteModal(m.name));
        tdAct.appendChild(delBtn);
        tr.appendChild(tdName);
        tr.appendChild(tdSize);
        tr.appendChild(tdUpd);
        tr.appendChild(tdAct);
        tbody.appendChild(tr);
      }}
    }}

    async function fetchStatus() {{
      try {{
        const res = await fetch('/api/status', {{ credentials: 'same-origin' }});
        if (!res.ok) return;
        const d = await res.json();
        const t = I18N[currentLang];
        document.getElementById('val-ram').textContent = d.ram.label;
        document.getElementById('val-zram').textContent = d.zram.label;
        document.getElementById('val-disk').textContent = d.disk.label;
        document.getElementById('val-uptime').textContent = d.uptime;
        const oEl = document.getElementById('val-ollama');
        oEl.textContent = d.ollama ? t.running : t.stopped;
        oEl.className = 'stat-value ' + (d.ollama ? 'ok' : 'err');
        const wEl = document.getElementById('val-webui');
        wEl.textContent = d.webui ? t.running : t.stopped;
        wEl.className = 'stat-value ' + (d.webui ? 'ok' : 'warn');
        renderModels(d.models);
      }} catch (_err) {{}}
    }}

    async function postAction(endpoint, payload, onSuccessMsg) {{
      const res = await fetch(endpoint, {{
        method: 'POST',
        credentials: 'same-origin',
        headers: {{
          'Content-Type': 'application/json',
          'X-Y7-CSRF-Token': csrfToken
        }},
        body: JSON.stringify(payload)
      }});
      const data = await res.json().catch(() => ({{}}));
      if (res.ok && data.ok) {{
        showToast(onSuccessMsg);
        fetchStatus();
      }} else {{
        showToast(data.error || 'Request failed');
      }}
    }}

    document.getElementById('lang-toggle').addEventListener('click', () => {{
      currentLang = currentLang === 'en' ? 'ar' : 'en';
      applyLanguage();
      fetchStatus();
    }});
    document.getElementById('refresh-btn').addEventListener('click', fetchStatus);
    document.getElementById('pull-btn').addEventListener('click', async () => {{
      const input = document.getElementById('pull-input');
      const name = input.value.trim();
      if (!name) {{
        showToast(I18N[currentLang].invalidModel);
        return;
      }}
      await postAction('/api/models/pull', {{ model: name }}, I18N[currentLang].pullStarted(name));
      input.value = '';
    }});
    document.getElementById('modal-cancel').addEventListener('click', closeDeleteModal);
    document.getElementById('modal-confirm').addEventListener('click', async () => {{
      if (!pendingDeleteModel) return;
      const target = pendingDeleteModel;
      closeDeleteModal();
      await postAction('/api/models/delete', {{ model: target }}, I18N[currentLang].deletedMsg(target));
    }});

    applyLanguage();
    fetchStatus();
    window.setInterval(fetchStatus, 10000);
  }})();
  </script>
</body>
</html>
"""


def make_handler(sessions: SessionStore, limiter: RateLimiter, version: str, bind_host: str, bind_port: int):
    expected_hosts = {
        f"{bind_host}:{bind_port}",
        f"localhost:{bind_port}",
        f"127.0.0.1:{bind_port}",
    }

    class Y7WebHandler(BaseHTTPRequestHandler):
        server_version = "Y7Web"
        sys_version = ""

        def _send_security_headers(self, nonce: str | None = None) -> None:
            if nonce:
                csp = (
                    f"default-src 'self'; "
                    f"script-src 'self' 'nonce-{nonce}'; "
                    f"style-src 'self' 'nonce-{nonce}'; "
                    f"connect-src 'self'; img-src 'self' data:; "
                    f"object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
                )
            else:
                csp = "default-src 'none'; frame-ancestors 'none'"
            self.send_header("Content-Security-Policy", csp)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header("Cache-Control", "no-store")

        def _get_session_id(self) -> str | None:
            raw = self.headers.get("Cookie", "")
            if not raw:
                return None
            cookie = SimpleCookie()
            try:
                cookie.load(raw)
            except Exception:
                return None
            morsel = cookie.get("y7_session")
            return morsel.value if morsel else None

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self._send_security_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _check_rate_limit(self) -> bool:
            client_ip = self.client_address[0] if self.client_address else "unknown"
            if not limiter.allow(client_ip):
                self._send_json(429, {"ok": False, "error": "Rate limit exceeded"})
                return False
            return True

        def _check_origin(self) -> bool:
            host = self.headers.get("Host", "")
            if host and host not in expected_hosts:
                return False
            origin = self.headers.get("Origin", "")
            if origin:
                allowed_origins = {f"http://{h}" for h in expected_hosts} | {f"https://{h}" for h in expected_hosts}
                if origin not in allowed_origins:
                    return False
            return True

        def do_GET(self) -> None:
            if not self._check_rate_limit():
                return

            if self.path == "/api/health":
                self._send_json(200, {"ok": True, "version": version})
                return

            if self.path == "/api/status":
                sid = self._get_session_id()
                if not sessions.is_valid(sid):
                    self._send_json(401, {"ok": False, "error": "Authentication required"})
                    return
                ollama_up, models = query_ollama_models()
                payload = {
                    "version": version,
                    "ram": read_memory_stats(),
                    "zram": read_zram_stats(),
                    "disk": read_disk_stats(),
                    "uptime": read_uptime_label(),
                    "ollama": ollama_up,
                    "webui": check_webui_up(),
                    "models": models,
                }
                self._send_json(200, payload)
                return

            if self.path in ("/", "/index.html"):
                sid = self._get_session_id()
                set_cookie = False
                if not sessions.is_valid(sid):
                    sid = sessions.create()
                    set_cookie = True
                assert sid is not None
                nonce = secrets.token_urlsafe(16)
                csrf = sessions.csrf_token_for(sid)
                html = render_dashboard_html(nonce=nonce, csrf_token=csrf, version=version).encode("utf-8")
                self.send_response(200)
                self._send_security_headers(nonce=nonce)
                if set_cookie:
                    # TODO(security): Localhost dashboard runs over plain HTTP; add Secure & __Host- prefix when behind HTTPS reverse proxy.
                    self.send_header(
                        "Set-Cookie",
                        f"y7_session={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_TTL_SEC}",
                    )
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(html)))
                self.end_headers()
                self.wfile.write(html)
                return

            self._send_json(404, {"ok": False, "error": "Not found"})

        def do_POST(self) -> None:
            if not self._check_rate_limit():
                return

            if not self._check_origin():
                self._send_json(403, {"ok": False, "error": "Forbidden origin"})
                return

            sid = self._get_session_id()
            csrf_hdr = self.headers.get("X-Y7-CSRF-Token", "")
            if not sessions.verify_csrf(sid, csrf_hdr):
                self._send_json(403, {"ok": False, "error": "Invalid session or CSRF token"})
                return

            try:
                content_len = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._send_json(400, {"ok": False, "error": "Invalid Content-Length"})
                return

            if content_len <= 0 or content_len > MAX_BODY_BYTES:
                self._send_json(400, {"ok": False, "error": "Invalid request body size"})
                return

            raw_body = self.rfile.read(content_len)
            try:
                body = json.loads(raw_body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(400, {"ok": False, "error": "Malformed JSON"})
                return

            model = str(body.get("model", "")).strip()
            if not MODEL_NAME_RE.match(model):
                self._send_json(400, {"ok": False, "error": "Invalid model name"})
                return

            if self.path == "/api/models/pull":
                ok, msg = ollama_post_json("/api/pull", {"name": model, "stream": False}, method="POST", timeout=300.0)
                self._send_json(200 if ok else 502, {"ok": ok, "message": msg})
                return

            if self.path == "/api/models/delete":
                ok, msg = ollama_post_json("/api/delete", {"name": model}, method="DELETE", timeout=30.0)
                self._send_json(200 if ok else 502, {"ok": ok, "message": msg})
                return

            self._send_json(404, {"ok": False, "error": "Not found"})

        # Reject all non-allow-listed HTTP methods explicitly
        def _method_not_allowed(self) -> None:
            self._send_json(405, {"ok": False, "error": "Method not allowed"})

        do_PUT = _method_not_allowed
        do_DELETE = _method_not_allowed
        do_PATCH = _method_not_allowed
        do_TRACE = _method_not_allowed
        do_OPTIONS = _method_not_allowed

        def log_message(self, fmt: str, *args: Any) -> None:
            LOGGER.info("%s - %s", self.client_address[0], fmt % args)

    return Y7WebHandler


def create_server(host: str = "127.0.0.1", port: int = 9090) -> ThreadingHTTPServer:
    if not (0 <= port <= 65535):
        raise ValueError(f"Invalid port: {port}")
    version = load_version()
    sessions = SessionStore(load_server_secret())
    limiter = RateLimiter()
    handler = make_handler(sessions, limiter, version, host, port)

    class ReusableThreadingHTTPServer(ThreadingHTTPServer):
        allow_reuse_address = True

    return ReusableThreadingHTTPServer((host, port), handler)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Y7 OS Local Web Control Center")
    parser.add_argument("--host", default=os.environ.get("Y7_WEB_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("Y7_WEB_PORT", "9090")))
    args = parser.parse_args(argv)

    if args.port < 1 or args.port > 65535:
        LOGGER.error("Port must be between 1 and 65535")
        return 1

    if args.host not in ("127.0.0.1", "localhost", "::1"):
        LOGGER.warning("Binding to non-loopback address (%s). Place behind TLS reverse proxy!", args.host)

    server = create_server(host=args.host, port=args.port)
    LOGGER.info("Y7 OS Control Center running at http://%s:%d", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        LOGGER.info("Shutting down...")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
