# ======================= GHOST (v0.0.2) =======================
# A second mode of the same shell. COBRA does not know any 'ghost' command; only 'Cobra switch to Ghost' opens it.
# Read-only by default: every write needs  [y/n] -> Are you sure? [y/n].  No exploit code, no payload, no PUP is ever made.
FLASHER_REDIRECT_URL = ""        # http://<PC_IP>:<port>/... of the PS3Xploit Flash Writer page YOU host. Empty = no redirect.
PT_GHOST_PORT = 8080
PT_GHOST_WAIT = 300              # seconds Ghost waits for the PS3 before it closes the server
PT_GHOST_PAGE = "Hi! Automatic mod compilation made by DreeMux - Made for gamers."
PT_GHOST_OUI = ("00:04:1F", "00:13:15", "00:15:C1", "00:19:C5", "00:1D:0D", "00:1E:A4", "00:24:8D",
                "28:0D:FC", "A8:E3:EE", "FC:0F:E6", "70:9E:29", "F8:D0:AC", "00:24:21", "3C:07:71")
PT_GHOST_MAGIC = b"SCEUF\x00\x00\x00"
PT_GHOST_SEED = (("Evilnat", "CFW"), ("Rebug", "CFW"), ("Habib", "CFW"), ("Ferrox", "CFW"))
# PS3HEN 3.6.0: (firmware, build, MD5 of PS3HEN.BIN) as listed on the project's release page. MD5 only: no SHA-256 is known.
PT_GHOST_HEN_BUILDS = (
    ("4.93", "CEX", "68b03e5cf88b8070735b3eb0d8151fd4"), ("4.92", "CEX", "413f6f847e826f974c3f58b037f037ff"),
    ("4.91", "CEX", "69f57aa3eb487d0fcfdc31937405a154"), ("4.90", "CEX", "bad0ad42314175ca0c704d8c4f7419e4"),
    ("4.89", "CEX", "a6258019b744847a239269d362eca1f5"), ("4.88", "CEX", "ac63c34b1630fe8e33a68986e2e99ad9"),
    ("4.87", "CEX", "1c48f07749cbad89f976ebc2cccd356f"), ("4.86", "CEX", "5d1dc51a0a50a76662ada1fcdb2b6a66"),
    ("4.85", "CEX", "80f957cf34a379fe6e0a168fd3139191"), ("4.84", "CEX", "e2e14a692a7201e07c3e5048e9851417"),
    ("4.83", "CEX", "28dcf26e7c3f3e9800527224715d5c76"), ("4.82", "CEX", "5ab70a3f61c13b61c1680e35604e71a9"),
    ("4.81", "CEX", "b0b06a13857052c5bec0e66c34912c0e"), ("4.80", "CEX", "84941ca5039d296b7926ab0e740329ac"),
    ("4.82", "DEX", "5c1001da3cde37be2ad7a5a81df025ff"), ("4.84", "DEX", "ac212c2a0554f9c38da68865a2e72ef3"),
)
# HFW stage. A PUP is accepted as HFW only if its firmware is one of these AND it is verified by hash.
PT_GHOST_HFW_FW = ("4.90", "4.91", "4.93")
# (firmware, MD5, label): the MD5 of the HFW PUP the author installed on his own console (not an official list).
# Add your own verified HFW builds to known_mods.json with "type": "HFW".
PT_GHOST_HFW_KNOWN = (("4.93", "d5b1f953972d0fbbba5981181d5dd086", "HFW 4.93.1"),)
PT_GHOST_TUT_HFW = (
    "How to install the HFW on the PS3:",
    "  1. Plug the USB drive into the PS3.",
    "  2. Settings > System Update > Update via Storage Media.",
    "  3. If the update shows up, select it, confirm, and do NOT turn the console off until it restarts.",
    "  4. Back on the PC run: ghost inject patch",
)
PT_GHOST_TUT_CFW = (
    "How to install the CFW on the PS3:",
    "  1. Plug the USB drive (with the verified CFW PS3UPDAT.PUP) into the PS3.",
    "  2. Settings > System Update > Update via Storage Media.",
    "  3. If the update shows up, select it, confirm, and do NOT turn the console off until it restarts.",
)
PT_GHOST_IPV4 = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}"
# Test fixtures for --simulate only (documentation range 192.0.2.0/24, made-up MACs). Nothing here is real data.
PT_GHOST_SIM = {
    "pc_ip": "192.0.2.10", "ps3_ip": "192.0.2.20", "client_ip": "127.0.0.1",
    "arp": "  192.0.2.1     02-00-00-00-00-01     dynamic\n  192.0.2.20    00-19-c5-00-00-01     dynamic\n"
           "  192.0.2.30    02-00-00-00-00-30     dynamic\n",
    "ua": "Mozilla/5.0 (PLAYSTATION 3 4.82) AppleWebKit/531.22.8 (KHTML, like Gecko)",
}
PT_GHOST = {"on": False, "simulate": False, "ask": None, "root": None, "logdir": None, "usb": None, "port": PT_GHOST_PORT,
            "wait": PT_GHOST_WAIT, "ps3": None, "afw": None, "model": None, "minver": None, "fw": None, "sim_dir": None, "stage": None}


# ---------------- small helpers ----------------
def pt_ghost_say(msg, colore=GREEN):
    out("GHOST: " + msg, colore)


def pt_ghost_base():
    return ("GHOST " if PT_GHOST["on"] else "PS ") + os.getcwd() + "> "


def pt_ghost_ask(prompt_text):
    ask = PT_GHOST["ask"]
    if ask is None:
        try:
            return input(prompt_text).strip()
        except EOFError:
            return ""
    try:
        ans = str(ask(prompt_text)).strip()
    except (StopIteration, EOFError):
        ans = ""
    out(prompt_text + ans)
    return ans


def pt_ghost_confirm(question):
    """Two answers, both 'y': [y/n] then Are you sure? [y/n]. Anything else cancels."""
    if pt_ghost_ask(question + " [y/n] ").lower() != "y":
        return False
    return pt_ghost_ask("Are you sure? [y/n] ").lower() == "y"


def pt_ghost_ver(s):
    s = str(s or "").strip()
    return tuple(int(x) for x in s.split(".")) if re.fullmatch(r"\d+(?:\.\d+){0,3}", s) else None


def pt_ghost_mkdir(path):
    os.makedirs(path, exist_ok=True)


def pt_ghost_write(path, data):
    with open(path, "wb") as f:
        f.write(data)


