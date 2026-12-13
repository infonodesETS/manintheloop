#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/check_b3_branch.py sui tre casi accettati dal 2026-12-13:
rinomina (patch_rename_entity.py), arricchimento Wikidata su QID invariato (enrich_wikidata.py, da null a un
blocco) e voce confirmed_no_entry (add_validation.py).

Lavora su un database finto in una cartella temporanea (non legge né scrive docs/data/). La base è il database
finto, passato con --base-file; il caso buono è una sua copia su cui girano davvero i tre script: i due con
--apply in un sottoprocesso, enrich_wikidata.py nel processo con le chiamate a Wikidata sostituite da funzioni
finte (nessuna richiesta esce dal computer). I casi cattivi alterano la copia buona in un punto, ognuno con il
messaggio atteso.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_check_b3_branch.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import contextlib, copy, io, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
CHECK = os.path.join(SCRIPTS, "check_b3_branch.py")
RENAME = os.path.join(SCRIPTS, "patch_rename_entity.py")
ADDVAL = os.path.join(SCRIPTS, "add_validation.py")
sys.path.insert(0, SCRIPTS)

import enrich_wikidata  # noqa: E402

VECCHIA = {"date": "2025-01-01", "author": "test", "field": "country", "old": None, "new": "Italy",
           "description": "set"}
BLOCCO = {"retrieved_at": "2025-01-01", "label": "Delta", "description": None, "aliases": []}


def _card(eid, name, qid, wd=None, type_="company"):
    return {"id": eid, "name": name, "type": type_, "roles": ["manufacturer"], "country": "Italy",
            "wikidata_id": qid, "sources": {"infonodes": None, "crunchbase": None, "wikidata": wd},
            "history": [dict(VECCHIA)], "validation": [{"status": "confirmed", "description": "old",
                                                        "author": "test", "datestamp": "2025-01-01"}]}


FAKE_DB = {
    "_schema": "3.0",
    "_updated": "2026-01-01",
    "entities": [
        _card("IN-0001", "Alfa SA", "Q1"),             # rinomina
        _card("IN-0002", "Beta", "Q2"),                # arricchimento Wikidata da null
        _card("IN-0003", "Gamma", None),               # confirmed_no_entry
        _card("IN-0004", "Delta", "Q4", dict(BLOCCO)),  # blocco gia presente (sostituirlo e un errore)
        _card("IN-0005", "Epsilon", None),             # non toccata
    ],
    "relationships": [{"source": "IN-0001", "target": "IN-0002", "type": "parte_di", "id": "REL-0001"}],
}
FAKE_EO = {"orgs": {"999": {"db_id": "IN-0002"}}}


def scrivi(percorso, db):
    with open(percorso, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))


def leggi(percorso):
    with open(percorso, encoding="utf-8") as f:
        return json.load(f)


def ent(db, eid):
    return next(e for e in db["entities"] if e["id"] == eid)


def _run(script, *args):
    return subprocess.run([sys.executable, "-B", "-I", script, *args], capture_output=True, text=True, timeout=60)


def applica(script, *args):
    p = _run(script, *args, "--history-letta", "--apply")
    assert p.returncode == 0, p.stdout + p.stderr


def arricchisci(percorso, *args):
    """enrich_wikidata.py su una copia, con Wikidata finto."""
    m = enrich_wikidata
    fake = {q: {"id": q, "labels": {"en": {"value": "Label %s" % q}}, "claims": {}} for q in ("Q1", "Q2", "Q4")}
    saved = (m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv)
    m.fetch_entities = lambda qids, *a, **k: {q: fake[q] for q in qids if q in fake}
    m.resolve_item_labels = lambda qids: {}
    m.time.sleep = lambda s: None
    sys.argv = ["enrich_wikidata.py", *args, "--db", percorso]
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            m.main()
    finally:
        m.fetch_entities, m.resolve_item_labels, m.time.sleep, sys.argv = saved


