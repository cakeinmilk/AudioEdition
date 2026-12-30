"""Logging and the last-resort error handler.

The packaged apps have no console, so without this an unexpected error would vanish and the
app would just appear to do nothing. Instead every error is written to a log file and shown
to the user.

Log file (audioedition.log) folder:
  Windows  %LOCALAPPDATA%\\Richmond Talking News\\AudioEdition
  macOS    ~/Library/Application Support/Richmond Talking News/AudioEdition
(Help > Show Log Files opens the folder.)
"""

from __future__ import annotations

import faulthandler
import logging
import sys
import traceback
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox

from audioedition import APP_NAME, ISSUES_URL, __version__

log = logging.getLogger("audioedition")
_fault_file = None


def log_dir() -> Path:
    path = Path(
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppLocalDataLocation)
    )
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_file() -> Path:
    return log_dir() / "audioedition.log"


def setup_logging() -> None:
    """Call after the application/organisation names are set (they decide the folder)."""
    global _fault_file
    handler = RotatingFileHandler(log_file(), maxBytes=1_000_000, backupCount=2, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root = logging.getLogger()
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    log.info("Starting %s %s on %s, Python %s", APP_NAME, __version__, sys.platform, sys.version)
    # Hard crashes (e.g. inside Qt) can't be caught in Python; faulthandler records them.
    _fault_file = open(log_dir() / "crash.log", "a", encoding="utf-8")  # noqa: SIM115
    faulthandler.enable(_fault_file)
    sys.excepthook = _excepthook


def _excepthook(exc_type, exc, tb) -> None:
    details = "".join(traceback.format_exception(exc_type, exc, tb))
    log.error("Unexpected error:\n%s", details)
    if QApplication.instance() is None:
        sys.__excepthook__(exc_type, exc, tb)
        return
    show_error(f"{exc_type.__name__}: {exc}", details)


def show_error(summary: str, details: str = "") -> None:
    box = QMessageBox(QApplication.activeWindow())
    box.setIcon(QMessageBox.Icon.Critical)
    box.setWindowTitle(APP_NAME)
    box.setText("Sorry, something went wrong.")
    box.setInformativeText(
        f"{summary}\n\nPlease tell whoever looks after {APP_NAME} for you, or report it at "
        f"{ISSUES_URL}, saying what you were doing and attaching the log file:\n{log_file()}"
    )
    if details:
        box.setDetailedText(details)
    box.exec()
