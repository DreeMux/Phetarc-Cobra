#!/usr/bin/env python3
# Copyright (C) 2026 DreeMux
# SPDX-License-Identifier: GPL-3.0-or-later
"""Ghost v0.0.2 tests. Everything runs in simulation: no PS3, no network scan, no real USB drive.

    python test_ghost_v002.py
"""
import hashlib
import importlib.util
import json
import os
import re
import socket
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pwsh_under_test", os.path.join(HERE, "pwsh.py"))
pw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pw)

SONY_OUI = ["00:04:1F", "00:13:15", "00:15:C1", "00:19:C5", "00:1D:0D", "00:1E:A4", "00:24:8D",
            "28:0D:FC", "A8:E3:EE", "FC:0F:E6", "70:9E:29", "F8:D0:AC", "00:24:21", "3C:07:71"]
PS3_PAGE = "Hi! Automatic mod compilation made by DreeMux - Made for gamers."


def entry(name, version="", typ="CFW", sha="", md5="", preferred=False, groups=(), fw=""):
    return {"name": name, "version": version, "firmware": fw, "type": typ, "build": "", "sha256": sha, "md5": md5,
            "supported_groups": list(groups), "preferred": preferred, "verified": False}


class GhostBase(unittest.TestCase):
    def setUp(self):
        self.snap = dict(pw.PT_GHOST)
        self.flasher = pw.FLASHER_REDIRECT_URL
        pw.PT_GHOST.update(simulate=True, on=False, ps3=None, afw=None, model=None, minver=None, fw=None, port=0, wait=10)
        self.dir = pw.pt_ghost_sim_open()
        self.usb = pw.PT_GHOST["usb"][0]
        self.pup = os.path.join(self.usb, "PS3", "UPDATE", "PS3UPDAT.PUP")
        self.sha, self.md5 = pw.pt_ghost_hashes(self.pup)
        self.mod = entry("TestFixture", "1.0", sha=self.sha, md5=self.md5, preferred=True)

    def tearDown(self):
        pw.FLASHER_REDIRECT_URL = self.flasher
        pw.pt_ghost_sim_close()
        pw.PT_GHOST.clear()
        pw.PT_GHOST.update(self.snap)

    def mods(self, lst):
        pw.pt_ghost_write(pw.pt_ghost_mods_path(), json.dumps(lst).encode())

    def run_fn(self, fn, answers=()):
        text, res, err = pw.pt_ghost_cap(fn, answers)
        self.assertIsNone(err, err)
        return text, res

    def verify(self, answers=("", "", ""), mods=None, **kw):
        kw.setdefault("model", "CECH-2004A")
        m = [self.mod] if mods is None else mods
        return self.run_fn(lambda: pw.verify_usb_pup(self.usb, mods=pw.pt_ghost_mods_clean(m), **kw), answers)

    def snapshot(self):
        return sorted((os.path.join(r, n), os.path.getmtime(os.path.join(r, n)), os.path.getsize(os.path.join(r, n)))
                      for r, _, fs in os.walk(self.dir) for n in fs)


class TestStateMachine(GhostBase):
    def test_switch_messages_and_prompt(self):
        text, res = self.run_fn(lambda: pw.pt_ghost_route("Cobra switch to Ghost"))
        self.assertTrue(res)
        self.assertTrue(pw.PT_GHOST["on"])
        self.assertIn("switching please wait...\nnow you are on ghost. have fun!\n", text)
        self.assertTrue(pw.pt_ghost_base().startswith("GHOST "))
        text, res = self.run_fn(lambda: pw.pt_ghost_route("Ghost switch to Cobra"))
        self.assertEqual(text, "switching back to Cobra... now you are on Cobra.\n")
        self.assertFalse(pw.PT_GHOST["on"])
        self.assertTrue(pw.pt_ghost_base().startswith("PS "))

    def test_case_insensitive_and_exit_ghost(self):
        self.run_fn(lambda: pw.pt_ghost_route("COBRA   switch TO ghost"))
        self.assertTrue(pw.PT_GHOST["on"])
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("exit ghost"))
        self.assertEqual(text, "switching back to Cobra... now you are on Cobra.\n")
        self.assertFalse(pw.PT_GHOST["on"])

    def test_cobra_does_not_detect_ghost(self):
        for line in ("ghost get -ip PS3", "ghost control -usb", "ghost inject trigger", "Ghost switch to Cobra"):
            self.assertFalse(pw.pt_ghost_route(line), line)
        keep = pw.CONTESTO.get("pt_nolog")
        pw.CONTESTO["pt_nolog"] = True
        try:
            text, _ = self.run_fn(lambda: pw.esegui("ghost get -ip PS3"))
        finally:
            pw.CONTESTO["pt_nolog"] = keep
        self.assertIn("not recognized", text)
        self.assertNotIn("Sony", text)

    def test_ghost_commands_only_in_ghost(self):
        pw.PT_GHOST["on"] = True
        text, res = self.run_fn(lambda: pw.pt_ghost_route("ghost bogus"))
        self.assertTrue(res)
        self.assertIn("unknown command", text)
        self.assertFalse(pw.pt_ghost_route("dir"))


