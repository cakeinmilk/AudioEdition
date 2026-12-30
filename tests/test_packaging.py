"""The Microsoft Store package (packaging/make_msix.py): version numbers and the manifest."""

import sys
from pathlib import Path
from xml.etree import ElementTree

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "packaging"))
import make_msix  # noqa: E402


@pytest.mark.parametrize(
    ("version", "expected"),
    [
        ("1.0.0", "1.0.0.0"),
        ("1.0.0a1", "1.0.0.0"),
        ("1.2.13rc2", "1.2.13.0"),
        ("2.10.3", "2.10.3.0"),
    ],
)
def test_store_version_has_four_numbers_ending_in_zero(version, expected):
    assert make_msix.msix_version(version) == expected


def test_manifest_is_valid_xml_with_the_store_identity():
    ns = {"m": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}
    root = ElementTree.fromstring(make_msix.manifest("1.2.3").encode("utf-8"))
    identity = root.find("m:Identity", ns)
    assert identity.get("Name") == make_msix.IDENTITY_NAME
    assert identity.get("Publisher") == make_msix.PUBLISHER
    assert identity.get("Version") == "1.2.3.0"
    assert ".audioedition" in make_msix.manifest("1.2.3")


def test_dll_preload_does_nothing_outside_the_store_app():
    from audioedition import app

    assert app.preload_qt_libraries_for_store_app() == 0


@pytest.mark.skipif(sys.platform != "win32", reason="Windows DLLs")
def test_store_app_preloads_the_bundled_qt_dlls(monkeypatch, tmp_path):
    import shutil

    from audioedition import app

    (tmp_path / "PySide6").mkdir()
    shutil.copy(r"C:\Windows\System32\version.dll", tmp_path / "PySide6" / "version.dll")
    (tmp_path / "PySide6" / "broken.dll").write_bytes(b"not a DLL")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    monkeypatch.setattr(app, "store_package_family", lambda: "Example.AudioEdition_abc123")
    monkeypatch.setattr(app, "_preloaded", [])
    monkeypatch.setattr(app, "_preload_failures", [])
    assert app.preload_qt_libraries_for_store_app() == 1
    assert app._preload_failures[0].startswith("broken.dll")
