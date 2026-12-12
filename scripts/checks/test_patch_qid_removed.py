#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/patch_qid_removed.py --retired-duplicate (2026-12-10).

Lavora solo su un database finto e su un file dei candidati finto, scritti in una cartella temporanea: non legge né
scrive docs/data/ né work/qid_candidates.json. Il caso buono è una scheda ritirata il cui QID era stato tolto e poi
rimesso, uguale a quello del canonico attivo (come IN-1014 Saab Aktiebolag e IN-1329 Saab): con --apply perde il QID,
tiene il blocco sources.wikidata, riceve una voce di history e una qid_removed con retired_duplicate e qid_kept_on,
e il candidato diventa "rejected"; le altre schede non cambiano e il database passa scripts/validate.py.
Casi rifiutati (exit 1, file invariati): ritirata senza l'opzione; ritirata con il QID lasciato dall'unione (nessuna
rimozione registrata); QID diverso da quello del canonico; QID confermato con qid_restored dopo la rimozione;
ritirata senza canonico; canonico ritirato; QID
messo solo prima della rimozione; --label diverso dall'etichetta del blocco; scheda attiva con l'opzione; l'opzione con --clear-wikidata-block o --orphan-wikidata-block;
--apply senza --history-letta. Il dry-run non scrive. Su una scheda attiva lo script fa quello che faceva prima.

