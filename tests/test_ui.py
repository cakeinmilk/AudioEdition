"""Smoke tests of the main window, run headless (QT_QPA_PLATFORM=offscreen)."""

import pytest
from mutagen.id3 import ID3
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QFileDialog, QMessageBox

from audioedition.core.running_order import save_running_order
from audioedition.core.tracks import read_track
from audioedition.settings import Settings
from audioedition.ui import icons
from audioedition.ui.main_window import MainWindow
from audioedition.ui.settings_dialog import SettingsDialog


@pytest.fixture
def window(qtbot, tmp_path, make_mp3, monkeypatch):
    for n in ("Track 1.mp3", "Track 2.mp3", "Track 3.mp3"):
        make_mp3(n)
    monkeypatch.setattr("audioedition.ui.main_window.open_folder", lambda p: None)
    # Closing a window with an unsaved running order asks first; answer "Yes" in tests.
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    qs = QSettings(str(tmp_path / "settings.ini"), QSettings.Format.IniFormat)
    settings = Settings(
        last_source_dir=str(tmp_path / "src"),
        open_folder_after_export=False,
        album_prefix="RTN",
        album_artist="RTN",
        keep_artist_keywords=["BBC"],
        tags_set_up=True,
    )
    w = MainWindow(settings, qs)
    qtbot.addWidget(w)
    w.dirty = False
    return w


def names(lst):
    return [t.filename for t in lst.tracks()]


def select(lst, *rows):
    lst.setCurrentItem(lst.topLevelItem(rows[0]))
    lst.clearSelection()
    for r in rows:
        lst.topLevelItem(r).setSelected(True)


def test_loads_last_folder(window):
    assert names(window.source_list) == ["Track 1.mp3", "Track 2.mp3", "Track 3.mp3"]
    assert not window.export_button.isEnabled()


def test_add_reorder_remove(window):
    select(window.source_list, 0, 2)
    window.add_selected()
    assert names(window.order_list) == ["Track 1.mp3", "Track 3.mp3"]
    assert names(window.source_list) == ["Track 2.mp3"]
    assert window.export_button.isEnabled()
    assert window.order_list.topLevelItem(0).text(0) == "01"

    select(window.order_list, 1)
    window.move("top")
    assert names(window.order_list) == ["Track 3.mp3", "Track 1.mp3"]
    assert window.order_list.selected_rows() == [0]
    window.move("down")
    assert names(window.order_list) == ["Track 1.mp3", "Track 3.mp3"]
    window.move("up")
    window.move("bottom")
    assert names(window.order_list) == ["Track 1.mp3", "Track 3.mp3"]

    window.remove_selected()
    assert names(window.order_list) == ["Track 1.mp3"]
    assert names(window.source_list) == ["Track 2.mp3", "Track 3.mp3"]


def test_filter(window):
    window.filter.setText("2")
    assert names(window.source_list) == ["Track 2.mp3"]


def test_changing_folder_keeps_running_order_working(window, make_mp3, tmp_path):
    select(window.source_list, 0)
    window.add_selected()
    make_mp3("Other.mp3", folder="other")
    window.load_source_folder(tmp_path / "other")
    select(window.source_list, 0)
    window.add_selected()
    assert names(window.order_list) == ["Track 1.mp3", "Other.mp3"]
    assert all(t.readable for t in window.order_list.tracks())


def test_export(window, tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(out))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    window.issue.setValue(2866)
    select(window.source_list, 0, 1)
    window.add_selected()
    window.export()
    assert sorted(p.name for p in out.iterdir()) == ["01_Track_1.mp3", "02_Track_2.mp3"]
    assert str(ID3(out / "01_Track_1.mp3")["TALB"]) == "RTN2866"
    assert window.settings.issue_number == 2866
    assert window.settings.last_exported_issue == 2866
    assert not window.dirty


def test_export_needs_issue_number(window, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: shown.append(a[2]))
    picked = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: picked.append(1))
    select(window.source_list, 0)
    window.add_selected()
    assert window.issue.text() == "Not set"
    window.export()
    assert shown and "issue number" in shown[0]
    assert not picked  # stopped before asking for a folder


def test_new_order_moves_to_next_issue(window, monkeypatch):
    window.settings.issue_number = window.settings.last_exported_issue = 2866
    select(window.source_list, 0)
    window.add_selected()
    window.new_order()
    assert window.issue.value() == 2867
    assert window.settings.album == "RTN2867"


