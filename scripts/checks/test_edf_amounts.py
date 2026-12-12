#!/usr/bin/env python3
"""
Automatic test, no network, of the rule for EDF amounts (scripts/edf_amounts.py, 2026-12-12) and of the three
scripts that use it: import_edf_projects.py, patch_edf_participation.py, patch_edf_amounts.py.

Until 2026-12-12 the first two read amounts with float() and no filter, so "NaN", "inf", "1e6", "1_000",
" 5 ", "-5" and non-ASCII digits were numbers, and a NaN could enter database.json (not valid JSON);
patch_edf_amounts.py refused them, but its regex used \\d (non-ASCII digits too). Review of Baresi on PR #260.
Checked:
  - read_amount: the values to refuse raise AmountError with the value in the message; the values to accept
    give a float; None and blank strings give None;
  - the three scripts import the module (one rule, not three copies);
  - import_edf_projects.py in a fake root: a raw row "NaN", "-5", "1e6", " 5 " or with Arabic-Indic digits
    makes no relationship and prints a warning with the reason; a project amount "inf" is written as null
    with a warning; the database written has no NaN or Infinity;
  - patch_edf_participation.py: a raw "1e6" for a relationship and a raw "-5" for a project amount are
    REFUSED with the reason, and the values stay as they were;
  - patch_edf_amounts.py: a card with an amount in non-ASCII digits, or a number NaN, is REFUSED, nothing
    written (exit 1);
  - (review of Gambaro) a JSON integer of 400 digits is refused with a reason, not an OverflowError traceback;
    -0.0 is read as 0.0; two valid amounts of 1e308 whose sum is inf make no relationship in the import and are
    REFUSED by patch_edf_participation.py: Infinity never enters the file.
The scripts are copied with the module into a fake root in a temporary folder: the real docs/data/ and
rawdata/ are never read or written (their md5 is checked before and after).

Usage (from the repo root):  python3 -B -I scripts/checks/test_edf_amounts.py
(exit 0 if everything passes, 1 otherwise)
"""
import copy, hashlib, json, math, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from edf_amounts import AmountError, amount_or_reason, read_amount  # noqa: E402

SCRIPTS = ("import_edf_projects.py", "patch_edf_participation.py", "patch_edf_amounts.py")

REFUSE = ["NaN", "nan", "inf", "-inf", "Infinity", "1e6", "1E6", "1_000", " 5 ", "5 ", " 5", "-5", "+5",
          "-0", "٥", "١٢.٥", "５", "1,000", "5.", ".5", "1.2.3", "0x10", "5\n",
          "9" * 400, 10 ** 400, 10 ** 309, float("nan"), float("inf"), float("-inf"), -1, -0.5, True, False, [], {}, b"5"]
ACCEPT = [("0", 0.0), ("5", 5.0), ("007", 7.0), ("44936143.62", 44936143.62), ("60000000", 60000000.0),
          ("0.30", 0.3), (0, 0.0), (-0.0, 0.0), (5, 5.0), (5.5, 5.5), (1e6, 1000000.0), (412023.14, 412023.14)]
