#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/clear_classifications.py (2026-12-20, issue #290 e #291).

Lavora solo su un database e su CSV finti in una cartella temporanea: non legge né scrive docs/data/. I giudizi li scrive
import_classifications.py, così la prova copre il giro vero. Casi:
  - --help, dry-run, argomento sconosciuto o abbreviato: file identico;
  - ID come argomenti e in un file (commenti, righe vuote); ID=valore; due campi;
  - righe ferme, con --apply che non scrive nemmeno le righe buone: ID inesistente, scritto male, ripetuto, scheda
    ritirata, campo assente, valore diverso da quello atteso, anche già tolto;
  - motivo e autore mancanti o vuoti, nessun ID: errore;
  - il campo diventa null e la chiave resta; una voce di history con il valore vecchio e una di validation in coda; le
    voci di prima, gli altri campi e le altre schede identici; forma del file;
  - import, svuotamento, import con la cella vuota (non si ferma; senza svuotamento sì), import con un giudizio (scritto
    senza --update, da null); validate.py e check_b3_branch.py passano a ogni passo, anche con tutto sullo stesso branch;
  - scheda che ha perso il ruolo o cambiato tipo: validate.py fallisce prima e passa dopo;
  - secondo giro: file identico, nessuna voce doppia; elenco in parte già tolto: scrive solo il resto.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_clear_classifications.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, csv, json, os, re, subprocess, sys, tempfile, unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
INV, DEF = "investor_category", "defence_tech"
FOGLI = {INV: ("investitori.csv", "type", "source"), DEF: ("aziende.csv", "defence_tech", "colonna_M")}
WHY, AUTORE = "Judgement withdrawn from the sheet (test).", "Test reviewer"


def scheda(eid, tipo="company", ruoli=("manufacturer",), infonodes=None, history=()):
    return {"id": eid, "name": "Société %s" % eid, "type": tipo, "roles": list(ruoli), "wikidata_id": None,
            "sector": None, "tags": [], "sources": {"infonodes": infonodes}, "history": list(history), "validation": []}


VECCHIA = {"date": "2026-01-01", "source": "manual", "author": "test", "field": "*", "old": None, "new": None,
           "description": "Old entry"}
FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
    *[scheda("IN-000%d" % n, infonodes={"country": "Italy"}, history=[VECCHIA]) for n in range(1, 5)],
    scheda("IN-0005"),
    scheda("IN-0010", infonodes={DEF: "yes"}, history=[
        {"action": "entity_retired", "canonical": "IN-0001", "author": "test", "datestamp": "2026-04-01"}]),
    scheda("IV-0001", "fund", ("investor",)), scheda("IV-0002", "fund", ("investor",)),
]}