class TestTables(GhostBase):
    def test_oui_list(self):
        self.assertEqual(list(pw.PT_GHOST_OUI), SONY_OUI)

    def test_arp_parse_windows_linux_and_filter(self):
        win = "  192.0.2.20    00-19-c5-aa-bb-cc     dynamic\n  192.0.2.30   02-00-00-00-00-30  dynamic\n"
        lin = "? (192.0.2.21) at fc:0f:e6:11:22:33 [ether] on eth0\n192.0.2.22 0x1 0x2 3c:07:71:00:00:09 * eth0\n"
        rows = pw.pt_ghost_arp_parse(win + lin + "192.0.2.99 0x1 0x0 00:00:00:00:00:00 * eth0\n")
        self.assertEqual(len(rows), 4)
        sony = pw.pt_ghost_sony(rows, "192.0.2")
        self.assertEqual([r[0] for r in sony], ["192.0.2.20", "192.0.2.21", "192.0.2.22"])
        self.assertEqual(sony[0][1], "00:19:C5:AA:BB:CC")
        self.assertEqual(pw.pt_ghost_sony(rows, "10.0.0"), [])

    def test_cech_table(self):
        cases = [("CECHA01", "Fat", "NAND", "Full CFW", True), ("CECHB01", "Fat", "NAND", "Full CFW", True),
                 ("CECHG01", "Fat", "NAND", "Full CFW", True), ("CECHH01", "Fat", "NOR", "Full CFW", True),
                 ("CECHK01", "Fat", "NOR", "Full CFW", True), ("CECHQ00", "Fat", "NOR", "Full CFW", True),
                 ("CECH-2004A", "Slim", "NOR", "Full CFW", True), ("CECH2101B", "Slim", "NOR", "Full CFW", True),
                 ("cech 2004a", "Slim", "NOR", "Full CFW", True),
                 ("CECH-3001A", "Slim", "unknown", "HEN only", False), ("CECH-4001B", "Super Slim", "unknown", "HEN only", False),
                 ("CECH-4201C", "Super Slim", "unknown", "HEN only", False), ("CECH-4301A", "Super Slim", "unknown", "HEN only", False)]
        for m, fam, mem, mode, ok in cases:
            c = pw.check_cech_compatibility(m)
            self.assertEqual((c["family"], c["memory"], c["mode"], c["possible"]), (fam, mem, mode, ok), m)
            self.assertTrue(c["known"] and c["hen"], m)

    def test_cech_25xx_minver(self):
        f = pw.check_cech_compatibility
        self.assertTrue(f("CECH-2504A", "3.56")["possible"])
        self.assertTrue(f("CECH-2504A", "3.15")["possible"])
        self.assertFalse(f("CECH-2504A", "3.60")["possible"])
        self.assertEqual(f("CECH-2504A", "3.60")["mode"], "HEN only")
        for mv in (None, "", "abc"):
            c = f("CECH-2504A", mv)
            self.assertEqual((c["mode"], c["possible"], c["cfw"]), ("minver check", False, None))
        self.assertEqual(f("CECH-2504A", "3.56")["memory"], "NOR")

    def test_cech_unknown(self):
        for m in ("", None, "XYZ", "CECH-9999A", "CECHZ01", "CECH-1001A"):
            c = pw.check_cech_compatibility(m)
            self.assertFalse(c["known"] or c["possible"] or c["hen"], m)
            self.assertEqual(c["mode"], "unknown")

    def test_ua_parse(self):
        self.assertEqual(pw.pt_ghost_ua_parse(pw.PT_GHOST_SIM["ua"]), ("4.82", "531.22.8"))
        self.assertEqual(pw.pt_ghost_ua_parse("Mozilla/5.0 (PLAYSTATION 3; 3.55)"), ("3.55", ""))
        self.assertEqual(pw.pt_ghost_ua_parse("curl/8"), ("", ""))


class TestPupAndHashes(GhostBase):
    def write(self, name, data):
        p = os.path.join(self.dir, name)
        pw.pt_ghost_write(p, data)
        return p

    def test_valid_and_corrupt(self):
        good = pw.pt_ghost_pup_bytes(b"x" * 100)
        self.assertTrue(pw.pt_ghost_pup_check(self.write("g", good))[0])
        self.assertFalse(pw.pt_ghost_pup_check(self.write("m", pw.pt_ghost_pup_bytes(b"x", magic=b"NOTAPUP!")))[0])
        self.assertFalse(pw.pt_ghost_pup_check(self.write("s", pw.PT_GHOST_MAGIC))[0])
        self.assertFalse(pw.pt_ghost_pup_check(self.write("t", good[:-1]))[0])
        self.assertFalse(pw.pt_ghost_pup_check(self.write("e", b""))[0])
        self.assertFalse(pw.pt_ghost_pup_check(self.write("z", pw.pt_ghost_pup_bytes(b"x", files=0)))[0])
        self.assertFalse(pw.pt_ghost_pup_check(os.path.join(self.dir, "missing"))[0])

    def test_hashes_chunked(self):
        data = os.urandom(3 * (1 << 20) + 17)
        p = self.write("big", data)
        self.assertEqual(pw.pt_ghost_hashes(p), (hashlib.sha256(data).hexdigest(), hashlib.md5(data).hexdigest()))

    def test_identify(self):
        sha, md5, mod = self.sha, self.md5, self.mod
        self.assertEqual(pw.pt_ghost_identify(sha, md5, [mod])[0], "ok")
        self.assertEqual(pw.pt_ghost_identify("0" * 64, "0" * 32, [mod])[0], "unknown")
        self.assertEqual(pw.pt_ghost_identify(sha, "0" * 32, [mod])[0], "conflict")
        other = entry("Other", "2", sha="1" * 64, md5=md5)
        self.assertEqual(pw.pt_ghost_identify(sha, md5, [dict(mod, md5="0" * 32), other])[0], "conflict")

    def test_empty_hash_entries_never_identify(self):
        seed = pw.pt_ghost_mods_seed()
        self.assertEqual(pw.pt_ghost_identify(self.sha, self.md5, seed)[0], "unknown")
        self.assertEqual(pw.pt_ghost_identify(self.sha, self.md5, [dict(self.mod, md5="")])[0], "unknown")
        self.assertEqual(pw.pt_ghost_identify(self.sha, self.md5, [dict(self.mod, sha256="")])[0], "unknown")

    def test_seed(self):
        seed = pw.pt_ghost_mods_seed()
        self.assertEqual([(e["name"], e["type"]) for e in seed[:4]],
                         [("Evilnat", "CFW"), ("Rebug", "CFW"), ("Habib", "CFW"), ("Ferrox", "CFW")])
        for e in seed[:4]:
            self.assertEqual((e["version"], e["firmware"], e["sha256"], e["md5"], e["build"]), ("", "", "", "", ""))
        hen = seed[4:]
        self.assertEqual(len(hen), 16)
        for e in seed:
            self.assertEqual((e["verified"], e["preferred"], e["sha256"], e["supported_groups"]), (False, False, "", []))
            self.assertEqual(set(e), {"name", "version", "firmware", "type", "build", "sha256", "md5", "supported_groups", "preferred", "verified"})
        for e in hen:
            self.assertEqual((e["name"], e["version"], e["type"]), ("PS3HEN", "3.6.0", "HEN"))
            self.assertRegex(e["md5"], r"^[0-9a-f]{32}$")
        self.assertEqual(len({e["md5"] for e in hen}), 16)
        got = {(e["firmware"], e["build"]): e["md5"] for e in hen}
        self.assertEqual(got[("4.93", "CEX")], "68b03e5cf88b8070735b3eb0d8151fd4")
        self.assertEqual(got[("4.80", "CEX")], "84941ca5039d296b7926ab0e740329ac")
        self.assertEqual(got[("4.82", "DEX")], "5c1001da3cde37be2ad7a5a81df025ff")
        self.assertEqual(got[("4.84", "DEX")], "ac212c2a0554f9c38da68865a2e72ef3")
        self.assertEqual(sorted(fw for fw, b in got if b == "CEX"), [f"4.{n}" for n in range(80, 94)])

    def test_mods_clean_rejects_bad_hashes(self):
        c = pw.pt_ghost_mods_clean([dict(self.mod, sha256="zz", firmware="4.82"), {"nope": 1}, "x", dict(self.mod, name=""),
                                    dict(self.mod, firmware="abc")])
        self.assertEqual(len(c), 2)
        self.assertEqual((c[0]["sha256"], c[0]["firmware"], c[1]["firmware"]), ("", "4.82", ""))


