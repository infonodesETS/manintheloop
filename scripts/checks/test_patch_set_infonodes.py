#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/patch_set_infonodes.py (2026-12-20).

Lavora solo su un database finto in una cartella temporanea: non legge né scrive docs/data/.
Campo country: con --apply scrive il valore, una voce di history (old null, source_ref) e una validation
infonodes_field_set, e le altre schede non cambiano; lo stesso Paese su più schede è ammesso. Casi rifiutati (exit 1,
file invariato): fonte che non è un URL http(s); Paese mai usato dalle schede attive, oppure usato solo da una scheda
ritirata; grafia corretta da patch_normalize_infonodes_country.py, anche se una scheda attiva la usa; campo già
pieno; scheda ritirata, inesistente o senza sources.infonodes; campo non ammesso; --apply senza --history-letta.
Le grafie rifiutate sono le stesse della tabella di patch_normalize_infonodes_country.py.
Dal 2026-12-23 i Paesi di COUNTRIES_ADDED sono ammessi anche se nessuna scheda li usa, e devono essere in
WD_TO_ISO di docs/web/countries.js. Dal 2026-12-23 country su una scheda con sources.infonodes null crea il blocco con il solo country.
Campo founded (2026-12-25): formati ammessi e rifiutati, fonte http(s), stesso anno su più schede, stessa regola di
validate.py.
Regressione: tax_id e website rifiutano ancora un valore che è già su un'altra scheda attiva.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_patch_set_infonodes.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import ast, hashlib, json, os, re, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATCH = os.path.join(ROOT, "scripts", "patch_set_infonodes.py")
NORMALIZE = os.path.join(ROOT, "scripts", "patch_normalize_infonodes_country.py")
URL = "https://example.org/contact"


def _card(eid, infonodes, edf=None, ritirata=False):
    return {"id": eid, "name": "Card %s" % eid, "type": "investor", "roles": ["investor"], "wikidata_id": None,
            "sector": None, "tags": [], "sources": {"edf": edf, "infonodes": infonodes},
            "history": [{"action": "entity_retired", "canonical": "IV-0001", "note": "Duplicate (test).",
                         "author": "test", "datestamp": "2026-04-01"}] if ritirata else [],
            "validation": []}


def _inf(country=None, tax_id=None, website=None):
    return {"country": country, "tax_id": tax_id, "website": website}


FAKE_DB = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
    _card("IV-0001", _inf()),
    _card("IV-0002", _inf("Sweden", "SE1", "https://www.example.com/")),
    _card("IV-0003", _inf(), edf={"country": "Poland"}),
    _card("IV-0004", _inf("USA")),
    _card("IV-0005", _inf("Atlantis"), ritirata=True),
    _card("IV-0006", None),
    {"id": "EDF-0001", "name": "Project", "type": "edf_project", "sources": {"edf_project": {}}, "history": [],
     "validation": []},
]}


