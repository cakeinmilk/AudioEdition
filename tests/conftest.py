import os
import shutil
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

FIXTURE = Path(__file__).parent / "fixtures" / "tone.mp3"


@pytest.fixture(autouse=True)
def no_unexpected_dialogs(monkeypatch):
    """A message box nobody answers would hang a headless test run; fail instead.

    Tests that expect a dialog monkeypatch it themselves (after this fixture has run).
    """
    from PySide6.QtWidgets import QDialog, QMessageBox

    def unexpected(*args, **kwargs):
        text = next((a for a in args if isinstance(a, str) and a != "AudioEdition"), "")
        raise AssertionError(f"Unexpected dialog: {text!r}")

    for name in ("information", "warning", "critical", "question"):
        monkeypatch.setattr(QMessageBox, name, unexpected)
    monkeypatch.setattr(QMessageBox, "exec", unexpected)
    monkeypatch.setattr(QDialog, "exec", unexpected)


@pytest.fixture
def make_mp3(tmp_path):
    """Create a real (2-second) MP3 at tmp_path/<folder>/<name>."""

    def _make(name: str, folder: str = "src", artist: str | None = None) -> Path:
        directory = tmp_path / folder
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / name
        shutil.copy(FIXTURE, path)
        if artist is not None:
            from mutagen.id3 import ID3, TPE1

            tags = ID3()
            tags.add(TPE1(encoding=3, text=[artist]))
            tags.save(path)
        return path

    return _make
