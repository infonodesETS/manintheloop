#!/usr/bin/env python3
"""
Automatic test, no network, of scripts/add_validation.py on a fake database in a temporary folder (2026-12-12).

Checked:
  - status confirmed_no_entry (card searched on Wikidata, no element found; the form of the entries already on
    IN-1353 and IN-1356): the dry-run writes nothing; --apply without --history-letta is refused; --apply writes
    one entry {status, description, author, datestamp} at the end of validation[], with "Decisive evidence" and
    "Weak point" in the description, `_updated` set, nothing else changed (history, other cards, relationships);
    the result passes scripts/validate.py;
  - refused (exit not 0, nothing written): a card with a wikidata_id, an edf_project card, a missing or blank
    --evidence or --weak-point, an empty or blank --why (with confirmed too), a retired card, an unknown card,
    --wikidata-id with this status; the keys of the entry are checked in their order (review of Gambaro);
  - the other statuses work as before: confirmed without --evidence / --weak-point writes the --why text only;
    qid_restored still needs --wikidata-id equal to the card's QID.
The real docs/data/database.json is never read or written (its md5 is checked before and after).

Usage (from the repo root):  python3 -B -I scripts/checks/test_add_validation.py
(exit 0 if everything passes, 1 otherwise)
"""
import copy, hashlib, json, os, subprocess, sys, tempfile, unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "add_validation.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")
REAL_DB = os.path.join(ROOT, "docs", "data", "database.json")
TODAY = date.today().isoformat()
AUTHOR = "nelsonmau (proposed by Claude, approved 2026-12-12)"


def card(eid, qid=None, retired=False):
    hist = [{"date": "2026-04-01", "source": "manual", "author": "test", "field": "*", "old": None, "new": None,
             "description": "created (test)"}]
    if retired:
        hist.append({"date": "2026-05-01", "action": "entity_retired", "canonical": "IN-0001", "note": "test"})
    return {"id": eid, "name": "Card " + eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": qid,
            "sector": None, "tags": [], "sources": {}, "history": hist,
            "validation": [{"status": "needs_review", "description": "test", "author": "test",
                            "datestamp": "2026-04-01"}]}


FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01",
           "entities": [card("IN-0001"), card("IN-0002", qid="Q42"), card("IN-0003", retired=True), card("IN-0004"),
                        {"id": "EDF-0001", "type": "edf_project", "name": "Project P1", "roles": [], "sector": None,
                         "wikidata_id": None, "tags": [], "validation": [],
                         "sources": {"edf_project": {"project_id": "1001", "acronym": "P1"}},
                         "history": [{"date": "2026-04-23", "action": "created", "source": "edf_calls.json",
                                      "author": "import_edf_projects.py", "note": "test"}]}],
           "relationships": []}
NO_ENTRY = ("--status", "confirmed_no_entry",
            "--why", "Searched on Wikidata for this company: no element found",
            "--evidence", "SPARQL on P5785 (PIC 999999999), SIREN 123456789 and LEI: no result; label search on "
                          "the legal name and website search with exturlusage, 2026-12-12",
            "--weak-point", "an element under another name or without identifiers cannot be excluded",
            "--author", AUTHOR)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


