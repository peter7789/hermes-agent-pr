#!/usr/bin/env python
"""
Hermes 完整反向代理：把 9119/chat 代理到 9120/chat-proxy/*
- 9120/chat-proxy  → 9119/chat （修改 HTML，注入 onBootProgress mock）
- 9120/chat-proxy/assets/* → 9119/assets/* (静态资源)
- 9120/chat-proxy/api/*   → 9119/api/*   (API 调用，保留同源 cookie/token)
- 9120/chat-proxy/api/ws  → 9119/api/ws  (WebSocket)

关键：把所有响应都从 9120 域返回，让浏览器认为是 9120 同源 → mock 注入生效
"""
import http.server
import json
import os
import re
import socket
import subprocess
import time
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

PROFILES_DIR = Path("D:/hermes-stack/data/profiles")
PROFILES = ["work", "assistant", "playground", "pm", "writer",
           "ba", "dataclean", "model", "visual", "report",
           "monitor", "ops", "sre"]
SCRIPT_DIR = Path(__file__).parent
HTML_FILE = SCRIPT_DIR / "static" / "dashboard.html"
CHAT_FIXED_FILE = SCRIPT_DIR / "static" / "chat-fixed.html"
TEAM_KANBAN_FILE = SCRIPT_DIR / "static" / "team-kanban.html"
TEAM_DETAIL_FILE = SCRIPT_DIR / "static" / "team-detail.html"
DASHBOARD_URL = "http://127.0.0.1:9119/"
UPSTREAM = "http://127.0.0.1:9119"
PORT = 9120

QUOTAS = {
    "work":        {"sessions": 200, "disk_mb": 5000},
    "assistant":   {"sessions": 100, "disk_mb": 1000},
    "playground":  {"sessions": 50,  "disk_mb": 500},
    "pm":          {"sessions": 50,  "disk_mb": 500},
    "writer":      {"sessions": 50,  "disk_mb": 500},
    "ba":          {"sessions": 50,  "disk_mb": 500},
    "dataclean":   {"sessions": 30,  "disk_mb": 500},
    "model":       {"sessions": 30,  "disk_mb": 500},
    "visual":      {"sessions": 30,  "disk_mb": 500},
    "report":      {"sessions": 30,  "disk_mb": 500},
    "monitor":     {"sessions": 30,  "disk_mb": 500},
    "ops":         {"sessions": 30,  "disk_mb": 500},
    "sre":         {"sessions": 30,  "disk_mb": 500},
}


def is_dashboard_listening():
    try:
        s = socket.create_connection(("127.0.0.1", 9119), timeout=2)
        s.close()
        return True
    except Exception:
        return False


def get_session_count(profile_dir: Path) -> int:
    sessions = profile_dir / "sessions"
    if not sessions.is_dir():
        return 0
    return len(list(sessions.glob("*.jsonl")))


def get_last_session_age_hours(profile_dir: Path):
    sessions = profile_dir / "sessions"
    if not sessions.is_dir():
        return None
    files = list(sessions.glob("*.jsonl"))
    if not files:
        return None
    latest = max(files, key=lambda p: p.stat().st_mtime)
    mtime = latest.stat().st_mtime
    return int((time.time() - mtime) / 3600)


def get_disk_mb(profile_dir: Path) -> int:
    total = 0
    try:
        for root, dirs, files in os.walk(profile_dir):
            for f in files:
                try:
                    fp = os.path.join(root, f)
                    if os.path.exists(fp):
                        total += os.path.getsize(fp)
                except (OSError, PermissionError):
                    pass
            if "state-snapshots" in dirs:
                dirs.remove("state-snapshots")
            if "checkpoints" in dirs:
                dirs.remove("checkpoints")
    except Exception:
        pass
    return int(total / (1024 * 1024))


def get_pid(profile_dir: Path):
    pid_file = profile_dir / "gateway.pid"
    if not pid_file.exists():
        return None
    try:
        content = pid_file.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'"pid":\s*(\d+)', content)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def is_alive(pid) -> bool:
    if pid is None:
        return False
    try:
        result = subprocess.run(
            ["tasklist"], capture_output=True, text=True, timeout=5
        )
        return bool(re.search(rf"^\S+\s+{pid}\s", result.stdout, re.MULTILINE))
    except Exception:
        return False


def get_http_status(profile: str) -> int:
    import urllib.request
    import urllib.error
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:9119/api/profiles/{profile}/health", method="GET"
        )
        try:
            with urllib.request.urlopen(req, timeout=2) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code
        except Exception:
            return 0
    except Exception:
        return 0


