# JFS Studio

An archive browser and script editor for the `.jfs` files used by **Juiced 2**.

## Features

- Opens `.jfs` archives, or a folder of already extracted files
- Shows real file names using a built-in list of 14,750 names
- Decompiles binary scripts to editable text and compiles them again on save
- Edits plain text and UTF-16 text files, and shows other files as a read-only hex view
- Syntax highlighting, line numbers and tabs
- Find, replace all, and search across every file
- Filters the file list by name (and by content preview for unknown files)

## Requirements

- Windows
- Python 3 (3.13 is suggested; newer releases such as 3.15 may have problems)
- PyQt6 6.8.1

```
python -m pip install PyQt6==6.8.1 PyQt6-Qt6==6.8.2
```

## Running

```
python src\main.py
```

## Building the .exe

Double-click `build.bat`. It needs an internet connection, creates its own build
environment in `.buildenv`, and writes the program to `dist\JFS Studio.exe`.
Build output is saved to `build_log.txt`.

## Using it

1. **File > Open Archive** and choose a `.jfs` file. Its index file (`.jfshdr`) must be in the same folder.
2. Double-click a file in the list to open it.
3. Edit, then press `Ctrl+S` to save.

| Action | Shortcut |
|---|---|
| Open Archive | `Ctrl+O` |
| Open Folder | `Ctrl+Shift+O` |
| Save | `Ctrl+S` |
| Export File (saved version) | `Ctrl+E` |
| Find Next | `F3` |
| Replace All (in the current file, ignores case) | `Ctrl+H` |
| Search All Files | `Ctrl+Shift+F` |
| Go to Line | `Ctrl+G` |

Type the text to find in the toolbar box before using Find, Replace All or Search All Files.
Search All Files skips binary files and files over 2 MB, and stops at about 2,000 matches.

## Backups

The first time a file is overwritten, the original is kept beside it with `.bak`
added to its name. For archives, both the `.jfs` and `.jfshdr` are backed up.
Later saves do not replace these backups. To restore, delete the edited files and
remove `.bak` from the backups. Restore both archive files together.

## File names

Archives store a hash of each file name rather than the name itself. Entries
that match no known name appear under `__Unknown`.

To add names, use **File > Load Name List**, or put a `FileNames.list` (one path
per line) beside the archive or in a `Projects` folder next to it.

## Editing scripts

- Values are separated by spaces. Put text containing spaces in double quotes.
- Whole numbers are saved as integers and decimals as floats, so keep the `.0` on float values.
- A value such as `f:3F800000` is a float written as raw hex.

## Project layout

```
build.bat             builds the .exe
game.ico              program icon
src/main.py           entry point
src/jfs_studio/
    app.py            start-up and colours
    window.py         main window and menu actions
    editor.py         text editor and highlighting
    tree.py           file list
    sources.py        archive and folder reading and saving
    formats.py        script decompiler/compiler and type detection
    names.py          file name hashing
    name_data.py      built-in name list
    icon.py           built-in window icon
```
