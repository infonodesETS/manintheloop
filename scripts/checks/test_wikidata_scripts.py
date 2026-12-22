#!/usr/bin/env python3
"""
Prova automatica, senza rete, dei ritocchi del 2026-12-09 a
scripts/enrich_wikidata.py e scripts/fetch_wikidata_websites.py.

Lavora solo su un database finto scritto in una cartella temporanea: non legge
né scrive docs/data/. Le chiamate a Wikidata sono sostituite da funzioni finte
(fetch_entities, resolve_item_labels, fetch_websites_for_qids) e time.sleep da
una funzione vuota, così nessuna richiesta esce dal computer.

enrich_wikidata.py
  (a) --db su un file che non esiste: messaggio "--db: database file not found", exit 2;
      se manca il database di default (senza --db): "default database file not found", exit 2;
  (b) --ids senza --force su schede già arricchite: elenca gli ID e chiede --force;
  (c) con --db la riga finale "Next:" nomina il file dato;
  (d) dal 2026-12-22 P571 (inception) segue la precisione di Wikidata: 9 o meno = AAAA,
      10 = AAAA-MM, 11 = AAAA-MM-GG (risposte finte con +AAAA-01-01 e +AAAA-MM-01).
fetch_wikidata_websites.py
  - select_targets salta le schede ritirate (history action entity_retired);
  - --db su un file che non esiste: exit 2;
  - una corsa con --db scrive solo sulla copia, solo sulle schede attive,
    e la riga "Next:" nomina la copia; --dry-run non scrive.

Uso: python3 scripts/checks/test_wikidata_scripts.py   (exit 0 se tutto passa, 1 altrimenti)
"""

import contextlib
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)

import enrich_wikidata  # noqa: E402
import fetch_wikidata_websites  # noqa: E402

RETIRED = {"date": "2026-01-01", "action": "entity_retired", "description": "merged"}


def _card(eid, qid, *, wd_block=None, retired=False, website=None, type_="company"):
    return {
        "id": eid,
        "name": f"Card {eid}",
        "type": type_,
        "wikidata_id": qid,
        "sources": {
            "infonodes": {"website": website} if website else None,
            "crunchbase": None,
            "wikidata": wd_block,
        },
        "history": [dict(RETIRED)] if retired else [],
        "validation": [],
    }


FAKE_DB = {
    "_updated": "2026-01-01",
    "entities": [
        _card("IN-0001", "Q1", wd_block={"label": "One"}),       # già arricchita
        _card("IN-0002", "Q2"),                                   # da arricchire, senza sito
        _card("IN-0003", "Q3", retired=True),                     # ritirata, senza sito
        _card("IN-0004", "Q4", website="https://example.org"),   # ha già un sito
        _card("IV-0001", "Q5", type_="investor"),                 # non è una company
    ],
}


def _run(script, *args):
    return subprocess.run([sys.executable, "-B", "-I", os.path.join(SCRIPTS, script), *args],
                          capture_output=True, text=True, timeout=60)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "copy.json")
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=False, indent=2)

    def tearDown(self):
        self.tmp.cleanup()

    def raw(self):
        with open(self.db, "rb") as f:
            return f.read()

    def load(self):
        with open(self.db, encoding="utf-8") as f:
            return json.load(f)


