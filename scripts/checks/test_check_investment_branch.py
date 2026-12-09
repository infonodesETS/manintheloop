#!/usr/bin/env python3
"""
Prova di scripts/check_investment_branch.py, su copie del database in una cartella temporanea.

Legge docs/data/database.json in sola lettura e non lo modifica mai. Caso buono: dalla copia si toglie la
relazione Entropy IV-0625 -> Delian IN-1233 (questa e la "base"), poi su un'altra copia la si rimette con
scripts/add_investment.py --apply, come si farebbe in un branch; il controllo deve passare senza l'avviso di
nuovo collegamento (la history di IN-1233 registra la rimozione del 2026-03-28). Casi cattivi: la copia buona
alterata in un punto, ognuno con il messaggio atteso. Non usa git ne la rete.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_check_investment_branch.py
"""
import copy, json, os, subprocess, sys, tempfile, unittest

RADICE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DB = os.path.join(RADICE, "docs", "data", "database.json")
CHECK = os.path.join(RADICE, "scripts", "check_investment_branch.py")
ADD = os.path.join(RADICE, "scripts", "add_investment.py")
INV, TGT = "IV-0625", "IN-1233"
URL = "https://marathon.vc/blog/delian-series-a"
AUTORE = "nelsonmau (proposed by Claude, approved 2026-12-09)"


def scrivi(percorso, db):
    with open(percorso, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)


def leggi(percorso):
    with open(percorso, encoding="utf-8") as f:
        return json.load(f)


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history", []))


class TestCheckInvestmentBranch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = cls.tmp.name
        db = leggi(DB)
        db["relationships"] = [r for r in db["relationships"]
                               if not (r.get("source") == INV and r.get("target") == TGT and r.get("type") == "investment")]
        cls.base_db = db
        cls.base = os.path.join(d, "base.json")
        scrivi(cls.base, db)
        cls.buono = os.path.join(d, "buono.json")
        scrivi(cls.buono, db)
        p = subprocess.run([sys.executable, "-B", "-I", ADD, INV, TGT, "--source-ref", URL, "--as-of", "2025-07-29",
                            "--why", "Test: restores the investment removed on 2026-03-28.", "--author", AUTORE,
                            "--db", cls.buono, "--history-letta", "--apply"], capture_output=True, text=True)
        assert p.returncode == 0, p.stdout + p.stderr
        cls.buono_db = leggi(cls.buono)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def check(self, db=None, base=None):
        """Lancia il controllo; db/base None = i file buono/base, altrimenti un dizionario da scrivere."""
        d = self.tmp.name
        pdb, pbase = self.buono, self.base
        if db is not None:
            pdb = os.path.join(d, "caso.json")
            scrivi(pdb, db)
        if base is not None:
            pbase = os.path.join(d, "caso-base.json")
            scrivi(pbase, base)
        p = subprocess.run([sys.executable, "-B", "-I", CHECK, "--base-file", pbase, "--db", pdb],
                           capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def guasto(self, atteso, db, base=None):
        code, out = self.check(db, base)
        self.assertEqual(code, 1, out)
        self.assertIn(atteso, out)

    def copia(self):
        return copy.deepcopy(self.buono_db)

    def ent(self, db, eid):
        return next(e for e in db["entities"] if e["id"] == eid)

    # --- casi buoni ---
    def test_buono(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertIn("CONTROLLO INVESTMENT SUPERATO", out)
        self.assertIn("nuove: 1", out)
        self.assertNotIn("nuovo collegamento", out)

    def test_nessuna_modifica(self):
        code, out = self.check(db=self.base_db)
        self.assertEqual(code, 0, out)

    def test_avviso_nuovo_collegamento(self):
        # coppia mai collegata e mai tolta: passa, ma con l'avviso (come add_investment.py)
        legati = {r.get("target") for r in self.base_db["relationships"] if r.get("source") == INV}
        t = next(e["id"] for e in self.base_db["entities"] if e["id"].startswith("IN-") and e["id"] not in legati
                 and not retired(e) and INV not in json.dumps(e.get("history", [])))
        p = os.path.join(self.tmp.name, "nuovo.json")
        scrivi(p, self.base_db)
        r = subprocess.run([sys.executable, "-B", "-I", ADD, INV, t, "--source-ref", "https://example.org/round",
                            "--why", "Test.", "--author", AUTORE, "--db", p, "--history-letta", "--apply"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        code, out = self.check(db=leggi(p))
        self.assertEqual(code, 0, out)
        self.assertIn("nuovo collegamento", out)

    # --- casi cattivi ---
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

    def test_source_ref_non_url(self):
        db = self.copia()
        db["relationships"][-1]["source_ref"] = "crunchbase_top_investors"
        self.guasto("source_ref non e un URL", db)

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
        self.ent(db, INV)["name"] = "Altro nome"
        self.guasto("%s e cambiata ma non e il target di una relazione nuova" % INV, db)

    def test_target_altro_campo(self):
        db = self.copia()
        self.ent(db, TGT)["name"] = "Altro nome"
        self.guasto("%s: cambia qualcosa oltre a history e validation" % TGT, db)

    def test_history_riscritta(self):
        db = self.copia()
        self.ent(db, TGT)["history"][0]["description"] = "riscritta"
        self.guasto("%s: la history di prima non e prefisso" % TGT, db)

    def test_validation_mancante(self):
        db = self.copia()
        self.ent(db, TGT)["validation"].pop()
        self.guasto("attese 1 voci di validation nuove", db)

    def test_voce_history_sbagliata(self):
        db = self.copia()
        self.ent(db, TGT)["history"][-1]["old"] = {}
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
        t = self.ent(db, TGT)
        t["history"].append(copy.deepcopy(t["history"][-1]))
        t["validation"].append(copy.deepcopy(t["validation"][-1]))
        self.guasto("esisteva gia", db, base=self.buono_db)

    def test_target_ritirato(self):
        # stessa voce entity_retired su IN-1233 nella base e nel branch, prima delle voci nuove
        voce = {"date": "2026-01-01", "author": "test", "action": "entity_retired", "canonical": "IN-0001"}
        base = copy.deepcopy(self.base_db)
        bt = self.ent(base, TGT)
        n = len(bt["history"])
        bt["history"].append(voce)
        db = self.copia()
        self.ent(db, TGT)["history"].insert(n, voce)
        self.guasto("target %s e una scheda ritirata" % TGT, db, base=base)

    def test_source_senza_ruolo_investor(self):
        base = copy.deepcopy(self.base_db)
        self.ent(base, INV)["roles"] = ["manufacturer"]
        db = self.copia()
        self.ent(db, INV)["roles"] = ["manufacturer"]
        self.guasto("non ha il ruolo investor", db, base=base)

    def test_entita_riordinate(self):
        db = self.copia()
        db["entities"][0], db["entities"][1] = db["entities"][1], db["entities"][0]
        self.guasto("le entita sono le stesse ma in un altro ordine", db)

    def test_top_level(self):
        db = self.copia()
        db["_schema"] = "cambiato"
        self.guasto("cambiano campi di primo livello oltre a _updated", db)


if __name__ == "__main__":
    unittest.main(verbosity=1)
