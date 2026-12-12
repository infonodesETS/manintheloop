#!/usr/bin/env python3
"""
Automatic test, no network, of scripts/search_missing_qids.py --search with cards searched on Wikidata without an
element (validation status `confirmed_no_entry`, 2026-12-12, review of Gambaro). Fake database and fake candidates
file in a temporary folder; the Wikidata search is replaced by a fake that records its calls, and any real network
call fails.

Checked:
  - a card with a `confirmed_no_entry` entry (also one copied by a merge, with from_entity) is not searched and gets
    no new entry in the candidates file; the summary gives the count and the IDs; the other cards are searched;
    retired cards and cards with a QID are not searched (as before);
  - an entry already in the candidates file for such a card is kept as it is (not searched, not removed);
  - with include_no_entry (`--include-no-entry`) the card is searched like the others;
  - `--search --dry-run` (command line, with --db and --candidates): lists what would be searched and the cards
    not searched, calls no network (proxy set to a closed port), writes nothing;
  - `--include-no-entry` or `--dry-run` without `--search` is an error and writes nothing; `--db` without
    `--candidates` (or the reverse) is an error (it would write the real candidates file; review of Albertini);
  - with include_no_entry the summary counts only the cards really searched (not those resumed from the file).
Command-line tests run only if the script has --dry-run: the code before 2026-12-12 ignored --db and would have
worked on the real files (an `--apply` there is a real write), so on that code they fail without running it.
The real docs/data/database.json and work/qid_candidates.json are never written (md5 checked before and after).

Usage (from the repo root):  python3 -B -I scripts/checks/test_search_missing_qids.py
(exit 0 if everything passes, 1 otherwise)
"""
import contextlib, hashlib, importlib.util, io, json, os, subprocess, sys, tempfile, unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "search_missing_qids.py")
REAL_FILES = [os.path.join(ROOT, "docs", "data", "database.json"), os.path.join(ROOT, "work", "qid_candidates.json")]


def card(eid, name, qid=None, retired=False, no_entry=False, from_entity=None):
    hist = [{"date": "2026-04-01", "source": "manual", "author": "test", "field": "*", "old": None, "new": None,
             "description": "created (test)"}]
    if retired:
        hist.append({"date": "2026-05-01", "action": "entity_retired", "canonical": "IN-0001", "note": "test"})
    val = [{"status": "needs_review", "description": "test", "author": "test", "datestamp": "2026-04-01"}]
    if no_entry:
        v = {"status": "confirmed_no_entry", "description": "No Wikidata entry found (test)", "author": "test",
             "datestamp": "2026-03-17"}
        if from_entity:
            v["from_entity"] = from_entity
        val.append(v)
    return {"id": eid, "name": name, "type": "company", "roles": ["manufacturer"], "wikidata_id": qid,
            "sector": None, "tags": [], "sources": {}, "history": hist, "validation": val}


FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
    card("IN-0001", "Alpha Widgets"),
    card("IN-0002", "Bravo Avionics", no_entry=True),
    card("IN-0003", "Charlie Optics", qid="Q42"),
    card("IN-0004", "Delta Steel", retired=True),
    card("IN-0005", "Echo Systems", no_entry=True, from_entity="IN-0009"),
    card("IN-0006", "Foxtrot Rotors"),
]}


