#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/import_classifications.py (2026-12-20, issue #290 e #291).

Lavora solo su un database e su CSV finti in una cartella temporanea: non legge né scrive docs/data/ e non contiene
righe dei fogli veri. Casi:
  - ogni etichetta dei due fogli scrive il valore previsto, una voce di history e una infonodes_field_set; le altre
    schede non cambiano; il risultato passa validate.py e check_b3_branch.py; i valori sono quelli di validate.py;
  - «Public Body» nella colonna del giudizio diventa public_body; la colonna public_kind da sola non scrive niente;
  - «Public Fund» e «Government Agency» (categorie di Davide, #292, 2026-12-21) nel foglio e in enti-pubblici.csv
    diventano public_fund e government_agency, con la loro descrizione; un altro tipo in enti-pubblici.csv ferma;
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
  - --integrazioni (enti pubblici decisi dalla redazione) ed --esclusi (righe del foglio non importate): testi, riga e
    link propri, secondo giro vuoto, file dimenticato al giro dopo, scheda sia nel foglio sia nelle integrazioni, valore
    non ammesso, scheda ritirata, assente o senza ruolo, escluso senza giudizio nel foglio, già nel database o con un
    giudizio da altrove, ID ripetuti, reason vuoto, file altrove, presente ma
    non indicato, virgola senza virgolette; l'md5 del rapporto cambia con i due file; senza le due
    opzioni il rapporto è quello di prima, riga per riga;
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
EXTRA = {"--integrazioni": ("enti-pubblici.csv", ["id", "name", "type", "source", "reason"]),
         "--esclusi": ("esclusi.csv", ["id", "name", "reason"])}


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

    def extra(self, opzione, *righe, cartella=None):
        """Scrive il file di --integrazioni o --esclusi e dà l'opzione con il percorso. Le righe sono senza name."""
        nome, colonne = EXTRA[opzione]
        percorso = os.path.join(cartella or self.cartella, nome)
        with open(percorso, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(colonne)
            w.writerows([r[0], "Card %s" % r[0], *r[1:]] for r in righe)
        return [opzione, percorso]

    def via(self, opzione):
        os.remove(os.path.join(self.cartella, EXTRA[opzione][0]))

    def ente(self, *ids, tipo="Public Body"):
        return self.extra("--integrazioni", *[(i, tipo, LINK, "National ministry.") for i in ids])

    def escluso(self, *ids):
        return self.extra("--esclusi", *[(i, "To be checked.") for i in ids])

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

    def test_investitori_categorie_di_davide(self):
        # le due categorie nuove del 2026-12-21 (#292) nel foglio; Public Body, in uscita, resta ammesso
        casi = [("IV-0001", "Public Fund", "public_fund"), ("IV-0002", "Government Agency", "government_agency"),
                ("IV-0003", "Public Body", "public_body")]
        self.applica(INV, self.foglio(INV, *[(i, v, LINK) for i, v, _ in casi]))
        dopo = self.schede()
        for i, cella, valore in casi:
            self.assertEqual(dopo[i]["sources"]["infonodes"], {INV: valore})
            self.assertIn("'%s'" % cella, dopo[i]["history"][0]["description"])
        self.controlli()

    def test_integrazioni_categorie_di_davide(self):
        foglio = self.foglio(INV, ("IV-0003", "Bank", LINK))
        opzioni = self.extra("--integrazioni", ("IV-0001", "Public Fund", LINK + "/1", "Sovereign wealth fund."),
                             ("IV-0002", "Government Agency", LINK + "/2", "Defence ministry."),
                             ("IV-0004", "Public Body", LINK + "/4", "Public university."))
        _, out = self.dry_run(INV, foglio, *opzioni)
        self.assertIn("schede dal foglio 1, dalle integrazioni 3; righe escluse 0", out)
        self.applica(INV, foglio, *opzioni)
        dopo = self.schede()
        for i, valore, testo, motivo in (("IV-0001", "public_fund", "a public fund", "Sovereign wealth fund."),
                                         ("IV-0002", "government_agency", "a government agency", "Defence ministry."),
                                         ("IV-0004", "public_body", "a public body", "Public university.")):
            self.assertEqual(dopo[i]["sources"]["infonodes"], {INV: valore})
            self.assertEqual(dopo[i]["history"][0]["description"], "Manual classification as %s, editorial decision "
                             "under the rule of issue #292; not taken from the sheet of issue #290. Reason: %s" % (testo, motivo))
        self.controlli()

    def test_integrazioni_tipo_sconosciuto(self):
        # un tipo che non è una delle tre etichette ferma l'import, anche se è il valore del database
        foglio = self.foglio(INV, ("IV-0002", "Bank"))
        for valore in ("Sovereign Fund", "public_fund", "Government agency", "Investment Fund"):
            self.ferma("valore non ammesso %r" % valore, INV, foglio, *self.ente("IV-0001", tipo=valore))
        self.via("--integrazioni")
        self.ferma("valore non previsto: 'Public fund'", INV, self.foglio(INV, ("IV-0001", "Public fund")))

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

    # --integrazioni ed --esclusi: IV-0002 è la riga buona del foglio
    def test_integrazioni_ed_esclusi(self):
        foglio = self.foglio(INV, ("IV-0002", "Bank", LINK), ("IV-0001", ""), ("IV-0003", "Investment Fund"))
        opzioni = self.extra("--integrazioni", ("IV-0001", "Public Body", LINK + "/1", "National ministry."),
                             ("IV-0004", "Public Body", "a note", "Public university.")) + self.escluso("IV-0003")
        _, out = self.dry_run(INV, foglio, *opzioni)
        self.assertIn("schede dal foglio 1, dalle integrazioni 2; righe escluse 1", out)
        letto = self.leggi(self.rapporto)
        self.assertIn("IV-0003\tescluso\tCard IV-0003, nel foglio 'Investment Fund': To be checked.", letto)
        self.assertIn("NON SCRITTO, riga IV-0004, non è un URL: 'a note'", letto)
        self.applica(INV, foglio, *opzioni)
        dopo = self.schede()
        self.assertEqual({i: e["sources"]["infonodes"][INV] for i, e in dopo.items() if (e["sources"]["infonodes"] or {}).get(INV)},
                         {"IV-0001": "public_body", "IV-0002": "bank", "IV-0004": "public_body"})
        self.assertEqual(dopo["IV-0003"], next(e for e in FAKE_DB["entities"] if e["id"] == "IV-0003"))
        for i, motivo, link in (("IV-0001", "National ministry.", LINK + "/1"), ("IV-0004", "Public university.", None)):
            h, v = dopo[i]["history"][0], dopo[i]["validation"][0]
            self.assertEqual(h["description"], "Manual classification as a public body, editorial decision under the rule of "
                             "issue #292; not taken from the sheet of issue #290. Reason: " + motivo)
            self.assertIn("(issue #292)", v["description"])
            for x in (h, v):
                self.assertEqual((x["source_ref"], x.get("evidence_url")),
                                 ("classificazioni/2026-01-02/enti-pubblici.csv#" + i, link))
        h, v = dopo["IV-0002"]["history"][0], dopo["IV-0002"]["validation"][0]   # la riga del foglio resta com'era
        self.assertEqual(h["description"], "Manual classification, issue #290; value in the sheet: 'Bank'. " + CRITERIO)
        self.assertEqual(h["source_ref"], "classificazioni/2026-01-02/investitori.csv#IV-0002")
        self.assertIn("(issue #290)", v["description"])
        self.controlli()
        prima = self.leggi(self.db)
        self.assertIn("Niente da scrivere.", self.applica(INV, foglio, *opzioni))
        self.assertEqual(prima, self.leggi(self.db))
        # al giro dopo manca il file delle integrazioni, o una sua riga
        self.ente("IV-0001")
        self.ferma("nel foglio il giudizio non c'è più", INV, foglio, *opzioni)
        self.via("--integrazioni")
        _, out = self.dry_run(INV, foglio, *opzioni[2:])
        self.assertEqual(len(re.findall(r"FERMA IV-000[14]: .*nel foglio il giudizio non c'è più", out)), 2)

    def test_foglio_e_integrazioni(self):
        for riga in (("IV-0001", "Bank"), ("IV-0001", "Public Body"), ("IV-0010", "Bank")):   # IV-0010 ritirata -> IV-0001
            self.ferma("giudizio sia nel foglio (%s=" % riga[0], INV, self.foglio(INV, riga, ("IV-0002", "Bank")),
                       *self.ente("IV-0001"))

    def test_integrazioni_ferme(self):
        foglio = self.foglio(INV, ("IV-0002", "Bank"))
        for valore in ("Bank", "public_body", ""):
            self.ferma("valore non ammesso %r" % valore, INV, foglio, *self.ente("IV-0001", tipo=valore))
        for i, atteso in (("IV-9999", "scheda assente"), ("IV-0012", "scheda assente"),
                          ("IV-0010", "scheda ritirata, va indicata la canonica IV-0001"),
                          ("IN-0001", "IN-0001 non è una scheda IV- o IN- con ruolo investor")):
            self.ferma("integrazioni: " + atteso, INV, foglio, *self.ente(i))

    def test_integrazione_diversa_dal_database(self):
        self.metti("IV-0001", {INV: "bank"})
        foglio = self.foglio(INV, ("IV-0002", "Bank"))
        self.ferma("serve --update", INV, foglio, *self.ente("IV-0001"))
        self.applica(INV, foglio, "--update", *self.ente("IV-0001"))
        self.assertEqual(self.schede()["IV-0001"]["sources"]["infonodes"], {INV: "public_body"})

    def test_esclusi_fermi(self):
        senza = "escluso, ma nel foglio non c'è un giudizio"
        foglio = self.foglio(INV, ("IV-0001", "Bank"), ("IV-0002", "Bank"), ("IV-0003", ""), ("IV-0010", "Bank"))
        for i in ("IV-0003", "IV-0004"):   # cella vuota, riga assente
            self.ferma(senza, INV, foglio, *self.escluso(i))
        self.ferma("escluso, ma IV-0001 riceve un giudizio da un'altra riga", INV, foglio, *self.escluso("IV-0010"))
        foglio = self.foglio(INV, ("IV-0010", "Bank"), ("IV-0002", "Bank"))
        self.ferma("escluso, ma IV-0001 riceve un giudizio", INV, foglio, *self.escluso("IV-0010"), *self.ente("IV-0001"))
        self.metti("IV-0001", {INV: "bank"})
        self.via("--integrazioni")
        self.ferma("escluso, ma nel database IV-0001 ha già bank", INV, foglio, *self.escluso("IV-0010"))

    def test_esclusi_defence_tech(self):
        foglio = self.foglio(DEF, ("IN-0001", "NO"), ("IN-0002", "YES"), ("IN-0003", "Maybe"))
        self.applica(DEF, foglio, *self.escluso("IN-0001", "IN-0003"))
        dopo = self.schede()
        self.assertEqual([dopo["IN-000%d" % n]["sources"]["infonodes"].get(DEF) for n in (1, 2, 3)], [None, "yes", None])

    def test_md5_cambia_con_i_file_nuovi(self):
        foglio = self.foglio(INV, ("IV-0002", "Bank"), ("IV-0003", "Bank"))
        md5 = [self.dry_run(INV, foglio)[0]]
        intestazione = self.leggi(self.rapporto).split("\n\n")[0].split("\n")
        self.assertEqual([x.split(":")[0] for x in intestazione], ["campo", "csv", "autore", "criterio"])
        for righe in ([], [("IV-0001", "Public Body", "", "A.")], [("IV-0001", "Public Body", "", "B.")]):
            md5.append(self.dry_run(INV, foglio, *self.extra("--integrazioni", *righe))[0])
        self.via("--integrazioni")
        for righe in ([], [("IV-0003", "A.")], [("IV-0003", "B.")]):
            md5.append(self.dry_run(INV, foglio, *self.extra("--esclusi", *righe))[0])
        self.assertEqual(len(set(md5)), 7)
        self.via("--esclusi")
        # una colonna che lo script non usa cambia lo stesso l'md5: il file letto è quello
        for opzione in EXTRA:
            righe = {"--integrazioni": ("IV-0001", "Public Body", "", "A."), "--esclusi": ("IV-0003", "A.")}[opzione]
            opzioni = self.extra(opzione, righe)
            prima = self.dry_run(INV, foglio, *opzioni)[0]
            with open(opzioni[1], "a", encoding="utf-8") as f:
                f.write("\n")
            self.assertNotEqual(prima, self.dry_run(INV, foglio, *opzioni)[0])
            self.via(opzione)

    def test_file_presente_ma_non_indicato(self):
        foglio, prima = self.foglio(INV, ("IV-0002", "Bank"), ("IV-0003", "Bank")), self.leggi(self.db)
        for opzione, scrivi in (("--integrazioni", self.ente), ("--esclusi", self.escluso)):
            scrivi("IV-0003")
            code, out = self.lancia(INV, foglio)
            self.assertEqual(code, 1, out)
            self.assertIn("c'è %s, ma manca %s" % (EXTRA[opzione][0], opzione), out)
            self.via(opzione)
        self.assertEqual(prima, self.leggi(self.db))

    def test_virgola_senza_virgolette(self):
        foglio, prima = self.foglio(INV, ("IV-0002", "Bank")), self.leggi(self.db)
        for coda in (",Ministry, established by law.\n", "\n"):      # un campo in più, un campo in meno
            opzioni = self.extra("--integrazioni")
            with open(opzioni[1], "a", encoding="utf-8") as f:
                f.write("IV-0001,Card IV-0001,Public Body," + LINK + coda)
            code, out = self.lancia(INV, foglio, *opzioni)
            self.assertEqual(code, 1, out)
            self.assertIn("numero di campi è sbagliato (virgola senza virgolette?) per: IV-0001", out)
        self.assertEqual(prima, self.leggi(self.db))

    def test_file_nuovi_rifiutati(self):
        foglio, prima = self.foglio(INV, ("IV-0002", "Bank")), self.leggi(self.db)
        ente, escluso = ("IV-0001", "Public Body", LINK, "Ministry."), ("IV-0002", "To be checked.")
        for atteso, righe in (("ID ripetuti: IV-0001", [ente, ente]), ("manca reason per: IV-0001", [(*ente[:3], " ")])):
            code, out = self.lancia(INV, foglio, *self.extra("--integrazioni", *righe))
            self.assertEqual(code, 1, out)
            self.assertIn(atteso, out)
        for atteso, righe in (("ID ripetuti: IV-0002", [escluso, escluso]), ("manca reason per: IV-0002", [("IV-0002", "")])):
            code, out = self.lancia(INV, foglio, *self.extra("--esclusi", *righe))
            self.assertEqual(code, 1, out)
            self.assertIn(atteso, out)
        for opzione, riga in (("--integrazioni", ente), ("--esclusi", escluso)):
            code, out = self.lancia(INV, foglio, *self.extra(opzione, riga, cartella=self.tmp.name))
            self.assertEqual(code, 1, out)
            self.assertIn("nella stessa cartella del CSV", out)
            code, out = self.lancia(INV, foglio, opzione, foglio)
            self.assertEqual(code, 1, out)
            self.assertIn("mancano le colonne ['reason']", out)
        code, out = self.lancia(DEF, self.foglio(DEF, ("IN-0001", "YES")), *self.extra("--integrazioni", ente))
        self.assertEqual(code, 2, out)
        self.assertIn("--integrazioni vale solo per investor_category", out)
        self.assertEqual(prima, self.leggi(self.db))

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
