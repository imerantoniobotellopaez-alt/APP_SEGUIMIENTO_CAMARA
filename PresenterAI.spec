from PyInstaller.utils.hooks import collect_all, copy_metadata

datas = [("models", "models")]
binaries = []
hiddenimports = []


for paquete in (
    "ultralytics",
    "torch",
    "torchvision",
    "sounddevice",
    "_sounddevice_data",
    "imageio_ffmpeg",
):
    d, b, h = collect_all(paquete)
    datas += d
    binaries += b
    hiddenimports += h

for paquete in ("ultralytics", "torch", "torchvision"):
    try:
        datas += copy_metadata(paquete)
    except Exception:
        pass

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="PresenterAI",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PresenterAI",
)