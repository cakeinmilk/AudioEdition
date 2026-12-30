# Building and releasing AudioEdition

How the Windows installer and Mac disk images are made, and how to publish a new version.

## Contents

1. [How it works](#how-it-works)
2. [Releasing a new version](#releasing-a-new-version)
3. [Test builds without releasing](#test-builds-without-releasing)
4. [Building locally](#building-locally)
5. [Code signing](#code-signing)
6. [Versioning](#versioning)
7. [Troubleshooting builds](#troubleshooting-builds)

---

## How it works

All builds happen on **GitHub Actions**, on real Windows and Mac machines, so nobody needs to own a Mac to
make the Mac version. There are two workflows:

| Workflow | File | Runs when | Does |
| --- | --- | --- | --- |
| **CI** | `.github/workflows/ci.yml` | Every push and pull request | Lint + tests. Linux and Windows for every push; also macOS on `master` and pull requests. |
| **Build apps** | `.github/workflows/build.yml` | A `v*` tag is pushed; manually; or files in `packaging/` change | Builds every platform, runs each built app's self-test, and (for tags) publishes a GitHub Release. |

What gets built:

| File | Platform | Built on |
| --- | --- | --- |
| `AudioEdition-<version>-Windows-Setup.exe` | Windows 10/11, 64-bit | `windows-latest` |
| `AudioEdition-<version>-Windows-Portable.zip` | same, no install needed | `windows-latest` |
| `AudioEdition-<version>-macOS-AppleSilicon.dmg` | Macs with M-series chips, macOS 13+ | `macos-latest` |
| `AudioEdition-<version>-macOS-Intel.dmg` | Intel Macs, macOS 13+ | `macos-15-intel` |

The steps for each platform: install dependencies → `packaging/make_icons.py` (icons + Windows version
info from `logo.svg` and `__version__`) → PyInstaller with `packaging/audioedition.spec` → run the built app's
[self-test](#the-self-test) → package (Inno Setup on Windows, `hdiutil` on macOS).

> A full build takes roughly 10 minutes per platform, so it doesn't run on every push. (The repository is
> public, so GitHub Actions minutes are free.)

---

## Releasing a new version

1. Make sure `master` is green in CI.
2. Update `__version__` in `src/audioedition/__init__.py` (e.g. `1.0.0`).
3. Add a section for it at the top of `CHANGELOG.md`.
4. Commit: `git commit -am "Release 1.0.0"` and push to `master`.
5. Tag and push the tag:
   ```bash
   git tag v1.0.0
   git push origin v1.0.0
   ```
6. Watch **Actions › Build apps**. When it finishes, a release appears under **Releases** with the
   installers attached. Versions containing `a`, `b` or `rc` (e.g. `v1.0.0a2`, `v1.0.0rc1`) are marked
   *pre-release*.
7. Edit the release notes if you want to (they start with a list of merged changes), and tell the users.
8. Before announcing, install it on one Windows PC and one Mac and run through the
   [manual checks](developer-guide.md#testing).

---

## Test builds without releasing

Go to **Actions › Build apps › Run workflow**, pick a branch, and run it. When it finishes, the
installers are under **Artifacts** at the bottom of the run's page (kept for 90 days). Nothing is
published.

---

## Building locally

You can only build a Windows app on Windows and a Mac app on a Mac.

```bash
pip install -e ".[dev]"
python packaging/make_icons.py
pyinstaller packaging/audioedition.spec --noconfirm
```

- **Windows:** the app is in `dist\AudioEdition\AudioEdition.exe`. For the installer, install
  [Inno Setup 6](https://jrsoftware.org/isinfo.php) and run
  `iscc /DAppVersion=4.0.0 packaging\audioedition.iss` → `dist\AudioEdition-4.0.0-Windows-Setup.exe`.
- **macOS:** the app is `dist/AudioEdition.app`. Open it with `open dist/AudioEdition.app`.

`build/`, `dist/` and `packaging/build/` are generated and ignored by git; never commit them.

### Keeping the app small

PyInstaller collects more of Qt than AudioEdition uses. `audioedition.spec` leaves the rest out with the `DROP` list:
Qt Quick and QML (dragged in by the touch-screen keyboard plugin), PDF, OpenGL, TLS/OpenSSL, Qt's
translations and unused image and platform plugins. On Windows this takes the app from about 140 MB to
about 84 MB. The build prints what it left out (`audioedition.spec: left out …`).

Qt Network and the FFmpeg libraries look unnecessary but are not: Qt Multimedia needs them for preview
playback. If you add a feature that uses another part of Qt, check it isn't on the `DROP` list.

### The self-test

A library left out by mistake only shows up when the feature that needs it is used, so every build runs
the app's self-test:

```bash
dist\AudioEdition\AudioEdition.exe --self-test                 # Windows (prints nothing: see selftest.txt)
dist/AudioEdition.app/Contents/MacOS/AudioEdition --self-test    # macOS
python -m audioedition --self-test                          # from source
```

It draws the icons and logo, loads MP3s, plays a preview, exports and tags three tracks, opens the user
guide with its pictures and opens Settings, all in a temporary folder with temporary settings. It exits
with 0 if everything passed, and writes the report to `selftest.txt` in the log folder
(`%LOCALAPPDATA%\Richmond Talking News\AudioEdition` or
`~/Library/Application Support/Richmond Talking News/AudioEdition`). On a computer with no
sound device the playback check is skipped (`SKIP`) if the file still opened. The code is
`src/audioedition/selftest.py`.

---

## Code signing

Operating systems warn about apps that aren't signed by an identified developer. **AudioEdition currently
isn't signed.** It works fully without signing; users just see a one-time warning on first launch, and
the [user guide](user-guide.md#installing-audioedition) explains how to get past it. Signing removes that
warning. It costs money, so it is optional.

### macOS

- Requires membership of the **Apple Developer Program**, which costs **US$99 per year**. There is no free
  option that removes the warning: a free Apple account can build and run apps on your own Mac, but can't
  sign apps for other people.
- **Apple offers fee waivers to some nonprofit organisations.** Richmond Talking News has applied for one
  (December 2026).
- Without it, PyInstaller gives the app an "ad-hoc" signature, which is enough for it to run on Apple Silicon
  Macs. Users approve it once in **System Settings › Privacy & Security › Open Anyway**.
- **Not signing does not limit what AudioEdition can do on a Mac.** Development, building and every feature
  work the same. Signing only removes the first-launch warning.

Once Richmond Talking News is a member, to enable signing and notarisation:

1. Create a **Developer ID Application** certificate and export it as a `.p12` with a password.
2. Create an **app-specific password** for the Apple ID, and note the **Team ID**.
3. Add GitHub repository secrets: `MACOS_CERTIFICATE` (base64 of the .p12), `MACOS_CERTIFICATE_PASSWORD`,
   `APPLE_ID`, `APPLE_APP_PASSWORD`, `APPLE_TEAM_ID`.
4. In `build.yml`, before "Disk image": import the certificate into a temporary keychain, then
   `codesign --deep --force --options runtime --sign "Developer ID Application: …" dist/AudioEdition.app`.
   After creating the DMG: `xcrun notarytool submit <dmg> --apple-id … --team-id … --password … --wait`
   then `xcrun stapler staple <dmg>`.

### Windows

- Unsigned installers trigger Microsoft Defender **SmartScreen** ("Windows protected your PC" → *More
  info* → *Run anyway*). The warning fades as more people download the same file.
- **Planned: free signing from [SignPath Foundation](https://signpath.org)** for open-source projects.
  Its conditions include: an OSI-approved licence for every component (AudioEdition is GPL-3.0-or-later;
  its dependencies are GPL/LGPL), no proprietary parts, builds made from this repository by CI, two-factor
  sign-in for everyone on the team, manual approval of each release before it is signed, and a
  "Code signing policy" section on the project page. The certificate names **SignPath Foundation** as the
  publisher. It covers Windows only.
- The alternative is a paid certificate from a commercial certificate authority, or Microsoft's cloud
  signing service.
- Either way, sign `dist\AudioEdition\AudioEdition.exe` and the setup `.exe` in `build.yml` (Inno Setup
  can also call a signing tool itself via its `SignTool` directive). Since 2024 no certificate removes the
  SmartScreen warning straight away: a newly signed file still has to build up reputation.

---

## Versioning

AudioEdition uses `MAJOR.MINOR.PATCH`, starting at 1.0 (KARDS4's 4.0 alphas came before it):

- **MAJOR**: changes that break existing editions or running orders (rare).
- **MINOR**: new features (1.1, 1.2 … see the [roadmap](roadmap.md)).
- **PATCH**: bug fixes only.

Pre-releases get a suffix: `1.0.0a1` (alpha, testing), `1.0.0b1` (beta, trusted users),
`1.0.0rc1` (release candidate). The version lives **only** in `src/audioedition/__init__.py`; everything else
(About box, installer, Mac bundle, file names) reads it from there.

---

## Troubleshooting builds

| Problem | Fix |
| --- | --- |
| Self-test fails | The report in the build log says which check failed. Icons → the SVG plugins; playback → the multimedia plugins or FFmpeg libraries; user guide → the bundled `docs`. Check the spec's `DROP` list and `audioedition.spec: left out …` in the build output. If the app doesn't start at all, run it from a terminal to see the traceback; a missing Python module needs adding to `hiddenimports`. |
| App starts but the logo, icons or user guide are missing | A data file isn't bundled; check `datas=` in `audioedition.spec`. |
| No sound in preview in the built app | QtMultimedia's FFmpeg plugin wasn't bundled; check the PyInstaller warnings for `multimedia` and add it to `hiddenimports`. |
| `macos-15-intel` runner not found | GitHub has retired that Intel image. Use whichever Intel macOS runner is current, or drop the Intel build (Apple stopped selling Intel Macs in 2023). |
| Inno Setup step fails to find `iscc.exe` | Chocolatey's install path changed; update the path in `build.yml`. |
