# PyInstaller spec for SignDesk
from PyInstaller.utils.hooks import collect_all
pymupdf_datas, pymupdf_binaries, pymupdf_hidden = collect_all('fitz')
pil_datas, pil_binaries, pil_hidden = collect_all('PIL')

a = Analysis(
    ['sign_desk.py'],
    pathex=[],
    binaries=pymupdf_binaries + pil_binaries,
    datas=pymupdf_datas + pil_datas,
    hiddenimports=pymupdf_hidden + pil_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name='MultiSignDesk',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
)
