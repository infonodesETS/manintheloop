#!/usr/bin/env python3
"""
Automatic test, no network, of the later phases of the QID pipeline with cards searched on Wikidata without an
element (validation status `confirmed_no_entry`, 2026-12-12, review of Albertini):
  - scripts/sparql_search_qids.py (Phase A SPARQL label lookup, Phase B Reconciliation API);
  - scripts/reprocess_skipped_qids.py (Phases A-E: disqualify fix, P856 website, P31 type, re-search, Wikipedia).
Each script is loaded as a module and its main() runs on a fake database and a fake candidates file in a
temporary folder; every network function is replaced by a fake that records what it is asked (and returns a match
where useful), and any real network call fails.

Checked, for both scripts:
  - no query carries the name, website or QID of a confirmed_no_entry card, while the control cards are queried;
  - the entries of those cards in the candidates file are unchanged (never proposed), while control cards are;
  - with include_no_entry (`--include-no-entry`) those cards are queried again.
The real docs/data/database.json and work/qid_candidates.json are never written (md5 checked before and after).

Usage (from the repo root):  python3 -B -I scripts/checks/test_qid_pipeline_no_entry.py
(exit 0 if everything passes, 1 otherwise)
"""
import contextlib, copy, hashlib, importlib.util, io, json, os, tempfile, time, unittest
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPARQL = os.path.join(ROOT, "scripts", "sparql_search_qids.py")
REPROCESS = os.path.join(ROOT, "scripts", "reprocess_skipped_qids.py")
REAL_FILES = [os.path.join(ROOT, "docs", "data", "database.json"), os.path.join(ROOT, "work", "qid_candidates.json")]
NO_ENTRY = {"IN-0002", "IN-0003", "IN-0004", "IN-0005"}


def card(eid, name, website, no_entry=False):
    val = [{"status": "needs_review", "description": "test", "author": "test", "datestamp": "2026-04-01"}]
    if no_entry:
        val.append({"status": "confirmed_no_entry", "description": "No Wikidata entry found (test)",
                    "author": "test", "datestamp": "2026-03-17"})
    return {"id": eid, "name": name, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
            "sector": None, "tags": [], "history": [],
            "sources": {"infonodes": {"website": website}}, "validation": val}


NAMES = {"IN-0001": "Alpha Widgets", "IN-0002": "Bravo Avionics", "IN-0003": "Charlie Optics",
         "IN-0004": "Delta Rotors", "IN-0005": "Echo Systems", "IN-0006": "Foxtrot Steel",
         "IN-0007": "Golf Sensors", "IN-0008": "Hotel Radar"}
FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
    card(eid, name, "https://%s.example" % name.split()[0].lower(), no_entry=eid in NO_ENTRY)
    for eid, name in NAMES.items()]}


def entry(eid, reason, qid=None, label=None, description=None):
    return {"entity_id": eid, "entity_name": NAMES[eid], "search_name": NAMES[eid], "status": "skipped",
            "reason": reason, "qid": qid, "label": label, "description": description}


# one entry per kind of target, for a no-entry card and for a control card
FAKE_CANDIDATES = {"candidates": [
    entry("IN-0001", "no results from Wikidata search"),                                    # control: B (sparql), E
    entry("IN-0002", "disqualified by 'nation'", "Q2", "Bravo Avionics", "multinational company"),  # A (reprocess)
    entry("IN-0003", "no description", "Q3", "Charlie Optics"),                             # C
    entry("IN-0004", "no org keyword in description", "Q4", "Delta Rotors", "type of aircraft"),  # D
    entry("IN-0005", "no results from Wikidata search"),                                    # B (sparql), E
    entry("IN-0006", "no org keyword in description", "Q6", "Foxtrot Steel", "type of steel"),  # control: D
    entry("IN-0007", "no description", "Q7", "Golf Sensors"),                               # control: C
    entry("IN-0008", "disqualified by 'nation'", "Q8", "Hotel Radar", "multinational company"),  # control: A
]}


def md5(p):
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def no_network(*a, **k):
    raise AssertionError("network call attempted")


