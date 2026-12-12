#!/usr/bin/env python3
"""
Prova automatica, senza rete e senza git, di scripts/build_edf_entities.py (2026-12-10).

Lo script ha percorsi fissi (rawdata/edf_calls.json, docs/data/database.json, docs/data/edf_orgs.json,
scripts/data/edf_pic_exceptions.json relativi alla sua cartella): la prova lo copia in una radice finta in una
cartella temporanea, con grezzi, database e crosswalk finti, e lo lancia da lì. Non legge né scrive docs/data/,
rawdata/ né scripts/data/ del repo.

Casi:
- scheda abbinata il cui blocco sources.edf differisce solo per extracted_at: la scheda resta identica (nessuna voce
  history, extracted_at vecchio tenuto);
- scheda abbinata con un dato cambiato (total_eu_contribution): blocco riscritto con extracted_at di oggi, una voce
  history con il blocco di prima intero in "old" (principio 5 di UPDATE_PROTOCOL); scheda abbinata che non aveva
  blocco: "old" null;
- due PIC che portano alla stessa scheda (uno dal crosswalk, uno nuovo abbinato per nome esatto, come MB Pharma
  IN-0861 nella prova del 2026-12-10): un solo blocco, PIC primario quello già sulla scheda, importi e coordinatori
  sommati, progetti e call contati una volta, una sola voce history; tutti e due i PIC in edf_orgs.json con la scheda;
- coordinator_count con più PIC: progetti coordinati contati una volta (non sommati);
- PIC senza abbinamento: scheda nuova come prima; nome delle schede nuove con «Universidad» tenuto
  («Universidad De Oviedo», non «De Oviedo»), con gli spazi del nome grezzo normalizzati (U+200B, doppio spazio, U+00A0; 2026-12-11);
- seconda corsa sui file prodotti dalla prima: database e edf_orgs.json identici (nessuna voce history ripetuta);
- file delle eccezioni per PIC: «new_entity» (scheda nuova anche se il nome coincide), «assign» (PIC su una scheda
  esistente e attiva), con motivo e fonte della riga nella voce history; avviso se il PIC puntava a una scheda
  inesistente; match_method manual/confirmed in edf_orgs.json; seconda corsa identica; righe sbagliate
  (scheda ritirata, inesistente, ID non IN-/IV-, motivo o fonte mancante, PIC ripetuto, azione sconosciuta,
  contrasto con il crosswalk, file indicato e assente) fermano lo script con exit 1 senza scrivere nulla;
- --dry-run non scrive; il database prodotto passa scripts/validate.py.

Sullo script di origin/main prima della correzione falliscono i casi extracted_at, old, due PIC, nome, seconda corsa
ed eccezioni.

Uso (dalla radice del repo):  python3 -B -I scripts/checks/test_build_edf_entities.py
(exit 0 se tutto passa, 1 altrimenti)
"""
import copy, datetime, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD = os.path.join(ROOT, "scripts", "build_edf_entities.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")
OLD = "2026-01-01"


def part(pic, name, eur, role="participant", city="Praha", country="Czechia", cc="CZ", typ="PRC"):
    return {"pic": pic, "organization_name": name, "eu_contribution": eur, "role": role, "type": typ,
            "activity_type": "Private for profit organisation", "sme": False, "country": country,
            "country_code": cc, "city": city, "postal_code": "100 00", "street": "Street 1",
            "web_link": "https://example.org/%s" % pic, "eu_url": "https://ec.europa.eu/org/%s" % pic}


RAW = {"calls": {
    "CALL-A": {"projects": [
        {"project_id": "P1", "participants": [part("111", "ALPHA SPA", 100.0, "coordinator", "Roma", "Italy", "IT"),
                                              part("222", "BETA GMBH", 50.0, city="Berlin", country="Germany", cc="DE"),
                                              part("333", "GAMMA S.R.O.", 10.0, "coordinator")]},
        {"project_id": "P2", "participants": [part("333", "GAMMA S.R.O.", 20.0, "coordinator"),
                                              part("336", "GAMMA GROUP s.r.o.", 5.5, "coordinator")]},
    ]},
    "CALL-B": {"projects": [
        {"project_id": "P3", "participants": [part("336", "GAMMA GROUP s.r.o.", 7.25),
                                              part("444", "DELTA OY", 30.0, city="Espoo", country="Finland", cc="FI"),
                                              part("555", "EPSILON SPA", 15.0, city="Roma", country="Italy", cc="IT"),
                                              part("666", "SIA 'ZETA'", 25.0, city="Riga", country="Latvia", cc="LV"),
                                              part("777", "UNIVERSIDAD\u200b DE  OVIEDO\u00a0", 40.0, city="Oviedo",
                                                   country="Spain", cc="ES", typ="HES")]},
    ]},
}}


