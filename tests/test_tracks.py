import audioedition.core.tracks as tracks_module
from audioedition.core.tracks import (
    count_in_subfolders,
    format_duration,
    read_track,
    scan_folder,
    total_duration,
)


def test_scan_finds_mp3_case_insensitively_in_natural_order(tmp_path, make_mp3):
    make_mp3("Track 10.mp3")
    make_mp3("track 2.MP3")
    make_mp3("Track 1.mp3")
    (tmp_path / "src" / "notes.txt").write_text("x")
    (tmp_path / "src" / "sub.mp3").mkdir()
    names = [t.filename for t in scan_folder(tmp_path / "src")]
    assert names == ["Track 1.mp3", "track 2.MP3", "Track 10.mp3"]


def test_read_track_duration(make_mp3):
    t = read_track(make_mp3("a.mp3"))
    assert t.readable
    assert 1.8 < t.duration < 2.3


def test_unreadable_and_missing_files(tmp_path):
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"not audio at all")
    assert not read_track(bad).readable
    missing = read_track(tmp_path / "missing.mp3")
    assert not missing.readable and missing.error


def test_total_and_format(make_mp3):
    tracks = [read_track(make_mp3(f"{i}.mp3")) for i in range(3)]
    assert 5.5 < total_duration(tracks) < 7
    assert format_duration(0) == "0:00"
    assert format_duration(61.4) == "1:01"
    assert format_duration(3725) == "1:02:05"


def test_subfolders(tmp_path, make_mp3):
    make_mp3("Top.mp3", folder="src")
    make_mp3("B.mp3", folder="src/Week 2")
    make_mp3("A.mp3", folder="src/Week 10")
    make_mp3("Hidden.mp3", folder="src/.hidden")
    assert [t.filename for t in scan_folder(tmp_path / "src")] == ["Top.mp3"]
    names = [t.filename for t in scan_folder(tmp_path / "src", include_subfolders=True)]
    assert names == ["Top.mp3", "B.mp3", "A.mp3"]  # natural order; hidden folders skipped
    assert count_in_subfolders(tmp_path / "src") == 2  # hidden folders are skipped


def test_unexpected_error_reading_one_file_does_not_stop_the_scan(make_mp3, monkeypatch):
    good = make_mp3("good.mp3")
    make_mp3("bad.mp3")
    real_mp3 = tracks_module.MP3

    def flaky(path, *a, **k):
        if path.name == "bad.mp3":
            raise ValueError("something odd")
        return real_mp3(path, *a, **k)

    monkeypatch.setattr(tracks_module, "MP3", flaky)
    tracks = {t.filename: t for t in scan_folder(good.parent)}
    assert tracks["good.mp3"].readable
    assert not tracks["bad.mp3"].readable and "something odd" in tracks["bad.mp3"].error