def pt_ghost_log(msg):
    """The log stays on this PC (phetarc_update/ghost.log)."""
    try:
        d = PT_GHOST["logdir"] or pt_upd_dir()
        pt_ghost_mkdir(d)
        with open(os.path.join(d, "ghost.log"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  {pt_upd_clean(msg, 600)}\n")
    except OSError:
        pass


def pt_ghost_run(args, timeout):
    try:
        return subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


# ---------------- simulation sandbox ----------------
def pt_ghost_sim_open():
    """--simulate: a temporary folder with a fake USB drive and a header-only fixture PUP (no Sony data)."""
    import tempfile
    d = tempfile.mkdtemp(prefix="phetarc_ghost_sim_")
    usb = os.path.join(d, "usb")
    pt_ghost_mkdir(os.path.join(usb, "PS3", "UPDATE"))
    pt_ghost_mkdir(os.path.join(d, "root"))
    pt_ghost_write(os.path.join(usb, "PS3", "UPDATE", "PS3UPDAT.PUP"), pt_ghost_pup_bytes(b"SIMULATION FIXTURE"))
    PT_GHOST.update(simulate=True, sim_dir=d, root=os.path.join(d, "root"), logdir=os.path.join(d, "root"),
                    usb=[usb], port=PT_GHOST["port"])
    return d


def pt_ghost_sim_close():
    d = PT_GHOST.get("sim_dir")
    if d:
        shutil.rmtree(d, ignore_errors=True)
    PT_GHOST.update(sim_dir=None, root=None, logdir=None, usb=None)


def pt_ghost_pup_bytes(payload, magic=PT_GHOST_MAGIC, files=1, version=None):
    """A synthetic PUP header (public layout: magic, version, image version, file count, header length, data length)
    plus a payload. Used only by --simulate and the tests; it is NOT a firmware.
    version="4.93" adds a version.txt entry (id 0x100) as the first file of the table."""
    hl = 0x30 + 0x20 * files
    table = b"\x00" * (hl - 0x30)
    if version is not None:
        vtxt = (str(version) + "\n").encode("ascii")
        table = struct.pack(">4Q", 0x100, hl, len(vtxt), 0) + table[0x20:]
        payload = vtxt + payload
    return magic + struct.pack(">5Q", 1, 1, files, hl, len(payload)) + table + payload


def pt_ghost_init(argv):
    if "--simulate" in argv:
        PT_GHOST["simulate"] = True


def pt_ghost_close():
    if PT_GHOST.get("sim_dir"):
        pt_ghost_sim_close()


# ---------------- CECH compatibility (deterministic) ----------------
def check_cech_compatibility(model_code, factory_minver=None):
    raw = re.sub(r"[\s_]", "", str(model_code or "")).upper()
    r = {"model": raw, "known": False, "family": "", "group": "", "memory": "unknown", "cfw": False, "hen": False,
         "mode": "unknown", "possible": False, "reason": "model not in the table (unknown)"}
    fat = re.fullmatch(r"CECH-?([A-Z])\d{2}[A-Z]?", raw)
    slim = re.fullmatch(r"CECH-?(\d{2})\d{2}[A-Z]{0,2}", raw)
    if fat and "A" <= fat.group(1) <= "Q":
        nand = fat.group(1) <= "G"
        r.update(known=True, family="Fat", group="FAT_NAND" if nand else "FAT_NOR", memory="NAND" if nand else "NOR",
                 cfw=True, hen=True, mode="Full CFW", possible=True,
                 reason=f"Fat model, {'NAND' if nand else 'NOR'} flash: Full CFW possible")
    elif slim and slim.group(1) in ("20", "21"):
        r.update(known=True, family="Slim", group="SLIM_20_21", memory="NOR", cfw=True, hen=True, mode="Full CFW",
                 possible=True, reason="Slim 20xx/21xx, NOR flash: Full CFW possible")
    elif slim and slim.group(1) == "25":
        mv = pt_ghost_ver(factory_minver)
        r.update(known=True, family="Slim", group="SLIM_25", memory="NOR", hen=True)
        if mv is None:
            r.update(cfw=None, mode="minver check", reason="Slim 25xx: CFW only if the factory minver is 3.56 or lower; minver unknown")
        elif mv <= (3, 56):
            r.update(cfw=True, mode="Full CFW", possible=True, reason=f"Slim 25xx: factory minver {factory_minver} <= 3.56, Full CFW possible")
        else:
            r.update(mode="HEN only", reason=f"Slim 25xx: factory minver {factory_minver} > 3.56, no Full CFW")
    elif slim and slim.group(1) in ("30", "40", "42", "43"):
        sup = slim.group(1) != "30"
        r.update(known=True, family="Super Slim" if sup else "Slim", group="SUPER_SLIM" if sup else "SLIM_30", hen=True,
                 mode="HEN only", reason=f"{'Super Slim' if sup else 'Slim'} {slim.group(1)}xx (metldr2): HEN only, no Full CFW")
    return r


# ---------------- known_mods.json ----------------
def pt_ghost_mods_path():
    return os.path.join(PT_GHOST["root"] or os.path.dirname(os.path.abspath(__file__)), "known_mods.json")


def pt_ghost_mods_seed():
    seed = [{"name": n, "version": "", "firmware": "", "type": t, "build": "", "sha256": "", "md5": "", "supported_groups": [],
             "preferred": False, "verified": False} for n, t in PT_GHOST_SEED]
    return seed + [{"name": "PS3HEN", "version": "3.6.0", "firmware": fw, "type": "HEN", "build": b, "sha256": "", "md5": m,
                    "supported_groups": [], "preferred": False, "verified": False} for fw, b, m in PT_GHOST_HEN_BUILDS]


def pt_ghost_mods_clean(raw):
    res = []
    for e in raw if isinstance(raw, list) else []:
        if not isinstance(e, dict) or not isinstance(e.get("name"), str) or not e["name"].strip():
            continue
        h256 = str(e.get("sha256") or "").strip().lower()
        h5 = str(e.get("md5") or "").strip().lower()
        fw = str(e.get("firmware") or "").strip()
        res.append({"name": e["name"].strip(), "version": str(e.get("version") or "").strip(),
                    "firmware": fw if pt_ghost_ver(fw) else "",
                    "type": str(e.get("type")).upper() if str(e.get("type")).upper() in ("HEN", "HFW") else "CFW",
                    "build": str(e.get("build") or "").upper() if str(e.get("build") or "").upper() in ("CEX", "DEX", "PEX") else "",
                    "sha256": h256 if re.fullmatch(r"[0-9a-f]{64}", h256) else "",
                    "md5": h5 if re.fullmatch(r"[0-9a-f]{32}", h5) else "",
                    "supported_groups": [str(g) for g in e.get("supported_groups") or [] if isinstance(g, str)],
                    "preferred": e.get("preferred") is True, "verified": e.get("verified") is True})
    return res


def pt_ghost_mods_load(create=False):
    """(mods, status). Missing file: the built-in seed (empty hashes, so nothing can be identified); create=True asks twice, then saves it."""
    path = pt_ghost_mods_path()
    if os.path.isfile(path):
        try:
            with open(path, encoding="utf-8") as f:
                return pt_ghost_mods_clean(json.load(f)), "ok"
        except (OSError, ValueError) as e:
            return pt_ghost_mods_seed(), f"unreadable ({type(e).__name__}): using the empty seed"
    mods = pt_ghost_mods_seed()
    if create and pt_ghost_confirm(f"known_mods.json is missing. Create it next to all_process ({safe(path)})?"):
        try:
            pt_ghost_write(path, (json.dumps(mods, indent=2) + "\n").encode("utf-8"))
            pt_ghost_log("known_mods.json created (seed, empty hashes)")
            return mods, "created"
        except OSError as e:
            return mods, f"could not be created ({e})"
    return mods, "missing: using the empty seed (nothing is written)"


def pt_ghost_identify(sha, md5, mods):
    """('ok', entry) | ('unknown', None) | ('conflict', text). Only entries with BOTH hashes filled can identify a file."""
    elig = [e for e in mods if e["sha256"] and e["md5"]]
    a = [e for e in elig if e["sha256"] == sha]
    b = [e for e in elig if e["md5"] == md5]
    if not a and not b:
        return "unknown", None
    if len(a) == 1 and len(b) == 1 and a[0] is b[0]:
        return "ok", a[0]
    return "conflict", "SHA-256 and MD5 do not point to the same known_mods.json entry"


def pt_ghost_label(e):
    base = re.sub(r"\s+", " ", f"{e['name']} {e['version']}").strip()
    return base + (f" (firmware {e['firmware']} {e['build']})".replace(" )", ")") if e.get("firmware") else "")


def pt_ghost_recommend(mods, comp):
    """Deterministic. CFW-capable model: preferred, else highest version, else list all and recommend none.
    Otherwise the preferred HEN entry, else the first HEN entry, else nothing."""
    if not comp["possible"]:
        return pt_ghost_hen_pick(mods, PT_GHOST.get("fw") or (PT_GHOST.get("afw") or {}).get("fw"))
    ok = [e for e in mods if e["type"] == "CFW" and (not e["supported_groups"] or comp["group"] in e["supported_groups"])]
    pref = [e for e in ok if e["preferred"]]
    if pref:
        return {"kind": "cfw", "entry": pref[0], "list": ok}
    ranked = sorted((e for e in ok if pt_ghost_ver(e["version"])), key=lambda e: pt_ghost_ver(e["version"]), reverse=True)
    if ranked and not [e for e in ranked[1:] if pt_ghost_ver(e["version"]) == pt_ghost_ver(ranked[0]["version"])]:
        return {"kind": "cfw", "entry": ranked[0], "list": ok}
    return {"kind": "cfw", "entry": None, "list": ok}


def pt_ghost_hen_pick(mods, fw=None):
    """HEN: the preferred entry; else the CEX build for the console firmware; else the only HEN entry; else none."""
    hens = [e for e in mods if e["type"] == "HEN"]
    pick = next((e for e in hens if e["preferred"]), None)
    if pick is None and fw:
        same = [e for e in hens if e["firmware"] == fw]
        same = [e for e in same if e["build"] != "DEX"] or same
        pick = same[0] if len(same) == 1 or (same and same[0]["build"] == "CEX") else None
    if pick is None and len(hens) == 1:
        pick = hens[0]
    return {"kind": "hen", "entry": pick, "list": hens}


def pt_ghost_hen_text(rec):
    if rec["entry"]:
        return f"Recommended: HEN {pt_ghost_label(rec['entry'])}"
    if rec["list"]:
        return f"Recommended: HEN {rec['list'][0]['name']} (firmware unknown: pick the build for your console firmware, or run 'ghost get -AFW PS3')"
    return "No recommendation available"


def pt_ghost_fw_get():
    """Console firmware: from -AFW, else asked (Enter = unknown)."""
    if PT_GHOST.get("fw") is None:
        known = (PT_GHOST.get("afw") or {}).get("fw") or ""
        PT_GHOST["fw"] = known or pt_ghost_ask("Console firmware, e.g. 4.82 (Enter if unknown): ")
        if not pt_ghost_ver(PT_GHOST["fw"]):
            PT_GHOST["fw"] = ""
    return PT_GHOST["fw"]


def pt_ghost_find_bin(root, depth=3):
    """PS3HEN.BIN anywhere on the USB (case-insensitive, 3 levels deep), or None."""
    base = os.path.abspath(root)
    for dirpath, dirs, files in os.walk(base):
        if dirpath[len(base):].count(os.sep) >= depth:
            dirs[:] = []
        hit = next((f for f in sorted(files) if f.lower() == "ps3hen.bin"), None)
        if hit:
            return os.path.join(dirpath, hit)
    return None


# ---------------- the PUP on the USB ----------------
def pt_ghost_ci(base, *names):
    """Case-insensitive path walk (FAT drives); None when something is missing."""
    cur = base
    for n in names:
        try:
            hit = next((x for x in os.listdir(cur) if x.lower() == n.lower()), None)
        except OSError:
            return None
        if hit is None:
            return None
        cur = os.path.join(cur, hit)
    return cur


def pt_ghost_pup_check(path):
    """(ok, why): magic at 0x00 and a plausible size (the file holds at least header length + data length)."""
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(0x30)
    except OSError as e:
        return False, f"cannot be read ({e})"
    if len(head) < 0x30 or head[:8] != PT_GHOST_MAGIC:
        return False, "header is not SCEUF (not a PUP, or corrupt)"
    count, hl, dl = struct.unpack(">3Q", head[0x18:0x30])
    if count < 1 or hl < 0x30 + 0x20 * count or size < hl + dl:
        return False, f"implausible size: file {size} bytes, header says {hl + dl}"
    return True, f"SCEUF header OK, {count} file(s), {size} bytes"


def pt_ghost_hashes(path):
    sha, md5 = hashlib.sha256(), hashlib.md5()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            sha.update(chunk)
            md5.update(chunk)
    return sha.hexdigest(), md5.hexdigest()


def pt_ghost_model_get():
    if PT_GHOST["model"]:
        return PT_GHOST["model"], PT_GHOST["minver"]
    m = pt_ghost_ask("Console model code from its label (e.g. CECHA01 or CECH-2504A): ")
    c = check_cech_compatibility(m)
    mv = None
    if c["known"] and c["group"] == "SLIM_25":
        mv = pt_ghost_ask("Factory minimum firmware (minver), e.g. 3.56 (Enter if unknown): ") or None
    PT_GHOST["model"], PT_GHOST["minver"] = m, mv
    return m, mv


def pt_ghost_compat_lines(comp):
    out(f"Model: {comp['model'] or 'unknown'}   Family: {comp['family'] or 'unknown'}   Memory: {comp['memory']}", TEXT)
    out(f"Mode: {comp['mode']}", TEXT)


def verify_usb_pup(usb_root, model=None, minver=None, mods=None, target="CFW"):
    """Shared by 'ghost control -usb' and 'ghost inject trigger'. Prints, never writes. Returns a dict (res['valid'])."""
    res = {"valid": False, "failed": [], "sha256": "", "md5": "", "detected": "", "compat": None, "recommend": None}
    if mods is None:
        mods = pt_ghost_mods_load()[0]
    hen = str(target).upper() == "HEN"

    def end(ok=None):
        res["valid"] = (not res["failed"]) if ok is None else ok
        if not hen:
            out("USB UPDATE: VALID" if res["valid"] else "USB UPDATE: NOT VALID", GREEN if res["valid"] else RED)
            if res["failed"]:
                out("  failed: " + "; ".join(res["failed"]), RED)
        return res

    def fail(why):
        res["failed"].append(why)
        return end(False)

    claim_entry, detected = None, None
    if not hen:
        pup = pt_ghost_ci(usb_root, "PS3", "UPDATE", "PS3UPDAT.PUP")
        if not pup or not os.path.isfile(pup):
            out(f"Missing: /PS3/UPDATE/PS3UPDAT.PUP on {safe(usb_root)}. Copy the PUP there yourself (Ghost never creates or modifies one).", RED)
            return fail("PS3UPDAT.PUP not found")
        ok, why = pt_ghost_pup_check(pup)
        out(f"PUP header: {why}", GREEN if ok else RED)
        if not ok:
            return fail("PUP header/size")
        try:
            res["sha256"], res["md5"] = pt_ghost_hashes(pup)
        except OSError as e:
            return fail(f"cannot hash the file ({e})")
        out(f"SHA-256: {res['sha256']}", TEXT)
        out(f"MD5:     {res['md5']}", TEXT)
        es = pt_ghost_ask("Expected SHA-256 (Enter to skip): ").lower()
        em = pt_ghost_ask("Expected MD5 (Enter to skip): ").lower()
        cl = pt_ghost_ask("Which mod do you think this is? name [version] (Enter to skip): ")
        if cl:
            parts = cl.split()
            claim_entry = next((e for e in mods if e["name"].lower() == parts[0].lower() and e["sha256"] and e["md5"]
                                and (len(parts) < 2 or e["version"] == parts[1])), None)
            if claim_entry and not es and not em:
                es, em = claim_entry["sha256"], claim_entry["md5"]
        bad = False
        for label, exp, got, n in (("SHA-256", es, res["sha256"], 64), ("MD5", em, res["md5"], 32)):
            if not exp:
                out(f"{label}: NOT CHECKED (no expected value)", PT_SEC_A)
            elif not re.fullmatch(r"[0-9a-f]{%d}" % n, exp):
                out(f"{label}: MISMATCH (expected value is not {n} hex characters)", RED)
                bad = True
            else:
                out(f"{label}: {'MATCH' if exp == got else 'MISMATCH'}", GREEN if exp == got else RED)
                bad = bad or exp != got
        if bad:
            return fail("hash mismatch")
        kind, hit = pt_ghost_identify(res["sha256"], res["md5"], mods)
        if kind == "conflict":
            out("Hashes point to different known_mods.json entries (or only one of them matches).", RED)
            return fail("hashes do not agree with known_mods.json")
        if kind == "ok":
            detected = hit
            res["detected"] = re.sub(r"\s+", " ", f"{hit['type']} {hit['name']} {hit['version']} {hit['build']}").strip()
            out(f"Detected: {res['detected']} (identified by hash)", GREEN)
            if claim_entry is None and cl:
                out(f"Your claim '{safe(cl)}': not verified by an entry; the hash decides.", PT_SEC_A)
            elif claim_entry is not None and claim_entry is not hit:
                out(f"Your claim '{safe(cl)}' does not match what the hashes identify.", RED)
                return fail("claim differs from the identified file")
        else:
            res["detected"] = "UNKNOWN"
            out("Detected: UNKNOWN (not in known_mods.json)", PT_SEC_A)
            if cl:
                out(f"Your claim: '{safe(cl)}' - not verified", PT_SEC_A)
            if pt_ghost_ask("Are you sure? [y/n] ").lower() != "y":
                return fail("unknown file not accepted")
    if model is None:
        model, minver = pt_ghost_model_get()
    comp = check_cech_compatibility(model, minver)
    res["compat"] = comp
    pt_ghost_compat_lines(comp)
    if hen:
        out(f"HEN: {'POSSIBLE - the table has no HEN restriction for this model' if comp['known'] else 'NOT POSSIBLE - ' + comp['reason']}",
            GREEN if comp["known"] else RED)
        fw = pt_ghost_fw_get() if comp["known"] else ""
        res["fw"], res["hen_entry"] = fw, None
        binp = pt_ghost_find_bin(usb_root) if comp["known"] else None
        if binp:
            sha, md5 = pt_ghost_hashes(binp)
            out(f"PS3HEN.BIN found: {safe(binp)}", TEXT)
            out(f"SHA-256: {sha}", TEXT)
            out(f"MD5:     {md5}", TEXT)
            hits = [e for e in mods if e["type"] == "HEN" and e["md5"] and e["md5"] == md5]
            if hits:
                res["hen_entry"] = hits[0]
                out(f"Detected: HEN {pt_ghost_label(hits[0])} (identified by MD5 only: known_mods.json holds no SHA-256 for it)", GREEN)
                out("MD5 finds a damaged or wrong file; it cannot prove the file is authentic.", GRAY)
                if fw and hits[0]["firmware"] and hits[0]["firmware"] != fw:
                    out(f"This PS3HEN.BIN is for firmware {hits[0]['firmware']}, the console has {fw}.", RED)
                    return fail("PS3HEN.BIN is for another firmware")
            else:
                out("Detected: UNKNOWN (not in known_mods.json)", PT_SEC_A)
                if pt_ghost_ask("Are you sure? [y/n] ").lower() != "y":
                    return fail("unknown PS3HEN.BIN not accepted")
        elif comp["known"]:
            out("PS3HEN.BIN not found on the USB: file check skipped (HEN needs no PUP).", GRAY)
        rec = pt_ghost_hen_pick(mods, fw)
        res["recommend"] = rec
        out(pt_ghost_hen_text(rec), TEXT)
        return end(comp["known"] and not res["failed"])
    out(f"Compatibility: {'POSSIBLE' if comp['possible'] else 'NOT POSSIBLE'} - {comp['reason']}", GREEN if comp["possible"] else RED)
    rec = pt_ghost_recommend(mods, comp)
    res["recommend"] = rec
    if not comp["possible"]:
        out("CFW not compatible with this console. " + pt_ghost_hen_text(rec), PT_SEC_A)
        return fail("CFW not possible for this model")
    if rec["entry"] is None:
        out("No single recommendation. Candidates: " + (", ".join(pt_ghost_label(e) for e in rec["list"]) or "none in known_mods.json"), PT_SEC_A)
    elif detected is not None and detected is rec["entry"]:
        out(f"{pt_ghost_label(detected)} - recommended for this console.", GREEN)
    elif detected is not None:
        out(f"{pt_ghost_label(detected)} - possible, but not the best choice.", PT_SEC_A)
        out(f"Recommended CFW: {pt_ghost_label(rec['entry'])}.", GREEN)
    else:
        out(f"Recommended CFW: {pt_ghost_label(rec['entry'])}.", GREEN)
    return end()


def pt_ghost_pup_version(path):
    """Firmware version text from version.txt (entry id 0x100 of the PUP file table), e.g. "4.93"; "" when unreadable."""
    try:
        with open(path, "rb") as f:
            head = f.read(0x30)
            if len(head) < 0x30 or head[:8] != PT_GHOST_MAGIC:
                return ""
            count = struct.unpack(">Q", head[0x18:0x20])[0]
            if count < 1 or count > 64:
                return ""
            for i in range(count):
                f.seek(0x30 + 0x20 * i)
                ent = f.read(0x20)
                if len(ent) < 0x20:
                    return ""
                eid, off, ln, _pad = struct.unpack(">4Q", ent)
                if eid == 0x100 and 0 < ln <= 64:
                    f.seek(off)
                    m = re.search(rb"\d{1,2}\.\d{2}", f.read(ln))
                    return m.group(0).decode("ascii") if m else ""
    except (OSError, struct.error):
        return ""
    return ""


def verify_usb_hfw(usb_root, mods=None):
    """'ghost check -usbN hfw': strictly read-only. VALID only if the PUP header is sane, its firmware is in
    PT_GHOST_HFW_FW and it is verified by hash (known HFW entry, or expected hashes you typed that both match)."""
    res = {"valid": False, "failed": [], "sha256": "", "md5": "", "fw": "", "detected": ""}
    if mods is None:
        mods = pt_ghost_mods_load()[0]

    def end():
        res["valid"] = not res["failed"]
        out("USB HFW: VALID" if res["valid"] else "USB HFW: NOT VALID", GREEN if res["valid"] else RED)
        if res["failed"]:
            out("  failed: " + "; ".join(res["failed"]), RED)
        return res

    def fail(why):
        res["failed"].append(why)
        return end()

    pup = pt_ghost_ci(usb_root, "PS3", "UPDATE", "PS3UPDAT.PUP")
    if not pup or not os.path.isfile(pup):
        out(f"Missing: /PS3/UPDATE/PS3UPDAT.PUP on {safe(usb_root)}. Copy the HFW PUP there yourself (Ghost never creates or modifies one).", RED)
        return fail("PS3UPDAT.PUP not found")
    ok, why = pt_ghost_pup_check(pup)
    out(f"PUP header: {why}", GREEN if ok else RED)
    if not ok:
        return fail("PUP header/size")
    fw = pt_ghost_pup_version(pup)
    res["fw"] = fw
    if not fw:
        out("Firmware: cannot read version.txt from the PUP.", RED)
        return fail("firmware version not readable")
    okfw = fw in PT_GHOST_HFW_FW
    out(f"Firmware in the PUP: {fw} ({'accepted' if okfw else 'NOT accepted'}; HFW must be " + " / ".join(PT_GHOST_HFW_FW) + ")",
        GREEN if okfw else RED)
    if not okfw:
        return fail(f"firmware {fw} is not one of " + "/".join(PT_GHOST_HFW_FW))
    try:
        res["sha256"], res["md5"] = pt_ghost_hashes(pup)
    except OSError as e:
        return fail(f"cannot hash the file ({e})")
    out(f"SHA-256: {res['sha256']}", TEXT)
    out(f"MD5:     {res['md5']}", TEXT)
    es = pt_ghost_ask("Expected SHA-256 (Enter to skip): ").lower()
    em = pt_ghost_ask("Expected MD5 (Enter to skip): ").lower()
    bad, both = False, True
    for label, exp, got, n in (("SHA-256", es, res["sha256"], 64), ("MD5", em, res["md5"], 32)):
        if not exp:
            out(f"{label}: NOT CHECKED (no expected value)", PT_SEC_A)
            both = False
        elif not re.fullmatch(r"[0-9a-f]{%d}" % n, exp):
            out(f"{label}: MISMATCH (expected value is not {n} hex characters)", RED)
            bad = True
        else:
            out(f"{label}: {'MATCH' if exp == got else 'MISMATCH'}", GREEN if exp == got else RED)
            bad = bad or exp != got
    if bad:
        return fail("hash mismatch")
    known = [(e["firmware"], e["md5"], e["sha256"], pt_ghost_label(e)) for e in mods if e["type"] == "HFW" and e["md5"]]
    known += [(f, m, "", lab) for f, m, lab in PT_GHOST_HFW_KNOWN]
    hit = next((k for k in known if k[1] == res["md5"]), None)
    if hit:
        if hit[2] and hit[2] != res["sha256"]:
            out("The MD5 is a known HFW but the SHA-256 differs from the one on file.", RED)
            return fail("SHA-256 does not agree with the known HFW")
        if hit[0] and hit[0] != fw:
            out(f"Known HFW is for firmware {hit[0]}, but the PUP says {fw}.", RED)
            return fail("firmware differs from the known HFW")
        res["detected"] = hit[3]
        out(f"Detected: {hit[3]} (identified by MD5{' + SHA-256' if hit[2] else ' only'})", GREEN)
        if not hit[2]:
            out("MD5 finds a damaged or wrong file; it cannot prove the file is authentic.", GRAY)
    elif both:
        res["detected"] = "verified by the hashes you typed"
        out("Not in the known HFW list, but both hashes you typed match this file.", PT_SEC_A)
    else:
        res["detected"] = "UNKNOWN"
        out("Detected: UNKNOWN (not a known HFW, and no pair of expected hashes to prove it)", RED)
        return fail("HFW not verified")
    return end()


# ---------------- network: PC, sweep, ARP, PS3 ----------------
def pt_ghost_local_ip():
    if PT_GHOST["simulate"]:
        return PT_GHOST_SIM["pc_ip"]
    import socket
    ip = ""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))              # UDP connect sends nothing; it only picks the outgoing interface
        ip = s.getsockname()[0]
    except OSError:
        ip = ""
    finally:
        s.close()
    if not ip or ip.startswith("127."):
        try:
            ip = socket.gethostbyname(socket.gethostname())
        except OSError:
            ip = ""
    return ip if re.fullmatch(PT_GHOST_IPV4, ip) and not ip.startswith("127.") else ""