class TestVerify(GhostBase):
    def test_identified_valid(self):
        text, r = self.verify()
        self.assertTrue(r["valid"])
        self.assertIn(f"SHA-256: {self.sha}", text)
        self.assertIn(f"MD5:     {self.md5}", text)
        self.assertIn("Detected: CFW TestFixture 1.0 (identified by hash)", text)
        self.assertIn("Compatibility: POSSIBLE", text)
        self.assertIn("TestFixture 1.0 - recommended for this console.", text)
        self.assertTrue(text.rstrip().endswith("USB UPDATE: VALID"))

    def test_typed_expected_match(self):
        text, r = self.verify([self.sha, self.md5, ""])
        self.assertIn("SHA-256: MATCH", text)
        self.assertIn("MD5: MATCH", text)
        self.assertTrue(r["valid"])

    def test_sha_mismatch(self):
        text, r = self.verify(["0" * 64, self.md5, ""])
        self.assertIn("SHA-256: MISMATCH", text)
        self.assertIn("MD5: MATCH", text)
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertFalse(r["valid"])

    def test_md5_mismatch(self):
        text, r = self.verify([self.sha, "0" * 32, ""])
        self.assertIn("MD5: MISMATCH", text)
        self.assertFalse(r["valid"])

    def test_bad_expected_format(self):
        text, r = self.verify(["abc", "", ""])
        self.assertIn("SHA-256: MISMATCH", text)
        self.assertFalse(r["valid"])

    def test_claim_from_known_mods_entry(self):
        text, r = self.verify(["", "", "TestFixture 1.0"])
        self.assertIn("SHA-256: MATCH", text)
        self.assertTrue(r["valid"])

    def test_claim_differs_from_hash(self):
        other = entry("Other", "9", sha="1" * 64, md5="2" * 32)
        text, r = self.verify(["", "", "Other 9"], mods=[self.mod, other])
        self.assertIn("SHA-256: MISMATCH", text)
        self.assertFalse(r["valid"])

    def test_hashes_on_different_entries(self):
        a = dict(self.mod, md5="0" * 32)
        b = entry("Other", "2", sha="1" * 64, md5=self.md5)
        text, r = self.verify(mods=[a, b])
        self.assertIn("different known_mods.json entries", text)
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertFalse(r["valid"])

    def test_unknown_refused_and_accepted(self):
        text, r = self.verify(["", "", "Evilnat 4.92", "n"], mods=pw.pt_ghost_mods_seed())
        self.assertIn("Detected: UNKNOWN (not in known_mods.json)", text)
        self.assertIn("Your claim: 'Evilnat 4.92' - not verified", text)
        self.assertIn("Are you sure? [y/n]", text)
        self.assertFalse(r["valid"])
        text, r = self.verify(["", "", "", "y", ""], mods=pw.pt_ghost_mods_seed(), model="CECH-2004A")
        self.assertTrue(r["valid"])
        self.assertIn("No single recommendation", text)

    def test_missing_pup_and_corrupt_pup(self):
        os.remove(self.pup)
        text, r = self.verify()
        self.assertIn("Missing: /PS3/UPDATE/PS3UPDAT.PUP", text)
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertFalse(os.path.exists(self.pup))
        pw.pt_ghost_write(self.pup, pw.pt_ghost_pup_bytes(b"x", magic=b"NOTAPUP!"))
        text, r = self.verify()
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertNotIn("SHA-256:", text)

    def test_lowercase_folder_names(self):
        low = os.path.join(self.dir, "usb2", "ps3", "update")
        pw.pt_ghost_mkdir(low)
        pw.pt_ghost_write(os.path.join(low, "ps3updat.pup"), pw.pt_ghost_pup_bytes(b"abc"))
        self.assertTrue(pw.pt_ghost_ci(os.path.join(self.dir, "usb2"), "PS3", "UPDATE", "PS3UPDAT.PUP"))

    def test_not_possible_with_hen_recommendation(self):
        hen = entry("PS3HEN", "", "HEN")
        text, r = self.verify(mods=[self.mod, hen], model="CECH-3001A")
        self.assertIn("NOT POSSIBLE", text)
        self.assertIn("CFW not compatible with this console. Recommended: HEN PS3HEN", text)
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertFalse(r["valid"])

    def test_hen_preferred_wins_and_none(self):
        h1, h2 = entry("HenA", "1", "HEN"), entry("HenB", "2", "HEN", preferred=True)
        text, _ = self.verify(mods=[self.mod, h1, h2], model="CECH-4001B")
        self.assertIn("Recommended: HEN HenB 2", text)
        text, _ = self.verify(mods=[self.mod], model="CECH-4001B")
        self.assertIn("No recommendation available", text)

    def test_25xx_minver_flow(self):
        text, r = self.verify(["", "", "", "CECH-2504A", "3.56"], model=None)
        self.assertTrue(r["valid"])
        self.assertIn("Memory: NOR", text)
        pw.PT_GHOST.update(model=None, minver=None)
        text, r = self.verify(["", "", "", "CECH-2504A", ""], model=None)
        self.assertFalse(r["valid"])
        self.assertIn("minver check", text)

    def test_unknown_model_stops(self):
        text, r = self.verify(model="CECH-9999")
        self.assertIn("NOT POSSIBLE", text)
        self.assertFalse(r["valid"])

    def test_recommendations(self):
        comp = pw.check_cech_compatibility("CECH-2004A")
        a, b = entry("A", "4.90"), entry("B", "4.92")
        self.assertEqual(pw.pt_ghost_recommend([a, b], comp)["entry"], b)
        self.assertEqual(pw.pt_ghost_recommend([a, dict(b, preferred=True)], comp)["entry"]["name"], "B")
        self.assertEqual(pw.pt_ghost_recommend([dict(a, preferred=True), b], comp)["entry"]["name"], "A")
        self.assertIsNone(pw.pt_ghost_recommend([entry("C", "4.92"), b], comp)["entry"])      # tie at the highest version: none
        self.assertIsNone(pw.pt_ghost_recommend(pw.pt_ghost_mods_seed(), comp)["entry"])
        only_slim30 = entry("G", "4.9", groups=["SLIM_30"])
        self.assertIsNone(pw.pt_ghost_recommend([only_slim30], comp)["entry"])
        self.assertEqual(pw.pt_ghost_recommend([only_slim30, a], comp)["entry"], a)
        self.assertEqual(pw.pt_ghost_recommend([a, entry("H", "", "HEN")], comp)["list"], [a])

    def test_detected_not_best_choice(self):
        better = entry("Better", "9.99", sha="1" * 64, md5="2" * 32)
        mod = dict(self.mod, preferred=False)
        text, r = self.verify(mods=[mod, better])
        self.assertIn("TestFixture 1.0 - possible, but not the best choice.", text)
        self.assertIn("Recommended CFW: Better 9.99.", text)
        self.assertTrue(r["valid"])

    def test_hen_target_skips_pup(self):
        os.remove(self.pup)
        text, r = self.verify(mods=[entry("PS3HEN", "", "HEN")], model="CECH-3001A", target="HEN")
        self.assertIn("PS3HEN.BIN not found on the USB", text)
        self.assertNotIn("PS3UPDAT", text)
        self.assertNotIn("USB UPDATE", text)
        self.assertNotIn("SHA-256", text)
        self.assertIn("Recommended: HEN PS3HEN", text)
        self.assertTrue(r["valid"])


