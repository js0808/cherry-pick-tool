# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['E:\\WareHouse\\python\\cherry_pick_tool\\main.py'],
    pathex=[],
    binaries=[],
    datas=[('E:\\WareHouse\\python\\cherry_pick_tool\\styles', 'styles')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='CherryPickTool',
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
    icon=['E:\\WareHouse\\python\\cherry_pick_tool\\icon.ico'],
)