def pt_ghost_ping(ip):
    args = ["ping", "-n", "1", "-w", "200", ip] if os.name == "nt" else ["ping", "-c", "1", "-W", "1", ip]
    r = pt_ghost_run(args, 4)
    return bool(r and r.returncode == 0)


def pt_ghost_sweep(base):
    todo = queue.Queue()
    for i in range(1, 255):
        todo.put(f"{base}.{i}")

    def work():
        while True:
            try:
                ip = todo.get_nowait()
            except queue.Empty:
                return
            pt_ghost_ping(ip)
    ts = [threading.Thread(target=work, daemon=True) for _ in range(48)]
    for t in ts:
        t.start()
    for t in ts:
        t.join()


def pt_ghost_arp_text():
    if PT_GHOST["simulate"]:
        return PT_GHOST_SIM["arp"]
    r = pt_ghost_run(["arp", "-a"], 10)
    if r and r.returncode == 0 and r.stdout.strip():
        return r.stdout
    try:
        with open("/proc/net/arp", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def pt_ghost_arp_parse(text):
    rows = []
    for line in str(text).splitlines():
        m = re.search(r"(%s)\b.*?([0-9a-fA-F]{2}(?:[:-][0-9a-fA-F]{2}){5})" % PT_GHOST_IPV4, line)
        if m:
            mac = m.group(2).upper().replace("-", ":")
            if mac not in ("00:00:00:00:00:00", "FF:FF:FF:FF:FF:FF") and (m.group(1), mac) not in rows:
                rows.append((m.group(1), mac))
    return rows


def pt_ghost_sony(rows, base):
    return sorted(((ip, mac) for ip, mac in rows if ip.startswith(base + ".") and mac[:8] in PT_GHOST_OUI),
                  key=lambda r: int(r[0].rsplit(".", 1)[1]))


def pt_ghost_get_ip():
    """ghost get -ip PS3: read-only. Returns the list of (ip, mac) of Sony devices in the /24."""
    ip = pt_ghost_local_ip()
    if not ip:
        pt_ghost_say("cannot find this PC's local IP (no network?).", RED)
        return []
    base = ip.rsplit(".", 1)[0]
    pt_ghost_say(f"PC {ip}   subnet {base}.0/24")
    if PT_GHOST["simulate"]:
        pt_ghost_say("[SIMULATED] no ping sweep, fixture ARP table.", PT_SEC_A)
    else:
        pt_ghost_say("ping sweep of 254 addresses (read-only)...")
        pt_ghost_sweep(base)
    found = pt_ghost_sony(pt_ghost_arp_parse(pt_ghost_arp_text()), base)
    if not found:
        pt_ghost_say("no Sony device found in the ARP table. Is the PS3 on and on this network?", RED)
        return []
    for ip_, mac in found:
        out(f"  {ip_.ljust(16)}{mac}", TEXT)
    pt_ghost_say("Sony OUI match: it is a Sony device, not proof that it is a PS3.", GRAY)
    if len(found) == 1:
        PT_GHOST["ps3"] = {"ip": found[0][0], "mac": found[0][1]}
    return found


def pt_ghost_ps3_pick():
    if not PT_GHOST["ps3"]:
        found = pt_ghost_get_ip()
        if len(found) > 1:
            n = pt_ghost_ask(f"Which one is the PS3? [1-{len(found)}]: ")
            if n.isdigit() and 1 <= int(n) <= len(found):
                PT_GHOST["ps3"] = {"ip": found[int(n) - 1][0], "mac": found[int(n) - 1][1]}
    return PT_GHOST["ps3"]


def pt_ghost_http_get(url, ua="Phetarc-Ghost", timeout=3):
    """GET only, no proxy. Returns (status, text, why) where why is '', 'refused' or 'unreachable'."""
    import urllib.error
    import urllib.request
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(url, headers={"User-Agent": ua}, method="GET")
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read(65536).decode("utf-8", "replace"), ""
    except urllib.error.HTTPError as e:
        return e.code, "", ""
    except urllib.error.URLError as e:
        return None, "", "refused" if isinstance(e.reason, ConnectionRefusedError) else "unreachable"
    except (OSError, ValueError):
        return None, "", "unreachable"


def pt_ghost_ua_parse(ua):
    fw = re.search(r"PLAYSTATION 3[ ;]+(\d+\.\d+)", str(ua))
    wk = re.search(r"AppleWebKit/([\d.]+)", str(ua))
    return fw.group(1) if fw else "", wk.group(1) if wk else ""


def pt_ghost_state_new(allowed):
    return {"allowed": allowed, "ev": threading.Event(), "ua": "", "ip": "", "ready": False, "redirect": "", "hits": 0}


def pt_ghost_html_redirect(url):
    return ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Ghost</title>'
            f'<meta http-equiv="refresh" content="0; url={url}"></head><body>'
            f'<script>window.location.replace("{url}");</script></body></html>')


