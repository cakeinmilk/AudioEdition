import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from mutagen.mp3 import MP3

from audioedition.core import macfiles
from audioedition.core.export import run_export
from audioedition.core.macfiles import (
    APPLEDOUBLE_MAGIC,
    DS_STORE_MAGIC,
    find_mac_files,
    is_mac_metadata,
    remove_companions,
    remove_files,
)
from audioedition.core.tagging import TagRules
from audioedition.core.tracks import read_track


def appledouble(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(APPLEDOUBLE_MAGIC + b"\x00\x02\x00\x00" + b"\x00" * 74)
    return path


def ds_store(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(DS_STORE_MAGIC + b"\x00" * 28)
    return path


def test_recognised_by_name_and_content(tmp_path, make_mp3):
    assert is_mac_metadata(appledouble(tmp_path / "._01_News.mp3"))
    assert is_mac_metadata(ds_store(tmp_path / ".DS_Store"))
    # A real recording that happens to start with "._" is never touched.
    real = make_mp3("x.mp3")
    shutil.copy(real, tmp_path / "._odd name.mp3")
    assert not is_mac_metadata(tmp_path / "._odd name.mp3")
    assert not is_mac_metadata(real)
    (tmp_path / "DS_Store").write_bytes(DS_STORE_MAGIC)
    assert not is_mac_metadata(tmp_path / "DS_Store")
    assert not is_mac_metadata(tmp_path / "._missing.mp3")


def test_find_and_remove(tmp_path, make_mp3):
    stick = tmp_path / "stick"
    keep = make_mp3("01_News.mp3", folder="stick")
    a = appledouble(stick / "._01_News.mp3")
    b = ds_store(stick / ".DS_Store")
    c = appledouble(stick / "Edition 5" / "._02_Sport.mp3")
    appledouble(stick / ".Trashes" / "._old.mp3")  # macOS's own folder: left alone
    scan = find_mac_files(stick)
    assert scan.files == [b, a, c] and not scan.truncated
    removed, failures = remove_files(scan.files)
    assert sorted(removed) == sorted([a, b, c]) and not failures
    assert keep.exists() and MP3(keep).info.length > 0
    assert (stick / ".Trashes" / "._old.mp3").exists()


def test_scan_stops_in_huge_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(macfiles, "SCAN_LIMIT", 5)
    for i in range(10):
        (tmp_path / f"{i}.txt").write_text("x")
    assert find_mac_files(tmp_path).truncated


def test_export_removes_the_companion_files(tmp_path, make_mp3):
    track = read_track(make_mp3("News.mp3"))
    out = tmp_path / "out"
    out.mkdir()
    stale = appledouble(out / "._01_News.mp3")
    other = appledouble(out / "._something else.mp3")
    result = run_export([track], out, TagRules(album="RTN1"))
    assert result.ok and result.mac_files_removed == 1
    assert not stale.exists()
    assert other.exists()  # not one of ours; File > Clean Up USB Stick handles those
    assert remove_companions([out / "01_News.mp3"]) == 0


@pytest.mark.skipif(sys.platform != "darwin", reason="needs macOS and hdiutil")
def test_real_fat32_usb_stick_on_macos(tmp_path, make_mp3):
    """On a real FAT32 volume macOS writes ._ files; check AudioEdition finds and removes them."""
    image, mount = tmp_path / "stick.dmg", tmp_path / "STICK"
    made = subprocess.run(
        [
            "hdiutil",
            "create",
            "-size",
            "64m",
            "-fs",
            "MS-DOS FAT32",
            "-volname",
            "AETEST",
            str(image),
        ],
        capture_output=True,
        text=True,
    )
    if made.returncode != 0:
        pytest.skip(f"hdiutil create failed: {made.stderr.strip()}")
    mount.mkdir()
    attached = subprocess.run(
        ["hdiutil", "attach", str(image), "-mountpoint", str(mount), "-nobrowse"],
        capture_output=True,
        text=True,
    )
    if attached.returncode != 0:
        pytest.skip(f"hdiutil attach failed: {attached.stderr.strip()}")
    try:
        track = read_track(make_mp3("Headlines.mp3"))
        result = run_export([track], mount, TagRules(album="RTN2866"))
        assert result.ok
        exported = mount / "01_Headlines.mp3"
        # Give the exported file extended attributes, as Finder, downloads and provenance do;
        # on FAT32 macOS stores them in ._01_Headlines.mp3.
        subprocess.run(["xattr", "-w", "org.audioedition.test", "1", str(exported)], check=True)
        companion = mount / "._01_Headlines.mp3"
        assert companion.exists(), sorted(p.name for p in mount.iterdir())
        assert companion in find_mac_files(mount).files

        assert remove_companions([exported]) == 1
        assert not companion.exists()
        assert MP3(exported).info.length > 0
        assert subprocess.run(["xattr", str(exported)], capture_output=True, text=True).stdout == ""
    finally:
        subprocess.run(["hdiutil", "detach", str(mount), "-force"], capture_output=True)
