# Changelog

All notable changes to AudioEdition. Versions follow
[semantic versioning](docs/building-and-releasing.md#versioning).

## 1.0.0 — first release (2026-12-30)

The first full release of AudioEdition, and the first one for the Microsoft Store.

### New

- **Microsoft Store.** AudioEdition is packaged for the Microsoft Store, which signs it, so the Store copy
  installs without the SmartScreen warning and updates itself. The downloads on the Releases page are
  unchanged. See [Microsoft Store](docs/building-and-releasing.md#microsoft-store).
- **Output folder starts in Documents.** Choosing where to export (or which folder to clean up) starts in
  the last folder used, or in the Documents folder the first time or if that folder has gone (for example
  a USB stick that has been taken out).

## 1.0.0a1 — first AudioEdition alpha (2026-12-30)

AudioEdition is the new, public name of KARDS4, the running-order app Richmond Talking News built to
replace KARDS 3.01. It is now free software under the GNU GPL (version 3 or later) and suitable for any
group that makes editions from MP3 recordings. **Exported file names are unchanged.**

### Changed

- New name, new logo, and a new home: <https://github.com/cakeinmilk/AudioEdition>.
- **Tags are set up by each group:** the album prefix (e.g. `RTN`, giving `RTN2866`), the album artist
  and the "keep album artist" words (e.g. `BBC`) are settings. A new installation asks for them before
  its first export; nothing RTN-specific is built in. **Restore Defaults** no longer resets them.
- Running orders are saved as `.audioedition` files. KARDS4 `.kards` files still open with **Open**.
- Errors now point to the issues page on GitHub instead of an email address.

### New

- **Moving from KARDS4:** the first time AudioEdition starts on a computer that had KARDS4, it copies its
  settings, issue numbers and tag rules (`RTN` / `RTN` / `BBC`), so there is nothing to set up.

## Before AudioEdition: KARDS4

### KARDS4 4.0.0a2 (2026-12-29)

#### Fixed

- A source folder whose MP3s are inside sub-folders showed no tracks and gave no explanation. KARDS4 now
  offers to show the MP3s in the sub-folders, and says when a folder has no MP3s at all.
- An unexpected error while reading one file could stop the whole folder loading, with no message (the
  packaged app has no console). Each file is now read independently, and any unexpected error is shown
  and written to a log file.

#### Changed

- The **Album** box is now an **Issue** box: you enter the issue number and every track is tagged with
  the album `RTN` followed by it (e.g. `RTN2866`). Exporting needs an issue number. After an export the
  next running order suggests the next issue, and exporting an issue that isn't after the last one
  exported asks you to confirm first. Saved running orders keep the issue number; ones saved by
  4.0.0a1 still open.

#### New

- **USB sticks from a Mac:** macOS adds hidden `._` files (e.g. `._01_Headlines.mp3`) beside files on USB
  sticks, and many players list them as tracks that won't play. Exporting now removes the ones for the
  exported tracks, and **File › Clean Up USB Stick…** removes them (and `.DS_Store` files) from any
  folder, on Mac or Windows.
- **Smaller download:** the Windows app is about 84 MB instead of 140 MB. Parts of Qt that KARDS never
  uses are left out.
- **Self-test** (`KARDS4 --self-test`): checks icons, preview playback, export and tagging, the user
  guide and settings inside the installed app, then reports. Every build runs it on Windows and Mac.
- Log files (Help › Show Log Files) to help diagnose problems.
- Dropping a folder from Explorer/Finder onto the source list opens it.

### KARDS4 4.0.0a1

A complete rebuild of KARDS 3.01 in Python + PySide6 (Qt 6). **Exported file names are unchanged.**

#### New

- Runs on **macOS** (Apple Silicon and Intel) as well as Windows, with a Windows installer and Mac disk
  images built automatically.
- Modern interface with **light and dark** themes that follow the computer.
- **Drag and drop** within and between lists, and from Explorer/Finder; **multi-select**; move several
  tracks at once.
- **Preview playback** of any track.
- **Filter** box for the source list.
- **Saved running orders** (`.kards` files), which can be reopened or double-clicked.
- **Album name** field for each edition (replaces the hard-coded `RTN2865`).
- **Settings:** album artist, "keep album artist" keywords, opening and closing tracks (e.g. sig tune),
  target length, appearance, open folder after export.
- **Target length** display (over/under).
- **Checks before export:** missing/unreadable files, overwriting originals, non-empty output folder,
  existing files, duplicates, target length.
- **Export progress** with cancel, and a report of any files that failed.
- Remembers the last source/output folders and the window size.
- **User guide** built into the app (Help › KARDS User Guide).
- Keyboard shortcuts for everything.

#### Changed

- **Album artist rule:** the album artist (`RTN`) is now skipped when the track's artist *contains* a keep
  word (default `BBC`, case-insensitive). 3.01 only skipped an artist called exactly `BBC`, so tracks
  by e.g. "BBC Radio 4" used to get album artist `RTN` and now keep their own.
- Source tracks are listed in natural order (Track 2 before Track 10).

#### Fixed

- `.MP3` files with an upper-case extension were not listed.
- Changing the source folder broke durations and export for tracks already in the running order.
- Clicking buttons before choosing a folder crashed the app.
- "Move to top" lost the selection.
- Errors while tagging were silently ignored.
- Existing files in the output folder were overwritten without warning.
- The logo and images only loaded if they were next to the `.exe` (missing `import sys`).
- Opening the output folder only worked on Windows.

#### Removed

- Build output (`build/`, `dist/`) and editor settings are no longer kept in the repository.

### KARDS 3.01

The original Windows-only Tkinter version.
