# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Smart-Screen (onedir, windowed).
# Build with:  .\build.ps1 -Build <N>   (or: .venv\Scripts\python.exe -m PyInstaller --clean --noconfirm smartscreen.spec)
# Output:      dist\Smart-Screen\Smart-Screen.exe + dist\Smart-Screen\_internal\
import glob
import os
import re

from PyInstaller.utils.hooks import collect_submodules
from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                  VarFileInfo, VarStruct, VSVersionInfo)

APP = SPECPATH  # noqa: F821  (defined by PyInstaller)


def _version():
    """VERSION / BUILD from core/version.py (build.ps1 rewrites them before building)."""
    src = open(os.path.join(APP, "core", "version.py"), encoding="utf-8").read()
    ver = re.search(r'^VERSION\s*=\s*"([^"]+)"', src, re.M).group(1)
    build = int(re.search(r"^BUILD\s*=\s*(\d+)", src, re.M).group(1))
    return ver, build


VERSION, BUILD = _version()
_nums = [int(x) for x in VERSION.split(".")][:3]
_nums += [0] * (3 - len(_nums))
FILEVERS = tuple(_nums + [BUILD])  # e.g. (1, 0, 0, 1)
VER_STR = f"{VERSION}.{BUILD}"
LABEL = f"v{VERSION} build {BUILD}" if BUILD > 0 else f"v{VERSION} dev"

version_info = VSVersionInfo(
    ffi=FixedFileInfo(filevers=FILEVERS, prodvers=FILEVERS, mask=0x3F, flags=0x0, OS=0x40004,
                      fileType=0x1, subtype=0x0, date=(0, 0)),
    kids=[
        StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "PluS98"),
            StringStruct("FileDescription", "Smart-Screen system monitor"),
            StringStruct("FileVersion", VER_STR),
            StringStruct("InternalName", "Smart-Screen"),
            StringStruct("LegalCopyright", "PluS98 - GPL-3.0"),
            StringStruct("OriginalFilename", "Smart-Screen.exe"),
            StringStruct("ProductName", "Smart-Screen"),
            StringStruct("ProductVersion", f"{VER_STR} ({LABEL})"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0409, 1200])]),
    ],
)

# --- our own code: core/ is a namespace package (no __init__.py), so list its modules explicitly
own = ["settings", "tools", "tools.preview", "library", "library.log"]
own += ["core." + os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(APP, "core", "*.py"))]
own += collect_submodules("library")

hidden = own + [
    "pystray._win32",
    "PIL.ImageTk", "PIL._tkinter_finder",
    "tkinter", "tkinter.ttk", "tkinter.messagebox",
    "serial", "serial.tools.list_ports", "serial.tools.list_ports_windows",
    "yaml", "psutil", "numpy",
    "clr", "pythonnet", "clr_loader", "clr_loader.netfx", "clr_loader.ffi", "clr_loader.ffi.netfx",
    "winreg", "ctypes",
]

# --- data (lands in _internal\ = core.paths.RES_DIR)
datas = []
for f in glob.glob(os.path.join(APP, "fonts", "*")):
    datas.append((f, "fonts"))
for f in glob.glob(os.path.join(APP, "external", "LibreHardwareMonitor", "*")):
    datas.append((f, os.path.join("external", "LibreHardwareMonitor")))
for f in glob.glob(os.path.join(APP, "assets", "*")):
    datas.append((f, "assets"))
# NOT bundled: external\PawnIO (installer runs it), wheels\, previews\, .venv\, config.yaml, logs

excludes = [
    "unittest", "doctest", "pydoc", "pydoc_data", "test", "lib2to3", "idlelib", "turtle", "turtledemo",
    "pip", "Xlib", "gi", "AppKit", "Foundation", "PyQt5", "PyQt6", "PySide2",
    "PySide6", "matplotlib", "IPython", "numpy.tests", "PIL.tests",
]

a = Analysis(  # noqa: F821
    [os.path.join(APP, "main.py")],
    pathex=[APP],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Smart-Screen",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=os.path.join(APP, "assets", "smartscreen.ico"),
    version=version_info,
    uac_admin=False,  # asInvoker; the scheduled task gives the elevated run (CPU temps)
    uac_uiaccess=False,
)
coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="Smart-Screen",
)
