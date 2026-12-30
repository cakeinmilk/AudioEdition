"""Reading MP3 files from disk."""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from pathlib import Path

from mutagen import MutagenError
from mutagen.easyid3 import EasyID3
from mutagen.id3 import ID3NoHeaderError
from mutagen.mp3 import MP3

AUDIO_EXTENSIONS = {".mp3"}
SUBFOLDER_SEARCH_LIMIT = 20_000  # directory entries; stops a scan of e.g. C:\ taking forever

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Track:
    """One MP3 file. Tracks are identified by their full path, never just their name."""

    path: Path
    duration: float | None  # seconds; None when the file could not be read
    title: str = ""
    artist: str = ""
    error: str = ""

    @property
    def filename(self) -> str:
        return self.path.name

    @property
    def readable(self) -> bool:
        return self.duration is not None


def is_audio_file(path: Path) -> bool:
    return (
        path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS and not path.name.startswith(".")
    )


def _natural_key(name: str) -> list[object]:
    """Sort "Track 2" before "Track 10"."""
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", name)]


def read_track(path: Path | str) -> Track:
    """Read one file. Never raises: problems are returned as an unreadable Track."""
    path = Path(path)
    try:
        audio = MP3(path)
        duration = float(audio.info.length)
    except Exception as exc:  # noqa: BLE001 - one bad file must never stop a whole folder loading
        log.warning("Cannot read %s: %r", path, exc)
        return Track(path=path, duration=None, error=str(exc) or type(exc).__name__)

    title = artist = ""
    try:
        tags = EasyID3(path)
        title = (tags.get("title") or [""])[0]
        artist = (tags.get("artist") or [""])[0]
    except (ID3NoHeaderError, MutagenError, OSError):
        pass
    except Exception as exc:  # noqa: BLE001 - tags are optional; the audio itself is fine
        log.warning("Cannot read tags of %s: %r", path, exc)
    return Track(path=path, duration=duration, title=title, artist=artist)


def scan_folder(folder: Path | str, include_subfolders: bool = False) -> list[Track]:
    """Return the MP3s in ``folder`` in natural name order.

    Only files directly inside it, unless ``include_subfolders`` (then ordered by relative path).
    """
    folder = Path(folder)
    if include_subfolders:
        paths = []
        for root, dirs, files in os.walk(folder, onerror=lambda e: None):
            dirs[:] = [d for d in dirs if not d.startswith(".")]  # skip hidden folders
            paths.extend(p for p in (Path(root) / f for f in files) if is_audio_file(p))
    else:
        paths = [p for p in folder.iterdir() if is_audio_file(p)]
    paths.sort(key=lambda p: _natural_key(str(p.relative_to(folder))))
    tracks = [read_track(p) for p in paths]
    log.info(
        "Scanned %s (subfolders=%s): %d MP3s, %d unreadable",
        folder,
        include_subfolders,
        len(tracks),
        sum(not t.readable for t in tracks),
    )
    return tracks


def count_in_subfolders(folder: Path | str) -> int:
    """How many MP3s are inside ``folder``'s subfolders (searching at most a limited amount)."""
    count = seen = 0
    for root, dirs, files in os.walk(folder, onerror=lambda e: None):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if Path(root) == Path(folder):
            continue
        for name in files:
            seen += 1
            if Path(name).suffix.lower() in AUDIO_EXTENSIONS and not name.startswith("."):
                count += 1
        seen += len(dirs)
        if seen > SUBFOLDER_SEARCH_LIMIT:
            break
    return count


def total_duration(tracks: list[Track]) -> float:
    return sum(t.duration or 0.0 for t in tracks)


def format_duration(seconds: float) -> str:
    """``m:ss`` under an hour, ``h:mm:ss`` above."""
    total = int(round(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"