def test_reexporting_an_issue_warns(window, tmp_path, monkeypatch):
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(out))
    warned = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda *a, **k: warned.append(a[2]) or QMessageBox.StandardButton.No
    )
    window.settings.last_exported_issue = 2866
    window.issue.setValue(2866)
    select(window.source_list, 0)
    window.add_selected()
    window.export()
    assert "RTN2866 is not after the last issue exported" in warned[0]
    assert not list(out.iterdir())


def test_opening_and_closing_tracks(window, make_mp3, tmp_path, monkeypatch):
    sig = make_mp3("sig tune.mp3", folder="pinned")
    window.settings.opening_track = str(sig)
    window.settings.closing_track = str(sig)
    window._load_pinned()
    window.issue.setValue(2866)
    select(window.source_list, 0)
    window.add_selected()
    assert window.order_list.topLevelItem(0).text(0) == "02"
    assert [t.filename for t in window.export_tracks()] == [
        "sig tune.mp3",
        "Track 1.mp3",
        "sig tune.mp3",
    ]

    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(out))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    # The same file twice is a warning; accept it.
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Yes)
    window.export()
    assert sorted(p.name for p in out.iterdir()) == [
        "01_sig_tune.mp3",
        "02_Track_1.mp3",
        "03_sig_tune.mp3",
    ]


@pytest.mark.parametrize("extension", [".audioedition", ".kards"])
def test_open_saved_order(window, make_mp3, tmp_path, extension):
    t = read_track(make_mp3("Saved.mp3", folder="elsewhere"))
    path = tmp_path / f"ed{extension}"
    save_running_order(path, [t], issue=2870)
    window.load_order_file(path)
    assert names(window.order_list) == ["Saved.mp3"]
    assert window.issue.value() == 2870
    assert window.issue.text() == "RTN2870"


def test_unsaved_order_asks_before_quitting(window, monkeypatch):
    asked = []
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *a, **k: asked.append(1) or QMessageBox.StandardButton.No,
    )
    select(window.source_list, 0)
    window.add_selected()
    assert window.dirty
    assert not window.close()
    assert asked
    window.dirty = False


def test_theme_switch(window):
    for theme in ("dark", "light", "system"):
        window.settings.theme = theme
        window.apply_theme()


def test_all_icons_render(qapp):
    for name in icons.names():
        assert not icons.icon(name, "#000000").isNull(), name


def test_help_dialog_shows_user_guide(window):
    window.open_help()
    text = window.help_dialog.browser.toPlainText()
    assert "AudioEdition" in text
    window.help_dialog.close()


def test_help_contents_links_jump_to_headings(window):
    from PySide6.QtCore import QUrl

    window.open_help()
    dialog = window.help_dialog
    dialog._open_link(QUrl("#keyboard-shortcuts"))
    assert dialog.browser.textCursor().block().text() == "Keyboard shortcuts"
    dialog.close()


def test_folder_with_only_subfolders_offers_to_show_them(window, make_mp3, tmp_path, monkeypatch):
    make_mp3("Nested.mp3", folder="parent/Week 40")
    asked = []
    monkeypatch.setattr(
        QMessageBox, "question", lambda *a, **k: asked.append(a) or QMessageBox.StandardButton.Yes
    )
    window.load_source_folder(tmp_path / "parent")
    assert asked
    assert names(window.source_list) == ["Nested.mp3"]
    assert "including subfolders" in window.source_path.text()
    window.refresh_source()  # keeps showing subfolders without asking again
    assert names(window.source_list) == ["Nested.mp3"] and len(asked) == 1


def test_declining_subfolders_and_empty_folder_message(window, make_mp3, tmp_path, monkeypatch):
    make_mp3("Nested.mp3", folder="parent/Week 40")
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    window.load_source_folder(tmp_path / "parent")
    assert names(window.source_list) == []
    assert "no MP3 files found" in window.source_path.text()


def test_folder_error_is_shown_not_swallowed(window, tmp_path, monkeypatch):
    shown = []
    monkeypatch.setattr("audioedition.ui.main_window.show_error", lambda *a: shown.append(a))
    window.load_source_folder(tmp_path / "does not exist")
    assert shown and "does not exist" in shown[0][0]


