"""Offline test for core/updater.py: a local http.server on 127.0.0.1 serves a fake version.json + setup.

Run:  .venv\\Scripts\\python.exe tools\\test_updater.py      (prints one line per check, "ALL OK" at the end)
The https / GitHub host checks are bypassed ONLY for this server, via the updater._TEST_INSECURE_HOSTS hook.
"""
import hashlib
import http.server
import json
import logging
import os
import shutil
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import updater as U  # noqa: E402
from core import version  # noqa: E402

FAILS = []


def check(name, cond, detail=""):
    print(("OK   " if cond else "FAIL ") + name + (f"  ({detail})" if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


# ------------------------------------------------------------------ fake server
ROUTES = {}   # path -> (status, headers, body)
HITS = []


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.path, self.headers.get("User-Agent")))
        status, headers, body = ROUTES.get(self.path, (404, {}, b"not found"))
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
HOST = f"127.0.0.1:{srv.server_address[1]}"
BASE = f"http://{HOST}"
U._TEST_INSECURE_HOSTS.add(HOST)
U.BACKOFF = (0.05, 0.05)   # fast retries
U.TIMEOUT = 3

SETUP = os.urandom(300_000) + b"fake inno setup"
SHA = hashlib.sha256(SETUP).hexdigest()


def publish(build, body=SETUP, sha=None, size=None, url=None, raw=None, name=None):
    name = name or f"Smart-Screen-Setup-v1.0-build{build}.exe"
    ROUTES["/dl/" + name] = (200, {"Content-Type": "application/octet-stream"}, body)
    info = {"version": "1.0", "build": build, "file": name, "url": url or f"{BASE}/dl/{name}",
            "sha256": sha or SHA, "size": len(body) if size is None else size}
    ROUTES["/version.json"] = (200, {"Content-Type": "application/json"},
                               raw if raw is not None else json.dumps(info).encode())
    return info


# ------------------------------------------------------------------ fakes
class Cfg:
    def __init__(self, mode="auto", url=None):
        self.data = {"update": {"mode": mode, "check_hours": 6, "url": url or f"{BASE}/version.json"}}

    def get(self, *keys, default=None):
        node = self.data
        for k in keys:
            if not isinstance(node, dict) or k not in node:
                return default
            node = node[k]
        return node


class FakePopen:
    def __init__(self, deny_breakaway=False, fail=False):
        self.calls = []
        self.deny, self.fail = deny_breakaway, fail

    def __call__(self, cmd, **kw):
        self.calls.append((cmd, kw))
        if self.fail:
            raise OSError(2, "The system cannot find the file specified")
        if self.deny and kw.get("creationflags", 0) & U.CREATE_BREAKAWAY_FROM_JOB:
            raise PermissionError(5, "Access is denied")
        return object()


log = logging.getLogger("test_updater")
log.addHandler(logging.NullHandler())
log.propagate = False

TMP = tempfile.mkdtemp(prefix="ss-updtest-")
version.BUILD = 2   # pretend we are the installed v1.0 build 2


_n = [0]


def make(mode="auto", url=None, **popen_kw):
    _n[0] += 1
    d = os.path.join(TMP, f"u{_n[0]}")
    notes = []
    u = U.Updater(Cfg(mode, url), log, notify=notes.append, updates_dir=d, force_active=True)
    u.popen = FakePopen(**popen_kw)
    u.is_admin = lambda: True
    return u, d, notes


def files(d):
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


