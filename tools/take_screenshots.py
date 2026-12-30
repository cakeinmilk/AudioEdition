"""Regenerate the screenshots in docs/images/.

    python tools/take_screenshots.py

Needs ffmpeg on the PATH to make the sample tracks. Runs without showing a window.

On Windows, Qt's offscreen mode has no proper fonts, so take them on the real desktop instead
(the windows flash up briefly):

    set QT_QPA_PLATFORM=windows        (PowerShell: $env:QT_QPA_PLATFORM = "windows")
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "images"
sys.path.insert(0, str(ROOT / "src"))

SAMPLES = {
    "Headlines.mp3": 95,
    "Local News - Council Budget.mp3": 412,
    "Local News - New Library Opens.mp3": 268,
    "Sport & Weather.mp3": 305,
    "What's On This Week.mp3": 198,
    "Letters Page.mp3": 341,
    "Feature - Village Fete.mp3": 522,
    "Puzzle Corner.mp3": 176,
    "Recipe of the Week.mp3": 233,
    "Community Notices.mp3": 150,
}


def make_samples(folder: Path) -> None:
    for name, seconds in SAMPLES.items():
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=r=8000:cl=mono",
                "-t",
                str(seconds),
                "-b:a",
                "8k",
                str(folder / name),
            ],
            check=True,
        )


def main() -> int:
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QApplication

    from audioedition.settings import Settings
    from audioedition.ui.main_window import MainWindow
    from audioedition.ui.settings_dialog import SettingsDialog

    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    src = tmp / "This week's recordings"
    src.mkdir()
    make_samples(src)

    app = QApplication(sys.argv)
    for theme in ("light", "dark"):
        settings = Settings(
            last_source_dir=str(src),
            theme=theme,
            target_minutes=45,
            issue_number=2866,
            album_prefix="RTN",
            album_artist="RTN",
            keep_artist_keywords=["BBC"],
            tags_set_up=True,
        )
        w = MainWindow(settings, QSettings(str(tmp / "s.ini"), QSettings.Format.IniFormat))
        w.resize(1100, 700)
        w.show()
        lst = w.source_list
        for row in (0, 1, 3, 5, 6):
            lst.topLevelItem(row).setSelected(True)
        w.add_selected()
        w.order_list.clearSelection()
        w.order_list.topLevelItem(2).setSelected(True)
        # Show a neutral path, not the temporary folder (which contains the user name).
        w.source_path.setText(r"C:\Recordings\This week's recordings")
        app.processEvents()
        w.grab().save(str(OUT / f"main-window-{theme}.png"))

        if theme == "light":
            d = SettingsDialog(settings, w)
            d.show()
            app.processEvents()
            d.grab().save(str(OUT / "settings.png"))
            d.close()
        w.dirty = False
        w.close()
    print(f"Screenshots written to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
