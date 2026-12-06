# ---------------- several things in ONE sentence: 'cobra open chrome then gmail on account anna' ----------------
# Splits the sentence into steps and hands each one to the browser mode above (pt_launch_browser), so every safety
# rule stays there: only https pages, only while online, never files. All steps are checked BEFORE anything opens.
PT_CHAIN_SPLIT = re.compile(r"\s*,?\s*\b(?:and then|and after that|then|after that|afterwards|next|e poi|e dopo|e quindi|poi|dopo|quindi)\b\s*"
                            r"|\s+(?:and|e)\s+(?=(?:open|apri|search|cerca|go to|vai|launch|start|avvia)\b)", re.I)
PT_CHAIN_ACCT = re.compile(r"\s+(?:(?:on|with|using|in|into|su|con|nel|nell'|sul|sull')\s+)?(?:the\s+|my\s+|il\s+|l')?"
                           r"(?:account|profile|profilo)\s+(?:named\s+|called\s+|di\s+|of\s+|chiamato\s+)?(.+)$", re.I)
PT_CHAIN_VERB = r"(?:open|launch|start|apri|avvia|lancia|go to|vai su|vai a|visit|switch to|use|usa)"


def pt_chain_known(piece):
    x = re.sub(r"^" + PT_CHAIN_VERB + r"\s+", "", piece.strip().lower())
    x = re.sub(r"^(?:the|my|il|la|lo|i|le|mio|mia)\s+", "", x)
    return x in PT_LAUNCH_SITES or x in PT_LAUNCH_SITE_ALIASES


def pt_chain(orig, t):
    """'cobra open chrome then gmail on account anna', 'open chrome, gmail and canva', 'apri chrome poi youtube lofi':
    several browser steps in one sentence. Needs 'cobra be online'. Returns False when it is not such a sentence."""
    br = CONTESTO.get("pt_browser")
    if not (CONTESTO.get("pt_named") or br):
        return False
    s = re.sub(r"[\s.,;:!?]+$", "", t.strip())
    s = re.sub(r"^(?:please|pls|per favore|ok|then|poi)[,\s]+", "", s)
    s = re.sub(r"^(?:can|could|would) you(?: please)?\s+|^(?:puoi|potresti)\s+", "", s)
    parts = [x.strip(" ,;") for x in PT_CHAIN_SPLIT.split(s) if x and x.strip(" ,;")]
    if len(parts) < 2:
        return False
    chrome_re = re.compile(r"^(?:" + PT_CHAIN_VERB + r"\s+)?(?:google\s+)?chrome$", re.I)
    items, started = [], bool(br)                     # ("chrome", account) / ("site", phrase, account)
    layout = None
    for i, p in enumerate(parts):
        acct = None
        p, lay1 = pt_launch_layout_strip(p)
        m = PT_CHAIN_ACCT.search(p)
        if m:
            acct = re.split(r"\s+(?:and|e)\s+", m.group(1).strip(), 1)[0].strip(" \"'`")
            p = p[:m.start()].strip()
            p, lay2 = pt_launch_layout_strip(p)
            lay1 = lay1 or lay2
        layout = lay1 or layout
        if not p:
            return False
        if chrome_re.match(p) and (i == 0 or started or p.lower().startswith(("open", "apri", "launch", "start", "avvia", "lancia"))):
            started = True
            items.append(("chrome", acct))
            continue
        if not started:
            return False                              # the sentence does not begin with Chrome: not for me
        pieces = [p]
        sp = re.split(r"\s+(?:and|e)\s+", p)
        if len(sp) > 1 and all(pt_chain_known(x) for x in sp):
            pieces = sp
        for piece in pieces:
            piece = piece.strip()
            if re.match(r"(?:search|google|cerca|cercami|look up)\b", piece):
                phrase, rest = piece, piece
            else:
                rest = re.sub(r"^" + PT_CHAIN_VERB + r"\s+", "", piece).strip()
                phrase = "open " + rest
            low = rest.lower()
            ext = low.rsplit(".", 1)[-1] if re.fullmatch(r"[^\s/]+\.[a-z0-9]{1,6}", low) else ""
            if (not rest or ext in PT_LAUNCH_FILE_EXT or os.path.exists(rest) or re.search(r"[\\/]", low) and not low.startswith("http")
                    or re.fullmatch(r"(?:it|this|that|them|\d{1,3})", low)):
                return False                          # a file or a number of an old list: not a web page
            items.append(("site", phrase.lower(), acct))
    if not any(x[0] == "site" for x in items):
        return False
    CONTESTO["pt_nostore"] = True                     # 'again' must not reopen all the pages
    if not CONTESTO.get("pt_online"):
        phetarc_say("I only open Chrome and web pages while I'm online, sir. Say 'cobra be online' first, then tell me again.")
        return True
    if not CONTESTO.get("pt_launch_dry") and not pt_launch_chrome_path():
        phetarc_say("I can't find Chrome on this PC, sir. Is it installed?")
        return True
    for x in items:                                   # every step is checked BEFORE anything opens
        if x[0] == "site":
            url, why = pt_launch_web_target(x[1].split(" ", 1)[1] if x[1].startswith("open ") else x[1])
            if not url or not pt_launch_url_ok(url):
                phetarc_say(why if not url else "I won't open that address, sir.")
                return True
    queries = [x[-1] for x in items if x[-1]]
    profs = pt_launch_chrome_profiles() if queries else []
    found = {}
    for q in dict.fromkeys(queries):
        if not profs:
            phetarc_say("I can't see any Chrome accounts, sir (Chrome keeps the list in its 'Local State' file). "
                       "Open Chrome once and sign in. Nothing was opened.")
            return True
        hits = pt_launch_profile_match(q, profs)
        if not hits:
            phetarc_say(f"No Chrome account matches '{safe(q)}', sir. Say 'open chrome account' to see the list. Nothing was opened.")
            return True
        if len(hits) > 1:
            phetarc_say(f"'{safe(q)}' fits more than one account, sir; say the number or the full name. Nothing was opened.")
            for k, pr in enumerate(profs, 1):
                if pr in hits:
                    out(f"  [{k}] {safe(pr['name'])}" + (f"  <{safe(pr['email'])}>" if pr["email"] else ""))
            return True
        found[q] = hits[0]
    cur = (br or {}).get("profile")
    label = (br or {}).get("label")
    if queries:                                       # one account named anywhere in the sentence is the starting one
        cur, label = found[queries[0]]["dir"], found[queries[0]]["name"]
    nsites = sum(1 for x in items if x[0] == "site")
    phetarc_say(f"On it, sir: {nsites} page(s) in one go" + (f", account '{safe(label)}'" if label else "") + ".")
    if layout:
        CONTESTO["pt_chrome_layout"] = layout
    CONTESTO["pt_browser"] = {"profile": cur, "label": label}
    for x in items:
        if x[-1]:
            cur, label = found[x[-1]]["dir"], found[x[-1]]["name"]
        CONTESTO["pt_browser"] = {"profile": cur, "label": label}
        if x[0] == "site":
            pt_launch_browser(x[1], x[1])
            if not CONTESTO.get("pt_launch_dry"):
                time.sleep(0.7)                       # let Chrome take the pages in order
    phetarc_say("Done, sir. Chrome mode stays on: say 'close chrome mode' when you are finished.")
    return True


