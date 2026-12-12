#!/usr/bin/env python3
"""
Prova automatica, senza rete, di scripts/import_sec_ownership.py (campo `note` delle `ownership`, #157) e del
controllo di `note` in scripts/validate.py.

Lavora su una radice finta in una cartella temporanea: copia dello script, release finte in
rawdata/sec-edgar/<release>/, tabelle finte in work/b5-release1/, database finto. Non legge né scrive
docs/data/database.json, rawdata/ o work/ del repo.

Casi:
  1. release senza colonna `nota` (come quelle fino alla 2026-11-21): relazioni senza `note`; seconda esecuzione 0
     modifiche (file identico byte per byte); una `note` già presente nel database non si tocca;
  2. release con la colonna `nota` (caso Intel di Andrea): la nota va nel campo `note` con il testo identico (anche
     con virgole e virgolette), voce in `history`; nota vuota = nessun campo; seconda esecuzione 0 modifiche;
  3. nota cambiata in una release dopo: valore nuovo e voce in `history` con il vecchio;
  4. nota tolta (cella vuota): il campo si toglie (mai `null`), voce in `history` con `new: null`;
  5. validate.py passa sui database scritti e rifiuta `note` numero, vuota, di soli spazi o su una relazione `role`;
  6. un gruppo di `riga_documento` con una riga bloccata (titolare senza decisione) non conta la bloccata (D2);
  7. `--apply` su un file che si chiama docs/data/database.json fuori dal repo dello script si ferma senza
     `--database-reale` e non scrive (D7).

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_import_sec_note.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, csv, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "import_sec_ownership.py"
VALIDATE = ROOT / "scripts" / "validate.py"

# testo di prova sul modello delle due note del proxy di Intel citate da Andrea nella #157 (non è la fonte vera)
NOTA_INTEL = ('Shareholding is in the name of the United States Department of Commerce. The percentage assumes full '
              'release of 149,438,785 shares held in escrow, "as described above".')
NOTA_NUOVA = "Shareholding is in the name of the United States Department of Commerce."

COLONNE = ["ticker", "nome", "tipo", "persona_id", "entita_id", "classe", "azioni", "percentuale", "percentuale_voti",
           "fonte_dichiarazione", "indirizzo", "riga_documento"]


def scheda(eid, nome, tipo, ruoli):
    return {"id": eid, "type": tipo, "roles": ruoli, "name": nome, "sector": None, "wikidata_id": None,
            "sources": {"crunchbase": None, "infonodes": None, "wikidata": None},
            "history": [{"date": "2026-01-01", "source": "manual", "author": "test", "field": "*", "old": None,
                         "new": None, "description": "test card"}],
            "validation": [], "tags": []}


DB0 = {"_schema": "3.0", "_updated": "2026-01-01",
       "entities": [scheda("IN-0001", "Intel", "company", ["manufacturer"]),
                    scheda("IN-0002", "Acme", "company", ["manufacturer"]),
                    scheda("IV-0001", "United States Government", "government_agency", ["investor"]),
                    scheda("IV-0002", "BlackRock", "investor", ["investor"])],
       "relationships": []}


def riga(ticker, nome, entita, classe, azioni, pct, voti="", fonte="Schedule 13G filed 2026-02-01", rd="", **extra):
    return {"ticker": ticker, "nome": nome, "tipo": "entity", "persona_id": "", "entita_id": entita, "classe": classe,
            "azioni": azioni, "percentuale": pct, "percentuale_voti": voti, "fonte_dichiarazione": fonte,
            "indirizzo": "c/o test", "riga_documento": rd, **extra}


def scrivi_csv(p, colonne, righe):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=colonne)
        w.writeheader()
        w.writerows(righe)


class Radice:
    """Radice finta: scripts/, rawdata/sec-edgar/, work/b5-release1/."""

    def __init__(self, tmp):
        self.dir = pathlib.Path(tmp)
        (self.dir / "scripts").mkdir()
        shutil.copy(SCRIPT, self.dir / "scripts" / SCRIPT.name)
        lav = self.dir / "work" / "b5-release1"
        scrivi_csv(lav / "proposta-aziende.csv", ["ticker", "proposta_id"],
                   [{"ticker": "INTC", "proposta_id": "IN-0001"}, {"ticker": "ACME", "proposta_id": "IN-0002"}])
        scrivi_csv(lav / "proposta-classi.csv", ["ticker", "classe_nel_filing", "id_proposto"], [])
        scrivi_csv(lav / "proposta-gestori.csv", ["entita_id", "proposta_id", "stato"],
                   [{"entita_id": "E0001", "proposta_id": "IV-0001", "stato": "test"},
                    {"entita_id": "E0002", "proposta_id": "IV-0002", "stato": "test"},
                    {"entita_id": "E0003", "proposta_id": "", "stato": "da decidere"}])
        scrivi_csv(lav / "proposta-ruoli.csv",
                   ["ruolo_nel_file", "dettaglio", "codici_proposti", "director_implicito", "revisione_nelson"], [])
        self.db = self.dir / "db.json"
        self.db.write_text(json.dumps(DB0, indent=2, ensure_ascii=False), encoding="utf-8")

    def release(self, nome, righe, con_nota):
        raw = self.dir / "rawdata" / "sec-edgar" / nome
        scrivi_csv(raw / "detentori-oltre-5.csv", COLONNE + (["nota"] if con_nota else []), righe)
        scrivi_csv(raw / "persone.csv", ["persona_id", "cik"], [])
        scrivi_csv(raw / "aziende.csv", ["ticker", "quote_al"],
                   [{"ticker": "INTC", "quote_al": "2026-03-01"}, {"ticker": "ACME", "quote_al": "2026-03-01"}])
        scrivi_csv(raw / "dirigenti.csv", ["persona_id", "ticker", "cariche", "fonte"], [])
        scrivi_csv(raw / "consiglieri.csv", ["persona_id", "ticker", "cariche", "nel_consiglio_dal", "indipendente"], [])
        scrivi_csv(raw / "comitati.csv", ["persona_id", "ticker", "presidente", "comitato", "riunioni", "anno_riunioni"], [])

    def lancia(self, nome, apply=True, db=None, extra=()):
        cmd = [sys.executable, "-B", "-I", str(self.dir / "scripts" / SCRIPT.name), "--release", nome,
               "--db", str(db or self.db), "--out", str(self.dir / "out" / nome)] + (["--apply"] if apply else []) + list(extra)
        return subprocess.run(cmd, capture_output=True, text=True, cwd=self.dir)

    def leggi(self, db=None):
        return json.loads((db or self.db).read_text(encoding="utf-8"))


def ownership(db, source, target="IN-0001"):
    return next(r for r in db["relationships"] if r["type"] == "ownership" and r["source"] == source and r["target"] == target)


def valida(percorso):
    p = subprocess.run([sys.executable, "-B", str(VALIDATE), str(percorso)], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


INTEL = lambda **kw: riga("INTC", "United States Government", "E0001", "Common Stock", "433333333", "8.4", **kw)
BLACKROCK = lambda **kw: riga("INTC", "BlackRock", "E0002", "Common Stock", "300000000", "6.9", **kw)
SOTTO = lambda **kw: riga("INTC", "Small holder", "E0002", "Class B", "1000", "1.0", **kw)


class ProvaNote(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.r = Radice(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def apply_ok(self, nome):
        p = self.r.lancia(nome)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def seconda_uguale(self, nome):
        prima = self.r.db.read_bytes()
        p = self.apply_ok(nome)
        self.assertIn("0 relazioni ownership, 0 cambiate, 0 scomparse", p.stdout)
        self.assertEqual(self.r.db.read_bytes(), prima, "la seconda esecuzione ha cambiato il database")

    def assert_valido(self):
        codice, out = valida(self.r.db)
        self.assertEqual(codice, 0, out)

    # 1
    def test_release_senza_colonna(self):
        self.r.release("2027-01-01", [INTEL(), BLACKROCK(), SOTTO()], con_nota=False)
        self.apply_ok("2027-01-01")
        db = self.r.leggi()
        self.assertEqual(len([r for r in db["relationships"] if r["type"] == "ownership"]), 2)
        for r in db["relationships"]:
            self.assertNotIn("note", r)
        self.seconda_uguale("2027-01-01")
        self.assert_valido()
        # una nota già nel database non si tocca con una release senza colonna
        db["relationships"][0]["note"] = NOTA_INTEL
        self.r.db.write_text(json.dumps(db, indent=2, ensure_ascii=False), encoding="utf-8")
        self.seconda_uguale("2027-01-01")
        self.assertEqual(self.r.leggi()["relationships"][0]["note"], NOTA_INTEL)

    # 2, 3, 4
    def test_release_con_nota(self):
        self.r.release("2027-01-01", [INTEL(), BLACKROCK(), SOTTO()], con_nota=False)
        self.apply_ok("2027-01-01")
        self.r.release("2027-02-01", [INTEL(nota=NOTA_INTEL), BLACKROCK(nota=""), SOTTO(nota="sotto soglia")], con_nota=True)
        self.apply_ok("2027-02-01")
        db = self.r.leggi()
        intel, br = ownership(db, "IV-0001"), ownership(db, "IV-0002")
        self.assertEqual(intel["note"], NOTA_INTEL)   # testo identico, virgole e virgolette comprese
        self.assertEqual(intel["release"], "2027-02-01")
        h = [x for x in intel["history"] if x["field"] == "note"]
        self.assertEqual(len(h), 1)
        self.assertEqual((h[0]["old"], h[0]["new"]), (None, NOTA_INTEL))
        self.assertNotIn("note", br)                 # nota vuota: nessun campo
        self.assertEqual(br["history"], [])          # e nessuna modifica
        self.seconda_uguale("2027-02-01")
        self.assert_valido()

        # 3: nota cambiata
        self.r.release("2027-03-01", [INTEL(nota=NOTA_NUOVA), BLACKROCK(nota="")], con_nota=True)
        self.apply_ok("2027-03-01")
        intel = ownership(self.r.leggi(), "IV-0001")
        self.assertEqual(intel["note"], NOTA_NUOVA)
        h = [x for x in intel["history"] if x["field"] == "note"]
        self.assertEqual((h[-1]["old"], h[-1]["new"], h[-1]["release"]), (NOTA_INTEL, NOTA_NUOVA, "2027-03-01"))
        self.seconda_uguale("2027-03-01")

        # 4: nota tolta (spazi soli = vuota)
        self.r.release("2027-04-01", [INTEL(nota="   "), BLACKROCK(nota="")], con_nota=True)
        self.apply_ok("2027-04-01")
        intel = ownership(self.r.leggi(), "IV-0001")
        self.assertNotIn("note", intel)
        h = [x for x in intel["history"] if x["field"] == "note"]
        self.assertEqual((h[-1]["old"], h[-1]["new"]), (NOTA_NUOVA, None))
        self.seconda_uguale("2027-04-01")
        self.assert_valido()

    def test_nota_in_relazione_nuova(self):
        self.r.release("2027-02-01", [INTEL(nota=NOTA_INTEL), BLACKROCK(nota="")], con_nota=True)
        self.apply_ok("2027-02-01")
        db = self.r.leggi()
        self.assertEqual(ownership(db, "IV-0001")["note"], NOTA_INTEL)
        self.assertEqual(ownership(db, "IV-0001")["history"], [])
        self.assertNotIn("note", ownership(db, "IV-0002"))
        self.seconda_uguale("2027-02-01")
        self.assert_valido()

    # 5
    def test_validate_rifiuta(self):
        self.r.release("2027-02-01", [INTEL(nota=NOTA_INTEL), BLACKROCK(nota="")], con_nota=True)
        self.apply_ok("2027-02-01")
        base = self.r.leggi()
        role = {"id": "REL-0099", "type": "role", "source": "PER-0001", "target": "IN-0001", "current": True,
                "release": "2027-02-01", "roles": {"ceo": {"role_text": "CEO"}}, "source_ref": ["x#2"],
                "created_at": "2027-02-01", "history": [], "note": "x"}
        casi = [("note numero", lambda db: ownership(db, "IV-0001").update(note=5), "note must be a non-empty string"),
                ("note vuota", lambda db: ownership(db, "IV-0001").update(note=""), "note must be a non-empty string"),
                ("note di soli spazi", lambda db: ownership(db, "IV-0001").update(note="  "), "note must be a non-empty string"),
                ("note null", lambda db: ownership(db, "IV-0001").update(note=None), "note must be a non-empty string"),
                ("note su una relazione role",
                 lambda db: (db["entities"].append(scheda("PER-0001", "Test Person", "person", ["investor"])),
                             db["relationships"].append(role)), "unknown key 'note'")]
        for nome, modifica, atteso in casi:
            with self.subTest(nome):
                db = copy.deepcopy(base)
                modifica(db)
                p = self.r.dir / "caso.json"
                p.write_text(json.dumps(db, ensure_ascii=False), encoding="utf-8")
                codice, out = valida(p)
                self.assertEqual(codice, 1, out)
                self.assertIn(atteso, out)

    # 6
    def test_gruppo_con_riga_bloccata(self):
        self.r.release("2027-01-01", [INTEL(rd="INTC-oltre5-1"),
                                      riga("INTC", "Undecided", "E0003", "Common Stock", "433333333", "8.4", rd="INTC-oltre5-1")],
                       con_nota=False)
        p = self.r.lancia("2027-01-01", apply=False)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("- bloccata: 1", p.stdout)
        anteprima = json.loads((self.r.dir / "out" / "2027-01-01" / "relazioni-anteprima.json").read_text(encoding="utf-8"))
        self.assertEqual(len(anteprima), 1)
        self.assertNotIn("riga_documento", anteprima[0])   # la bloccata non conta: gruppo di una riga
        with open(self.r.dir / "out" / "2027-01-01" / "riconciliazione.csv", encoding="utf-8") as f:
            self.assertEqual([int(x["riga"]) for x in csv.DictReader(f)], [2, 3])   # report in ordine di riga

    # 7
    def test_guardia_database_di_un_repo(self):
        self.r.release("2027-01-01", [INTEL()], con_nota=False)
        altro = self.r.dir / "altro-checkout" / "docs" / "data" / "database.json"
        altro.parent.mkdir(parents=True)
        shutil.copy(self.r.db, altro)
        prima = altro.read_bytes()
        p = self.r.lancia("2027-01-01", db=altro)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("--database-reale", p.stdout + p.stderr)
        self.assertEqual(altro.read_bytes(), prima)
        p = self.r.lancia("2027-01-01", db=altro, extra=["--database-reale"])
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotEqual(altro.read_bytes(), prima)


if __name__ == "__main__":
    unittest.main(verbosity=2)
