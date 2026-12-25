# PyInstaller recipe for all three systems. Run it through the build scripts.
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT))
from cleansum import AUTHOR, __version__

APP = ROOT / "cleansum"
version = None
if sys.platform == "win32":
    from PyInstaller.utils.win32 import versioninfo as v
    n = tuple(map(int, __version__.split("."))) + (0,)
    words = {"CompanyName": AUTHOR, "FileDescription": "CleanSum mic planner", "FileVersion": __version__, "ProductName": "CleanSum",
             "ProductVersion": __version__, "LegalCopyright": f"Copyright 2026 {AUTHOR}. GPL-3.0", "OriginalFilename": "CleanSum.exe"}
    version = v.VSVersionInfo(ffi=v.FixedFileInfo(filevers=n, prodvers=n), kids=[
        v.StringFileInfo([v.StringTable("040904B0", [v.StringStruct(k, t) for k, t in words.items()])]),
        v.VarFileInfo([v.VarStruct("Translation", [1033, 1200])])])

a = Analysis(
    [str(ROOT / "packaging" / "launch.py")],
    pathex=[str(ROOT)],
    datas=[(str(APP / "qml"), "cleansum/qml"), (str(APP / "shaders" / "*.qsb"), "cleansum/shaders"), (str(APP / "mics.json"), "cleansum"),
           (str(APP / "icon.png"), "cleansum"), (str(ROOT / "THIRD-PARTY-NOTICES.md"), "."), (str(ROOT / "LICENSE"), "."), (str(ROOT / "packaging" / "licenses"), "licenses")],
    hiddenimports=["cleansum.shots"],
    excludes=["tkinter", "unittest", "pydoc", "PySide6.QtWidgets", "PySide6.QtSql", "PySide6.QtTest"],
)
# Parts of Qt this app never loads. The build scripts start the result and
# open every page, so anything wrongly listed here stops the build.
DROP = re.compile(r"(Controls[/\\](Material|Imagine|Universal|Fusion|FluentWinUI3|macOS|iOS|Windows|designer))|qmltooling|sqldrivers|"
                  r"Qt6?(Quick3D|Designer|Test|Sql|WebEngine|Pdf|Multimedia|Charts|QuickControls2(Material|Imagine|Universal|Fusion|FluentWinUI3))|"
                  r"PySide6[/\\](Qt[/\\])?translations|opengl32sw", re.I)
a.binaries = [t for t in a.binaries if not DROP.search(t[0])]
a.datas = [t for t in a.datas if not DROP.search(t[0])]

icon = str(ROOT / "packaging" / ("cleansum.icns" if sys.platform == "darwin" else "cleansum.ico"))
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="CleanSum" if sys.platform != "linux" else "cleansum",
          console=False, icon=icon, version=version, upx=False)
out = COLLECT(exe, a.binaries, a.datas, name="CleanSum", upx=False)
if sys.platform == "darwin":
    BUNDLE(out, name="CleanSum.app", icon=icon, bundle_identifier="com.alphabellsystems.cleansum", version=__version__, info_plist={
        "NSHighResolutionCapable": True, "NSHumanReadableCopyright": AUTHOR,
        "CFBundleDocumentTypes": [{"CFBundleTypeName": "CleanSum plan", "CFBundleTypeExtensions": ["cleansum"], "CFBundleTypeRole": "Editor"}]})
