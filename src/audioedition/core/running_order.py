"""Saving and loading a running order as a small JSON file (``.audioedition``).

Files saved by KARDS4 (``.kards``) open too: the format is the same apart from its name.
"""

from __future__ import annotations

import json
from pathlib import Path

from audioedition.core.tagging import issue_from_album
from audioedition.core.tracks import Track, read_track

FILE_EXTENSION = ".audioedition"
OPEN_EXTENSIONS = (FILE_EXTENSION, ".kards")  # .kards: saved by KARDS4
FORMAT = "audioedition-running-order"
_FORMATS = (FORMAT, "kards-running-order")
FORMAT_VERSION = 1


def save_running_order(
    path: Path | str, tracks: list[Track], issue: int = 0, album: str = ""
) -> None:
    data = {
        "format": FORMAT,
        "version": FORMAT_VERSION,
        "issue": issue if issue > 0 else None,
        "album": album,  # for people reading the file; the issue number is what counts
        "tracks": [str(t.path) for t in tracks],
    }
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_running_order(path: Path | str) -> tuple[list[Track], int | None]:
    """Return (tracks, issue number or None).

    Missing files come back as unreadable tracks so they can be shown. Files saved by the first
    KARDS4 alpha only have an album such as "RTN2865"; the number is read from that.
    """
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") not in _FORMATS:
        raise ValueError("Not an AudioEdition running-order file.")
    if data.get("version", 0) > FORMAT_VERSION:
        raise ValueError("This running order was saved by a newer version of AudioEdition.")
    tracks = [read_track(Path(p)) for p in data.get("tracks", [])]
    issue = data.get("issue")
    if not (isinstance(issue, int) and not isinstance(issue, bool) and issue > 0):
        issue = issue_from_album(str(data.get("album") or ""))
    return tracks, issue
