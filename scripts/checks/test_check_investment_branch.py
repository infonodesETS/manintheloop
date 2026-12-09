#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/check_investment_branch.py.

Lavora solo su un database finto scritto in una cartella temporanea: non legge né scrive docs/data/, cosi non
dipende dai dati veri. La "base" è il database finto; il caso buono è una sua copia su cui si lancia
scripts/add_investment.py --apply (IV-0001 -> IN-0001, coppia tolta in passato: nessun avviso), come si farebbe in
un branch. I casi cattivi alterano la copia buona in un punto, ognuno con il messaggio atteso. In più: riferimento
git illeggibile (exit 2, senza traceback).

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_check_investment_branch.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHECK = os.path.join(ROOT, "scripts", "check_investment_branch.py")
ADD = os.path.join(ROOT, "scripts", "add_investment.py")
INV, TGT = "IV-0001", "IN-0001"
URL = "https://example.org/series-a"
AUTORE = "nelsonmau (proposed by Claude, approved 2026-01-02)"
RETIRED = {"date": "2026-01-01", "author": "test", "action": "entity_retired", "canonical": "IN-0002"}


def _card(eid, roles, history=None):
    return {"id": eid, "name": "Card %s" % eid, "type": "company", "roles": roles,
            "sources": {"infonodes": None}, "history": history or [], "validation": []}


VECCHIA = {"source": INV, "target": TGT, "type": "investment", "source_ref": "crunchbase_top_investors",
           "created_at": "2025-01-01"}
FAKE_DB = {
    "_schema": "3.0",
    "_updated": "2026-01-01",
    "entities": [
        _card("IV-0001", ["investor"]),
        _card("IV-0002", ["investor"]),
        # target con la rimozione della coppia IV-0001 -> IN-0001 nella history (caso "rimessa": nessun avviso)
        _card("IN-0001", ["manufacturer"], [{"date": "2025-06-01", "source": "manual", "author": "test",
                                             "field": "relationships", "old": VECCHIA, "new": None,
                                             "description": "Removed: not found in the Crunchbase Top 5."}]),
        _card("IN-0002", ["manufacturer"]),                 # mai collegata a IV-0001: avviso "nuovo collegamento"
        _card("IN-0003", ["manufacturer"], [RETIRED]),      # ritirata
    ],
    "relationships": [
        {"source": "IV-0002", "target": "IN-0002", "type": "investment", "source_ref": "crunchbase_top_investors",
         "created_at": "2025-01-01"},
        {"source": "IN-0002", "target": "IN-0001", "type": "parte_di", "id": "REL-0001"},
    ],
}


def scrivi(percorso, db):
    with open(percorso, "w", encoding="utf-8") as f:
        f.write(json.dumps(db, indent=2, ensure_ascii=False))


def leggi(percorso):
    with open(percorso, encoding="utf-8") as f:
        return json.load(f)


def ent(db, eid):
    return next(e for e in db["entities"] if e["id"] == eid)


def _run(script, *args, cwd=None):
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=os.path.dirname(cwd) if cwd else "")
    return subprocess.run([sys.executable, "-B", "-I", script, *args], capture_output=True, text=True,
                          timeout=60, cwd=cwd, env=env)


def add(percorso, inv, tgt):
    p = _run(ADD, inv, tgt, "--source-ref", URL, "--as-of", "2025-07-29", "--why", "Test: restores the link.",
             "--author", AUTORE, "--db", percorso, "--history-letta", "--apply")
    assert p.returncode == 0, p.stdout + p.stderr


