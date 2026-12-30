# AudioEdition roadmap

Where AudioEdition has got to and what comes next. Priorities are set by Richmond Talking News (RTN),
which develops it; ideas from other groups are welcome on the
[issues page](https://github.com/cakeinmilk/AudioEdition/issues). Items further down are ideas, not
commitments. Each version should be something people can use for real editions.

## Done

**KARDS4 (the 4.0 alphas, 2026).** A rebuild of RTN's KARDS 3.01 for Windows and macOS: a modern
light/dark interface, drag and drop, preview playback, saved running orders, opening/closing tracks such
as a signature tune, target length, checks before export, the issue number counting up after each export,
removal of the hidden `._` files macOS leaves on USB sticks, a small app with a `--self-test` run on
every build, and automatic builds for Windows and both kinds of Mac. File names stay identical to
KARDS 3.01.

**AudioEdition 1.0.0a1.** New name and logo; open source (GPL-3.0-or-later); nothing RTN-specific
built in (album prefix, album artist and keep words are settings, asked for before the first export);
`.audioedition` running orders; settings carried over from KARDS4.

**AudioEdition 1.0.0.** First full release and first Microsoft Store release; choosing an output folder
starts in Documents. RTN tests it through the Store release.

## Next — 1.0.x

Done in this order. Each step is something people can use.

1. **Compare with KARDS 3.01.** Export one or more real editions with both and compare the output
   folders: file names must match exactly; tags as described in the changelog. Done by someone at RTN who
   still has 3.01 installed, once 1.0.0 has had some use.
2. **More checks before export:** very short or silent tracks, mismatched bitrates or sample rates,
   unusually quiet or loud tracks, very long file names.
3. **Update check:** on start-up, say when a newer version is available, with a download link. The
   repository is public, so this can read the latest GitHub release. It must be possible to turn off,
   and the privacy statement must mention it. Not in the Store app, which the Store keeps up to date.

Still to do:

- [ ] RTN staff use the Store release for real editions on their own Windows PCs (and the Mac builds on
      Macs).
- [ ] Play an exported edition on the equipment/service RTN distributes it with.
- [x] Album name convention: a prefix followed by the issue number (RTN uses `RTN`, e.g. `RTN2866`).
- [x] Product name and logo: **AudioEdition**.
- [x] Where people download it: the [releases page](https://github.com/cakeinmilk/AudioEdition/releases);
      RTN also hands builds to its staff on USB sticks or Google Drive.
- [ ] **Microsoft Store:** 1.0.0 submitted for certification; once listed, add it to the README and the
      user guide.
- [ ] **Windows code signing:** applied to [SignPath Foundation](https://signpath.org) for free signing
      (December 2026; see [Building and releasing](building-and-releasing.md#code-signing)). Store copies
      are already signed by Microsoft.
- [ ] **Mac code signing:** RTN has applied for Apple's nonprofit fee waiver (December 2026). Once it is
      granted, add signing and notarisation to the build.
- [ ] Retire KARDS 3.01 at RTN.

Screen readers: nobody who makes editions at RTN uses one, so there is no separate screen-reader pass.
Everything can be done from the keyboard, and controls have accessible names; reports from other groups
are welcome.

## 1.1 — Production features

- **Templates:** named running-order skeletons (e.g. "Weekly edition": sig tune, headlines slot, local news
  slots, sport, closing sig tune) that you fill in each week. Generalises the opening/closing tracks.
- **Issue number in the export folder name**, if wanted.
- **Export report:** save a printable running-order sheet (track list with numbers and durations) as PDF
  or text alongside the export.
- **Export presets:** several output destinations or tag sets (e.g. one for the website, one for USB
  sticks).
- **Undo/redo** for running-order edits.
- **Remember the last running order** and offer to restore it after closing or a crash.
- **Track details panel:** title, artist, bitrate and file size of the selected track; edit title or
  artist before export.
- **Recent running orders** in the File menu.
- **Share settings between groups' computers:** export and import the tag settings (and opening/closing
  tracks) as a file, so a group can set up every computer the same way.

## 1.2 — Audio processing

Needs FFmpeg bundled as a program (adds roughly 30–80 MB to the download, LGPL build).

- **Loudness normalisation** (EBU R128, e.g. −16 LUFS) so every track plays at the same level.
- **Trim silence** at the start and end of tracks.
- **Single-file edition:** join the whole running order into one MP3, optionally with chapter markers.
- **Convert** non-MP3 recordings (WAV, M4A) to MP3 as part of the export.

## Later / ideas

- **Deliver directly** after export: copy to a USB stick (and eject it), upload by FTP/SFTP, or update a
  podcast RSS feed.
- **DAISY talking-book export** for players that support navigation by section.
- **Command-line mode** (`audioedition export order.audioedition --to <folder>`) for automation. The
  `core/` package already makes this straightforward.
- **Linux build**, if anyone needs it (the code already runs on Linux).
- **Translations**, if groups outside the UK want them.

## Not planned

- **Changeable file-name rules.** Whatever receives RTN's editions relies on the KARDS 3 names
  (`01_Sport_+_Weather.mp3`), so they are fixed and pinned by a test. If another group needs different
  names, raise it as an issue first.

## How to propose changes

Open an issue on the [issues page](https://github.com/cakeinmilk/AudioEdition/issues) describing the
problem it solves. Larger items get broken into issues and scheduled into a version above.