Etichetta Wikidata null (2026-12-10; prima lo script andava in errore con TypeError): scheda attiva col blocco a
label null, percorso normale (dry-run e apply, nessun confronto di --label, come prima); ritirata col blocco a label
null, --label confrontato con l'etichetta del blocco del canonico (uguale: scrive; diversa: rifiuto; canonico senza
etichetta: rifiuto); blocco orfano a label null (rifiuto che dice che manca l'etichetta). Su una scheda con
l'etichetta piena la riga sources.wikidata del dry-run resta quella di prima.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_patch_qid_removed.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, hashlib, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATCH = os.path.join(ROOT, "scripts", "patch_qid_removed.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")


def _ret(canonical):
    return {"action": "entity_retired", "canonical": canonical, "note": "Duplicate (test).", "author": "test",
            "datestamp": "2026-04-01"}


def _set(d, q):
    return {"date": d, "source": "wikidata", "author": "search_missing_qids.py", "field": "wikidata_id",
            "old": None, "new": q, "description": "wikidata_id set via search (test)"}


def _null(d, q):
    return {"date": d, "action": "null_wikidata_id", "old": q, "new": None, "note": "QID nulled here (test).",
            "script": "manual patch"}


def _orphan(eid, q):
    """Scheda attiva con wikidata_id gia null e blocco orfano a label null, arricchito per q."""
    return {"id": eid, "name": "Card %s" % eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
            "sector": None, "tags": [],
            "sources": {"wikidata": {"label": None, "retrieved_at": "2026-01-02"}, "infonodes": None},
            "history": [_set("2026-01-01", q),
                        {"date": "2026-01-02", "source": "wikidata", "author": "enrich_wikidata.py",
                         "field": "sources.wikidata", "old": None, "new": "enriched from %s" % q},
                        _null("2026-02-01", q)],
            "validation": []}


def _nolabel(card):
    """Lo stesso blocco sources.wikidata, con label null (come IN-0728 e altre 55 schede attive, 2026-12-10)."""
    card["sources"]["wikidata"]["label"] = None
    return card


def _card(eid, qid, history, validation=None, block=True):
    return {"id": eid, "name": "Card %s" % eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": qid,
            "sector": None, "tags": [],
            "sources": {"wikidata": {"label": "Label %s" % qid, "retrieved_at": "2026-01-02"} if block and qid else None,
                        "infonodes": None},
            "history": history, "validation": validation or []}


REMOVED_AND_SET = lambda q: [_set("2026-01-01", q), _null("2026-02-01", q), _set("2026-03-01", q)]
FAKE_DB = {
    "_schema": "3.0",
    "_updated": "2026-01-01",
    "entities": [
        # caso buono: QID tolto e rimesso, uguale a quello del canonico attivo IN-0002
        _card("IN-0001", "Q1", REMOVED_AND_SET("Q1") + [_ret("IN-0002")]),
        _card("IN-0002", "Q1", [_set("2026-01-01", "Q1")]),
        # QID lasciato dall'unione (nessuna rimozione): resta
        _card("IN-0003", "Q2", [_set("2026-01-01", "Q2"), _ret("IN-0004")]),
        _card("IN-0004", "Q2", [_set("2026-01-01", "Q2")]),
        # QID diverso da quello del canonico
        _card("IN-0005", "Q3", REMOVED_AND_SET("Q3") + [_ret("IN-0006")]),
        _card("IN-0006", "Q4", [_set("2026-01-01", "Q4")]),
        # QID confermato con qid_restored dopo la rimozione
        _card("IN-0007", "Q1", REMOVED_AND_SET("Q1") + [_ret("IN-0002")],
              [{"status": "qid_restored", "wikidata_id": "Q1", "description": "Kept (test).", "author": "test",
                "datestamp": "2026-03-02"}]),
        # ritirata senza canonico
        _card("IN-0008", "Q5", REMOVED_AND_SET("Q5") + [_ret(None)]),
        # attiva con un QID sbagliato (percorso di prima)
        _card("IN-0009", "Q6", [_set("2026-01-01", "Q6")]),
        # canonico a sua volta ritirato (revisione di Gongolo, E2)
        _card("IN-0010", "Q7", REMOVED_AND_SET("Q7") + [_ret("IN-0011")]),
        _card("IN-0011", "Q7", [_set("2026-01-01", "Q7"), _ret("IN-0002")]),
        # QID messo solo prima della rimozione, nessuna rimessa dopo (E2: condizione di data e "nessuna rimessa")
        _card("IN-0012", "Q8", [_set("2026-01-01", "Q8"), _null("2026-02-01", "Q8"), _ret("IN-0013")]),
        _card("IN-0013", "Q8", [_set("2026-01-01", "Q8")]),
        # etichetta null (2026-12-10): attiva; ritirata con canonico che ha l'etichetta; ritirata e canonico senza;
        # blocco orfano senza etichetta
        _nolabel(_card("IN-0014", "Q9", [_set("2026-01-01", "Q9")])),
        _nolabel(_card("IN-0015", "Q10", REMOVED_AND_SET("Q10") + [_ret("IN-0016")])),
        _card("IN-0016", "Q10", [_set("2026-01-01", "Q10")]),
        _nolabel(_card("IN-0017", "Q11", REMOVED_AND_SET("Q11") + [_ret("IN-0018")])),
        _nolabel(_card("IN-0018", "Q11", [_set("2026-01-01", "Q11")])),
        _orphan("IN-0019", "Q12"),
    ],
    "relationships": [],
}
FAKE_CANDS = {"_total": 1, "candidates": [
    {"entity_id": "IN-0001", "entity_name": "Card IN-0001", "search_name": "Card IN-0001", "status": "accepted",
     "reason": "test", "qid": "Q1", "label": "Label Q1", "description": None}]}
TESTI = ["--label", "Label Q1", "--is", "a retired duplicate of IN-0002", "--why", "Test: set again by mistake."]


def scrivi(percorso, obj):
    with open(percorso, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=2, ensure_ascii=False))


def leggi(percorso):
    with open(percorso, encoding="utf-8") as f:
        return json.load(f)