def pt_ghost_server_open(state, bind, port):
    """Temporary HTTP server (GET only). Only state['allowed'] is served; everybody else gets 403."""
    import http.server

    class Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, ctype):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.client_address[0] != state["allowed"]:
                self.reply(403, "forbidden", "text/plain; charset=utf-8")
                return
            path = self.path.split("?", 1)[0]
            if path == "/":
                state["hits"] += 1
                state["ua"], state["ip"] = self.headers.get("User-Agent", "")[:300], self.client_address[0]
                state["ev"].set()
                if state["ready"] and state["redirect"]:
                    self.reply(200, pt_ghost_html_redirect(state["redirect"]), "text/html; charset=utf-8")
                else:
                    self.reply(200, '<!DOCTYPE html><html><head><meta charset="utf-8"><title>Ghost</title></head><body><p>'
                               + PT_GHOST_PAGE + "</p></body></html>", "text/html; charset=utf-8")
            elif path == "/status":
                st = "ready" if state["ready"] else "connected" if state["ev"].is_set() else "waiting"
                self.reply(200, json.dumps({"state": st, "version": "0.0.2"}), "application/json")
            elif path == "/ready":
                self.reply(200, json.dumps({"ready": bool(state["ready"])}), "application/json")
            else:
                self.reply(404, "not found", "text/plain; charset=utf-8")
    srv = http.server.ThreadingHTTPServer((bind, port), Handler)
    threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.2}, daemon=True).start()
    return srv


def pt_ghost_server_close(srv):
    if srv is not None:
        try:
            srv.shutdown()
            srv.server_close()
        except OSError:
            pass


def pt_ghost_sim_client(srv_port, hits=1):
    """--simulate: a pretend PS3 browser on this PC (127.0.0.1)."""
    def go():
        time.sleep(0.3)
        for _ in range(hits):
            pt_ghost_http_get(f"http://127.0.0.1:{srv_port}/", PT_GHOST_SIM["ua"])
            time.sleep(0.3)
    threading.Thread(target=go, daemon=True).start()


def pt_ghost_serve(state):
    """Open the server on the PC IP, or None (with the reason printed) on a port conflict."""
    bind = "127.0.0.1" if PT_GHOST["simulate"] else "0.0.0.0"
    try:
        return pt_ghost_server_open(state, bind, PT_GHOST["port"])
    except OSError as e:
        pt_ghost_say(f"port {PT_GHOST['port']} is not available ({e}). Not started.", RED)
        return None


