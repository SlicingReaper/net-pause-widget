# ⏸️ NET//PAUSE — one-click pause for background transfers

**▶ [Play / try it live in your browser](https://slicingreaper.github.io/widgets/?w=netpause)**: the real widget code, no install.

![macOS](https://img.shields.io/badge/macOS-Übersicht-3ef0ff?style=flat-square&logo=apple&logoColor=white&labelColor=040914) ![Vibecoded](https://img.shields.io/badge/vibecoded-with%20Claude-ff5ad9?style=flat-square&labelColor=040914)

Your Mac is downloading videos, syncing a backup and running an upload bot, and your game sits at 1,000 ms ping. **One click freezes all of it. One click brings it back**, mid-transfer, with nothing lost.

| File | What |
|:--|:--|
| `netpause.jsx` | The widget (230 × 82; refreshes every 2 s) |
| `netpause.py` | Backend: pause, resume, status. Python stdlib only |

## Use it

One button.

- **❚❚ PAUSE INTERNET** before you game or stream. The widget turns amber, the button blinks, and the corner says how long it has been paused.
- **▶ RESUME** when you're done. Everything carries on where it stopped.

## What a pause does

Nothing is killed, so nothing has to start over.

1. **Freezes** every process whose command line matches one of your patterns, plus all its children, with `SIGSTOP`. A frozen process sends nothing. `SIGCONT` on resume lets it carry on exactly where it stopped. If a server dropped the connection in the meantime, tools like `yt-dlp` and `rclone` retry by themselves and keep their partial files.
2. **Holds launchd agents** you list: an idle agent is booted out so its timer can't start a new run during the pause. A running one is frozen instead (launchd never starts a second copy of a running job). Resume bootstraps them again from `~/Library/LaunchAgents/<label>.plist`.
3. **Writes a flag file.** Your own scripts can check it and skip network work while it exists, which also covers anything that starts from somewhere the widget can't see:

```python
from pathlib import Path
if Path("~/Library/Application Support/STUDYTERM/netpause/PAUSED").expanduser().exists():
    raise SystemExit("network paused, skipping")
```
```bash
[ -f "$HOME/Library/Application Support/STUDYTERM/netpause/PAUSED" ] && exit 0
```

## Config

`~/Library/Application Support/STUDYTERM/netpause/config.json` is created on first run:

```json
{
  "flag": "~/Library/Application Support/STUDYTERM/netpause/PAUSED",
  "processes": ["(^|/)yt-dlp( |$)", "(^|/)youtube-dl( |$)", "(^|/)gallery-dl( |$)", "(^|/)aria2c( |$)", "(^|/)rclone( |$)"],
  "launchd": [],
  "auto_resume_hours": 0
}
```

- `processes`: regular expressions matched against each process's full command line (`ps -o args`). Examples: `"/my-bot/upload\\.py"`, `"user-data-dir=[^ ]*my-bot-profile"` for a Playwright/Chrome profile that only a bot uses. Be specific: a pattern that matches your game launcher or your main browser freezes it too.
- `launchd`: labels of your own LaunchAgents, e.g. `"com.example.nightly-upload"`.
- `flag`: move it somewhere your scripts (or a synced folder) already look.
- `auto_resume_hours`: `0` = stay paused until you click. `4` = resume by itself after 4 hours, so a forgotten pause can't stall your jobs forever.

From a terminal: `python3 ~/Library/"Application Support"/STUDYTERM/netpause/bin/netpause.py pause` (or `resume`, `toggle`, `status`).

## 🚀 Install

1. Download this repo (green **Code** button → *Download ZIP*) and double-click **`install.command`**. The first time, macOS may block it: right-click → *Open*.
   It installs [Übersicht](https://tracesof.net/uebersicht/) if you don't have it, copies `netpause.jsx` into its widgets folder and `netpause.py` into `~/Library/Application Support/STUDYTERM/netpause/bin/`.
2. Edit the config with your own processes and agents. Click the widget to use it. If clicks fall through to the desktop: Übersicht menu-bar icon → this widget → turn on interaction.

- **Needs:** macOS 13+ · `python3` 3.8+ (run `xcode-select --install` if you don't have it)
- **Remove:** click RESUME first, then delete `netpause.jsx` from the widgets folder and the `netpause` folder.
- **Limits:** it only pauses processes running as your user. Apps that do their own syncing in the background (iCloud, Dropbox, system updates) aren't touched unless you add a pattern for them. A frozen app with a window shows the spinning cursor until you resume.

## 🎨 Look and position

Out of the box it sits in its default spot in the cyan terminal theme. Install [**WIDGET//CTL**](https://github.com/SlicingReaper/widgetctl) to drag it anywhere on a grid and pick from 16 colour schemes × 8 styles, and to get `⌃⌥⌘W`, which hides all widgets at once.

## 🧩 Part of a collection

One of the retro-terminal desktop widgets in [**vibecoded**](https://github.com/SlicingReaper/vibecoded). They share one look, one theme engine and one show/hide hotkey. Each works on its own; together they make a desktop dashboard.
