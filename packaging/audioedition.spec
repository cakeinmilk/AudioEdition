# PyInstaller build recipe for AudioEdition (Windows and macOS).
#
#   pyinstaller packaging/audioedition.spec --noconfirm
#
# Output:
#   Windows: dist/AudioEdition/AudioEdition.exe (a folder; audioedition.iss makes the installer)
#   macOS:   dist/AudioEdition.app       (packaged into a .dmg by the release workflow)
#
# The icons are generated from src/audioedition/resources/logo.png by packaging/make_icons.py.

import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
sys.path.insert(0, str(ROOT / "src"))
from audioedition import APP_NAME, __version__  # noqa: E402

ICON_WIN = str(ROOT / "packaging" / "build" / "audioedition.ico")
ICON_MAC = str(ROOT / "packaging" / "build" / "audioedition.icns")

# Qt modules AudioEdition never uses; leaving them out keeps the download small.
EXCLUDES = [
    "tkinter",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtGraphs", "PySide6.QtLocation", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuick3D", "PySide6.QtQuickWidgets",
    "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtWebChannel", "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets", "PySide6.QtWebSockets", "PySide6.QtBluetooth",
    "PySide6.QtPositioning", "PySide6.QtSensors", "PySide6.QtSerialPort", "PySide6.QtDesigner",
    "PySide6.QtMultimediaWidgets", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
    "PySide6.QtVirtualKeyboard",
    "ssl",  # AudioEdition never goes online
]

# Qt libraries and plugins that PyInstaller collects but AudioEdition never uses (about 60 MB on Windows).
# The touch-screen virtual keyboard plugin is what drags in Qt Quick and QML. Qt Network stays:
# Qt Multimedia needs it. After changing this, build and run `AudioEdition --self-test` (CI does).
DROP = [
    r"(^|/)(lib)?qt6?(quick|qml|virtualkeyboard|pdf|multimediawidgets)",  # incl. macOS frameworks
    r"/translations/",  # Qt's own translations; AudioEdition is English only
    r"/plugins/(platforminputcontexts|tls|networkinformation|generic)/",
    r"/plugins/imageformats/(?!(lib)?q(svg|ico)\.)",  # SVG for the icons; PNG is built in
    r"/plugins/platforms/(lib)?q(minimal|offscreen|direct2d)\.",
]
if sys.platform == "win32":
    DROP += [
        r"(^|/)opengl32sw\.dll$",  # software OpenGL, for Qt Quick
        r"(^|/)qt6opengl\.dll$",  # only Qt Quick uses it on Windows
        r"(^|/)lib(crypto|ssl)-3-x64\.dll$",  # Qt's TLS (Python's libcrypto-3.dll stays)
    ]
_DROP = re.compile("|".join(DROP), re.IGNORECASE)


def _trim(toc, kind):
    keep, dropped = [], []
    for entry in toc:
        (dropped if _DROP.search("/" + entry[0].replace("\\", "/")) else keep).append(entry)
    size = sum(Path(e[1]).stat().st_size for e in dropped if Path(e[1]).is_file())
    print(f"audioedition.spec: left out {len(dropped)} {kind} ({size / 1e6:.1f} MB)")
    return keep


a = Analysis(
    [str(ROOT / "src" / "audioedition" / "app.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(ROOT / "src" / "audioedition" / "resources"), "audioedition/resources"),
        # The user guide is shown inside the app (Help > AudioEdition User Guide).
        (str(ROOT / "docs" / "user-guide.md"), "audioedition/resources/help"),
        (str(ROOT / "docs" / "images"), "audioedition/resources/help/images"),
    ],
    hiddenimports=["PySide6.QtMultimedia", "PySide6.QtSvg"],
    excludes=EXCLUDES,
    noarchive=False,
)
a.binaries = _trim(a.binaries, "Qt binaries")
a.datas = _trim(a.datas, "Qt data files")

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    console=False,
    upx=False,
    icon=ICON_WIN if sys.platform == "win32" else ICON_MAC,
    version=str(ROOT / "packaging" / "build" / "version_info.txt") if sys.platform == "win32" else None,
    argv_emulation=False,
)

coll = COLLECT(exe, a.binaries, a.datas, name=APP_NAME, upx=False)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name=f"{APP_NAME}.app",
        icon=ICON_MAC,
        bundle_identifier="uk.org.rtn.audioedition",
        version=__version__,
        info_plist={
            "CFBundleDisplayName": APP_NAME,
            "CFBundleShortVersionString": __version__,
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,  # allow dark mode
            "LSMinimumSystemVersion": "13.0",
            "CFBundleDocumentTypes": [
                {
                    "CFBundleTypeName": "AudioEdition running order",
                    "CFBundleTypeExtensions": ["audioedition"],
                    "CFBundleTypeRole": "Editor",
                }
            ],
        },
    )
