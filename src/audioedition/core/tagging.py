"""ID3 tags written to every exported file."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from mutagen.id3 import ID3, TALB, TPE2, TRCK
from mutagen.mp3 import MP3

_ISSUE_RE = re.compile(r"\D*?(\d+)\s*")


def album_for_issue(issue: int, prefix: str = "") -> str:
    """The Album tag for an issue: the prefix then the issue number, e.g. "RTN" -> RTN2866."""
    if issue < 1:
        raise ValueError("issue numbers start at 1")
    return f"{prefix.lstrip()}{issue}"


def issue_from_album(album: str) -> int | None:
    """Read the issue number back out of an album such as "RTN2866" (None if there isn't one)."""
    match = _ISSUE_RE.fullmatch((album or "").strip())
    return int(match.group(1)) if match and int(match.group(1)) > 0 else None


@dataclass(frozen=True)
class TagRules:
    """What to write into each exported file.

    album: written to TALB (Album), the album prefix plus the issue number (see
        album_for_issue()). Left alone when empty.
    album_artist: written to TPE2 (Album Artist) ... Left alone when empty.
    keep_artist_keywords: ... unless the track's Artist (TPE1) contains one of these words
        (case-insensitive), e.g. "BBC" to keep the album artist of BBC tracks.
    """

    album: str = ""
    album_artist: str = ""
    keep_artist_keywords: tuple[str, ...] = ()

    def skips_album_artist(self, artists: list[str]) -> bool:
        words = [w.casefold() for w in self.keep_artist_keywords if w.strip()]
        return any(w in a.casefold() for a in artists for w in words)


def apply_tags(path: Path | str, position: int, rules: TagRules) -> None:
    """Write track number, album and (conditionally) album artist. Raises on failure."""
    audio = MP3(path, ID3=ID3)
    if audio.tags is None:
        audio.add_tags()
    tags = audio.tags

    tags.setall("TRCK", [TRCK(encoding=3, text=[f"{position:02d}"])])
    if rules.album:
        tags.setall("TALB", [TALB(encoding=3, text=[rules.album])])

    artists = [text for frame in tags.getall("TPE1") for text in frame.text]
    if rules.album_artist and not rules.skips_album_artist(artists):
        tags.setall("TPE2", [TPE2(encoding=3, text=[rules.album_artist])])

    audio.save()
