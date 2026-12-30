import pytest
from mutagen.id3 import ID3

from audioedition.core.tagging import TagRules, album_for_issue, apply_tags, issue_from_album


def tags(path):
    t = ID3(path)
    return {k: str(t[k]) for k in ("TRCK", "TALB", "TPE2", "TPE1") if k in t}


def test_writes_track_album_and_album_artist(make_mp3):
    path = make_mp3("a.mp3")
    apply_tags(path, 3, TagRules(album="Edition 42", album_artist="RTN"))
    assert tags(path) == {"TRCK": "03", "TALB": "Edition 42", "TPE2": "RTN"}


def test_bbc_artists_keep_their_album_artist(make_mp3):
    path = make_mp3("a.mp3", artist="BBC Radio 4")
    apply_tags(path, 1, TagRules(album_artist="RTN", keep_artist_keywords=("BBC",)))
    result = tags(path)
    assert "TPE2" not in result
    assert result["TPE1"] == "BBC Radio 4"


def test_keyword_match_is_case_insensitive(make_mp3):
    path = make_mp3("a.mp3", artist="the bbc")
    apply_tags(path, 1, TagRules(album_artist="RTN", keep_artist_keywords=("BBC",)))
    assert "TPE2" not in tags(path)


def test_other_artists_get_album_artist(make_mp3):
    path = make_mp3("a.mp3", artist="Local Reporter")
    apply_tags(path, 1, TagRules(album_artist="RTN"))
    assert tags(path)["TPE2"] == "RTN"


def test_retagging_replaces_not_duplicates(make_mp3):
    path = make_mp3("a.mp3")
    apply_tags(path, 1, TagRules(album="One"))
    apply_tags(path, 2, TagRules(album="Two"))
    t = ID3(path)
    assert len(t.getall("TRCK")) == 1 and str(t["TRCK"]) == "02"
    assert str(t["TALB"]) == "Two"


def test_blank_values_are_not_written(make_mp3):
    path = make_mp3("a.mp3")
    apply_tags(path, 1, TagRules(album="", album_artist=""))
    assert tags(path) == {"TRCK": "01"}


def test_new_settings_write_only_the_track_number(make_mp3):
    path = make_mp3("a.mp3", artist="Local Reporter")
    apply_tags(path, 4, TagRules())
    assert tags(path) == {"TRCK": "04", "TPE1": "Local Reporter"}


def test_album_is_prefix_and_issue_number():
    assert album_for_issue(2866, "RTN") == "RTN2866"
    assert album_for_issue(5, "Edition ") == "Edition 5"
    assert album_for_issue(5, "  News") == "News5"
    assert album_for_issue(7) == "7"
    with pytest.raises(ValueError):
        album_for_issue(0, "RTN")


@pytest.mark.parametrize(
    ("album", "issue"),
    [
        ("RTN2865", 2865),
        (" rtn 12 ", 12),
        ("Edition 5", 5),
        ("42", 42),
        ("RTN0", None),
        ("RTN", None),
        ("12 RTN", None),
        ("", None),
    ],
)
def test_issue_from_album(album, issue):
    assert issue_from_album(album) == issue
