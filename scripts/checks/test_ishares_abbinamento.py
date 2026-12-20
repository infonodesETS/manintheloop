#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, dell'abbinamento delle righe iShares alle schede (2026-12-12) e dei nomi
EDF con «e.V.» ed «eG».

Perché: `import_ishares_aerospace.py` abbinava le righe del CSV alle schede solo per nome normalizzato
(`parse_ishares.normalize_name`, che toglie «S.A.» ma non «SA»). Rinominare una scheda («Exosens SA» → «Exosens», o
un nome tronco a 34 caratteri dall'export iShares scritto per intero) faceva nascere un doppione al prossimo import.
Ora l'abbinamento passa da `parse_ishares.MatchIndex`: alias manuali, ticker e borsa già nei blocchi
`sources.ishares` di una scheda attiva, nome normalizzato come prima (una ritirata porta alla sua canonica), chiave
di abbinamento (`match_key`: «SA», accenti e punteggiatura ignorati) di una sola scheda attiva.

Gli script hanno percorsi fissi: la prova copia `parse_ishares.py`, `import_ishares_aerospace.py` e
`build_edf_entities.py` in una radice finta in una cartella temporanea, con CSV, grezzi, database e crosswalk finti,
e li lancia da lì. Non legge né scrive docs/data/, rawdata/ né scripts/data/ del repo.

Casi iShares:
- match_key: «ORANGE SA», «Orange S.A.», «Orange S A», «Orange, S.A.», «Orangé» e «Orange» danno la stessa chiave;
  «PUBLICIS GROUPE SA» e «Publicis» pure; «SAAB» e «CAP SA» restano «SAAB» e «CAP»; un nome fatto solo di forme
  non diventa vuoto;
- scheda rinominata che ha già il fondo (DFND, ticker EXENS): SKIP, nessuna scheda nuova;
- scheda rinominata con il blocco di un altro fondo (IXP, ticker ORA a Parigi): la riga DFND la aggiorna;
- scheda con nome tronco scritto per intero (ticker uguale): aggiornata, nessuna scheda nuova;
- stessa borsa scritta in due modi («New York Stock Exchange Inc.» del file DFND, «NYSE» dei file US): abbinata;
- stesso ticker su un'altra borsa (AIR di AAR a New York, AIR di Airbus a Parigi): nessun abbinamento per ticker;
- scheda senza blocco iShares con lo stesso nome a meno di «SA» («Gamma» e «GAMMA SA»): aggiornata;
- nome che porta a una scheda ritirata: aggiornata la canonica attiva, la ritirata resta identica;
- società nuova: scheda nuova con il nome di sempre («Newco SA»: display_name non cambia);
- seconda corsa: database identico; --dry-run non scrive;
- due schede attive con la stessa chiave e nessun ticker che decida: riga REFUSED, exit 1, nulla scritto;
- (revisione di Fuser) ticker e borsa su due schede attive: nome che non decide → REFUSED, exit 1, nulla scritto;
  nome che decide → abbinata quella; ticker presente solo su una scheda ritirata: non conta; ticker su una scheda e
  nome esatto su un'altra scheda attiva → REFUSED, exit 1, nulla scritto;
- NOTE per ogni abbinamento con la chiave senza forme legali e per un abbinamento per ticker con un nome che non è
  prefisso di quello della scheda né viceversa (ticker forse riassegnato).

Casi EDF (build_edf_entities.py):
- PIC nuovo «FOO FORSCHUNG EV» e scheda «Foo Forschung» (rinominata senza «EV»): il PIC va alla scheda, nessuna
  scheda nuova;
- PIC nuovo «BAR INSTITUT E.V.» senza scheda: scheda nuova «Bar Institut»; «BAZ WERKE EG» → «Baz Werke».

Sul codice di origin/main prima della correzione falliscono i casi match_key, rinomina, tronco, NYSE, «Gamma»,
ritirata, REFUSED, ticker contro nome ed EDF.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_ishares_abbinamento.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(ROOT, "scripts")
OLD = "2026-01-01"
DFND = "iShares Global Aerospace & Defence UCITS ETF"
PARIS = "Nyse Euronext - Euronext Paris"


def load_parse_ishares():
    spec = importlib.util.spec_from_file_location("parse_ishares_prova", os.path.join(SCRIPTS, "parse_ishares.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def csv_row(ticker, name, weight, location, exchange, currency):
    return ('"%s","%s","EQUITY","Industriali","Equity","1.00","%s","1.00","1.00","1.00","%s","%s","%s"'
            % (ticker, name, weight, location, exchange, currency))


CSV_HEADER = ("Ticker,Name,Type,Sector,Asset Class,Market Value,Weight (%),Notional Value,Quantity,Price,"
              "Location,Exchange,Currency")
CSV_ROWS = [
    csv_row("EXENS", "EXOSENS SA", "1.10", "France", PARIS, "EUR"),
    csv_row("ORA", "ORANGE SA", "1.20", "France", PARIS, "EUR"),
    csv_row("CTSH", "COGNIZANT TECHNOLOGY SOLUTIONS COR", "1.30", "United States", "NASDAQ", "USD"),
    csv_row("XYZ", "XYZ SYSTEMS INC", "1.40", "United States", "New York Stock Exchange Inc.", "USD"),
    csv_row("AIR", "AIRBUS GROUP", "1.50", "France", PARIS, "EUR"),
    csv_row("GAM", "GAMMA SA", "1.60", "Spain", "Bolsa De Madrid", "EUR"),
    csv_row("RET", "RETIRO CORP", "1.70", "United States", "NASDAQ", "USD"),
    csv_row("NEW", "NEWCO SA", "1.80", "France", PARIS, "EUR"),
]


def ish(etf_ticker, ticker, exchange, etf_name="other ETF"):
    return {"extracted_at": OLD, "etf_name": etf_name if etf_ticker != "DFND" else DFND, "etf_ticker": etf_ticker,
            "gics_code": "0", "stock_ticker": ticker, "stock_sector": "x", "weight_pct": 1.0, "location": "x",
            "exchange": exchange, "currency": "EUR", "source_file": "x.csv"}


def card(eid, name, ishares=None, retired_to=None, edf=None):
    c = {"id": eid, "type": "company", "roles": ["manufacturer"], "name": name, "sector": None, "wikidata_id": None,
         "sources": {"ishares": ishares, "crunchbase": None, "infonodes": None, "wikidata": None, "edf": edf,
                     "edf_project": None},
         "history": [{"date": OLD, "source": "manual", "author": "test", "field": "*", "old": None, "new": None,
                      "description": "Test card."}],
         "validation": [], "tags": []}
    if retired_to:
        c["history"].append({"date": OLD, "action": "entity_retired", "canonical": retired_to,
                             "note": "Duplicate (test)."})
    return c


FAKE_DB = {"_schema": "3.0", "_updated": OLD, "entities": [
    card("IN-0001", "Exosens", [ish("DFND", "EXENS", PARIS)]),                       # renamed, has DFND
    card("IN-0002", "Orange", [ish("IXP", "ORA", PARIS)]),                           # renamed, other ETF
    card("IN-0003", "Cognizant Technology Solutions Corporation", [ish("IXN", "CTSH", "NASDAQ")]),  # truncated name written in full
    card("IN-0004", "Xyz", [ish("IXN", "XYZ", "NYSE")]),                             # NYSE spelled the US way
    card("IN-0005", "AAR", [ish("DFND", "AIR", "New York Stock Exchange Inc.")]),    # same ticker, other exchange
    card("IN-0006", "Gamma"),                                                        # no iShares block
    card("IN-0007", "Retiro Corp", retired_to="IN-0008"),                            # retired, name matches
    card("IN-0008", "Retiro Holdings Canonical"),
], "relationships": []}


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


class MatchKey(unittest.TestCase):
    def test_forme(self):
        p = load_parse_ishares()
        self.assertTrue(hasattr(p, "match_key"), "parse_ishares.match_key manca")
        keys = {p.match_key(n) for n in ("ORANGE SA", "Orange S.A.", "Orange S A", "Orange, S.A.", "Orangé",
                                          "Orange")}
        self.assertEqual(keys, {"ORANGE"})
        self.assertEqual(p.match_key("PUBLICIS GROUPE SA"), p.match_key("Publicis"))
        self.assertEqual(p.match_key("SAAB"), "SAAB")
        self.assertEqual(p.match_key("CAP SA"), "CAP")
        self.assertEqual(p.match_key("SA"), "SA")
        # normalize_name and display_name are unchanged (build_database.py output must not change)
        self.assertEqual(p.normalize_name("ORANGE SA"), "ORANGE SA")
        self.assertEqual(p.display_name("NEWCO SA"), "Newco SA")


class IsharesImport(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in ("scripts", "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        for f in ("parse_ishares.py", "import_ishares_aerospace.py"):
            shutil.copy(os.path.join(SCRIPTS, f), os.path.join(r, "scripts", f))
        self.script = os.path.join(r, "scripts", "import_ishares_aerospace.py")
        self.csv = os.path.join(r, "rawdata", "ishare_aerospace_defense_GICS201010_en.csv")
        with open(self.csv, "w", encoding="utf-8") as f:
            f.write("\n".join([CSV_HEADER] + CSV_ROWS) + "\n")
        self.db = os.path.join(r, "docs", "data", "database.json")
        scrivi(self.db, FAKE_DB)

    def tearDown(self):
        self.tmp.cleanup()

    def run_import(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", "-I", self.script, *args], capture_output=True, text=True,
                           timeout=60)
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p

    def dfnd(self, e):
        return [b for b in (e["sources"].get("ishares") or []) if b["etf_ticker"] == "DFND"]

    def test_abbinamenti(self):
        out = self.run_import().stdout
        db = leggi(self.db)
        ids = [e["id"] for e in db["entities"]]
        # only Airbus (no card) and Newco are new
        nuove = [e for e in db["entities"] if e["id"] not in {c["id"] for c in FAKE_DB["entities"]}]
        self.assertEqual(sorted(e["name"] for e in nuove), ["Airbus", "Newco SA"], out)
        self.assertEqual(len(ids), len(set(ids)))
        # renamed card with DFND already: untouched
        self.assertEqual(ent(db, "IN-0001"), ent(FAKE_DB, "IN-0001"))
        # renamed card with another ETF, truncated name written in full, NYSE alias, no-iShares card: one DFND block
        for eid, ticker in (("IN-0002", "ORA"), ("IN-0003", "CTSH"), ("IN-0004", "XYZ"), ("IN-0006", "GAM")):
            self.assertEqual([b["stock_ticker"] for b in self.dfnd(ent(db, eid))], [ticker], eid + "\n" + out)
        # AIR in Paris is not AAR's AIR in New York
        self.assertEqual(ent(db, "IN-0005"), ent(FAKE_DB, "IN-0005"))
        # retired card untouched, its canonical updated
        self.assertEqual(ent(db, "IN-0007"), ent(FAKE_DB, "IN-0007"))
        self.assertEqual([b["stock_ticker"] for b in self.dfnd(ent(db, "IN-0008"))], ["RET"], out)

    def test_seconda_corsa_e_dry_run(self):
        before = md5(self.db)
        self.run_import("--dry-run")
        self.assertEqual(before, md5(self.db))
        self.run_import()
        first = md5(self.db)
        self.run_import()
        self.assertEqual(first, md5(self.db))

    def test_ambiguo_rifiutato(self):
        db = copy.deepcopy(FAKE_DB)
        # same match_key as IN-0006 "Gamma"; the row "GAMMA SA" has no ticker on a card and no exact name
        db["entities"].append(card("IN-0009", "Gamma S.A."))
        scrivi(self.db, db)
        before = md5(self.db)
        p = self.run_import(code=1)
        self.assertIn("REFUSED", p.stdout)
        self.assertIn("GAMMA SA", p.stdout)
        self.assertEqual(before, md5(self.db))

    def scenario(self, cards, rows):
        """Database with FAKE_DB plus cards, CSV with only rows."""
        db = copy.deepcopy(FAKE_DB)
        db["entities"].extend(cards)
        scrivi(self.db, db)
        with open(self.csv, "w", encoding="utf-8") as f:
            f.write("\n".join([CSV_HEADER] + rows) + "\n")
        return md5(self.db)

    def test_ticker_su_due_schede_nome_non_decide(self):
        hk = "Hong Kong Exchanges And Clearing Ltd"
        before = self.scenario([card("IN-0021", "Alpha Mining", [ish("PICK", "88", hk)]),
                                card("IN-0022", "Beta Metals", [ish("PICK", "88", hk)])],
                               [csv_row("88", "GAMMA RESOURCES LTD", "1.00", "China", hk, "HKD")])
        p = self.run_import(code=1)
        self.assertIn("REFUSED", p.stdout)
        self.assertEqual(before, md5(self.db))

    def test_ticker_su_due_schede_nome_decide(self):
        hk = "Hong Kong Exchanges And Clearing Ltd"
        self.scenario([card("IN-0021", "Alpha Mining", [ish("PICK", "88", hk)]),
                       card("IN-0022", "Beta Metals", [ish("PICK", "88", hk)])],
                      [csv_row("88", "BETA METALS LTD", "1.00", "China", hk, "HKD")])
        p = self.run_import()
        db = leggi(self.db)
        self.assertEqual([b["stock_ticker"] for b in self.dfnd(ent(db, "IN-0022"))], ["88"], p.stdout)
        self.assertEqual(ent(db, "IN-0021")["sources"]["ishares"], [ish("PICK", "88", hk)])
        self.assertEqual(len(db["entities"]), len(FAKE_DB["entities"]) + 2)

    def test_ticker_solo_su_ritirata(self):
        # the retired card's ticker does not count: the row goes by name; a renamed canonical is not found
        # through the retired card's block, so a new card is created (no write on the retired card)
        self.scenario([card("IN-0021", "Old Delta", [ish("PICK", "DLT", "NASDAQ")], retired_to="IN-0022"),
                       card("IN-0022", "Delta Canonical")],
                      [csv_row("DLT", "EPSILON CORP", "1.00", "United States", "NASDAQ", "USD")])
        p = self.run_import()
        db = leggi(self.db)
        self.assertEqual(ent(db, "IN-0021"), card("IN-0021", "Old Delta", [ish("PICK", "DLT", "NASDAQ")],
                                                  retired_to="IN-0022"))
        self.assertEqual(ent(db, "IN-0022"), card("IN-0022", "Delta Canonical"), p.stdout)
        self.assertEqual([e["name"] for e in db["entities"][len(FAKE_DB["entities"]) + 2:]], ["Epsilon"])

    def test_ticker_contro_nome_esatto(self):
        hk = "Hong Kong Exchanges And Clearing Ltd"
        before = self.scenario([card("IN-0021", "Old Co", [ish("PICK", "77", hk)]),
                                card("IN-0022", "New Dragon Mining")],
                               [csv_row("77", "NEW DRAGON MINING LTD", "1.00", "China", hk, "HKD")])
        p = self.run_import(code=1)
        self.assertIn("REFUSED", p.stdout)
        self.assertIn("IN-0022", p.stdout)
        self.assertEqual(before, md5(self.db))

    def test_note(self):
        hk = "Hong Kong Exchanges And Clearing Ltd"
        self.scenario([card("IN-0021", "Old Co", [ish("PICK", "77", hk)]), card("IN-0022", "Zeta")],
                      [csv_row("77", "TOTALLY OTHER LTD", "1.00", "China", hk, "HKD"),
                       csv_row("ZET", "ZETA SA", "1.00", "France", PARIS, "EUR")])
        out = self.run_import("--dry-run").stdout
        self.assertRegex(out, r"NOTE 77 TOTALLY OTHER LTD: matched by ticker to IN-0021 .*name differs")
        self.assertRegex(out, r"NOTE ZET ZETA SA: matched by match_key to IN-0022 ")


EDF_RAW = {"calls": {"CALL-A": {"projects": [{"project_id": "P1", "participants": [
    {"pic": pic, "organization_name": name, "eu_contribution": 10.0, "role": "participant", "type": "REC",
     "activity_type": "Research Organisations", "sme": False, "country": "Germany", "country_code": "DE",
     "city": "Berlin", "postal_code": "10000", "street": "Str. 1", "web_link": "https://example.org/%s" % pic,
     "eu_url": "https://ec.europa.eu/org/%s" % pic}
    for pic, name in (("901", "FOO FORSCHUNG EV"), ("902", "BAR INSTITUT E.V."), ("903", "BAZ WERKE EG"))]}]}}}


class EdfNames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in ("scripts", "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        self.script = os.path.join(r, "scripts", "build_edf_entities.py")
        shutil.copy(os.path.join(SCRIPTS, "build_edf_entities.py"), self.script)
        scrivi(os.path.join(r, "rawdata", "edf_calls.json"), EDF_RAW)
        self.db = os.path.join(r, "docs", "data", "database.json")
        db = {"_schema": "3.0", "_updated": OLD, "relationships": [],
              "entities": [dict(card("IN-0001", "Foo Forschung"), type="institution")]}
        scrivi(self.db, db)
        scrivi(os.path.join(r, "docs", "data", "edf_orgs.json"), {"_generated_at": OLD, "orgs": {}})

    def tearDown(self):
        self.tmp.cleanup()

    def test_ev_eg(self):
        p = subprocess.run([sys.executable, "-B", "-I", self.script], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        db = leggi(self.db)
        names = sorted(e["name"] for e in db["entities"])
        self.assertEqual(names, ["Bar Institut", "Baz Werke", "Foo Forschung"], p.stdout)
        self.assertEqual(ent(db, "IN-0001")["sources"]["edf"]["pic"], "901")


if __name__ == "__main__":
    unittest.main(verbosity=2)
