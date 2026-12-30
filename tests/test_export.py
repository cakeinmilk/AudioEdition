from mutagen.id3 import ID3
from mutagen.mp3 import MP3

from audioedition.core.export import check_export, plan_export, run_export
from audioedition.core.tagging import TagRules
from audioedition.core.tracks import read_track


def levels(issues):
    return sorted(i.level for i in issues)


def test_plan_and_run(tmp_path, make_mp3):
    tracks = [read_track(make_mp3(n)) for n in ("Sport & Weather.mp3", "News.mp3")]
    out = tmp_path / "out"
    out.mkdir()
    assert [i.target.name for i in plan_export(tracks, out)] == [
        "01_Sport_+_Weather.mp3",
        "02_News.mp3",
    ]
    seen = []
    result = run_export(tracks, out, TagRules(album="Ed 1"), lambda d, t, n: seen.append(d) or True)
    assert result.ok
    assert sorted(p.name for p in out.iterdir()) == ["01_Sport_+_Weather.mp3", "02_News.mp3"]
    assert str(ID3(out / "02_News.mp3")["TRCK"]) == "02"
    assert seen == [0, 1, 2]
    # Source files are untouched.
    source_tags = MP3(tracks[0].path).tags
    assert source_tags is None or "TRCK" not in source_tags


def test_tracks_from_different_folders(tmp_path, make_mp3):
    a = read_track(make_mp3("a.mp3", folder="one"))
    b = read_track(make_mp3("b.mp3", folder="two"))
    out = tmp_path / "out"
    out.mkdir()
    assert run_export([a, b], out, TagRules()).ok


def test_cancel(tmp_path, make_mp3):
    tracks = [read_track(make_mp3(f"{i}.mp3")) for i in range(3)]
    out = tmp_path / "out"
    out.mkdir()
    result = run_export(tracks, out, TagRules(), lambda d, t, n: d < 1)
    assert result.cancelled and len(result.exported) == 1


def test_failure_is_reported_and_others_continue(tmp_path, make_mp3):
    good = read_track(make_mp3("good.mp3"))
    gone = read_track(make_mp3("gone.mp3"))
    gone.path.unlink()
    out = tmp_path / "out"
    out.mkdir()
    result = run_export([gone, good], out, TagRules())
    assert len(result.failures) == 1 and len(result.exported) == 1


def test_checks(tmp_path, make_mp3):
    out = tmp_path / "out"
    out.mkdir()
    t = read_track(make_mp3("a.mp3"))

    assert levels(check_export([], out)) == ["error"]
    assert check_export([t], out) == []
    assert levels(check_export([t], tmp_path / "nope")) == ["error"]
    assert levels(check_export([t, t], out)) == ["warning"]

    (out / "other.txt").write_text("x")
    assert [i.message for i in check_export([t], out)] == ["The output folder is not empty."]
    (out / "01_a.mp3").write_text("x")
    assert "already exist" in check_export([t], out)[0].message


def test_check_missing_and_unreadable(tmp_path, make_mp3):
    out = tmp_path / "out"
    out.mkdir()
    bad = tmp_path / "bad.mp3"
    bad.write_bytes(b"junk")
    missing = read_track(tmp_path / "missing.mp3")
    assert levels(check_export([read_track(bad), missing], out)) == ["error", "error"]


def test_check_refuses_to_overwrite_sources(tmp_path, make_mp3):
    src = make_mp3("01_a.mp3")
    renamed = make_mp3("a.mp3")
    issues = check_export([read_track(renamed), read_track(src)], src.parent)
    assert any("overwrite one of the source files" in i.message for i in issues)


def test_target_duration(tmp_path, make_mp3):
    out = tmp_path / "out"
    out.mkdir()
    t = read_track(make_mp3("a.mp3"))
    msgs = [i.message for i in check_export([t], out, target_seconds=60)]
    assert any("under the target" in m for m in msgs)
    msgs = [i.message for i in check_export([t] * 1, out, target_seconds=1)]
    assert any("over the target" in m for m in msgs)
