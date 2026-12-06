# ---------------- PARSER E LOOP ----------------
def tokenize(riga):
    token, cur, q, ha = [], "", None, False
    for ch in riga:
        if q:
            if ch == q:
                q = None
            else:
                cur += ch
        elif ch in "'\"":
            q, ha = ch, True
        elif ch.isspace():
            if cur or ha:
                token.append(cur)
            cur, ha = "", False
        else:
            cur += ch
    if cur or ha:
        token.append(cur)
    return token


def esegui(riga):
    CONTESTO["riga"] = riga
    token = tokenize(riga)
    if not token:
        return
    if pt_ghost_route(riga):                 # Cobra <-> Ghost state machine (Cobra never sees 'ghost' commands)
        return
    nome = token[0]
    fn = CMDLETS.get(nome.lower())
    if nome.lower() in ("help", "get-help", "man") and re.search(PT_NAMED_RE, riga, re.I):
        rest = [a for a in token[1:] if not re.fullmatch(PT_NAMED_RE, a, re.I)]
        if rest and not all(a.startswith("-") or a.lower() in CMDLETS for a in rest) and phetarc_interpret(riga):
            return                          # 'help me cobra': a request, not a help topic
    if fn is not None and nome.lower() not in PT_NOT_NAMED_CMDS and re.search(PT_NAMED_RE, riga, re.I):
        if phetarc_interpret(riga):          # 'cobra' somewhere in the line: Phetarc answers first
            return
    if fn is None:
        if phetarc_interpret(riga):
            return
        out(f"{nome} : The term '{nome}' is not recognized as the name of a cmdlet, "
            "function, script file, or operable program. Check the spelling of the "
            "name, or if a path was included, verify that the path is correct and "
            "try again.", RED)
        out("At line:1 char:1", RED)
        out(f"+ {riga.strip()}", RED)
        out(f"+ {'~' * len(riga.strip())}", RED)
        out(f"    + CategoryInfo          : ObjectNotFound: ({nome}:String) [], "
            "CommandNotFoundException", RED)
        out("    + FullyQualifiedErrorId : CommandNotFoundException", RED)
        out()
        close = difflib.get_close_matches(nome.lower(), list(CMDLETS), n=1, cutoff=0.6)
        if close:
            phetarc_say(f"Did you mean '{close[0]}', sir?")
            out()
        return
    try:
        fn(token[1:])
    except SystemExit:
        raise
    except KeyboardInterrupt:
        out()
    except Exception as e:  # un'estensione che si rompe non deve uccidere la shell
        out(f"{nome} : {e}", RED)
        out()


def carica_estensioni():
    cartella = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ext")
    if not os.path.isdir(cartella):
        return
    CONTESTO["ext"] = True   # commands registered from here on are listed as Extensions
    api = dict(cmdlet=cmdlet, out=out, error=error, parse=parse, CMDLETS=CMDLETS, CONTESTO=CONTESTO,
               TEXT=TEXT, YELLOW=YELLOW, RED=RED, GREEN=GREEN, CYAN=CYAN, GRAY=GRAY)
    for f in sorted(os.listdir(cartella)):
        if f.endswith(".py") and not f.startswith("_"):
            try:
                runpy.run_path(os.path.join(cartella, f), init_globals=api)
            except Exception as e:
                out(f"Errore caricando ext/{f}: {e}", RED)


def pt_hl(buf):
    """Colors of the line while you type: the command yellow, the word cobra cyan, quoted text blue, the rest normal."""
    def words(t, back):
        return re.sub(r"(?i)\b(?:cobra|phetarc)\b", lambda x: CYAN + x.group(0) + back, t)
    m = re.match(r"(\s*)(\S+)", buf)
    res, i, q, run = "", 0, None, ""
    if m:
        res, i = m.group(1) + YELLOW + words(m.group(2), YELLOW) + TEXT, m.end()
    while i < len(buf):
        c = buf[i]
        if q:
            res += c
            if c == q:
                res, q = res + TEXT, None
        elif c in "\"'":
            res, run, q = res + words(run, TEXT) + BLUE + c, "", c
        else:
            run += c
        i += 1
    return res + words(run, TEXT) + TEXT


PT_HIST = []