try:
    # --- 1. newer build -> download, verify, install (auto)
    publish(3)
    u, d, notes = make()
    ok = u.cycle()
    exe = os.path.join(d, "Smart-Screen-Setup-v1.0-build3.exe")
    check("newer build: cycle ok", ok, u.state)
    check("newer build: setup downloaded + verified", os.path.exists(exe) and
          hashlib.sha256(open(exe, "rb").read()).hexdigest() == SHA, files(d))
    check("newer build: no .part left", not any(f.endswith(".part") for f in files(d)), files(d))
    check("newer build: setup started once", len(u.popen.calls) == 1, u.popen.calls)
    check("newer build: state installing", u.state == "installing v1.0 build 3", u.state)
    check("newer build: toast before install", any("Updating to v1.0 build 3" in n for n in notes), notes)
    check("newer build: marker written", U.MARKER_NAME in files(d), files(d))
    check("User-Agent sent", HITS and HITS[-1][1] == "Smart-Screen-updater/v1.0 build 2", HITS[-1:])

    # --- 7. command line + detached flags
    cmd, kw = u.popen.calls[0]
    want = f'"{exe}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="{os.path.join(d, "setup-3.log")}" /UPDATE=1'
    check("install: command line", cmd == want, cmd)
    fl = kw.get("creationflags", 0)
    check("install: DETACHED | NEW_GROUP | BREAKAWAY", fl == U.DETACHED_PROCESS | U.CREATE_NEW_PROCESS_GROUP |
          U.CREATE_BREAKAWAY_FROM_JOB, hex(fl))
    check("install: cwd + no std handles", kw.get("cwd") == d and kw.get("stdin") is not None
          and kw.get("close_fds") is True, kw)

    u2, d2, _ = make(deny_breakaway=True)
    u2.cycle()
    fl2 = [k.get("creationflags") for _, k in u2.popen.calls]
    check("install: breakaway denied -> retried inside the job",
          fl2 == [U.DETACHED_PROCESS | U.CREATE_NEW_PROCESS_GROUP | U.CREATE_BREAKAWAY_FROM_JOB,
                  U.DETACHED_PROCESS | U.CREATE_NEW_PROCESS_GROUP] and u2.state.startswith("installing"), fl2)

    u3, d3, _ = make(fail=True)
    ok3 = u3.cycle()
    check("install: Popen error -> state install failed, no crash",
          not ok3 and u3.state.startswith("install failed") and U.MARKER_NAME not in files(d3), u3.state)
    check("install: failure recorded -> auto install paused", not u3._may_auto_install({"build": 3}))
    u3.popen.fail = False
    u3.cycle()
    check("paused build is not auto-installed again", len(u3.popen.calls) == 2 and "paused" in u3.state, u3.state)
    u3.install_now()  # manual install ignores the pause (thread not started: run the cycle by hand)
    u3.cycle(manual=True, install=True)
    check("manual install ignores the pause", len(u3.popen.calls) == 3, len(u3.popen.calls))

    # --- 8. marker after restart
    version.BUILD = 3
    notes.clear()
    r = u._read_marker()
    check("after update: 'Updated to' toast, marker deleted",
          r is True and notes == ["Updated to v1.0 build 3"] and U.MARKER_NAME not in files(d), (r, notes))
    version.BUILD = 2
    u._write_marker({"label": "v1.0 build 3", "build": 3})
    r = u._read_marker()
    check("failed update: detected, failure recorded", r is False and not u._may_auto_install({"build": 3})
          and "failed" in u.state, u.state)

    # --- 2. same / older build -> nothing; cleanup of old setups
    for b in (2, 1):
        publish(b)
        u, d, notes = make()
        os.makedirs(d)
        open(os.path.join(d, "Smart-Screen-Setup-v1.0-build1.exe"), "wb").close()
        ok = u.cycle()
        check(f"build {b} (<= local 2): up to date, nothing downloaded/started",
              ok and u.state == "up to date" and not u.popen.calls and not notes, (u.state, files(d)))
        check(f"build {b}: old setups cleaned", files(d) == [], files(d))
        check(f"build {b}: last_check set", u.last_check is not None)

    # --- 3. bad sha / size -> rejected + deleted
    publish(3, sha="0" * 64)
    u, d, _ = make()
    ok = u.cycle()
    check("bad sha: rejected", not ok and "SHA-256 mismatch" in u.state and not u.popen.calls, u.state)
    check("bad sha: nothing left on disk", not [f for f in files(d) if f.startswith("Smart-Screen-Setup")], files(d))
    publish(3, size=len(SETUP) + 10)
    u, d, _ = make()
    ok = u.cycle()
    check("bad size: rejected + deleted", not ok and "size mismatch" in u.state and
          not [f for f in files(d) if f.startswith("Smart-Screen-Setup")], (u.state, files(d)))
    publish(3, size=100)
    u, d, _ = make()
    ok = u.cycle()
    check("download larger than size: rejected", not ok and "larger than expected" in u.state, u.state)

    # --- 4. bad json / wrong host / http url
    for name, kw in (("bad json", {"raw": b"{not json"}), ("json array", {"raw": b"[1,2]"}),
                     ("build as string", {"raw": json.dumps({"version": "1.0", "build": "3", "file":
                      "Smart-Screen-Setup-v1.0-build3.exe", "url": "https://github.com/a/Smart-Screen-Setup-v1.0"
                      "-build3.exe", "sha256": SHA, "size": 5}).encode()}),
                     ("wrong host", {"url": "https://evil.example.com/dl/Smart-Screen-Setup-v1.0-build3.exe"}),
                     ("lookalike host", {"url": "https://github.com.evil.io/Smart-Screen-Setup-v1.0-build3.exe"}),
                     ("http url", {"url": "http://github.com/x/Smart-Screen-Setup-v1.0-build3.exe"}),
                     ("bad file name", {"name": "..\\evil.exe"}),
                     ("url/file mismatch", {"url": "https://github.com/x/other.exe"})):
        publish(3, **kw)
        u, d, _ = make()
        ok = u.cycle()
        check(f"{name}: rejected", not ok and u.state.startswith("check failed") and not u.popen.calls
              and not files(d), u.state)
    check("github hosts accepted", U._github_host("github.com") and U._github_host("objects.githubusercontent.com")
          and U._github_host("release-assets.githubusercontent.com") and not U._github_host("githubusercontent.com.x"))
    try:
        U.check_url("http://example.com/version.json", github_only=False)
        check("version.json over http rejected", False)
    except U.UpdateError:
        check("version.json over http rejected", True)

    # redirects: followed on the test host, a hop to a foreign host is refused
    info = publish(3)
    ROUTES["/redir.json"] = (302, {"Location": f"{BASE}/version.json"}, b"")
    u, d, _ = make(url=f"{BASE}/redir.json")
    check("redirect followed", u.cycle() and len(u.popen.calls) == 1, u.state)
    # (version.json may redirect to any https host; the SETUP download only to GitHub hosts)
    name = "Smart-Screen-Setup-v1.0-build3.exe"
    publish(3, url=f"{BASE}/r/{name}")
    ROUTES["/r/" + name] = (302, {"Location": f"https://evil.example.com/{name}"}, b"")
    u, d, _ = make()
    check("setup redirect to a foreign host refused", not u.cycle() and "host not allowed" in u.state
          and not u.popen.calls and not [f for f in files(d) if f.startswith("Smart-Screen-Setup")], u.state)
    ROUTES["/r/" + name] = (302, {"Location": f"{BASE}/dl/{name}"}, b"")
    u, d, _ = make()
    check("setup redirect on an allowed host followed", u.cycle() and len(u.popen.calls) == 1, u.state)
    ROUTES["/http.json"] = (302, {"Location": "http://github.com/version.json"}, b"")
    u, d, _ = make(url=f"{BASE}/http.json")
    check("redirect to http refused", not u.cycle() and "not https" in u.state, u.state)

    # --- 5. network errors
    s = __import__("socket").socket()
    s.bind(("127.0.0.1", 0))
    dead = f"127.0.0.1:{s.getsockname()[1]}"
    s.close()
    U._TEST_INSECURE_HOSTS.add(dead)
    u, d, _ = make(url=f"http://{dead}/version.json")
    t0 = time.time()
    ok = u.cycle()
    check("network error: check failed, no crash", not ok and u.state.startswith("check failed:"), u.state)
    check("network error: retried and gave up quickly", time.time() - t0 < 30, time.time() - t0)
    u, d, _ = make(url=f"{BASE}/missing.json")
    n0 = len(HITS)
    ok = u.cycle()
    check("HTTP 404: check failed (no retries)", not ok and u.state == "check failed: HTTP 404" and
          len(HITS) - n0 == 1, (u.state, len(HITS) - n0))
    ROUTES["/err.json"] = (503, {}, b"busy")
    u, d, _ = make(url=f"{BASE}/err.json")
    n0 = len(HITS)
    ok = u.cycle()
    check("HTTP 503: retried 3x", not ok and len(HITS) - n0 == 3, len(HITS) - n0)

    # --- 6. modes
    publish(3)
    u, d, notes = make(mode="off")
    n0 = len(HITS)
    check("mode off: no request", u.cycle() and u.state == "updates off" and len(HITS) == n0, u.state)
    u.cycle(manual=True)
    check("mode off + manual check: reports, no download/install",
          u.state == "update v1.0 build 3 available" and not files(d) and not u.popen.calls, (u.state, files(d)))
    u, d, notes = make(mode="ask")
    u.cycle()
    u.cycle()
    check("mode ask: available, toast once, no download/install",
          u.state == "update v1.0 build 3 available" and notes == ["Update v1.0 build 3 is available"]
          and not files(d) and not u.popen.calls, (u.state, notes, files(d)))
    check("snapshot", u.snapshot()["remote"] == "v1.0 build 3" and u.snapshot()["mode"] == "ask")
    u.cycle(manual=True, install=True)
    check("mode ask + install_now: download + install", len(u.popen.calls) == 1 and
          os.path.exists(os.path.join(d, "Smart-Screen-Setup-v1.0-build3.exe")), u.state)
    u, d, notes = make()
    u.is_admin = lambda: False
    u.cycle()
    check("auto but not admin: downloaded, not installed (no UAC surprise)",
          u.state == "update v1.0 build 3 ready" and not u.popen.calls and notes, (u.state, notes))
    u.cfg.data["update"]["mode"] = "bogus"
    check("unknown mode -> auto", u.mode() == "auto")

    # --- thread: start / check_now / stop
    u, d, notes = make(mode="ask")
    u.first_delay = 30
    u.marker_delay = 0.05
    u.start()
    time.sleep(0.3)
    check("thread: waits before the first check", u.last_check is None, u.state)
    u.check_now()
    for _ in range(50):
        if u.last_check:
            break
        time.sleep(0.1)
    check("thread: check_now runs a check", u.state == "update v1.0 build 3 available", u.state)
    t0 = time.time()
    u.stop()
    check("thread: stop() is quick", not u._thread.is_alive() and time.time() - t0 < 2)

    # --- dev mode stays idle
    dev = U.Updater(Cfg(), log, updates_dir=os.path.join(TMP, "dev"))
    dev.start()
    dev.check_now()
    check("dev build: inactive", not dev.active and dev.state == "dev build — updates off" and dev._thread is None)
finally:
    srv.shutdown()
    shutil.rmtree(TMP, ignore_errors=True)

print("ALL OK" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