class Base(unittest.TestCase):
    def setUp(self):
        self.real = {p: md5(p) for p in REAL_FILES}
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        self.cand = os.path.join(self.tmp.name, "qid_candidates.json")
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=False, indent=2)
        self.write_candidates(FAKE_CANDIDATES)
        self.queries = []
        self._urlopen, self._sleep = urllib.request.urlopen, time.sleep
        urllib.request.urlopen = no_network
        time.sleep = lambda *a, **k: None

    def tearDown(self):
        urllib.request.urlopen, time.sleep = self._urlopen, self._sleep
        for p, h in self.real.items():
            self.assertEqual(h, md5(p), "real file touched: %s" % p)
        self.tmp.cleanup()

    def write_candidates(self, data):
        with open(self.cand, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def run_main(self, mod, **kw):
        mod.DATABASE_PATH, mod.CANDIDATES_PATH = self.db, self.cand
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            mod.main(**kw)
        with open(self.cand, encoding="utf-8") as f:
            return out.getvalue(), {c["entity_id"]: c for c in json.load(f)["candidates"]}

    def asked(self, text):
        return any(text in q for q in self.queries)

    def check_no_entry_untouched(self, by_id):
        orig = {c["entity_id"]: c for c in FAKE_CANDIDATES["candidates"]}
        for eid in NO_ENTRY:
            self.assertEqual(by_id[eid], orig[eid], eid)


class TestSparqlSearchQids(Base):
    def setUp(self):
        super().setUp()
        data = copy.deepcopy(FAKE_CANDIDATES)
        # Phase A targets: label mismatch on a no-entry card (IN-0003) and a control (IN-0007)
        for c in data["candidates"]:
            if c["entity_id"] in ("IN-0003", "IN-0007"):
                c["reason"] = "label mismatch: '%s' vs '%s Ltd'" % (c["search_name"], c["search_name"])
        self.data = data
        self.write_candidates(data)
        self.mod = load(SPARQL, "sparql_under_test")
        self.mod.http_get = self.mod.http_post = no_network

        def found(batch, key):
            self.queries.extend(e[key] for e in batch)
            return [{"entity_id": e["entity_id"], "entity_name": e["entity_name"], "search_name": e["search_name"],
                     "qid": "Q1%s" % e["entity_id"][-4:], "wikidata_label": e["search_name"],
                     "description": "aerospace company", "source": "test"} for e in batch]
        self.mod.sparql_label_batch = lambda batch: found(batch, "wikidata_label")
        self.mod.reconcile_batch = lambda batch: found(batch, "search_name")

    def test_no_entry_not_searched(self):
        out, by_id = self.run_main(self.mod)
        self.assertTrue(self.asked("Golf Sensors Ltd"))   # control, Phase A
        self.assertTrue(self.asked("Alpha Widgets"))      # control, Phase B
        self.assertFalse(self.asked("Charlie Optics"), self.queries)
        self.assertFalse(self.asked("Echo Systems"), self.queries)
        self.assertEqual(by_id["IN-0001"]["status"], "proposed")
        self.assertEqual(by_id["IN-0007"]["status"], "proposed")
        orig = {c["entity_id"]: c for c in self.data["candidates"]}
        for eid in NO_ENTRY:
            self.assertEqual(by_id[eid], orig[eid], eid)
        self.assertIn("not searched (use --include-no-entry to include them): 4 (IN-0002, IN-0003, IN-0004, IN-0005)",
                      out)

    def test_include_no_entry(self):
        out, by_id = self.run_main(self.mod, include_no_entry=True)
        self.assertTrue(self.asked("Charlie Optics Ltd"))
        self.assertTrue(self.asked("Echo Systems"))
        self.assertEqual(by_id["IN-0005"]["status"], "proposed")


class TestReprocessSkippedQids(Base):
    def setUp(self):
        super().setUp()
        self.mod = load(REPROCESS, "reprocess_under_test")
        self.mod.http_get = no_network

        def rec(kind):
            def f(q, *a, **k):
                self.queries.append("%s: %s" % (kind, q))
                return {} if kind in ("pageprops", "entities") else []
            return f
        self.mod.sparql_query = rec("sparql")
        self.mod.wikidata_search = rec("wdsearch")
        self.mod.wp_search = rec("wpsearch")
        self.mod.wp_pageprops = rec("pageprops")
        self.mod.wd_entities_batch = rec("entities")

    def test_no_entry_not_searched(self):
        out, by_id = self.run_main(self.mod)
        # controls reach every phase
        self.assertEqual(by_id["IN-0008"]["status"], "proposed")         # A, no network
        self.assertTrue(self.asked("alpha.example"))                      # B
        self.assertTrue(self.asked("wd:Q7"))                              # C
        self.assertTrue(self.asked("wdsearch: Foxtrot Steel"))            # D
        self.assertTrue(self.asked("wpsearch: Alpha Widgets"))            # E
        # no-entry cards reach none
        for text in ("bravo.example", "charlie.example", "delta.example", "echo.example", "wd:Q3",
                     "Delta Rotors", "Echo Systems", "Bravo Avionics", "Charlie Optics"):
            self.assertFalse(self.asked(text), (text, self.queries))
        self.check_no_entry_untouched(by_id)
        self.assertIn("not searched in any phase (use --include-no-entry to include them): 4 "
                      "(IN-0002, IN-0003, IN-0004, IN-0005)", out)

    def test_include_no_entry(self):
        out, by_id = self.run_main(self.mod, include_no_entry=True)
        self.assertEqual(by_id["IN-0002"]["status"], "proposed")
        for text in ("charlie.example", "wd:Q3", "wdsearch: Delta Rotors", "wpsearch: Echo Systems"):
            self.assertTrue(self.asked(text), (text, self.queries))


if __name__ == "__main__":
    unittest.main(verbosity=1)
