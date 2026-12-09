# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_submodules

truststore_hidden = sorted(
    set(collect_submodules('truststore') + ['truststore', 'truststore._windows'])
)

a = Analysis(
    ['export_planning_portable.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=truststore_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'pandas', 'numpy', 'scipy', 'matplotlib', 'PIL', 'pytest',
        'cryptography', 'OpenSSL', 'cffi', '_cffi_backend',
        'unittest', 'pydoc', 'doctest', 'sqlite3', 'xmlrpc', 'distutils',
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Export_Planning_partage',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='Export_Planning_partage',
)
