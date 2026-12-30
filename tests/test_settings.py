from PySide6.QtCore import QSettings

from audioedition.settings import Settings, load_settings, migrate_from_kards4, save_settings


def test_round_trip(tmp_path, qapp):
    qs = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    s = Settings(
        issue_number=2866,
        last_exported_issue=2865,
        album_prefix="RTN",
        album_artist="RTN",
        keep_artist_keywords=["BBC", "ITV"],
        tags_set_up=True,
        target_minutes=45,
        open_folder_after_export=False,
        theme="dark",
    )
    save_settings(s, qs)
    qs2 = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    assert load_settings(qs2) == s


def test_single_keyword_and_defaults(tmp_path, qapp):
    qs = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    assert load_settings(qs) == Settings()
    save_settings(Settings(keep_artist_keywords=["BBC"]), qs)
    qs2 = QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat)
    assert load_settings(qs2).keep_artist_keywords == ["BBC"]


def test_tag_rules():
    s = Settings(issue_number=2866, album_prefix="RTN", keep_artist_keywords=["", " BBC "])
    rules = s.tag_rules()
    assert rules.album == "RTN2866" and rules.keep_artist_keywords == ("BBC",)
    assert s.album_for(2867) == "RTN2867" and s.album_for(0) == ""
    assert Settings(issue_number=12).album == "12"
    assert Settings().tag_rules().album == ""
    assert Settings().target_seconds is None
    assert Settings(target_minutes=2).target_seconds == 120


def test_next_issue():
    assert Settings().next_issue == 0
    assert Settings(last_exported_issue=2866).next_issue == 2867


def test_a_fresh_install_has_no_tag_rules():
    s = Settings()
    assert (s.album_prefix, s.album_artist, s.keep_artist_keywords) == ("", "", [])
    assert not s.tags_set_up


def _ini(tmp_path, name):
    return QSettings(str(tmp_path / name), QSettings.Format.IniFormat)


def test_kards4_settings_are_carried_over(tmp_path, qapp):
    old = _ini(tmp_path, "kards4.ini")
    save_settings(Settings(issue_number=2870, last_exported_issue=2869, theme="dark"), old)
    old.setValue("album_artist", "RTN")
    old.setValue("keep_artist_keywords", ["BBC"])
    old.remove("album_prefix")  # KARDS4 never had one
    old.remove("tags_set_up")
    new = _ini(tmp_path, "new.ini")
    assert migrate_from_kards4(new, old)
    s = load_settings(_ini(tmp_path, "new.ini"))
    assert (s.issue_number, s.last_exported_issue, s.theme) == (2870, 2869, "dark")
    assert (s.album_prefix, s.album_artist, s.keep_artist_keywords) == ("RTN", "RTN", ["BBC"])
    assert s.tags_set_up and s.album == "RTN2870"
    # Only once: AudioEdition's own settings are never overwritten.
    assert not migrate_from_kards4(new, old)


def test_first_kards4_alpha_album_becomes_issue_number(tmp_path, qapp):
    old = _ini(tmp_path, "kards4.ini")
    old.setValue("album", "RTN2865")
    new = _ini(tmp_path, "new.ini")
    assert migrate_from_kards4(new, old)
    s = load_settings(new)
    assert s.issue_number == 2865 and s.album == "RTN2865"
    assert not new.contains("album")


def test_nothing_to_carry_over(tmp_path, qapp):
    new = _ini(tmp_path, "new.ini")
    assert not migrate_from_kards4(new, _ini(tmp_path, "missing.ini"))
    assert new.allKeys() == []
