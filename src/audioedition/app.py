"""Application entry point."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QFileOpenEvent, QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from audioedition import APP_NAME, ORG_DOMAIN, ORG_NAME, RESOURCES, __version__
from audioedition.core.running_order import OPEN_EXTENSIONS
from audioedition.errors import log, setup_logging, store_package_family
from audioedition.settings import load_settings, migrate_from_kards4
from audioedition.ui.main_window import MainWindow


class AudioEditionApplication(QApplication):
    """Handles macOS "open document" events (double-clicking a running order in Finder)."""

    def __init__(self, argv: list[str]):
        super().__init__(argv)
        self.window: MainWindow | None = None
        self.pending: list[Path] = []

    def event(self, e: QEvent) -> bool:
        if e.type() == QEvent.Type.FileOpen and isinstance(e, QFileOpenEvent):
            path = Path(e.file())
            if path.suffix.lower() in OPEN_EXTENSIONS:
                if self.window:
                    self.window.load_order_file(path)
                else:
                    self.pending.append(path)
            return True
        return super().event(e)


_preloaded: list = []
_preload_failures: list[str] = []  # logged once logging is set up


def preload_qt_libraries_for_store_app() -> int:
    """Load the bundled Qt and FFmpeg DLLs up front in the Microsoft Store (MSIX) app.

    Qt loads its SVG and multimedia plugins only when they are first needed, and Windows then
    looks for the libraries they depend on (Qt6Svg.dll, avcodec-*.dll ...). For a Store app it
    ignores the folders PyInstaller adds to the search, so the icons, the logo and preview
    playback would silently fail. A library that is already loaded is always found. Returns how
    many were loaded (0 outside the Store app)."""
    if not getattr(sys, "frozen", False) or not store_package_family():
        return 0
    import ctypes

    # ctypes loads each with its own folder searched, so they find each other in any order.
    for dll in sorted((Path(sys._MEIPASS) / "PySide6").glob("*.dll")):
        try:
            _preloaded.append(ctypes.WinDLL(str(dll)))
        except OSError as exc:
            _preload_failures.append(f"{dll.name}: {exc}")
    return len(_preloaded)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    preload_qt_libraries_for_store_app()
    QCoreApplication.setOrganizationName(ORG_NAME)
    QCoreApplication.setOrganizationDomain(ORG_DOMAIN)
    QCoreApplication.setApplicationName(APP_NAME)
    QCoreApplication.setApplicationVersion(__version__)
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = AudioEditionApplication(argv)
    setup_logging()
    if _preloaded or _preload_failures:
        log.info("Store app: preloaded %d Qt libraries", len(_preloaded))
    for failure in _preload_failures:
        log.warning("Could not preload %s", failure)
    app.setWindowIcon(QIcon(str(RESOURCES / "logo.svg")))

    if "--self-test" in argv[1:]:
        from audioedition.selftest import run

        return run(app)

    if migrate_from_kards4():
        log.info("Copied settings from KARDS4")
    window = MainWindow(load_settings())
    # Follow the OS when it switches between light and dark.
    app.styleHints().colorSchemeChanged.connect(lambda *_: window.apply_theme())
    app.window = window
    window.show()

    # Windows passes a double-clicked running order on the command line.
    files = [
        Path(a) for a in argv[1:] if Path(a).suffix.lower() in OPEN_EXTENSIONS and Path(a).is_file()
    ]
    for path in (files + app.pending)[:1]:
        window.load_order_file(path)

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
