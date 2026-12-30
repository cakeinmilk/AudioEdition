"""The exported filename format must stay identical to KARDS 3.01."""

import re

import pytest

from audioedition.core.naming import clean_filename, numbered_filename


def kards301_name(index: int, mp3_file: str) -> str:
    """Copied verbatim from KARDS 3.01 main.py (export_files)."""
    mp3_file2 = re.sub(
        r"\s+|&|…",
        lambda m: "_" if m.group(0).isspace() else "+" if m.group(0) == "&" else "",
        mp3_file,
    )
    return f"{index:02d}_{mp3_file2}"


NAMES = [
    "News.mp3",
    "Local News.mp3",
    "Sport  &  Weather.mp3",
    "What's on… this week.mp3",
    "Tab\there.mp3",
    "Question? Exclaim!.mp3",
    "Café – résumé.mp3",
    " leading and trailing .mp3",
    "UPPER.MP3",
    "a&b&c.mp3",
    "dots...mp3",
]


@pytest.mark.parametrize("name", NAMES)
@pytest.mark.parametrize("index", [1, 9, 10, 99, 100, 123])
def test_matches_kards301(index, name):
    assert numbered_filename(index, name) == kards301_name(index, name)


def test_examples():
    assert numbered_filename(1, "Sport & Weather.mp3") == "01_Sport_+_Weather.mp3"
    assert numbered_filename(12, "What's on….mp3") == "12_What's_on.mp3"
    assert clean_filename("a  b") == "a_b"


def test_position_is_one_based():
    with pytest.raises(ValueError):
        numbered_filename(0, "x.mp3")
