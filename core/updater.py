"""Automatic updates for the installed exe.

The CI publishes version.json in the "latest" GitHub release:
  {"version": "1.0", "build": 3, "file": "Smart-Screen-Setup-v1.0-build3.exe",
   "url": "https://github.com/Plus98ir/Smart-Screen/releases/download/latest/Smart-Screen-Setup-v1.0-build3.exe",
   "sha256": "<64 hex>", "size": 12345}

Updater checks it ~60 s after start and then every update.check_hours. A newer build is downloaded to
DATA_DIR\\updates\\<file>.part, checked (size + SHA-256), renamed to <file> and - in mode "auto" - installed
right away: the Inno setup runs silently, stops this app, upgrades and starts it again (/UPDATE=1 makes the
setup restart the app in its DeinitializeSetup, also when the upgrade failed). Mode "ask" only reports it
(the tray calls install_now()), mode "off" checks only when asked (check_now()).

Only active in the frozen exe with BUILD > 0; from source it stays idle ("dev build - updates off").

Job object note (tested 2026-11-30, see docs/tasks/auto-update/T1.md): the app runs inside the Task Scheduler
task's job object, which does NOT allow breakaway (CREATE_BREAKAWAY_FROM_JOB -> access denied) and does NOT
kill its members when the task ends. The task turns "Ready" as soon as the main process exits, so the setup
(left in the job) survives our exit and its `schtasks /Run` works. Breakaway is still tried first.
"""
import datetime as dt
import hashlib
import http.client
import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core import version
from core.config import DEFAULT_UPDATE_URL
from core.paths import DATA_DIR, FROZEN

MODES = ("auto", "ask", "off")
UPDATES_DIR = os.path.join(DATA_DIR, "updates")
MARKER_NAME = "updated-from.txt"   # written before the setup runs, read by the next start
STATE_NAME = "state.json"          # failed install attempts per build (stops an endless reinstall loop)

FIRST_CHECK_DELAY = 60.0           # seconds after start
RETRY_AFTER_FAIL = 30 * 60.0       # shorter wait after a failed check / download
TIMEOUT = 20                       # connect / read timeout per request (seconds)
ATTEMPTS = 3                       # tries per request, with backoff
BACKOFF = (3.0, 10.0)
MAX_JSON = 64 * 1024
MAX_SETUP = 512 * 1024 * 1024
FAIL_LIMIT = 3                     # auto mode gives up on a build after this many failed installs ...
FAIL_PAUSE = 12 * 3600.0           # ... and waits this long after each failure

_VERSION_RE = re.compile(r"^\d+(\.\d+){0,3}$")
_FILE_RE = re.compile(r"^Smart-Screen-Setup-[A-Za-z0-9._-]+\.exe$")
_SHA_RE = re.compile(r"^[0-9a-fA-F]{64}$")

# Windows process creation flags
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
CREATE_BREAKAWAY_FROM_JOB = 0x01000000

# local proxy apps tried when the direct connection fails: v2rayN (10808 mixed, 10809 http), Hiddify / NekoRay
# (2080 / 12334), Clash (7890)
LOCAL_PROXY_PORTS = (10808, 10809, 2080, 12334, 7890)
_UNSET = object()
OLD_DEFAULT_URLS = ("https://github.com/Plus98ir/Smart-Screen/releases/latest/download/version.json",)

# TEST HOOK ONLY (tools/test_updater.py): "host:port" entries listed here may use plain http and any host.
# Not a config key on purpose - shipped code always requires https (+ github hosts for the setup).
_TEST_INSECURE_HOSTS = set()


class UpdateError(Exception):
    """Short, user-readable reason (shown in the tray state, logged without a traceback)."""


# ------------------------------------------------------------------ validation helpers
def _test_host(url):
    return urllib.parse.urlsplit(url).netloc.lower() in _TEST_INSECURE_HOSTS


def _github_host(host):
    host = (host or "").lower().rstrip(".")
    return host == "github.com" or host.endswith(".githubusercontent.com")


def check_url(url, github_only):
    """Raise UpdateError unless url is https (and on a GitHub host when github_only)."""
    if not isinstance(url, str) or not url:
        raise UpdateError("bad url")
    if _test_host(url):
        return
    p = urllib.parse.urlsplit(url)
    if p.scheme != "https":
        raise UpdateError("url is not https")
    if github_only and not _github_host(p.hostname):
        raise UpdateError(f"host not allowed: {p.hostname}")


