# Batch File Renamer for Windows & macOS (batch-rename)

A simple tool for Windows and macOS that batch-renames files of **many formats in the same folder** (images, documents, videos, subtitles and more). No third-party packages are needed: just Python 3.10 or newer, which includes Tkinter.

[中文说明](README.zh.md) · [概览 / Overview](README.md)

## Features

- Works on the files directly inside the chosen folder (no sub-folders) and skips the undo log `.batch_rename_undo.json`.
- Mixed formats are fine, and **every file keeps its original extension** (`.jpg`, `.png`, `.pdf`, `.docx`, `.mp4`, `.srt`, ...).
- Extension filter: empty means all formats; or write `.jpg, .png, .pdf` or `jpg png`.
- Sorting: name (natural order, so `2.jpg` comes before `10.jpg`), modified time, extension, size; optional descending order.
- Four rename modes:
  1. **Sequence**: prefix + separator + zero-padded number, with start, step and digits, optionally keeping the original name.
  2. **Find & Replace**: in the file name before the extension, plain text or regular expression, with a case-sensitive switch.
  3. **Prefix / Suffix**: add a prefix and/or a suffix before the extension.
  4. **Template**: combine placeholders, see below.
- **Same name, different formats share one number**: e.g. `demo.mp4` + `demo.srt`, or `IMG_001.jpg` + `IMG_001.raw`, get the same number and keep their own extensions, so pairs stay together.
- Cleanup: case (keep / lower / UPPER / Title), trim spaces, collapse repeated spaces, replace spaces with `_` or `-`.
- Live preview table: original name, new name, status, coloured for "will rename / unchanged / conflict auto-fixed / conflict / invalid name".
- Save the current settings as a JSON preset and load it later.
- One-click **中文 / English** switch (Chinese by default); the preferred font is the system Chinese font: Microsoft YaHei on Windows, PingFang SC on macOS.

## Quick start

Project page: https://github.com/mumu-2025/batch-rename

    git clone https://github.com/mumu-2025/batch-rename.git

Or download the ZIP from the repository page (Code → Download ZIP) and unzip it.

**Windows**

1. Double-click `start.bat`.
2. If Python 3 is not installed, the window tells you in Chinese and English to install Python 3.10 or newer from https://www.python.org/downloads/ and to tick "Add python.exe to PATH".

You can also run `python -m renamer` (opens the window) or `pythonw -m renamer` (no console window).

**macOS**

1. Double-click `start_mac.command`.
2. If macOS says you do not have permission, open Terminal in this folder, run `chmod +x start_mac.command`, and double-click again.
3. If Gatekeeper says the file cannot be opened because it is from an unidentified developer, right-click `start_mac.command`, choose "Open", and confirm.
4. If Python 3 is missing, install Python 3.10 or newer from https://www.python.org/downloads/macos/ (the official installer includes Tkinter). If you installed Python with Homebrew and Tkinter is missing, run `brew install python-tk`.

Or open Terminal in this folder and run `python3 -m renamer`.

Then: click "Browse…" to choose a folder → pick a mode and settings → check the preview → click "Rename" and confirm the count.

## Modes and examples

| Mode | Settings | Original | New |
| --- | --- | --- | --- |
| Sequence | prefix `Trip`, 3 digits | `a2.jpg`, `a10.jpg` | `Trip_001.jpg`, `Trip_002.jpg` |
| Sequence + shared number | prefix `Trip`, shared number ticked | `b.mp4`, `b.srt` | `Trip_003.mp4`, `Trip_003.srt` |
| Sequence + keep name | no prefix, keep original name | `photo.jpg` | `001_photo.jpg` |
| Find & Replace | find `old`, replace `new` | `IMG_old.jpg` | `IMG_new.jpg` |
| Find & Replace (regex) | find `^(\d{4})-(\d{2})-`, replace `\2月_` | `2024-01-report.docx` | `01月_report.docx` |
| Prefix / Suffix | prefix `2026_`, suffix `_final` | `report.pdf` | `2026_report_final.pdf` |
| Template | `{n:03}_{name}` | `holiday.jpg` | `001_holiday.jpg` |
| Template | `{date}_{n:02}` | `a.png` (modified 2025-03-04) | `20250304_01.png` |

Template tokens:

