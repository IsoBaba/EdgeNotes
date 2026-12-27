<p align="center"><img src="docs/logo.png" width="112" alt="EdgeNotes logo"></p>

# EdgeNotes

**English** · [Türkçe](README.tr.md)

Colorful sticky notes that live at the edge of your screen. Move the mouse to the edge, and your notes slide out. The interface is available in English and Turkish.

![EdgeNotes](docs/screenshot-en.png)

## Features

- Notes stay as thin tabs at the right or left edge and slide out on hover
- Titles, eight colors, bold / italic / underline / strikethrough, font and size
- Reminders
- Drag tabs up or down to reorder them
- `Ctrl+Alt+N` opens a new note from anywhere
- Sync between computers through any cloud folder you already use
- Automatic updates, which can be turned off
- No account and no telemetry. Notes are plain JSON files in a folder you choose

## Install (Windows 10 / 11)

1. Install [Python 3.10 or newer](https://www.python.org/downloads/).
2. Download **Source code (zip)** from the [latest release](https://github.com/IsoBaba/EdgeNotes/releases/latest) and extract it to a permanent folder you can write to, for example `C:\EdgeNotes`. Avoid `Program Files`, because updates could not be written there.
3. Double-click `install.bat`. It installs the only dependency, PySide6, and starts EdgeNotes.
4. On first start, choose the language, the folder for your notes and whether you want a desktop shortcut.

EdgeNotes also has partial Linux support: `pip install -r requirements.txt`, then `python main.py`. The glass effect, the global shortcut and hiding behind windows work on Windows only.

## User guide

| To do this | Do this |
|---|---|
| Open a note | Move the mouse to the screen edge and click a tab |
| Create a note | Click **New note** at the edge, use the tray menu, or press `Ctrl+Alt+N` |
| Reorder notes | Hold a tab, drag it up or down, and release |
| Keep all tabs open | Click the pin on the **New note** tab |
| Move a note window | Drag it by its margins, title or empty area, or hold `Alt` and drag over text |
| Set a reminder | Click the bell in the note window |
| Format text | Click `Aa`, or use `Ctrl+B`, `Ctrl+I`, `Ctrl+U` |
| Change color | Click the color circle, or press `Ctrl+.` |
| Delete a note | Click the trash can, or press `Ctrl+Backspace` |
| Close a note | Press `Esc`. The note stays at the edge |

Everything is saved automatically. The tab strip hides while a window covers that edge or a full-screen app is running.

**Settings** are in the tray menu: language, start with Windows, glass effect, screen edge, shortcut, notes folder, updates and more.

### Sync between computers

Choose a notes folder inside Synology Drive, OneDrive, Google Drive, Dropbox or a similar service, and select the same folder on your other computers. Each note is a separate file. If the same note is edited in two places, the most recent change wins, so keep the computers' clocks correct.

Deleted notes are marked as deleted first, so that other computers see the deletion. Their files are removed after 30 days; you can change this in Settings.

### Updates

About three minutes after it starts, EdgeNotes asks GitHub for the latest [release](https://github.com/IsoBaba/EdgeNotes/releases). A new version is downloaded and tested in the background, then installed at the next start, or right away with **Restart and update** in the tray menu. If the new version cannot start, the previous one is restored. You can turn this off in Settings.

### Troubleshooting

Open **Settings → Open log file**. Settings and the log are in `%APPDATA%\EdgeNotes`.

To uninstall, turn off **Start with Windows**, quit from the tray menu, then delete the program folder, the shortcut and `%APPDATA%\EdgeNotes`. Your notes folder is not touched.

## License

[MIT](LICENSE)
