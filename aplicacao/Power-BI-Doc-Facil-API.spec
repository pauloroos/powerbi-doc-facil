# PyInstaller spec - Power BI Doc Facil API
# Uso: pyinstaller Power-BI-Doc-Facil-API.spec

import json
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None

_root = Path(SPECPATH)


def _read_app_version():
    package_path = _root / 'frontend' / 'package.json'
    with open(package_path, 'r', encoding='utf-8') as f:
        return json.load(f)['version']


def _version_tuple(version):
    parts = [int(part) for part in version.split('.')]
    return tuple((parts + [0, 0, 0, 0])[:4])


def _write_api_version_file(version):
    major, minor, patch, build = _version_tuple(version)
    win_version = f'{major}.{minor}.{patch}.{build}'
    generated_dir = _root / 'build'
    generated_dir.mkdir(exist_ok=True)
    generated_path = generated_dir / 'version_info_api.generated.txt'
    generated_path.write_text(
        f"""# Gerado automaticamente a partir de frontend/package.json.
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers=({major}, {minor}, {patch}, {build}),
    prodvers=({major}, {minor}, {patch}, {build}),
    mask=0x3F,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          u'040904B0',
          [
            StringStruct(u'CompanyName', u'Power BI Doc Facil'),
            StringStruct(u'FileDescription', u'Power BI Doc Facil - servico local'),
            StringStruct(u'FileVersion', u'{win_version}'),
            StringStruct(u'InternalName', u'Power-BI-Doc-Facil-API'),
            StringStruct(u'LegalCopyright', u''),
            StringStruct(u'OriginalFilename', u'Power-BI-Doc-Facil-API.exe'),
            StringStruct(u'ProductName', u'Power BI Doc Facil'),
            StringStruct(u'ProductVersion', u'{win_version}'),
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct(u'Translation', [1033, 1200])]),
  ]
)
""",
        encoding='utf-8',
    )
    return str(generated_path)


_app_version = _read_app_version()
_version_file = _write_api_version_file(_app_version)
_pbixray_hiddenimports = (
    collect_submodules('pbixray')
    + collect_submodules('kaitaistruct')
)
_pbip_hiddenimports = collect_submodules('pbipinspect')

a = Analysis(
    ['run_api.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('api', 'api'),
        ('core', 'core'),
        ('assets', 'assets'),
        ('frontend/package.json', 'frontend'),
    ],
    hiddenimports=[
        'uvicorn.logging', 'uvicorn.loops', 'uvicorn.loops.auto',
        'uvicorn.protocols', 'uvicorn.protocols.http', 'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets', 'uvicorn.protocols.websockets.auto',
        'apsw', 'xpress9',
    ] + _pbixray_hiddenimports + _pbip_hiddenimports,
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
    name='Power-BI-Doc-Facil-API',
    version=_version_file if os.path.isfile(_version_file) else None,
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
    icon='favicon.ico' if os.path.isfile('favicon.ico') else (os.path.join('assets', 'icon.ico') if os.path.isfile(os.path.join('assets', 'icon.ico')) else None),
)