class EnrichWikidata(Base):
    def test_a_missing_db(self):
        r = _run("enrich_wikidata.py", "--dry-run", "--db", os.path.join(self.tmp.name, "nope.json"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("database file not found", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_b_ids_already_enriched(self):
        r = _run("enrich_wikidata.py", "--dry-run", "--ids", "IN-0001", "--db", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("already enriched, not re-enriched: IN-0001", r.stdout)
        self.assertIn("Use --force to re-enrich them", r.stdout)

    def test_c_next_line_names_db(self):
        fake = {"Q2": {"id": "Q2", "labels": {"en": {"value": "Two"}}, "claims": {}}}
        m = enrich_wikidata
        saved = (m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv)
        m.fetch_entities = lambda qids, *a, **k: {q: fake[q] for q in qids if q in fake}
        m.resolve_item_labels = lambda qids: {}
        m.time.sleep = lambda s: None
        sys.argv = ["enrich_wikidata.py", "--ids", "IN-0002", "--db", self.db]
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                m.main()
        finally:
            m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv = saved
        self.assertIn(f"Next: python3 scripts/validate.py {self.db}", out.getvalue())
        card = {e["id"]: e for e in self.load()["entities"]}["IN-0002"]
        self.assertEqual(card["sources"]["wikidata"]["label"], "Two")


def _parse_with_missing_default(module, const):
    """parse_args([]) with the default database path pointing to a missing file:
    returns (exit code, stderr)."""
    saved = getattr(module, const)
    setattr(module, const, os.path.join(tempfile.gettempdir(), "no-such-dir-xyz", "database.json"))
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            module.parse_args([])
        code = 0
    except SystemExit as e:
        code = e.code
    finally:
        setattr(module, const, saved)
    return code, err.getvalue()


class MissingDefaultDb(unittest.TestCase):
    def test_enrich(self):
        code, err = _parse_with_missing_default(enrich_wikidata, "DATABASE_PATH")
        self.assertEqual(code, 2)
        self.assertIn("default database file not found", err)
        self.assertNotIn("--db:", err)

    def test_fetch(self):
        code, err = _parse_with_missing_default(fetch_wikidata_websites, "DB_PATH")
        self.assertEqual(code, 2)
        self.assertIn("default database file not found", err)
        self.assertNotIn("--db:", err)


class InstanceOfList(unittest.TestCase):
    """P31 mancante: instance_of è [] e non null (PR #200, punto 8; 2026-12-11)."""

    def _stmt(self, qid, rank="normal", snaktype="value"):
        snak = {"snaktype": snaktype}
        if snaktype == "value":
            snak["datavalue"] = {"type": "wikibase-entityid", "value": {"id": qid}}
        return {"rank": rank, "mainsnak": snak}

    def test_no_p31(self):
        wd = enrich_wikidata.parse_entity({"claims": {}}, {})
        self.assertEqual(wd["instance_of"], [])
        self.assertEqual(wd["aliases"], [])
        self.assertIsNone(wd["country"])

    def test_p31_without_value(self):
        claims = {"P31": [self._stmt(None, snaktype="novalue"), self._stmt("Q5", rank="deprecated")]}
        self.assertEqual(enrich_wikidata.get_best_claim_value(claims, "P31", {}), [])

    def test_p31_with_values(self):
        claims = {"P31": [self._stmt("Q783794"), self._stmt("Q891723")]}
        self.assertEqual(enrich_wikidata.get_best_claim_value(claims, "P31", {"Q783794": "company"}),
                         ["company", "Q891723"])


class ForceKeepsOldBlock(Base):
    """--force: the replaced sources.wikidata block is kept whole in history old;
    a first write keeps old null (Costacurta's finding, 2026-12-11)."""

    def _enrich(self, *args):
        fake = {q: {"id": q, "labels": {"en": {"value": f"New {q}"}}, "claims": {}} for q in ("Q1", "Q2")}
        m = enrich_wikidata
        saved = (m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv)
        m.fetch_entities = lambda qids, *a, **k: {q: fake[q] for q in qids if q in fake}
        m.resolve_item_labels = lambda qids: {}
        m.time.sleep = lambda s: None
        sys.argv = ["enrich_wikidata.py", *args, "--db", self.db]
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                m.main()
        finally:
            m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv = saved
        return out.getvalue()

    def test_replaced_block_in_history(self):
        old_block = copy.deepcopy(FAKE_DB["entities"][0]["sources"]["wikidata"])
        self._enrich("--ids", "IN-0001", "--force")
        card = {e["id"]: e for e in self.load()["entities"]}["IN-0001"]
        self.assertEqual(card["sources"]["wikidata"]["label"], "New Q1")
        self.assertEqual(card["sources"]["wikidata"]["instance_of"], [])
        self.assertEqual(len(card["history"]), 1)
        h = card["history"][0]
        self.assertEqual(h["field"], "sources.wikidata")
        self.assertEqual(h["old"], old_block)
        self.assertEqual(h["new"], "sources.wikidata populated (Q1)")
        self.assertIn("kept whole in old", h["description"])
        self.assertEqual([v["status"] for v in card["validation"]], ["wikidata_enriched"])

    def test_first_write_old_null(self):
        self._enrich("--ids", "IN-0002")
        card = {e["id"]: e for e in self.load()["entities"]}["IN-0002"]
        h = card["history"][-1]
        self.assertIsNone(h["old"])
        self.assertEqual(h["new"], "sources.wikidata populated (Q2)")
        self.assertNotIn("kept whole", h["description"])

    def test_dry_run_says_block_kept_and_writes_nothing(self):
        before = self.raw()
        out = self._enrich("--ids", "IN-0001", "--force", "--dry-run")
        self.assertEqual(self.raw(), before)
        self.assertIn("would be replaced and kept whole in history old", out)


def _time_entity(qid, time, precision):
    """Risposta finta di wbgetentities con la sola P571 (inception)."""
    snak = {"snaktype": "value", "property": "P571",
            "datavalue": {"type": "time", "value": {
                "time": time, "precision": precision, "timezone": 0, "before": 0, "after": 0,
                "calendarmodel": "http://www.wikidata.org/entity/Q1985727"}}}
    return {"id": qid, "labels": {"en": {"value": f"Item {qid}"}},
            "claims": {"P571": [{"mainsnak": snak, "rank": "normal"}]}}


class InceptionPrecision(Base):
    """P571 scritta secondo la precisione di Wikidata (ROADMAP, «Residui del 2026-12-13», punto 2):
    9 = anno -> AAAA, 10 = mese -> AAAA-MM, 11 = giorno -> AAAA-MM-GG. Prima del 2026-12-22 una data
    di sola annata scritta su Wikidata come +AAAA-01-01 diventava AAAA-01-01."""

    CASES = [
        ("+2010-01-01T00:00:00Z", 9, "2010"),        # anno, con -01-01 di riempimento
        ("+2010-00-00T00:00:00Z", 9, "2010"),        # anno, forma vecchia
        ("+1990-01-01T00:00:00Z", 8, "1990"),        # decennio: resta l'anno scritto
        ("+2015-06-01T00:00:00Z", 10, "2015-06"),    # mese, con -01 di riempimento
        ("+2015-06-00T00:00:00Z", 10, "2015-06"),    # mese, forma vecchia
        ("+2001-01-01T00:00:00Z", 11, "2001-01-01"), # giorno vero: 1° gennaio
        ("+1998-03-17T00:00:00Z", 11, "1998-03-17"), # giorno
    ]

    def test_parse_entity(self):
        for time, prec, expected in self.CASES:
            with self.subTest(time=time, precision=prec):
                got = enrich_wikidata.parse_entity(_time_entity("Q9", time, prec), {})["inception"]
                self.assertEqual(got, expected)

    def test_without_precision_keeps_old_rule(self):
        snak = {"datavalue": {"type": "time", "value": {"time": "+2010-00-00T00:00:00Z"}}}
        self.assertEqual(enrich_wikidata.extract_claim_value(snak, {}), "2010")
        snak = {"datavalue": {"type": "time", "value": {"time": "+2010-05-07T00:00:00Z"}}}
        self.assertEqual(enrich_wikidata.extract_claim_value(snak, {}), "2010-05-07")

    def test_written_to_db(self):
        """Corsa intera su una copia: --force su IN-0001 (anno) e IN-0002 (mese), funzioni di rete finte."""
        fake = {"Q1": _time_entity("Q1", "+2010-01-01T00:00:00Z", 9),
                "Q2": _time_entity("Q2", "+2015-06-01T00:00:00Z", 10)}
        m = enrich_wikidata
        saved = (m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv)
        m.fetch_entities = lambda qids, *a, **k: {q: fake[q] for q in qids if q in fake}
        m.resolve_item_labels = lambda qids: {}
        m.time.sleep = lambda s: None
        sys.argv = ["enrich_wikidata.py", "--ids", "IN-0001,IN-0002", "--force", "--db", self.db]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                m.main()
        finally:
            m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv = saved
        cards = {e["id"]: e for e in self.load()["entities"]}
        self.assertEqual(cards["IN-0001"]["sources"]["wikidata"]["inception"], "2010")
        self.assertEqual(cards["IN-0002"]["sources"]["wikidata"]["inception"], "2015-06")


class FetchWikidataWebsites(Base):
    def test_select_targets_skips_retired(self):
        targets, retired = fetch_wikidata_websites.select_targets(copy.deepcopy(FAKE_DB["entities"]))
        self.assertEqual([e["id"] for e in targets], ["IN-0001", "IN-0002"])
        self.assertEqual([e["id"] for e in retired], ["IN-0003"])

    def test_missing_db(self):
        r = _run("fetch_wikidata_websites.py", "--dry-run", "--db", os.path.join(self.tmp.name, "nope.json"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("database file not found", r.stderr)

    def _main(self, *args):
        m = fetch_wikidata_websites
        seen = []

        def fake_fetch(qids):
            seen.extend(qids)
            return {q: f"https://{q.lower()}.example" for q in qids}

        saved = (m.fetch_websites_for_qids, m.time.sleep)
        m.fetch_websites_for_qids = fake_fetch
        m.time.sleep = lambda s: None
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                m.main(list(args))
        finally:
            m.fetch_websites_for_qids, m.time.sleep = saved
        return out.getvalue(), seen

    def test_dry_run_does_not_write(self):
        before = self.raw()
        out, seen = self._main("--dry-run", "--db", self.db)
        self.assertEqual(self.raw(), before)
        self.assertNotIn("Q3", seen)
        self.assertIn("Retired cards skipped (entity_retired): 1 (IN-0003)", out)

    def test_write_on_copy(self):
        out, seen = self._main("--db", self.db)
        self.assertEqual(seen, ["Q1", "Q2"])
        cards = {e["id"]: e for e in self.load()["entities"]}
        self.assertEqual(cards["IN-0002"]["sources"]["infonodes"]["website"], "https://q2.example")
        self.assertEqual(cards["IN-0002"]["history"][-1]["field"], "sources.infonodes.website")
        self.assertEqual(cards["IN-0003"], FAKE_DB["entities"][2])   # ritirata intatta
        self.assertEqual(cards["IN-0004"], FAKE_DB["entities"][3])
        self.assertIn(f"Next: run python3 scripts/validate.py {self.db}", out)


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
