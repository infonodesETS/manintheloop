#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/import_classifications.py (2026-12-20, issue #290 e #291).

Lavora solo su un database e su CSV finti in una cartella temporanea: non legge né scrive docs/data/ e non contiene
righe dei fogli veri. Casi:
  - ogni etichetta dei due fogli scrive il valore previsto, una voce di history e una infonodes_field_set; le altre
    schede non cambiano; il risultato passa validate.py e check_b3_branch.py; i valori sono quelli di validate.py;
  - «Public Body» nella colonna del giudizio diventa public_body; la colonna public_kind da sola non scrive niente;
  - riga su una ritirata (anche in catena) senza conflitto e con conflitto; ritirate in ciclo; ritirata che ha già il
    campo, come la lascia un'unione: non ferma l'import;
  - due righe per la stessa scheda: entrambe, con i loro link, nella descrizione e nel rapporto;
  - righe ferme, con --apply che non scrive niente, nemmeno le righe buone: valore ignoto, scheda assente, ritirata
    senza canonica, ruolo, prefisso o tipo sbagliato, cella svuotata o riga tolta dopo un import (anche arrivato da
    una ritirata), valore cambiato senza --update;
  - valore cambiato con --update: due voci di history e due di validation, accettate da check_b3_branch.py;
  - spazi attorno ai valori; nome del foglio diverso segnalato; _updated e forma del file (indentazione, caratteri non
    ASCII, niente a capo finale);
  - secondo giro vuoto, file identico; niente scritto senza --apply; md5 assente o sbagliato;
  - il rapporto contiene i testi pubblici, il suo md5 cambia con la cella, il link, l'autore e il criterio, e --apply
    non lo riscrive; link che non è un URL: non scritto e segnalato;
  - argomenti rifiutati: autore vuoto, criterio mancante, CSV dell'altro foglio, CSV fuori da classificazioni/<data>/.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_import_classifications.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import csv, hashlib, importlib.util, json, os, re, subprocess, sys, tempfile, unittest
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
IMPORT = os.path.join(SCRIPTS, "import_classifications.py")
INV, DEF = "investor_category", "defence_tech"
FOGLI = {INV: ("investitori.csv", ["id", "name", "type", "public_kind", "source"]),
         DEF: ("aziende.csv", ["id", "name", "defence_tech", "colonna_M"])}
LINK = "https://example.org/about"
CRITERIO = "Test criterion."


def scheda(eid, tipo="investor", ruoli=("investor",), infonodes=None, canonica=False):
    """canonica: False = attiva; un ID o None = ritirata con quella scheda di arrivo."""
    h = [] if canonica is False else [{"action": "entity_retired", "canonical": canonica, "note": "Duplicate (test).",
                                       "author": "test", "datestamp": "2026-04-01"}]
    return {"id": eid, "name": "Card %s" % eid, "type": tipo, "roles": list(ruoli), "wikidata_id": None, "sector": None,
            "tags": [], "sources": {"infonodes": infonodes}, "history": h, "validation": []}


def azienda(eid, **k):
    return scheda(eid, "company", ("manufacturer",), **k)


FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
    *[scheda("IV-000%d" % n) for n in range(1, 7)],
    scheda("IV-0010", canonica="IV-0011"), scheda("IV-0011", canonica="IV-0001"),   # catena fino a IV-0001
    scheda("IV-0012", canonica=None),
    scheda("IV-0013", canonica="IV-0014"), scheda("IV-0014", canonica="IV-0013"),   # ciclo
    scheda("PER-0001", "person"),
    *[azienda("IN-000%d" % n, infonodes={"country": "Italy"}) for n in range(1, 8)],
    azienda("IN-0010", canonica="IN-0001"),
    scheda("IN-0020", "institution", ("manufacturer",)),
    scheda("IV-0020", "company"),
]}


def modulo(nome):
    s = importlib.util.spec_from_file_location(nome, os.path.join(SCRIPTS, nome + ".py"))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


