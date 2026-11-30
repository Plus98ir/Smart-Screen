"""Where things live, in dev mode and in the frozen (PyInstaller) exe.

RES_DIR   read-only bundled resources (fonts/, external/ ...)
DATA_DIR  writable user data (config.yaml, smartscreen.log, preview.png ...)
EXE_DIR   folder of the running exe (frozen) or the app folder (dev)
"""
import os
import sys

FROZEN = bool(getattr(sys, "frozen", False))
_APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if FROZEN:
    EXE_DIR = os.path.dirname(os.path.abspath(sys.executable))
    RES_DIR = getattr(sys, "_MEIPASS", EXE_DIR)  # onedir: <exe dir>\_internal
    _base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
    DATA_DIR = os.path.join(_base, "Smart-Screen")
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
    except OSError:
        pass
else:
    EXE_DIR = RES_DIR = DATA_DIR = _APP_DIR

CONFIG_PATH = os.path.join(DATA_DIR, "config.yaml")
LOG_PATH = os.path.join(DATA_DIR, "smartscreen.log")
PREVIEW_PATH = os.path.join(DATA_DIR, "preview.png")
