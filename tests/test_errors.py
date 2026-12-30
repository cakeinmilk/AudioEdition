import logging
import sys

from PySide6.QtCore import QStandardPaths

from audioedition import errors


def test_unexpected_errors_are_logged_and_shown(qapp, monkeypatch):
    QStandardPaths.setTestModeEnabled(True)
    root = logging.getLogger()
    handlers = list(root.handlers)
    shown = []
    monkeypatch.setattr(errors, "show_error", lambda *a: shown.append(a))
    try:
        errors.setup_logging()
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            sys.excepthook(*sys.exc_info())
        for h in root.handlers:
            h.flush()
        text = errors.log_file().read_text(encoding="utf-8")
        assert "Starting AudioEdition" in text and "RuntimeError: boom" in text
        assert shown and "boom" in shown[0][0]
    finally:
        sys.excepthook = sys.__excepthook__
        for h in root.handlers[:]:
            if h not in handlers:
                root.removeHandler(h)
                h.close()
        QStandardPaths.setTestModeEnabled(False)


def test_not_running_as_store_app():
    assert errors.store_package_family() is None


def test_store_app_logs_go_where_explorer_can_see_them(monkeypatch, tmp_path):
    monkeypatch.setattr(errors, "store_package_family", lambda: "Example.AudioEdition_abc123")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    expected = tmp_path / "Packages" / "Example.AudioEdition_abc123" / "LocalState"
    assert errors.log_dir() == expected and expected.is_dir()
