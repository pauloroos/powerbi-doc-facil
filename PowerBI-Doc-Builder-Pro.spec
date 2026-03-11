# PyInstaller spec - PowerBI Doc Builder Pro
# Uso: pyinstaller PowerBI-Doc-Builder-Pro.spec

import os

block_cipher = None

# frontend/dist deve existir (npm run build)
frontend_dist = os.path.join('frontend', 'dist')
if not os.path.exists(os.path.join(frontend_dist, 'index.html')):
    raise SystemExit('Execute antes: cd frontend && npm run build')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('api', 'api'),
        ('core', 'core'),
        (os.path.join(frontend_dist, 'index.html'), os.path.join('frontend', 'dist')),
        (os.path.join(frontend_dist, 'assets'), os.path.join('frontend', 'dist', 'assets')),
        ('assets', 'assets'),
    ],
    hiddenimports=[
        'uvicorn.logging', 'uvicorn.loops', 'uvicorn.loops.auto',
        'uvicorn.protocols', 'uvicorn.protocols.http', 'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto',
        'webview',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PowerBI-Doc-Builder-Pro',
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
    icon=os.path.join('assets', 'icon.ico') if os.path.exists(os.path.join('assets', 'icon.ico')) else None,
)
