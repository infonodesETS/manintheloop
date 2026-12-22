#!/usr/bin/env python3
"""
Prova automatica, senza rete, di scripts/patch_wikidata_inception_precision.py (2026-12-22).

Lavora su un database finto e su risposte grezze finte di wbgetentities in una cartella temporanea: non legge né
scrive docs/data/ e non usa --fetch, quindi nessuna richiesta esce dal computer.

Casi (tutte schede attive con sources.wikidata.inception = AAAA-01-01, salvo dove detto):
  - precisione 9, stesso anno -> AAAA, con una voce history (author, field, old, new) e nessuna validation;
  - precisione 10 -> AAAA-MM;
  - precisione 11, stessa data (1° gennaio vero) -> nessun cambio;
  - più valori P571 non deprecati -> nessun cambio;
  - un valore deprecato accanto a uno normale con precisione 9 -> cambia (il deprecato non conta);
  - anno diverso su Wikidata -> nessun cambio;
  - scheda ritirata con precisione 9 -> nessun cambio;
  - scheda con cautela della ROADMAP (IN-1079) con precisione 9 -> nessun cambio;
  - QID assente dalle risposte -> nessun cambio;
  - gli altri campi del blocco (retrieved_at compreso) e le altre schede restano identici;
  - senza --apply il file non cambia; la seconda corsa con --apply non cambia nulla (byte identici).

Uso: python3 scripts/checks/test_patch_wikidata_inception_precision.py   (exit 0 se tutto passa, 1 altrimenti)
"""
import contextlib, copy, csv, importlib.util, io, json, os, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "patch_wikidata_inception_precision.py")
spec = importlib.util.spec_from_file_location("patch_wip", SCRIPT)
patch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(patch)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def open_text(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def block(inception):
    return {"retrieved_at": "2026-03-01", "label": "L", "description": None, "aliases": [], "instance_of": [],
            "country": "Italy", "inception": inception, "headquarters": None, "official_website": None,
            "isin": None, "employees": None, "wikipedia_url": None}


def card(eid, qid, inception, retired=False):
    hist = [{"date": "2026-03-01", "source": "wikidata", "author": "enrich_wikidata.py", "field": "sources.wikidata",
             "old": None, "new": f"sources.wikidata populated ({qid})", "description": "x"}]
    if retired:
        hist.append({"date": "2026-04-01", "action": "entity_retired", "description": "merged"})
    return {"id": eid, "type": "company", "roles": [], "name": f"Card {eid}", "sector": None, "wikidata_id": qid,
            "sources": {"wikidata": block(inception)}, "history": hist, "validation": [], "tags": []}


def stmt(time, prec, rank="normal"):
    return {"rank": rank, "mainsnak": {"snaktype": "value", "property": "P571",
            "datavalue": {"type": "time", "value": {"time": time, "precision": prec}}}}


def ent(qid, *stmts):
    return {"id": qid, "claims": {"P571": list(stmts)} if stmts else {}}


class PatchInceptionPrecision(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.db = os.path.join(d, "database.json")
        self.raw = os.path.join(d, "raw")
        os.mkdir(self.raw)
        cards = [
            card("IN-0001", "Q1", "2010-01-01"),               # p9 -> 2010
            card("IN-0002", "Q2", "2015-01-01"),               # p10 -> 2015-06
            card("IN-0003", "Q3", "2001-01-01"),               # p11 same date
            card("IN-0004", "Q4", "1888-01-01"),               # two values
            card("IN-0005", "Q5", "1999-01-01"),               # deprecated + p9
            card("IN-0006", "Q6", "1943-01-01"),               # other year
            card("IN-0007", "Q7", "2000-01-01", retired=True),  # retired
            card("IN-1079", "Q8", "2015-01-01"),               # caution
            card("IN-0009", "Q9", "2005-01-01"),               # QID not in answers
            card("IN-0010", "Q10", "2012-03-04"),              # not YYYY-01-01: not a target
        ]
        self.before = {"_updated": "2026-01-01", "entities": cards}
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(self.before, f, ensure_ascii=False, indent=2)
        answers = {"entities": {
            "Q1": ent("Q1", stmt("+2010-01-01T00:00:00Z", 9)),
            "Q2": ent("Q2", stmt("+2015-06-01T00:00:00Z", 10)),
            "Q3": ent("Q3", stmt("+2001-01-01T00:00:00Z", 11)),
            "Q4": ent("Q4", stmt("+1888-01-01T00:00:00Z", 9), stmt("+1907-00-00T00:00:00Z", 9)),
            "Q5": ent("Q5", stmt("+1990-00-00T00:00:00Z", 9, "deprecated"), stmt("+1999-01-01T00:00:00Z", 9)),
            "Q6": ent("Q6", stmt("+1998-11-24T00:00:00Z", 11)),
            "Q7": ent("Q7", stmt("+2000-01-01T00:00:00Z", 9)),
            "Q8": ent("Q8", stmt("+2015-01-01T00:00:00Z", 9)),
            "Q10": ent("Q10", stmt("+2012-03-04T00:00:00Z", 11)),
        }}
        with open(os.path.join(self.raw, "lotto-01.json"), "w", encoding="utf-8") as f:
            json.dump(answers, f)
        with open(os.path.join(self.raw, "lotto-01.richiesta.json"), "w", encoding="utf-8") as f:
            json.dump({"url": "finto"}, f)

    def tearDown(self):
        self.tmp.cleanup()

    def run_patch(self, *extra):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = patch.main(["--raw", self.raw, "--db", self.db, *extra])
        return rc, out.getvalue()

    def load(self):
        with open(self.db, encoding="utf-8") as f:
            return json.load(f)

    def test_dry_run_does_not_write(self):
        raw_before = read_bytes(self.db)
        rep = os.path.join(self.tmp.name, "r.csv")
        rc, out = self.run_patch("--report", rep)
        self.assertEqual(rc, 0)
        self.assertEqual(read_bytes(self.db), raw_before)
        rows = {r["id"]: r["esito"] for r in csv.DictReader(io.StringIO(open_text(rep)))}
        self.assertEqual(rows, {"IN-0001": "b", "IN-0002": "b", "IN-0003": "a", "IN-0004": "c", "IN-0005": "b",
                                "IN-0006": "c", "IN-1079": "c", "IN-0009": "c"})
        self.assertIn("Esiti: a=1 b=3 c=4", out)

    def test_apply_and_second_run(self):
        self.run_patch("--apply")
        after = self.load()
        by_id = {e["id"]: e for e in after["entities"]}
        old = {e["id"]: e for e in self.before["entities"]}
        expected = {"IN-0001": "2010", "IN-0002": "2015-06", "IN-0005": "1999"}
        for eid, e in by_id.items():
            o = old[eid]
            if eid in expected:
                self.assertEqual(e["sources"]["wikidata"]["inception"], expected[eid])
                h = e["history"][-1]
                self.assertEqual(len(e["history"]), len(o["history"]) + 1)
                self.assertEqual((h["author"], h["field"], h["old"], h["new"], h["source"]),
                                 ("patch_wikidata_inception_precision.py", "sources.wikidata.inception",
                                  o["sources"]["wikidata"]["inception"], expected[eid], "wikidata"))
                self.assertEqual(e["validation"], [])
                rest = copy.deepcopy(e)
                rest["sources"]["wikidata"]["inception"] = o["sources"]["wikidata"]["inception"]
                rest["history"] = rest["history"][:-1]
                self.assertEqual(rest, o, eid)  # nothing else changed, retrieved_at included
            else:
                self.assertEqual(e, o, eid)
        raw_after = read_bytes(self.db)
        rc, out = self.run_patch("--apply")
        self.assertIn("b=0", out)
        self.assertEqual(read_bytes(self.db), raw_after)

    def test_missing_raw_folder(self):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()), \
                self.assertRaises(SystemExit) as cm:
            patch.main(["--raw", os.path.join(self.tmp.name, "nope"), "--db", self.db])
        self.assertEqual(cm.exception.code, 2)


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    sys.exit(0 if res.wasSuccessful() else 1)