def block(pic, total, projects, calls, coord, city="Praha", country="Czechia", cc="CZ", extracted_at=OLD):
    return {"extracted_at": extracted_at, "pic": pic, "eu_url": "https://ec.europa.eu/org/%s" % pic,
            "activity_type": "Private for profit organisation", "type_code": "PRC", "sme": False,
            "country": country, "country_code": cc, "city": city, "web_link": "https://example.org/%s" % pic,
            "total_eu_contribution": total, "project_count": projects, "call_count": calls,
            "coordinator_count": coord, "source_file": "edf_calls.json"}


def card(eid, name, edf, retired_to=None):
    c = {"id": eid, "type": "company", "roles": ["manufacturer"], "name": name, "sector": None,
         "wikidata_id": None,
         "sources": {"edf": edf, "ishares": None, "crunchbase": None, "infonodes": None, "wikidata": None},
         "history": [{"date": OLD, "source": "edf", "author": "build_edf_entities.py", "field": "*",
                      "old": None, "new": None, "description": "Initial import (test)"}],
         "validation": [], "tags": []}
    if retired_to:
        c["history"].append({"date": OLD, "action": "entity_retired", "canonical": retired_to,
                             "note": "Duplicate (test)."})
    return c


FAKE_DB = {"_schema": "3.0", "_updated": OLD, "entities": [
    # stesso contenuto dei grezzi, cambia solo extracted_at
    card("IN-0001", "Alpha", block("111", 100.0, 1, 1, 1, "Roma", "Italy", "IT")),
    # total_eu_contribution vecchio
    card("IN-0002", "Beta", block("222", 40.0, 1, 1, 0, "Berlin", "Germany", "DE")),
    # blocco del PIC 333 (giusto per quel PIC); il PIC 336 vi arriva per nome esatto
    card("IN-0003", "Gamma S R O", block("333", 30.0, 2, 1, 1)),
    # senza blocco EDF: il PIC 555 vi arriva per nome esatto (salvo eccezione new_entity)
    card("IN-0005", "Epsilon", None),
    # destinazione di un'eccezione assign per il PIC 666
    card("IN-0006", "Zeta Robotics", None),
    # scheda ritirata
    card("IN-0007", "Eta", None, retired_to="IN-0006"),
], "relationships": []}


def crosswalk_rec(pic, name, db_id):
    return {"pic": pic, "organization_name": name, "db_id": db_id, "match_method": "manual",
            "match_confidence": "confirmed"}


FAKE_ORGS = {"_generated_at": OLD, "orgs": {
    "111": crosswalk_rec("111", "ALPHA SPA", "IN-0001"),
    "222": crosswalk_rec("222", "BETA GMBH", "IN-0002"),
    "333": crosswalk_rec("333", "GAMMA S.R.O.", "IN-0003"),
}}


def row(pic, action, db_id=None, reason="Test reason.", source="Test source."):
    r = {"pic": pic, "action": action, "reason": reason, "source": source}
    if db_id is not None:
        r["db_id"] = db_id
    return r