def pt_interpret_core(texto):
    """Map a plain-language request (English or Italian) to a read-only command.
    Returns True if it understood and handled the request."""
    # the word 'cobra' counts anywhere in the sentence ('apri cry of fear cobra', 'ehi cobra apri ...')
    CONTESTO["pt_named"] = bool(re.search(PT_NAMED_RE, texto, re.I)) or bool(CONTESTO.get("pt_cmd"))
    CONTESTO["pt_said_name"] = bool(re.search(PT_NAMED_RE, texto, re.I))
    orig = re.sub(r"^(?:(?:hey|ok|okay|hi|hello|ciao|ehi|ehy)[,\s]+)?cobra\b[,:!\s]*", "",
                  texto.strip(), flags=re.I)
    orig = re.sub(PT_NAMED_RE, " ", orig, flags=re.I)
    orig = re.sub(r"\s{2,}", " ", orig).strip(" ,;:")
    orig = orig.strip().rstrip("?!. ").strip()
    orig = pt_unwrap(orig)
    t = orig.lower()
    sel = CONTESTO.get("file")

    def has(*stems):
        return any(re.search(r"\b" + re.escape(s), t) for s in stems)

    if t == "" or t in ("hello", "hi", "hey", "ciao", "salve", "buongiorno", "buonasera",
                        "good morning", "good afternoon", "good evening"):
        phetarc_say(f"{part_of_day()}, sir. At your service.")
        phetarc_status("Current status")
        return True

    if pt_online_cmd(orig, t):          # 'cobra be online' (animation), 'cobra go offline'
        return True
    if pt_voice_nl(t):                  # 'cobra voice on', 'voce off', 'cobra be quiet'
        return True
    if pt_launch_nl(orig):              # 'cobra launch <script or program>' (only when that path exists)
        return True
    if pt_news_cmd(orig, t):            # 'cobra news' / 'cobra news war': latest stories in parts, with ASCII photos
        return True
    if pt_research_cmd(orig, t, sel):   # 'cobra cerca <topic>' / 'cobra research <topic>' while online
        return True
    if CONTESTO.get("pt_named") and pt_chat(orig, t):      # small talk: 'cobra perfect', 'yo big cobra'
        return True
    if sel and os.path.isfile(sel) and re.search(r"\b(?:export|extract key|extract\.key)\b|\b(?:save|make|create|generate|write|give me|get|download)\b.*\b(?:report|summary file)\b", t) \
            and not re.search(r"\.(?:txt|csv|json)\b", t):
        extract_key([])                # 'cobra export it', 'give me a report of this file'
        return True
    if re.fullmatch(r"(?:what (?:did|didnt|do) (?:you|u) (?:not )?(?:understand|miss|catch)|what (?:didnt|did not) you (?:understand|catch)|"
                    r"(?:show|list|see) (?:the )?(?:unknown|missed|unrecognised|unrecognized|unhandled) (?:phrases|sentences|requests)|"
                    r"(?:unknown|missed) phrases|misses|what did you miss|what have you missed)", t.replace("'", "")):
        pt_misses_show()
        CONTESTO["pt_nostore"] = True
        return True
    if pt_is_maintenance(t):           # "go in maintenance", "test all the commands"...
        phetarc_say("Entering maintenance mode, sir. I'm putting everything else on hold and testing every command.")
        pt_upd_maintenance_cmd([])
        return True
    if pt_chain(orig, t):              # several steps in one sentence: 'open chrome then gmail on account anna'
        return True
    if pt_launch_browser(orig, t):     # 'cobra open chrome', then 'open email' / 'open canva' / 'open chrome account <name>'
        return True
    if pt_know(orig, t):               # maths, conversions, dates, glossary, commands, games
        return True
    if pt_deep(orig, t, sel):          # specific questions about files/folders + opening files
        return True
    if has("thank", "grazie"):
        phetarc_say("My pleasure, sir.")
        return True
    if has("who are you", "chi sei", "your name"):
        phetarc_say("I am PHETARC, your file assistant. I hunt corrupt files, locate the data.win of your "
                   "games and report on memory and battery. I never modify, move or delete anything of yours. "
                   "The only exceptions are updating myself (implement cobra, with a backup) and "
                   "starting a game when you say 'cobra open <game>', or a program when you say 'launch <file>'.")
        return True
    if has("how are you", "come stai"):
        phetarc_say("Operating at full capacity, sir. Thank you for asking.")
        return True
    if has("status", "stato"):
        phetarc_status()
        return True
    if has("help", "aiuto", "what can you do", "cosa sai fare", "commands", "comandi"):
        esegui("help")
        return True
    if has("goodbye", "bye", "quit", "arrivederci", "esci"):
        phetarc_say("Goodbye, sir.")
        esegui("exit")
        return True
    if has("clear", "pulisci", "cls"):
        esegui("Clear-Host")
        return True

    if has("game", "gioc", "data.win", "gamemaker", "undertale", "deltarune", "steam"):
        if has("everywhere", "whole", "entire", "all pc", "tutto il pc", "intero", "ovunque", "every drive"):
            ack("Searching the whole computer for data.win. Read-only; Ctrl+C stops me.")
            esegui("undersopic.key -Everywhere")
        else:
            ack("Checking Steam, Epic, GOG, itch.io and your Downloads for data.win.")
            esegui("undersopic.key")
        return True

    if has("corrupt", "corrott", "damaged", "danneggi", "broken", "scan", "hunt", "integrity", "verify"):
        folder = has("folder", "here", "current", "cartella", "qui")
        whole = has("pc", "computer", "everything", "entire", "whole", "tutto", "intero", "all files", "every file")
        if folder and not whole:
            ack("Scanning this folder and everything below it.")
            esegui("denux.hunter . -Recurse")
        elif sel and not whole:
            ack(f"Checking {safe(os.path.basename(sel))}.")
            esegui("denux.hunter")
        else:
            ack("Scanning the whole computer, read-only. Ctrl+C stops me at any time.")
            esegui("denux.hunter -PC")
        return True

    if has("battery", "batteria", "memory", "memoria", "ram", "how many files", "quanti file",
           "number of files", "resources", "consum", "usage"):
        if sel:
            ack("Pulling the numbers for your selected file.")
            esegui("pluton.key -Watch 60" if has("watch", "monitor", "track", "misura", "measure") else "pluton.key")
        else:
            phetarc_status("Here is the overall picture")
            phetarc_say('Select a file ("select <file>" or cd "<file>") and I will break down its files, '
                       "memory and battery use.")
        return True

    if has("inside", "content", "look in", "what's in", "whats in", "dentro", "preview", "contenuto", "show me"):
        ack("Opening it up, read-only.")
        esegui("interact.port")
        return True
    if has("info", "inspect", "detail", "metadata", "tell me about", "about this", "analy", "extract",
           "hash", "checksum", "informazion", "dettagli"):
        ack()
        esegui("extract.port")
        return True

    if has("where am i", "dove sono", "current folder", "pwd"):
        esegui("Get-Location")
        return True
    if has("list", "what's here", "whats here", "files here", "elenca", "show files", "mostra"):
        ack()
        esegui("Get-ChildItem")
        return True
    return False