class TestPatchSetInfonodes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        with open(self.db, "w", encoding="utf-8") as f:
            f.write(json.dumps(FAKE_DB, indent=2, ensure_ascii=False))

    def tearDown(self):
        self.tmp.cleanup()

    def md5(self):
        with open(self.db, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()

    def run_patch(self, eid, campo, valore, *opzioni, source=URL):
        p = subprocess.run([sys.executable, "-B", "-I", PATCH, eid, campo, valore, "--source", source,
                            "--why", "Test.", *opzioni, "--db", self.db],
                           capture_output=True, text=True, timeout=60, cwd=self.tmp.name)
        return p.returncode, p.stdout + p.stderr

    def applica(self, eid, campo, valore):
        code, out = self.run_patch(eid, campo, valore, "--history-letta", "--apply")
        self.assertEqual(code, 0, out)
        with open(self.db, encoding="utf-8") as f:
            return {e["id"]: e for e in json.load(f)["entities"]}

    def rifiuto(self, atteso, eid, campo, valore, source=URL, opzioni=("--history-letta", "--apply")):
        prima = self.md5()
        code, out = self.run_patch(eid, campo, valore, *opzioni, source=source)
        self.assertEqual(code, 1, out)
        self.assertIn(atteso, out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(prima, self.md5(), "file cambiato da un rifiuto")

    def test_country_dry_run_non_scrive(self):
        prima = self.md5()
        code, out = self.run_patch("IV-0001", "country", "Sweden")
        self.assertEqual(code, 0, out)
        self.assertIn("DRY-RUN: nessuna modifica scritta.", out)
        self.assertEqual(prima, self.md5())

    def test_country_apply(self):
        dopo = self.applica("IV-0001", "country", "Sweden")  # Sweden è già su IV-0002: ammesso
        e = dopo["IV-0001"]
        self.assertEqual(e["sources"]["infonodes"], _inf("Sweden"))
        self.assertEqual((len(e["history"]), len(e["validation"])), (1, 1))
        h, v = e["history"][0], e["validation"][0]
        self.assertEqual((h["field"], h["old"], h["new"], h["source_ref"]),
                         ("sources.infonodes.country", None, "Sweden", URL))
        self.assertEqual((v["status"], v["fields_set"], v["source_ref"]), ("infonodes_field_set", ["country"], URL))
        for x in FAKE_DB["entities"][1:]:
            self.assertEqual(dopo[x["id"]], x)

    def test_country_usato_solo_in_edf(self):
        self.assertEqual(self.applica("IV-0001", "country", "Poland")["IV-0001"]["sources"]["infonodes"]["country"],
                         "Poland")

    def test_country_fonte_non_url(self):
        self.rifiuto("deve essere un URL", "IV-0001", "country", "Sweden", source="registro svedese")

    def test_country_mai_usato(self):
        self.rifiuto("controllare la grafia", "IV-0001", "country", "sweden")
        self.rifiuto("controllare la grafia", "IV-0001", "country", "Atlantis")  # solo su una scheda ritirata

    def test_country_grafia_da_normalizzare(self):
        self.rifiuto("controllare la grafia", "IV-0001", "country", "USA")  # usata da IV-0004, attiva

    def test_country_stesse_grafie_di_normalize(self):
        with open(PATCH, encoding="utf-8") as f:
            varianti = ast.literal_eval(re.search(r"^COUNTRY_VARIANTS = (\{.*?\})", f.read(), re.M).group(1))
        with open(NORMALIZE, encoding="utf-8") as f:
            testo = f.read()
        tabella = next(ast.literal_eval(n.value) for n in ast.parse(testo).body if isinstance(n, ast.Assign)
                       and isinstance(n.value, ast.Dict) and "Czech Republic" in ast.dump(n.value))
        self.assertEqual(varianti, set(tabella))

    def test_altri_rifiuti(self):
        self.rifiuto("ha gia un valore", "IV-0002", "country", "Poland")
        self.rifiuto("scheda ritirata", "IV-0005", "country", "Sweden")
        self.rifiuto("non ha sources.infonodes", "IV-0006", "tax_id", "SE9")
        self.rifiuto("non ha sources.infonodes", "IV-0006", "website", "https://example.net/")
        self.rifiuto("non ha sources.infonodes", "EDF-0001", "country", "Sweden")  # chiave assente, non null
        self.rifiuto("non esiste", "IV-9999", "country", "Sweden")
        self.rifiuto("campo non ammesso", "IV-0001", "sector", "Sweden")
        self.rifiuto("--history-letta", "IV-0001", "country", "Sweden", opzioni=("--apply",))

    def test_country_su_infonodes_null(self):
        prima = self.md5()
        code, out = self.run_patch("IV-0006", "country", "Sweden")  # dry-run: niente scritto
        self.assertEqual(code, 0, out)
        self.assertEqual(prima, self.md5())
        dopo = self.applica("IV-0006", "country", "Sweden")
        e = dopo["IV-0006"]
        self.assertEqual(e["sources"]["infonodes"], {"country": "Sweden"})
        self.assertEqual((e["history"][0]["old"], e["history"][0]["new"]), (None, "Sweden"))
        self.assertEqual(e["validation"][0]["status"], "infonodes_field_set")
        for x in FAKE_DB["entities"][:5]:
            self.assertEqual(dopo[x["id"]], x)

    def test_country_aggiunti(self):
        dopo = self.applica("IV-0001", "country", "Cayman Islands")  # mai usato, ma in COUNTRIES_ADDED
        self.assertEqual(dopo["IV-0001"]["sources"]["infonodes"]["country"], "Cayman Islands")
        self.rifiuto("controllare la grafia", "IV-0003", "country", "Cayman islands")  # grafia diversa: rifiutata

    def test_country_aggiunti_nella_mappa(self):
        with open(PATCH, encoding="utf-8") as f:
            aggiunti = ast.literal_eval(re.search(r"^COUNTRIES_ADDED = (\{.*?\})", f.read(), re.M).group(1))
        with open(os.path.join(ROOT, "docs", "web", "countries.js"), encoding="utf-8") as f:
            iso = set(re.findall(r"'([^']+)':\s*\d+", f.read()))
        self.assertTrue(aggiunti and aggiunti <= iso, aggiunti - iso)

    def test_unicita_di_tax_id_e_website(self):
        self.rifiuto("IV-0002", "IV-0001", "tax_id", "SE1")
        self.rifiuto("IV-0002", "IV-0001", "website", "http://example.com")

    def test_founded(self):
        for v in ("1946", "1946-04", "1946-04-27", "unclear"):
            self.setUp()
            e = self.applica("IV-0001", "founded", v)["IV-0001"]
            self.assertEqual(e["sources"]["infonodes"], dict(_inf(), founded=v))
            self.assertEqual((e["history"][0]["field"], e["history"][0]["new"], e["validation"][0]["fields_set"]),
                             ("sources.infonodes.founded", v, ["founded"]))
            self.tearDown()
        self.setUp()
        self.applica("IV-0001", "founded", "1946")
        self.applica("IV-0002", "founded", "1946")  # lo stesso anno su due schede e ammesso
        self.rifiuto("ha gia un valore", "IV-0001", "founded", "1947")

    def test_founded_si_svuota(self):
        self.applica("IV-0001", "founded", "1946")
        clear = os.path.join(ROOT, "scripts", "patch_clear_infonodes.py")
        p = subprocess.run([sys.executable, "-B", "-I", clear, "IV-0001", "founded", "--why", "Test.", "--history-letta",
                            "--apply", "--db", self.db], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        with open(self.db, encoding="utf-8") as f:
            e = json.load(f)["entities"][0]
        self.assertIsNone(e["sources"]["infonodes"]["founded"])
        self.assertEqual((e["history"][-1]["old"], e["history"][-1]["new"]), ("1946", None))

    def test_founded_rifiuti(self):
        for v in ("46", "1946-13", "1990-02-30", "2999", "late 1800s", "1946 ca.", "0000"):
            self.rifiuto("founded deve essere", "IV-0001", "founded", v)
        self.rifiuto("deve essere un URL", "IV-0001", "founded", "1946", source="annual report")
        self.rifiuto("non ha sources.infonodes", "IV-0006", "founded", "1946")

    def test_founded_stessa_regola_di_validate(self):
        corpi = []
        for p in (PATCH, os.path.join(ROOT, "scripts", "validate.py")):
            with open(p, encoding="utf-8") as f:
                fn = next(n for n in ast.parse(f.read()).body if isinstance(n, ast.FunctionDef) and n.name == "founded_ok")
            spazio = {}
            fn.returns, fn.args.args[0].annotation = None, None
            exec(compile(ast.Module([fn], []), p, "exec"), {"re": re, "date": __import__("datetime").date}, spazio)
            corpi.append(spazio["founded_ok"])
        for v in ("1946", "1946-04", "1946-04-27", "unclear", "46", "1946-13", "1990-02-30", "2999", "", "Unclear", "0000", "1946-4"):
            self.assertEqual(corpi[0](v), corpi[1](v), v)


if __name__ == "__main__":
    unittest.main()