class TestHenBin(GhostBase):
    HEN = [("4.82", "CEX", "5ab70a3f61c13b61c1680e35604e71a9"), ("4.84", "CEX", "e2e14a692a7201e07c3e5048e9851417")]

    def setUp(self):
        super().setUp()
        self.bin = os.path.join(self.usb, "PS3HEN", "ps3hen.bin")
        pw.pt_ghost_mkdir(os.path.dirname(self.bin))
        pw.pt_ghost_write(self.bin, b"fake hen build for tests")
        self.bmd5 = hashlib.md5(b"fake hen build for tests").hexdigest()
        self.hens = [entry("PS3HEN", "3.6.0", "HEN", md5=self.bmd5, fw="4.82"), entry("PS3HEN", "3.6.0", "HEN", md5="1" * 32, fw="4.84")]

    def hen(self, answers, mods=None, model="CECH-3001A"):
        return self.verify(answers, mods=self.hens if mods is None else mods, model=model, target="HEN")

    def test_md5_match_right_firmware(self):
        text, r = self.hen(["4.82"])
        self.assertIn(f"MD5:     {self.bmd5}", text)
        self.assertIn("Detected: HEN PS3HEN 3.6.0 (firmware 4.82", text)
        self.assertIn("identified by MD5 only", text)
        self.assertIn("Recommended: HEN PS3HEN 3.6.0 (firmware 4.82", text)
        self.assertTrue(r["valid"])
        self.assertNotIn("USB UPDATE", text)

    def test_wrong_firmware_is_not_valid(self):
        text, r = self.hen(["4.84"])
        self.assertIn("is for firmware 4.82, the console has 4.84", text)
        self.assertFalse(r["valid"])
        self.assertIn("PS3HEN.BIN is for another firmware", r["failed"])

    def test_unknown_firmware_still_checks_md5(self):
        text, r = self.hen([""])
        self.assertIn("Detected: HEN PS3HEN", text)
        self.assertTrue(r["valid"])
        self.assertIn("firmware unknown", text)

    def test_unknown_bin_needs_are_you_sure(self):
        text, r = self.hen(["4.82", "n"], mods=[self.hens[1]])
        self.assertIn("Detected: UNKNOWN (not in known_mods.json)", text)
        self.assertFalse(r["valid"])
        pw.PT_GHOST["fw"] = None
        text, r = self.hen(["4.82", "y"], mods=[self.hens[1]])
        self.assertTrue(r["valid"])

    def test_entry_without_md5_never_identifies(self):
        text, r = self.hen(["4.82", "n"], mods=[entry("PS3HEN", "3.6.0", "HEN", fw="4.82")])
        self.assertIn("Detected: UNKNOWN", text)
        self.assertFalse(r["valid"])

    def test_pup_path_still_needs_both_hashes(self):
        self.assertEqual(pw.pt_ghost_identify(self.sha, self.md5, [dict(self.mod, sha256="")])[0], "unknown")

    def test_recommend_by_firmware(self):
        pick = pw.pt_ghost_hen_pick(pw.pt_ghost_mods_seed(), "4.82")["entry"]
        self.assertEqual((pick["firmware"], pick["build"]), ("4.82", "CEX"))
        self.assertEqual(pw.pt_ghost_hen_pick(pw.pt_ghost_mods_seed(), "4.84")["entry"]["build"], "CEX")
        self.assertIsNone(pw.pt_ghost_hen_pick(pw.pt_ghost_mods_seed(), "4.70")["entry"])
        self.assertIsNone(pw.pt_ghost_hen_pick(pw.pt_ghost_mods_seed(), None)["entry"])
        self.assertIn("firmware unknown", pw.pt_ghost_hen_text(pw.pt_ghost_hen_pick(pw.pt_ghost_mods_seed(), None)))
        self.assertEqual(pw.pt_ghost_hen_pick([], None)["entry"], None)
        self.assertEqual(pw.pt_ghost_hen_text(pw.pt_ghost_hen_pick([], None)), "No recommendation available")
        pref = dict(self.hens[1], preferred=True)
        self.assertEqual(pw.pt_ghost_hen_pick([self.hens[0], pref], "4.82")["entry"], pref)

    def test_cfw_not_possible_uses_known_firmware(self):
        pw.PT_GHOST["fw"] = "4.82"
        text, r = self.verify(["", "", ""], mods=[self.mod] + self.hens, model="CECH-3001A")
        self.assertIn("CFW not compatible with this console. Recommended: HEN PS3HEN 3.6.0 (firmware 4.82", text)

    def test_control_hen_read_only(self):
        self.mods(self.hens)
        pw.PT_GHOST["on"] = True
        before = self.snapshot()
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost control -usb -hen"), ["CECH-3001A", "4.82"])
        self.assertIn("Detected: HEN PS3HEN", text)
        self.assertEqual(before, self.snapshot())

    def test_inject_hen_stops_on_firmware_mismatch(self):
        self.mods(self.hens)
        os.remove(self.pup)
        # build is for 4.82, user says 4.82, but the PS3 (simulated) reports 4.82 -> ok; make the entry 4.84 to force a mismatch
        self.mods([dict(self.hens[0], firmware="4.84")])
        text, _ = self.run_fn(pw.pt_ghost_inject, ["hen", "y", "y", "CECH-3001A", "4.84", "y"])
        self.assertIn("process completed", text)
        self.assertIn("is for firmware 4.84 but the PS3 reports 4.82", text)
        self.assertNotIn("HEN needs no PUP", text)
        self.assertIn("server closed.", text)


class TestControlUsb(GhostBase):
    def test_read_only_and_alias(self):
        self.mods([self.mod])
        pw.PT_GHOST["on"] = True
        before = self.snapshot()
        a, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost control -usb"), ["", "", "", "CECH-2004A"])
        pw.PT_GHOST["model"] = None
        b, _ = self.run_fn(lambda: pw.pt_ghost_route("GHOST CHECK -USB"), ["", "", "", "CECH-2004A"])
        self.assertEqual(a, b)
        self.assertIn("USB UPDATE: VALID", a)
        self.assertNotIn("Continue?", a)
        self.assertNotIn("8080", a)
        self.assertEqual(before, self.snapshot())

    def test_missing_known_mods_is_not_created(self):
        pw.PT_GHOST["on"] = True
        self.run_fn(lambda: pw.pt_ghost_route("ghost control -usb"), ["", "", "", "n"])
        self.assertFalse(os.path.exists(pw.pt_ghost_mods_path()))

    def test_no_usb(self):
        pw.PT_GHOST["usb"] = []
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost control -usb"))
        self.assertIn("no removable USB drive found", text)


