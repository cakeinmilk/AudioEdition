"""Package the Windows build as an MSIX for the Microsoft Store.

    python packaging/make_icons.py
    pyinstaller packaging/audioedition.spec --noconfirm
    python packaging/make_msix.py

Writes dist/AudioEdition-<version>-Windows-Store.msix. It is not signed: the Store signs it when it
is published. Needs the Windows SDK (MakeAppx.exe and MakePri.exe), which GitHub's Windows runners
have. See docs/building-and-releasing.md#microsoft-store.

`--publisher` and `--name` print the package's publisher and name, for the CI step that signs a
copy with a throwaway certificate, installs it and runs its self-test.
"""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_icons import SOURCE, render_svg, version  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "dist" / "AudioEdition"  # PyInstaller output
STAGE = ROOT / "packaging" / "build" / "msix"

# From Partner Center: Apps and games > AudioEdition > Product management > Product identity.
# The Store rejects a package whose identity doesn't match these exactly.
IDENTITY_NAME = "RichmondTalkingNews.AudioEdition"  # TODO: Package/Identity/Name
PUBLISHER = "CN=00000000-0000-0000-0000-000000000000"  # TODO: Package/Identity/Publisher
PUBLISHER_DISPLAY_NAME = "Richmond Talking News"  # TODO: Package/Properties/PublisherDisplayName

DESCRIPTION = "Build a running order of MP3 tracks and export it, numbered and tagged."

# Image files the manifest refers to: base name -> sizes, as {qualifier: pixels}. MakePri picks
# the right one for the screen's scaling; "unplated" ones are for the taskbar and Start menu list.
ASSETS = {
    "Square44x44Logo": {
        "scale-100": 44, "scale-200": 88, "scale-400": 176,
        **{f"targetsize-{s}": s for s in (16, 24, 32, 48, 256)},
        **{f"targetsize-{s}_altform-unplated": s for s in (16, 24, 32, 48, 256)},
    },
    "Square150x150Logo": {"scale-100": 150, "scale-200": 300, "scale-400": 600},
    "StoreLogo": {"scale-100": 50, "scale-200": 100, "scale-400": 200},
}


def msix_version(v: str) -> str:
    """1.2.3 -> 1.2.3.0. The Store needs four numbers, the last 0, rising with each upload, so
    1.0.0a1 and 1.0.0a2 both become 1.0.0.0: only final releases go to the Store."""
    m = re.match(r"(\d+)\.(\d+)\.(\d+)", v)
    if not m:
        raise SystemExit(f"Can't make an MSIX version from {v!r}")
    return ".".join(m.groups()) + ".0"