def md5(percorso):
    with open(percorso, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def ent(db, eid):
    return next(e for e in db["entities"] if e["id"] == eid)


class TestRetiredDuplicate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        self.cands = os.path.join(self.tmp.name, "qid_candidates.json")
        scrivi(self.db, FAKE_DB)
        scrivi(self.cands, FAKE_CANDS)

    def tearDown(self):
        self.tmp.cleanup()

    def run_patch(self, *args):
        p = subprocess.run([sys.executable, "-B", "-I", PATCH, *args, "--db", self.db, "--candidates", self.cands],
                           capture_output=True, text=True, timeout=60, cwd=self.tmp.name)
        return p.returncode, p.stdout + p.stderr

    def rifiuto(self, atteso, *args):
        prima = (md5(self.db), md5(self.cands))
        code, out = self.run_patch(*args, "--history-letta", "--apply")
        self.assertEqual(code, 1, out)
        self.assertIn(atteso, out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(prima, (md5(self.db), md5(self.cands)), "file cambiati da un rifiuto")

    # --- caso buono ---
    def test_dry_run_non_scrive(self):
        prima = (md5(self.db), md5(self.cands))
        code, out = self.run_patch("IN-0001", "Q1", "--retired-duplicate", *TESTI)
        self.assertEqual(code, 0, out)
        self.assertIn("DRY-RUN: nessuna modifica scritta.", out)
        self.assertIn("canonico IN-0002", out)
        self.assertIn("tolto il 2026-02-01", out)
        self.assertIn("rimesso il 2026-03-01", out)
        self.assertEqual(prima, (md5(self.db), md5(self.cands)))

    def test_apply(self):
        code, out = self.run_patch("IN-0001", "Q1", "--retired-duplicate", *TESTI, "--evidence", "E.",
                                   "--weak-point", "W.", "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        prima, dopo = FAKE_DB, leggi(self.db)
        e0, e1 = ent(prima, "IN-0001"), ent(dopo, "IN-0001")
        self.assertIsNone(e1["wikidata_id"])
        self.assertEqual(e1["sources"], e0["sources"], "il blocco sources.wikidata deve restare")
        for k in ("name", "type", "roles"):
            self.assertEqual(e1[k], e0[k])
        self.assertEqual(e1["history"][:len(e0["history"])], e0["history"])
        self.assertEqual(e1["validation"][:len(e0["validation"])], e0["validation"])
        self.assertEqual(len(e1["history"]), len(e0["history"]) + 1)
        self.assertEqual(len(e1["validation"]), len(e0["validation"]) + 1)
        h, v = e1["history"][-1], e1["validation"][-1]
        self.assertEqual((h["field"], h["old"], h["new"], h["author"]), ("wikidata_id", "Q1", None, "patch_qid_removed.py"))
        self.assertNotIn("old_sources_wikidata", h)
        for frase in ("removed again from this retired card", "removed on 2026-02-01 (manual patch)",
                      "set again on 2026-03-01 by search_missing_qids.py", "duplicate of IN-0002 (Card IN-0002)",
                      "Test: set again by mistake.", "Decisive evidence: E.", "Weak point: W.",
                      "No other QID is needed"):
            self.assertIn(frase, h["description"])
        self.assertEqual(v["status"], "qid_removed")
        self.assertEqual((v["wikidata_id_removed"], v["retired_duplicate"], v["qid_kept_on"]), ("Q1", True, "IN-0002"))
        self.assertEqual(v["description"], h["description"])
        # le altre schede non cambiano (il canonico tiene il QID)
        for x in prima["entities"]:
            if x["id"] != "IN-0001":
                self.assertEqual(ent(dopo, x["id"]), x, x["id"])
        self.assertEqual(dopo["relationships"], prima["relationships"])
        c = leggi(self.cands)["candidates"][0]
        self.assertEqual(c["status"], "rejected")
        self.assertIn("Stato precedente: accepted", c["reason"])
        # il database passa validate.py
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        # seconda esecuzione: rifiutata, nulla scritto
        self.rifiuto("ha wikidata_id None, non Q1", "IN-0001", "Q1", "--retired-duplicate", *TESTI)

    # --- rifiuti ---
    def test_ritirata_senza_opzione(self):
        self.rifiuto("e una scheda ritirata", "IN-0001", "Q1", *TESTI)

    def test_qid_lasciato_dall_unione(self):
        self.rifiuto("non registra una rimozione di Q2", "IN-0003", "Q2", "--retired-duplicate", *TESTI)

    def test_qid_diverso_dal_canonico(self):
        self.rifiuto("il canonico IN-0006 ha wikidata_id 'Q4', non Q3", "IN-0005", "Q3", "--retired-duplicate", *TESTI)

    def test_qid_restored(self):
        self.rifiuto("una voce qid_restored dopo la rimozione", "IN-0007", "Q1", "--retired-duplicate", *TESTI)

    def test_senza_canonico(self):
        self.rifiuto("non ha un canonico esistente", "IN-0008", "Q5", "--retired-duplicate", *TESTI)

    def test_canonico_ritirato(self):
        self.rifiuto("il canonico IN-0011 di IN-0010 e a sua volta ritirato", "IN-0010", "Q7", "--retired-duplicate",
                     *TESTI)

    def test_nessuna_rimessa_dopo_la_rimozione(self):
        self.rifiuto("nessuna voce di history rimette Q8 su IN-0012 dopo la rimozione del 2026-02-01", "IN-0012", "Q8",
                     "--retired-duplicate", *TESTI)

    def test_label_diversa_dal_blocco(self):
        self.rifiuto("diverso dall'etichetta del blocco", "IN-0001", "Q1", "--retired-duplicate", "--label", "Other",
                     "--is", "X", "--why", "Y")

    def test_scheda_attiva(self):
        self.rifiuto("vale solo per una scheda ritirata", "IN-0002", "Q1", "--retired-duplicate", *TESTI)

    def test_qid_sbagliato(self):
        self.rifiuto("ha wikidata_id 'Q1', non Q9", "IN-0001", "Q9", "--retired-duplicate", *TESTI)

    def test_opzioni_incompatibili(self):
        for opt in ("--clear-wikidata-block", "--orphan-wikidata-block"):
            self.rifiuto("non si usa con", "IN-0001", "Q1", "--retired-duplicate", opt, *TESTI)

    def test_apply_senza_history_letta(self):
        prima = md5(self.db)
        code, out = self.run_patch("IN-0001", "Q1", "--retired-duplicate", *TESTI, "--apply")
        self.assertNotEqual(code, 0, out)
        self.assertIn("serve --history-letta", out)
        self.assertEqual(prima, md5(self.db))

    # --- percorso di prima, su una scheda attiva ---
    def test_attiva_come_prima(self):
        code, out = self.run_patch("IN-0009", "Q6", "--label", "L", "--is", "X", "--why", "Y",
                                   "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        e1 = ent(leggi(self.db), "IN-0009")
        self.assertIsNone(e1["wikidata_id"])
        v = e1["validation"][-1]
        self.assertEqual(v["status"], "qid_removed")
        self.assertNotIn("retired_duplicate", v)
        self.assertNotIn("qid_kept_on", v)
        self.assertTrue(v["description"].endswith("A correct QID may not exist: to be searched with the QID pipeline."))

    def test_attiva_etichetta_piena_riga_di_prima(self):
        code, out = self.run_patch("IN-0009", "Q6", "--label", "L", "--is", "X", "--why", "Y")
        self.assertEqual(code, 0, out)
        self.assertIn("  sources.wikidata: lasciato com'e (label Label Q6)\n", out)


class TestEtichettaNull(unittest.TestCase):
    """sources.wikidata.label null (2026-12-10): lo script di prima andava in errore (TypeError) prima di scrivere."""
    setUp = TestRetiredDuplicate.setUp
    tearDown = TestRetiredDuplicate.tearDown
    run_patch = TestRetiredDuplicate.run_patch
    rifiuto = TestRetiredDuplicate.rifiuto

    def altre_invariate(self, eid):
        dopo = leggi(self.db)
        for x in FAKE_DB["entities"]:
            if x["id"] != eid:
                self.assertEqual(ent(dopo, x["id"]), x, x["id"])
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    def test_attiva_dry_run(self):
        prima = (md5(self.db), md5(self.cands))
        code, out = self.run_patch("IN-0014", "Q9", "--label", "Whatever", "--is", "X", "--why", "Y")
        self.assertEqual(code, 0, out)
        self.assertNotIn("Traceback", out)
        self.assertIn("lasciato com'e (senza etichetta: label null)", out)
        self.assertIn("DRY-RUN: nessuna modifica scritta.", out)
        self.assertEqual(prima, (md5(self.db), md5(self.cands)))

    def test_attiva_apply(self):
        code, out = self.run_patch("IN-0014", "Q9", "--label", "Whatever", "--is", "X", "--why", "Y",
                                   "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        e0, e1 = ent(FAKE_DB, "IN-0014"), ent(leggi(self.db), "IN-0014")
        self.assertIsNone(e1["wikidata_id"])
        self.assertEqual(e1["sources"], e0["sources"], "senza --clear-wikidata-block il blocco resta")
        h, v = e1["history"][-1], e1["validation"][-1]
        self.assertEqual((h["field"], h["old"], h["new"]), ("wikidata_id", "Q9", None))
        self.assertIn("on Wikidata it is 'Whatever'", h["description"])
        self.assertEqual((v["status"], v["wikidata_label"]), ("qid_removed", "Whatever"))
        self.altre_invariate("IN-0014")

    def test_attiva_clear_wikidata_block(self):
        code, out = self.run_patch("IN-0014", "Q9", "--label", "Whatever", "--is", "X", "--why", "Y",
                                   "--clear-wikidata-block", "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        e1 = ent(leggi(self.db), "IN-0014")
        self.assertIsNone(e1["sources"]["wikidata"])
        self.assertEqual(e1["history"][-1]["old_sources_wikidata"], ent(FAKE_DB, "IN-0014")["sources"]["wikidata"])

    def test_ritirata_etichetta_del_canonico(self):
        code, out = self.run_patch("IN-0015", "Q10", "--retired-duplicate", "--label", "Label Q10", "--is", "X",
                                   "--why", "Y", "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("--label uguale a quella del blocco del canonico IN-0016", out)
        self.assertIn("lasciato com'e (senza etichetta: label null)", out)
        e0, e1 = ent(FAKE_DB, "IN-0015"), ent(leggi(self.db), "IN-0015")
        self.assertIsNone(e1["wikidata_id"])
        self.assertEqual(e1["sources"], e0["sources"])
        v = e1["validation"][-1]
        self.assertEqual((v["wikidata_label"], v["retired_duplicate"], v["qid_kept_on"]), ("Label Q10", True, "IN-0016"))
        self.altre_invariate("IN-0015")

    def test_ritirata_label_diversa_dal_canonico(self):
        self.rifiuto("diverso dall'etichetta del blocco sources.wikidata del canonico IN-0016 'Label Q10'",
                     "IN-0015", "Q10", "--retired-duplicate", "--label", "Other", "--is", "X", "--why", "Y")

    def test_ritirata_e_canonico_senza_etichetta(self):
        self.rifiuto("ne il blocco sources.wikidata di IN-0017 ne quello del canonico IN-0018 hanno un'etichetta",
                     "IN-0017", "Q11", "--retired-duplicate", "--label", "Label Q11", "--is", "X", "--why", "Y")

    def test_chiave_label_assente(self):
        # revisione di Gongolo 2, N1: la chiave assente non si chiama "label null"
        db = leggi(self.db)
        del ent(db, "IN-0014")["sources"]["wikidata"]["label"]
        scrivi(self.db, db)
        code, out = self.run_patch("IN-0014", "Q9", "--label", "Whatever", "--is", "X", "--why", "Y")
        self.assertEqual(code, 0, out)
        self.assertIn("lasciato com'e (senza etichetta: chiave label assente)", out)

    def test_blocco_orfano_senza_etichetta(self):
        self.rifiuto("il blocco sources.wikidata di IN-0019 non ha etichetta (label null)", "IN-0019", "Q12",
                     "--orphan-wikidata-block", "--label", "Label Q12", "--is", "X", "--why", "Y")


if __name__ == "__main__":
    unittest.main(verbosity=1)
