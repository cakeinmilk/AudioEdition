# AudioEdition user guide

AudioEdition puts together a **running order** of MP3 recordings and **exports** it to a folder.
Each exported file is numbered (`01_`, `02_`, …) and tagged so it plays in the right order. It was made
by Richmond Talking News for its audio newspaper, and works for any talking newspaper, magazine
or other edition made of MP3 recordings.

![The AudioEdition main window](images/main-window-light.png)

**Contents**

1. [Installing AudioEdition](#installing-audioedition)
2. [The main window](#the-main-window)
3. [Building a running order](#building-a-running-order)
4. [Previewing a track](#previewing-a-track)
5. [Exporting](#exporting)
6. [Saving and reopening a running order](#saving-and-reopening-a-running-order)
7. [Settings](#settings)
8. [Keyboard shortcuts](#keyboard-shortcuts)
9. [Coming from KARDS](#coming-from-kards)
10. [Troubleshooting](#troubleshooting)

---

## Installing AudioEdition

Download the latest version from the
[Releases page](https://github.com/cakeinmilk/AudioEdition/releases), or get it from whoever looks after
AudioEdition in your group. Copying it from a USB stick works just as well as downloading it.

### Windows (10 or 11)

1. Download **`AudioEdition-<version>-Windows-Setup.exe`** and run it.
2. Windows may show **"Windows protected your PC"**. This appears because AudioEdition is not (yet)
   code-signed; it does not mean anything is wrong. Click **More info**, then **Run anyway**.
3. Follow the installer. You do not need administrator rights. Tick "Create a desktop shortcut" if you
   want one.

AudioEdition then appears in the Start menu. To remove it, use **Settings › Apps › Installed apps › AudioEdition ›
Uninstall**.

> **No installer?** `AudioEdition-<version>-Windows-Portable.zip` runs without installing: unzip it anywhere and
> double-click `AudioEdition.exe` inside the folder.

### Mac (macOS 13 Ventura or later)

1. Pick the right download:
   - **`…-macOS-AppleSilicon.dmg`** for Macs with an M1, M2, M3 (or later) chip.
   - **`…-macOS-Intel.dmg`** for older Intel Macs.
   Not sure? Apple menu › **About This Mac** shows "Chip: Apple M…" or "Processor: Intel…".
2. Open the `.dmg` and drag **AudioEdition** onto the **Applications** folder.
3. The first time only, macOS will say it **cannot verify the developer** (AudioEdition is not yet signed with an
   Apple Developer ID):
   - Try to open AudioEdition from Applications, and click **Done** / **OK** on the warning.
   - Open **System Settings › Privacy & Security**, scroll down, and click **Open Anyway** next to the
     message about AudioEdition. Confirm with your password.
   - On macOS 14 or earlier you can instead **right-click (or Control-click) AudioEdition › Open › Open**.

   After this, AudioEdition opens normally.

### Updating

Install the new version over the old one. Your settings are kept.

---

## The main window

| Area | What it is for |
| --- | --- |
| **Source tracks** (left) | The MP3 files in the folder you choose. Tracks you have already put in the running order are hidden here. |
| **Running order** (right) | The tracks that will be exported, in order. The `#` column is the number each file will get. |
| **Arrow buttons** (middle) | `→` adds the selected source tracks; `←` sends running-order tracks back. |
| **Preview bar** | Plays the selected track so you can check it. |
| **Issue** (bottom left) | The issue number of this edition. Every exported file gets an album made from your album prefix and this number, e.g. `RTN2866`. |
| **Total** (bottom right) | The running time of everything that will be exported. If a target length is set, it shows how far over or under you are. |
| **Export tracks…** | Creates the numbered, tagged copies. |

AudioEdition follows your computer's light or dark appearance automatically; you can choose one in
[Settings](#settings).

![AudioEdition in dark mode](images/main-window-dark.png)

---

## Building a running order

1. Click **Choose folder…** and pick the folder that holds this edition's MP3s.
   AudioEdition remembers it next time. Use the **↻** button if files have been added to the folder since.
   If the MP3s are in folders *inside* the one you chose (for example `Recordings\Week 40`), AudioEdition
   offers to show those too. The line under *Source tracks* shows the folder in use and says if no MP3s
   were found there.
2. Add tracks to the running order in whichever way suits you:
   - Select one or more tracks and click **→** (or press **Enter**).
   - **Double-click** a track.
   - **Drag** tracks across. You can drop them exactly where you want them in the order.
   - Drag MP3 files straight from Explorer/Finder onto the running order.
3. Put the tracks in order:
   - **Drag** them up or down, or
   - use the buttons above the list: **move to top**, **up**, **down**, **move to bottom**.
     They work on several selected tracks at once.
4. To take a track out, select it and press **Delete** (or click **←**, or drag it back to the left).

**Selecting several tracks:** hold **Ctrl** (Windows) / **⌘ Cmd** (Mac) and click, or hold **Shift** to
select a range.

**Filter:** type in the *Filter…* box to find tracks by name in a big folder.

**Tracks from more than one folder:** you can change the source folder at any time. Tracks already in the
running order stay there and still export correctly.

**A track shown in orange** could not be read: the file is missing, damaged, or not really an MP3. Hover
over it to see why. AudioEdition will not export until it is fixed or removed.

---

## Previewing a track

Select a track in either list and press **Space**, or click **▶** in the preview bar. Click **▶/❚❚** or
press **Space** again to pause, **■** to stop. Drag the slider to jump around inside the track.
Double-clicking a track in the running order also plays it.

---

## Exporting

1. Check the **Issue** box at the bottom left. It shows the album every file will be tagged with, for
   example `RTN2866`. If it says *Not set*, type the issue number (just the number). AudioEdition will not
   export without one. The first time you export, AudioEdition asks how to tag the tracks (see
   [Settings](#settings)); you only need to do that once. After an export, the next new running order moves on to the next issue
   automatically, and AudioEdition asks you to confirm if you export an issue number that isn't after the last
   one you exported.
2. Click **Export tracks…** (or press **Ctrl+E** / **⌘E**).
3. Choose the folder to export into. **An empty folder is best.** The chooser starts in the last folder
   you exported to, or in your **Documents** folder the first time.
4. AudioEdition checks everything first:
   - It **stops** if a file is missing or unreadable, or if exporting would overwrite one of your original
     recordings.
   - It **asks you to confirm** if the folder is not empty, if files with the same names already exist (they
     would be replaced), if the same track is in the order twice, or if the total is over/under the target.
5. A progress bar shows each file being exported. You can cancel part way through.
6. When it finishes you can **open the folder**, **start a new running order**, or **keep this one**.

### What an exported file looks like

The original recordings are never changed. AudioEdition writes **copies**:

| Original file | Position | Exported as |
| --- | --- | --- |
| `Headlines.mp3` | 1 | `01_Headlines.mp3` |
| `Sport & Weather.mp3` | 2 | `02_Sport_+_Weather.mp3` |
| `What's on… this week.mp3` | 3 | `03_What's_on_this_week.mp3` |

The name rules are exactly the same as KARDS 3: spaces become `_`, `&` becomes `+`, and `…` is removed.
After 99 tracks numbering carries on as `100_`, `101_`, ….

Each copy is tagged with:

| Tag | Value |
| --- | --- |
| Track number | its position (`01`, `02`, …) |
| Album | Your album prefix followed by the issue number from the **Issue** box (e.g. `RTN` and 2866 give `RTN2866`) |
| Album artist | The album artist from Settings (e.g. `RTN`), **unless** the track's artist contains one of the "keep" words (e.g. `BBC`), in which case the album artist is left as it was. Not written if Settings leaves it empty. |

Every other tag on the file (title, artist, artwork, …) is kept.

If one file fails to export (for example the disk is full), AudioEdition carries on with the rest and then lists
what failed and why.

### Putting an edition on a USB stick

When a Mac copies files onto a USB stick, it adds a hidden file beside each one, such as
`._01_Headlines.mp3`, plus `.DS_Store` files. You can't see them on the Mac, but many MP3 and
talking-book players list them as extra tracks that won't play.

- **Exporting straight onto the stick** is simplest: AudioEdition removes the hidden files for the tracks it
  exports.
- **If you copy the edition onto the stick yourself** (for example by dragging it in Finder), choose
  **File › Clean Up USB Stick…** afterwards, pick the stick, and AudioEdition removes them.

**Clean Up USB Stick** also works on Windows, for a stick that has been used on a Mac. It only removes
files that macOS made; your recordings are never touched. Eject the stick properly before unplugging it.

---

## Saving and reopening a running order

You do not have to export straight away.

- **Save** (top right, or **Ctrl+S** / **⌘S**) saves the running order and issue number as a small
  `.audioedition` file. It stores *where* the recordings are, not the recordings themselves, so keep them
  where they are.
- **Open** (or **Ctrl+Shift+O**) loads one again. You can also double-click an `.audioedition` file.
  **Open** also reads running orders saved by KARDS4 (`.kards` files).

If a recording has been moved or deleted since, it shows in orange.

AudioEdition asks before you close the window, clear the list, or open another running order if your current one
hasn't been saved or exported.

---

## Settings

Open **Settings** with the ⚙ button (or **File › Settings…** on Windows, **AudioEdition › Settings…** on a Mac).

![The Settings window](images/settings.png)

**Tags written on export**

These describe how your group tags its editions. AudioEdition asks for them before your first export.

- **Album prefix:** the album is this followed by the issue number. For example `RTN` gives `RTN2866`;
  `Edition ` (with a space) gives `Edition 2866`. The line underneath shows what the album will be.
  Leave it empty for just the number.
- **Album artist:** written to every exported track's *Album artist* tag, for example your group's name.
  Leave it empty to leave each track's album artist as it is.
- **…except when artist contains:** a comma-separated list of words. If a track's *Artist* contains any of
  them (capital letters don't matter) its album artist is left alone, for example `BBC`.

**Every running order**

- **Opening track / Closing track:** a recording added automatically at the start / end of every export,
  for example your signature tune. They are shown above the running order and counted in the total,
  and the numbers in the `#` column allow for them. Use **Clear** to stop using one.
- **Target length:** the length an edition should be. The total at the bottom then says how much is left to
  fill or how far over you are, and export warns you if you're not on target. "No target" turns it off.

**General**

- **Appearance:** match your computer, or always light / always dark.
- **Open the output folder after exporting:** on by default.

**Restore Defaults** puts everything except the tags back as it was when AudioEdition was installed.

---

## Keyboard shortcuts

On a Mac use **⌘ Cmd** wherever this says **Ctrl**.

| Action | Shortcut |
| --- | --- |
| Choose source folder | Ctrl+O |
| Reload source folder | F5 (Windows) / ⌘R (Mac) |
| Add selected track(s) | Enter (in the source list) |
| Remove selected track(s) | Delete or Backspace (in the running order) |
| Move up / down | Ctrl+↑ / Ctrl+↓ |
| Move to top / bottom | Ctrl+Shift+↑ / Ctrl+Shift+↓ |
| Play / pause preview | Space (in either list) |
| New running order | Ctrl+N |
| Open running order | Ctrl+Shift+O |
| Save running order | Ctrl+S |
| Export | Ctrl+E |
| Settings | Ctrl+, |
| User guide | F1 (Windows) / ⌘? (Mac) |

---

## Coming from KARDS

AudioEdition is the successor of KARDS, which Richmond Talking News used before. If you used it:

- **Exported file names are exactly the same** as KARDS 3.
- If **KARDS4** (the test versions) was used on the same computer, AudioEdition starts with its settings,
  issue number and tag rules, so there is nothing to set up. KARDS4 running orders (`.kards`) open with
  **Open**.
- Runs on **Mac as well as Windows**, with a modern look and dark mode.
- The **album** is your prefix followed by the issue number you enter for each edition (KARDS 3 always
  wrote `RTN2865`).
- The **album artist** rule matches any artist *containing* a keep word (e.g. "BBC Radio 4" for `BBC`).
  KARDS 3 only matched an artist called exactly "BBC".
- **New:** drag and drop, multi-select, preview playback, filter, saved running orders, opening/closing
  tracks, target length, checks before exporting, progress bar and error report, settings.
- **Fixed:** files ending `.MP3` (capitals) were ignored; changing the source folder broke tracks already in
  the running order; clicking buttons before choosing a folder crashed; "move to top" lost the selection;
  tagging errors were silently hidden; existing files in the output folder were overwritten without warning.

---

## Troubleshooting

**My folder shows no tracks.** Look at the line under *Source tracks*:
- **It says "no MP3 files found here"**: the folder has no files ending `.mp3`. Windows hides file
  endings by default, so check the files really are MP3s: in File Explorer choose **View › Show › File name
  extensions**. If the recordings are in folders inside this one, choose the folder that holds them
  (AudioEdition also offers to show them when you pick the folder above).
- **It still shows a different folder, or nothing**: the folder couldn't be opened. AudioEdition shows a message
  saying why; if it didn't, please send us the log files (below).

**The player shows extra tracks that won't play**, often with names starting `._`. The stick was used
on a Mac. Choose **File › Clean Up USB Stick…** and pick the stick (see
[Putting an edition on a USB stick](#putting-an-edition-on-a-usb-stick)).

**A track is orange.** Hover over it to see the reason. Usually the file has been moved, renamed or deleted,
or it isn't really an MP3 (for example a `.wav` renamed to `.mp3`).

**Export says "would overwrite one of the source files".** You chose the folder that holds the original
recordings and a numbered copy would replace one of them. Choose a different (empty) folder.

**There is no sound when previewing.** Check your computer's volume and output device. Previewing doesn't
affect exporting.

**Mac: "AudioEdition is damaged and can't be opened".** This can happen if the download was interrupted or
macOS is being extra cautious. Download it again. If it still happens, open the **Terminal** app and run
`xattr -cr /Applications/AudioEdition.app`, then open AudioEdition again.

**Something else.** Tell whoever looks after AudioEdition in your group, or report it on the
[AudioEdition issues page](https://github.com/cakeinmilk/AudioEdition/issues), with what you were doing
and the exact message you saw. **Help › About AudioEdition** shows the version number; please include it.

**Self-test.** Support may ask you to run AudioEdition's self-test, which checks that everything in the app
works and then closes. On Windows, press **Windows+R**, type
`"%LOCALAPPDATA%\Programs\AudioEdition\AudioEdition.exe" --self-test` and press Enter. On a Mac, open **Terminal**
and run `/Applications/AudioEdition.app/Contents/MacOS/AudioEdition --self-test`. Then send `selftest.txt` from the
log folder (below).

**Log files.** AudioEdition keeps a log of what it did and any errors. **Help › Show Log Files** opens the
folder; attach `audioedition.log` (and `crash.log` if there is one) to your report. They contain file and folder
names but no recordings.
