import json

import pytest

from audioedition.core.running_order import load_running_order, save_running_order
from audioedition.core.tracks import read_track


def test_round_trip(tmp_path, make_mp3):
    tracks = [read_track(make_mp3(n)) for n in ("b.mp3", "a.mp3")]
    path = tmp_path / "ed.audioedition"
    save_running_order(path, tracks, issue=2866, album="RTN2866")
    loaded, issue = load_running_order(path)
    assert [t.path for t in loaded] == [t.path for t in tracks]
    assert issue == 2866
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["format"] == "audioedition-running-order" and data["album"] == "RTN2866"
    assert all(t.readable for t in loaded)


def test_missing_files_come_back_unreadable(tmp_path, make_mp3):
    t = read_track(make_mp3("a.mp3"))
    path = tmp_path / "ed.audioedition"
    save_running_order(path, [t])
    t.path.unlink()
    loaded, _ = load_running_order(path)
    assert not loaded[0].readable


def test_rejects_other_files(tmp_path):
    path = tmp_path / "x.audioedition"
    path.write_text(json.dumps({"hello": 1}))
    with pytest.raises(ValueError):
        load_running_order(path)
    path.write_text(json.dumps({"format": "audioedition-running-order", "version": 99}))
    with pytest.raises(ValueError, match="newer"):
        load_running_order(path)


def test_files_without_issue(tmp_path, make_mp3):
    t = read_track(make_mp3("a.mp3"))
    path = tmp_path / "ed.kards"
    save_running_order(path, [t])
    assert load_running_order(path)[1] is None
    # Saved by KARDS4 4.0.0a1, which stored only a free-text album.
    data = json.loads(path.read_text(encoding="utf-8"))
    del data["issue"]
    data["album"] = "RTN2865"
    path.write_text(json.dumps(data), encoding="utf-8")
    assert load_running_order(path)[1] == 2865


def test_opens_running_orders_saved_by_kards4(tmp_path, make_mp3):
    mp3 = make_mp3("a.mp3")
    path = tmp_path / "ed.kards"
    data = {
        "format": "kards-running-order",
        "version": 1,
        "issue": 2866,
        "album": "RTN2866",
        "tracks": [str(mp3)],
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    tracks, issue = load_running_order(path)
    assert [t.path for t in tracks] == [mp3] and issue == 2866