def test_clean_up_usb_stick(window, tmp_path, monkeypatch):
    from audioedition.core.macfiles import APPLEDOUBLE_MAGIC

    stick = tmp_path / "stick"
    stick.mkdir()
    (stick / "01_News.mp3").write_bytes(b"audio")
    (stick / "._01_News.mp3").write_bytes(APPLEDOUBLE_MAGIC + b"\0" * 20)
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(stick))
    asked, told = [], []
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *a, **k: asked.append(a[2]) or QMessageBox.StandardButton.Yes,
    )
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: told.append(a[2]))
    window.clean_up_folder()
    assert "Found 1 hidden Mac file" in asked[0] and "._01_News.mp3" in asked[0]
    assert "Removed 1" in told[0]
    assert sorted(p.name for p in stick.iterdir()) == ["01_News.mp3"]

    window.clean_up_folder()  # nothing left to do
    assert "No hidden Mac files" in told[1]


def _fresh_install(window):
    window.settings.album_prefix = window.settings.album_artist = ""
    window.settings.keep_artist_keywords = []
    window.settings.tags_set_up = False
    window._update_issue_prefix()


def test_first_export_asks_how_to_tag(window, tmp_path, monkeypatch):
    _fresh_install(window)
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: str(out))
    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    intros = []

    def fill_in(dialog):
        intros.append(dialog.findChildren(type(dialog.album_preview))[0].text())
        dialog.album_prefix.setText("TTN")
        dialog.album_artist.setText("Talking News")
        return 1

    monkeypatch.setattr(SettingsDialog, "exec", fill_in)
    window.issue.setValue(12)
    select(window.source_list, 0)
    window.add_selected()
    window.export()
    assert "first export" in intros[0]
    tags = ID3(out / "01_Track_1.mp3")
    assert str(tags["TALB"]) == "TTN12" and str(tags["TPE2"]) == "Talking News"
    assert window.settings.tags_set_up and window.issue.text() == "TTN12"
    # Only the first time.
    monkeypatch.setattr(SettingsDialog, "exec", lambda d: pytest.fail("asked twice"))
    warned = []
    monkeypatch.setattr(
        QMessageBox, "warning", lambda *a, **k: warned.append(a[2]) or QMessageBox.StandardButton.No
    )
    window.export()
    assert "not after the last issue exported (TTN12)" in warned[0]


def test_cancelling_tag_setup_cancels_the_export(window, monkeypatch):
    _fresh_install(window)
    monkeypatch.setattr(SettingsDialog, "exec", lambda d: 0)
    picked = []
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *a, **k: picked.append(1))
    window.issue.setValue(12)
    select(window.source_list, 0)
    window.add_selected()
    window.export()
    assert not picked and not window.settings.tags_set_up


def test_settings_change_the_issue_prefix(window, monkeypatch):
    window.issue.setValue(5)
    assert window.issue.text() == "RTN5"

    def change(dialog):
        dialog.album_prefix.setText("Edition ")
        return 1

    monkeypatch.setattr(SettingsDialog, "exec", change)
    window.open_settings()
    assert window.issue.text() == "Edition 5" and window.settings.album == "Edition 5"


def test_restore_defaults_keeps_the_tags(window):
    window.settings.theme = "dark"
    dialog = SettingsDialog(window.settings, window)
    dialog._restore_defaults()
    result = dialog.result_settings()
    assert (result.album_prefix, result.album_artist) == ("RTN", "RTN")
    assert result.theme == "system"


def test_about_links_to_rtn_page_and_github(window, monkeypatch):
    shown = []
    monkeypatch.setattr(QMessageBox, "about", lambda *a: shown.append(a[2]))
    window.show_about()
    assert "https://www.rtn.org.uk/about-us/audioedition" in shown[0]
    assert "https://github.com/cakeinmilk/AudioEdition" in shown[0]
    assert "@" not in shown[0]  # no email address


def test_output_folder_starts_in_documents(window, tmp_path, monkeypatch):
    from audioedition.ui import main_window

    docs = tmp_path / "Documents"
    docs.mkdir()
    monkeypatch.setattr(main_window, "documents_dir", lambda: str(docs))
    started = []
    monkeypatch.setattr(
        QFileDialog, "getExistingDirectory", lambda *a, **k: started.append(a[2]) or ""
    )
    window.issue.setValue(2866)
    select(window.source_list, 0)
    window.add_selected()

    window.settings.last_output_dir = ""
    window.export()
    window.settings.last_output_dir = str(tmp_path / "unplugged USB stick")
    window.export()
    window.settings.last_output_dir = str(tmp_path)
    window.export()
    window.clean_up_folder()
    assert started == [str(docs), str(docs), str(tmp_path), str(tmp_path)]


def test_documents_folder_is_a_full_path():
    from pathlib import Path

    from audioedition.ui.main_window import documents_dir

    assert Path(documents_dir()).is_absolute()