class TestClearClassifications(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.db, self.base = os.path.join(self.tmp, "database.json"), os.path.join(self.tmp, "prima.json")
        self.fogli = os.path.join(self.tmp, "classificazioni", "2026-01-02")
        os.makedirs(self.fogli)
        with open(os.path.join(self.tmp, "edf_orgs.json"), "w", encoding="utf-8") as f:
            f.write('{"orgs": {}}')
        self.scrivi(self.db, FAKE_DB)
        self.importa(DEF, {"IN-0001": "YES", "IN-0002": "NO", "IN-0003": "."})
        self.importa(INV, {"IV-0001": "Bank"})
        self.nuova_base()

    # attrezzi
    def scrivi(self, percorso, db):
        with open(percorso, "w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(db, indent=2, ensure_ascii=False))

    def leggi(self, percorso=None):
        with open(percorso or self.db, encoding="utf-8", newline="") as f:
            return f.read()

    def dati(self):
        return json.loads(self.leggi())

    def schede(self):
        return {e["id"]: e for e in self.dati()["entities"]}

    def nuova_base(self):
        """Il database di ora diventa la base con cui confronta check_b3_branch.py."""
        self.scrivi(self.base, self.dati())

    def script(self, nome, *argomenti):
        p = subprocess.run([sys.executable, "-B", "-I", os.path.join(SCRIPTS, nome), *argomenti],
                           capture_output=True, text=True, timeout=60, cwd=self.tmp)
        self.assertNotIn("Traceback", p.stderr)
        return p.returncode, p.stdout + p.stderr

    def importa(self, campo, giudizi, ferma=None):
        """Import con un foglio finto, senza --update. ferma: testo atteso se l'import si deve fermare."""
        nome, colonna, link = FOGLI[campo]
        percorso = os.path.join(self.fogli, nome)
        with open(percorso, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows([["id", "name", colonna, link]] + [[i, "Name", v, ""] for i, v in giudizi.items()])
        base = ("--campo", campo, "--csv", percorso, "--author", "Judge", "--criterio", "Criterion.", "--db", self.db)
        _, out = self.script("import_classifications.py", *base)
        md5 = re.search(r"md5 del rapporto: (\w{32})", out).group(1)
        code, out = self.script("import_classifications.py", *base, "--apply", "--rapporto-md5", md5)
        self.assertEqual(code, 1 if ferma else 0, out)
        self.assertIn(ferma or "", out)

    def togli(self, *argomenti, campo=DEF):
        return self.script("clear_classifications.py", "--campo", campo, "--why", WHY, "--author", AUTORE, "--db", self.db,
                           *argomenti)

    def applica(self, *argomenti, campo=DEF):
        code, out = self.togli(*argomenti, "--apply", campo=campo)
        self.assertEqual(code, 0, out)
        return out

    def rifiuta(self, atteso, *argomenti, campo=DEF):
        """Errore, sia nel dry-run sia con --apply, e file identico."""
        prima = self.leggi()
        for opzioni in ((), ("--apply",)):
            code, out = self.togli(*argomenti, *opzioni, campo=campo)
            self.assertNotEqual(code, 0, out)
            self.assertIn(atteso, out)
            self.assertEqual(prima, self.leggi(), "file cambiato")

    def valida(self):
        return self.script("validate.py", self.db)

    def controlli(self):
        for code, out in (self.valida(), self.script("check_b3_branch.py", "--db", self.db, "--base-file", self.base,
                                                     "--edf-orgs", os.path.join(self.tmp, "edf_orgs.json"))):
            self.assertEqual(code, 0, out)

    # O1
    def test_scrive_solo_con_apply(self):
        prima = self.leggi()
        code, out = self.script("clear_classifications.py", "--help")
        self.assertEqual((code, "usage:" in out), (0, True))
        code, out = self.togli("IN-0001")
        self.assertEqual(code, 0, out)
        self.assertIn("TOGLIE IN-0001 (Société IN-0001): yes -> null", out)
        self.assertIn("DRY-RUN: niente scritto.", out)
        for argomento in ("--forza", "--appl"):
            code, out = self.togli("IN-0001", argomento)
            self.assertEqual(code, 2, out)
        code, _ = self.togli("IN-0001", "--apply", campo="country")
        self.assertEqual(code, 2)
        self.assertEqual(prima, self.leggi())

    # O2
    def test_elenco_e_file(self):
        elenco = os.path.join(self.tmp, "id.txt")
        with open(elenco, "w", encoding="utf-8") as f:
            f.write("\ufeff# commento\nIN-0001=yes\n\n IN-0002  # nota\n")
        self.applica("IN-0003=unclear", "--file", elenco)
        self.assertEqual([self.schede()["IN-000%d" % n]["sources"]["infonodes"][DEF] for n in (1, 2, 3)], [None] * 3)
        self.controlli()

    def test_righe_ferme(self):
        for riga, atteso in (("IN-9999", "scheda inesistente"), ("in-0002", "riga non valida"), ("IN-0002=", "riga non valida"),
                             ("IN-0001=yes", "ID ripetuto"), ("IN-0010", "scheda ritirata (canonica: IN-0001)"),
                             ("IN-0004", "campo assente"), ("IN-0005", "campo assente"),
                             ("IN-0002=yes", "valore atteso yes, trovato no")):
            self.rifiuta("FERMA %s: %s" % (riga, atteso), "IN-0001", riga)   # IN-0001 è una riga buona
        self.rifiuta("campo assente", "IN-0001", campo=INV)
        self.rifiuta("serve almeno un ID")
        self.applica("IN-0002")
        self.rifiuta("valore atteso yes, trovato no (già tolto)", "IN-0001", "IN-0002=yes")

    # O3
    def test_motivo_e_autore(self):
        prima = self.leggi()
        for argomenti in (["--why", WHY], ["--author", AUTORE], ["--why", " ", "--author", AUTORE],
                          ["--why", WHY, "--author", " "]):
            code, out = self.script("clear_classifications.py", "--campo", DEF, "IN-0001", "--db", self.db, "--apply", *argomenti)
            self.assertEqual(code, 2, out)
        self.assertEqual(prima, self.leggi())

    def test_cambia_solo_il_previsto(self):
        vecchio = self.dati()
        vecchio["_updated"] = "2026-01-01"
        self.scrivi(self.db, vecchio)
        atteso, oggi = copy.deepcopy(vecchio), date.today().isoformat()
        e = next(x for x in atteso["entities"] if x["id"] == "IN-0001")
        e["sources"]["infonodes"][DEF] = None
        e["history"].append({"date": oggi, "source": "manual", "author": AUTORE, "field": "sources.infonodes." + DEF,
                             "old": "yes", "new": None, "description": WHY})
        e["validation"].append({"status": "infonodes_field_removed", "fields_removed": [DEF], "description": WHY,
                                "author": AUTORE, "datestamp": oggi})
        atteso["_updated"] = oggi
        self.applica("IN-0001")
        self.assertEqual(self.leggi(), json.dumps(atteso, indent=2, ensure_ascii=False))

    # O4, O5
    def test_giro_completo(self):
        tolto = {"IN-0001": "", "IN-0002": "NO", "IN-0003": "."}
        self.importa(DEF, tolto, ferma="nel foglio il giudizio non c'è più")
        self.applica("IN-0001")
        self.assertEqual(self.schede()["IN-0001"]["sources"]["infonodes"], {"country": "Italy", DEF: None})
        self.controlli()
        prima = self.leggi()
        self.importa(DEF, tolto)
        self.importa(DEF, {i: v for i, v in tolto.items() if v})   # anche con la riga tolta
        self.assertEqual(prima, self.leggi())
        for giudizio, valore in (("NO", "no"), ("YES", "yes")):   # diverso da quello tolto, poi uguale
            self.scrivi(self.db, json.loads(prima))
            self.importa(DEF, dict(tolto, **{"IN-0001": giudizio}))
            e = self.schede()["IN-0001"]
            self.assertEqual(e["sources"]["infonodes"][DEF], valore)
            self.assertEqual([(h["old"], h["new"]) for h in e["history"][1:]], [(None, "yes"), ("yes", None), (None, valore)])
            self.assertEqual([v["status"] for v in e["validation"]],
                             ["infonodes_field_set", "infonodes_field_removed", "infonodes_field_set"])
            self.controlli()
        self.scrivi(self.base, FAKE_DB)   # tutto nello stesso branch
        self.controlli()

    def test_investitori(self):
        self.applica("IV-0001=bank", campo=INV)
        self.controlli()
        self.importa(INV, {"IV-0001": "", "IV-0002": "Company"})
        self.importa(INV, {"IV-0001": "Public Body", "IV-0002": "Company"})
        self.assertEqual(self.schede()["IV-0001"]["sources"]["infonodes"], {INV: "public_body"})
        self.controlli()

    def test_scheda_che_non_puo_piu_avere_il_campo(self):
        db = self.dati()
        E = {e["id"]: e for e in db["entities"]}
        E["IN-0001"]["type"], E["IV-0001"]["roles"] = "institution", ["manufacturer"]
        self.scrivi(self.db, db)
        self.nuova_base()
        self.assertEqual(self.valida()[0], 1)
        self.applica("IN-0001")
        self.applica("IV-0001", campo=INV)
        self.controlli()

    # O6
    def test_secondo_giro(self):
        self.applica("IN-0001=yes")
        vecchio = self.dati()
        vecchio["_updated"] = "2026-01-01"   # si vede se il secondo giro tocca _updated
        self.scrivi(self.db, vecchio)
        prima = self.leggi()
        self.assertIn("Niente da fare.", self.applica("IN-0001=yes"))
        self.assertIn("Niente da fare.", self.applica("IN-0001"))
        self.assertEqual(prima, self.leggi())
        self.assertIn("da togliere 1, già null 1, ferme 0", self.applica("IN-0001", "IN-0002"))
        for i in ("IN-0001", "IN-0002"):
            self.assertEqual([v["status"] for v in self.schede()[i]["validation"]].count("infonodes_field_removed"), 1)
        self.controlli()


if __name__ == "__main__":
    unittest.main()