GOOD_EXC = [row("555", "new_entity"), row("666", "assign", "IN-0006")]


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


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in (os.path.join("scripts", "data"), "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        self.script = os.path.join(r, "scripts", "build_edf_entities.py")
        shutil.copy(BUILD, self.script)
        self.raw = os.path.join(r, "rawdata", "edf_calls.json")
        self.db = os.path.join(r, "docs", "data", "database.json")
        self.orgs = os.path.join(r, "docs", "data", "edf_orgs.json")
        self.exc = os.path.join(r, "scripts", "data", "edf_pic_exceptions.json")
        scrivi(self.raw, RAW)
        scrivi(self.db, FAKE_DB)
        scrivi(self.orgs, FAKE_ORGS)
        self.today = datetime.date.today().isoformat()

    def tearDown(self):
        self.tmp.cleanup()

    def run_build(self, *args, ok=True):
        p = subprocess.run([sys.executable, "-B", "-I", self.script, *args],
                           capture_output=True, text=True, timeout=60)
        if ok:
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p

    def md5s(self):
        return (md5(self.db), md5(self.orgs), md5(self.raw))


class TestBuild(Base):
    """Senza file delle eccezioni."""

    def test_dry_run_writes_nothing(self):
        before = self.md5s()
        self.run_build("--dry-run")
        self.assertEqual(before, self.md5s())

    def test_unchanged_block_leaves_card_identical(self):
        self.run_build()
        self.assertEqual(ent(leggi(self.db), "IN-0001"), ent(FAKE_DB, "IN-0001"))

    def test_changed_block_rewritten_with_old_in_history(self):
        self.run_build()
        e = ent(leggi(self.db), "IN-0002")
        self.assertEqual(e["sources"]["edf"],
                         block("222", 50.0, 1, 1, 0, "Berlin", "Germany", "DE", extracted_at=self.today))
        self.assertEqual(len(e["history"]), 2)
        h = e["history"][-1]
        self.assertEqual((h["field"], h["date"]), ("sources.edf", self.today))
        self.assertEqual(h["old"], ent(FAKE_DB, "IN-0002")["sources"]["edf"])
        self.assertIn("updated", h["description"])

    def test_block_added_old_null(self):
        self.run_build()
        e = ent(leggi(self.db), "IN-0005")
        self.assertEqual(e["sources"]["edf"]["pic"], "555")
        self.assertIsNone(e["history"][-1]["old"])
        self.assertIn("added", e["history"][-1]["description"])

    def test_two_pics_one_card(self):
        out = self.run_build().stdout
        db, orgs = leggi(self.db), leggi(self.orgs)["orgs"]
        e = ent(db, "IN-0003")
        # PIC 333: 10 + 20, P1 P2, CALL-A, coordinates P1 P2; PIC 336: 5.5 + 7.25, P2 P3, CALL-A CALL-B,
        # coordinates P2. Coordinated projects counted once: P1 P2 = 2 (a sum would give 3).
        self.assertEqual(e["sources"]["edf"], block("333", 42.75, 3, 2, 2, extracted_at=self.today))
        new_hist = e["history"][1:]
        self.assertEqual(len(new_hist), 1, new_hist)
        self.assertIn("333, 336", new_hist[0]["description"])
        self.assertEqual(new_hist[0]["old"], ent(FAKE_DB, "IN-0003")["sources"]["edf"])
        self.assertEqual(orgs["333"]["db_id"], "IN-0003")
        self.assertEqual(orgs["336"]["db_id"], "IN-0003")
        # each PIC keeps its own figures in edf_orgs.json
        self.assertEqual(orgs["333"]["total_eu_contribution"], 30.0)
        self.assertEqual(orgs["336"]["total_eu_contribution"], 12.75)
        self.assertEqual((orgs["333"]["coordinator_count"], orgs["336"]["coordinator_count"]), (2, 1))
        self.assertNotIn("_project_set", orgs["336"])
        self.assertIn("IN-0003 Gamma S R O: 333, 336", out)
        self.assertFalse([x for x in db["entities"] if x["name"].startswith("Gamma") and x["id"] != "IN-0003"])

    def test_unmatched_pics_create_cards(self):
        self.run_build()
        db, orgs = leggi(self.db), leggi(self.orgs)["orgs"]
        # new IDs after IN-0007, in order of normalized name: DE OVIEDO, DELTA, SIA 'ZETA'
        self.assertEqual([orgs[p]["db_id"] for p in ("777", "444", "666")], ["IN-0008", "IN-0009", "IN-0010"])
        self.assertEqual(ent(db, "IN-0008")["name"], "Universidad De Oviedo")  # raw name with U+200B, a double space and U+00A0 (2026-12-11)
        e = ent(db, "IN-0009")
        self.assertEqual(e["name"], "Delta")
        self.assertEqual(e["sources"]["edf"]["extracted_at"], self.today)
        self.assertEqual(e["sources"]["edf"]["total_eu_contribution"], 30.0)
        self.assertEqual(orgs["444"]["match_method"], "auto_name")
        self.assertEqual(len(db["entities"]), 9)

    def test_second_run_changes_nothing(self):
        self.run_build()
        first = (leggi(self.db), leggi(self.orgs)["orgs"])
        self.run_build()
        # _matched/_new in edf_orgs.json count this run's matches: only the records are compared
        self.assertEqual(first, (leggi(self.db), leggi(self.orgs)["orgs"]))

    def test_validate_passes(self):
        self.run_build()
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr)


