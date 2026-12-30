# AudioEdition

**AudioEdition** builds a running order of MP3 recordings and exports it as an edition: every track is
copied, numbered (`01_`, `02_`, …) and tagged so it plays in the right order on any MP3 or talking-book
player. It runs on **Windows and macOS**.

It is developed by [Richmond Talking News](https://rtn.org.uk), which makes an audio newspaper
for blind and partially sighted listeners, and is free for any talking newspaper, magazine or other group
that puts together editions from MP3 recordings. Read more on
[AudioEdition's page at Richmond Talking News](https://www.rtn.org.uk/about-us/audioedition).

![AudioEdition](docs/images/main-window-light.png)

## What it does

- Pick a folder of recordings, drag them into order, and preview any track before adding it.
- Add your signature tune (or any opening and closing track) to every edition automatically.
- See the total length against a target length.
- Check before exporting: missing or unreadable files, duplicates, files that would be overwritten.
- Export numbered copies tagged with the track number, an album such as `RTN2866` (your prefix plus the
  issue number, which counts up after each export) and an album artist.
- Save a running order and come back to it later.
- Clean up the hidden `._` files a Mac leaves on USB sticks, which many players show as broken tracks.

## Download

Installers for Windows and macOS are attached to each
[release](https://github.com/cakeinmilk/AudioEdition/releases). The
[user guide](docs/user-guide.md#installing-audioedition) explains how to install them. Windows releases
are code-signed through the SignPath Foundation once it has accepted the project (see the
[code signing policy](#code-signing-policy)).

## Documentation

| Document | For |
| --- | --- |
| [User guide](docs/user-guide.md) | Everyone using AudioEdition: installing, building a running order, exporting, settings, troubleshooting. Also shown inside the app (**Help › AudioEdition User Guide**). |
| [Developer guide](docs/developer-guide.md) | Anyone changing the code: setup, architecture, tests, conventions. |
| [Building and releasing](docs/building-and-releasing.md) | Whoever publishes new versions: CI, installers, versioning, code signing. |
| [Roadmap](docs/roadmap.md) | Where AudioEdition is going next. |
| [Changelog](CHANGELOG.md) | What changed in each version. |

## Quick start (developers)

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m audioedition   # run the app
pytest                   # run the tests
```

## Problems and ideas

Please use the [issues page](https://github.com/cakeinmilk/AudioEdition/issues).

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by
[SignPath Foundation](https://signpath.org).

- **What is signed:** the Windows program (`AudioEdition.exe`) and installer
  (`AudioEdition-<version>-Windows-Setup.exe`) attached to the
  [releases](https://github.com/cakeinmilk/AudioEdition/releases), from the first release after SignPath
  Foundation accepted the project. Earlier releases are unsigned. The Mac apps are signed separately,
  with Richmond Talking News's own Apple Developer ID once it has one.
- **How:** every release is built from this repository's source code by GitHub Actions
  ([build workflow](.github/workflows/build.yml)); nothing built by hand is ever signed.
- **Team:**
  - Committers and reviewers: [cakeinmilk](https://github.com/cakeinmilk) (Richmond Talking News).
    Changes from anyone else, for example pull requests, are reviewed by a committer before they are
    merged.
  - Approvers: [cakeinmilk](https://github.com/cakeinmilk). Every signing request is approved by hand.
- Team members use two-factor authentication for GitHub and SignPath.

## Privacy

This program will not transfer any information to other networked systems unless specifically
requested by the user or the person installing or operating it. Your recordings, running orders and
settings stay on your own computer.

## Licence

AudioEdition, including its logo, is free software: you can redistribute it and/or modify it under the
terms of the [GNU General Public License](LICENSE), version 3 or (at your option) any later version. It
comes with no warranty.

It is built with [Qt for Python (PySide6)](https://doc.qt.io/qtforpython-6/), used under the GNU LGPL
version 3, and [Mutagen](https://github.com/quodlibet/mutagen), used under the GNU GPL version 2 or later.
