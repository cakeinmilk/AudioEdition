# AudioEdition developer guide

Everything you need to change AudioEdition safely.

## Contents

1. [Setup](#setup)
2. [Project layout](#project-layout)
3. [Architecture](#architecture)
4. [The export contract](#the-export-contract)
5. [Testing](#testing)
6. [Code style](#code-style)
7. [Common changes](#common-changes)
8. [Where things are stored](#where-things-are-stored)
9. [Technology choices](#technology-choices)

---

## Setup

You need **Python 3.11+** and **git**. Optional: **ffmpeg** (only for regenerating screenshots).

```bash
git clone https://github.com/cakeinmilk/AudioEdition.git
cd AudioEdition
python -m venv .venv
# Windows:      .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -e ".[dev]"
```

`-e` installs in editable mode: code changes take effect the next time you run the app, with no
reinstall.

| Task | Command |
| --- | --- |
| Run the app | `python -m audioedition` (or `audioedition`) |
| Run all tests | `pytest` |
| Lint | `ruff check .` |
| Format | `ruff format src tests packaging tools` |
| Build an app locally | see [Building and releasing](building-and-releasing.md#building-locally) |
| Regenerate screenshots | `python tools/take_screenshots.py` |

**Linux only:** Qt needs some system libraries. On Debian/Ubuntu:
`sudo apt install libegl1 libgl1 libxkbcommon0 libfontconfig1 libdbus-1-3`.
Linux is supported for development, not as a release platform.

### Editors

Any editor works. PyCharm: open the folder and set the interpreter to `.venv`. VS Code: install the Python
and Ruff extensions and select the `.venv` interpreter.

---

## Project layout

```
src/audioedition/
  __init__.py          App name, version, support email, resources path
  __main__.py          `python -m audioedition`
  app.py               Entry point: creates the QApplication and main window
  settings.py          Settings dataclass + load/save via QSettings, KARDS4 migration
  errors.py            Log file and last-resort error dialog
  core/                Business logic. NO Qt imports allowed here.
    tracks.py          Track dataclass, folder scanning, durations
    naming.py          Exported filename rules (the 3.01-compatible contract)
    tagging.py         ID3 tags written on export
    export.py          Pre-export checks, export plan, running the export
    running_order.py   Save/load .audioedition files (and KARDS4 .kards files)
  ui/                  Everything the user sees (PySide6)
    main_window.py     Main window, menus, actions, export flow
    track_list.py      The two track lists, drag and drop, reordering
    player.py          Preview player bar
    settings_dialog.py Settings window
    help_dialog.py     In-app user guide (renders docs/user-guide.md)
    theme.py           Light/dark palettes and the stylesheet
    icons.py           Line icons as inline SVG
  resources/logo.svg   Logo on its tile (window icon, header, app icon source)
tests/                 pytest suite (core + headless UI tests)
  fixtures/tone.mp3    2-second MP3 used by tests
packaging/             PyInstaller spec, Inno Setup script, icon generator
tools/                 Developer scripts (screenshots)
docs/                  Documentation (the user guide is also bundled into the app)
.github/workflows/     CI (tests) and builds (installers)
```

---

## Architecture

```
            ┌──────────────── ui/ (PySide6) ────────────────┐
 user ───▶  │ MainWindow ── TrackList ×2, PlayerBar,         │
            │               SettingsDialog, HelpDialog       │
            └───────┬────────────────────────────┬──────────┘
                    │ calls                      │ reads/writes
            ┌───────▼──────── core/ ────────┐ ┌──▼─────────────┐
            │ tracks · naming · tagging ·   │ │ settings.py    │
            │ export · running_order        │ │ (QSettings)    │
            └───────┬───────────────────────┘ └────────────────┘
                    │ mutagen (MP3/ID3), shutil, pathlib
                 files on disk
```

**Rules**

- **`core/` never imports Qt.** It is plain Python that is easy to test and could sit behind a different UI
  (or a command-line tool) later. The UI is a thin layer that calls into it.
- **Tracks are identified by full path** (`Track.path`), never by file name. This is what lets a running
  order mix folders, and what fixed the 3.01 bug where changing folder broke the list.
- **`Track` is immutable** and holds what was read from the file (duration, title, artist, or an error).
  `duration is None` means "unreadable"; the UI shows it in orange and export refuses it.

**How the main window holds state**

- `MainWindow.folder_tracks` — every track in the current source folder.
- `order_list.tracks()` — the running order (the list widget is the source of truth).
- The source list shows `folder_tracks` minus anything already in the running order (and filtered by the
  filter box). `refresh_source_view()` rebuilds it; call it after anything changes the running order.
- `opening` / `closing` — the pinned tracks from Settings. `export_tracks()` returns
  `opening + running order + closing`, which is what gets totalled, checked and exported.
- `dirty` — the running order has changed since it was last saved or exported. Used to confirm before
  closing, clearing or opening another order.

**Export flow** (`MainWindow.export`): choose folder → `check_export()` returns `Issue`s (errors block;
warnings need a Yes) → `run_export()` copies + tags each file, calling a progress callback that drives a
`QProgressDialog` and supports cancel → result dialog. A failure on one file is recorded and the rest
continue.

**Drag and drop** (`TrackList`): drags carry row numbers under a private MIME type. A drop on the same
list reorders; a drop on the other list takes the rows from the source and emits `tracks_dropped`, which
the main window handles. Files dragged in from Explorer/Finder arrive as URLs and emit `files_dropped`.

**Theme**: `theme.apply_theme()` sets the Fusion style, a palette and a stylesheet. Icons are re-coloured
SVGs, regenerated by `MainWindow.apply_theme()` when the theme changes (including when the OS switches
light/dark while the app is open).

---

## The export contract

Some behaviour **must not change** without agreement from the groups using AudioEdition (Richmond
Talking News first of all), because people downstream depend on it.

1. **File names**: `NN_<cleaned name>` where NN is the 1-based position zero-padded to two digits, and
   cleaning turns each run of whitespace into `_`, `&` into `+`, and removes `…`. Implemented in
   `core/naming.py`. `tests/test_naming.py` contains the original 3.01 code verbatim and checks AudioEdition
   gives identical output for a range of awkward names; **if that test fails, the change is wrong.**
2. **Source files are never modified.** Export copies (`shutil.copy2`, keeping timestamps) and tags the copy.
3. **Tags**: TRCK = `NN`; TALB = album prefix + issue number (if not blank); TPE2 = album artist (if
   not blank) unless TPE1 contains a keep-keyword. Other tags are preserved. Implemented in
   `core/tagging.py`. Nothing group-specific is built in: prefix, album artist and keywords are settings
   (empty on a new installation, which is asked for them before its first export).

Deliberate differences from 3.01 are listed in the [changelog](../CHANGELOG.md).

---

## Testing

```bash
pytest            # everything (~10 seconds)
pytest -k naming  # one area
pytest -x -v      # stop at first failure, verbose
```

- `tests/conftest.py` sets `QT_QPA_PLATFORM=offscreen` so UI tests run without a screen, and provides
  `make_mp3(name, folder=..., artist=...)` which writes a real MP3 into a temp folder.
- UI tests use [pytest-qt](https://pytest-qt.readthedocs.io/). Anything that would open a modal dialog
  (file pickers, message boxes) must be monkeypatched. An autouse fixture makes any message box or dialog a test
  didn't patch fail the test straight away, so it never hangs waiting for a click. The `window` fixture
  already answers "Yes" to `QMessageBox.question`.
- CI runs the tests on Linux and Windows for every push, and also on macOS for `master` and pull
  requests.

**Before pushing:** `ruff check . && pytest`.

**Packaged app:** `AudioEdition --self-test` checks a built app really works (see
[Building and releasing](building-and-releasing.md#the-self-test)); CI runs it on every build.

**Manual check before a release** (things the automated tests can't see): run the built app on a real
Windows PC and a real Mac; export a real edition and play it on the players your listeners use; check preview
playback; check dark mode; double-click a saved `.audioedition` file.

---

## Code style

- Formatting and linting by **ruff** (line length 100, settings in `pyproject.toml`).
- Type hints on public functions. Dataclasses for plain data.
- Keep user-facing wording plain and friendly; the users are charity staff and volunteers, not
  technicians. Say what to do, not just what went wrong.
- Every interactive widget gets a tooltip and an accessible name.
- Never swallow exceptions silently; show them to the user or record them in `ExportResult.failures`.

---

## Common changes

### Add a setting

1. Add a field with a default to `Settings` in `src/audioedition/settings.py`. Supported types: `str`, `int`,
   `bool`, `list[str]`. Loading and saving are automatic.
2. Add a control to `SettingsDialog` (`ui/settings_dialog.py`): create it in `__init__`, reset it in
   `_restore_defaults`, and read it back in `result_settings`.
3. Use it where needed (`self.settings.<name>` in the main window).
4. Add it to `tests/test_settings.py` and document it in the user guide's *Settings* section.

### Change a tag

Edit `apply_tags` in `core/tagging.py` and `tests/test_tagging.py`. If it should be configurable, add a
field to `TagRules` and a setting (above) that feeds it via `Settings.tag_rules()`.

### Add an icon

Add an SVG body (24×24 viewBox, stroke-based, `stroke` is filled in) to `_BODIES` in `ui/icons.py`.
`test_all_icons_render` checks it loads.

### Bump the version

Change `__version__` in `src/audioedition/__init__.py` (the only place), add a `CHANGELOG.md` entry, then follow
[Building and releasing](building-and-releasing.md).

### Change the app name

`APP_NAME` in `src/audioedition/__init__.py`, plus the installer (`packaging/audioedition.iss`), the spec's bundle
identifier, and the docs. Note that changing `APP_NAME` or `ORG_NAME` moves where settings are stored, so
users would lose their settings unless they are migrated.

---

## Where things are stored

| What | Windows | macOS |
| --- | --- | --- |
| Settings, window size, last folders | Registry `HKEY_CURRENT_USER\Software\Richmond Talking News\AudioEdition` | `~/Library/Preferences/uk.org.rtn.AudioEdition.plist` |
| Saved running orders | Wherever the user saves them (`.audioedition`, JSON) | same |
| Log files (`audioedition.log`, `crash.log`) | `%LOCALAPPDATA%\Richmond Talking News\AudioEdition` | `~/Library/Application Support/Richmond Talking News/AudioEdition` |

**Moving from KARDS4.** KARDS4 (the 4.0 alphas) kept its settings under `RTN/KARDS4`. On the first start
with no AudioEdition settings, `settings.migrate_from_kards4()` copies them across, adds the tag rules
KARDS4 had built in (`RTN` / `RTN` / `BBC`) and marks the tags as set up.

**Logging and errors.** The packaged apps have no console window, so `errors.setup_logging()` sends
Python logging to a rotating `audioedition.log`, records hard crashes in `crash.log` (`faulthandler`), and
replaces `sys.excepthook` with a dialog that shows the error and where the log is. Any exception that
escapes a Qt slot ends up there instead of vanishing. Use `logging.getLogger(__name__)` in new modules;
**Help › Show Log Files** opens the folder for users.

An `.audioedition` file is JSON:

```json
{
  "format": "audioedition-running-order",
  "version": 1,
  "issue": 2866,
  "album": "RTN2866",
  "tracks": ["C:\\Recordings\\Headlines.mp3", "C:\\Recordings\\Sport & Weather.mp3"]
}
```

`issue` is what is read back; `album` is written only so the file is easy to read. KARDS4 `.kards`
files are the same apart from `"format": "kards-running-order"` and still load; files from its first
alpha have only `album` (e.g. `"RTN2865"`), and the issue number is taken from it.

If the format ever changes, increase `FORMAT_VERSION` in `core/running_order.py` and keep loading old
versions.

---

## Technology choices

| Choice | Why |
| --- | --- |
| **Python** | Same language as KARDS 3, the app AudioEdition replaced at RTN. |
| **PySide6 (Qt 6)** | The official Qt for Python. Native-feeling on Windows and macOS, dark mode, good accessibility, built-in audio playback (QtMultimedia), and LGPL-licensed. |
| **mutagen** | Mature, pure-Python MP3/ID3 library, already used by KARDS 3. |
| **PyInstaller** | Turns the app into a normal Windows program / Mac app with Python bundled inside, so users install nothing else. |
| **Inno Setup** | Free, widely used Windows installer builder. |
| **GitHub Actions** | Builds the Windows and Mac versions on real Windows and Mac machines, so no one needs a Mac to make a Mac release. |

AudioEdition is licensed under the GNU GPL, version 3 or later (see `LICENSE`); mutagen is GPL-2.0-or-later,
which is why the app as a whole is GPL. Qt for Python is LGPL-licensed; AudioEdition uses it unmodified
and as separate library files (PyInstaller "one-folder" mode). Every dependency must stay open source,
which free code signing for open-source projects (SignPath) also requires.
