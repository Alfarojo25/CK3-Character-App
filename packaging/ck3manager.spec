# PyInstaller spec. Build from the project root:
#   .venv/bin/pyinstaller packaging/ck3manager.spec --noconfirm
# Output: dist/CK3CharacterManager/ (folder with the program)

import os
from PyInstaller.utils.hooks import collect_submodules

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
APP_NAME = "CK3CharacterManager"

datas = [
    (os.path.join(ROOT, "locales", "*.json"), "locales"),
]

a = Analysis(
    [os.path.join(ROOT, "app.py")],
    pathex=[os.path.join(ROOT, "src")],
    datas=datas,
    hiddenimports=collect_submodules("ui") + collect_submodules("core") + collect_submodules("utils"),
    excludes=[
        # Test and dev tools (not used at runtime)
        "pytest", "unittest", "doctest", "pydoc", "pydoc_data", "idlelib", "lib2to3",
        "distutils", "test", "tkinter.test", "pdb",
        # Unused stdlib parts. Do NOT exclude urllib/ssl/email/http: pathlib and others need them.
        "multiprocessing", "concurrent", "asyncio", "curses", "sqlite3", "_sqlite3",
    ],
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    console=False,          # no black terminal window
    upx=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    name=APP_NAME,
)
