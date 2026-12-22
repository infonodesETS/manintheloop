#!/usr/bin/env python3
"""
Prova automatica, senza rete, delle chiavi ripetute in scripts/import_sec_ownership.py (punto 8a della revisione di
van Basten del 2026-12-12, ROADMAP.md «merge di due titolari della stessa riga del documento»).

S5: la chiave (titolare, azienda, classe) non è mai ripetuta nella release. Fino al 2026-12-22 l'import la fermava
solo fra le relazioni nuove: se due righe del file portavano alla stessa relazione già nel database (per esempio due
titolari di una posizione congiunta, stesso `riga_documento`, uniti in una scheda sola), l'apply scriveva la stessa
relazione «cambiata» due volte, con il campo `riga_documento` che validate.py poi rifiuta («the only current row of
its group»). Usa la radice finta di test_import_sec_note.py. Non legge né scrive docs/data/database.json, rawdata/ o
work/ del repo.

Casi:
  1. due righe dello stesso gruppo, con due depositanti assegnati alla stessa scheda IV, e la relazione già nel
     database: l'apply si ferma, non scrive, e il messaggio dice le righe del file; il dry-run le elenca;
  2. le stesse due righe senza la relazione nel database (tutte e due nuove): l'apply si ferma come prima;
  3. le due righe con due schede diverse: l'apply scrive (nessun falso allarme).

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_import_sec_chiavi.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import importlib.util, json, pathlib, tempfile, unittest

QUI = pathlib.Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("test_import_sec_note", QUI / "test_import_sec_note.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

RD = "INTC-oltre5-3"


def congiunte():
    """Posizione congiunta: due depositanti sulla stessa riga del documento (righe 2 e 3 del file)."""
    return [base.riga("INTC", "Holder One", "E0001", "Common Stock", "300000000", "6.9", rd=RD),
            base.riga("INTC", "Holder Two", "E0002", "Common Stock", "300000000", "6.9", rd=RD)]


def stessa_scheda(radice):
    """E0001 ed E0002 assegnati tutti e due a IV-0002 (come dopo un merge dei due titolari)."""
    base.scrivi_csv(radice.dir / "work" / "b5-release1" / "proposta-gestori.csv", ["entita_id", "proposta_id", "stato"],
                    [{"entita_id": "E0001", "proposta_id": "IV-0002", "stato": "test"},
                     {"entita_id": "E0002", "proposta_id": "IV-0002", "stato": "test"}])


class ProvaChiavi(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = base.Radice(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def assert_fermo(self, nome):
        prima = self.r.db.read_bytes()
        p = self.r.lancia(nome)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("STOP", p.stderr)
        self.assertIn("IV-0002 IN-0001 Common Stock: righe 2, 3", p.stderr)
        self.assertEqual(self.r.db.read_bytes(), prima, "l'apply ha scritto nel database")
        return p

    # 1
    def test_chiave_ripetuta_gia_nel_db(self):
        self.r.release("2027-01-01", congiunte(), con_nota=False)
        p = self.r.lancia("2027-01-01")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        db = self.r.leggi()
        self.assertEqual(sorted(r["source"] for r in db["relationships"]), ["IV-0001", "IV-0002"])
        # i due titolari diventano una scheda sola: resta una relazione con `riga_documento` (come dopo merge_entities.py)
        db["relationships"] = [r for r in db["relationships"] if r["source"] == "IV-0002"]
        self.r.db.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")
        stessa_scheda(self.r)
        self.r.release("2027-02-01", congiunte(), con_nota=False)
        d = self.r.lancia("2027-02-01", apply=False)
        self.assertEqual(d.returncode, 0, d.stdout + d.stderr)
        self.assertIn("Chiavi ripetute nel file (nuove o gia nel DB): 1", d.stdout)
        self.assertIn("- IV-0002 IN-0001 Common Stock: righe 2, 3", d.stdout)
        self.assert_fermo("2027-02-01")

    # 2
    def test_chiave_ripetuta_fra_le_nuove(self):
        stessa_scheda(self.r)
        self.r.release("2027-01-01", congiunte(), con_nota=False)
        self.assert_fermo("2027-01-01")

    # 3
    def test_schede_diverse_si_scrive(self):
        self.r.release("2027-01-01", congiunte(), con_nota=False)
        p = self.r.lancia("2027-01-01")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Chiavi ripetute nel file (nuove o gia nel DB): 0", p.stdout)
        self.assertEqual(len(self.r.leggi()["relationships"]), 2)
        codice, out = base.valida(self.r.db)
        self.assertEqual(codice, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