def manifest(v: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package
  xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
  xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
  xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
  xmlns:desktop="http://schemas.microsoft.com/appx/manifest/desktop/windows10"
  xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
  IgnorableNamespaces="uap uap3 desktop rescap">
  <Identity Name="{escape(IDENTITY_NAME)}" Publisher="{escape(PUBLISHER)}"
            Version="{msix_version(v)}" ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>AudioEdition</DisplayName>
    <PublisherDisplayName>{escape(PUBLISHER_DISPLAY_NAME)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
    <Description>{escape(DESCRIPTION)}</Description>
  </Properties>
  <Dependencies>
    <!-- Qt 6 needs Windows 10 1809 or later -->
    <TargetDeviceFamily Name="Windows.Desktop"
        MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="en-GB" />
  </Resources>
  <Applications>
    <Application Id="AudioEdition" Executable="AudioEdition.exe"
        EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName="AudioEdition" Description="{escape(DESCRIPTION)}"
          BackgroundColor="transparent"
          Square150x150Logo="Assets\\Square150x150Logo.png"
          Square44x44Logo="Assets\\Square44x44Logo.png" />
      <Extensions>
        <uap:Extension Category="windows.fileTypeAssociation">
          <uap:FileTypeAssociation Name="audioedition">
            <uap:DisplayName>AudioEdition running order</uap:DisplayName>
            <uap:Logo>Assets\\Square44x44Logo.png</uap:Logo>
            <uap:SupportedFileTypes>
              <uap:FileType>.audioedition</uap:FileType>
            </uap:SupportedFileTypes>
          </uap:FileTypeAssociation>
        </uap:Extension>
        <!-- Lets "AudioEdition.exe" be run from a command prompt (CI runs the self-test so) -->
        <uap3:Extension Category="windows.appExecutionAlias" Executable="AudioEdition.exe"
            EntryPoint="Windows.FullTrustApplication">
          <uap3:AppExecutionAlias>
            <desktop:ExecutionAlias Alias="AudioEdition.exe" />
          </uap3:AppExecutionAlias>
        </uap3:Extension>
      </Extensions>
    </Application>
  </Applications>
  <Capabilities>
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""


def sdk_tool(name: str) -> str:
    """The newest copy of a Windows SDK tool (MakeAppx.exe, MakePri.exe)."""
    found = sorted(
        Path(r"C:\Program Files (x86)\Windows Kits\10\bin").glob(f"10.*/x64/{name}"),
        key=lambda p: [int(n) for n in p.parent.parent.name.split(".")],
    )
    if not found:
        raise SystemExit(f"{name} not found: install the Windows SDK")
    return str(found[-1])


def run(*args: str) -> None:
    result = subprocess.run(args, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"{Path(args[0]).name} failed:\n{result.stdout}\n{result.stderr}")


def make_assets(folder: Path) -> None:
    folder.mkdir(parents=True)
    big = render_svg(SOURCE, 1024)
    for base, sizes in ASSETS.items():
        for qualifier, px in sizes.items():
            big.resize((px, px), Image.Resampling.LANCZOS).save(folder / f"{base}.{qualifier}.png")


def main() -> int:
    if sys.argv[1:] == ["--publisher"]:
        print(PUBLISHER)
        return 0
    if sys.argv[1:] == ["--name"]:
        print(IDENTITY_NAME)
        return 0
    if not (APP / "AudioEdition.exe").is_file():
        raise SystemExit(f"{APP} not found: run pyinstaller packaging/audioedition.spec first")
    v = version()
    shutil.rmtree(STAGE, ignore_errors=True)

    # resources.pri lists the image sizes. MakePri is given only the images and the manifest:
    # left to index the whole app it would wade through every Qt and Python file.
    pri = STAGE / "pri"
    make_assets(pri / "Assets")
    (pri / "AppxManifest.xml").write_text(manifest(v), encoding="utf-8")
    makepri = sdk_tool("makepri.exe")
    config = STAGE / "priconfig.xml"
    run(makepri, "createconfig", "/cf", str(config), "/dq", "en-GB", "/pv", "10.0.0", "/o")
    # The default config splits the larger sizes into separate resource packages, which only a
    # bundle carries; a single .msix needs them all in its one resources.pri.
    text = config.read_text(encoding="utf-8")
    config.write_text(re.sub(r"<packaging>.*?</packaging>", "", text, flags=re.S), encoding="utf-8")
    run(makepri, "new", "/pr", str(pri), "/cf", str(config), "/mn", str(pri / "AppxManifest.xml"),
        "/of", str(pri / "resources.pri"), "/o")

    package = STAGE / "package"
    shutil.copytree(APP, package)
    for item in ("Assets", "AppxManifest.xml", "resources.pri"):
        src = pri / item
        (shutil.copytree if src.is_dir() else shutil.copy2)(src, package / item)

    out = ROOT / "dist" / f"AudioEdition-{v}-Windows-Store.msix"
    run(sdk_tool("makeappx.exe"), "pack", "/d", str(package), "/p", str(out), "/o")
    print(f"{out.name} ({out.stat().st_size / 1e6:.0f} MB), package version {msix_version(v)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
