# PyInstaller spec for PC Checkup.
# The GitHub Actions workflow runs PyInstaller with the project directory
# (PC-Checkup-2.0.0) as its working directory. Use that directory directly
# instead of SPECPATH, which can resolve differently across PyInstaller
# invocation modes and previously pointed one level above the project.
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

ROOT = Path.cwd().resolve()
MAIN_SCRIPT = ROOT / "main.py"
ICON = ROOT / "assets" / "pc-checkup.ico"
MANIFEST = ROOT / "packaging" / "pc-checkup.manifest"

if not MAIN_SCRIPT.is_file():
    raise SystemExit(
        "No se encontró main.py en la carpeta de trabajo de PyInstaller: "
        f"{ROOT}. Ejecuta la compilación desde PC-Checkup-2.0.0."
    )
if not ICON.is_file():
    raise SystemExit(f"No se encontró el icono requerido: {ICON}")
if not MANIFEST.is_file():
    raise SystemExit(f"No se encontró el manifiesto requerido: {MANIFEST}")

analysis = Analysis(
    [str(MAIN_SCRIPT)],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[],
    hiddenimports=collect_submodules("psutil"),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "IPython", "notebook", "matplotlib", "pandas"],
    noarchive=False,
    optimize=1,
)

pyz = PYZ(analysis.pure)

exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="PC Checkup",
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
    icon=str(ICON),
    manifest=str(MANIFEST),
)

collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="PC Checkup",
)