def pt_ghost_wait(state, hits=1):
    """Wait for the PS3 (Ctrl+C cancels). True when it connected."""
    t0 = time.time()
    try:
        while state["hits"] < hits and time.time() - t0 < PT_GHOST["wait"]:
            time.sleep(0.1)
    except KeyboardInterrupt:
        pt_ghost_say("cancelled.", PT_SEC_A)
        return False
    return state["hits"] >= hits


def pt_ghost_afw():
    """ghost get -AFW PS3: GET-only check of port 80; OFW: a temporary server on 8080 reads the User-Agent."""
    ps3 = pt_ghost_ps3_pick()
    if not ps3:
        return None
    info = {"ip": ps3["ip"], "mac": ps3["mac"], "fw": "", "webkit": "", "source": ""}
    if PT_GHOST["simulate"]:
        st, text, why = None, "", "refused"
        pt_ghost_say("[SIMULATED] port 80 closed (pretend OFW).", PT_SEC_A)
    else:
        st, text, why = pt_ghost_http_get(f"http://{ps3['ip']}/cpursx.ps3")
    if st == 200 and text:
        m = re.search(r"(?i)firmware\s*[:=]?\s*(?:<[^>]*>\s*)*(\d\.\d{2})", text)
        info.update(fw=m.group(1) if m else "", source="port 80 /cpursx.ps3 (CFW/webMAN)")
        pt_ghost_say("port 80 answers: custom firmware page found." if m else "port 80 answers, but no firmware field was found in it.")
    elif why == "refused" or st is not None:
        pt_ghost_say("port 80 is closed: probably OFW. Temporary server on the PC for the PS3 browser...")
        state = pt_ghost_state_new(PT_GHOST_SIM["client_ip"] if PT_GHOST["simulate"] else ps3["ip"])
        srv = pt_ghost_serve(state)
        if srv is None:
            return info
        try:
            port = srv.server_address[1]
            pc = pt_ghost_local_ip()
            pt_ghost_say(f"On the PS3 open the web browser and go to http://{pc}:{port}  (Ctrl+C cancels)")
            if PT_GHOST["simulate"]:
                pt_ghost_sim_client(port)
            if pt_ghost_wait(state):
                fw, wk = pt_ghost_ua_parse(state["ua"])
                info.update(fw=fw, webkit=wk, source="browser User-Agent")
            else:
                pt_ghost_say("the PS3 did not connect.", RED)
        finally:
            pt_ghost_server_close(srv)
    else:
        pt_ghost_say("port 80 gives no answer (PS3 off, asleep or firewall).", RED)
    PT_GHOST["afw"], PT_GHOST["fw"] = info, None
    return info


def pt_ghost_report(info, comp):
    out(f"  IP ............ {info['ip']}", TEXT)
    out(f"  MAC ........... {info['mac'] or 'unknown'}", TEXT)
    out(f"  Firmware ...... {info['fw'] or 'unknown'}", TEXT)
    out(f"  WebKit ........ {info['webkit'] or 'unknown'}", TEXT)
    out(f"  CECH model .... {comp['model'] or 'unknown'}", TEXT)
    out(f"  NOR/NAND ...... {comp['memory']}", TEXT)
    out(f"  CFW / HEN ..... {comp['mode']}", TEXT)
    out("In plain words:", GRAY)
    out(f"  - Firmware {info['fw'] or '(unknown)'} is the system software the PS3 reports{' in its browser' if info['webkit'] else ''}.", GRAY)
    out("  - NOR/NAND is the flash chip inside; it decides how a custom firmware is written.", GRAY)
    out(f"  - {comp['reason']}.", GRAY)


def pt_ghost_afw_cmd():
    info = pt_ghost_afw()
    if not info:
        return
    model, minver = pt_ghost_model_get()
    comp = check_cech_compatibility(model, minver)
    pt_ghost_say("report (read-only):")
    pt_ghost_report(info, comp)
    pt_ghost_log(f"AFW ip={info['ip']} fw={info['fw'] or '?'} model={comp['model'] or '?'} mode={comp['mode']}")


# ---------------- USB ----------------
def pt_ghost_usb_list():
    if PT_GHOST["usb"] is not None:
        return list(PT_GHOST["usb"])
    found = []
    if os.name == "nt":
        import ctypes
        import string
        for L in string.ascii_uppercase:
            if ctypes.windll.kernel32.GetDriveTypeW(f"{L}:\\") == 2:
                found.append(f"{L}:\\")
        return found
    for base in ("/media", "/run/media"):
        try:
            kids = [os.path.join(base, k) for k in sorted(os.listdir(base))]
        except OSError:
            continue
        for p in kids:
            if os.path.ismount(p):
                found.append(p)
            elif os.path.isdir(p):
                try:
                    found += [os.path.join(p, k) for k in sorted(os.listdir(p)) if os.path.ismount(os.path.join(p, k))]
                except OSError:
                    pass
    return found


def pt_ghost_usb_pick():
    drives = pt_ghost_usb_list()
    if not drives:
        pt_ghost_say("no removable USB drive found.", RED)
        return None
    if len(drives) == 1:
        pt_ghost_say(f"USB drive: {safe(drives[0])}")
        return drives[0]
    for i, d in enumerate(drives, 1):
        out(f"  {i}) {safe(d)}", TEXT)
    n = pt_ghost_ask(f"Which USB drive? [1-{len(drives)}]: ")
    return drives[int(n) - 1] if n.isdigit() and 1 <= int(n) <= len(drives) else None


def pt_ghost_control_usb(args):
    """ghost control -usb: strictly read-only. Only reports."""
    usb = pt_ghost_usb_pick()
    if usb:
        verify_usb_pup(usb, target="HEN" if "-hen" in args else "CFW")


# ---------------- ghost inject trigger ----------------
def pt_ghost_html_file(pc_ip):
    return pt_ghost_html_redirect(f"http://{pc_ip}:{PT_GHOST_PORT}")


def pt_ghost_redirect_ok(url, pc_ip):
    m = re.fullmatch(r"http://(%s)(?::(\d{1,5}))?(/[A-Za-z0-9._~:/?#&=%%+-]*)?" % PT_GHOST_IPV4, str(url))
    if not m:
        return "FLASHER_REDIRECT_URL must be http://<PC IP>[:port]/path (an IPv4 address, no localhost, no https)"
    if m.group(1) != pc_ip:
        return f"FLASHER_REDIRECT_URL must use this PC's IP ({pc_ip}), not {m.group(1)}"
    if m.group(2) and int(m.group(2)) == PT_GHOST["port"]:
        return f"port conflict: the flasher page cannot use port {PT_GHOST['port']}, Ghost's own server uses it"
    return ""


def pt_ghost_write_ask(path, data, label):
    """One write, confirmed twice. Never overwrites silently; an identical file is left alone."""
    exists = os.path.exists(path)
    if exists:
        try:
            with open(path, "rb") as f:
                if f.read() == data:
                    pt_ghost_say(f"{label} already up to date.")
                    return True
        except OSError:
            pass
    if not pt_ghost_confirm(f"{'OVERWRITE' if exists else 'Write'} {label} ({safe(path)})?"):
        pt_ghost_say("not written.", PT_SEC_A)
        return False
    try:
        pt_ghost_mkdir(os.path.dirname(path))
        pt_ghost_write(path, data)
    except OSError as e:
        pt_ghost_say(f"could not write ({e}).", RED)
        return False
    pt_ghost_log(f"written {path}")
    return True


def pt_ghost_check_button(expected):
    """After the redirect: asks which button YOU pressed and compares it with the model. Presses nothing. Returns match/mismatch/none."""
    got = pt_ghost_ask("Which button did you press on the page, NOR or NAND? [nor/nand, Enter = not yet]: ").lower()
    if got not in ("nor", "nand"):
        pt_ghost_say("nothing pressed yet: Ghost does not go on for you.", PT_SEC_A)
        return "none"
    if expected not in ("NOR", "NAND"):
        pt_ghost_say(f"the model gives no NOR/NAND answer ({expected}): cannot confirm {got.upper()}. STOP if you are not sure.", RED)
        return "mismatch"
    ok = got.upper() == expected
    out(f"{got.upper()} matches the model ({expected})." if ok else
        f"STOP: you pressed {got.upper()} but this model uses {expected}. Do NOT go on: a wrong flash type can brick the console.", GREEN if ok else RED)
    pt_ghost_log(f"button check: pressed {got.upper()}, model {expected}: {'match' if ok else 'MISMATCH'}")
    return "match" if ok else "mismatch"