class TestKnownModsFile(GhostBase):
    def test_created_only_after_two_yes(self):
        path = pw.pt_ghost_mods_path()
        self.assertFalse(os.path.exists(path))
        mods, st = self.run_fn(lambda: pw.pt_ghost_mods_load(create=True), ["y", "n"])[1]
        self.assertFalse(os.path.exists(path))
        mods, st = self.run_fn(lambda: pw.pt_ghost_mods_load(create=True), ["n"])[1]
        self.assertFalse(os.path.exists(path))
        mods, st = self.run_fn(lambda: pw.pt_ghost_mods_load(create=True), ["y", "y"])[1]
        self.assertEqual(st, "created")
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, pw.pt_ghost_mods_seed())

    def test_load_without_create_never_writes(self):
        pw.pt_ghost_mods_load()
        self.assertFalse(os.path.exists(pw.pt_ghost_mods_path()))

    def test_corrupt_file_falls_back_to_seed(self):
        pw.pt_ghost_write(pw.pt_ghost_mods_path(), b"{not json")
        mods, st = pw.pt_ghost_mods_load()
        self.assertEqual(mods, pw.pt_ghost_mods_seed())
        self.assertIn("unreadable", st)


class TestInjectFlow(GhostBase):
    ANS = ["cfw", "y", "y", "", "", "", "CECH-2004A", "y", "y", "y"]

    def setUp(self):
        super().setUp()
        self.mods([self.mod])
        self.html = os.path.join(self.usb, "ghost.html")

    def test_ghost_html_content(self):
        h = pw.pt_ghost_html_file("192.0.2.10")
        self.assertIn('<meta http-equiv="refresh" content="0; url=http://192.0.2.10:8080">', h)
        self.assertIn('window.location.replace("http://192.0.2.10:8080")', h)
        self.assertNotIn("https", h)

    def test_full_flow_empty_redirect(self):
        pw.FLASHER_REDIRECT_URL = ""
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS)
        for s in ("process completed", "192.0.2.20", "00:19:C5:00:00:01", "4.82", "531.22.8", "CECH-2004A", "NOR", "Full CFW",
                  "In plain words:", "Are you sure? [y/n] y", "redirect not configured", "server closed."):
            self.assertIn(s, text)
        self.assertNotIn("Patch", text)
        with open(self.html, encoding="utf-8") as f:
            self.assertEqual(f.read(), pw.pt_ghost_html_file("192.0.2.10"))
        with open(os.path.join(pw.PT_GHOST["logdir"], "ghost.log"), encoding="utf-8") as f:
            log = f.read()
        self.assertIn("process completed", log)
        self.assertIn("written", log)

    def test_configured_redirect_and_warning(self):
        pw.FLASHER_REDIRECT_URL = "http://192.0.2.10:9000/flash/index.html"
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS + ["nor"])
        self.assertIn("the right button for this console is: NOR", text)
        self.assertIn("Ghost never presses NOR, NAND or Patch", text)
        self.assertIn("NOR matches the model (NOR).", text)
        self.assertIn("back up the ORIGINAL flash", text)
        self.assertIn("brick", text)
        self.assertIn("redirecting the PS3", text)
        self.assertNotIn("redirect not configured", text)

    def test_button_check(self):
        pw.FLASHER_REDIRECT_URL = "http://192.0.2.10:9000/flash"
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS + ["nand"])
        self.assertIn("STOP: you pressed NAND but this model uses NOR", text)
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "", "", "", "y", "y", "y", "y"])
        self.assertIn("nothing pressed yet", text)
        for exp, got, want in (("NOR", "nor", "match"), ("NAND", "nand", "match"), ("NAND", "nor", "mismatch"), ("unknown", "nor", "mismatch")):
            self.assertEqual(self.run_fn(lambda: pw.pt_ghost_check_button(exp), [got])[1], want)
        self.assertEqual(self.run_fn(lambda: pw.pt_ghost_check_button("NOR"), ["maybe"])[1], "none")

    def test_no_button_question_without_redirect_or_consent(self):
        pw.FLASHER_REDIRECT_URL = ""
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS)
        self.assertNotIn("Which button", text)
        pw.FLASHER_REDIRECT_URL = "http://192.0.2.10:9000/flash"
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS[:-1] + ["n"])
        self.assertNotIn("Which button", text)

    def test_redirect_served_when_ready(self):
        st = pw.pt_ghost_state_new("127.0.0.1")
        srv = pw.pt_ghost_server_open(st, "127.0.0.1", 0)
        try:
            url = f"http://127.0.0.1:{srv.server_address[1]}/"
            st["ready"], st["redirect"] = True, "http://192.0.2.10:9000/flash"
            _, body, _ = pw.pt_ghost_http_get(url)
            self.assertIn('content="0; url=http://192.0.2.10:9000/flash"', body)
            self.assertNotIn(PS3_PAGE, body)
        finally:
            pw.pt_ghost_server_close(srv)

    def test_second_answer_not_y_cancels(self):
        pw.FLASHER_REDIRECT_URL = "http://192.0.2.10:9000/flash"
        for i, last in enumerate(("n", "")):
            ans = self.ANS[:-1] + [last] if i == 0 else ["cfw", "", "", "", "y", "y", last]    # 2nd run: ghost.html up to date, model cached
            text, _ = self.run_fn(pw.pt_ghost_inject, ans)
            self.assertIn("cancelled safely", text)
            self.assertNotIn("redirecting the PS3", text)
            self.assertIn("server closed.", text)

    def test_first_answer_not_y_cancels(self):
        text, _ = self.run_fn(pw.pt_ghost_inject, self.ANS[:-2] + ["n"])
        self.assertIn("cancelled safely", text)
        self.assertIn("server closed.", text)

    def test_continue_after_verify_cancels(self):
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "y", "", "", "", "CECH-2004A", "n"])
        self.assertIn("cancelled. Nothing was started.", text)
        self.assertNotIn("temporary server", text)

    def test_not_valid_update_stops_before_server(self):
        self.mods([dict(self.mod, md5="0" * 32)])
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "y", "", "", ""])
        self.assertIn("USB UPDATE: NOT VALID", text)
        self.assertNotIn("temporary server", text)

    def test_write_needs_two_yes_and_never_silently_overwrites(self):
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "n"])
        self.assertFalse(os.path.exists(self.html))
        self.assertIn("not written", text)
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "n"])
        self.assertFalse(os.path.exists(self.html))
        pw.pt_ghost_write(self.html, b"mine")
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "n"])
        with open(self.html, "rb") as f:
            self.assertEqual(f.read(), b"mine")
        self.assertIn("OVERWRITE", text)

    def test_creates_update_folder_only_after_confirmation(self):
        upd = os.path.dirname(self.pup)
        os.remove(self.pup)
        os.rmdir(upd)
        self.run_fn(pw.pt_ghost_inject, ["cfw", "n"])
        self.assertFalse(os.path.isdir(upd))
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "y", "y", "y"])
        self.assertTrue(os.path.isdir(upd))
        self.assertIn("Missing: /PS3/UPDATE/PS3UPDAT.PUP", text)
        self.assertFalse(os.path.exists(self.pup))

    def test_hen_flow(self):
        self.mods([entry("PS3HEN", "", "HEN")])
        os.remove(self.pup)
        text, _ = self.run_fn(pw.pt_ghost_inject, ["hen", "y", "y", "CECH-3001A", "", "y", "y", "y"])
        self.assertIn("process completed", text)
        self.assertIn("HEN needs no PUP", text)
        self.assertFalse(os.path.exists(self.pup))

    def test_redirect_url_validation(self):
        ok = pw.pt_ghost_redirect_ok
        self.assertEqual(ok("http://192.0.2.10:9000/x", "192.0.2.10"), "")
        self.assertEqual(ok("http://192.0.2.10/x", "192.0.2.10"), "")
        for bad in ("", "http://localhost:9000/", "http://127.0.0.1:9000/", "https://192.0.2.10/", "http://example.com/",
                    "http://192.0.2.10:9000/a b", 'http://192.0.2.10/"x', "javascript:alert(1)"):
            self.assertNotEqual(ok(bad, "192.0.2.10"), "", bad)
        self.assertIn("must use this PC's IP", ok("http://192.0.2.11/", "192.0.2.10"))
        pw.PT_GHOST["port"] = 8080
        self.assertIn("port conflict", ok("http://192.0.2.10:8080/", "192.0.2.10"))


