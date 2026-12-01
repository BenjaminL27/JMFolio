# PyInstaller build description. Build with:  pyinstaller --noconfirm JMFolio.spec
# One-folder build: dist/JMFolio/ on Windows and Linux, dist/JMFolio.app on macOS.
# A one-file build is avoided on purpose: it unpacks itself into the system temp
# folder on every start and leaves that copy behind when it crashes.
import sys
from pathlib import Path

ROOT = Path(SPECPATH)
sys.path.insert(0, str(ROOT))
from app_paths import VERSION  # noqa: E402

a = Analysis(
    [str(ROOT / "folio.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "tessdata"), "tessdata")],
    hiddenimports=["tesserocr"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="JMFolio",
    console=False,
    upx=False,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="JMFolio", upx=False)
if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="JMFolio.app",
        bundle_identifier="io.github.expldfsh.jmfolio",
        version=VERSION,
        info_plist={"NSHighResolutionCapable": True},
    )