def pt_ghost_inject(phase="full"):
    """phase "full" = 'ghost inject trigger' (the all-in-one flow).
    phase "patch" = 'ghost inject patch': stage 2 of the HFW -> patch -> CFW flow. No PUP is checked here (the HFW is
    already installed); the PS3 itself must report an HFW firmware before the redirect to the patch page."""
    patch = phase == "patch"
    pc = pt_ghost_local_ip()
    if not pc:
        pt_ghost_say("no local IP: cannot continue.", RED)
        return
    if patch:
        target = "CFW"
        if PT_GHOST["stage"] != "hfw_ok" and pt_ghost_ask("Is the HFW already installed on the PS3? [y/n] ").lower() != "y":
            return pt_ghost_say("run 'ghost inject hfw' first.", PT_SEC_A)
    else:
        target = "HEN" if pt_ghost_ask("Install CFW or HEN? [cfw/hen]: ").lower() == "hen" else "CFW"
    pt_ghost_say(f"A) USB   (PC IP {pc})")
    usb = pt_ghost_usb_pick()
    if not usb:
        return
    if target == "CFW" and not patch:
        upd = os.path.join(usb, "PS3", "UPDATE")
        if not os.path.isdir(upd):
            if not pt_ghost_confirm(f"Create {safe(upd)}?"):
                return pt_ghost_say("stopped.", PT_SEC_A)
            pt_ghost_mkdir(upd)
    if not pt_ghost_write_ask(os.path.join(usb, "ghost.html"), pt_ghost_html_file(pc).encode("utf-8"), "ghost.html"):
        return
    if patch:
        pt_ghost_say("B) console check (no PUP is needed at this stage)")
        model, minver = pt_ghost_model_get()
        comp = check_cech_compatibility(model, minver)
        pt_ghost_compat_lines(comp)
        out(f"Compatibility: {'POSSIBLE' if comp['possible'] else 'NOT POSSIBLE'} - {comp['reason']}", GREEN if comp["possible"] else RED)
        if not comp["possible"]:
            return pt_ghost_say("stopped: CFW is not possible for this console.", PT_SEC_A)
        res = {"valid": True, "compat": comp, "hen_entry": None}
    else:
        pt_ghost_say("B) verify the update on the USB")
        mods, st = pt_ghost_mods_load()
        res = verify_usb_pup(usb, mods=mods, target=target)
        if not res["valid"]:
            return pt_ghost_say("stopped.", PT_SEC_A)
    if pt_ghost_ask("Continue? [y/n] ").lower() != "y":
        return pt_ghost_say("cancelled. Nothing was started.", PT_SEC_A)
    pt_ghost_say("C) temporary server")
    state = pt_ghost_state_new(PT_GHOST_SIM["client_ip"] if PT_GHOST["simulate"] else (PT_GHOST["ps3"] or pt_ghost_ps3_pick() or {}).get("ip", ""))
    if not state["allowed"]:
        return pt_ghost_say("the PS3 IP is unknown: run 'ghost get -ip PS3' first.", RED)
    srv = pt_ghost_serve(state)
    if srv is None:
        return
    try:
        port = srv.server_address[1]
        pt_ghost_say(f"server on http://{pc}:{port}  (only {PT_GHOST_SIM['ps3_ip'] if PT_GHOST['simulate'] else state['allowed']} is served; Ctrl+C cancels)")
        pt_ghost_say("On the PS3 open the web browser and go to that address (or open ghost.html from the USB).")
        if PT_GHOST["simulate"]:
            pt_ghost_sim_client(port, hits=2)
        if not pt_ghost_wait(state):
            return pt_ghost_say("the PS3 did not connect. Server closed.", RED)
        fw, wk = pt_ghost_ua_parse(state["ua"])
        ps3 = PT_GHOST["ps3"] or {}
        info = {"ip": PT_GHOST_SIM["ps3_ip"] if PT_GHOST["simulate"] else state["ip"],
                "mac": pt_ghost_sony(pt_ghost_arp_parse(PT_GHOST_SIM["arp"]), "192.0.2")[0][1] if PT_GHOST["simulate"] else ps3.get("mac", ""),
                "fw": fw, "webkit": wk}
        out("process completed", GREEN)
        pt_ghost_report(info, res["compat"])
        if patch and fw not in PT_GHOST_HFW_FW:
            out(f"STOP: the PS3 reports firmware {fw or 'unknown'}, not an HFW firmware ({' / '.join(PT_GHOST_HFW_FW)}). "
                "The HFW is not installed yet (or the version cannot be read): run 'ghost inject hfw' and install it first.", RED)
            return pt_ghost_log(f"patch stage stopped: PS3 firmware {fw or '?'} is not an HFW firmware")
        hen_e = res.get("hen_entry")
        if target == "HEN" and hen_e and hen_e["firmware"] and fw and hen_e["firmware"] != fw:
            out(f"WARNING: your PS3HEN.BIN is for firmware {hen_e['firmware']} but the PS3 reports {fw}. Stopped.", RED)
            return pt_ghost_log(f"HEN build {hen_e['firmware']} does not match PS3 firmware {fw}")
        pt_ghost_log(f"process completed ip={info['ip']} fw={fw or '?'} webkit={wk or '?'} model={res['compat']['model'] or '?'} mode={res['compat']['mode']}")
        if pt_ghost_ask("Continue? [y/n] ").lower() != "y" or pt_ghost_ask("Are you sure? [y/n] ").lower() != "y":
            return pt_ghost_say("cancelled safely. Server closed.", PT_SEC_A)
        if target == "HEN":
            return pt_ghost_say("HEN needs no PUP and no flash write: nothing to redirect. Install it from its own official page.")
        why = "redirect not configured" if not FLASHER_REDIRECT_URL else pt_ghost_redirect_ok(FLASHER_REDIRECT_URL, pc)
        if why:
            return out(why, RED)
        mem = res["compat"]["memory"]
        out("WARNING: back up the ORIGINAL flash first. A wrong NOR/NAND choice or wrong firmware can brick the console.", RED)
        out(f"On the flasher page the right button for this console is: {mem}. Ghost never presses NOR, NAND or Patch: only you do.", PT_SEC_A)
        state["redirect"], state["ready"] = FLASHER_REDIRECT_URL, True
        pt_ghost_say("redirecting the PS3 to the flasher page on its next request...")
        if pt_ghost_wait(state, hits=state["hits"] + 1):
            if patch:
                PT_GHOST["stage"] = "patch_done"
            pt_ghost_check_button(mem)
            if patch:
                pt_ghost_say("when the patch is finished: put the CFW PS3UPDAT.PUP in /PS3/UPDATE/ and run 'ghost inject cfw'.")
    finally:
        pt_ghost_server_close(srv)
        pt_ghost_say("server closed.", GRAY)


# ---------------- HFW -> patch -> CFW, one command per stage ----------------
def pt_ghost_usb_n(token):
    """'-usb0' = first removable drive, '-usb1' = second... Returns the drive or None (with a message)."""
    n = int(token[4:])
    drives = pt_ghost_usb_list()
    if n >= len(drives):
        pt_ghost_say(f"{token}: no such USB drive ({len(drives)} found).", RED)
        return None
    return drives[n]


def pt_ghost_check_usbn(token, kind):
    """ghost check -usbN hfw|cfw: strictly read-only."""
    usb = pt_ghost_usb_n(token)
    if not usb:
        return None
    if kind == "hfw":
        return verify_usb_hfw(usb)
    res = verify_usb_pup(usb, target="CFW")
    pup = pt_ghost_ci(usb, "PS3", "UPDATE", "PS3UPDAT.PUP")
    fw = pt_ghost_pup_version(pup) if pup and os.path.isfile(pup) else ""
    if fw:
        out(f"Firmware in the PUP: {fw}", TEXT)
    return res


def pt_ghost_inject_hfw():
    """Stage 1: the HFW PUP must be on the USB and verified; then the install tutorial. Writes nothing but an
    (asked) /PS3/UPDATE folder."""
    pt_ghost_say("A) USB")
    usb = pt_ghost_usb_pick()
    if not usb:
        return
    upd = os.path.join(usb, "PS3", "UPDATE")
    if not os.path.isdir(upd):
        if not pt_ghost_confirm(f"Create {safe(upd)}?"):
            return pt_ghost_say("stopped.", PT_SEC_A)
        pt_ghost_mkdir(upd)
    pt_ghost_say("B) verify the HFW on the USB")
    res = verify_usb_hfw(usb)
    if not res["valid"]:
        return pt_ghost_say("stopped.", PT_SEC_A)
    PT_GHOST["stage"] = "hfw_ok"
    pt_ghost_log(f"HFW verified fw={res['fw']} md5={res['md5']}")
    for line in PT_GHOST_TUT_HFW:
        out(line, TEXT)


def pt_ghost_inject_cfw():
    """Stage 3: the CFW PUP must be on the USB and verified; then the install tutorial."""
    if PT_GHOST["stage"] != "patch_done":
        out("Note: the patch stage ('ghost inject patch') was not completed in this session.", PT_SEC_A)
    pt_ghost_say("A) USB")
    usb = pt_ghost_usb_pick()
    if not usb:
        return
    pt_ghost_say("B) verify the CFW on the USB")
    res = verify_usb_pup(usb, target="CFW")
    if not res["valid"]:
        return pt_ghost_say("stopped.", PT_SEC_A)
    PT_GHOST["stage"] = "cfw_ok"
    pt_ghost_log(f"CFW verified: {res['detected'] or '?'} md5={res['md5']}")
    for line in PT_GHOST_TUT_CFW:
        out(line, TEXT)


# ---------------- self-check ----------------
def pt_ghost_cap(fn, answers=()):
    """Run fn with scripted answers; returns (text, result, error)."""
    import io
    it = iter(answers)
    saved_ask, buf, old = PT_GHOST["ask"], io.StringIO(), sys.stdout
    PT_GHOST["ask"] = lambda p: next(it)
    sys.stdout, res, err = buf, None, None
    try:
        res = fn()
    except Exception as e:
        err = f"{type(e).__name__}: {e}"
    finally:
        sys.stdout, PT_GHOST["ask"] = old, saved_ask
    return re.sub(r"\x1b\[[0-9;]*m", "", buf.getvalue()), res, err


