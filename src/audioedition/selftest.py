"""``AudioEdition --self-test``: check that a built app really works, then quit.

The packaged apps leave out the parts of Qt that AudioEdition doesn't use (see
packaging/audioedition.spec).
A missing library only shows up when the feature that needs it is used, so this exercises each
feature for real: icons, the logo, loading MP3s, preview playback, exporting and tagging, the
user guide with its pictures, and the settings dialog. Nothing on the computer is changed: it
works in a temporary folder with temporary settings.

    Windows:  AudioEdition.exe --self-test
    macOS:    AudioEdition.app/Contents/MacOS/AudioEdition --self-test
    source:   python -m audioedition --self-test

Exit code 0 = passed. The report is printed (when there is a console), logged, and written to
selftest.txt in the log folder (Help > Show Log Files).
"""

from __future__ import annotations

import logging
import shutil
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSettings, QUrl
from PySide6.QtGui import QIcon, QTextDocument
from PySide6.QtWidgets import QApplication

from audioedition import APP_NAME, RESOURCES, __version__
from audioedition.errors import log_dir

log = logging.getLogger(__name__)
SAMPLE = RESOURCES / "selftest.mp3"
NAMES = ("Headlines.mp3", "Sport & Weather.mp3", "Café news.MP3")


class _Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.failed = 0

    def __call__(self, label: str, ok: bool | None, detail: str = "") -> None:
        word = {True: "PASS", False: "FAIL", None: "SKIP"}[ok]
        self.failed += ok is False
        self.lines.append(f"{word}  {label}" + (f"  ({detail})" if detail else ""))

    def run(self, label: str, check: Callable[[], tuple[bool | None, str]]) -> None:
        try:
            ok, detail = check()
        except Exception as exc:  # noqa: BLE001 - a crash in one check is a failure, not the end
            log.exception("Self-test check failed: %s", label)
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        self(label, ok, detail)


def _wait(app: QApplication, seconds: float, until: Callable[[], bool] = lambda: False) -> None:
    end = time.monotonic() + seconds
    while time.monotonic() < end and not until():
        app.processEvents()
        time.sleep(0.02)


