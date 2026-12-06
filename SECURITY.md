# Security Policy

## Supported versions

Only the latest release of **Phetarc-Cobra** (currently **version 0.0.2**) receives fixes.
Older builds, including all Jarvis-PowerShell versions, are not supported.

## Reporting a vulnerability

Please do not open a public issue for a security problem.

Use GitHub's private reporting: open the **Security** tab of this repository and
choose **Report a vulnerability**. You can also write to **DreeMux.dev@gmail.com**.
Describe what you found, which version you used and, if you can, how to reproduce it.

This is a small hobby project, so replies may take a few days.

## Things worth knowing about this project

- Phetarc is read-only by default. Apart from its own logs, settings and the list of
  sentences it did not understand (in `phetarc_update/`), it writes, moves or starts
  things when you ask (updating itself, starting a game or a program, saving a report,
  installing the guard).
- **Ghost** (Cobra switch to Ghost, or *Proceed on Ghost* in the start menu) only reads and checks. Anything it writes
  (`known_mods.json`, `/PS3/UPDATE/`, `ghost.html` on your USB) needs two confirmations. Its temporary web server
  on port 8080 serves only the PS3 you chose, and only while a check is running.
- **Screen Watch** (Windows only) is on by default. It reads session, connection,
  process and window information. By default its shield ends Firefox at once,
  without asking you to save. Change it with `watch shield hide` or
  `watch shield off`.
- The **Claude Code bridge** is on by default: text Phetarc cannot answer
  locally is sent to Claude Code, and so leaves your computer. Turn it off with
  `claude off`.
- The self-update (`implement cobra`) runs 9 checks, makes a backup and rolls
  back on failure. The checks catch mistakes, not deliberately hostile code, so
  only install updates from sources you trust.
- Files in `phetarc_update/` can contain personal information. Do not attach them
  to a public issue or commit them.
