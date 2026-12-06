<div align="center">

# Phetarc-Cobra

### A Windows-PowerShell-style terminal you can talk to. Now with **Ghost**.

![License: GPL v3 or later](https://img.shields.io/badge/license-GPL--3.0--or--later-blue)
![Python 3](https://img.shields.io/badge/python-3-yellow)
![Version 0.0.2](https://img.shields.io/badge/version-0.0.2-brightgreen)

</div>

Phetarc is a terminal that looks and behaves like Windows PowerShell, with a read-only assistant built in (`cobra ...`). Pure Python standard library, GPL-3.0-or-later, by **DreeMux** (2026).

## What's new in 0.0.2: Ghost, HEN check, button check, HFW -> patch -> CFW stages

Ghost is a second mode of the same shell that helps you check a PS3 and a USB update **before** anything is installed. Everything from v0.0.1 still works. It includes a `PS3HEN.BIN` check by MD5 (picks the PS3HEN build for the console firmware) and a NOR/NAND button check after the redirect.

| You type | Mode | Result |
|---|---|---|
| `Cobra switch to Ghost` | Cobra | self-check, then `switching please wait...` / `now you are on ghost. have fun!` |
| `Ghost switch to Cobra` or `exit ghost` | Ghost | `switching back to Cobra... now you are on Cobra.` |

In Cobra mode, `ghost ...` commands do not exist (normal "not recognized" error). Matching is case-insensitive.

### Mode switch animation

On a real terminal, `Cobra switch to Ghost` plays a white firmware-flash log (with the real Ghost self-check mixed in), then the globe again in matte red (#B3261E) with **G.H.O.S.T.** under it. `Ghost switch to Cobra` / `exit ghost` plays the white log, then the blue globe with P.H.E.T.A.R.C., then the normal start-up header and greeting (no launcher). If a self-check fails, Ghost is still enabled and says `Ghost has been enabled but it has an error on: ...`. On a pipe (tests) only the plain text lines are printed.

### HFW -> patch -> CFW stages

One command per stage; each stage checks before anything is installed, and Ghost never installs, flashes or presses a button for you.

| Stage | Command | What it does |
|---|---|---|
| 1 | `ghost check -usb0 hfw` | Read-only. Checks `/PS3/UPDATE/PS3UPDAT.PUP`: SCEUF header, firmware read from the PUP's `version.txt` (must be **4.90, 4.91 or 4.93**) and hashes. VALID only if the file is a known HFW entry, or both SHA-256 and MD5 you typed match. |
| 1 | `ghost inject hfw` | Runs that check on the USB, then prints the install steps (Settings > System Update > Update via Storage Media). |
| 2 | `ghost inject patch` | After the HFW is installed: temporary server, PS3 report, and a STOP if the PS3 does not report an HFW firmware; then the redirect to the patch page you host (CFW only, same NOR/NAND button check as before). |
| 3 | `ghost check -usb0 cfw` | Read-only. Same check as `ghost control -usb` for the CFW PUP (hashes, model, possible or not). |
| 3 | `ghost inject cfw` | Runs that check, then prints the CFW install steps. |

`ghost ps3-exploit tutorial cfw` or `hfw` prints only the steps to do on the PS3 to install that firmware (nothing is checked or written). `-usb0` is the first removable drive, `-usb1` the second. `ghost inject trigger` is unchanged (the all-in-one v0.0.4 flow). `ghost check -usb` is still the alias of `ghost control -usb`. Add your own verified HFW builds to `known_mods.json` with `"type": "HFW"`.

### Ghost commands

| Command | What it does |
|---|---|
| `ghost get -ip PS3` | Finds your PC's IP and /24, runs a threaded ping sweep, reads `arp -a`, keeps only Sony MAC prefixes (OUI) and prints IP + MAC. A Sony OUI is a hint, not proof that it is a PS3. |
| `ghost get -AFW PS3` | GET-only check of `http://<ps3>/cpursx.ps3`. If port 80 is closed (OFW), a temporary server on 8080 reads the PS3 browser's `User-Agent` (firmware, WebKit). Then reports CECH model, NOR/NAND, CFW/HEN. |
| `ghost control -usb` (alias `ghost check -usb`) | **Strictly read-only** check of `/PS3/UPDATE/PS3UPDAT.PUP` on the USB. Reports only. Add `-hen` for the HEN path (no PUP): checks `PS3HEN.BIN` if it is on the USB and recommends the build for your firmware. |
| `ghost inject trigger` | Guided flow, one step at a time (below). |
| `ghost check` | Ghost self-check (16 checks, simulation only). |
| `ghost help` | Lists the commands. |

The console model cannot be read from the network: Ghost asks for the code on the console's label (e.g. `CECHA01`, `CECH-2504A`). Anything unknown is shown as `unknown`.

### CECH compatibility (`check_cech_compatibility(model_code, factory_minver=None)`)

| Model | Flash | Result |
|---|---|---|
| Fat CECHA-CECHG | NAND | Full CFW |
| Fat CECHH-CECHQ | NOR | Full CFW |
| Slim CECH-20xx / 21xx | NOR | Full CFW |
| Slim CECH-25xx | NOR | Full CFW only if factory `minver <= 3.56`; otherwise `minver check` (unknown) or HEN only |
| Slim CECH-30xx, Super Slim 40xx / 42xx / 43xx (`metldr2`) | not in table | HEN only |

### `verify_usb_pup` (shared by `control -usb` and `inject trigger`)

1. Finds `/PS3/UPDATE/PS3UPDAT.PUP` (you place it; Ghost never creates, patches or modifies a PUP).
2. Checks the `SCEUF` header at 0x00 and a plausible size (file >= header length + data length, per the public PUP header layout).
3. Computes SHA-256 and MD5 in chunks and prints both.
4. Compares with the expected values you type, or with the `known_mods.json` entry you name: `MATCH` / `MISMATCH`. Any mismatch = `USB UPDATE: NOT VALID`.
5. Looks up **both** hashes in `known_mods.json`. Same entry: `Detected: ... (identified by hash)`. No entry: `Detected: UNKNOWN`, your claim is "not verified" and you must answer `Are you sure? [y/n]`. Hashes pointing to different entries: NOT VALID.
6. Compatibility with the console model: `POSSIBLE` / `NOT POSSIBLE` with the reason.
7. Recommendation (deterministic): the `preferred` entry, else the highest version, else all candidates listed and none recommended. If CFW is not possible: `CFW not compatible with this console. Recommended: HEN <name>`.
8. Final line: `USB UPDATE: VALID` or `NOT VALID` plus the failed checks.

HEN has no PUP: steps 1-5 and 8 are skipped. Instead Ghost asks for the console firmware (or uses the one from `-AFW`), looks for `PS3HEN.BIN` on the USB (3 levels deep), prints its SHA-256 and MD5 and looks the **MD5** up among the HEN entries. A match is shown as `identified by MD5 only` (MD5 finds a damaged or wrong file, it cannot prove authenticity). A build made for another firmware than the console's is `NOT VALID`; an unknown file needs `Are you sure? [y/n]`. This MD5-only rule applies to `PS3HEN.BIN` only: a PUP is still identified only when both hashes are filled. Recommendation for HEN: the `preferred` entry, else the CEX build for the console firmware, else the only HEN entry, else none.

### `known_mods.json`

Lives next to `pwsh.py`. If missing, Ghost offers to create it (`[y/n]` then `Are you sure? [y/n]`); without it a built-in seed is used and nothing is written. The seed holds the names **Evilnat, Rebug, Habib, Ferrox** (CFW) with empty `version`, `firmware`, `sha256`, `md5`, and the **16 PS3HEN 3.6.0** builds (HEN) copied from the project's release page: firmware 4.80-4.93 (CEX) and 4.82 / 4.84 (DEX), each with the MD5 of its `PS3HEN.BIN`, empty `sha256`, `verified: false`. A `known_mods.json` you already have is never overwritten; delete it (or merge by hand) to get the new seed.

Fields: `name`, `version`, `firmware` (e.g. `4.82`, used for HEN builds), `type` (`CFW`/`HEN`), `build` (`CEX`/`DEX`/`PEX`/``), `sha256`, `md5`, `supported_groups`, `preferred`, `verified`. You fill versions and hashes from the **official release pages**. Ghost never identifies a file against an entry whose `sha256` or `md5` is empty. `supported_groups` empty = no restriction; otherwise one or more of `FAT_NAND`, `FAT_NOR`, `SLIM_20_21`, `SLIM_25`, `SLIM_30`, `SUPER_SLIM`.

### `ghost inject trigger`

- **A. USB:** detect removable drives (Windows `GetDriveTypeW == 2`; Linux `/media`, `/run/media`), create `/PS3/UPDATE/` if missing, write `ghost.html` (meta refresh + `window.location.replace` to `http://<PC_IP>:8080`). Every write asks `[y/n]` then `Are you sure? [y/n]`; nothing is overwritten silently.
- **B.** `verify_usb_pup`; NOT VALID stops, VALID asks `Continue? [y/n]`.
- **C.** Temporary server on port 8080 (`/`, `/status`, `/ready`), only the PS3 IP is served, always closed at the end (also on Ctrl+C or errors). `/` shows `Hi! Automatic mod compilation made by DreeMux - Made for gamers.`
- **D.** When the PS3 connects: `process completed` and the full report (IP, MAC, firmware, WebKit, CECH model, NOR/NAND, CFW/HEN/minver) in plain language. The log stays on this PC (`phetarc_update/ghost.log`).
- **E.** `Continue? [y/n]` then `Are you sure? [y/n]`. Anything but `y` cancels safely and closes the server.
- **F.** After both `y`, no further question: redirect to `FLASHER_REDIRECT_URL` (constant at the top of `src/20_ghost.py`, **empty by default**). Empty: `redirect not configured`. It must be `http://<PC_IP>[:port]/path` (no localhost, no https, not port 8080).

### PS3Xploit contract (documented, not implemented)

Ghost never copies or modifies PS3Xploit code. The Flash Writer page is hosted by **you**, locally. Contract: after the two `y`, Ghost tells you which button is right for the model (NOR or NAND) and **you** press it on the page. Then (v0.0.4) Ghost asks which button you pressed and compares it with the model: a match is confirmed, a mismatch prints a red `STOP`. Ghost cannot see the page, so this relies on your answer. Ghost never presses NOR, NAND or **Patch**, and never simulates them: they start a flash write and stay your decision. A mandatory warning is shown: **back up the original flash; a wrong NOR/NAND choice or wrong firmware can brick the console.** If the PS3 reboots after the patch, Ghost continues only because the PUP was already verified in step B.

### Safety

Read-only by default. No exploit code, no payloads, no Sony proprietary files, no hardcoded download links. Standard library only. Ghost passes the same 9-gate code scan as the rest of Phetarc; each risky action is a small, named, allow-listed function.

### Try it without a PS3: `--simulate`

```text
python pwsh.py --simulate
```

No network scan, no real USB: Ghost uses a temporary fake drive with a header-only fixture file and made-up addresses (`192.0.2.x`), all labelled as simulated.

```text
python test_ghost_v002.py      # 77 unit tests, all in simulation
```

## Quick start

1. Extract the ZIP, double-click **`start.bat`**, choose **Proceed to Cobra** (or **Proceed on Ghost** to open straight in Ghost) (Windows), or `cd "All Process"` and run `python pwsh.py` (Windows or Linux; add `--ghost` to open straight in Ghost).
2. Type `help`, talk to it, or `Cobra switch to Ghost`.

Requires Python 3. Optional: `psutil`, `pyttsx3`, `Pillow`, Claude Code.

## Phetarc-Cobra in short (from v0.0.1)

- PowerShell-style cmdlets and errors; plain-language requests (`find my games`, `scan this PC for corrupt files`).
- File tools: `denux.hunter`, `extract.port`, `interact.port`, `extract.key`, `pluton.key`, `undersopic.key`.
- `implement cobra`: self-update behind 9 safety gates, backup and rollback. `security` shows an integrity report.
- `maintenance`: health check and 203 self-tests. `cobra hack yourself`: self-fuzzing.
- Online features only when asked (Chrome mode, Wikipedia, news, voice, Claude Code bridge). Screen Watch (Windows only).

## What it can write or run

Read-only except: `implement cobra` (updates `pwsh.py`, with backup), `cobra open` / `launch` (start a program you name), `extract.key` (a new report in Downloads), logs and settings in `phetarc_update/`, the Screen Watch launcher, and, in Ghost, **only after two confirmations**: `known_mods.json`, `/PS3/UPDATE/` and `ghost.html` on your USB.

## Layout

```text
start.bat           start menu (Windows): Install Guard, Delete Guard, Proceed to Cobra, Proceed on Ghost, Exit
Read Me.txt         short manual
All Process/
  pwsh.py           the program that runs (built from src/)
  src/              24 modules (Ghost: src/20_ghost.py)
  build.py          rebuilds pwsh.py from src/
  launcher.py       the start menu
  test_ghost_v002.py
LICENSE  NOTICE.txt  SECURITY.md
```

## Disclaimer

No warranty. CFW and HEN are third-party software, not part of this project; they may be restricted where you live and using them is your responsibility. Flashing can permanently damage a console. PlayStation and PS3 are trademarks of Sony Interactive Entertainment; this project is not affiliated with or endorsed by Sony, Microsoft, Anthropic or any CFW/HEN project. See `NOTICE.txt`.

## License

Copyright (C) 2026 DreeMux. GNU General Public License v3.0 or later, see [`LICENSE`](LICENSE). Bugs: open an issue or write to DreeMux.dev@gmail.com (version, what you typed, what happened).