def md5(p):
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def load_module():
    spec = importlib.util.spec_from_file_location("smq_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def no_network(*a, **k):
    raise AssertionError("network call attempted")


class TestSearchMissingQids(unittest.TestCase):
    def setUp(self):
        self.real = {p: md5(p) for p in REAL_FILES}
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        self.cand = os.path.join(self.tmp.name, "qid_candidates.json")
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=False, indent=2)
        self.mod = load_module()
        self.mod.DATABASE_PATH = self.db
        self.mod.CANDIDATES_PATH = self.cand
        self.calls = []

        def fake_search(query, limit=5):
            self.calls.append(query)
            return [{"id": "Q%d" % (1000 + len(self.calls)), "label": query, "description": "aerospace company"}]
        self.mod.search_wikidata = fake_search
        self.mod.api_get = no_network
        self._urlopen = urllib.request.urlopen
        urllib.request.urlopen = no_network

    def tearDown(self):
        urllib.request.urlopen = self._urlopen
        for p, h in self.real.items():
            self.assertEqual(h, md5(p), "real file touched: %s" % p)
        self.tmp.cleanup()

    def search(self, **kw):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.mod.phase_search(**kw)
        with open(self.cand, encoding="utf-8") as f:
            return out.getvalue(), json.load(f)

    def ids(self, data):
        return [c["entity_id"] for c in data["candidates"]]

    def test_no_entry_cards_not_searched(self):
        out, data = self.search()
        self.assertEqual(self.calls, ["Alpha Widgets", "Foxtrot Rotors"])
        self.assertEqual(self.ids(data), ["IN-0001", "IN-0006"])
        self.assertIn("Not searched (confirmed_no_entry): 2 (IN-0002, IN-0005", out)

    def test_existing_entry_kept(self):
        prev = {"entity_id": "IN-0002", "entity_name": "Bravo Avionics", "search_name": "Bravo Avionics",
                "status": "skipped", "reason": "no results from Wikidata search", "qid": None, "label": None,
                "description": None}
        with open(self.cand, "w", encoding="utf-8") as f:
            json.dump({"candidates": [prev]}, f)
        out, data = self.search()
        self.assertEqual(self.calls, ["Alpha Widgets", "Foxtrot Rotors"])
        self.assertEqual(self.ids(data), ["IN-0001", "IN-0002", "IN-0006"])  # database order, as before
        self.assertEqual(data["candidates"][1], prev)
        self.assertIn("1 entries kept in the candidates file", out)

    def test_include_no_entry(self):
        out, data = self.search(include_no_entry=True)
        self.assertEqual(self.calls, ["Alpha Widgets", "Bravo Avionics", "Echo Systems", "Foxtrot Rotors"])
        self.assertEqual(self.ids(data), ["IN-0001", "IN-0002", "IN-0005", "IN-0006"])
        self.assertIn("searched again (--include-no-entry): 2 (IN-0002, IN-0005)", out)

    def test_include_no_entry_counts_only_searched(self):
        prev = {"entity_id": "IN-0002", "entity_name": "Bravo Avionics", "search_name": "Bravo Avionics",
                "status": "skipped", "reason": "no results from Wikidata search", "qid": None, "label": None,
                "description": None}
        with open(self.cand, "w", encoding="utf-8") as f:
            json.dump({"candidates": [prev]}, f)
        out, data = self.search(include_no_entry=True)
        self.assertEqual(self.calls, ["Alpha Widgets", "Echo Systems", "Foxtrot Rotors"])  # IN-0002 resumed
        self.assertIn("searched again (--include-no-entry): 1 (IN-0005); 1 not searched because already in the "
                      "candidates file", out)

    def run_cli(self, *args, copies=True):
        with open(SCRIPT, encoding="utf-8") as f:
            if "--dry-run" not in f.read():
                self.fail("script without --dry-run (code before 2026-12-12): command-line tests not run")
        env = dict(os.environ, http_proxy="http://127.0.0.1:9", https_proxy="http://127.0.0.1:9",
                   HTTP_PROXY="http://127.0.0.1:9", HTTPS_PROXY="http://127.0.0.1:9", no_proxy="", NO_PROXY="")
        paths = ["--db", self.db, "--candidates", self.cand] if copies else []
        p = subprocess.run([sys.executable, "-B", "-I", SCRIPT, *args, *paths],
                           capture_output=True, text=True, cwd=self.tmp.name, env=env, timeout=60)
        return p.returncode, p.stdout + p.stderr

    def test_cli_dry_run(self):
        before = md5(self.db)
        code, out = self.run_cli("--search", "--dry-run")
        self.assertEqual(code, 0, out)
        self.assertIn("WOULD SEARCH  IN-0001", out)
        self.assertIn("WOULD SEARCH  IN-0006", out)
        self.assertNotIn("WOULD SEARCH  IN-0002", out)
        self.assertNotIn("WOULD SEARCH  IN-0003", out)
        self.assertNotIn("WOULD SEARCH  IN-0004", out)
        self.assertIn("NOT SEARCHED (confirmed_no_entry)  IN-0002", out)
        self.assertIn("NOT SEARCHED (confirmed_no_entry)  IN-0005", out)
        self.assertIn("Would search:                        2", out)
        self.assertIn("Not searched (confirmed_no_entry):   2", out)
        self.assertEqual(before, md5(self.db))
        self.assertFalse(os.path.exists(self.cand), "dry-run wrote the candidates file")
        code, out = self.run_cli("--search", "--dry-run", "--include-no-entry")
        self.assertEqual(code, 0, out)
        self.assertIn("WOULD SEARCH  IN-0002", out)
        self.assertIn("Would search:                        4", out)
        self.assertFalse(os.path.exists(self.cand))

    def test_cli_options_need_search(self):
        before = md5(self.db)
        for opt in ("--include-no-entry", "--dry-run"):
            code, out = self.run_cli(opt)
            self.assertNotEqual(code, 0, out)
            self.assertIn("go with --search", out)
            code, out = self.run_cli("--apply", opt)
            self.assertNotEqual(code, 0, out)
        self.assertEqual(before, md5(self.db))
        self.assertFalse(os.path.exists(self.cand))

    def test_cli_db_and_candidates_together(self):
        before = md5(self.db)
        for args in (["--search", "--dry-run", "--db", self.db], ["--search", "--dry-run", "--candidates", self.cand],
                     ["--apply", "--db", self.db]):
            code, out = self.run_cli(*args, copies=False)
            self.assertEqual(code, 2, out)
            self.assertIn("--db and --candidates go together", out)
        self.assertEqual(before, md5(self.db))
        self.assertFalse(os.path.exists(self.cand))


if __name__ == "__main__":
    unittest.main(verbosity=1)
