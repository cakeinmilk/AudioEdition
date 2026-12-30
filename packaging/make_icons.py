"""Generate platform icons and Windows version info into packaging/build/.

    python packaging/make_icons.py

Needs Pillow (in the "dev" extras) and PySide6. The source is src/audioedition/resources/logo.svg
(the logo on a rounded tile), drawn at 1024x1024 with Qt's SVG renderer.
"""

from __future__ import annotations

import io
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "src" / "audioedition" / "resources" / "logo.svg"
OUT = ROOT / "packaging" / "build"


def render_svg(path: Path, size: int) -> Image.Image:
    from PySide6.QtCore import QBuffer, QIODevice, Qt
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer

    app = QGuiApplication.instance() or QGuiApplication(["make_icons", "-platform", "offscreen"])
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    QSvgRenderer(str(path)).render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    del app
    return Image.open(io.BytesIO(bytes(buffer.data()))).convert("RGBA")


def version() -> str:
    text = (ROOT / "src" / "audioedition" / "__init__.py").read_text()
    return re.search(r'__version__ = "([^"]+)"', text).group(1)


def win_version_tuple(v: str) -> tuple[int, int, int, int]:
    nums = [int(n) for n in re.findall(r"\d+", v)][:4]
    return tuple(nums + [0] * (4 - len(nums)))  # type: ignore[return-value]


def write_version_info(v: str) -> None:
    t = win_version_tuple(v)
    (OUT / "version_info.txt").write_text(
        f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={t}, prodvers={t}),
  kids=[
    StringFileInfo([StringTable('080904B0', [
      StringStruct('CompanyName', 'Richmond Talking News'),
      StringStruct('FileDescription', 'AudioEdition'),
      StringStruct('FileVersion', '{v}'),
      StringStruct('ProductName', 'AudioEdition'),
      StringStruct('ProductVersion', '{v}')])]),
    VarFileInfo([VarStruct('Translation', [2057, 1200])])
  ]
)
""",
        encoding="utf-8",
    )


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    big = render_svg(SOURCE, 1024)
    big.save(OUT / "audioedition.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    big.save(OUT / "audioedition.icns")
    big.save(OUT / "audioedition.png")
    write_version_info(version())
    (OUT / "version.txt").write_text(version())
    print(f"Icons and version info written to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
