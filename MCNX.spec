# -*- mode: python ; coding: utf-8 -*-
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 istefanexo (https://github.com/istefanexo)
"""Receita PyInstaller portatil da interface moderna WebView2 do MCNX."""

import os
from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs, collect_submodules

ROOT = os.path.abspath(SPECPATH)

datas = [
    (os.path.join(ROOT, 'web', 'index.html'), 'web'),
    (os.path.join(ROOT, 'web', 'app.js'), 'web'),
    (os.path.join(ROOT, 'web', 'skin3d.js'), 'web'),
    (os.path.join(ROOT, 'web', 'features.js'), 'web'),
    (os.path.join(ROOT, 'web', 'style.css'), 'web'),
    (os.path.join(ROOT, 'web', 'theme.js'), 'web'),
    (os.path.join(ROOT, 'web', 'loading.html'), 'web'),
    (os.path.join(ROOT, 'mcnx.ico'), '.'),
    (os.path.join(ROOT, 'mcnx_shortcut.ico'), '.'),
    (os.path.join(ROOT, 'mcnx_header.png'), '.'),
    (os.path.join(ROOT, 'LICENSE'), '.'),
    (os.path.join(ROOT, 'NOTICE'), '.'),
]
datas += collect_data_files('webview', includes=['lib/**', 'js/**'])
datas += collect_data_files('pythonnet')
datas += collect_data_files('clr_loader')

binaries = []
binaries += collect_dynamic_libs('clr_loader')
binaries += collect_dynamic_libs('pythonnet')

hiddenimports = [
    'mcnx_api', 'mcnx_core', 'mcnx', 'mcnx_mods', 'mcnx_cf', 'mcnx_scan',
    'mcnx_skin', 'mcnx_capes', 'mcnx_neoforge', 'mcnx_splash_win32', 'mcnx_ui_kit', 'mcnx_v3', 'mcnx_bedrock', 'mcnx_updater',
    'mcnx_profiles', 'mcnx_modpacks',
    'webview.platforms.winforms', 'webview.platforms.edgechromium',
    'clr', 'pythonnet', 'clr_loader', 'cffi', 'bottle', 'proxy_tools',
]
hiddenimports += collect_submodules('clr_loader')

a = Analysis(
    [os.path.join(ROOT, 'mcnx_app.py')],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', '_tkinter', 'tkinterdnd2', 'PIL', 'sqlite3',
        'unittest', 'pydoc', 'doctest', 'xmlrpc', 'pdb', 'difflib',
        'curses', 'lib2to3', 'test', 'tests',
        'setuptools', 'pkg_resources', 'pip', 'wheel',
        'jinja2', 'mako', 'pygments', 'cryptography',
        'webview.platforms.cocoa', 'webview.platforms.gtk',
        'webview.platforms.qt', 'webview.platforms.android',
    ],
    noarchive=False,
    optimize=2,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MCNX',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[os.path.join(ROOT, 'mcnx.ico')],
    version=os.path.join(ROOT, 'installer', 'version_info.txt'),
)