class TestServer(GhostBase):
    def test_page_endpoints_and_ip_filter(self):
        st = pw.pt_ghost_state_new("127.0.0.1")
        srv = pw.pt_ghost_server_open(st, "127.0.0.1", 0)
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            code, body, _ = pw.pt_ghost_http_get(base + "/", pw.PT_GHOST_SIM["ua"])
            self.assertEqual(code, 200)
            self.assertIn(PS3_PAGE, body)
            self.assertTrue(st["ev"].is_set())
            self.assertEqual(pw.pt_ghost_ua_parse(st["ua"]), ("4.82", "531.22.8"))
            self.assertEqual(json.loads(pw.pt_ghost_http_get(base + "/status")[1])["state"], "connected")
            self.assertEqual(json.loads(pw.pt_ghost_http_get(base + "/ready")[1]), {"ready": False})
            self.assertEqual(pw.pt_ghost_http_get(base + "/nope")[0], 404)
            st["allowed"] = "192.0.2.99"
            self.assertEqual(pw.pt_ghost_http_get(base + "/")[0], 403)
            self.assertEqual(pw.pt_ghost_http_get(base + "/status")[0], 403)
        finally:
            pw.pt_ghost_server_close(srv)
        self.assertEqual(pw.pt_ghost_http_get(base + "/")[2], "refused")

    def test_status_waiting_and_post_refused(self):
        st = pw.pt_ghost_state_new("127.0.0.1")
        srv = pw.pt_ghost_server_open(st, "127.0.0.1", 0)
        try:
            base = f"http://127.0.0.1:{srv.server_address[1]}"
            self.assertEqual(json.loads(pw.pt_ghost_http_get(base + "/status")[1])["state"], "waiting")
            c = socket.create_connection(("127.0.0.1", srv.server_address[1]), 3)
            c.sendall(b"POST / HTTP/1.0\r\nContent-Length: 0\r\n\r\n")
            self.assertIn(b" 501 ", c.recv(200))
            c.close()
        finally:
            pw.pt_ghost_server_close(srv)

    def test_port_conflict_reported_not_started(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        try:
            pw.PT_GHOST["port"] = s.getsockname()[1]
            text, srv = self.run_fn(lambda: pw.pt_ghost_serve(pw.pt_ghost_state_new("127.0.0.1")))
            self.assertIsNone(srv)
            self.assertIn("is not available", text)
            self.assertIn("Not started", text)
        finally:
            s.close()

    def test_wait_times_out_and_server_closes(self):
        pw.PT_GHOST["wait"] = 0.2
        st = pw.pt_ghost_state_new("127.0.0.1")
        srv = pw.pt_ghost_server_open(st, "127.0.0.1", 0)
        port = srv.server_address[1]
        try:
            text, res = self.run_fn(lambda: pw.pt_ghost_wait(st))
            self.assertFalse(res)
        finally:
            pw.pt_ghost_server_close(srv)
        self.assertEqual(pw.pt_ghost_http_get(f"http://127.0.0.1:{port}/")[2], "refused")


class TestAfw(GhostBase):
    def test_afw_sim_report(self):
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost get -AFW PS3"), ["CECH-2004A"])
        for s in ("192.0.2.20", "00:19:C5:00:00:01", "Firmware ...... 4.82", "WebKit ........ 531.22.8", "NOR/NAND ...... NOR",
                  "CFW / HEN ..... Full CFW", "port 80 is closed"):
            self.assertIn(s, text)

    def test_get_ip_sim(self):
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost get -ip PS3"))
        self.assertIn("192.0.2.20", text)
        self.assertIn("00:19:C5:00:00:01", text)
        self.assertNotIn("192.0.2.30", text)
        self.assertNotIn("192.0.2.1 ", text)

    def test_unknown_model_says_unknown(self):
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost get -afw ps3") if pw.PT_GHOST.update(on=True) is None else 0, [""])
        self.assertIn("CECH model .... unknown", text)
        self.assertIn("NOR/NAND ...... unknown", text)


class TestSelfCheckAndSafety(GhostBase):
    def test_selftest_full_and_quick(self):
        for full in (False, True):
            bad = [r for r in pw.pt_ghost_selftest(full) if r[1]]
            self.assertEqual(bad, [], bad)
        self.assertEqual(self.snap_ok(), True)

    def snap_ok(self):
        return pw.PT_GHOST["sim_dir"] == self.dir and os.path.isdir(self.dir)

    def test_check_command(self):
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check"))
        self.assertRegex(text, r"(\d+)/\1 Ghost checks passed")

    def test_scan_clean_and_commands_unchanged(self):
        import ast
        with open(os.path.join(HERE, "pwsh.py"), encoding="utf-8") as f:
            tree = ast.parse(f.read())
        self.assertEqual(pw.pt_upd_scan(tree), [])
        self.assertFalse([n for n in pw.NOMI if "ghost" in n.lower()])
        self.assertNotIn("ghost", pw.CMDLETS)

    def test_no_forbidden_content(self):
        with open(os.path.join(HERE, "src", "20_ghost.py"), encoding="utf-8") as f:
            src = f.read()
        self.assertNotRegex(src, r"https?://(?!\{|<|%|127\.0\.0\.1|192\.0\.2)[a-z0-9.-]+\.[a-z]{2,}")
        for word in ("exploit_payload", "shellcode", ".pkg", "dev_flash"):
            self.assertNotIn(word, src)
        self.assertEqual(pw.FLASHER_REDIRECT_URL, "")

    def test_version(self):
        with open(os.path.join(HERE, "src", "21_parser_logo_main.py"), encoding="utf-8") as f:
            self.assertIn('out("Phetarc-Cobra v0.0.2")', f.read())

    def test_main_loop_in_simulate(self):
        import subprocess
        script = "Cobra switch to Ghost\nn\nghost help\nGhost switch to Cobra\nghost get -ip PS3\nexit\n"
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "pwsh.py"), "--simulate"], input=script,
                           capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONUTF8="1"))
        out = re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07", "", p.stdout)
        self.assertIn("v0.0.2", out)
        self.assertIn("now you are on ghost. have fun!", out)
        self.assertIn("switching back to Cobra... now you are on Cobra.", out)
        self.assertIn("ghost get -ip PS3", out)
        self.assertEqual(out.count("is not recognized"), 1)


