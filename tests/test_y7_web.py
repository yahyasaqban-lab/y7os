#!/usr/bin/env python3
"""Security & functional unit tests for lib/y7_web_server.py (strictly on 127.0.0.1)."""

from __future__ import annotations

import http.client
import json
import re
import sys
import threading
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "lib"))

import y7_web_server as web  # noqa: E402


class TestY7WebSecurityAndApi(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sessions = web.SessionStore(b"test-only-ephemeral-key-32-bytes!")
        cls.limiter = web.RateLimiter(max_requests=200, window_sec=60.0)
        cls.server = web.create_server(host="127.0.0.1", port=0)
        cls.port = cls.server.server_address[1]
        # Replace handler with bound port so Host/Origin validation matches ephemeral port
        cls.server.RequestHandlerClass = web.make_handler(
            cls.sessions, cls.limiter, web.load_version(), "127.0.0.1", cls.port
        )
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _req(
        self,
        method: str,
        path: str,
        headers: dict[str, str] | None = None,
        body: bytes | None = None,
    ) -> tuple[int, dict[str, str], bytes]:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            resp = conn.getresponse()
            data = resp.read()
            hdrs = {k.lower(): v for k, v in resp.getheaders()}
            return resp.status, hdrs, data
        finally:
            conn.close()

    def _bootstrap_session(self) -> tuple[str, str, str]:
        status, hdrs, body = self._req("GET", "/")
        self.assertEqual(status, 200)
        cookie_hdr = hdrs.get("set-cookie", "")
        self.assertIn("HttpOnly", cookie_hdr)
        self.assertIn("SameSite=Strict", cookie_hdr)
        m_cookie = re.search(r"y7_session=([^;]+)", cookie_hdr)
        self.assertIsNotNone(m_cookie)
        html = body.decode("utf-8")
        m_csrf = re.search(r'<meta name="y7-csrf" content="([0-9a-f]+)">', html)
        self.assertIsNotNone(m_csrf)
        assert m_cookie and m_csrf
        return f"y7_session={m_cookie.group(1)}", m_csrf.group(1), html

    def test_security_headers_and_no_unsafe_dom_sinks(self) -> None:
        status, hdrs, body = self._req("GET", "/")
        self.assertEqual(status, 200)
        self.assertEqual(hdrs.get("x-content-type-options"), "nosniff")
        self.assertEqual(hdrs.get("x-frame-options"), "DENY")
        self.assertEqual(hdrs.get("referrer-policy"), "no-referrer")
        self.assertEqual(hdrs.get("cache-control"), "no-store")
        self.assertIn("camera=()", hdrs.get("permissions-policy", ""))

        csp = hdrs.get("content-security-policy", "")
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("object-src 'none'", csp)
        self.assertNotIn("unsafe-inline", csp)
        self.assertNotIn("unsafe-eval", csp)

        m_nonce = re.search(r"'nonce-([^']+)'", csp)
        self.assertIsNotNone(m_nonce)
        html = body.decode("utf-8")
        assert m_nonce
        self.assertIn(f'<script nonce="{m_nonce.group(1)}">', html)

        # Ensure zero unsafe DOM manipulation or native alert/confirm dialogs
        for forbidden in ("innerHTML", "outerHTML", "document.write", "insertAdjacentHTML", "alert(", "confirm(", "prompt(", "localStorage"):
            self.assertNotIn(forbidden, html)

    def test_health_endpoint(self) -> None:
        status, _, body = self._req("GET", "/api/health")
        self.assertEqual(status, 200)
        payload = json.loads(body.decode("utf-8"))
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["version"], web.load_version())

    def test_status_requires_valid_session(self) -> None:
        status, _, _ = self._req("GET", "/api/status")
        self.assertEqual(status, 401)

        cookie, _, _ = self._bootstrap_session()
        status, _, body = self._req("GET", "/api/status", headers={"Cookie": cookie})
        self.assertEqual(status, 200)
        payload = json.loads(body.decode("utf-8"))
        self.assertIn("ram", payload)
        self.assertIn("disk", payload)
        self.assertIn("zram", payload)
        self.assertIn("models", payload)

    def test_csrf_and_origin_enforcement(self) -> None:
        cookie, csrf, _ = self._bootstrap_session()
        payload = json.dumps({"model": "qwen2.5:3b"}).encode("utf-8")

        # Missing CSRF token -> 403
        status, _, _ = self._req(
            "POST",
            "/api/models/pull",
            headers={"Cookie": cookie, "Content-Type": "application/json"},
            body=payload,
        )
        self.assertEqual(status, 403)

        # Wrong CSRF token -> 403
        status, _, _ = self._req(
            "POST",
            "/api/models/pull",
            headers={
                "Cookie": cookie,
                "Content-Type": "application/json",
                "X-Y7-CSRF-Token": "0" * 64,
            },
            body=payload,
        )
        self.assertEqual(status, 403)

        # Cross-site Origin -> 403
        status, _, _ = self._req(
            "POST",
            "/api/models/pull",
            headers={
                "Cookie": cookie,
                "Content-Type": "application/json",
                "X-Y7-CSRF-Token": csrf,
                "Origin": "https://evil.example",
            },
            body=payload,
        )
        self.assertEqual(status, 403)

    def test_model_name_validation_blocks_injection(self) -> None:
        cookie, csrf, _ = self._bootstrap_session()
        for bad_model in ("", "../etc/passwd", "qwen; rm -rf /", "model with spaces", "-flag"):
            status, _, body = self._req(
                "POST",
                "/api/models/pull",
                headers={
                    "Cookie": cookie,
                    "Content-Type": "application/json",
                    "X-Y7-CSRF-Token": csrf,
                },
                body=json.dumps({"model": bad_model}).encode("utf-8"),
            )
            self.assertEqual(status, 400, f"Expected 400 for {bad_model!r}, got {status} ({body!r})")

    def test_disallowed_http_methods_return_405(self) -> None:
        for method in ("PUT", "DELETE", "PATCH", "TRACE"):
            status, _, _ = self._req(method, "/api/health")
            self.assertEqual(status, 405, f"Method {method} should be rejected with 405")

    def test_rate_limiter_enforces_limit(self) -> None:
        rl = web.RateLimiter(max_requests=3, window_sec=60.0)
        self.assertTrue(rl.allow("127.0.0.1"))
        self.assertTrue(rl.allow("127.0.0.1"))
        self.assertTrue(rl.allow("127.0.0.1"))
        self.assertFalse(rl.allow("127.0.0.1"))


if __name__ == "__main__":
    unittest.main()
