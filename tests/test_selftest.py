"""The built-in self-test (AudioEdition --self-test) passes when run from source."""

from audioedition import selftest


def test_self_test_passes(qapp, tmp_path, monkeypatch):
    monkeypatch.setattr(selftest, "log_dir", lambda: tmp_path)
    # Playback needs a real audio stack, which CI machines may not have; it is checked in the
    # packaged-app self-test on each platform instead.
    monkeypatch.setattr(selftest, "_check_playback", lambda *a: (None, "skipped in unit tests"))
    assert selftest.run(qapp) == 0
    report = (tmp_path / "selftest.txt").read_text(encoding="utf-8")
    assert "FAIL" not in report and "Self-test PASSED" in report