class TestCheckB3Branch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = os.path.join(cls.tmp.name, "base.json")
        cls.eo = os.path.join(cls.tmp.name, "edf_orgs.json")
        scrivi(cls.base, FAKE_DB)
        scrivi(cls.eo, FAKE_EO)
        cls.buono = os.path.join(cls.tmp.name, "buono.json")
        scrivi(cls.buono, FAKE_DB)
        applica(RENAME, "IN-0001", "Alfa", "--why", "Test: legal form dropped.", "--db", cls.buono)
        arricchisci(cls.buono, "--ids", "IN-0002")
        applica(ADDVAL, "IN-0003", "--status", "confirmed_no_entry", "--why", "Test: searched.",
                "--evidence", "SPARQL on the PIC returned no item", "--weak-point", "an absence is never proven",
                "--db", cls.buono)
        cls.buono_db = leggi(cls.buono)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, db=None):
        pdb = self.buono
        if db is not None:
            pdb = os.path.join(self.tmp.name, "caso.json")
            scrivi(pdb, db)
        p = _run(CHECK, "--base-file", self.base, "--db", pdb, "--edf-orgs", self.eo)
        return p.returncode, p.stdout + p.stderr

    def guasto(self, atteso, db):
        code, out = self.check(db)
        self.assertEqual(code, 1, out)
        self.assertIn(atteso, out)
        self.assertNotIn("Traceback", out)

    def copia(self):
        return copy.deepcopy(self.buono_db)

    # --- casi buoni ---
    def test_buono(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("CONTROLLO B3 SUPERATO", out)
        self.assertIn("Rinominate (1): IN-0001 | wikidata_enriched (1): IN-0002 | confirmed_no_entry (1): IN-0003", out)

    def test_nessuna_modifica(self):
        code, out = self.check(db=FAKE_DB)
        self.assertEqual(code, 0, out)
        self.assertNotIn("Rinominate", out)

    def test_due_rinomine(self):
        p = os.path.join(self.tmp.name, "due.json")
        scrivi(p, self.buono_db)
        applica(RENAME, "IN-0001", "Alfa Group", "--why", "Test: second rename.", "--db", p)
        code, out = self.check(db=leggi(p))
        self.assertEqual(code, 0, out)

    # --- schede ritirate nella base (revisione di Antonioli, 2026-12-13) ---
    def test_rinomina_su_ritirata(self):
        ritiro = {"date": "2026-01-01", "action": "entity_retired", "canonical": "IN-0005", "note": "test"}
        base = copy.deepcopy(FAKE_DB)
        ent(base, "IN-0001")["history"].append(copy.deepcopy(ritiro))
        db = self.copia()
        h = ent(db, "IN-0001")["history"]
        h.insert(len(ent(FAKE_DB, "IN-0001")["history"]), copy.deepcopy(ritiro))
        pbase = os.path.join(self.tmp.name, "base-ritirata.json")
        pdb = os.path.join(self.tmp.name, "caso-ritirata.json")
        scrivi(pbase, base)
        scrivi(pdb, db)
        p = _run(CHECK, "--base-file", pbase, "--db", pdb, "--edf-orgs", self.eo)
        out = p.stdout + p.stderr
        self.assertEqual(p.returncode, 1, out)
        self.assertIn("IN-0001 (rinomina): la scheda e ritirata nella base", out)
        self.assertNotIn("Traceback", out)

    # --- rinomina ---
    def test_nome_senza_voce(self):
        db = self.copia()
        ent(db, "IN-0005")["name"] = "Epsilon Srl"
        self.guasto("IN-0005 e cambiata ma non e", db)

    def test_nome_cambiato_dopo_la_voce(self):
        db = self.copia()
        ent(db, "IN-0001")["name"] = "Alfa X"
        self.guasto("IN-0001 (rinomina): nome di ora 'Alfa X'", db)

    def test_nome_senza_voce_su_scheda_attesa(self):
        db = self.copia()
        ent(db, "IN-0002")["name"] = "Beta X"
        self.guasto("IN-0002 (wikidata_enriched): campo name cambiato", db)

    def test_rinomina_senza_confirmed(self):
        db = self.copia()
        ent(db, "IN-0001")["validation"].pop()
        self.guasto("IN-0001 (rinomina): servono 1 voci confirmed", db)

    def test_rinomina_old_sbagliato(self):
        db = self.copia()
        ent(db, "IN-0001")["history"][-1]["old_value"] = "Altro"
        self.guasto("IN-0001 (rinomina): old_value 'Altro'", db)

    def test_rinomina_altro_autore(self):
        db = self.copia()
        ent(db, "IN-0001")["history"][-1]["author"] = "a mano"
        self.guasto("IN-0001 (rinomina): voce di history sul nome", db)

    # --- arricchimento Wikidata ---
    def test_wikidata_senza_voce(self):
        db = self.copia()
        ent(db, "IN-0005")["sources"]["wikidata"] = {"label": "Epsilon"}
        self.guasto("IN-0005 e cambiata ma non e", db)

    def test_wikidata_cambiato_senza_voce_su_scheda_attesa(self):
        db = self.copia()
        ent(db, "IN-0001")["sources"]["wikidata"] = {"label": "Alfa"}
        self.guasto("IN-0001 (rinomina): campo sources.wikidata cambiato", db)

    def test_blocco_sostituito_senza_voce(self):
        db = self.copia()
        ent(db, "IN-0004")["sources"]["wikidata"]["label"] = "Delta nuovo"
        self.guasto("IN-0004 e cambiata ma non e", db)

    def test_blocco_sostituito_con_force(self):
        p = os.path.join(self.tmp.name, "force.json")
        scrivi(p, self.buono_db)
        arricchisci(p, "--ids", "IN-0004", "--force")
        self.guasto("IN-0004 (wikidata_enriched): sources.wikidata aveva gia un blocco", leggi(p))

    def test_blocco_diverso_dalla_label(self):
        db = self.copia()
        ent(db, "IN-0002")["sources"]["wikidata"]["label"] = "Altra"
        self.guasto("IN-0002 (wikidata_enriched): voce wikidata_enriched non e quella", db)

    def test_wikidata_senza_validation(self):
        db = self.copia()
        ent(db, "IN-0002")["validation"].pop()
        self.guasto("IN-0002 (wikidata_enriched): serve una sola voce wikidata_enriched nuova (trovate 0)", db)

    def test_wikidata_qid_sbagliato(self):
        db = self.copia()
        ent(db, "IN-0002")["history"][-1]["new"] = "sources.wikidata populated (Q9)"
        self.guasto("IN-0002 (wikidata_enriched): voce di history sources.wikidata non e quella", db)

    def test_wikidata_qid_cambiato(self):
        db = self.copia()
        ent(db, "IN-0002")["wikidata_id"] = "Q9"
        self.guasto("IN-0002 (wikidata_enriched): wikidata_id 'Q2' -> 'Q9'", db)

    # --- confirmed_no_entry ---
    def test_no_entry_su_scheda_con_qid(self):
        db = self.copia()
        v = dict(ent(db, "IN-0003")["validation"][-1])
        ent(db, "IN-0004")["validation"].append(v)
        self.guasto("IN-0004 (confirmed_no_entry): la scheda ha un wikidata_id ('Q4')", db)

    def test_no_entry_con_history(self):
        db = self.copia()
        ent(db, "IN-0003")["history"].append({"date": "2026-01-02", "field": "country", "old": "Italy", "new": "Italy"})
        self.guasto("IN-0003 (confirmed_no_entry): history cambiata", db)

    def test_no_entry_senza_prova(self):
        db = self.copia()
        ent(db, "IN-0003")["validation"][-1]["description"] = "Test: searched."
        self.guasto("IN-0003 (confirmed_no_entry): il testo non ha", db)

    def test_no_entry_edf_project(self):
        base = copy.deepcopy(FAKE_DB)
        ent(base, "IN-0003")["type"] = "edf_project"
        db = self.copia()
        ent(db, "IN-0003")["type"] = "edf_project"
        p = os.path.join(self.tmp.name, "base-edf.json")
        scrivi(p, base)
        pdb = os.path.join(self.tmp.name, "caso-edf.json")
        scrivi(pdb, db)
        r = _run(CHECK, "--base-file", p, "--db", pdb, "--edf-orgs", self.eo)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("IN-0003 (confirmed_no_entry): scheda di progetto EDF", r.stdout)

    def test_no_entry_insieme_a_rinomina(self):
        db = self.copia()
        v = dict(ent(db, "IN-0003")["validation"][-1])
        ent(db, "IN-0001")["wikidata_id"] = "Q1"
        ent(db, "IN-0001")["validation"].append(v)
        self.guasto("IN-0001 (confirmed_no_entry): insieme ad altri cambi (rinomina)", db)

    # --- append-only e altri campi ---
    def test_history_non_in_coda(self):
        db = self.copia()
        h = ent(db, "IN-0001")["history"]
        h.insert(0, h.pop())
        self.guasto("IN-0001: history di prima non e prefisso", db)

    def test_history_vecchia_riscritta(self):
        db = self.copia()
        ent(db, "IN-0002")["history"][0]["description"] = "riscritta"
        self.guasto("IN-0002: history di prima non e prefisso", db)

    def test_altro_campo(self):
        for eid, campo, atteso in (("IN-0001", "type", "IN-0001 (rinomina): campo type cambiato"),
                                   ("IN-0002", "country", "IN-0002 (wikidata_enriched): campo country cambiato"),
                                   ("IN-0003", "country", "IN-0003 (confirmed_no_entry): campo country cambiato")):
            with self.subTest(eid=eid):
                db = self.copia()
                ent(db, eid)[campo] = "Altro"
                self.guasto(atteso, db)

    def test_altra_fonte(self):
        db = self.copia()
        ent(db, "IN-0002")["sources"]["crunchbase"] = {"profile_url": "https://example.org"}
        self.guasto("IN-0002 (wikidata_enriched): campo sources.crunchbase cambiato", db)


if __name__ == "__main__":
    unittest.main(verbosity=1)