def pt_ghost_selftest(full=True):
    """Everything in simulation (no network, no real USB, nothing of yours is written). Returns a list of (label, problem|None)."""
    results = []

    def chk(label, fn):
        try:
            fn()
            results.append((label, None))
        except Exception as e:
            results.append((label, f"{type(e).__name__}: {e}" or "failed"))

    def need(cond, msg="check failed"):
        if not cond:
            raise AssertionError(msg)
    snap = dict(PT_GHOST)
    PT_GHOST.update(simulate=True, ps3=None, afw=None, model=None, minver=None, fw=None, port=0, wait=10)
    d = pt_ghost_sim_open()
    usb = PT_GHOST["usb"][0]
    pup = os.path.join(usb, "PS3", "UPDATE", "PS3UPDAT.PUP")
    sha, md5 = pt_ghost_hashes(pup)
    mod = {"name": "TestFixture", "version": "1.0", "type": "CFW", "build": "", "sha256": sha, "md5": md5,
           "supported_groups": [], "preferred": True, "verified": False}
    snap_on = PT_GHOST["on"]
    try:
        chk("Ghost module and constants", lambda: need(callable(verify_usb_pup) and callable(check_cech_compatibility)
                                                       and PT_GHOST_PORT == 8080 and FLASHER_REDIRECT_URL == ""))
        chk("Sony OUI list (14 entries)", lambda: need(len(PT_GHOST_OUI) == 14 and len(set(PT_GHOST_OUI)) == 14
                                                       and all(re.fullmatch(r"[0-9A-F]{2}(:[0-9A-F]{2}){2}", o) for o in PT_GHOST_OUI)))
        chk("ARP parse + OUI filter (Sony only)", lambda: need(
            pt_ghost_sony(pt_ghost_arp_parse(PT_GHOST_SIM["arp"]), "192.0.2") == [("192.0.2.20", "00:19:C5:00:00:01")]))

        def cech():
            for m, mem, mode, ok in (("CECHA01", "NAND", "Full CFW", True), ("CECHG01", "NAND", "Full CFW", True),
                                     ("CECHH01", "NOR", "Full CFW", True), ("CECHQ00", "NOR", "Full CFW", True),
                                     ("CECH-2004A", "NOR", "Full CFW", True), ("CECH-2101B", "NOR", "Full CFW", True),
                                     ("CECH-3001A", "unknown", "HEN only", False), ("CECH-4001B", "unknown", "HEN only", False),
                                     ("CECH-4201C", "unknown", "HEN only", False), ("CECH-4301A", "unknown", "HEN only", False),
                                     ("XYZ", "unknown", "unknown", False)):
                c = check_cech_compatibility(m)
                need((c["memory"], c["mode"], c["possible"]) == (mem, mode, ok), f"{m} -> {c['memory']}/{c['mode']}/{c['possible']}")
            need(check_cech_compatibility("CECH-2504A", "3.56")["possible"] and not check_cech_compatibility("CECH-2504A", "3.60")["possible"]
                 and check_cech_compatibility("CECH-2504A")["mode"] == "minver check", "25xx minver rule")
        chk("CECH table: NOR/NAND, CFW / HEN only / minver", cech)

        def pupchk():
            good = os.path.join(d, "good.pup")
            pt_ghost_write(good, pt_ghost_pup_bytes(b"x" * 100))
            need(pt_ghost_pup_check(good)[0], "valid header refused")
            for name, data in (("badmagic", pt_ghost_pup_bytes(b"x", magic=b"NOTAPUP!")), ("short", b"SCEUF\x00\x00\x00"),
                               ("trunc", pt_ghost_pup_bytes(b"x" * 100)[:-50])):
                p = os.path.join(d, name)
                pt_ghost_write(p, data)
                need(not pt_ghost_pup_check(p)[0], f"{name} accepted")
        chk(".PUP parser: valid and corrupt", pupchk)

        def seedchk():
            s = pt_ghost_mods_seed()
            need([(e["name"], e["type"]) for e in s[:4]] == list(PT_GHOST_SEED) and all(
                not e["version"] and not e["sha256"] and not e["md5"] and e["verified"] is False for e in s[:4]), "seed names")
            need(len(s) == 4 + len(PT_GHOST_HEN_BUILDS) and all(e["type"] == "HEN" and e["md5"] and not e["sha256"] for e in s[4:]), "hen seed")
            need(pt_ghost_identify(sha, md5, s)[0] == "unknown", "a seed entry identified a PUP")
            need(pt_ghost_identify(sha, md5, [dict(mod, md5="")])[0] == "unknown", "an entry with one empty hash identified a file")
        chk("known_mods seed: empty hashes refuse identification", seedchk)

        def ident():
            need(pt_ghost_identify(sha, md5, [mod])[0] == "ok", "match")
            need(pt_ghost_identify(sha, md5, [dict(mod, md5="0" * 32)])[0] == "conflict", "sha only")
            need(pt_ghost_identify(sha, md5, [dict(mod, md5="0" * 32), dict(mod, name="Other", sha256="1" * 64, md5=md5)])[0] == "conflict", "different entries")
        chk("SHA-256 / MD5 lookup: match, mismatch, different entries", ident)

        def writemods(mods):
            pt_ghost_write(pt_ghost_mods_path(), json.dumps(mods).encode())

        def verify(answers, **kw):
            writemods([mod])
            return pt_ghost_cap(lambda: verify_usb_pup(usb, **kw), answers)

        def hashes():
            t, r, e = verify(["", "", ""], model="CECH-2004A")
            need(e is None and r["valid"] and "SHA-256: " in t and "MD5:     " in t and "(identified by hash)" in t and "USB UPDATE: VALID" in t, t)
            t, r, e = verify([sha, md5, ""], model="CECH-2004A")
            need("SHA-256: MATCH" in t and "MD5: MATCH" in t and r["valid"], t)
            t, r, e = verify([sha, "0" * 32, ""], model="CECH-2004A")
            need("MD5: MISMATCH" in t and "USB UPDATE: NOT VALID" in t and not r["valid"], t)
            t, r, e = verify(["0" * 64, md5, ""], model="CECH-2004A")
            need("SHA-256: MISMATCH" in t and not r["valid"], t)
        chk("verify_usb_pup: MATCH / MISMATCH / VALID / NOT VALID", hashes)

        def unknown():
            writemods(pt_ghost_mods_seed())
            t, r, e = pt_ghost_cap(lambda: verify_usb_pup(usb, model="CECH-2004A"), ["", "", "Evilnat 4.92", "n"])
            need("Detected: UNKNOWN (not in known_mods.json)" in t and "not verified" in t and "Are you sure? [y/n]" in t and not r["valid"], t)
        chk("unknown file: claim not verified, Are you sure?", unknown)

        def compat():
            t, r, e = verify(["", "", ""], model="CECH-3001A")
            need("NOT POSSIBLE" in t and "No recommendation available" in t and not r["valid"], t)
            writemods([mod, {"name": "PS3HEN", "version": "", "type": "HEN", "build": "", "sha256": "", "md5": "",
                             "supported_groups": [], "preferred": False, "verified": False}])
            t, r, e = pt_ghost_cap(lambda: verify_usb_pup(usb, model="CECH-3001A"), ["", "", ""])
            need("POSSIBLE" in t and "CFW not compatible with this console. Recommended: HEN PS3HEN" in t and not r["valid"], t)
            t, r, e = pt_ghost_cap(lambda: verify_usb_pup(usb, model="CECH-2004A"), ["", "", ""])
            need("Compatibility: POSSIBLE" in t and "TestFixture 1.0 - recommended for this console." in t, t)
        chk("POSSIBLE / NOT POSSIBLE and HEN recommendation", compat)

        def hfwchk():
            hp = os.path.join(d, "hfw.pup")
            pt_ghost_write(hp, pt_ghost_pup_bytes(b"x" * 60, version="4.93"))
            need(pt_ghost_pup_version(hp) == "4.93", "version.txt not read")
            need(pt_ghost_pup_version(pup) == "", "a PUP without version.txt returned a version")
            need(PT_GHOST_HFW_FW == ("4.90", "4.91", "4.93"), "HFW firmware list")
            t, r, e = pt_ghost_cap(lambda: verify_usb_hfw(usb, mods=[]), ["", ""])
            need(e is None and not r["valid"] and "USB HFW: NOT VALID" in t, t)
        chk("HFW check: version.txt reader, strict refusal without hashes", hfwchk)

        if not full:
            return results

        def state():
            on = lambda: pt_ghost_cap(lambda: pt_ghost_route("Cobra switch to Ghost"))
            PT_GHOST["on"] = False
            t, r, e = on()
            need(e is None and r is True and PT_GHOST["on"] and "switching please wait...\nnow you are on ghost. have fun!" in t, t)
            need(pt_ghost_base().startswith("GHOST "), "prompt")
            t, r, e = pt_ghost_cap(lambda: pt_ghost_route("Ghost switch to Cobra"))
            need(not PT_GHOST["on"] and "switching back to Cobra... now you are on Cobra." in t and pt_ghost_base().startswith("PS "), t)
            on()
            t, r, e = pt_ghost_cap(lambda: pt_ghost_route("exit ghost"))
            need(not PT_GHOST["on"] and t.strip() == "switching back to Cobra... now you are on Cobra.", t)
        chk("state machine: exact messages and prompt", state)

        def blocked():
            PT_GHOST["on"] = False
            keep = CONTESTO.get("pt_nolog")
            CONTESTO["pt_nolog"] = True
            try:
                t, r, e = pt_ghost_cap(lambda: esegui("ghost get -ip PS3"))
            finally:
                CONTESTO["pt_nolog"] = keep
            need("not recognized" in t and pt_ghost_route("ghost get -ip PS3") is False, t)
        chk("Cobra does not detect 'ghost' commands", blocked)

        def control():
            PT_GHOST["on"] = True
            before = sorted((n, os.path.getmtime(os.path.join(r_, n))) for r_, _, fs in os.walk(d) for n in fs)
            a = pt_ghost_cap(lambda: pt_ghost_route("ghost control -usb"), ["", "", "", "CECH-2004A"])
            PT_GHOST["model"] = None
            b = pt_ghost_cap(lambda: pt_ghost_route("ghost check -usb"), ["", "", "", "CECH-2004A"])
            after = sorted((n, os.path.getmtime(os.path.join(r_, n))) for r_, _, fs in os.walk(d) for n in fs)
            need(a[0] == b[0] and "USB UPDATE: VALID" in a[0] and before == after, a[0])
        chk("ghost control -usb and its alias: read-only report", control)

        def html():
            need('<meta http-equiv="refresh" content="0; url=http://192.0.2.10:8080">' in pt_ghost_html_file("192.0.2.10")
                 and 'window.location.replace("http://192.0.2.10:8080")' in pt_ghost_html_file("192.0.2.10"), "html")
        chk("ghost.html: double redirect to the PC IP", html)

        def flow():
            PT_GHOST.update(model=None, minver=None)
            writemods([mod])
            html_path = os.path.join(usb, "ghost.html")
            if os.path.exists(html_path):
                os.remove(html_path)
            ans = ["cfw", "y", "y", "", "", "", "CECH-2004A", "y", "y", "y"]
            t, r, e = pt_ghost_cap(pt_ghost_inject, ans)
            need(e is None and "process completed" in t and "Are you sure? [y/n] y" in t and "redirect not configured" in t
                 and "server closed." in t, t)
            need(os.path.isfile(html_path), "ghost.html not written")
            t2, r2, e2 = pt_ghost_cap(pt_ghost_inject, ["cfw", "", "", "", "n"])
            need("already up to date" in t2 and "cancelled. Nothing was started." in t2, t2)
        chk("inject flow: process completed, continue -> Are you sure, empty redirect", flow)

        def page():
            st = pt_ghost_state_new("127.0.0.1")
            srv = pt_ghost_server_open(st, "127.0.0.1", 0)
            try:
                port = srv.server_address[1]
                s1, body, _ = pt_ghost_http_get(f"http://127.0.0.1:{port}/", PT_GHOST_SIM["ua"])
                s2, js, _ = pt_ghost_http_get(f"http://127.0.0.1:{port}/status")
                s3, rd, _ = pt_ghost_http_get(f"http://127.0.0.1:{port}/ready")
                need(s1 == 200 and PT_GHOST_PAGE in body and s2 == 200 and s3 == 200 and '"ready": false' in rd, body)
                need(pt_ghost_ua_parse(st["ua"]) == ("4.82", "531.22.8"), st["ua"])
                st["allowed"] = "192.0.2.99"
                need(pt_ghost_http_get(f"http://127.0.0.1:{port}/")[0] == 403, "other IP served")
            finally:
                pt_ghost_server_close(srv)
        chk("PS3 page text, endpoints, only the PS3 IP is served", page)
    finally:
        PT_GHOST["on"] = snap_on
        pt_ghost_sim_close()
        PT_GHOST.clear()
        PT_GHOST.update(snap)
    return results