- `{name}`: original file name without extension
- `{n}`: number; `{n:03}`: number padded to 3 digits
- `{date}`: file modified date, YYYYMMDD
- `{today}`: today's date, YYYYMMDD
- `{ext}`: original extension without the dot (usually not needed, because the extension is always kept)

Four quick-template buttons in the window save you from memorising tokens.

## Safety and undo

- Skips the system files `.DS_Store` (macOS), `Thumbs.db` and `desktop.ini` (Windows); they are never renamed.
- Checks characters forbidden on Windows and macOS `< > : " / \ | ? *`, names ending with a dot or space, empty names, and reserved Windows names `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9`.
- Conflict checks are case-insensitive (like Windows and default macOS volumes) and normalize Unicode (NFC/NFD), so Chinese or accented names stored in decomposed form on macOS are still matched correctly. They include several files getting the same name and clashes with files or sub-folders in the same folder that are not being renamed. By default, any conflict or invalid name **blocks** the rename.
- Tick "Auto-add _1, _2 on conflicts" to turn duplicates into `name_1.ext`, `name_2.ext` instead.
- A confirmation dialog shows how many files will be renamed.
- Renaming happens in two phases (first to temporary names, then to final names), so swaps such as `1.jpg` ↔ `2.jpg` never overwrite each other or fail.
- After each run, an undo log `.batch_rename_undo.json` is saved in the folder and keeps several runs. "Undo last" steps back one run at a time; if an original name is now taken by another file, undo refuses instead of overwriting. You can delete the log file when you no longer need it.

## Command line

    python -m renamer --folder "D:\photos" --prefix Trip --group-by-stem --dry-run
    python -m renamer --folder "D:\photos" --prefix Trip --group-by-stem -y
    python -m renamer --folder "D:\docs" --mode replace --find old --replace new --ignore-case --dry-run
    python -m renamer --folder "D:\docs" --mode affix --add-prefix 2026_ --ext ".pdf, .docx" -y
    python -m renamer --folder "D:\videos" --mode template --template "{date}_{n:03}" --spaces underscore -y
    python -m renamer --folder "D:\photos" --undo
    python -m renamer --help

`--dry-run` only previews; `-y` skips the confirmation; `--save-preset file.json` and `--preset file.json` save and load presets; `--history` lists undo records; `--gui` opens the window.

## Design inspiration

This tool looked at popular open-source batch renamers on GitHub and combined their most practical strengths into one simple Windows / macOS multi-format tool:

- [ayoisaiah/f2](https://github.com/ayoisaiah/f2): strict conflict checks before running, automatic conflict resolution, and undo. This tool follows with preview checks, blocking on conflicts by default, optional `_1`, `_2` suffixes, and an undo log.
- PowerRename in [microsoft/PowerToys](https://github.com/microsoft/PowerToys): find & replace, regex, preview and case conversion on Windows; this tool borrows the preview and case cleanup ideas.
- [shenwei356/brename](https://github.com/shenwei356/brename): handles case-insensitive Windows file systems, supports undoing the last operation, and has counter numbering.
- [ismaelgv/rnr](https://github.com/ismaelgv/rnr): regex replacement and undo from a dump file.
- [cyhuajuan/FreeReNamer](https://github.com/cyhuajuan/FreeReNamer) and [ilgnefz/once_power](https://github.com/ilgnefz/once_power): Chinese-friendly interfaces where common renames need no regex.

On top of these, this tool adds "same name, different formats share one number" for multi-format folders, while keeping the interface simple, free of third-party dependencies, and usable on both Windows and macOS.

## Verification status (honest note)

- The core rename logic was tested with `pytest` on Linux and all tests passed, covering mixed formats, extension filter, natural sort, sequence, shared numbering, find & replace (plain and regex), prefix/suffix, template tokens, case and space cleanup, illegal Windows characters and reserved names, case-insensitive conflict checks, auto-suffix, swap renames, multi-step undo, skipping the undo log, and the CLI.
- The GUI was opened and operated in a virtual display on Linux (preview, rename, language switch, undo), and the macOS launcher was only checked on Linux (syntax, and the hint shown when Tkinter is missing); **neither has been tested on a real Windows or a real macOS machine yet**.
- To run the tests: `python -m pytest` (pytest must be installed separately; the tool itself does not need it).

## License

MIT License, see [LICENSE](LICENSE).