EMPTY = [None, "", "   ", "\t", " "]


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def scrivi(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def strict_load(path):
    """json.load that fails on NaN / Infinity (Python's json accepts them by default)."""
    def bad(token):
        raise ValueError("non-JSON constant %s in %s" % (token, path))
    with open(path, encoding="utf-8") as f:
        return json.load(f, parse_constant=bad)


def card(eid):
    return {"id": eid, "name": "Card " + eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
            "sector": None, "tags": [], "sources": {},
            "history": [{"date": "2026-04-01", "source": "edf", "author": "test", "field": "*", "old": None,
                         "new": None, "description": "test"}], "validation": []}


def project_card(eid, pid, budget, contrib):
    return {"id": eid, "type": "edf_project", "name": "Project " + pid, "roles": [], "sector": None,
            "wikidata_id": None, "tags": [], "validation": [],
            "sources": {"edf_project": {"project_id": pid, "acronym": "P" + pid, "call_id": "CALL-A",
                                        "call_title": "t", "status": "Ongoing", "start_date": "2025-01-01",
                                        "end_date": "2027-12-31", "overall_budget": budget,
                                        "eu_contribution": contrib, "url": "u", "type_of_action": "x"}},
            "history": [{"date": "2026-04-23", "action": "created", "source": "edf_calls.json",
                         "author": "import_edf_projects.py", "note": "test"}]}


def row(pic, eu):
    return {"organization_name": "Org " + pic, "pic": pic, "role": "participant", "eu_contribution": eu}


def raw_project(pid, rows, budget="10", contrib="9"):
    return {"title": "Project " + pid, "acronym": "P" + pid, "project_id": pid, "status": "Ongoing",
            "start_date": "2025-01-01T00:00:00.000+0100", "end_date": "2027-12-31T00:00:00.000+0100",
            "overall_budget": budget, "eu_contribution": contrib, "url": "u", "type_of_action": "x",
            "objective": "", "participants": rows}


BAD_ROWS = {"101": "NaN", "102": "-5", "103": "1e6", "104": " 5 ", "105": "٥"}
ORGS = {"orgs": {p: {"pic": p, "db_id": "IN-0%03d" % i} for i, p in enumerate(
    ["100", "101", "102", "103", "104", "105"], start=1)}}
CARDS = [card("IN-0%03d" % i) for i in range(1, 7)]


class TestReadAmount(unittest.TestCase):
    def test_refused(self):
        for v in REFUSE:
            with self.subTest(value=v):
                with self.assertRaises(AmountError) as cm:
                    read_amount(v)
                self.assertIn(repr(v)[:20], str(cm.exception))
                number, reason = amount_or_reason(v)
                self.assertIsNone(number)
                self.assertTrue(reason)

    def test_accepted(self):
        for v, expected in ACCEPT:
            with self.subTest(value=v):
                got = read_amount(v)
                self.assertIsInstance(got, float)
                self.assertEqual(got, expected)
                self.assertEqual(math.copysign(1, got), 1.0)  # -0.0 is written as 0.0
                self.assertEqual(amount_or_reason(v), (expected, None))

    def test_empty(self):
        for v in EMPTY:
            with self.subTest(value=v):
                self.assertIsNone(read_amount(v))
                self.assertEqual(amount_or_reason(v), (None, None))

    def test_scripts_use_the_module(self):
        for s in SCRIPTS:
            with open(os.path.join(ROOT, "scripts", s), encoding="utf-8") as f:
                src = f.read()
            with self.subTest(script=s):
                self.assertIn("from edf_amounts import", src)
                self.assertNotIn("float(value)", src)  # the old unfiltered conversions


class TestScripts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in ("scripts", "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        for s in SCRIPTS + ("edf_amounts.py",):
            shutil.copy(os.path.join(ROOT, "scripts", s), os.path.join(r, "scripts", s))
        self.db = os.path.join(r, "docs", "data", "database.json")
        self.orgs = os.path.join(r, "docs", "data", "edf_orgs.json")
        self.raw = os.path.join(r, "rawdata", "edf_calls.json")
        scrivi(self.orgs, ORGS)
        self.real = [os.path.join(ROOT, "docs", "data", "database.json"),
                     os.path.join(ROOT, "docs", "data", "edf_orgs.json"),
                     os.path.join(ROOT, "rawdata", "edf_calls.json")]
        self.real_md5 = [md5(p) for p in self.real if os.path.exists(p)]

    def tearDown(self):
        self.assertEqual(self.real_md5, [md5(p) for p in self.real if os.path.exists(p)], "real data touched")
        self.tmp.cleanup()

    def run_script(self, script, *args):
        p = subprocess.run([sys.executable, "-B", "-I", os.path.join(self.tmp.name, "scripts", script)] + list(args),
                           capture_output=True, text=True, cwd=self.tmp.name)
        return p.returncode, p.stdout + p.stderr

    def test_import_refuses_bad_amounts(self):
        scrivi(self.db, {"_schema": "3.0", "_updated": "2026-01-01", "entities": copy.deepcopy(CARDS),
                         "relationships": []})
        rows = [row("100", "12.5")] + [row(p, v) for p, v in BAD_ROWS.items()]
        scrivi(self.raw, {"calls": {"CALL-A": {"title": "Call A", "projects": [
            raw_project("2001", rows, budget="inf", contrib="44936143.62")]}}})
        code, out = self.run_script("import_edf_projects.py", "--apply")
        self.assertEqual(code, 0, out)
        db = strict_load(self.db)  # no NaN / Infinity in the file
        rels = db["relationships"]
        self.assertEqual([(x["source"], x["eu_contribution"]) for x in rels], [("IN-0001", 12.5)])
        for i, (pic, v) in enumerate(BAD_ROWS.items(), start=2):
            with self.subTest(pic=pic, value=v):
                self.assertIn("IN-0%03d in EDF-0001 (P2001): 1 row without a numeric eu_contribution (PIC %s %r)"
                              % (i, pic, v), out)
                self.assertIn("not a number: PIC %s: %r" % (pic, v), out)
        self.assertIn("Skipped (rows, missing amount): 5", out)
        src = [e for e in db["entities"] if e["id"] == "EDF-0001"][0]["sources"]["edf_project"]
        self.assertEqual((src["overall_budget"], src["eu_contribution"]), (None, 44936143.62))
        self.assertIn("project 2001 overall_budget 'inf' is not a number ('inf' is not a plain decimal", out)

    def test_import_overflow_and_infinite_sum(self):
        scrivi(self.db, {"_schema": "3.0", "_updated": "2026-01-01", "entities": copy.deepcopy(CARDS),
                         "relationships": []})
        big = "1" + "0" * 308   # 1e308: valid alone, the sum of two is inf
        rows = [row("100", "12.5"), row("101", 10 ** 400), row("102", big), row("102", big)]
        scrivi(self.raw, {"calls": {"CALL-A": {"title": "Call A", "projects": [raw_project("2001", rows)]}}})
        code, out = self.run_script("import_edf_projects.py", "--apply")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        db = strict_load(self.db)  # no NaN / Infinity in the file
        self.assertEqual([(x["source"], x["eu_contribution"]) for x in db["relationships"]], [("IN-0001", 12.5)])
        self.assertIn("not a number: PIC 101: 10000000000000000000... (an integer of 401 digits) is too large", out)
        self.assertIn("IN-0003 in EDF-0001 (P2001): 2 rows to sum, the sum is not a finite number", out)
        self.assertIn("Skipped (rows, missing amount): 2", out)

    def test_participation_infinite_sum(self):
        big = "1" + "0" * 308
        rels = [{"source": "IN-0001", "target": "EDF-0001", "type": "edf_participation", "role": "participant",
                 "eu_contribution": 7.0, "created_at": "2026-04-23"}]
        scrivi(self.db, {"_schema": "3.0", "_updated": "2026-01-01",
                         "entities": copy.deepcopy(CARDS) + [project_card("EDF-0001", "2001", 10.0, 9.0)],
                         "relationships": rels})
        scrivi(self.raw, {"calls": {"CALL-A": {"title": "Call A", "_projects_fetched_at": "2026-12-10",
                                               "projects": [raw_project("2001", [row("100", big), row("100", big)])]}}})
        before = md5(self.db)
        code, out = self.run_script("patch_edf_participation.py", "--db", self.db, "--edf-orgs", self.orgs,
                                    "--raw", self.raw, "--why", "test", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("REFUSED IN-0001 -> EDF-0001: 2 raw rows to sum, but the sum is not a finite number", out)
        self.assertIn("Nothing to do.", out)
        self.assertEqual(before, md5(self.db))
        strict_load(self.db)

    def test_participation_refuses_bad_amounts(self):
        rels = [{"source": "IN-0001", "target": "EDF-0001", "type": "edf_participation", "role": "participant",
                 "eu_contribution": 7.0, "created_at": "2026-04-23"}]
        db0 = {"_schema": "3.0", "_updated": "2026-01-01",
               "entities": copy.deepcopy(CARDS) + [project_card("EDF-0001", "2001", 10.0, 9.0)],
               "relationships": rels}
        scrivi(self.db, db0)
        scrivi(self.raw, {"calls": {"CALL-A": {"title": "Call A", "_projects_fetched_at": "2026-12-10",
                                               "projects": [raw_project("2001", [row("100", "1e6")],
                                                                        budget="-5", contrib="9")]}}})
        before = md5(self.db)
        code, out = self.run_script("patch_edf_participation.py", "--db", self.db, "--edf-orgs", self.orgs,
                                    "--raw", self.raw, "--why", "test", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("REFUSED IN-0001 -> EDF-0001: raw eu_contribution is not a number (PIC 100: '1e6' is not a "
                      "plain decimal number", out)
        self.assertIn("REFUSED EDF-0001 overall_budget: raw value '-5' is not a number ('-5' is not a plain "
                      "decimal number", out)
        self.assertIn("Nothing to do.", out)
        self.assertEqual(before, md5(self.db))

    def test_amounts_refuses_bad_values(self):
        for budget, label in (("١٢", "'١٢' is not a plain decimal number"),
                              (float("nan"), "nan is not a finite number"),
                              (-3.0, "-3.0 is negative")):
            with self.subTest(value=budget):
                scrivi(self.db, {"_schema": "3.0", "_updated": "2026-01-01",
                                 "entities": [project_card("EDF-0001", "2001", budget, "9"),
                                              project_card("EDF-0002", "2002", "10", "9")],
                                 "relationships": []})
                before = md5(self.db)
                code, out = self.run_script("patch_edf_amounts.py", "--db", self.db, "--apply")
                self.assertEqual(code, 1, out)
                self.assertIn("REFUSED EDF-0001 overall_budget: " + label, out)
                self.assertIn("nothing written", out)
                self.assertEqual(before, md5(self.db))


if __name__ == "__main__":
    unittest.main(verbosity=1)