def parse_info(raw):
    """Validate version.json (bytes or dict). Returns a clean dict or raises UpdateError."""
    if isinstance(raw, (bytes, bytearray)):
        try:
            raw = json.loads(raw.decode("utf-8-sig"))
        except (UnicodeDecodeError, ValueError):
            raise UpdateError("version.json is not valid JSON") from None
    if not isinstance(raw, dict):
        raise UpdateError("version.json is not an object")
    ver, build, name = raw.get("version"), raw.get("build"), raw.get("file")
    url, sha, size = raw.get("url"), raw.get("sha256"), raw.get("size")
    if not isinstance(ver, str) or not _VERSION_RE.match(ver):
        raise UpdateError("version.json: bad version")
    if not isinstance(build, int) or isinstance(build, bool) or build <= 0:
        raise UpdateError("version.json: bad build")
    if not isinstance(name, str) or not _FILE_RE.match(name):
        raise UpdateError("version.json: bad file name")
    check_url(url, github_only=True)
    if not urllib.parse.unquote(urllib.parse.urlsplit(url).path).endswith("/" + name):
        raise UpdateError("version.json: url does not match file")
    if not isinstance(sha, str) or not _SHA_RE.match(sha):
        raise UpdateError("version.json: bad sha256")
    if not isinstance(size, int) or isinstance(size, bool) or not 0 < size <= MAX_SETUP:
        raise UpdateError("version.json: bad size")
    return {"version": ver, "build": build, "file": name, "url": url, "sha256": sha.lower(), "size": size,
            "label": f"v{ver} build {build}"}


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    """Follows GitHub's redirects (github.com -> *.githubusercontent.com) but checks every hop."""

    def __init__(self, github_only):
        super().__init__()
        self.github_only = github_only

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl, self.github_only)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _reason(e):
    """One short line for logs / the tray state."""
    if isinstance(e, UpdateError):
        return str(e)
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTP {e.code}"
    if isinstance(e, urllib.error.URLError):
        r = e.reason
        return "timed out" if isinstance(r, TimeoutError) or "timed out" in str(r) else f"network: {r}"[:120]
    if isinstance(e, TimeoutError):
        return "timed out"
    return f"{type(e).__name__}: {e}"[:120]