class TestAddValidation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=False, indent=2)
        self.real_md5 = md5(REAL_DB) if os.path.exists(REAL_DB) else None

    def tearDown(self):
        self.assertEqual(self.real_md5, md5(REAL_DB) if os.path.exists(REAL_DB) else None, "real database touched")
        self.tmp.cleanup()

    def run_script(self, *args):
        p = subprocess.run([sys.executable, "-B", "-I", SCRIPT, *args, "--db", self.db],
                           capture_output=True, text=True, cwd=self.tmp.name)
        return p.returncode, p.stdout + p.stderr

    def load(self):
        with open(self.db, encoding="utf-8") as f:
            return json.load(f)

    def refused(self, *args, msg):
        before = md5(self.db)
        code, out = self.run_script(*args)
        self.assertNotEqual(code, 0, out)
        self.assertIn(msg, out)
        self.assertEqual(before, md5(self.db), "a refused run wrote the database")

    def test_dry_run_writes_nothing(self):
        before = md5(self.db)
        code, out = self.run_script("IN-0001", *NO_ENTRY)
        self.assertEqual(code, 0, out)
        self.assertIn("DRY-RUN: nessuna modifica scritta.", out)
        self.assertIn('"status": "confirmed_no_entry"', out)
        self.assertEqual(before, md5(self.db))

    def test_apply_needs_history_letta(self):
        self.refused("IN-0001", *NO_ENTRY, "--apply", msg="serve --history-letta")

    def test_apply_writes_one_entry(self):
        code, out = self.run_script("IN-0001", *NO_ENTRY, "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        db = self.load()
        e = db["entities"][0]
        self.assertEqual(e["validation"][:-1], FAKE_DB["entities"][0]["validation"])
        v = e["validation"][-1]
        self.assertEqual(list(v), ["status", "description", "author", "datestamp"])  # keys and order of IN-1353, IN-1356
        self.assertEqual(v["status"], "confirmed_no_entry")
        self.assertEqual(v["author"], AUTHOR)
        self.assertEqual(v["datestamp"], TODAY)
        self.assertEqual(v["description"],
                         "Searched on Wikidata for this company: no element found. Decisive evidence: SPARQL on P5785 "
                         "(PIC 999999999), SIREN 123456789 and LEI: no result; label search on the legal name and "
                         "website search with exturlusage, 2026-12-12. Weak point: an element under another name or "
                         "without identifiers cannot be excluded.")
        self.assertEqual(db["_updated"], TODAY)
        expected = copy.deepcopy(FAKE_DB)
        expected["_updated"] = TODAY
        expected["entities"][0]["validation"].append(v)
        self.assertEqual(db, expected)  # nothing else changed
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("VALIDATION PASSED", p.stdout)

    def test_refusals(self):
        self.refused("IN-0002", *NO_ENTRY, msg="ha wikidata_id Q42")
        self.refused("IN-0003", *NO_ENTRY, msg="e una scheda ritirata")
        self.refused("IN-0099", *NO_ENTRY, msg="IN-0099 non esiste")
        base = list(NO_ENTRY)
        i = base.index("--evidence")
        self.refused("IN-0001", *(base[:i] + base[i + 2:]), msg="serve --evidence")
        self.refused("IN-0001", *(base[:i] + ["--evidence", "  "] + base[i + 2:]), msg="serve --evidence")
        j = base.index("--weak-point")
        self.refused("IN-0001", *(base[:j] + base[j + 2:]), msg="serve --weak-point")
        self.refused("IN-0001", *(base[:j] + ["--weak-point", "   "] + base[j + 2:]), msg="serve --weak-point")
        k = base.index("--why")
        for empty in ("", "   "):
            self.refused("IN-0001", *(base[:k] + ["--why", empty] + base[k + 2:]), msg="--why vuoto")
            self.refused("IN-0004", "--status", "confirmed", "--why", empty, msg="--why vuoto")
        self.refused("EDF-0001", *NO_ENTRY, msg="EDF-0001 e una scheda di progetto EDF")
        self.refused("IN-0001", *NO_ENTRY, "--wikidata-id", "Q1", msg="--wikidata-id vale solo con --status qid_restored")

    def test_other_statuses_unchanged(self):
        code, out = self.run_script("IN-0004", "--status", "confirmed", "--why", "Checked by hand (test).",
                                    "--author", AUTHOR, "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        v = self.load()["entities"][3]["validation"][-1]
        self.assertEqual(v, {"status": "confirmed", "description": "Checked by hand (test).", "author": AUTHOR,
                             "datestamp": TODAY})
        self.refused("IN-0002", "--status", "qid_restored", "--why", "x", msg="serve --wikidata-id")
        code, out = self.run_script("IN-0002", "--status", "qid_restored", "--wikidata-id", "Q42", "--why",
                                    "Kept (test).", "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.load()["entities"][1]["validation"][-1]["wikidata_id"], "Q42")


if __name__ == "__main__":
    unittest.main(verbosity=1)
