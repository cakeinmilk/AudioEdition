"""Hidden files that macOS leaves on USB sticks and other non-Mac drives.

On drives formatted FAT32 or exFAT (most USB sticks), macOS stores a file's extra information
(Finder info, download and provenance markers) in a separate hidden file beside it:
``._01_Headlines.mp3`` next to ``01_Headlines.mp3``. Finder also leaves ``.DS_Store`` files.

A Mac hides them, but many simple MP3 and talking-book players don't: they list
``._01_Headlines.mp3`` as an extra track that won't play. AudioEdition removes the ones
belonging to the files it exports, and File > Clean Up USB Stick removes them from any folder
(e.g. after dragging an edition onto a stick in Finder, or on a Windows PC with a stick that came
from a Mac).

Only files with the right name *and* the right file signature are ever deleted.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

APPLEDOUBLE_MAGIC = b"\x00\x05\x16\x07"  # every ._ file starts with this
DS_STORE_MAGIC = b"\x00\x00\x00\x01Bud1"
SCAN_LIMIT = 20_000  # directory entries; stops a scan of a whole hard disk
# Folders macOS manages itself at the top of a drive; leave them alone.
SYSTEM_FOLDERS = {
    ".Spotlight-V100",
    ".fseventsd",
    ".Trashes",
    ".TemporaryItems",
    ".DocumentRevisions-V100",
}


@dataclass
class Scan:
    files: list[Path] = field(default_factory=list)
    truncated: bool = False  # the folder was too big to search completely


def is_mac_metadata(path: Path) -> bool:
    """True if ``path`` is a ``._`` (AppleDouble) or ``.DS_Store`` file, checked by its content."""
    name = path.name
    if name == ".DS_Store":
        magic = DS_STORE_MAGIC
    elif name.startswith("._"):
        magic = APPLEDOUBLE_MAGIC
    else:
        return False
    try:
        if not path.is_file() or path.is_symlink():
            return False
        with path.open("rb") as f:
            return f.read(len(magic)) == magic
    except OSError:
        return False


def find_mac_files(folder: Path | str) -> Scan:
    """Every Mac hidden file in ``folder`` and the folders inside it."""
    scan = Scan()
    seen = 0
    for root, dirs, files in os.walk(folder, onerror=lambda e: None):
        dirs[:] = sorted(d for d in dirs if d not in SYSTEM_FOLDERS)
        for name in sorted(files):
            if name == ".DS_Store" or name.startswith("._"):
                path = Path(root) / name
                if is_mac_metadata(path):
                    scan.files.append(path)
        seen += len(files) + len(dirs)
        if seen > SCAN_LIMIT:
            scan.truncated = True
            break
    return scan


def remove_files(paths: list[Path]) -> tuple[list[Path], list[tuple[Path, str]]]:
    """Delete the given files, re-checking each one first. Returns (removed, failures)."""
    removed: list[Path] = []
    failures: list[tuple[Path, str]] = []
    for path in paths:
        if not is_mac_metadata(path):
            continue
        try:
            path.unlink()
        except OSError as exc:
            failures.append((path, f"{type(exc).__name__}: {exc}"))
        else:
            removed.append(path)
    return removed, failures


def remove_companions(files: list[Path]) -> int:
    """Delete the ``._`` file beside each of ``files``, if there is one. Returns how many."""
    companions = [f.with_name("._" + f.name) for f in files]
    removed, _failures = remove_files([c for c in companions if c.exists()])
    return len(removed)