def collect_data() -> dict:
    profiles_data = []
    for p in PROFILES:
        pdir = PROFILES_DIR / p
        if not pdir.exists():
            continue
        pid = get_pid(pdir)
        sessions = get_session_count(pdir)
        disk_mb = get_disk_mb(pdir)
        quota = QUOTAS.get(p, {})
        max_s = quota.get("sessions", 0)
        max_d = quota.get("disk_mb", 0)
        ss = "over" if max_s and sessions > max_s else ("warn" if max_s and sessions > max_s * 0.9 else "ok")
        ds = "over" if max_d and disk_mb > max_d else ("warn" if max_d and disk_mb > max_d * 0.9 else "ok")
        profiles_data.append({
            "name": p, "pid": pid, "alive": is_alive(pid), "http": get_http_status(p),
            "sessions": sessions, "disk_mb": disk_mb,
            "last_session_age_hours": get_last_session_age_hours(pdir),
            "quota": {"max_sessions": max_s, "max_disk_mb": max_d,
                      "session_status": ss, "disk_status": ds},
        })
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "dashboard_listening": is_dashboard_listening(),
        "profiles": profiles_data,
    }


# === 反向代理 9119 → 9120/chat-proxy/* ===
# 关键：透传所有路径，HTML 注入 mock

def proxy_to_upstream(path: str, method="GET", headers=None, body=None) -> tuple:
    """返回 (status_code, response_headers_dict, body_bytes)"""
    url = f"{UPSTREAM}{path}"
    req_headers = {"User-Agent": "Hermes-Dashboard-Proxy/1.0"}
    if headers:
        # 只透传 hop-by-hop 之外的
        for k in ("Accept", "Accept-Language", "Content-Type", "Cookie", "Authorization"):
            if k in headers:
                req_headers[k] = headers[k]
    try:
        data = body if body else None
        req = urllib.request.Request(url, data=data, method=method, headers=req_headers)
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read() if e.fp else b""
    except Exception as e:
        return 502, {"Content-Type": "text/plain"}, str(e).encode("utf-8")


def inject_onboot_progress_patch(html: str) -> str:
    """注入缺失的 hermesDesktop mock 方法
    Hermes web 嵌入模式 stub 不完整，前端会调不存在的 Electron API。
    我们注入 no-op stubs 让前端不报错（功能可能不完整，但至少能打开界面）。"""
    # 收集需要 stub 的方法（用同样的 no-op 模式）
    needed = [
        "onBootProgress",  # 启动进度回调
        "onBackendExit",   # 后端退出事件
        "onBackendReady",  # 后端就绪事件
        "onMenuAction",    # 菜单事件
        "onConnectionChange",  # 连接变化
        "onLog",           # 日志事件
        "onThemeChange",   # 主题变化
        "showItemInFolder",  # 文件系统操作（noop）
        "openExternal",    # 打开外部链接（noop 或 window.open）
        "quit",            # 退出（noop）
        "restart",         # 重启（noop）
        "getBackendPid",   # 进程 ID
    ]
    # 已存在则不重复
    new_stubs = []
    for m in needed:
        if m not in html:
            new_stubs.append(m)
    if not new_stubs:
        return html
    stub_js = "".join(
        f"window.hermesDesktop.{m}=function(){{return Promise.resolve();}};"
        for m in new_stubs
    )
    return html.replace("};})();", "};" + stub_js + "})();", 1)


# Sentinel returned by Handler._dispatch_team_api when the incoming path
# doesn't match any of the 5 phase1-04 routes — distinct from a 404
# payload so the generic 404 fallback in do_GET stays unambiguous.
_NOT_HANDLED = object()


def _not_found(path: str) -> dict:
    """Build the JSON body for a 404 on a /teams/* or /templates.json route.

    Shape is stable: ``{error: 'NOT_FOUND', path: '...'}``. The frontend
    uses this to distinguish a missing team (render EmptyState) from a
    transient 5xx (show retry).
    """
    return {"error": "NOT_FOUND", "path": path}


