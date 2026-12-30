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