# ------------------------------------------------------------------ updater
class Updater:
    def __init__(self, cfg, logger, notify=None, updates_dir=UPDATES_DIR, force_active=False):
        """notify(message) shows a tray toast (may be None). force_active is for tests only."""
        self.cfg = cfg
        self.log = logger
        self.notify_cb = notify
        self.dir = updates_dir
        self.active = force_active or (FROZEN and version.BUILD > 0)
        self.lock = threading.Lock()
        self.state = "starting" if self.active else "dev build — updates off"
        self.last_check = None      # datetime of the last finished check
        self.remote = None          # parsed version.json of the newest remote build (when newer)
        self.ready_path = None      # verified setup on disk
        self._busy = threading.Lock()   # one check / download / install at a time
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._manual = False
        self._install_req = False
        self._notified_build = 0
        self._thread = None
        self.detect_proxies = not force_active   # tests switch proxy auto-detection off
        self._route = None              # proxy used by the current request (None = urllib default)
        self._good_route = _UNSET       # last route that worked
        self.on_change = None           # called after every state change (tray menu refresh)
        self.first_delay = FIRST_CHECK_DELAY
        self.marker_delay = 5.0         # read updated-from.txt a little after start (tray icon exists then)
        self.popen = subprocess.Popen   # tests replace these two
        self.is_admin = _is_admin

    # ------------------------------------------------------------ public API (tray / main)
    def start(self):
        if not self.active:
            self.log.info("Updates: %s", self.state)
            return
        self._thread = threading.Thread(target=self._run, name="updater", daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        self._wake.set()
        if self._thread and self._thread.is_alive() and threading.current_thread() is not self._thread:
            self._thread.join(3)

    def check_now(self):
        """Tray "Check for updates now": check in the background (also in mode "off")."""
        if self.active:
            self._manual = True
            self._wake.set()

    def install_now(self):
        """Tray "Install update" (mode "ask"): download if needed, then install, in the background."""
        if self.active:
            self._manual = True
            self._install_req = True
            self._wake.set()

    def snapshot(self):
        with self.lock:
            return {"state": self.state, "last_check": self.last_check, "mode": self.mode(),
                    "remote": self.remote["label"] if self.remote else None,
                    "ready": bool(self.ready_path), "active": self.active}

    def mode(self):
        m = str(self.cfg.get("update", "mode", default="auto") or "auto").lower()
        return m if m in MODES else "auto"

    def check_hours(self):
        try:
            return min(24 * 7, max(1.0, float(self.cfg.get("update", "check_hours", default=6) or 6)))
        except (TypeError, ValueError):
            return 6.0

    def url(self):
        u = self.cfg.get("update", "url", default=DEFAULT_UPDATE_URL)
        u = u.strip() if isinstance(u, str) else ""
        # builds 3-5 saved the /releases/latest/download/ link (its redirect is cached for minutes)
        return DEFAULT_UPDATE_URL if not u or u in OLD_DEFAULT_URLS else u

    # ------------------------------------------------------------ internals
    def _set(self, state):
        with self.lock:
            changed = self.state != state
            self.state = state
        if changed and self.on_change:
            try:
                self.on_change()
            except Exception:
                pass

    def _notify(self, msg):
        self.log.info("Updates: %s", msg)
        if self.notify_cb:
            try:
                self.notify_cb(msg)
            except Exception as e:  # a toast must never break the updater
                self.log.warning("Update notification failed: %s", e)

    def _run(self):
        if self._stop.wait(self.marker_delay):
            return
        self._read_marker()
        wait = max(0.0, self.first_delay - self.marker_delay)
        while True:
            self._wake.wait(wait)
            if self._stop.is_set():
                return
            self._wake.clear()
            manual, self._manual = self._manual, False
            install, self._install_req = self._install_req, False
            ok = self.cycle(manual=manual, install=install)
            if self._stop.is_set():
                return
            wait = self.check_hours() * 3600.0
            if not ok:
                wait = min(wait, RETRY_AFTER_FAIL)

    def cycle(self, manual=False, install=False):
        """One check (+ download + install). Returns False when it should be retried soon."""
        with self._busy:
            mode = self.mode()
            if mode == "off" and not manual:
                self._set("updates off")
                return True
            try:
                self._set("checking…")
                info = self.fetch_info()
                with self.lock:
                    self.last_check = dt.datetime.now()
                if info["build"] <= version.BUILD:
                    with self.lock:
                        self.remote, self.ready_path = None, None
                    self._set("up to date")
                    self.log.info("Updates: up to date (%s, remote %s)", version.label(), info["label"])
                    if manual:
                        self._notify(f"Smart-Screen {version.label()} is up to date")
                    self._cleanup(keep=None)
                    return True
                with self.lock:
                    self.remote = info
                self.log.info("Updates: %s available (running %s)", info["label"], version.label())
                if mode != "auto" and not install:
                    self._set(f"update {info['label']} available")
                    if self._notified_build != info["build"]:
                        self._notified_build = info["build"]
                        self._notify(f"Update {info['label']} is available")
                    return True
                if not install and not self._may_auto_install(info):
                    self._set(f"update {info['label']} available (auto install paused after a failure)")
                    return True
                path = self.download(info)
                if not install and not self.is_admin():
                    # without admin rights the setup would pop up a UAC prompt - leave it to the user
                    self._set(f"update {info['label']} ready")
                    self._notify(f"Update {info['label']} is ready to install")
                    return True
                if self._stop.is_set():
                    return True
                return self.install(path, info)
            except Exception as e:
                if self._stop.is_set():
                    return True
                why = _reason(e)
                self._set(f"check failed: {why}")
                self.log.warning("Update check failed: %s", why)
                if manual:
                    self._notify(f"Update check failed: {why}")
                return False

    def routes(self):
        """Ways to reach GitHub, the last one that worked first. None = urllib default (env vars / Windows
        proxy when switched on). Some networks block the GitHub download host on a direct connection
        (TLS handshake times out) while a local proxy app works, so after the default route we try
        update.proxy, the Windows proxy server even when it is switched off, and local proxy apps that
        are listening (v2rayN, Hiddify / NekoRay, Clash). Only HTTP(-CONNECT) proxies work with urllib."""
        out = []
        own = _norm_proxy(self.cfg.get("update", "proxy", default=""))
        if own:
            out.append(own)
        out.append(None)
        if self.detect_proxies:
            reg = _registry_proxy()
            if reg:
                out.append(reg)
            out += [f"http://127.0.0.1:{p}" for p in LOCAL_PROXY_PORTS if _listening(p)]
        uniq = []
        for r in out:
            if r not in uniq:
                uniq.append(r)
        if self._good_route is not _UNSET and self._good_route in uniq:
            uniq.remove(self._good_route)
            uniq.insert(0, self._good_route)
        return uniq

    def _request(self, url, github_only, accept):
        check_url(url, github_only)
        handlers = [_CheckedRedirects(github_only)]
        if self._route:
            handlers.append(urllib.request.ProxyHandler({"http": self._route, "https": self._route}))
        opener = urllib.request.build_opener(*handlers)
        req = urllib.request.Request(url, headers={
            "User-Agent": f"Smart-Screen-updater/{version.label()}", "Accept": accept, "Cache-Control": "no-cache"})
        return opener.open(req, timeout=TIMEOUT)

    def _retry(self, fn, what):
        last = None
        for i in range(ATTEMPTS):
            if self._stop.is_set():
                raise UpdateError("stopped")
            give_up = False
            for route in self.routes():
                if self._stop.is_set():
                    raise UpdateError("stopped")
                self._route = route
                try:
                    res = fn()
                    if route != self._good_route:
                        self.log.info("Updates: connected %s", f"via proxy {route}" if route else "directly")
                    self._good_route = route
                    return res
                except UpdateError:
                    raise                       # bad data / host: retrying will not help
                except urllib.error.HTTPError as e:
                    last = e
                    if 400 <= e.code < 500 and e.code not in (408, 429):
                        give_up = True          # same answer on every route
                        break
                except (OSError, ValueError, http.client.HTTPException) as e:  # URLError, timeouts, resets
                    last = e
                    self.log.info("Updates: %s %s failed (%s)", what,
                                  f"via proxy {route}" if route else "direct", _reason(e))
            if give_up:
                break
            if i < ATTEMPTS - 1:
                self.log.info("Updates: %s failed (%s), retrying", what, _reason(last))
                if self._stop.wait(BACKOFF[min(i, len(BACKOFF) - 1)]):
                    raise UpdateError("stopped")
        raise last

    def fetch_info(self):
        def get():
            with self._request(self.url(), github_only=False, accept="application/json") as r:
                data = r.read(MAX_JSON + 1)
            if len(data) > MAX_JSON:
                raise UpdateError("version.json too large")
            return data
        return parse_info(self._retry(get, "version check"))

    def download(self, info):
        """Download + verify the setup; returns its path. Bad files are deleted."""
        os.makedirs(self.dir, exist_ok=True)
        final = os.path.join(self.dir, info["file"])
        if os.path.exists(final):
            if _sha256(final) == info["sha256"] and os.path.getsize(final) == info["size"]:
                with self.lock:
                    self.ready_path = final
                self._set(f"update {info['label']} ready")
                return final
            _remove(final)
        self._cleanup(keep=info["file"])
        part = final + ".part"

        def get():
            h = hashlib.sha256()
            got = 0
            last_pct = -1
            try:
                with self._request(info["url"], github_only=True, accept="application/octet-stream") as r, \
                        open(part, "wb") as f:
                    while True:
                        if self._stop.is_set():
                            raise UpdateError("stopped")
                        chunk = r.read(64 * 1024)
                        if not chunk:
                            break
                        got += len(chunk)
                        if got > info["size"]:
                            raise UpdateError("download larger than expected")
                        h.update(chunk)
                        f.write(chunk)
                        pct = got * 100 // info["size"]
                        if pct != last_pct:
                            last_pct = pct
                            self._set(f"downloading {info['label']} {pct}%")
            except BaseException:
                _remove(part)
                raise
            if got != info["size"]:
                _remove(part)
                raise UpdateError(f"size mismatch ({got} != {info['size']} bytes)")
            if h.hexdigest() != info["sha256"]:
                _remove(part)
                raise UpdateError("SHA-256 mismatch, file deleted")
            return part

        self.log.info("Updates: downloading %s (%d bytes)", info["file"], info["size"])
        self._retry(get, "download")
        os.replace(part, final)
        with self.lock:
            self.ready_path = final
        self._set(f"update {info['label']} ready")
        self.log.info("Updates: %s downloaded and verified (SHA-256 OK)", info["file"])
        return final

    def command_line(self, path, info):
        log = os.path.join(self.dir, f"setup-{info['build']}.log")
        return f'"{path}" /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /LOG="{log}" /UPDATE=1'

    def install(self, path, info):
        """Run the verified setup silently and detached. The setup stops this app and starts the new one."""
        cmd = self.command_line(path, info)
        self._write_marker(info)
        self._set(f"installing {info['label']}")
        self.log.info("Installing update %s: %s", info["label"], cmd)
        self._notify(f"Updating to {info['label']} — the screen will be back in a few seconds")
        base = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
        kw = {"cwd": self.dir, "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
              "stderr": subprocess.DEVNULL, "close_fds": True}
        try:
            try:
                self.popen(cmd, creationflags=base | CREATE_BREAKAWAY_FROM_JOB, **kw)
            except OSError as e:
                # the scheduled task's job does not allow breakaway (access denied): fine, see module doc
                self.log.info("Updates: breakaway from job not allowed (%s), starting setup inside the job", e)
                self.popen(cmd, creationflags=base, **kw)
        except Exception as e:
            why = _reason(e)
            self._set(f"install failed: {why}")
            self.log.warning("Update install failed: %s", why)
            self._remove_marker()
            self._record_failure(info["build"])
            return False
        return True

    # ------------------------------------------------------------ marker / failure bookkeeping
    def _write_marker(self, info):
        try:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, MARKER_NAME), "w", encoding="utf-8") as f:
                json.dump({"from": version.label(), "from_build": version.BUILD, "to": info["label"],
                           "to_build": info["build"], "time": time.time()}, f)
        except OSError as e:
            self.log.warning("Updates: could not write %s: %s", MARKER_NAME, e)

    def _remove_marker(self):
        _remove(os.path.join(self.dir, MARKER_NAME))

    def _read_marker(self):
        """On start: was this start the result of an update?"""
        p = os.path.join(self.dir, MARKER_NAME)
        if not os.path.exists(p):
            return None
        try:
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            to_build = int(m.get("to_build", 0))
        except (OSError, ValueError, TypeError, AttributeError):
            m, to_build = {}, 0
        _remove(p)
        if to_build and version.BUILD >= to_build:
            self._notify(f"Updated to {version.label()}")
            self._clear_failures()
            return True
        if to_build:
            self.log.warning("Updates: update to %s did not complete (still %s), see %s", m.get("to"),
                             version.label(), os.path.join(self.dir, f"setup-{to_build}.log"))
            self._record_failure(to_build)
            self._set(f"update {m.get('to')} failed — see setup-{to_build}.log")
        return False

    def _load_state(self):
        try:
            with open(os.path.join(self.dir, STATE_NAME), encoding="utf-8") as f:
                s = json.load(f)
            return s if isinstance(s, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_state(self, s):
        try:
            os.makedirs(self.dir, exist_ok=True)
            with open(os.path.join(self.dir, STATE_NAME), "w", encoding="utf-8") as f:
                json.dump(s, f)
        except OSError:
            pass

    def _record_failure(self, build):
        s = self._load_state()
        f = s.get("failures") if isinstance(s.get("failures"), dict) else {}
        n = f.get(str(build), {}).get("count", 0) if isinstance(f.get(str(build)), dict) else 0
        f[str(build)] = {"count": n + 1, "last": time.time()}
        s["failures"] = f
        self._save_state(s)

    def _clear_failures(self):
        self._save_state({})

    def _may_auto_install(self, info):
        f = (self._load_state().get("failures") or {}).get(str(info["build"]))
        if not isinstance(f, dict):
            return True
        if f.get("count", 0) >= FAIL_LIMIT:
            return False
        return time.time() - float(f.get("last", 0)) >= FAIL_PAUSE

    def _cleanup(self, keep):
        """Delete old setups / partial downloads (keep = file name to keep) and old setup logs."""
        try:
            names = os.listdir(self.dir)
        except OSError:
            return
        for n in names:
            if (n.startswith("Smart-Screen-Setup-") and (n.endswith(".exe") or n.endswith(".part"))
                    and n != keep):
                _remove(os.path.join(self.dir, n))
        logs = sorted((n for n in names if re.match(r"^setup-\d+\.log$", n)), key=lambda n: int(n[6:-4]))
        for n in logs[:-3]:
            _remove(os.path.join(self.dir, n))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _norm_proxy(v):
    """'127.0.0.1:10808' / 'http://host:port' -> 'http://host:port'; anything else -> None."""
    v = str(v or "").strip()
    if not v:
        return None
    if "://" not in v:
        v = "http://" + v
    p = urllib.parse.urlsplit(v)
    return f"{p.scheme}://{p.hostname}:{p.port}" if p.scheme in ("http", "https") and p.hostname and p.port else None


def _registry_proxy():
    """Windows 'ProxyServer' (HKCU Internet Settings) even when the proxy is switched off."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings") as k:
            v = str(winreg.QueryValueEx(k, "ProxyServer")[0] or "")
    except (OSError, ImportError):
        return None
    if "=" in v:  # "http=host:port;https=host:port"
        parts = dict(x.split("=", 1) for x in v.split(";") if "=" in x)
        v = parts.get("https") or parts.get("http") or ""
    return _norm_proxy(v)


def _listening(port):
    import socket
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def _remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def _is_admin():
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False
