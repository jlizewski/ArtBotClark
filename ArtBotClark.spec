# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = [('resources', 'resources')]
binaries = []
hiddenimports = [
    'artbotclark.utils',
    'artbotclark.utils.app_data_utils',
    'artbotclark.utils.key_encryption',
    'artbotclark.dialogs',
    'artbotclark.dialogs.clickable_image_label',
    'artbotclark.dialogs.image_viewer_dialog',
    'artbotclark.dialogs.select_profile_dialog',
    'artbotclark.dialogs.pin_dialog',
    'artbotclark.dialogs.add_profile_dialog',
]
tmp_ret = collect_all('PyQt5')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]


a = Analysis(
    ['src\\artbotclark\\art_bot_clark.py'],
    pathex=['src'],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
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
    name='ArtBotClark',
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