def phetarc_interpret(texto):
    """Understand a plain-language request. Also: 'again' repeats the last one, and obvious typos of my own
    keywords are repaired when the first reading finds nothing."""
    if len(texto) > PT_MAX_REQUEST:
        phetarc_say(f"That request is {len(texto):,} characters long, sir. I read up to {PT_MAX_REQUEST:,}: please shorten it.")
        return True
    low = re.sub(PT_NAMED_RE, " ", texto, flags=re.I).lower()
    mh = re.fullmatch(r"\W*(?:hack|hackera|hackerati|auto-?hack)\s+(?:yourself|your ?self|te stesso|tu stesso)"
                      r"(\s+(?:report only|no heal|dry))?\W*", low.strip())
    if mh:
        pt_hack_yourself(heal=not mh.group(1))   # split-screen self-attack, verdict, then auto-heal
        return True
    words = [w for w in re.findall(r"[a-zà-ÿ']+", low) if w not in PT_FILLER]
    if words and len(words) <= 5 and re.fullmatch(
            r"(?:do (?:that|it|this) again|again|repeat(?: that| it)?|once more|one more time|ancora|di nuovo|"
            r"ripeti(?:lo)?|rifallo|fallo di nuovo|ancora una volta)", " ".join(words)):
        last = CONTESTO.get("pt_last")
        if not last:
            phetarc_say("There is nothing to repeat yet, sir.")
            return True
        phetarc_say(f"Repeating: {safe(last)}")
        return pt_interpret_core(last)
    CONTESTO["pt_nostore"] = False
    r = pt_interpret_core(texto)
    if not r:
        fixed = pt_typofix(texto)
        if fixed != texto:
            r = pt_interpret_core(fixed)
            if r:
                texto = fixed
    if r and not CONTESTO.pop("pt_nostore", False):
        CONTESTO["pt_last"] = texto
    return r


class PtSink:
    """Swallows everything a tested command prints (the self-audit reports, it does not echo)."""
    encoding = "utf-8"
    errors = "replace"

    def write(self, text):
        return len(text)

    def flush(self):
        pass

    def isatty(self):
        return False


PT_MAX_REQUEST = 2000                          # nobody types more; refusing early also stops cheap slow-down attacks
PT_HACK_ONCE = ("get-securitystatus",)         # ignores its arguments and runs a fixed, heavy check: one attack proves it
PT_HACK_WHOLE_PC = ("denux.hunter",)          # with no target these scan the whole computer: not a bug, not attacked bare
PT_HACK_SKIP = ("exit", "implement", "cobra", "launch", "maintenance", "voice", "extract.key", "clear-host")
# (family, payload): classic input attacks, thrown as plain text at read-only commands. Nothing here is executed as code.
PT_HACK_PAYLOADS = (
    ("empty", ""), ("flag", "-force"), ("missing path", "nonexistent_zzz"), ("wildcard", "*"),
    ("wildcard", "?*[[]"), ("traversal", "../" * 30 + "zz_none"), ("traversal", "..\\" * 30 + "zz_none"),
    ("null byte", "\x00"), ("null byte", "a\x00b.txt"), ("terminal escape", "\x1b[2J\x1b[31m"),
    ("terminal title", "\x1b]0;owned\x07"), ("control chars", "\r\n\t\x7f\x08"),
    ("bidi override", "\u202etxt.exe"), ("zero width", "a\u200bb"), ("lone surrogate", "\ud800"),
    ("unicode", "\u00e9\u4e16\u754c\U0001F642"), ("format string", "{0.__class__}"), ("format string", "%s%s%s%n"),
    ("template", "{{7*7}}${7*7}"), ("shell chars", "; echo x && echo y | cat `id` $(id)"),
    ("quotes", "'\"'\"'"), ("reserved name", "CON"), ("reserved name", "nul.txt"), ("reserved name", "COM1"),
    ("reserved name", "aux.log"), ("device path", "\\\\.\\CON"), ("long path", "a" * 5000),
    ("huge input", "A" * 50000), ("digit flood", "9" * 4000), ("minus flood", "-" * 5000),
    ("deep nesting", "(" * 3000 + ")" * 3000), ("regex bomb", "a" * 3000 + "!"), ("regex bomb", "(" * 40 + "a" * 40),
    ("space flood", " " * 5000 + "x"), ("option flood", " ".join(["-x"] * 500)),
)
PT_HACK_PREFIXES = ("select ", "tell me about ", "how many lines in ", "what is ", "sha256 of ",
                    "first 20 lines of ")      # no "find all" / "is it corrupt": those legitimately walk the whole disk