def pt_getkey():
    """One key: a character, or 'left' 'right' 'up' 'down' 'home' 'end' 'del' 'enter' 'bs' 'eof'."""
    if os.name == "nt":
        import msvcrt
        c = msvcrt.getwch()
        if c in ("\x00", "\xe0"):
            return {"K": "left", "M": "right", "H": "up", "P": "down", "G": "home", "O": "end", "S": "del"}.get(msvcrt.getwch(), "")
        if c == "\x03":
            raise KeyboardInterrupt
        return {"\r": "enter", "\n": "enter", "\x08": "bs", "\x1a": "eof", "\x01": "home", "\x05": "end"}.get(c, c)
    import select
    fd = sys.stdin.fileno()
    dec = codecs.getincrementaldecoder("utf-8")("replace")
    while True:
        b = os.read(fd, 1)
        if not b:
            return "eof"
        if b == b"\x1b":
            if not select.select([fd], [], [], 0.04)[0]:
                return ""
            if os.read(fd, 1) not in (b"[", b"O"):
                return ""
            seq = b""
            while True:
                x = os.read(fd, 1)
                seq += x
                if not x or 0x40 <= x[0] <= 0x7e:
                    break
            return {b"A": "up", b"B": "down", b"C": "right", b"D": "left", b"H": "home", b"F": "end",
                    b"3~": "del", b"1~": "home", b"7~": "home", b"4~": "end", b"8~": "end"}.get(seq, "")
        if b in (b"\r", b"\n"):
            return "enter"
        if b in (b"\x7f", b"\x08"):
            return "bs"
        if b == b"\x04":
            return "eof"
        if b == b"\x01":
            return "home"
        if b == b"\x05":
            return "end"
        c = dec.decode(b)
        if c:
            return c


def leggi_riga():
    """The prompt with live colors (needs a real terminal; otherwise plain input())."""
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        return input(prompt())
    base = pt_ghost_base()
    buf, pos, hist, draft = "", 0, len(PT_HIST), ""
    old = None
    if os.name != "nt":
        import termios
        import tty
        old = termios.tcgetattr(sys.stdin.fileno())
        tty.setcbreak(sys.stdin.fileno())

    def draw():
        col = len(base) + pos
        sys.stdout.write("\r" + TEXT + base + pt_hl(buf) + "\x1b[K\r" + (f"\x1b[{col}C" if col else ""))
        sys.stdout.flush()
    try:
        draw()
        while True:
            k = pt_getkey()
            if k == "enter":
                break
            if k == "eof":
                if not buf:
                    sys.stdout.write("\n")
                    raise EOFError
            elif k == "bs":
                if pos:
                    buf, pos = buf[:pos - 1] + buf[pos:], pos - 1
            elif k == "del":
                buf = buf[:pos] + buf[pos + 1:]
            elif k == "left":
                pos = max(0, pos - 1)
            elif k == "right":
                pos = min(len(buf), pos + 1)
            elif k == "home":
                pos = 0
            elif k == "end":
                pos = len(buf)
            elif k in ("up", "down"):
                if hist == len(PT_HIST):
                    draft = buf
                hist = max(0, hist - 1) if k == "up" else min(len(PT_HIST), hist + 1)
                buf = PT_HIST[hist] if hist < len(PT_HIST) else draft
                pos = len(buf)
            elif len(k) == 1 and k >= " ":
                buf, pos = buf[:pos] + k + buf[pos:], pos + 1
            draw()
    except KeyboardInterrupt:
        sys.stdout.write(TEXT + "\n")
        raise
    finally:
        if old is not None:
            import termios
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old)
    sys.stdout.write(TEXT + "\n")
    if buf.strip() and (not PT_HIST or PT_HIST[-1] != buf):
        PT_HIST.append(buf)
    return buf


def prompt():
    base = pt_ghost_base()
    giallo = f"\x01{YELLOW}\x02" if HAS_READLINE else YELLOW
    testo = f"\x01{TEXT}\x02" if HAS_READLINE else TEXT
    return testo + base + giallo


# ---------------- START-UP LOGO: the spinning globe with P.H.E.T.A.R.C. fixed underneath ----------------
# Same globe as 'cobra be online' (pt_globe_rows). It only plays on a real terminal, so the start test of an
# update (which reads the output through a pipe) sees nothing new and the start speed is not affected.
PT_MODE_COLOR = {"cyan": CYAN, "red": fg(179, 38, 30)}      # Cobra = blue/cyan, Ghost = matte red #B3261E
PT_WHITE = fg(255, 255, 255)


