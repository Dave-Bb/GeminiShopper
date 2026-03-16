# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for GeminiShop
Build with: pyinstaller GeminiShop.spec
"""

import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect all submodules for packages that use dynamic imports
hidden_imports = [
    # PyQt6
    'PyQt6.QtCore',
    'PyQt6.QtGui',
    'PyQt6.QtWidgets',
    # qasync
    'qasync',
    # Google AI
    'google.genai',
    'google.genai.types',
    'google.ai',
    'google.ai.generativelanguage_v1beta',
    # Google ADK
    'google.adk',
    'google.adk.agents',
    'google.adk.runners',
    'google.adk.sessions',
    # Google Auth & API Client
    'google.auth',
    'google.auth.transport',
    'google.auth.transport.requests',
    'google_auth_oauthlib',
    'google_auth_oauthlib.flow',
    'googleapiclient',
    'googleapiclient.discovery',
    'googleapiclient.errors',
    # Other dependencies
    'keyring',
    'keyring.backends',
    'keyring.backends.Windows',
    'mss',
    'PIL',
    'PIL.Image',
    'pyaudio',
    'asyncio',
    'traceback',
    'json',
    'base64',
    'io',
]

# Collect additional submodules dynamically
hidden_imports += collect_submodules('google.genai')
hidden_imports += collect_submodules('google.adk')
hidden_imports += collect_submodules('keyring.backends')

# Collect data files (if any)
datas = []
datas += collect_data_files('google.genai', include_py_files=True)
datas += collect_data_files('google.adk', include_py_files=True)

# Analysis
a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Exclude unnecessary packages to reduce size
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'tkinter',
        'pytest',
        'setuptools',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# PYZ (Python ZIP archive)
pyz = PYZ(
    a.pure,
    a.zipped_data,
    cipher=block_cipher
)

# EXE
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='GeminiShop',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Set to False for GUI app (no console window)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon path here if you create an icon: icon='icon.ico'
)

# COLLECT (bundle everything into a folder)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='GeminiShop',
)