class Handler(http.server.BaseHTTPRequestHandler):
    _cache = {"data": None, "ts": 0}
    _cache_ttl = 30

    def _send(self, status, body, content_type="text/html; charset=utf-8",
              extra_headers=None):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path

        # === chat 完整反向代理（透传所有 chat 子路径）===
        if path.startswith("/chat-proxy") or path == "/chat-proxy":
            # /chat-proxy 或 /chat-proxy/xxx → 9119/chat 或 9119/xxx
            sub = path[len("/chat-proxy"):] or "/chat"
            status, headers, body = proxy_to_upstream(sub, "GET", dict(self.headers))
            # 改写：HTML 注入 mock
            # 注意：urllib 的 dict(headers) 把 key 小写化，所以查 'content-type'
            ct = headers.get("content-type", headers.get("Content-Type", ""))
            if "html" in ct.lower() and (b"<head>" in body or b"<HEAD>" in body):
                html = body.decode("utf-8", errors="ignore")
                html = inject_onboot_progress_patch(html)
                if "<base" not in html.lower():
                    base_inject = '<base href="/chat-proxy/">'
                    html = html.replace("<head>", "<head>" + base_inject, 1)
                html = html.replace('"/api/', '"/chat-proxy/api/')
                html = html.replace("'/api/", "'/chat-proxy/api/")
                html = html.replace('baseUrl:origin+b,', 'baseUrl:origin+"/chat-proxy",')
                html = html.replace('"ws://"+window.location.host+b+"/api/ws',
                                    '"ws://"+window.location.host+"/chat-proxy/api/ws')
                body = html.encode("utf-8")
                headers["content-length"] = str(len(body))
            # 过滤 hop-by-hop headers（小写化后比较）
            skip = ("connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
                    "te", "trailer", "transfer-encoding", "upgrade")
            safe_headers = {k: v for k, v in headers.items() if k.lower() not in skip}
            self.send_response(status)
            for k, v in safe_headers.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)
            return

        if path in ("/", "/index.html"):
            self._send(200, HTML_FILE.read_bytes())
        elif path == "/chat":
            self._send(200, CHAT_FIXED_FILE.read_bytes())
        elif path == "/team-kanban.html":
            self._send(200, TEAM_KANBAN_FILE.read_bytes())
        elif path == "/team-detail.html":
            self._send(200, TEAM_DETAIL_FILE.read_bytes())
        elif path == "/data.json":
            now = time.time()
            if (now - self._cache["ts"]) > self._cache_ttl or self._cache["data"] is None:
                self._cache["data"] = collect_data()
                self._cache["ts"] = now
            self._send(200, json.dumps(self._cache["data"], ensure_ascii=False, indent=2),
                       "application/json; charset=utf-8")
        elif path == "/healthz":
            self._send(200, "ok", "text/plain")
        elif path == "/quota.json":
            now = time.time()
            if (now - self._cache["ts"]) > self._cache_ttl or self._cache["data"] is None:
                self._cache["data"] = collect_data()
                self._cache["ts"] = now
            data = self._cache["data"]
            alerts = [p for p in data["profiles"]
                     if p.get("quota", {}).get("session_status") in ("warn", "over")
                     or p.get("quota", {}).get("disk_status") in ("warn", "over")]
            self._send(200,
                       json.dumps({"timestamp": data["timestamp"],
                                   "alert_count": len(alerts), "alerts": alerts},
                                  ensure_ascii=False, indent=2),
                       "application/json; charset=utf-8")
        else:
            # === phase1-04: Team / template / task endpoints ===
            # Mounted before the catch-all 404 so a path under /teams/*,
            # /templates.json, or /teams/{slug}.json never falls through.
            from hermes_dashboard import team_api
            payload, status = self._dispatch_team_api(path, team_api)
            if payload is _NOT_HANDLED:
                self.send_error(404)
                return
            self._send(
                status,
                json.dumps(payload, ensure_ascii=False, indent=2),
                "application/json; charset=utf-8",
            )

    def _dispatch_team_api(self, path, team_api):
        """Route a team/template/task GET to the matching team_api helper.

        Returns ``(payload, status)`` on a hit. Returns the sentinel
        ``_NOT_HANDLED`` when the path doesn't match any of the 5
        phase1-04 routes, so ``do_GET`` can fall through to the generic
        404. Path matching is intentionally exact (no trailing slashes,
        no query-string noise); 404s are explicit so frontend code can
        rely on ``{error: "NOT_FOUND", path: ...}``.
        """
        # Strip query string for matching; team_api doesn't care about it.
        bare = path.split("?", 1)[0]

        # 1. GET /teams.json
        if bare == "/teams.json":
            return team_api.list_teams_summary(), 200

        # 2. GET /teams/{slug}.json
        m = re.fullmatch(r"/teams/([^/]+)\.json", bare)
        if m:
            slug = urllib.parse.unquote(m.group(1))
            detail = team_api.team_detail(slug)
            if detail is None:
                return _not_found(bare), 404
            return detail, 200

        # 5. GET /teams/{slug}/tasks/kanban.json  (more specific — match first)
        m = re.fullmatch(r"/teams/([^/]+)/tasks/kanban\.json", bare)
        if m:
            slug = urllib.parse.unquote(m.group(1))
            view = team_api.team_kanban_view(slug)
            if view is None:
                return _not_found(bare), 404
            return view, 200

        # 3. GET /teams/{slug}/tasks.json
        m = re.fullmatch(r"/teams/([^/]+)/tasks\.json", bare)
        if m:
            slug = urllib.parse.unquote(m.group(1))
            grouped = team_api.team_tasks_grouped(slug)
            if grouped is None:
                return _not_found(bare), 404
            return grouped, 200

        # 4. GET /templates.json
        if bare == "/templates.json":
            return team_api.list_templates_summary(), 200

        return _NOT_HANDLED, 200

    def do_POST(self):
        path = self.path
        if path.startswith("/chat-proxy"):
            sub = path[len("/chat-proxy"):]
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length else None
            status, headers, resp = proxy_to_upstream(sub, "POST", dict(self.headers), body)
            skip = ("Connection", "Keep-Alive", "Transfer-Encoding", "Upgrade")
            safe = {k: v for k, v in headers.items() if k not in skip}
            self.send_response(status)
            for k, v in safe.items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(resp)
            return
        self.send_error(404)

    def log_message(self, format, *args):
        pass