class TestCheckInvestmentBranch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.base = os.path.join(cls.tmp.name, "base.json")
        scrivi(cls.base, FAKE_DB)
        cls.buono = os.path.join(cls.tmp.name, "buono.json")
        scrivi(cls.buono, FAKE_DB)
        add(cls.buono, INV, TGT)
        cls.buono_db = leggi(cls.buono)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, db=None, base=None):
        """Lancia il controllo; db/base None = i file buono/base, altrimenti un dizionario da scrivere."""
        pdb, pbase = self.buono, self.base
        if db is not None:
            pdb = os.path.join(self.tmp.name, "caso.json")
            scrivi(pdb, db)
        if base is not None:
            pbase = os.path.join(self.tmp.name, "caso-base.json")
            scrivi(pbase, base)
        p = _run(CHECK, "--base-file", pbase, "--db", pdb)
        return p.returncode, p.stdout + p.stderr

    def guasto(self, atteso, db, base=None):
        code, out = self.check(db, base)
        self.assertEqual(code, 1, out)
        self.assertIn(atteso, out)
        self.assertNotIn("Traceback", out)

    def copia(self):
        return copy.deepcopy(self.buono_db)

    def voci(self, db):
        """Relazione nuova, voce di history e voce di validation nuove del target."""
        t = ent(db, TGT)
        return db["relationships"][-1], t["history"][-1], t["validation"][-1]

    # --- casi buoni ---
    def test_buono(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("CONTROLLO INVESTMENT SUPERATO", out)
        self.assertIn("nuove: 1", out)
        self.assertNotIn("nuovo collegamento", out)

    def test_nessuna_modifica(self):
        code, out = self.check(db=FAKE_DB)
        self.assertEqual(code, 0, out)

    def test_due_relazioni(self):
        p = os.path.join(self.tmp.name, "due.json")
        scrivi(p, self.buono_db)
        add(p, "IV-0002", TGT)
        code, out = self.check(db=leggi(p))
        self.assertEqual(code, 0, out)
        self.assertIn("nuove: 2", out)

    def test_avviso_nuovo_collegamento(self):
        p = os.path.join(self.tmp.name, "nuovo.json")
        scrivi(p, FAKE_DB)
        add(p, INV, "IN-0002")
        code, out = self.check(db=leggi(p))
        self.assertEqual(code, 0, out)
        self.assertIn("nuovo collegamento", out)

    # --- riferimento illeggibile ---
    def test_ref_git_sbagliato(self):
        for args in (["--base", "nonesiste"], []):  # [] = merge-base di default, fuori da un repo git
            p = _run(CHECK, *args, "--db", self.buono, cwd=self.tmp.name)
            self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
            self.assertIn("ERRORE: git", p.stderr)
            self.assertNotIn("Traceback", p.stderr)

    def test_base_file_mancante(self):
        p = _run(CHECK, "--base-file", os.path.join(self.tmp.name, "manca.json"), "--db", self.buono)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertNotIn("Traceback", p.stderr)

    # --- struttura ---
    def test_altro_tipo(self):
        db = self.copia()
        db["relationships"][-1]["type"] = "parte_di"
        self.guasto("relazione nuova non investment", db)

    def test_con_id(self):
        db = self.copia()
        db["relationships"][-1]["id"] = "REL-9999"
        self.guasto("ha un id", db)

    def test_details_lead(self):
        db = self.copia()
        db["relationships"][-1]["details"] = {"lead": True}
        self.guasto("ha details.lead", db)

    def test_as_of_futuro(self):
        db = self.copia()
        db["relationships"][-1]["as_of"] = "2999-01-01"
        self.guasto("as_of non e una data vera", db)

    def test_history_relazione_doppia(self):
        db = self.copia()
        h = db["relationships"][-1]["history"]
        h.append(dict(h[0]))
        self.guasto("history deve essere una sola voce", db)

    def test_altra_scheda_cambiata(self):
        db = self.copia()
        ent(db, INV)["name"] = "Altro nome"
        self.guasto("%s e cambiata ma non e il target di una relazione nuova" % INV, db)

    def test_target_altro_campo(self):
        db = self.copia()
        ent(db, TGT)["name"] = "Altro nome"
        self.guasto("%s: cambia qualcosa oltre a history e validation" % TGT, db)

    def test_history_riscritta(self):
        db = self.copia()
        ent(db, TGT)["history"][0]["description"] = "riscritta"
        self.guasto("%s: la history di prima non e prefisso" % TGT, db)

    def test_validation_mancante(self):
        db = self.copia()
        ent(db, TGT)["validation"].pop()
        self.guasto("attese 1 voci di validation nuove", db)

    def test_voce_history_sbagliata(self):
        db = self.copia()
        ent(db, TGT)["history"][-1]["old"] = {}
        self.guasto("non registra la relazione", db)

    def test_relazione_vecchia_cambiata(self):
        db = self.copia()
        db["relationships"][0]["source_ref"] = "cambiata"
        self.guasto("le relazioni di prima non sono invariate", db)

    def test_relazione_non_in_coda(self):
        db = self.copia()
        db["relationships"].insert(0, db["relationships"].pop())
        self.guasto("le relazioni di prima non sono invariate", db)

    def test_coppia_gia_esistente(self):
        # base = la copia buona (la coppia c'e gia); il branch la aggiunge una seconda volta, con history e validation
        db = self.copia()
        db["relationships"].append(copy.deepcopy(db["relationships"][-1]))
        t = ent(db, TGT)
        t["history"].append(copy.deepcopy(t["history"][-1]))
        t["validation"].append(copy.deepcopy(t["validation"][-1]))
        self.guasto("esisteva gia", db, base=self.buono_db)

    def test_target_ritirato(self):
        # stessa voce entity_retired sul target nella base e nel branch, prima delle voci nuove
        base = copy.deepcopy(FAKE_DB)
        n = len(ent(base, TGT)["history"])
        ent(base, TGT)["history"].append(RETIRED)
        db = self.copia()
        ent(db, TGT)["history"].insert(n, RETIRED)
        self.guasto("target %s e una scheda ritirata" % TGT, db, base=base)

    def test_source_senza_ruolo_investor(self):
        base = copy.deepcopy(FAKE_DB)
        ent(base, INV)["roles"] = ["manufacturer"]
        db = self.copia()
        ent(db, INV)["roles"] = ["manufacturer"]
        self.guasto("non ha il ruolo investor", db, base=base)

    def test_entita_riordinate(self):
        db = self.copia()
        db["entities"][0], db["entities"][1] = db["entities"][1], db["entities"][0]
        self.guasto("le entita sono le stesse ma in un altro ordine", db)

    def test_top_level(self):
        db = self.copia()
        db["_schema"] = "cambiato"
        self.guasto("cambiano campi di primo livello oltre a _updated", db)

    # --- contenuto delle voci (revisione di Brontolo 2, N10-N18) ---
    def test_autore_senza_approvazione(self):
        db = self.copia()
        r, h, v = self.voci(db)
        for x in (r["history"][0], h["new"]["history"][0], h, v):
            x["author"] = "nelsonmau"
        self.guasto("non riporta l'approvazione", db)

    def test_autori_diversi(self):
        db = self.copia()
        self.voci(db)[2]["author"] = "altro (approved 2026-01-02)"
        self.guasto("autore diverso da quello della relazione", db)

    def test_date_target_future(self):
        db = self.copia()
        _, h, v = self.voci(db)
        h["date"] = v["datestamp"] = "2099-01-01"
        self.guasto("diversa da created_at", db)

    def test_created_at_diverso(self):
        db = self.copia()
        r, h, _ = self.voci(db)
        r["created_at"] = h["new"]["created_at"] = "2001-01-01"
        self.guasto("non e created_at", db)

    def test_chiavi_in_piu(self):
        db = self.copia()
        _, h, v = self.voci(db)
        h["wikidata_id"] = v["wikidata_id"] = "Q1"
        self.guasto("chiavi diverse da quelle di add_investment.py (in piu: ['wikidata_id']", db)

    def test_descrizioni_vuote(self):
        db = self.copia()
        _, h, v = self.voci(db)
        h["description"] = v["description"] = " "
        self.guasto("ha la descrizione vuota", db)

    def test_source_della_voce(self):
        db = self.copia()
        self.voci(db)[1]["source"] = "crunchbase"
        self.guasto("invece di \"manual\"", db)

    def test_source_ref_con_a_capo(self):
        db = self.copia()
        r, h, v = self.voci(db)
        r["source_ref"] = h["source_ref"] = h["new"]["source_ref"] = v["source_ref"] = URL + "\n"
        self.guasto("source_ref non e un URL http(s) senza spazi o a capo", db)

    def test_validation_senza_source_ref(self):
        db = self.copia()
        del self.voci(db)[2]["source_ref"]
        self.guasto("non ha il source_ref di", db)

    def test_updated(self):
        for val in (None, "boh", "2025-01-01"):
            db = self.copia()
            if val is None:
                del db["_updated"]
            else:
                db["_updated"] = val
            self.guasto("_updated", db)


if __name__ == "__main__":
    unittest.main(verbosity=1)