class TestHfwStages(GhostBase):
    """HFW: ghost check -usbN hfw|cfw and the stage commands ghost inject hfw / patch / cfw."""

    def put(self, version, payload=b"x" * 60):
        pw.pt_ghost_write(self.pup, pw.pt_ghost_pup_bytes(payload, version=version))
        return pw.pt_ghost_hashes(self.pup)

    def hfw(self, answers=("", ""), mods=()):
        self.mods(list(mods))
        return self.run_fn(lambda: pw.verify_usb_hfw(self.usb), answers)

    def test_pup_version_reader(self):
        self.put("4.93")
        self.assertEqual(pw.pt_ghost_pup_version(self.pup), "4.93")
        self.put("4.90")
        self.assertEqual(pw.pt_ghost_pup_version(self.pup), "4.90")
        pw.pt_ghost_write(self.pup, pw.pt_ghost_pup_bytes(b"x" * 60))
        self.assertEqual(pw.pt_ghost_pup_version(self.pup), "")
        pw.pt_ghost_write(self.pup, b"not a pup")
        self.assertEqual(pw.pt_ghost_pup_version(self.pup), "")
        self.assertEqual(pw.pt_ghost_pup_version(os.path.join(self.dir, "missing.pup")), "")

    def test_valid_with_known_hfw_entry(self):
        sha, md5 = self.put("4.93")
        text, res = self.hfw(mods=[entry("HFW", "4.93.1", "HFW", sha=sha, md5=md5, fw="4.93")])
        self.assertTrue(res["valid"], text)
        self.assertIn("USB HFW: VALID", text)
        self.assertIn("Firmware in the PUP: 4.93 (accepted", text)

    def test_valid_with_both_typed_hashes(self):
        sha, md5 = self.put("4.91")
        text, res = self.hfw(answers=(sha, md5))
        self.assertTrue(res["valid"], text)
        self.assertIn("both hashes you typed match", text)

    def test_all_three_firmwares_accepted_and_others_refused(self):
        for fw, ok in (("4.90", True), ("4.91", True), ("4.93", True), ("4.92", False), ("4.82", False), ("4.88", False)):
            sha, md5 = self.put(fw)
            text, res = self.hfw(answers=(sha, md5))
            self.assertEqual(res["valid"], ok, f"{fw}: {text}")
            if not ok:
                self.assertIn("NOT accepted", text)
                self.assertIn("USB HFW: NOT VALID", text)

    def test_unknown_hfw_without_hashes_is_refused(self):
        self.put("4.93")
        text, res = self.hfw()
        self.assertFalse(res["valid"])
        self.assertIn("HFW not verified", text)
        self.assertIn("UNKNOWN", text)

    def test_one_typed_hash_is_not_enough(self):
        sha, md5 = self.put("4.93")
        text, res = self.hfw(answers=(sha, ""))
        self.assertFalse(res["valid"], text)

    def test_hash_mismatch_refused(self):
        sha, md5 = self.put("4.93")
        text, res = self.hfw(answers=(sha, "0" * 32), mods=[entry("HFW", "4.93.1", "HFW", sha=sha, md5=md5, fw="4.93")])
        self.assertFalse(res["valid"])
        self.assertIn("MD5: MISMATCH", text)

    def test_known_entry_with_other_firmware_refused(self):
        sha, md5 = self.put("4.91")
        text, res = self.hfw(mods=[entry("HFW", "4.93.1", "HFW", sha=sha, md5=md5, fw="4.93")])
        self.assertFalse(res["valid"])
        self.assertIn("firmware differs", text)

    def test_missing_pup_version_and_bad_header(self):
        pw.pt_ghost_write(self.pup, pw.pt_ghost_pup_bytes(b"x" * 60))
        text, res = self.hfw()
        self.assertFalse(res["valid"])
        self.assertIn("cannot read version.txt", text)
        pw.pt_ghost_write(self.pup, b"junk")
        text, res = self.hfw()
        self.assertFalse(res["valid"])
        self.assertIn("PUP header", text)
        os.remove(self.pup)
        text, res = self.hfw()
        self.assertIn("Missing: /PS3/UPDATE/PS3UPDAT.PUP", text)

    def test_known_constant_is_well_formed(self):
        for fw, md5, label in pw.PT_GHOST_HFW_KNOWN:
            self.assertIn(fw, pw.PT_GHOST_HFW_FW)
            self.assertRegex(md5, r"^[0-9a-f]{32}$")
        self.assertEqual(pw.PT_GHOST_HFW_FW, ("4.90", "4.91", "4.93"))

    def test_check_usb0_is_read_only_and_routed(self):
        sha, md5 = self.put("4.93")
        self.mods([entry("HFW", "4.93.1", "HFW", sha=sha, md5=md5, fw="4.93")])
        pw.PT_GHOST["on"] = True
        before = self.snapshot()
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check -usb0 hfw"), ["", ""])
        self.assertIn("USB HFW: VALID", text)
        self.assertEqual(before, self.snapshot())
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("Ghost  CHECK -USB0 HFW"), ["", ""])
        self.assertIn("USB HFW: VALID", text)

    def test_check_usb0_cfw(self):
        self.mods([self.mod])
        pw.PT_GHOST["on"] = True
        before = self.snapshot()
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check -usb0 cfw"), ["", "", "", "CECH-2004A"])
        self.assertIn("USB UPDATE: VALID", text)
        self.assertEqual(before, self.snapshot())

    def test_check_usb_wrong_drive_number_and_old_alias(self):
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check -usb5 hfw"))
        self.assertIn("no such USB drive", text)
        self.mods([self.mod])
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check -usb"), ["", "", "", "CECH-2004A"])
        self.assertIn("USB UPDATE: VALID", text)
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost check -usb0 xyz"))
        self.assertIn("unknown command", text)

    def test_inject_hfw_sets_stage_and_prints_tutorial(self):
        sha, md5 = self.put("4.93")
        self.mods([])
        text, _ = self.run_fn(pw.pt_ghost_inject_hfw, [sha, md5])
        self.assertEqual(pw.PT_GHOST["stage"], "hfw_ok")
        for line in pw.PT_GHOST_TUT_HFW:
            self.assertIn(line, text)
        self.assertIn("Update via Storage Media", text)

    def test_inject_hfw_invalid_does_not_set_stage(self):
        self.put("4.82")
        self.mods([])
        text, _ = self.run_fn(pw.pt_ghost_inject_hfw, ["", ""])
        self.assertIsNone(pw.PT_GHOST["stage"])
        self.assertNotIn("How to install the HFW", text)
        self.assertIn("stopped.", text)

    def test_inject_cfw_sets_stage_and_prints_tutorial(self):
        self.mods([self.mod])
        text, _ = self.run_fn(pw.pt_ghost_inject_cfw, ["", "", "", "CECH-2004A"])
        self.assertEqual(pw.PT_GHOST["stage"], "cfw_ok")
        for line in pw.PT_GHOST_TUT_CFW:
            self.assertIn(line, text)
        self.assertIn("patch stage", text)

    def test_inject_cfw_invalid_does_not_set_stage(self):
        self.mods([self.mod])
        text, _ = self.run_fn(pw.pt_ghost_inject_cfw, ["", "0" * 32, "", ])
        self.assertIsNone(pw.PT_GHOST["stage"])
        self.assertNotIn("How to install the CFW", text)

    def patch_run(self, answers, ua_fw="4.93"):
        keep = pw.PT_GHOST_SIM["ua"]
        pw.PT_GHOST_SIM["ua"] = keep.replace("PLAYSTATION 3 4.82", f"PLAYSTATION 3 {ua_fw}")
        pw.FLASHER_REDIRECT_URL = "http://192.0.2.10:9000/flash/index.html"
        try:
            return self.run_fn(lambda: pw.pt_ghost_inject("patch"), answers)
        finally:
            pw.PT_GHOST_SIM["ua"] = keep

    def test_patch_stage_full_flow(self):
        pw.PT_GHOST["stage"] = "hfw_ok"
        text, _ = self.patch_run(["y", "y", "CECH-2004A", "y", "y", "y", "nor"])
        self.assertIn("B) console check (no PUP is needed at this stage)", text)
        self.assertNotIn("USB UPDATE", text)
        self.assertIn("process completed", text)
        self.assertIn("NOR matches the model (NOR)", text)
        self.assertIn("ghost inject cfw", text)
        self.assertEqual(pw.PT_GHOST["stage"], "patch_done")

    def test_patch_stage_needs_hfw_first(self):
        text, _ = self.patch_run(["n"])
        self.assertIn("run 'ghost inject hfw' first.", text)
        self.assertNotIn("A) USB", text)
        self.assertIsNone(pw.PT_GHOST["stage"])

    def test_patch_stage_asks_when_stage_is_unknown_and_accepts_y(self):
        text, _ = self.patch_run(["y", "y", "y", "CECH-2004A", "y", "y", "y", "nor"])
        self.assertEqual(pw.PT_GHOST["stage"], "patch_done")

    def test_patch_stage_stops_if_ps3_is_not_on_an_hfw_firmware(self):
        pw.PT_GHOST["stage"] = "hfw_ok"
        text, _ = self.patch_run(["y", "y", "CECH-2004A", "y"], ua_fw="4.82")
        self.assertIn("STOP: the PS3 reports firmware 4.82", text)
        self.assertNotIn("redirecting the PS3", text)
        self.assertEqual(pw.PT_GHOST["stage"], "hfw_ok")

    def test_patch_stage_stops_for_models_without_cfw(self):
        pw.PT_GHOST["stage"] = "hfw_ok"
        text, _ = self.patch_run(["y", "y", "CECH-3001A"])
        self.assertIn("CFW is not possible for this console", text)
        self.assertNotIn("temporary server", text)

    def test_patch_stage_never_presses_buttons_and_writes_only_ghost_html(self):
        pw.PT_GHOST["stage"] = "hfw_ok"
        before = {k for k in self.snapshot()}
        self.patch_run(["y", "y", "CECH-2004A", "y", "y", "y", "nor"])
        added = {os.path.basename(k[0]) for k in set(self.snapshot()) - before}
        self.assertTrue(added <= {"ghost.html", "ghost.log"}, added)

    def test_full_inject_trigger_is_unchanged(self):
        self.mods([self.mod])
        pw.FLASHER_REDIRECT_URL = ""
        text, _ = self.run_fn(pw.pt_ghost_inject, ["cfw", "y", "y", "", "", "", "CECH-2004A", "y", "y", "y"])
        self.assertIn("USB UPDATE: VALID", text)
        self.assertIn("redirect not configured", text)

    def test_routing_of_stage_commands_and_help(self):
        pw.PT_GHOST["on"] = True
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost help"))
        for c in ("ghost check -usb0 hfw", "ghost inject hfw", "ghost inject patch", "ghost check -usb0 cfw", "ghost inject cfw"):
            self.assertIn(c, text)
        pw.PT_GHOST["on"] = False
        for c in ("ghost check -usb0 hfw", "ghost inject hfw", "ghost inject patch", "ghost inject cfw"):
            self.assertFalse(pw.pt_ghost_route(c), c)

    def test_ps3_exploit_tutorial(self):
        pw.PT_GHOST["on"] = True
        for kind, lines in (("hfw", pw.PT_GHOST_TUT_HFW), ("cfw", pw.PT_GHOST_TUT_CFW)):
            before = self.snapshot()
            text, res = self.run_fn(lambda: pw.pt_ghost_route(f"Ghost PS3-Exploit tutorial {kind.upper()}"))
            self.assertTrue(res)
            self.assertEqual(text.strip(), "\n".join(lines))
            self.assertIn("Update via Storage Media", text)
            self.assertEqual(before, self.snapshot())
        text, _ = self.run_fn(lambda: pw.pt_ghost_route("ghost ps3-exploit tutorial xyz"))
        self.assertIn("unknown command", text)
        pw.PT_GHOST["on"] = False
        self.assertFalse(pw.pt_ghost_route("ghost ps3-exploit tutorial cfw"))

    def test_switch_to_ghost_resets_stage(self):
        pw.PT_GHOST["stage"] = "cfw_ok"
        self.run_fn(lambda: pw.pt_ghost_route("Cobra switch to Ghost"))
        self.assertIsNone(pw.PT_GHOST["stage"])

    def test_mods_clean_keeps_hfw_type_and_recommend_ignores_it(self):
        m = pw.pt_ghost_mods_clean([entry("HFW", "4.93.1", "HFW", md5="a" * 32, fw="4.93"), entry("X", "1.0", "weird")])
        self.assertEqual([e["type"] for e in m], ["HFW", "CFW"])
        comp = pw.check_cech_compatibility("CECH-2004A")
        rec = pw.pt_ghost_recommend(m, comp)
        self.assertTrue(all(e["type"] == "CFW" for e in rec["list"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