class TestImportClassifications(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        self.base = os.path.join(self.tmp.name, "prima.json")
        self.rapporto = os.path.join(self.tmp.name, "rapporto.txt")
        self.cartella = os.path.join(self.tmp.name, "classificazioni", "2026-01-02")
        os.makedirs(self.cartella)
        for p in (self.db, self.base):
            with open(p, "w", encoding="utf-8") as f:
                f.write(json.dumps(FAKE_DB, indent=2, ensure_ascii=False))

    def tearDown(self):
        self.tmp.cleanup()

    def leggi(self, percorso):
        with open(percorso, encoding="utf-8", newline="") as f:
            return f.read()

    def schede(self):
        return {e["id"]: e for e in json.loads(self.leggi(self.db))["entities"]}

    def metti(self, eid, infonodes):
        """Cambia sources.infonodes di una scheda del database finto."""
        db = json.loads(self.leggi(self.db))
        next(e for e in db["entities"] if e["id"] == eid)["sources"]["infonodes"] = infonodes
        with open(self.db, "w", encoding="utf-8") as f:
            f.write(json.dumps(db, indent=2, ensure_ascii=False))

    def foglio(self, campo, *righe, cartella=None):
        """righe: (id, giudizio[, link[, public_kind]])."""
        nome, colonne = FOGLI[campo]
        percorso = os.path.join(cartella or self.cartella, nome)
        with open(percorso, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(colonne)
            for eid, v, *resto in righe:
                link, pubblico = (list(resto) + ["", ""])[:2]
                w.writerow([eid, "Card %s" % eid, v] + ([pubblico] if campo == INV else []) + [link])
        return percorso

    def lancia(self, campo, percorso, *opzioni, autore="Test reviewer", criterio=CRITERIO):
        p = subprocess.run([sys.executable, "-B", "-I", IMPORT, "--campo", campo, "--csv", percorso, "--author", autore,
                            "--criterio", criterio, "--db", self.db, *opzioni],
                           capture_output=True, text=True, timeout=60, cwd=self.tmp.name)
        self.assertNotIn("Traceback", p.stderr)
        return p.returncode, p.stdout + p.stderr

    def dry_run(self, campo, percorso, *opzioni, **k):
        prima = self.leggi(self.db)
        code, out = self.lancia(campo, percorso, "--rapporto", self.rapporto, *opzioni, **k)
        self.assertEqual(code, 0, out)
        self.assertIn("DRY-RUN: niente scritto.", out)
        self.assertEqual(prima, self.leggi(self.db), "il dry-run ha scritto")
        md5 = re.search(r"^md5 del rapporto: (\w{32})$", out, re.M).group(1)
        self.assertEqual(md5, hashlib.md5(self.leggi(self.rapporto).encode("utf-8")).hexdigest())
        return md5, out

    def applica(self, campo, percorso, *opzioni):
        md5, _ = self.dry_run(campo, percorso, *opzioni)
        code, out = self.lancia(campo, percorso, *opzioni, "--apply", "--rapporto-md5", md5)
        self.assertEqual(code, 0, out)
        return out

    def ferma(self, atteso, campo, percorso, *opzioni):
        """Il dry-run mostra la riga ferma; --apply con l'md5 giusto esce con 1 e non scrive."""
        md5, out = self.dry_run(campo, percorso, *opzioni)
        self.assertRegex(out, r"FERMA .*" + re.escape(atteso))
        self.assertEqual(len(re.findall(r"^  FERMA ", out, re.M)), 1, out)   # un solo motivo per scheda
        prima = self.leggi(self.db)
        code, out = self.lancia(campo, percorso, *opzioni, "--apply", "--rapporto-md5", md5)
        self.assertEqual(code, 1, out)
        self.assertIn("Niente scritto.", out)
        self.assertEqual(prima, self.leggi(self.db), "file cambiato con una riga ferma")

    def controlli(self):
        for comando in (["validate.py", self.db], ["check_b3_branch.py", "--db", self.db, "--base-file", self.base,
                                                   "--edf-orgs", os.path.join(self.tmp.name, "edf_orgs.json")]):
            if comando[0] == "check_b3_branch.py":
                with open(comando[-1], "w", encoding="utf-8") as f:
                    f.write('{"orgs": {}}')
            p = subprocess.run([sys.executable, "-B", "-I", os.path.join(SCRIPTS, comando[0]), *comando[1:]],
                               capture_output=True, text=True, timeout=60, cwd=ROOT)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)

    # valori ammessi
    def test_investitori_ogni_valore(self):
        casi = [("IV-0001", "Venture Capital", "venture_capital"), ("IV-0002", "Investment Fund", "investment_fund"),
                ("IV-0003", "Bank", "bank"), ("IV-0004", "Company", "company"), ("IV-0005", "Public Body", "public_body")]
        self.applica(INV, self.foglio(INV, *[(i, v, LINK) for i, v, _ in casi], ("IV-0006", "")))
        dopo = self.schede()
        for n, (i, cella, valore) in enumerate(casi, 2):
            e = dopo[i]
            self.assertEqual(e["sources"]["infonodes"], {INV: valore})
            self.assertEqual((len(e["history"]), len(e["validation"])), (1, 1))
            h, v = e["history"][0], e["validation"][0]
            self.assertEqual((h["field"], h["old"], h["new"]), ("sources.infonodes." + INV, None, valore))
            self.assertIn("'%s'" % cella, h["description"])
            self.assertEqual((v["status"], v["fields_set"]), ("infonodes_field_set", [INV]))
            for x in (h, v):
                self.assertEqual((x["author"], x["evidence_url"], x["source_ref"]),
                                 ("Test reviewer", LINK, "classificazioni/2026-01-02/investitori.csv#" + i))
        for x in FAKE_DB["entities"]:
            if x["id"] not in {c[0] for c in casi}:
                self.assertEqual(dopo[x["id"]], x)
        self.controlli()

    def test_aziende_ogni_valore(self):
        casi = [("YES", "yes"), (".YES", "yes"), ("NO", "no"), (".", "unclear"), (",", "unclear"),
                ("not sure which one", "unclear"), (". cant access website", "unclear")]
        self.applica(DEF, self.foglio(DEF, *[("IN-000%d" % n, v) for n, (v, _) in enumerate(casi, 1)]))
        dopo = self.schede()
        for n, (_, valore) in enumerate(casi, 1):
            e = dopo["IN-000%d" % n]
            self.assertEqual(e["sources"]["infonodes"], {"country": "Italy", DEF: valore})
            self.assertTrue(e["history"][0]["description"].endswith(CRITERIO))
            self.assertNotIn("evidence_url", e["history"][0])
        self.controlli()

    def test_stessi_valori_di_validate(self):
        campi = modulo("import_classifications").CAMPI
        self.assertEqual({c: set(x[3].values()) for c, x in campi.items()}, modulo("validate").CLASSIFICATIONS)

    def test_public_kind_non_dice_la_categoria(self):
        _, out = self.dry_run(INV, self.foglio(INV, ("IV-0001", "", "", "Ministry")))
        self.assertIn("valori da scrivere: {}", out)

    # schede ritirate
    def test_ritirata_senza_conflitto(self):
        self.applica(INV, self.foglio(INV, ("IV-0010", "Bank"), ("IV-0001", "")))
        dopo = self.schede()
        self.assertEqual(dopo["IV-0001"]["sources"]["infonodes"], {INV: "bank"})
        h = dopo["IV-0001"]["history"][0]
        self.assertTrue(h["source_ref"].endswith("investitori.csv#IV-0010"))
        self.assertIn("on retired card IV-0010", h["description"])
        for i in ("IV-0010", "IV-0011"):
            self.assertIsNone(dopo[i]["sources"]["infonodes"])
        self.controlli()

    def test_ritirata_stesso_giudizio(self):
        self.applica(DEF, self.foglio(DEF, ("IN-0010", "YES"), ("IN-0001", ".YES")))
        h = self.schede()["IN-0001"]["history"]
        self.assertEqual(len(h), 1)
        self.assertTrue(h[0]["source_ref"].endswith("aziende.csv#IN-0001"))   # vale la riga della scheda attiva

    def test_due_righe_tutti_i_link(self):
        altro = "https://example.net/proof"
        for attiva, ritirata, prova, riga in ((LINK, altro, LINK, "IN-0001"), ("", altro, altro, "IN-0010"),
                                              ("a note", altro, altro, "IN-0010"), (LINK, "a note", LINK, "IN-0001")):
            self.metti("IN-0001", None)
            self.applica(DEF, self.foglio(DEF, ("IN-0010", ".YES", ritirata), ("IN-0001", "YES", attiva)))
            e, letto = self.schede()["IN-0001"], self.leggi(self.rapporto)
            h = e["history"][-1]
            self.assertEqual(h["evidence_url"], prova)
            self.assertTrue(h["source_ref"].endswith("aziende.csv#" + riga))   # la prova sta con la sua riga
            self.assertIn("Same judgement in row %s" % ({"IN-0001", "IN-0010"} - {riga}).pop(), h["description"])
            for link in (attiva, ritirata):
                self.assertIn(link, letto)
                if link.startswith("http"):
                    self.assertIn(link, h["evidence_url"] + h["description"])
                elif link:
                    self.assertIn("NON SCRITTO, riga %s, non è un URL" % ("IN-0001" if link == attiva else "IN-0010"), letto)

    def test_ritirata_che_ha_gia_il_campo(self):
        self.metti("IN-0010", {DEF: "no"})   # come la lascia un'unione; il foglio è già allineato
        self.applica(DEF, self.foglio(DEF, ("IN-0001", "YES"), ("IN-0010", "YES")))
        self.metti("IN-0001", None)
        self.assertNotIn("FERMA", self.dry_run(DEF, self.foglio(DEF, ("IN-0001", ""), ("IN-0010", "")))[1])

    def test_forma_del_file(self):
        self.metti("IN-0007", {"country": "Côte d’Ivoire"})
        percorso = self.foglio(DEF, (" IN-0001 ", " YES ", " %s " % LINK), ("IN-0002", "NO"))
        self.dry_run(DEF, percorso)
        self.assertIn("Card IN-0002\n", self.leggi(self.rapporto))
        with open(percorso, encoding="utf-8") as f:
            testo = f.read().replace("Card IN-0002", "Other name")
        with open(percorso, "w", encoding="utf-8") as f:
            f.write(testo)
        self.applica(DEF, percorso)
        self.assertIn("Card IN-0002 (nel foglio: Other name)", self.leggi(self.rapporto))
        self.assertEqual(self.schede()["IN-0001"]["history"][0]["evidence_url"], LINK)
        dopo = self.leggi(self.db)
        self.assertEqual(dopo, json.dumps(json.loads(dopo), indent=2, ensure_ascii=False))
        self.assertEqual(json.loads(dopo)["_updated"], date.today().isoformat())

    def test_ritirata_con_conflitto(self):
        self.ferma("giudizi diversi: IN-0001=no, IN-0010=yes", DEF, self.foglio(DEF, ("IN-0010", "YES"), ("IN-0001", "NO")))

    # righe ferme: IN-0002 / IV-0002 sono righe buone, che non devono essere scritte
    def test_valore_ignoto(self):
        foglio = self.foglio(DEF, ("IN-0001", "Maybe"), ("IN-0002", "YES"))
        self.ferma("valore non previsto: 'Maybe'", DEF, foglio)
        self.metti("IN-0001", {DEF: "no"})   # con un valore nel database il motivo resta uno solo
        self.ferma("valore non previsto: 'Maybe'", DEF, foglio)

    def test_scheda_sbagliata(self):
        for i in ("IV-9999", "IV-0012", "IV-0013"):
            self.ferma("scheda assente", INV, self.foglio(INV, (i, "Bank"), ("IV-0002", "Bank")))
        for i in ("IN-0001", "PER-0001"):   # ruolo sbagliato, prefisso sbagliato
            self.ferma("%s non è una scheda IV- o IN- con ruolo investor" % i, INV,
                       self.foglio(INV, (i, "Bank"), ("IV-0002", "Bank")))
        for i in ("IN-0020", "IV-0020"):   # tipo sbagliato, prefisso sbagliato
            self.ferma("%s non è una società IN-" % i, DEF, self.foglio(DEF, (i, "YES"), ("IN-0002", "YES")))

    def test_cella_svuotata_o_riga_tolta(self):
        self.applica(DEF, self.foglio(DEF, ("IN-0010", "YES"), ("IN-0002", "NO")))   # yes arriva su IN-0001
        for righe in ([("IN-0010", "YES"), ("IN-0002", "")], [("IN-0010", "YES")],
                      [("IN-0010", ""), ("IN-0002", "NO")], [("IN-0002", "NO")]):
            self.ferma("nel foglio il giudizio non c'è più", DEF, self.foglio(DEF, *righe, ("IN-0003", "YES")))

    # valore cambiato
    def test_valore_cambiato(self):
        self.applica(DEF, self.foglio(DEF, ("IN-0001", "NO")))
        nuovo = self.foglio(DEF, ("IN-0001", "YES", LINK), ("IN-0002", "YES"))
        self.ferma("nel database no, nel foglio yes: serve --update", DEF, nuovo)
        with open(self.base, "w", encoding="utf-8") as f:
            f.write(self.leggi(self.db))
        self.applica(DEF, nuovo, "--update")
        e = self.schede()["IN-0001"]
        self.assertEqual(e["sources"]["infonodes"][DEF], "yes")
        self.assertEqual([(h["old"], h["new"]) for h in e["history"]], [(None, "no"), ("no", None), (None, "yes")])
        self.assertEqual([v["status"] for v in e["validation"]],
                         ["infonodes_field_set", "infonodes_field_removed", "infonodes_field_set"])
        self.controlli()

    def test_secondo_giro_vuoto(self):
        foglio = self.foglio(INV, ("IV-0010", "Bank"), ("IV-0002", "Company"))
        self.applica(INV, foglio)
        prima = self.leggi(self.db)
        _, out = self.dry_run(INV, foglio)
        self.assertIn("valori da scrivere: {}", out)
        self.assertIn("Niente da scrivere.", self.applica(INV, foglio))
        self.assertEqual(prima, self.leggi(self.db))

    # rapporto
    def test_md5_assente_o_sbagliato(self):
        foglio, prima = self.foglio(DEF, ("IN-0001", "YES")), self.leggi(self.db)
        for opzioni in ((), ("--rapporto-md5", "0" * 32)):
            code, out = self.lancia(DEF, foglio, "--apply", *opzioni)
            self.assertEqual(code, 1, out)
            self.assertIn("--rapporto-md5 non corrisponde", out)
            self.assertEqual(prima, self.leggi(self.db))

    def test_md5_cambia_con_i_testi_pubblici(self):
        base, _ = self.dry_run(DEF, self.foglio(DEF, ("IN-0001", "YES", LINK)))
        letto = self.leggi(self.rapporto)
        for testo in ("Card IN-0001", "value in the sheet: 'YES'", CRITERIO, LINK, "Test reviewer", "aziende.csv#IN-0001"):
            self.assertIn(testo, letto)
        altri = [self.dry_run(DEF, self.foglio(DEF, ("IN-0001", ".YES", LINK)))[0],
                 self.dry_run(DEF, self.foglio(DEF, ("IN-0001", "YES", LINK + "2")))[0]]
        foglio = self.foglio(DEF, ("IN-0001", "YES", LINK))
        altri += [self.dry_run(DEF, foglio, autore="Other")[0], self.dry_run(DEF, foglio, criterio="Other.")[0]]
        self.assertEqual(len({base, *altri}), 5)
        # --apply non riscrive il rapporto letto, nemmeno quando si ferma
        with open(self.rapporto, "w", encoding="utf-8") as f:
            f.write(letto)
        code, _ = self.lancia(DEF, foglio, "--rapporto", self.rapporto, "--apply", "--rapporto-md5", base, autore="Other")
        self.assertEqual(code, 1)
        self.assertEqual(letto, self.leggi(self.rapporto))

    def test_link_che_non_e_un_url(self):
        righe = [("IV-0001", "Bank", "a note"), ("IV-0002", "Bank", LINK + " ??"), ("IV-0003", "Bank", "http://[x")]
        foglio = self.foglio(INV, *righe)
        _, out = self.dry_run(INV, foglio)
        self.assertIn("link non scritti perché non sono URL: 3", out)
        self.assertEqual(self.leggi(self.rapporto).count("NON SCRITTO"), 3)
        self.applica(INV, foglio)
        for i, *_ in righe:
            self.assertNotIn("evidence_url", self.schede()[i]["history"][0])

    # argomenti
    def test_argomenti_rifiutati(self):
        foglio, prima = self.foglio(DEF, ("IN-0001", "YES")), self.leggi(self.db)
        fuori = self.foglio(DEF, ("IN-0001", "YES"), cartella=self.tmp.name)
        for atteso, campo, percorso, k in (
                ("--author non può essere vuoto", DEF, foglio, {"autore": " "}),
                ("serve --criterio", DEF, foglio, {"criterio": " "}),
                ("è il foglio giusto per investor_category?", INV, foglio, {}),
                ("classificazioni/AAAA-MM-GG/", DEF, fuori, {})):
            code, out = self.lancia(campo, percorso, **k)
            self.assertNotEqual(code, 0, out)
            self.assertIn(atteso, out)
        self.assertEqual(prima, self.leggi(self.db))


if __name__ == "__main__":
    unittest.main()