def run(app: QApplication) -> int:
    from audioedition.core.export import run_export
    from audioedition.settings import Settings
    from audioedition.ui import icons
    from audioedition.ui.help_dialog import HelpDialog
    from audioedition.ui.main_window import MainWindow
    from audioedition.ui.settings_dialog import SettingsDialog

    report = _Report()
    # An error inside a Qt callback would normally open the "Sorry, something went wrong" box,
    # which nobody is there to close on a build server. Record it instead.
    unexpected: list[str] = []

    def excepthook(exc_type, exc, tb) -> None:
        log.error("Unexpected error during self-test", exc_info=(exc_type, exc, tb))
        unexpected.append(f"{exc_type.__name__}: {exc}")

    previous_hook, sys.excepthook = sys.excepthook, excepthook
    work = Path(tempfile.mkdtemp(prefix="audioedition-selftest-"))
    src, out = work / "source", work / "export"
    src.mkdir()
    out.mkdir()
    window = None
    try:
        platform = f"{sys.platform}, Qt platform {app.platformName()}"
        report(f"{APP_NAME} {__version__} on {platform}", True)

        def check_icons():
            bad = [n for n in icons.names() if icons.icon(n, "#000000").pixmap(24, 24).isNull()]
            return not bad, f"{len(icons.names())} icons" + (f", broken: {bad}" if bad else "")

        report.run("SVG icons draw", check_icons)
        report.run(
            "Logo loads",
            lambda: (not QIcon(str(RESOURCES / "logo.svg")).pixmap(64, 64).isNull(), ""),
        )

        for name in NAMES:
            shutil.copy(SAMPLE, src / name)
        settings = Settings(
            last_source_dir=str(src),
            open_folder_after_export=False,
            album_prefix="TEST",
            album_artist="Self-test",
            tags_set_up=True,
        )
        window = MainWindow(
            settings, QSettings(str(work / "settings.ini"), QSettings.Format.IniFormat)
        )
        window.show()
        _wait(app, 0.5)

        def check_folder():
            tracks = window.folder_tracks
            readable = [t for t in tracks if t.readable]
            return len(readable) == len(NAMES), f"{len(readable)} of {len(NAMES)} MP3s read"

        report.run("Source folder loads", check_folder)
        report.run("Preview playback", lambda: _check_playback(app, window, src / NAMES[0]))

        def check_export():
            tracks = [t for t in window.folder_tracks if t.readable]
            window.issue.setValue(2866)
            result = run_export(tracks, out, window.settings.tag_rules())
            from mutagen.id3 import ID3

            names = sorted(p.name for p in out.iterdir())
            albums = {str(ID3(p)["TALB"]) for p in out.iterdir()}
            ok = result.ok and len(names) == len(NAMES) and albums == {"TEST2866"}
            return ok, f"{names}, album {sorted(albums)}"

        report.run("Export, numbering and tags", check_export)

        def check_help():
            dialog = HelpDialog(window)
            doc = dialog.browser.document()
            text = dialog.browser.toPlainText()
            images = 0
            block = doc.begin()
            while block.isValid():
                it = block.begin()
                while not it.atEnd():
                    fmt = it.fragment().charFormat()
                    if fmt.isImageFormat():
                        image = doc.resource(
                            QTextDocument.ResourceType.ImageResource,
                            QUrl(fmt.toImageFormat().name()),
                        )
                        images += bool(image is not None and getattr(image, "width", lambda: 0)())
                    it += 1
                block = block.next()
            dialog.deleteLater()
            return "Exporting" in text and images > 0, f"{len(text)} characters, {images} pictures"

        report.run("User guide with pictures", check_help)

        def check_settings_dialog():
            dialog = SettingsDialog(window.settings, window)
            dialog.show()
            _wait(app, 0.2)
            dialog.close()
            return True, ""

        report.run("Settings dialog opens", check_settings_dialog)
    except Exception as exc:  # noqa: BLE001 - reported below
        log.exception("Self-test stopped")
        report("Self-test ran to the end", False, f"{type(exc).__name__}: {exc}")
    finally:
        if window is not None:
            window.player.stop()
            window.dirty = False
            window.close()
        _wait(app, 0.2)
        shutil.rmtree(work, ignore_errors=True)
        sys.excepthook = previous_hook
    report("No unexpected errors", not unexpected, "; ".join(unexpected))

    summary = "PASSED" if not report.failed else f"FAILED ({report.failed} problem(s))"
    text = "\n".join([*report.lines, "", f"Self-test {summary}"]) + "\n"
    (log_dir() / "selftest.txt").write_text(text, encoding="utf-8")
    log.info("Self-test:\n%s", text)
    if sys.stdout:
        print(text, end="", flush=True)
    return 1 if report.failed else 0


def _check_playback(app: QApplication, window, path: Path) -> tuple[bool | None, str]:
    from PySide6.QtMultimedia import QMediaDevices

    player = window.player.player
    if player is None:
        return False, "Qt Multimedia did not load"
    errors: list[str] = []
    player.errorOccurred.connect(lambda _e, message: errors.append(message))
    window.player.play(path)
    # Without a sound device (e.g. a build server) the file can still be opened and decoded;
    # only the clock may not move.
    _wait(app, 4, until=lambda: bool(errors) or player.position() > 300)
    position, duration = player.position(), player.duration()
    window.player.stop()
    detail = f"position {position} ms of {duration} ms"
    if errors:
        return False, f"{errors[0]}; {detail}"
    if position > 300:
        return True, detail
    if not QMediaDevices.audioOutputs():
        return (duration > 0 or None), f"no sound device here; {detail}"
    return False, f"did not start playing; {detail}"