def pt_ghost_check_cmd():
    res = pt_ghost_selftest(full=True)
    for label, why in res:
        out(f"  {'[ OK ]' if not why else '[FAIL]'} {label}" + (f"  -> {why[:300]}" if why else ""), GREEN if not why else RED)
    bad = [r for r in res if r[1]]
    out(f"{len(res) - len(bad)}/{len(res)} Ghost checks passed (simulation: no network, no USB, nothing of yours written).",
        GREEN if not bad else RED)


# ---------------- the state machine ----------------
# Every command below is written exactly as you type it: copy, paste, Enter. No [brackets], no | choices.
PT_GHOST_HELP_ROWS = [
    ("FIND THE PS3", [
        ("ghost get -ip PS3", "find the PS3 on your network (ping sweep + ARP, Sony MAC filter)"),
        ("ghost get -AFW PS3", "read its firmware / WebKit (GET only), model, NOR or NAND, CFW or HEN"),
    ]),
    ("CHECK THE USB (read-only, nothing is written)", [
        ("ghost control -usb", "check /PS3/UPDATE/PS3UPDAT.PUP on the USB (same as: ghost check -usb)"),
        ("ghost control -usb -hen", "HEN path: check PS3HEN.BIN by MD5 and pick the build for your firmware"),
        ("ghost check -usb0 hfw", "is the PUP on the first USB the right HFW? (header, firmware 4.90 / 4.91 / 4.93, hashes)"),
        ("ghost check -usb0 cfw", "is the PUP on the first USB the right CFW? (hashes, model, possible or not)"),
    ]),
    ("STAGES: HFW, then patch, then CFW (each one checks before anything is installed)", [
        ("ghost inject hfw", "stage 1: check the HFW on the USB, then print the install steps"),
        ("ghost inject patch", "stage 2: after the HFW is installed: temporary server, PS3 firmware check, redirect to your patch page"),
        ("ghost inject cfw", "stage 3: check the CFW on the USB, then print the install steps"),
    ]),
    ("ALL IN ONE", [
        ("ghost inject trigger", "guided flow: USB, verify, server, report, then confirm twice"),
    ]),
    ("JUST THE STEPS (nothing is checked or written)", [
        ("ghost ps3-exploit tutorial hfw", "the steps to do on the PS3 to install the HFW"),
        ("ghost ps3-exploit tutorial cfw", "the steps to do on the PS3 to install the CFW"),
    ]),
    ("OTHER", [
        ("ghost check", "Ghost self-check (simulation only)"),
        ("ghost help", "this list"),
        ("exit ghost", "back to Cobra (same as: Ghost switch to Cobra)"),
    ]),
]
PT_GHOST_HELP_FOOT = ["Second USB drive: use -usb1 instead of -usb0 (ghost check -usb1 hfw).",
                      "Writes always ask [y/n] and then Are you sure? [y/n]. Start with --simulate to try everything without a PS3."]


def pt_ghost_help_text(color=False):
    w = max(len(c) for _, rows in PT_GHOST_HELP_ROWS for c, _ in rows) + 3
    lines = ["Ghost commands (GHOST mode only) - copy a command exactly as written, then press Enter:"]
    for title, rows in PT_GHOST_HELP_ROWS:
        lines += ["", (YELLOW + title + TEXT) if color else title]
        for c, d in rows:
            lines.append("  " + ((YELLOW + c + TEXT) if color else c) + " " * (w - len(c)) + d)
    return "\n".join(lines + [""] + PT_GHOST_HELP_FOOT)


PT_GHOST_HELP = pt_ghost_help_text()


def pt_ghost_switch_on(play=True):
    PT_GHOST["ps3"] = PT_GHOST["afw"] = PT_GHOST["model"] = PT_GHOST["minver"] = PT_GHOST["fw"] = PT_GHOST["stage"] = None
    if PT_GHOST["simulate"] and not PT_GHOST.get("sim_dir"):
        pt_ghost_sim_open()
    mods, st = pt_ghost_mods_load(create=True)
    anim = play and sys.stdout.isatty()
    if anim:
        results = pt_flash("ghost", lambda: pt_ghost_selftest(full=False))      # white flash log, with the real self-check
        pt_logo_show(hue="red", title="G.H.O.S.T.", maximize=False, scale=1.6)             # the globe again, red, G.H.O.S.T. under it
        pt_mode_title("Phetarc Ghost")
    else:
        results = pt_ghost_selftest(full=False)
        if not sys.stdout.isatty():
            out("switching please wait...", GREEN)
    PT_GHOST["on"] = True
    if sys.stdout.isatty():                                                      # the Ghost welcome, same header as Cobra
        if play:                                                                 # (at start-up main() has printed it already)
            out("Phetarc PowerShell")
            pt_header_rest()
        pt_ghost_say(f"PHETARC online. {part_of_day()}, sir.")
    else:
        out("now you are on ghost. have fun!", GREEN)
    for label, why in (r for r in results if r[1]):                             # a failing check no longer blocks Ghost
        out(f"Ghost has been enabled but it has an error on: {label}: {why}", RED)
    pt_ghost_log("switched to Ghost" + (" (simulate)" if PT_GHOST["simulate"] else ""))


def pt_ghost_switch_off():
    PT_GHOST["on"] = False
    if sys.stdout.isatty():
        pt_flash("cobra")                                                        # white flash log
        pt_logo_show(maximize=False, scale=1.6)                                             # blue globe, P.H.E.T.A.R.C.
        pt_mode_title("Phetarc PowerShell")
        out("Phetarc PowerShell")                                                # same as the start-up, without the launcher
        pt_header_rest()
        phetarc_greeting()
    else:
        out("switching back to Cobra... now you are on Cobra.", GREEN)


PT_GHOST_CMDS = ["get -ip ps3", "get -afw ps3", "control -usb", "control -usb -hen", "check -usb", "check -usb -hen",
                 "check -usb0 hfw", "check -usb0 cfw", "check -usb1 hfw", "check -usb1 cfw", "inject trigger", "inject hfw",
                 "inject patch", "inject cfw", "ps3-exploit tutorial cfw", "ps3-exploit tutorial hfw", "check", "help"]


def pt_ghost_route(riga):
    """True when the line belonged to the Cobra <-> Ghost state machine. Cobra never sees 'ghost' commands."""
    words = riga.split()
    low = " ".join(words).lower()
    if low == "cobra switch to ghost":
        if PT_GHOST["on"]:
            out("already on ghost.", GREEN)
        else:
            try:
                pt_ghost_switch_on()
            except KeyboardInterrupt:
                out("cancelled.", PT_SEC_A)
        return True
    if not PT_GHOST["on"]:
        return False
    if low in ("ghost switch to cobra", "exit ghost"):
        pt_ghost_switch_off()
        return True
    if not words or words[0].lower() != "ghost":
        return False
    a = [w.lower().strip("[]") for w in words[1:]]          # "[-hen]" copied from the help still works
    try:
        if a == ["get", "-ip", "ps3"]:
            pt_ghost_get_ip()
        elif a == ["get", "-afw", "ps3"]:
            pt_ghost_afw_cmd()
        elif a[:2] in (["control", "-usb"], ["check", "-usb"]) and set(a[2:]) <= {"-hen"}:
            pt_ghost_control_usb(a[2:])
        elif len(a) == 3 and a[0] == "check" and re.fullmatch(r"-usb\d", a[1]) and a[2] in ("hfw", "cfw"):
            pt_ghost_check_usbn(a[1], a[2])
        elif len(a) == 3 and a[:2] == ["ps3-exploit", "tutorial"] and a[2] in ("cfw", "hfw"):
            for line in PT_GHOST_TUT_HFW if a[2] == "hfw" else PT_GHOST_TUT_CFW:
                out(line, TEXT)
        elif a == ["inject", "trigger"]:
            pt_ghost_inject()
        elif a == ["inject", "hfw"]:
            pt_ghost_inject_hfw()
        elif a == ["inject", "patch"]:
            pt_ghost_inject("patch")
        elif a == ["inject", "cfw"]:
            pt_ghost_inject_cfw()
        elif a == ["check"]:
            pt_ghost_check_cmd()
        elif a in ([], ["help"]):
            out(pt_ghost_help_text(True), TEXT)
        else:
            out("Ghost: unknown command. Type 'ghost help'.", RED)
            if any("|" in x for x in a):
                out("  Pick ONE of the options: 'cfw|hfw' means type cfw or hfw, not both.", RED)
            else:
                close = difflib.get_close_matches(" ".join(a), PT_GHOST_CMDS, n=1, cutoff=0.5)
                if close:
                    out(f"  Did you mean: ghost {close[0]}", RED)
    except KeyboardInterrupt:
        out()
        out("cancelled.", PT_SEC_A)
    out()
    return True
