# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['E:/documentos/ia/onix/onix_autonomous.py'],
    pathex=[],
    binaries=[],
    datas=[('E:/documentos/ia/onix/skills', 'skills'), ('E:/documentos/ia/onix/system_prompt.md', '.'), ('E:/documentos/ia/onix/config.yaml', '.')],
    hiddenimports=['http.server', 'html', 'hmac', 'secrets', 'ipaddress', 'sqlite3', 'statistics', 'struct', 'csv', 'ctypes', 'uuid', 'wave', 'webbrowser', 'xml.etree.ElementTree', 'zipfile', 'zlib', 'concurrent.futures', 'importlib.util', 'urllib.request', 'urllib.parse', 'urllib.error', 'tkinter', 'tkinter.ttk', 'tkinter.scrolledtext', 'tkinter.filedialog', 'tkinter.messagebox', 'winreg', 'winsound'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='ONIX_standalone',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