PT_HACK_FIXABLE = ("ValueError", "TypeError", "OverflowError", "UnicodeError", "UnicodeEncodeError",
                   "UnicodeDecodeError")


def pt_hack_clean(text, width=0):
    t = re.sub(r"[^\x20-\x7e]", "?", str(text))
    return t[:width] if width else t


class PtSplit:
    """Two panes side by side: PHETARC' answers on the left, the code he throws at himself on the right.
    Without a real terminal it falls back to plain sequential lines."""

    def __init__(self):
        self.o = sys.stdout
        try:
            c, r = shutil.get_terminal_size((120, 30))
        except (OSError, ValueError):
            c, r = 120, 30
        self.live = bool(sys.stdin.isatty() and sys.stdout.isatty() and c >= 80 and r >= 14)
        self.w = max(30, (c - 3) // 2)
        self.h = max(6, r - 4)
        self.left, self.right, self.t, self.status = [], [], 0.0, ""

    def say(self, text, color=None):
        if not self.live:
            out(pt_hack_clean(text), color or CYAN)
            return
        text = pt_hack_clean(text)
        while len(text) > self.w:
            self.left.append((text[:self.w], color))
            text = "  " + text[self.w:]
        self.left.append((text, color))
        self.draw()

    def code(self, text, color=None):
        if self.live:
            self.right.append((pt_hack_clean(text, self.w), color))
            self.draw()

    def start(self):
        if self.live:
            self.o.write("\x1b[?25l\x1b[2J\x1b[H")

    def stop(self):
        if self.live:
            self.draw(True)
            self.o.write("\x1b[?25h" + TEXT)
            self.o.flush()

    def draw(self, force=False):
        if not self.live:
            return
        now = time.time()
        if not force and now - self.t < 0.04:
            return
        self.t = now
        left, right = self.left[-self.h:], self.right[-self.h:]
        w = self.w
        buf = ["\x1b[H", f"{CYAN}{'PHETARC // RESPONSES':<{w}}{GRAY}|{PT_SEC_A}{'RED TEAM // CODE I THROW AT MYSELF':<{w}}\x1b[K{TEXT}\n",
               f"{GRAY}{'-' * w}+{'-' * w}\x1b[K{TEXT}\n"]
        for i in range(self.h):
            lt, lc = left[i] if i < len(left) else ("", None)
            rt, rc = right[i] if i < len(right) else ("", None)
            buf.append(f"{lc or TEXT}{lt:<{w}}{GRAY}|{rc or TEXT}{rt:<{w}}\x1b[K{TEXT}\n")
        buf.append(f"{PT_SEC_G}{pt_hack_clean(self.status, 2 * w + 1):<{2 * w + 1}}\x1b[K{TEXT}\n")
        self.o.write("".join(buf))
        self.o.flush()


def pt_hack_attempt(fn, limit=3.0):
    """Runs one attack in its own thread so a hang (for example a runaway regex) is caught, not suffered."""
    box = {}
    me = os.path.abspath(__file__)

    def run():
        try:
            fn()
        except SystemExit:
            pass
        except Exception as e:                            # a crash the shell would have to catch for you
            tb, spot = e.__traceback__, None
            while tb:
                if os.path.abspath(tb.tb_frame.f_code.co_filename) == me:
                    spot = (tb.tb_frame.f_code.co_name, tb.tb_lineno)
                tb = tb.tb_next
            box["crash"] = (spot or ("?", 0), type(e).__name__, str(e)[:70])
    t0 = time.time()
    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(limit)
    if th.is_alive():
        return "hang", time.time() - t0, None
    return ("crash" if "crash" in box else "held"), time.time() - t0, box.get("crash")


def pt_hack_static(src):
    """Reads the source as text and as a syntax tree. Returns (findings, notes). Nothing is run, nothing is written."""
    import ast
    found, notes = [], []
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        return [("SYNTAX", e.lineno or 0, str(e.msg))], notes
    known = set(dir(len.__self__)) | {"__file__", "__name__", "__doc__"}   # len.__self__ is the builtins module
    defined = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
            defined.add(n.name)
        elif isinstance(n, ast.Import):
            defined.update((a.asname or a.name).split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            defined.update(a.asname or a.name for a in n.names)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            defined.add(n.id)
        elif isinstance(n, ast.arg):
            defined.add(n.arg)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            defined.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            defined.update(n.names)
    loaded = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            loaded.add(n.id)
            if n.id not in defined and n.id not in known:
                found.append(("UNDEFINED NAME", n.lineno, n.id))
        elif isinstance(n, ast.ExceptHandler) and n.type is None:
            found.append(("BARE EXCEPT", n.lineno, "catches even Ctrl+C"))
        elif isinstance(n, ast.FunctionDef):
            for d in n.args.defaults + [k for k in n.args.kw_defaults if k]:
                if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                    found.append(("MUTABLE DEFAULT", n.lineno, n.name))
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
            mode = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else ""
            if "b" not in str(mode) and "encoding" not in {k.arg for k in n.keywords}:
                found.append(("OPEN WITHOUT ENCODING", n.lineno, "text file read with the system default"))
    for scope in ast.walk(tree):
        if isinstance(scope, (ast.Module, ast.ClassDef, ast.FunctionDef)):
            seen = {}
            for n in scope.body:
                if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                    if n.name in seen and not n.decorator_list:
                        found.append(("DUPLICATE DEFINITION", n.lineno, f"{n.name} (first at line {seen[n.name]})"))
                    seen[n.name] = n.lineno
    notes.append(f"{src.count(chr(10)) + 1} lines, {len(tree.body)} top-level blocks, {len(defined)} names")
    return found, notes


def pt_hack_dynamic(split):
    """Throws every payload at every safe command and at the plain-language reader.
    Returns (attacks, crashes, hangs); crashes maps (function, line) -> (what, error, message)."""
    saved_ctx, saved_cwd, saved_out = dict(CONTESTO), os.getcwd(), sys.stdout
    targets = [(n, f) for n, f in NOMI.items() if n.lower() not in PT_HACK_SKIP]
    plan = {n: [(fam, pay, list(extra) + ([pay] if pay else [])) for fam, pay in PT_HACK_PAYLOADS
                for extra in ((), ("-force",))
                if (pay and not pay.startswith("-")) or n.lower() not in PT_HACK_WHOLE_PC]       # no target = it would scan the whole PC
            for n, _ in targets}
    for n in plan:
        if n.lower() in PT_HACK_ONCE:
            plan[n] = plan[n][:1]
    lim = [3.0]                                    # seconds before an attack counts as a hang (adapts to the PC's speed)
    total = sum(len(v) for v in plan.values()) + len(PT_HACK_PREFIXES) * len(PT_HACK_PAYLOADS)
    stats = {"done": 0, "held": 0}
    crashes, hangs, t0 = {}, [], time.time()

    def launch(label, code, fn):
        sys.stdout = PtSink()
        try:
            res, took, info = pt_hack_attempt(fn, lim[0])
        finally:
            sys.stdout = saved_out
            try:
                os.chdir(saved_cwd)
            except OSError:
                pass
        stats["done"] += 1
        if res == "held":
            stats["held"] += 1
            split.code(f"held  {code}", PT_SEC_D)
        elif res == "crash":
            crashes.setdefault(info[0], (label, info[1], info[2]))
            split.code(f"CRASH {code}", RED)
            split.say(f"CRASH in {info[0][0]}() line {info[0][1]}: {info[1]}", RED)
        else:
            hangs.append(f"{label} (no answer in {lim[0]:.0f}s)")
            split.code(f"HANG  {code}", PT_SEC_A)
            split.say(f"HANG (>{lim[0]:.0f}s): {label}", PT_SEC_A)
        split.status = (f"attacks {stats['done']}/{total}   held {stats['held']}   crashes {len(crashes)}   "
                        f"hangs {len(hangs)}   {time.time() - t0:4.1f}s")
        split.draw()
        return len(hangs) < 4

    try:
        for nome, fn in targets:
            split.say(f"Attacking {nome} ...", TEXT)
            if nome.lower() not in PT_HACK_WHOLE_PC:           # how fast is it normally? the limit follows
                sys.stdout = PtSink()
                try:
                    base_res, base_took, _ = pt_hack_attempt(lambda fn=fn: fn([]), 30.0)
                finally:
                    sys.stdout = saved_out
                    try:
                        os.chdir(saved_cwd)
                    except OSError:
                        pass
                lim[0] = min(20.0, max(3.0, base_took * 4 + 1.5)) if base_res != "hang" else 20.0
            for fam, pay, args in plan[nome]:
                CONTESTO["riga"] = f"{nome} {pay}"
                if not launch(f"{nome} [{fam}]", f"{fn.__name__}({pt_hack_clean(repr(args))})",
                              lambda fn=fn, args=args: fn(list(args))):
                    split.say("Too many hangs, stopping the attack here.", PT_SEC_A)
                    return stats["done"], crashes, hangs
        split.say("Attacking the plain-language reader ...", TEXT)
        sys.stdout = PtSink()
        try:
            base_res, base_took, _ = pt_hack_attempt(lambda: phetarc_interpret("status"), 30.0)
        finally:
            sys.stdout = saved_out
            try:
                os.chdir(saved_cwd)
            except OSError:
                pass
        lim[0] = min(20.0, max(3.0, base_took * 4 + 1.5)) if base_res != "hang" else 20.0
        for pre in PT_HACK_PREFIXES:
            for fam, pay in PT_HACK_PAYLOADS:
                CONTESTO["riga"] = pre + pay
                if not launch(f"cobra '{pre}' [{fam}]", f"cobra({pt_hack_clean(repr(pre + pay))})",
                              lambda t=pre + pay: phetarc_interpret(t)):
                    split.say("Too many hangs, stopping the attack here.", PT_SEC_A)
                    return stats["done"], crashes, hangs
    finally:
        sys.stdout = saved_out
        try:
            os.chdir(saved_cwd)
        except OSError:
            pass
        CONTESTO.clear()
        CONTESTO.update(saved_ctx)
    return stats["done"], crashes, hangs


def pt_hack_heal(src, found, crashes):
    """Conservative, mechanical fixes only (never touches the protected updater/launcher code).
    Returns (new_source, applied, manual): applied/manual are lists of text lines."""
    import ast
    tree = ast.parse(src)
    lines = src.split("\n")
    prot = [(n.lineno, n.end_lineno) for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name.startswith(PT_UPD_PROTECTED)]
    edits, applied, manual = [], [], []

    def protected(ln):
        return any(a <= ln <= b for a, b in prot)

    def col(ln, off):                                    # ast offsets are UTF-8 bytes, Python slices are characters
        return len(lines[ln - 1].encode("utf-8")[:off].decode("utf-8", "ignore"))

    for n in ast.walk(tree):
        if isinstance(n, ast.ExceptHandler) and n.type is None and not protected(n.lineno):
            at = lines[n.lineno - 1].find("except:")
            if at >= 0:
                edits.append((n.lineno, at, at + 7, "except Exception:"))
                applied.append(f"line {n.lineno}: bare 'except:' -> 'except Exception:'")
        elif (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open" and n.args
              and n.lineno == n.end_lineno and not protected(n.lineno)):
            mode = n.args[1].value if len(n.args) > 1 and isinstance(n.args[1], ast.Constant) else ""
            if mode in ("", "r", "rt") and "encoding" not in {k.arg for k in n.keywords}:
                at = col(n.end_lineno, n.end_col_offset) - 1
                if lines[n.end_lineno - 1][at:at + 1] == ")":
                    edits.append((n.end_lineno, at, at, ', encoding="utf-8", errors="replace"'))
                    applied.append(f"line {n.lineno}: open() now reads as UTF-8")
    for (func, line), (label, kind, msg) in crashes.items():
        done = False
        if kind in PT_HACK_FIXABLE and not protected(line):
            for fn in ast.walk(tree):
                if isinstance(fn, ast.FunctionDef) and fn.name == func and fn.lineno <= line <= fn.end_lineno:
                    for tr in ast.walk(fn):
                        if isinstance(tr, ast.Try) and tr.body[0].lineno <= line <= tr.body[-1].end_lineno:
                            for h in tr.handlers:
                                if isinstance(h.type, ast.Name) and h.type.id == "OSError" and h.lineno == h.type.lineno:
                                    c0 = col(h.type.lineno, h.type.col_offset)
                                    edits.append((h.type.lineno, c0, c0 + 7, f"(OSError, {kind})"))
                                    applied.append(f"line {h.lineno}: {func}() now also catches {kind} (crash: {label})")
                                    done = True
        if not done:
            manual.append(f"{func}() line {line}: {kind}: {msg}  (needs a human)")
    for kind, line, detail in found:
        if kind not in ("BARE EXCEPT", "OPEN WITHOUT ENCODING"):
            manual.append(f"line {line}: {kind}: {detail}  (needs a human)")
    seen, uniq = set(), []
    for e in edits:
        if (e[0], e[1]) not in seen:
            seen.add((e[0], e[1]))
            uniq.append(e)
    for ln, a, b, rep in sorted(uniq, reverse=True):
        lines[ln - 1] = lines[ln - 1][:a] + rep + lines[ln - 1][b:]
    new = "\n".join(lines)
    try:
        ast.parse(new)
    except SyntaxError:
        return src, [], manual + ["the automatic fix would have broken the syntax, so it was dropped"]
    return new, applied, manual


def pt_hack_yourself(heal=True):
    """'cobra hack yourself': Phetarc attacks his own code in front of you (split screen), publishes the verdict
    and, if there is something mechanical to fix, sends the fix through 'implement cobra' (9 gates + backup).
    The attack itself is READ-ONLY: it reads this file and runs harmless commands with hostile input."""
    me = os.path.abspath(__file__)
    try:
        with open(me, "rb") as f:
            raw = f.read()
    except OSError as e:
        phetarc_say(f"I cannot read myself: {safe(str(e))}")
        return
    sha0 = hashlib.sha256(raw).hexdigest()
    src = raw.decode("utf-8", "replace")
    sp = PtSplit()
    sp.start()
    try:
        sp.say("Self-attack started. Nothing will be changed during the attack.", CYAN)
        sp.say(f"[1/5] Reading my own code: {len(raw):,} bytes, sha256 {sha0[:12]}...")
        sp.code("# red team: static pass", PT_SEC_A)
        found, notes = pt_hack_static(src)
        sp.say(f"[2/5] Static analysis: {notes[0] if notes else 'syntax error'}")
        for kind, line, detail in found[:12]:
            sp.say(f"line {line}: {kind} {detail}", PT_SEC_A)
            sp.code(f"static: {kind} @ {line}", PT_SEC_A)
        sp.say(f"      {len(found)} finding(s).", GREEN if not found else PT_SEC_A)
        sp.say("[3/5] Dynamic attack: 32 hostile payloads x every safe command.")
        attacks, crashes, hangs = pt_hack_dynamic(sp)
        sp.say(f"      {attacks} attacks, {len(crashes)} crash(es), {len(hangs)} hang(s).",
               GREEN if not (crashes or hangs) else RED)
        sp.say("[4/5] Running my own security scan.")
        try:
            import ast
            viol = pt_upd_scan(ast.parse(src))
            n_viol = len(viol) if viol is not None else 0
            sp.say(f"      {n_viol} violation(s).", GREEN if n_viol == 0 else RED)
        except (SyntaxError, ValueError, RecursionError) as e:
            n_viol = 1
            sp.say(f"      scan failed: {safe(str(e))}", RED)
        try:
            with open(me, "rb") as f:
                same = hashlib.sha256(f.read()).hexdigest() == sha0
        except OSError:
            same = False
        sp.say(f"[5/5] Integrity: my file is {'unchanged by the attack' if same else 'DIFFERENT after the attack'}.",
               GREEN if same else RED)
    finally:
        sp.stop()
    problems = len(found) + len(crashes) + len(hangs) + n_viol + (0 if same else 1)
    out()
    pt_upd_box("SELF-ATTACK // VERDICT")
    out(f"attacks launched : {attacks}", TEXT)
    out(f"code findings    : {len(found)}", TEXT)
    out(f"crashes / hangs  : {len(crashes)} / {len(hangs)}", TEXT)
    out(f"security scan    : {n_viol} violation(s)", TEXT)
    out(f"file integrity   : {'unchanged' if same else 'CHANGED'}", TEXT)
    out()
    if problems == 0:
        out("[+] NO WEAKNESS FOUND with these attacks.", PT_SEC_G)
        out("    This is a robustness test of my own code, not a certification: it proves nothing about attacks it did not try.", GRAY)
        out()
        return
    out(f"[!] {problems} weakness(es) found.", RED)
    for (func, line), (label, kind, msg) in crashes.items():
        out(f"    crash    : {func}() line {line}: {kind}: {safe(msg)}   <- {safe(label)}", RED)
    for label in hangs:
        out(f"    hang     : {safe(label)}", PT_SEC_A)
    new_src, applied, manual = pt_hack_heal(src, found, crashes)
    for a in applied:
        out(f"    will fix : {safe(a)}", PT_SEC_G)
    for m in manual:
        out(f"    manual   : {safe(m)}", PT_SEC_A)
    out()
    if not applied:
        phetarc_say("I cannot cure these by myself, sir. They are listed above.")
        out()
        return
    if not heal:
        phetarc_say(f"{len(applied)} fix(es) are ready. Run 'cobra hack yourself' without 'report only' to apply them.")
        out()
        return
    staged = None
    try:
        staged = pt_upd_stage(new_src.encode("utf-8"), "autoheal.py")
        phetarc_say("Auto-heal: sending the cure through the patch gates (backup + automatic rollback).")
        pt_upd_cmd(["cobra", staged])                  # 9 checks; on any failure nothing is installed
    except (OSError, ValueError) as e:
        out(f"Auto-heal stopped, nothing was changed: {safe(str(e))}", RED)
        out()
    finally:
        if staged:
            pt_upd_discard(staged)


@cmdlet("Cobra", group="Assistant", usage="""cobra <request in plain English or Italian>
  cobra find my games
  cobra scan this PC for corrupt files
  cobra select data.win        then:  cobra tell me about it / what's inside / how much battery
  cobra status
  cobra open data.win          opens it read-only (also: open the 2nd one, open undertale, read notes.txt, go up)
  cobra open chrome            (online only) Chrome mode: then  open email / open canva / open youtube lofi / search <words>
                                open pages in Chrome;  open chrome account <name or number>  picks the account;  close chrome mode  ends it
  cobra open chrome then gmail on account <name>   several steps in ONE sentence (online only; also: and, poi, e poi, dopo)
  (Windows) Phetarc starts full screen with the globe in the middle, which then rises to the top; when Chrome opens, my window
  shrinks to one half of the screen and Chrome takes the other half
  chrome full screen / chrome side by side   where Chrome opens: maximised, or NEXT to my window (default), never on top of it
  cobra open deltarune         STARTS the installed game (cobra open deltarune chapter 2 picks a chapter)
  open deltarune                without 'cobra': only shows the data.win read-only, never starts the game
  implement cobra              update myself (see: help implement)       maintenance   health check
  cobra how many lines / first 20 lines / search for "word" / sha256 / is it corrupt
  cobra what game is this / how many sprites / list the chunks      (for a GameMaker data.win)
  cobra which columns / which tables / how many pages / is it 64-bit / what is inside
  cobra biggest files / find all png files / duplicates / modified today / free disk space
  cobra be online              sci-fi start-up: globe + 5 nodes, then:  cobra cerca <topic>  (summary)   cobra go offline
  cobra news / news war        (online) latest world stories (ANSA, RaiNews, BBC, Guardian...): parts, photo, summary
  cobra examples               shows everything I can answer
  cobra launch <file> [args]   starts a local script or program (see: help launch)
  voice on / voice off          PHETARC speaks only when you ask (needs: pip install pyttsx3; local and offline)
(You can also skip the word 'cobra': just type the request.)""")
def phetarc_cmd(args):
    """Talk to PHETARC in plain language, e.g.  cobra find my games"""
    CONTESTO["pt_cmd"] = True            # spoken to Phetarc by name: 'cobra open <game>' may start a game
    try:
        handled = phetarc_interpret(" ".join(args))
    finally:
        CONTESTO["pt_cmd"] = False
    if not handled:
        pt_didnt_catch(" ".join(args))


# ======================= PHETARC SELF-UPDATE =======================
# The ONLY code that writes to disk, downloads or restarts lives in functions named pt_upd_*.
# Starting a game lives in pt_launch_*.  An update is REFUSED unless every pt_upd_* / pt_launch_*
# function and every PT_UPD_* / PT_LAUNCH_* constant stays identical (compared on the syntax tree).
PT_UPD_MAX_BYTES = 4 * 1024 * 1024
PT_UPD_SECONDS = 10
PT_UPD_PHASES = ("valid source", "checksum", "syntax", "data block", "security scan",
                 "updater intact", "commands kept", "start test", "start speed")
PT_UPD_GUARD = "2.0 hardened"
PT_UPD_PROTECTED = ("pt_upd_", "pt_launch_")
PT_UPD_PROTECTED_CONST = ("PT_UPD_", "PT_LAUNCH_")
PT_UPD_NET = ("urllib", "http", "ftplib", "smtplib", "telnetlib", "requests", "xmlrpc", "ssl", "poplib",
              "imaplib", "paramiko", "websocket", "websockets", "aiohttp", "httpx", "socketserver", "asyncio",
              "cgi", "wsgiref", "selectors", "asyncore", "asynchat", "smtpd", "nntplib", "mailbox")
PT_UPD_DYNAMIC = ("importlib", "pickle", "marshal", "shelve", "pty", "multiprocessing", "webbrowser",
                  "code", "codeop", "builtins", "imp", "zipimport", "pkgutil", "winreg", "_winapi", "nt", "posix",
                  "venv", "ensurepip", "zipapp", "py_compile", "compileall", "dbm", "pdb", "bdb")
PT_UPD_BAD_BUILTINS = ("eval", "exec", "compile", "__import__", "breakpoint")
PT_UPD_BAD_CALLS = (
    "os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.rename", "os.renames", "os.replace",
    "os.truncate", "os.chmod", "os.chown", "os.mkdir", "os.makedirs", "os.symlink", "os.link", "os.open",
    "os.popen", "os.startfile", "os.kill", "os.killpg", "os.fork", "os.forkpty", "os.putenv", "os.system",
    "shutil.rmtree", "shutil.move", "shutil.copy", "shutil.copy2", "shutil.copyfile", "shutil.copyfileobj",
    "shutil.copytree", "shutil.copymode", "shutil.copystat", "shutil.make_archive", "shutil.unpack_archive",
    "shutil.chown", "sqlite3.connect", "runpy.run_path", "runpy.run_module", "tempfile.mkstemp",
    "tempfile.mkdtemp", "tempfile.NamedTemporaryFile", "tempfile.TemporaryDirectory",
    "tempfile.SpooledTemporaryFile", "os.utime", "os.mkfifo", "os.mknod", "os.lchown", "os.lchmod",
    "os.chflags", "os.lchflags", "os.chroot", "os.setxattr", "os.removexattr", "os.add_dll_directory",
    "os.unsetenv", "os.environ.update", "os.environ.setdefault", "os.environ.pop", "os.environ.clear",
    "logging.FileHandler", "logging.handlers.RotatingFileHandler", "logging.handlers.TimedRotatingFileHandler",
    "logging.handlers.WatchedFileHandler", "fileinput.input", "fileinput.FileInput", "winreg.SetValueEx",
    "winreg.SetValue", "winreg.CreateKey", "winreg.CreateKeyEx", "winreg.DeleteKey", "winreg.DeleteKeyEx",
    "winreg.DeleteValue",
)
# things that are dangerous even when only mentioned (passed around, stored in a variable)
PT_UPD_BAD_SYS = ("sys.modules", "sys._getframe", "sys.settrace", "sys.setprofile", "sys.addaudithook",
                  "sys.meta_path", "sys.path_hooks", "sys.setdlopenflags")
PT_UPD_BAD_DUNDERS = ("__subclasses__", "__globals__", "__builtins__", "__code__", "__closure__",
                      "__getattribute__", "__bases__", "__mro__", "__loader__", "__spec__", "__reduce__",
                      "__reduce_ex__")
# names a getattr()/setattr() must never reach for by string
PT_UPD_BAD_ATTRS = ("remove", "unlink", "rmdir", "rmtree", "system", "popen", "startfile", "kill", "rename",
                    "replace", "chmod", "chown", "truncate", "mkdir", "makedirs", "write_text", "write_bytes",
                    "extractall", "extract", "run", "Popen", "call", "check_call", "check_output", "putenv",
                    "environ", "modules", "eval", "exec", "compile", "__import__", "__builtins__", "__globals__")
# only these variables are handed to the throw-away start test (no tokens, keys or passwords)
PT_UPD_ENV_KEEP = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "TEMP", "TMP", "TMPDIR",
                   "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "HOME", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA",
                   "PROGRAMFILES", "PROGRAMFILES(X86)", "USERNAME", "LANG", "LC_ALL", "TERM", "COLORTERM",
                   "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "OS")
# characters that make source code read differently from what it does ("Trojan Source") or hide in it
PT_UPD_HIDDEN = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\u00ad\ufff9-\ufffb]")
PT_UPD_ALIAS_ROOTS = ("os", "sys", "shutil", "subprocess", "pathlib", "tempfile", "runpy", "sqlite3", "ctypes",
                      "socket", "io", "codecs", "gzip", "bz2", "lzma", "tarfile", "zipfile", "logging", "fileinput")
PT_UPD_BAD_PREFIX = ("subprocess.", "os.exec", "os.spawn", "os.posix_spawn")
PT_UPD_BAD_METHODS = ("write_text", "write_bytes", "unlink", "rmdir", "mkdir", "touch", "symlink_to",
                      "hardlink_to", "chmod", "rmtree", "removedirs", "makedirs", "extractall", "extract",
                      "rename", "truncate")
PT_UPD_OPENERS = ("open", "io.open", "codecs.open", "gzip.open", "bz2.open", "lzma.open", "tarfile.open",
                  "zipfile.ZipFile", "ZipFile", "os.fdopen", "io.FileIO", "FileIO")
PT_UPD_MODULES = ("os", "shutil", "sys", "subprocess", "builtins")
# (function, thing) pairs that the existing, read-only code is allowed to do.
PT_UPD_ALLOW = (
    ("pc_roots", "ctypes"), ("system_memory", "ctypes"), ("battery_info", "ctypes"), ("pt_uptime", "ctypes"),
    ("battery_info", "subprocess.run"), ("pt_global", "socket"), ("sqlite_open_ro", "sqlite3.connect"),
    ("carica_estensioni", "runpy.run_path"), ("main", "os.system"),
    ("pt_news_get", "urllib"), ("pt_news_get", "ssl"),      # the news reader's one read-only https door (online mode only)
    ("pt_web_get", "urllib"), ("pt_web_get", "ssl"),      # the one read-only https lookup (Wikipedia), online mode only
    ("steam_libraries", "winreg"),           # read-only: reads the Steam folder from the registry
    ("pt_watch_run", "subprocess.run"),      # screen watch: read-only qwinsta / netstat / tasklist (fallback when the Windows API look is unavailable)
    ("pt_watch_winapi", "ctypes"),           # screen watch shield: hide / show the windows of Firefox (user32 / kernel32)
    ("pt_watch_windows", "ctypes"),          # screen watch: reads the titles of the visible windows
    ("pt_watch_native", "ctypes"),           # screen watch: fast read-only look (sessions, TCP table, process list) through Windows' own APIs
    ("pt_watch_box_fallback", "ctypes"),     # screen watch: plain message box if the Tk window cannot open
    ("pt_watch_mail", "smtplib"), ("pt_watch_mail", "ssl"),   # screen watch: optional alert e-mail to YOU (SMTP over TLS)
    ("pt_watch_save", ".makedirs"), ("pt_watch_save", "os.makedirs"), ("pt_watch_save", "open-write"),   # screen watch: its tiny settings file in phetarc_update/
    ("pt_watch_beat", "open-write"),                                    # background guard: heartbeat files in phetarc_update/
    ("pt_watch_guard_install", "open-write"),                           # background guard: the one launcher file in the Startup folder
    ("pt_watch_guard_uninstall", "os.remove"),                          # ...and removing exactly that file again
    ("pt_watch_guard_start", "os.remove"), ("pt_watch_guard_start", "subprocess.Popen"),   # clear the stop flag; start the hidden guard
    ("pt_claude_run", "subprocess.Popen"),   # bridge: runs the installed 'claude' CLI hidden (text answer only)
    ("pt_claude_login", "subprocess.Popen"), # 'claude /login': opens Claude Code's own login in this window, only when YOU type it
    ("pt_watch_guard_stop", "open-write"),                              # the stop flag the guard looks for
    ("pt_watch_daemon", "os.remove"),                                   # the guard removes its own stop flag
    # Ghost (v0.0.2): every risky act lives in one small function, named here
    ("pt_ghost_run", "subprocess.run"),                                 # ping / arp -a, read-only
    ("pt_ghost_local_ip", "socket"),                                    # UDP connect picks the interface; nothing is sent
    ("pt_ghost_http_get", "urllib"),                                    # GET only, no proxy
    ("pt_ghost_server_open", "http"),                                   # temporary server, only the PS3 IP is served
    ("pt_ghost_usb_list", "ctypes"),                                    # Windows: GetDriveTypeW, read-only
    ("pt_ghost_mkdir", "os.makedirs"), ("pt_ghost_mkdir", ".makedirs"),  # only after [y/n] -> Are you sure? (or the log/sandbox)
    ("pt_ghost_write", "open-write"), ("pt_ghost_log", "open-write"),  # same; the log stays on this PC
    ("pt_ghost_sim_open", "tempfile.mkdtemp"), ("pt_ghost_sim_close", "shutil.rmtree"), ("pt_ghost_sim_close", ".rmtree"),   # --simulate sandbox
    ("pt_ghost_selftest", "os.remove"),                                 # self-check: removes its own sandbox file
)
PT_LAUNCH_SKIP = ("unins", "uninstall", "setup", "install", "redist", "vcredist", "dxsetup", "crash", "report",
                  "helper", "updater", "update", "dotnet", "directx", "vc_", "oalinst", "cleanup", "config")
PT_LAUNCH_CHAPTER = r"(?i)(?:chapter|capitolo|cap|ch)[ _.-]?(\d{1,2})(?:[ _-]?(?:windows|win|mac|macos|linux))?"