def pt_logo_bar(progress, cols, width=24, hue="cyan"):
    """The small loading bar under the title:  [██████░░░░░░░░░░░░░░░░░░]  42%   (progress 0..1)"""
    p = max(0.0, min(1.0, progress))
    full = int(round(width * p))
    cells = [("[", 0.5)] + [("\u2588", 0.95)] * full + [("\u2591", 0.3)] * (width - full) + [("]", 0.5)]
    cells += [(c, 0.75) for c in f" {int(round(p * 100)):3d}%"]
    pad = [(" ", 0.0)] * max(0, (cols - len(cells)) // 2)
    return pt_paint(pad + cells, hue)


def pt_logo_lines(R, cols, angle, scan=-1, progress=None, hue="cyan", title="P.H.E.T.A.R.C."):
    pad = [(" ", 0.0)] * max(0, (cols - (4 * R + 1)) // 2)
    lines = [pt_paint(pad + row, hue) for row in pt_globe_rows(R, angle, scan)]
    lines.append("")
    lines.append(pt_paint([(c, 0.95) for c in " " * max(0, (cols - len(title)) // 2) + title], hue))
    if progress is not None:                                    # start-up only: a loading bar under the title
        lines.append("")
        lines.append(pt_logo_bar(progress, cols, hue=hue))
    return lines


def pt_logo_show(hue="cyan", title="P.H.E.T.A.R.C.", maximize=True, scale=1.0):
    """Start-up: the window goes full screen, the globe spins in the middle of it, then shrinks and rises to the top
    while the window settles. Needs a real terminal (a pipe, e.g. the update start test, sees nothing of this)."""
    if not sys.stdout.isatty():
        return
    try:
        before = shutil.get_terminal_size((100, 30))
    except (OSError, ValueError):
        before = os.terminal_size((100, 30))
    if maximize and pt_launch_maximize_self():
        end = time.time() + 1.2                                 # wait until the console really has the new size
        while time.time() < end and shutil.get_terminal_size((100, 30)) == before:
            time.sleep(0.05)
    try:
        cols, rows = shutil.get_terminal_size((100, 30))
    except (OSError, ValueError):
        cols, rows = 100, 30
    Rs = 5 if rows >= 28 else 4 if rows >= 22 else 0
    if Rs == 0 or cols < 4 * Rs + 6:                            # a very small window: just the name
        out(title, PT_MODE_COLOR.get(hue, CYAN))
        out()
        return
    Rb = max(Rs, min((rows - 8) // 2, (cols - 6) // 4, 11))
    total = 2 * Rb + 1 + 2 + 2                                  # globe rows + blank + title + blank + loading bar
    pad0 = max(0, (rows - 1 - total) // 2)
    screen = pad0 + total
    state = {"first": True}

    def draw(R, pad, angle, scan=-1, progress=None):
        lines = [""] * pad + pt_logo_lines(R, cols, angle, scan, progress, hue, title)
        lines += [""] * (screen - len(lines))
        if not state["first"]:
            sys.stdout.write("\x1b[%dA" % screen)
        state["first"] = False
        sys.stdout.write("".join(l + "\x1b[K\n" for l in lines[:screen]))
        sys.stdout.flush()

    sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
    angle = 0.0
    try:
        try:
            spin = int(34 * scale)
            for i in range(spin):                               # 1) full screen, the globe spins in the middle
                draw(Rb, pad0, angle, scan=i % (2 * Rb + 1), progress=0.7 * (i + 1) / spin)
                angle += 0.07 + 0.2 * (1 - i / spin)
                time.sleep(0.05)
            steps = int(22 * scale)
            for i in range(1, steps + 1):                       # 2) it shrinks and rises to the top
                t = i / steps
                t = t * t * (3 - 2 * t)
                draw(round(Rb + (Rs - Rb) * t), round(pad0 * (1 - t)), angle, progress=0.7 + 0.3 * i / steps)
                angle += 0.06
                time.sleep(0.04)
        except KeyboardInterrupt:
            pass
    finally:
        sys.stdout.write("\x1b[?25h" + TEXT)
        sys.stdout.flush()
    sys.stdout.write("\x1b[2J\x1b[H")                           # 3) the same picture, now as the top of the window
    for l in pt_logo_lines(Rs, cols, angle, hue=hue, title=title):
        sys.stdout.write(l + "\x1b[K\n")
    sys.stdout.write(TEXT)
    sys.stdout.flush()
    out()


def pt_header_rest():
    out("Phetarc-Cobra v0.0.2")
    if PT_GHOST["simulate"]:
        out("SIMULATION (--simulate): Ghost uses no network and no real USB drive.", YELLOW)
    out("Made by DreeMux - Made for People.")
    out()


# ---------------- MODE SWITCH: white "firmware flash" log, then the globe (Ghost = red, Cobra = blue) ----------------
# Only on a real terminal. On a pipe (tests, the update start test) nothing of this runs and the plain text lines stay.
PT_FLASH_DECOR = {
    "ghost": (["entering ghost...", "flash: handshake with the ghost bootloader", "flash: reading partition table",
               "flash: opening the read-only sandbox", "flash: loading ghost modules", "flash: verifying signatures"],
              ["flash: nothing is written to your system", "flash: handing over to G.H.O.S.T."]),
    "cobra": (["entering cobra...", "flash: closing the ghost session", "flash: clearing ghost state",
               "flash: restoring the P.H.E.T.A.R.C. shell", "flash: verifying read-only mode"],
              ["flash: handing over to Cobra"]),
}


def pt_flash(target, check_fn=None):
    """White boot/flash log, lines scrolling one by one like a phone being flashed. In 'ghost' mode the real Ghost
    self-check results are mixed in. Returns the self-check results (a list of (label, problem|None)) or []."""
    head, tail = PT_FLASH_DECOR[target]
    try:
        cols = shutil.get_terminal_size((100, 30)).columns
    except (OSError, ValueError):
        cols = 100
    t0 = time.time()
    state = {"n": 0}
    write = sys.stdout.write

    def line(text, status="OKAY", delay=0.05):
        stamp = "[%8.3f] " % (time.time() - t0)
        room = max(10, cols - len(stamp) - 9)
        text = text if len(text) <= room else text[:room - 3] + "..."
        bad = status not in ("OKAY", "")
        gap = " " * max(2, room - len(text) + 7 - len(status)) if status else ""      # phrase on the left, status on the right, no dots
        write(PT_WHITE + stamp + text + gap + (RED if bad else PT_WHITE) + status + TEXT + "\x1b[K\n")
        sys.stdout.flush()
        state["n"] += 1
        time.sleep(delay)

    results = []
    write("\x1b[?25l\x1b[2J\x1b[H")
    try:
        try:
            line(head[0], "", 0.15)
            if check_fn:
                results = check_fn()                       # the real self-check (a fraction of a second)
            pool = list(head[1:])
            gap = max(2, len(results) // max(1, len(pool) + 1)) if results else 0
            delay = max(0.02, min(0.24, 1.4 / max(5, len(results) + len(head) + len(tail))))      # the whole log lasts about 1.8 s
            for i, (label, why) in enumerate(results):
                if pool and i % gap == 0:
                    line(pool.pop(0), "OKAY", delay)
                line("check " + label, "OKAY" if not why else "FAILED", delay)
            for t in pool + tail:
                line(t, "OKAY", delay * 1.4)
            time.sleep(0.25)
        except KeyboardInterrupt:
            pass
    finally:
        write("\x1b[?25h" + TEXT)
        sys.stdout.flush()
    return results


def pt_mode_title(text):
    if sys.stdout.isatty():
        sys.stdout.write("\x1b]0;" + text + "\x07")
        sys.stdout.flush()


def main():
    if "--watch-daemon" in sys.argv[1:]:          # the background guard: no console, no Phetarc (see watch guard)
        pt_watch_daemon()
        return
    if "--guard-install" in sys.argv[1:] or "--guard-remove" in sys.argv[1:]:     # one double click, Phetarc stays closed
        if "pt_watch_guard_cli" not in globals():
            print("This copy of Phetarc is incomplete: the Screen Watch module (src/20_screen_watch.py) is missing.\n"
                  "Replace the whole 'All Process' folder with the latest full zip, then try again.")
            sys.exit(1)
        sys.exit(pt_watch_guard_cli("--guard-remove" in sys.argv[1:]))
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    os.system("")  # abilita i codici ANSI sul terminale di Windows
    gstart = "--ghost" in sys.argv[1:]                # start menu: "Proceed on Ghost" opens straight in Ghost
    sys.stdout.write("\x1b]0;" + ("Phetarc Ghost" if gstart else "Phetarc PowerShell") + "\x07" + BG + TEXT + "\x1b[2J\x1b[H")
    if gstart:
        pt_logo_show(hue="red", title="G.H.O.S.T.")    # the same start-up globe, red, with G.H.O.S.T.
        out("Phetarc PowerShell")
    else:
        pt_logo_show()
        out("Phetarc PowerShell")
    pt_ghost_init(sys.argv[1:])
    pt_header_rest()
    carica_estensioni()
    pt_watch_start()
    if gstart:
        pt_ghost_switch_on(play=False)                # Ghost on, self-check included, no second animation
        out()
    else:
        phetarc_greeting()
    try:
        while True:
            try:
                riga = leggi_riga()
            except EOFError:
                break
            except KeyboardInterrupt:
                out()
                continue
            sys.stdout.write(TEXT)
            esegui(riga)
    except SystemExit:
        pass
    pt_watch_stop()
    pt_voice_flush()
    pt_ghost_close()
    sys.stdout.write("\x1b[0m\x1b[2J\x1b[H")


if __name__ == "__main__":
    main()