class GatewayPortForwarder(http.server.BaseHTTPRequestHandler):
    """把 8000/8080 端口请求全部转发到 9119（gateway HTTP 真实端口）
    前端硬编码 127.0.0.1:8080 / 127.0.0.1:8000，但实际上 gateway HTTP 在 9119
    """
    def _proxy(self):
        try:
            # 读 body
            length = int(self.headers.get("Content-Length", 0) or 0)
            body = self.rfile.read(length) if length else None
            # 构造上游请求
            url = f"http://127.0.0.1:9119{self.path}"
            req_headers = {}
            for k in ("Accept", "Accept-Language", "Content-Type", "Cookie", "Authorization"):
                if k in self.headers:
                    req_headers[k] = self.headers[k]
            data = body
            req = urllib.request.Request(url, data=data, method=self.command, headers=req_headers)
            with urllib.request.urlopen(req, timeout=30) as r:
                resp_status = r.status
                resp_headers = dict(r.headers)
                resp_body = r.read()
        except urllib.error.HTTPError as e:
            resp_status = e.code
            resp_headers = dict(e.headers or {})
            resp_body = e.read() if e.fp else b""
        except Exception as e:
            self.send_response(502)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(f"Proxy error: {e}".encode("utf-8"))
            return

        # 过滤 hop-by-hop
        skip = ("connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
                "te", "trailer", "transfer-encoding", "upgrade")
        safe = {k: v for k, v in resp_headers.items() if k.lower() not in skip}
        self.send_response(resp_status)
        for k, v in safe.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(resp_body)

    def do_GET(self): self._proxy()
    def do_POST(self): self._proxy()
    def do_PUT(self): self._proxy()
    def do_DELETE(self): self._proxy()
    def do_PATCH(self): self._proxy()
    def do_OPTIONS(self): self._proxy()
    def do_HEAD(self): self._proxy()

    def log_message(self, *args, **kwargs):
        pass  # 静默


def start_port_forwarder(port):
    """后台启动一个端口转发 server（监听 port，转发到 9119）"""
    import threading
    server = http.server.ThreadingHTTPServer(("127.0.0.1", port), GatewayPortForwarder)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server, t


if __name__ == "__main__":
    # 启动 8000 / 8080 端口转发到 9119（前端硬编码）
    for p in (8000, 8080):
        try:
            start_port_forwarder(p)
            print(f"  port forwarder: 127.0.0.1:{p} -> 127.0.0.1:9119")
        except OSError as e:
            print(f"  port {p} forwarder FAILED: {e}")

    print(f"[{datetime.now().isoformat()}] Hermes dashboard+chat-proxy server: http://127.0.0.1:{PORT}/")
    print(f"  /                dashboard")
    print(f"  /chat            9119/chat patched (same-origin via proxy)")
    print(f"  /chat-proxy/*    raw reverse proxy to 9119/*")
    print(f"  /data.json       14-profile health JSON")
    print(f"  /quota.json      quota alerts")
    print(f"  8000/8080        forwarder to 9119 (for frontend hardcoded ports)")
    http.server.HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
