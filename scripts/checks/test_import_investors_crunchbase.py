#!/usr/bin/env python3
"""
Prova automatica, senza rete, di scripts/import_investors_crunchbase.py (2026-12-09):
lo script non ricrea le relazioni `investment` tolte e registrate nella history[] delle schede.

Lavora solo su un database finto scritto in una cartella temporanea, con --db: non legge né
scrive docs/data/ (controllato con l'md5 del file vero, se esiste). Non usa --wikidata.

Casi (tutti sulla società IN-0001, salvo dove detto):
  - IV-0001 tolta con una voce `relationships_removed` (old = lista, patch_remove_relationships.py)
    -> saltata e nominata nel report; la stessa IV-0001 verso IN-0002, mai tolta, viene creata;
  - IV-0002 tolta e poi rimessa con add_investment.py (voce old null, new = relazione), relazione
    presente -> nessuna nuova relazione e non è nell'elenco delle saltate;
  - IV-0003 tolta, rimessa e tolta di nuovo -> saltata (conta l'ultima voce);
  - IV-0011 tolta e poi rimessa, ma la relazione oggi manca (caso artificiale) -> creata: dopo un
    ripristino la rimozione non conta più;
  - IV-0004 tolta come relazione di altro tipo (edf_participation) -> creata;
  - IV-0005 ritirata (fusa in IV-0006), la rimozione nomina IV-0005 -> saltata per IV-0006;
  - forma D come nei dati veri (revisione di Gongolo, D1): voce del 2026-03-28 con il nome breve
    «Inv Seven», che è solo una parte del nome di due schede, «Inv Seven (Holding)» IV-0007 attiva e
    «Inv Seven (Old)» IV-0013 ritirata e fusa in IV-0007 (come «HTGF» per IV-0630 e IV-0262):
    -> saltata per IV-0007; la voce con un nome che non corrisponde a nessuna scheda IV- è
    elencata come non risolta;
  - forma D della tabella fissa (M6): old "REL-0009" e nome «HTGF» -> IV-0630 «Table Investor»
    saltata, anche se il nome non c'entra; «HTGF Opportunity Fund» IV-0014, che la ricerca per
    nome troverebbe, è creata;
  - IV-0008 spostata via (relationships_moved_out) dalla scheda IN-0003, poi ritirata e fusa in
    IN-0001 -> saltata per IN-0001 (D1, X11);
  - IV-0009 voce `relationship_removed` sulla scheda dell'investitore (patch_orange_cb.py) -> saltata;
  - IV-0010 tolta da IN-0003, ritirata e fusa in IN-0001 -> saltata;
  - IV-0015 ritirata senza canonica (come IV-0388) -> mai sorgente, elencata (D2); la società
    IN-0004 ritirata senza canonica -> nessuna relazione verso di lei, elencata;
  - «Brand New», senza scheda -> nuova IV-0631 e relazione creata; le 4 relazioni nuove verso
    IN-0001, che ha investitori tolti, sono elencate per il controllo dei nomi (D3).
Inoltre: il dry-run non scrive; la seconda corsa non riscrive il file (né `_updated`);
--db su un file che non esiste esce con 2.

Uso: python3 scripts/checks/test_import_investors_crunchbase.py   (exit 0 se tutto passa, 1 altrimenti)
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "import_investors_crunchbase.py")
REAL_DB = os.path.join(ROOT, "docs", "data", "database.json")


def _rel(s, t, type_="investment", ref="crunchbase_top_investors"):
    return {"source": s, "target": t, "type": type_, "source_ref": ref, "created_at": "2026-04-22"}


def _removed(date, rels):
    return {"date": date, "source": "manual", "author": "patch_remove_relationships.py",
            "action": "relationships_removed", "field": "relationships", "old": rels, "new": None,
            "source_ref": "crunchbase_top_investors", "description": "removed"}


def _added(date, s, t):
    return {"date": date, "source": "manual", "author": "nelsonmau (proposed by Claude, approved %s)" % date,
            "field": "relationships", "old": None,
            "new": _rel(s, t, ref="https://example.org/round"), "description": "added"}


def _legacy(rel_id, name):
    return {"date": "2026-03-28", "source": "manual", "author": "nelsonmau", "field": "relationships",
            "old": rel_id, "new": None,
            "description": f"Removed spurious relationship: {name} not found in any source (CSV Top 5 + Lead Investors)"}


def _retired(canonical):
    return {"date": "2026-11-01", "action": "entity_retired", "canonical": canonical, "description": "merged"}


def _card(eid, name, *, top=None, history=None):
    return {"id": eid, "type": "company" if eid.startswith("IN-") else "fund",
            "roles": ["manufacturer"] if eid.startswith("IN-") else ["investor"], "name": name,
            "sources": {"crunchbase": {"top_investors": top} if top else None},
            "history": history or [], "validation": []}


TOP = ["Inv One", "Inv Two", "Inv Three", "Inv Four", "Inv Five", "Inv Seven (Old)",
       "Inv Eight", "Inv Nine", "Inv Ten", "Inv Eleven", "Table Investor", "HTGF Opportunity Fund",
       "Inv Gone", "Brand New"]   # the winner IN-0001 carries the block of IN-0003

FAKE_DB = {
    "_updated": "2026-01-01",
    "entities": [
        _card("IN-0001", "Company A", top=TOP, history=[
            _legacy("REL-0001", "Inv Seven"),
            _legacy("REL-0002", "Ghost Capital"),
            _legacy("REL-0009", "HTGF"),
            _removed("2026-12-01", [_rel("IV-0001", "IN-0001"), _rel("IV-0002", "IN-0001"),
                                    _rel("IV-0003", "IN-0001"), _rel("IV-0005", "IN-0001")]),
            _removed("2026-12-01", [_rel("IV-0004", "IN-0001", type_="edf_participation")]),
            _added("2026-12-03", "IV-0002", "IN-0001"),
            _added("2026-12-03", "IV-0003", "IN-0001"),
            _removed("2026-12-01", [_rel("IV-0011", "IN-0001")]),
            _added("2026-12-03", "IV-0011", "IN-0001"),   # restored, then missing without a record
            _removed("2026-12-04", [_rel("IV-0003", "IN-0001", ref="https://example.org/round")]),
        ]),
        _card("IN-0002", "Company B", top=["Inv One"]),
        _card("IN-0003", "Company A old card", top=["Inv Ten"], history=[
            _removed("2026-10-01", [_rel("IV-0010", "IN-0003")]),
            {"date": "2026-10-02", "source": "manual", "author": "patch_move_relationships.py",
             "action": "relationships_moved_out", "field": "relationships", "old": None, "new": None,
             "relationship_sources": ["IV-0008"], "other_entity": "IN-0002", "description": "moved"},
            _retired("IN-0001")]),
        _card("IN-0004", "Company Gone", top=["Inv Four"], history=[_retired(None)]),
        _card("IV-0001", "Inv One"),
        _card("IV-0002", "Inv Two"),
        _card("IV-0003", "Inv Three"),
        _card("IV-0004", "Inv Four"),
        _card("IV-0005", "Inv Five", history=[_retired("IV-0006")]),
        _card("IV-0006", "Inv Five Holding"),
        _card("IV-0007", "Inv Seven (Holding)"),
        _card("IV-0008", "Inv Eight"),
        _card("IV-0009", "Inv Nine", history=[
            {"action": "relationship_removed", "target": "IN-0001", "note": "wrong CB block",
             "author": "patch_orange_cb.py", "datestamp": "2026-10-19"}]),
        _card("IV-0010", "Inv Ten"),
        _card("IV-0011", "Inv Eleven"),
        _card("IV-0013", "Inv Seven (Old)", history=[_retired("IV-0007")]),
        _card("IV-0014", "HTGF Opportunity Fund"),
        _card("IV-0015", "Inv Gone", history=[_retired(None)]),
        _card("IV-0630", "Table Investor"),
    ],
    "relationships": [
        _rel("IV-0002", "IN-0001", ref="https://example.org/round"),
    ],
}

SKIPPED = {("IV-0001", "IN-0001"), ("IV-0003", "IN-0001"), ("IV-0006", "IN-0001"), ("IV-0007", "IN-0001"),
           ("IV-0008", "IN-0001"), ("IV-0009", "IN-0001"), ("IV-0010", "IN-0001"), ("IV-0630", "IN-0001")}
CREATED = {("IV-0004", "IN-0001"), ("IV-0011", "IN-0001"), ("IV-0014", "IN-0001"), ("IV-0631", "IN-0001"),
           ("IV-0001", "IN-0002")}


def _md5(path):
    if not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _run(*args):
    return subprocess.run([sys.executable, "-B", "-I", SCRIPT, *args],
                          capture_output=True, text=True, timeout=60)


class ImportInvestors(unittest.TestCase):
    def setUp(self):
        self.real_md5 = _md5(REAL_DB)
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "copy.json")
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=False, indent=2)

    def tearDown(self):
        self.tmp.cleanup()
        self.assertEqual(_md5(REAL_DB), self.real_md5, "docs/data/database.json changed")

    def raw(self):
        with open(self.db, "rb") as f:
            return f.read()

    def load(self):
        with open(self.db, encoding="utf-8") as f:
            return json.load(f)

    def test_missing_db(self):
        r = _run("--dry-run", "--db", os.path.join(self.tmp.name, "nope.json"))
        self.assertEqual(r.returncode, 2)
        self.assertIn("--db: database file not found", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_dry_run_report_and_no_write(self):
        before = self.raw()
        r = _run("--dry-run", "--db", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.raw(), before)
        out = r.stdout
        self.assertIn("New IV entities to create: 1", out)
        self.assertIn("New relationships to create: 5", out)
        self.assertIn("Skipped, removed earlier (recorded in history[]): 8", out)
        for s, t in SKIPPED:
            self.assertIn(f"  - {s} (", out)
        self.assertIn("IV-0001 (Inv One) -> IN-0001 (Company A): removed 2026-12-01 by "
                      "patch_remove_relationships.py (history of IN-0001)", out)
        self.assertIn("IV-0007 (Inv Seven (Holding)) -> IN-0001 (Company A): removed 2026-03-28 by "
                      "nelsonmau (history of IN-0001)", out)
        self.assertIn("IV-0630 (Table Investor) -> IN-0001 (Company A): removed 2026-03-28", out)
        self.assertIn("IV-0008 (Inv Eight) -> IN-0001 (Company A): removed 2026-10-02 by "
                      "patch_move_relationships.py (history of IN-0003)", out)
        self.assertIn("IV-0009 (Inv Nine) -> IN-0001 (Company A): removed 2026-10-19 by "
                      "patch_orange_cb.py (history of IV-0009)", out)
        self.assertIn("IV-0010 (Inv Ten) -> IN-0001 (Company A): removed 2026-10-01 by "
                      "patch_remove_relationships.py (history of IN-0003)", out)
        self.assertNotIn("IV-0002 (Inv Two) ->", out)        # restored and present: not a skip
        self.assertNotIn("IV-0004 (Inv Four) -> IN-0001 (Company A): removed", out)   # another type
        self.assertNotIn("IV-0014 (HTGF Opportunity Fund) -> IN-0001 (Company A): removed", out)
        self.assertIn("Legacy removal entries not resolved to one investor (nothing skipped for them): 1", out)
        self.assertIn("IN-0001: REL-0002: 'Ghost Capital' matches 0 IV-* cards", out)
        self.assertIn("Skipped, card retired without an active canonical card: 2", out)
        self.assertIn("  - IV-0015 -> IN-0001", out)
        self.assertIn("  - company IN-0004: all its top_investors", out)
        self.assertIn("New relationships towards a company with removed investors "
                      "(check the name is not one of them): 4", out)
        self.assertIn("  - IV-0631 (Brand New) -> IN-0001 (Company A); removed earlier: IV-0001 (Inv One), ", out)
        self.assertNotIn("-> IN-0002 (Company B); removed earlier", out)
        self.assertIn("[DRY RUN] No changes written.", out)

    def test_apply_and_rerun(self):
        r = _run("--db", self.db)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("+1 IV entities, +5 relationships (8 removed earlier, skipped)", r.stdout)
        db = self.load()
        old = FAKE_DB["relationships"]
        self.assertEqual(db["relationships"][:len(old)], old)
        new = db["relationships"][len(old):]
        self.assertEqual({(x["source"], x["target"]) for x in new}, CREATED)
        self.assertTrue(all(x["type"] == "investment" and x["source_ref"] == "crunchbase_top_investors" for x in new))
        self.assertFalse({(x["source"], x["target"]) for x in db["relationships"]} & SKIPPED)
        self.assertFalse({x["source"] for x in db["relationships"]} & {"IV-0015", "IV-0013", "IV-0005"})
        self.assertFalse({x["target"] for x in db["relationships"]} & {"IN-0003", "IN-0004"})
        ents = {e["id"]: e for e in db["entities"]}
        self.assertEqual(ents["IV-0631"]["name"], "Brand New")
        for e in FAKE_DB["entities"]:                       # existing cards untouched
            self.assertEqual(ents[e["id"]], e)
        before = self.raw()
        r2 = _run("--db", self.db)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn("Nothing to write: +0 IV entities, +0 relationships (8 removed earlier, skipped)", r2.stdout)
        self.assertEqual(self.raw(), before)               # not rewritten: _updated unchanged


if __name__ == "__main__":
    result = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if result.wasSuccessful() else 1)
