<div align="center">

# Phetarc-Cobra

### A Windows-PowerShell-style terminal you can talk to. Now with **Ghost**.

Find your games, hunt corrupted files, inspect any file and update itself safely, all from a console that looks like the one you already know. Read-only by default. Pure Python.

![License: GPL v3 or later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)
![Python 3](https://img.shields.io/badge/python-3-yellow)
![Platform: Windows and Linux](https://img.shields.io/badge/platform-Windows%20%7C%20Linux-lightgrey)
![Version 0.0.2](https://img.shields.io/badge/version-0.0.2-brightgreen)

</div>

---

> **New in v0.0.2:** **Ghost**, a second mode of the same shell that checks a PS3 and a USB update **before** anything is installed. Everything from v0.0.1 still works. [See what changed](#whats-new-in-v002).

---

## What is it?
![Phetarc splash](Docs/splash.png)
**Phetarc** is a terminal that behaves like Windows PowerShell (same colours, same cmdlets, same error messages) with an assistant built in. You can type `dir` and `cd` as usual, or just say what you need:

> *"find my games"* · *"scan this PC for corrupt files"* · *"what's in this folder?"* · *"open data.win"*

It was written by **DreeMux** as a learning project and has grown over many versions from a 68 KB prototype into a modular program of about 12,900 lines. It started life as **Jarvis-PowerShell** (now **Phetarc-Cobra**; the word you type in commands is **`cobra`**).

## What's new in v0.0.2

v0.0.2 is the second release under the Phetarc-Cobra name. Compared with **v0.0.1**:

| Area | v0.0.1 | v0.0.2 |
|---|---|---|
| **Modes** | Cobra only | **Cobra + Ghost**: `Cobra switch to Ghost`, back with `Ghost switch to Cobra` or `exit ghost` |
| **Start menu** (`start.bat`) | *Proceed* (4 entries) | **Proceed to Cobra** and **Proceed on Ghost** (5 entries, keys 1-5). Also `python pwsh.py --ghost` |
| **Switch animation** | none | White firmware-flash log, then the globe: blue **P.H.E.T.A.R.C.** (Cobra) or matte red **G.H.O.S.T.** (Ghost) |
| **Ghost checks** | none | USB update (`PS3UPDAT.PUP`) check, `PS3HEN.BIN` MD5 check, NOR/NAND button check, CECH model compatibility |
| **Stages** | none | HFW -> patch -> CFW: `ghost inject hfw`, `ghost inject patch`, `ghost inject cfw` |
| **Help** | `help` | plus `ghost help`, with every command written exactly as you type it; unknown Ghost commands suggest the closest one (`Did you mean: ghost check -usb0 hfw`) |
| **Self-check** | n/a | A failing Ghost self-check no longer blocks Ghost: it is enabled and says `Ghost has been enabled but it has an error on: ...` |
| **Build** | `build.py` could start with a partial `src/` | `build.py` refuses an incomplete `src/` and lists the missing modules |
| **Modules** | 23 in `src/` | **24** (new: `src/20_ghost.py`) |
| **Tests** | 203 self-tests (`maintenance`) | the same 203, plus `test_ghost_v002.py` (105 unit tests, all in simulation) |
| **Docs** | README, NOTICE | README, `SECURITY.md` (new), `NOTICE.txt` (was `NOTICE`), `.gitignore` and `.gitattributes` |

Jarvis-era features (file tools, self-update, Screen Watch, Claude Code bridge) are unchanged.

## Why you might like it

- **It understands sentences.** Plain-language requests (English, plus some Italian phrases) are matched to real tools, with no cloud needed for the built-in features.
- **It reads, it doesn't touch.** By default nothing of yours is written, moved or deleted. The few exceptions are things you ask for explicitly ([see the list](#what-it-can-write-or-run)).
- **It updates itself carefully.** `implement cobra` runs **9 safety checks**, makes a backup and rolls back on failure.
- **It tests itself.** `maintenance` runs a health check and **203 self-tests** on every command.
- **Nothing to install.** Standard library only. Optional packages add extras.
- **It is open.** GPL-3.0-or-later, plain Python, readable in one evening.

## See it in action
![Phetarc start-up](Docs/startup.png)
![Maintenance report](Docs/maintenance.png)
Start-up and first reply, lightly shortened:

```text
COBRA: PHETARC online. Good evening, sir.
COBRA: Hunter, game locator, file inspector and resource monitor are standing by.
        Everything I do is read-only, except what you ask for: updating myself,
        starting a game or a program, or saving a report.
[+] SECURITY  scan 0 violation(s)  |  100 protected  |  9 patch gates armed  |  0 backup(s)
COBRA: Type "help" for commands, or just tell me what you need.

PS C:\Users\you> find my games
COBRA: As you wish, sir. Checking Steam, Epic, GOG, itch.io and your Downloads for data.win.
```

---

## Features

### PowerShell-style shell
- Familiar cmdlets with their aliases: `Get-ChildItem` (`dir`, `ls`), `Set-Location` (`cd`), `Get-Content` (`cat`), `Get-Help`, `Get-Command`, `Write-Output` and more.
- Errors are printed in the original PowerShell format, in red.

### Plain-language assistant
- Type a sentence, or start it with `cobra`.
- Finds the `data.win` of your games in Steam, Epic, GOG, itch.io and Downloads, and starts a game with `cobra open <game>`.
- A small built-in knowledge base: maths, units, dates, a security glossary and how-tos.

### File tools ("port tools")

| Command | What it does |
|---|---|
| `denux.hunter` | Hunts for corrupted files: the whole PC, a folder, or one selected file |
| `extract.port` | Shows everything about one file: metadata, type, checksums |
| `interact.port` | Shows what is inside a file and what you can do with it |
| `extract.key` | Saves a text report about the selected file (the file itself is never changed) |
| `pluton.key` | Files, memory and battery used around the selected file |
| `undersopic.key` | Finds the direct `data.win` of downloaded GameMaker games |

### Ghost mode (new in v0.0.2)

Ghost helps you check a PS3 and a USB update **before** anything is installed. It checks and reports; any change to a console is made by you, at your own risk.

![Ghost switch animation](Docs/ghost-switch.png)
![Ghost start-up](Docs/ghost-startup.png)

| You type | Mode | Result |
|---|---|---|
| `Cobra switch to Ghost` | Cobra | self-check, then `now you are on ghost. have fun!` |
| `Ghost switch to Cobra` or `exit ghost` | Ghost | `now you are on Cobra.` |

In Cobra mode, `ghost ...` commands do not exist (normal "not recognized" error). Matching is case-insensitive.

| Command | What it does |
|---|---|
| `ghost check -usb0 hfw` | Read-only. Checks `/PS3/UPDATE/PS3UPDAT.PUP`: SCEUF header, firmware read from the PUP (**4.90, 4.91 or 4.93**) and hashes |
| `ghost inject hfw` | Runs that check on the USB, then prints the install steps |
| `ghost inject patch` | After the HFW is installed: temporary server, PS3 report, STOP if the PS3 does not report an HFW firmware, then the redirect to the patch page you host (CFW only, with the NOR/NAND button check) |
| `ghost check -usb0 cfw` | Read-only check of the CFW PUP: hashes, model, possible or not |
| `ghost inject cfw` | Runs that check, then prints the CFW install steps |
| `ghost control -usb` (alias `ghost check -usb`) | Strictly read-only PUP check. Add `-hen` to check `PS3HEN.BIN` by MD5 and get the build for your firmware |
| `ghost get -ip PS3` | Finds your PS3 on the local network (Sony MAC prefixes) |
| `ghost get -AFW PS3` | Reads the PS3's firmware, CECH model, NOR/NAND and CFW/HEN state |
| `ghost inject trigger` | Guided all-in-one flow, one step at a time |
| `ghost ps3-exploit tutorial cfw` / `hfw` | Prints only the steps to do on the PS3 (nothing is checked or written) |
| `ghost check` | Ghost self-check (simulation only) |
| `ghost help` | Lists every command |

`-usb0` is the first removable drive, `-usb1` the second. Ghost never installs, flashes or presses a button for you, never creates or modifies a PUP, and contains no exploit code, payloads or Sony proprietary files. Anything it writes (`known_mods.json`, `/PS3/UPDATE/`, `ghost.html` on your USB) needs two confirmations. **Back up the original flash first: a wrong NOR/NAND choice or wrong firmware can brick the console.** Full details are in `Read Me.txt`.

No PS3? Try it in simulation: `python pwsh.py --simulate` (no network scan, no real USB), and run the tests with `python test_ghost_v002.py`.

### Safe self-update
- `implement cobra` checks: valid source, checksum, syntax, data block, security scan, updater intact, commands kept, start test, start speed. A backup is made first.
- Downloads need `https` and a SHA-256 hash.
- `security` shows an integrity report of the program.

### Self-testing & red-team fuzzing
![Red-team self-attack](Docs/red-team.png)
- `maintenance` runs a full health check and 203 automated self-tests across every command.
- `cobra hack yourself` throws over 1,200 hostile payloads at Phetarc's own command parser and handlers to catch crashes, edge cases, and injection flaws before anything else can.

### Online features (only when you ask)
- **Chrome mode** opens plain `https` pages (e-mail, Canva, YouTube search...). It never types, clicks or reads pages.
- `cobra search <topic>` also asks Wikipedia, and `cobra news` reads RSS feeds.
- **Voice** (optional, `voice on`, needs `pyttsx3`) is silent until you ask.

### Screen Watch (Windows only)
- Notices when someone may be watching your screen: Remote Desktop, VNC, TeamViewer, Zoom screen sharing, Chrome Remote Desktop, Quick Assist...
- Pauses Phetarc and opens a warning window. An optional **guard** runs at Windows start-up, even when Phetarc is closed.
- The **shield** reacts to a viewer by acting on Firefox. **By default it ends Firefox immediately, without asking you to save.** Change that with `watch shield hide`, `minimize`, `close` or `off`.

### Claude Code bridge
- A request Phetarc cannot answer locally is handed to the installed [Claude Code](https://claude.com/claude-code) CLI with all tools disabled (a text answer only).
- It needs Claude Code installed and logged in with **your own account**. The text of the request is sent to Anthropic's servers.
- It is **on by default**. Turn it off with `claude off`.

---

## Requirements

- **Python 3** (developed and tested with Python 3.13).
- **Windows** for the full experience. The core shell, the file tools and Ghost's simulation also run on Linux; Screen Watch and the guard are Windows only.
- Optional: `psutil` (live memory and CPU of a running game), `pyttsx3` (voice), `Pillow` (news photos), Claude Code (the bridge).

## Quick start
![Start menu](Docs/start-menu.png)
1. Click **Code ▸ Download ZIP** (or `git clone` this repository) and extract it.
2. Double-click **`start.bat`** and choose **Proceed to Cobra**, or **Proceed on Ghost** to open straight in Ghost. The menu also offers *Install Guard* and *Delete Guard* for Screen Watch.
3. Type `help`, or just talk to it. Type `Cobra switch to Ghost` to change mode.

Prefer the command line? `cd "All Process"` and run `python pwsh.py` (add `--ghost` to open straight in Ghost).

> **Windows SmartScreen says "unknown publisher"?** That is the standard warning for any downloaded file. Read the code first (it is plain Python), then right-click the ZIP ▸ **Properties** ▸ tick **Unblock** before extracting.

> **Updating from v0.0.1?** Download the new ZIP and replace the **whole** `All Process` folder.

## Repository layout

```text
start.bat           double-click to start (the start menu)
Read Me.txt         the program's own manual (in English)
All Process/
  pwsh.py           the program that actually runs
  src/              the same code split into 24 modules (edit here; Ghost is src/20_ghost.py)
  build.py          rebuilds pwsh.py from src/ and refuses to run on a syntax error or an incomplete src/
  launcher.py       the start menu
  test_ghost_v002.py  Ghost unit tests (simulation only)
LICENSE             GNU General Public License v3 (full text)
NOTICE.txt          copyright, trademarks and license summary
SECURITY.md         how to report a security problem
```

Edit the modules in `src/`, then start Phetarc again: `build.py` rebuilds `pwsh.py` for you. `python build.py --check` tells you whether `src/` and `pwsh.py` match.

## Versions

**v0.0.2** adds Ghost. **v0.0.1** was the first release under the new name (`Phetarc-Cobra v4.0.0 -> v0.0.1`), based on Jarvis-PowerShell 3.3.2. Older builds keep their original name and numbers: browse the [Releases](../../releases) and [tags](../../tags). Names like *stable*, *obsolete* or *unstable* are the author's own labels for each build.

| Version | Notes |
|---|---|
| **Phetarc-Cobra v0.0.2** | **Current.** Ghost mode, HFW -> patch -> CFW stages, HEN and button checks, new start menu entries, stricter build check. |
| **Phetarc-Cobra v0.0.1** | New name, commands use `cobra`, new data folder and variable names. 203 of 203 self-tests pass on Linux. |
| **Jarvis v3.3.0 to v3.3.2** | New start menu and `All Process/` folder layout; 3.3.2 fixed a security-scan report. |
| **Jarvis v3.2.0** | Claude Code bridge. |
| **Jarvis v3.1.0 to v3.1.3** | Screen Watch, the always-on guard and the Firefox shield. |
| **Jarvis v3.0.0** | First modular version: `src/` + `build.py`. |
| **Jarvis v0.1 to v2.5.4** | A single file, `pwsh.py`. |

Builds 3.2.1 to 3.2.4 were not kept.

## Coming from Jarvis-PowerShell

The old version cannot update itself to this one.

1. If the screen guard is on, run `watch guard off` in the **old** version first.
2. Download Phetarc-Cobra and install it from scratch.
3. Type `cobra` where you used to type `jarvis`.
4. Data now lives in `phetarc_update/`, and `JARVIS_*` environment variables are now `PHETARC_*`.

---

## What it can write or run

Phetarc is read-only except for these things:

- `implement cobra` replaces `pwsh.py` with an update, after the safety checks and with a backup.
- `cobra open <game>` and `launch <file>` start a program you name (no shell, no administrator rights).
- `extract.key` saves a **new** report file in your Downloads folder.
- It keeps a list of sentences it did not understand, plus logs and settings, in a `phetarc_update/` folder next to `pwsh.py`.
- Screen Watch can install one launcher file in your Windows Startup folder (`watch guard on`, or *Install Guard* in the menu) and remove it again (`watch guard off`, or *Delete Guard*).
- In Ghost, **only after two confirmations**: `known_mods.json` next to `pwsh.py`, and `/PS3/UPDATE/` and `ghost.html` on your USB drive.
- With the Claude Code bridge on, requests Phetarc cannot answer leave your PC (see above).

## Disclaimer

This software comes with **absolutely no warranty** (see the license). Screen Watch can close programs without asking you to save, so try `watch shield hide` first. Flashing a console can permanently damage it. CFW and HEN are third-party software, not part of this project; they may be restricted where you live and using them is your responsibility. Use it at your own risk and read the code before you run it.

## About

Phetarc is a learning project by **DreeMux**, written with the help of AI coding tools. Found a bug or have an idea? Please open an issue. If you like it, a ⭐ helps others find it.

It is not affiliated with or endorsed by Microsoft (Windows PowerShell), Anthropic (Claude Code), Sony Interactive Entertainment (PlayStation, PS3) or any game publisher or CFW/HEN project. Early versions imitate the Windows PowerShell start-up banner, for look and feel only. See `NOTICE.txt`.

## Found a bug?

Please open an [issue](../../issues), or write to
**DreeMux.dev@gmail.com**. Tell me which version you use, what you typed and what
happened. Thank you!

## License

Copyright (C) 2026 DreeMux

This program is free software: you can redistribute it and/or modify it under the terms of the **GNU General Public License** as published by the Free Software Foundation, either **version 3** of the License, or (at your option) any later version. See [`LICENSE`](LICENSE).