class TestExceptions(Base):
    def write_exc(self, rows):
        scrivi(self.exc, {"_about": "test", "rows": rows})

    def test_new_entity_and_assign(self):
        self.write_exc(GOOD_EXC)
        out = self.run_build().stdout
        db, orgs = leggi(self.db), leggi(self.orgs)["orgs"]
        # 555 does not go to IN-0005 (same name): new entity; IDs: DE OVIEDO, DELTA, EPSILON
        self.assertEqual([orgs[p]["db_id"] for p in ("777", "444", "555")], ["IN-0008", "IN-0009", "IN-0010"])
        self.assertEqual(ent(db, "IN-0005"), ent(FAKE_DB, "IN-0005"))
        new = ent(db, "IN-0010")
        self.assertEqual(new["sources"]["edf"]["pic"], "555")
        self.assertIn("PIC exceptions file: Test reason. (source: Test source.)", new["history"][0]["description"])
        # 666 assigned to IN-0006, no new entity
        self.assertEqual(orgs["666"]["db_id"], "IN-0006")
        z = ent(db, "IN-0006")
        self.assertEqual(z["sources"]["edf"]["pic"], "666")
        self.assertIn("assigned to this entity by the PIC exceptions file: Test reason. (source: Test source.)",
                      z["history"][-1]["description"])
        self.assertEqual(len(db["entities"]), 9)
        for p in ("555", "666"):
            self.assertEqual((orgs[p]["match_method"], orgs[p]["match_confidence"]), ("manual", "confirmed"))
        self.assertIn("PIC exceptions applied — 2", out)
        # second run: identical
        first = (db, orgs)
        self.run_build()
        self.assertEqual(first, (leggi(self.db), leggi(self.orgs)["orgs"]))
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:] + p.stderr)

    def test_exceptions_option_other_file(self):
        other = os.path.join(self.tmp.name, "other.json")
        scrivi(other, {"rows": GOOD_EXC})
        self.run_build("--exceptions", other)
        self.assertEqual(leggi(self.orgs)["orgs"]["666"]["db_id"], "IN-0006")

    def test_bad_rows_stop_before_writing(self):
        cases = {
            "retired": [row("666", "assign", "IN-0007")],
            "missing": [row("666", "assign", "IN-0999")],
            "not IN/IV": [row("666", "assign", "EDF-0001")],
            "no reason": [row("666", "assign", "IN-0006", reason="")],
            "no source": [row("555", "new_entity", source=" ")],
            "twice": [row("555", "new_entity"), row("555", "new_entity")],
            "action": [row("555", "merge")],
            "db_id on new": [row("555", "new_entity", "IN-0005")],
            "crosswalk assign": [row("333", "assign", "IN-0006")],
            "crosswalk new": [row("111", "new_entity")],
        }
        for name, rows in cases.items():
            with self.subTest(name):
                self.write_exc(rows)
                before = self.md5s()
                for args in ((), ("--dry-run",)):
                    p = self.run_build(*args, ok=False)
                    self.assertEqual(p.returncode, 1, name + ": " + p.stdout + p.stderr)
                    self.assertIn("ERROR", p.stdout + p.stderr)
                self.assertEqual(before, self.md5s())

    def test_assign_over_missing_entity_warns(self):
        orgs = json.loads(json.dumps(FAKE_ORGS))
        orgs["orgs"]["666"] = crosswalk_rec("666", "SIA 'ZETA'", "IN-0999")
        scrivi(self.orgs, orgs)
        self.write_exc([row("666", "assign", "IN-0006")])
        out = self.run_build().stdout
        self.assertIn("WARN: PIC 666 maps to missing entity IN-0999", out)
        self.assertEqual(leggi(self.orgs)["orgs"]["666"]["db_id"], "IN-0006")

    def test_crosswalk_same_target_is_fine(self):
        self.write_exc([row("333", "assign", "IN-0003")])
        self.run_build()
        self.assertEqual(leggi(self.orgs)["orgs"]["333"]["db_id"], "IN-0003")

    def test_missing_exceptions_file_given(self):
        before = self.md5s()
        p = self.run_build("--exceptions", os.path.join(self.tmp.name, "nope.json"), ok=False)
        self.assertEqual(p.returncode, 1)
        self.assertEqual(before, self.md5s())


if __name__ == "__main__":
    r = unittest.main(exit=False, verbosity=2).result
    sys.exit(0 if r.wasSuccessful() else 1)
