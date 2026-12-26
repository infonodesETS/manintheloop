#!/usr/bin/env python3
"""
Automatic test, no network, of the command line of three scripts that until 2026-12-11 wrote
docs/data/database.json on every run, ignoring their arguments (on 2026-12-10 a `--help` of
import_edf_projects.py made the import): scripts/import_edf_projects.py, scripts/patch_edf_objectives.py,
scripts/patch_country_from_cb_hq.py; of scripts/patch_normalize_infonodes_country.py (2026-12-11, PR #200),
written with the same rules; of scripts/patch_edf_amounts.py (PR #200, point 6), written on the
same model; and of scripts/audit_quality.py, which until 2026-12-26 wrote unless --dry-run was given.

The scripts have fixed paths (docs/data/database.json, docs/data/edf_orgs.json, rawdata/edf_calls.json under
the folder above scripts/), so, as in test_import_edf_projects.py, the test copies them into a fake root in a
temporary folder and runs them there: it never reads or writes the real docs/data/ or rawdata/. For each script:
  - --help exits 0, prints the usage and changes no file;
  - an unknown argument exits with an error and changes no file;
  - no argument (dry run) and --dry-run change no file; --dry-run together with --apply is an error;
  - --apply writes the change, with the same formatting as the other scripts
    (json.dump(..., ensure_ascii=False, indent=2); patch_edf_objectives.py wrote one line until 2026-12-11).
patch_normalize_infonodes_country.py also: --apply needs --history-letta, --why and --author; only the four
spellings of the fixed table change, on active cards only; retired cards and null blocks stay as they are; one
history entry per changed card, no validation entry; a second run prints "Nothing to do." and writes nothing.
For patch_country_from_cb_hq.py --apply also: a null sources.infonodes stays null on a card that gets no country,
and the country is written as United States, Netherlands, Czechia, Russia (PR #200), not as Crunchbase spells it.

Usage (from the repo root):  python3 -B -I scripts/checks/test_script_sicuri.py
(exit 0 if everything passes, 1 otherwise)
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = ("import_edf_projects.py", "patch_edf_objectives.py", "patch_country_from_cb_hq.py",
           "patch_normalize_infonodes_country.py", "patch_edf_amounts.py", "audit_quality.py")
NORM = "patch_normalize_infonodes_country.py"
NORM_APPLY = ("--history-letta", "--why", "Same country, one spelling (test).", "--author", "test (approved)", "--apply")
OBJECTIVE = "A long enough objective for a fake project, with accents (défense, sécurité) " * 2

FAKE_DB = {
    "_schema": "3.0", "_updated": "2026-01-01",
    "entities": [
        {"id": "IN-0001", "name": "Société Test", "type": "company", "roles": ["manufacturer"],
         "wikidata_id": None, "sources": {"infonodes": None,
                                          "crunchbase": {"headquarters": "Paris, Ile-de-France, France"}},
         "history": [], "validation": []},
        {"id": "EDF-0001", "type": "edf_project", "name": "Old project", "roles": [], "sector": None,
         "wikidata_id": None, "sources": {"edf_project": {"project_id": "1001", "acronym": "OLD",
                                                         "eu_contribution": "5", "overall_budget": ""}},
         "history": [], "validation": [], "tags": []},
        # cards for patch_normalize_infonodes_country.py (IV-: the other scripts do not touch them)
        {"id": "IV-0001", "type": "investor", "name": "Fund A", "roles": ["investor"], "wikidata_id": None,
         "sources": {"infonodes": {"country": "USA", "website": None}},
         "history": [{"date": "2026-01-01", "source": "manual", "field": "*"}], "validation": []},
        {"id": "IV-0002", "type": "investor", "name": "Fund B (retired)", "roles": ["investor"], "wikidata_id": None,
         "sources": {"infonodes": {"country": "USA"}},
         "history": [{"date": "2026-01-02", "action": "entity_retired", "canonical": "IV-0001"}],
         "validation": [{"status": "retired"}]},
        {"id": "IV-0003", "type": "investor", "name": "Fund C", "roles": ["investor"], "wikidata_id": None,
         "sources": {"infonodes": None}, "history": [], "validation": []},
        {"id": "IV-0004", "type": "investor", "name": "Fond Č", "roles": ["investor"], "wikidata_id": None,
         "sources": {"infonodes": {"country": "Czech Republic"}}, "history": [], "validation": []},
        {"id": "IV-0005", "type": "investor", "name": "Fund E", "roles": ["investor"], "wikidata_id": None,
         "sources": {"infonodes": {"country": "usa"}}, "history": [], "validation": []},
        {"id": "IV-0006", "type": "investor", "name": "Fund F", "roles": ["investor"], "wikidata_id": None,
         "sources": {}, "history": [], "validation": []},
    ],
    "relationships": [],
}
FAKE_ORGS = {"orgs": {"111": {"pic": "111", "db_id": "IN-0001"}}}
FAKE_RAW = {"calls": {"CALL-1": {"title": "Call", "projects": [
    {"project_id": "1001", "acronym": "OLD", "title": "Old project", "objective": OBJECTIVE, "participants": []},
    {"project_id": "2001", "acronym": "NEW", "title": "New project", "objective": OBJECTIVE,
     "participants": [{"organization_name": "Société Test", "pic": "111", "role": "coordinator",
                       "eu_contribution": "10"}]},
]}}}


def scrivi(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


class TestScriptSicuri(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in ("scripts", "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        for s in SCRIPTS + ("edf_amounts.py",):  # module imported by the EDF scripts (2026-12-12)
            shutil.copy(os.path.join(ROOT, "scripts", s), os.path.join(r, "scripts", s))
        self.db = os.path.join(r, "docs", "data", "database.json")
        self.files = [self.db, os.path.join(r, "docs", "data", "edf_orgs.json"),
                      os.path.join(r, "rawdata", "edf_calls.json")]
        self.reset()
        self.real = [os.path.join(ROOT, "docs", "data", "database.json"),
                     os.path.join(ROOT, "docs", "data", "edf_orgs.json"),
                     os.path.join(ROOT, "rawdata", "edf_calls.json")]
        self.real_md5 = [md5(p) for p in self.real if os.path.exists(p)]

    def reset(self):
        for p, data in zip(self.files, (FAKE_DB, FAKE_ORGS, FAKE_RAW)):
            scrivi(p, data)

    def tearDown(self):
        self.assertEqual(self.real_md5, [md5(p) for p in self.real if os.path.exists(p)], "real data touched")
        self.tmp.cleanup()

    def run_script(self, script, *args):
        return subprocess.run([sys.executable, "-B", "-I", os.path.join(self.tmp.name, "scripts", script)]
                              + list(args), capture_output=True, text=True, cwd=self.tmp.name)

    def snapshot(self):
        return [md5(p) for p in self.files] + sorted(os.listdir(os.path.join(self.tmp.name, "docs", "data")))

    def test_no_write_without_apply(self):
        for script in SCRIPTS:
            for args, ok in ((["--help"], True), (["-h"], True), (["--bogus"], False), (["extra"], False), (["--app"], False),
                             ([], True), (["--dry-run"], True), (["--dry-run", "--apply"], False)):
                with self.subTest(script=script, args=args):
                    self.reset()          # fresh files: each case must find something to write
                    before = self.snapshot()
                    p = self.run_script(script, *args)
                    out = p.stdout + p.stderr
                    if ok:
                        self.assertEqual(p.returncode, 0, out)
                    else:
                        self.assertNotEqual(p.returncode, 0, out)
                        self.assertIn("error:", p.stderr)
                    if args and args[0] in ("--help", "-h"):
                        self.assertIn("usage:", p.stdout)
                        self.assertIn("--apply", p.stdout)
                    self.assertEqual(before, self.snapshot(), f"{script} {args} changed a file")

    def written(self):
        with open(self.db, encoding="utf-8") as f:
            text = f.read()
        db = json.loads(text)
        # same formatting as the other scripts: indented, non-ASCII characters kept as they are
        self.assertEqual(text, json.dumps(db, ensure_ascii=False, indent=2))
        return db

    def test_apply_import_edf_projects(self):
        p = self.run_script("import_edf_projects.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Wrote ", p.stdout)
        db = self.written()
        new = [e for e in db["entities"] if e.get("type") == "edf_project" and e["id"] != "EDF-0001"]
        self.assertEqual([e["sources"]["edf_project"]["project_id"] for e in new], ["2001"])
        self.assertEqual([(r["source"], r["target"]) for r in db["relationships"]], [("IN-0001", new[0]["id"])])

    def test_apply_patch_edf_objectives(self):
        p = self.run_script("patch_edf_objectives.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Wrote ", p.stdout)
        db = self.written()        # until 2026-12-11 this script wrote the database on one line
        e = next(e for e in db["entities"] if e["id"] == "EDF-0001")
        self.assertEqual(e["sources"]["edf_project"]["objective"], OBJECTIVE.strip())
        self.assertEqual(e["history"][-1]["fields"], ["sources.edf_project.objective"])

    def test_apply_patch_country_from_cb_hq(self):
        p = self.run_script("patch_country_from_cb_hq.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Saved.", p.stdout)
        db = self.written()
        e = next(e for e in db["entities"] if e["id"] == "IN-0001")
        self.assertEqual(e["sources"]["infonodes"]["country"], "France")
        self.assertEqual(e["history"][-1]["source"], "crunchbase_headquarters")

    def test_apply_patch_normalize_infonodes_country(self):
        with open(self.db, encoding="utf-8") as f:
            before = json.load(f)
        p = self.run_script(NORM, *NORM_APPLY)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Wrote ", p.stdout)
        self.assertIn("IV-0002", p.stdout)          # retired card listed as skipped
        db = self.written()
        ent = {e["id"]: e for e in db["entities"]}
        old = {e["id"]: e for e in before["entities"]}
        self.assertEqual(ent["IV-0001"]["sources"]["infonodes"], {"country": "United States", "website": None})
        self.assertEqual(ent["IV-0004"]["sources"]["infonodes"]["country"], "Czechia")
        for i in ("IV-0001", "IV-0004"):
            h = ent[i]["history"]
            self.assertEqual(h[:-1], old[i]["history"])
            self.assertEqual(set(h[-1]), {"date", "source", "author", "field", "old", "new", "description"})
            self.assertEqual((h[-1]["source"], h[-1]["author"], h[-1]["field"]),
                             ("manual", "test (approved)", "sources.infonodes.country"))
            self.assertIn("PR #200", h[-1]["description"])
            self.assertEqual(ent[i]["validation"], old[i]["validation"])   # no validation entry
        self.assertEqual((ent["IV-0001"]["history"][-1]["old"], ent["IV-0001"]["history"][-1]["new"]),
                         ("USA", "United States"))
        # retired card, null block, other spelling, no block: unchanged (block not created)
        for i in ("IV-0002", "IV-0003", "IV-0005", "IV-0006", "IN-0001", "EDF-0001"):
            self.assertEqual(ent[i], old[i], i)
        self.assertEqual(db["relationships"], before["relationships"])
        self.assertNotEqual(db["_updated"], before["_updated"])
        # second run: nothing to do, file not rewritten
        snap = self.snapshot()
        p = self.run_script(NORM, *NORM_APPLY)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Nothing to do.", p.stdout)
        self.assertEqual(snap, self.snapshot())

    def test_patch_normalize_infonodes_country_refusals(self):
        before = self.snapshot()
        for args in (["--apply"], ["--apply", "--why", "x", "--author", "y"],
                     ["--history-letta", "--apply", "--author", "y"],
                     ["--history-letta", "--apply", "--why", " ", "--author", "y"],
                     ["--history-letta", "--apply", "--why", "x"]):
            with self.subTest(args=args):
                p = self.run_script(NORM, *args)
                self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn("error:", p.stderr)
                self.assertEqual(before, self.snapshot())
        # a database not in the indent=2 format is refused before writing
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump(FAKE_DB, f, ensure_ascii=True)
        before = self.snapshot()
        p = self.run_script(NORM, *NORM_APPLY)
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertEqual(before, self.snapshot())
    def test_patch_country_from_cb_hq_null_blocks_and_forms(self):
        # until 2026-12-11 --apply turned every null sources.infonodes of the IN-* cards into {} and wrote the
        # country as Crunchbase spells it; the forms are those of PR #200 (United States, Russia, Netherlands,
        # Czechia)
        def card(i, hq, infonodes=None, **extra):
            return {"id": i, "name": "Card " + i, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
                    "sources": {"infonodes": infonodes, "crunchbase": {"headquarters": hq} if hq else None},
                    "history": [], "validation": [], **extra}
        db = {"_schema": "3.0", "_updated": "2026-01-01", "relationships": [], "entities": [
            card("IN-0001", None),                                            # nothing to write: stays null
            card("IN-0002", "Austin, Texas, USA"),
            card("IN-0003", "Delft, Zuid-Holland, The Netherlands"),
            card("IN-0004", "Brno, Jihomoravsky Kraj, Czech Republic"),
            card("IN-0005", "Moscow, Moscow City, Russian Federation"),
            card("IN-0006", "Austin, Texas, United States", {"country": "Canada"}),   # has a country: untouched
            card("IN-0007", "Austin, Texas, USA", wikidata_id="Q1"),           # skipped (has a QID): stays null
            card("IN-0008", "Paris, Ile-de-France, France", {"tax_id": "X"}),  # existing block gets the country
        ]}
        scrivi(self.db, db)
        p = self.run_script("patch_country_from_cb_hq.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        out = {e["id"]: e for e in self.written()["entities"]}
        self.assertIsNone(out["IN-0001"]["sources"]["infonodes"])
        self.assertIsNone(out["IN-0007"]["sources"]["infonodes"])
        for i in ("IN-0001", "IN-0006", "IN-0007"):
            self.assertEqual(out[i], next(e for e in db["entities"] if e["id"] == i), i)
        self.assertEqual({i: out[i]["sources"]["infonodes"] for i in ("IN-0002", "IN-0003", "IN-0004", "IN-0005")},
                         {"IN-0002": {"country": "United States"}, "IN-0003": {"country": "Netherlands"},
                          "IN-0004": {"country": "Czechia"}, "IN-0005": {"country": "Russia"}})
        self.assertEqual(out["IN-0008"]["sources"]["infonodes"], {"tax_id": "X", "country": "France"})
        self.assertEqual(out["IN-0002"]["history"][-1]["value"], "United States")

    def test_apply_patch_edf_amounts(self):
        p = self.run_script("patch_edf_amounts.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("Wrote ", p.stdout)
        db = self.written()
        src = next(e for e in db["entities"] if e["id"] == "EDF-0001")["sources"]["edf_project"]
        self.assertEqual((src["eu_contribution"], src["overall_budget"]), (5.0, None))
        h = next(e for e in db["entities"] if e["id"] == "EDF-0001")["history"]
        self.assertEqual([(x["field"], x["old"], x["new"]) for x in h],
                         [("sources.edf_project.eu_contribution", "5", 5.0),
                          ("sources.edf_project.overall_budget", "", None)])
        p = self.run_script("patch_edf_amounts.py", "--apply")      # idempotent
        self.assertIn("Nothing to do.", p.stdout)
        self.assertEqual(db, self.written())

    def test_audit_quality_apply_and_db(self):
        # --db: only the given file is written, the default database stays as it is
        copy = os.path.join(self.tmp.name, "copy.json")
        shutil.copy(self.db, copy)
        before = self.snapshot()
        p = self.run_script("audit_quality.py", "--db", copy)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("DRY RUN", p.stdout)
        self.assertEqual(md5(copy), md5(self.db))
        p = self.run_script("audit_quality.py", "--db", copy, "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertNotEqual(md5(copy), md5(self.db))
        self.assertEqual(before, self.snapshot())
        # a missing file is an error, and nothing is created
        p = self.run_script("audit_quality.py", "--db", copy + ".no", "--apply")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertFalse(os.path.exists(copy + ".no"))
        # default database: same result as on the copy, one new entry, the rest unchanged
        p = self.run_script("audit_quality.py", "--apply")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(md5(copy), md5(self.db))
        db = self.written()
        for e, old in zip(db["entities"], FAKE_DB["entities"]):
            if e["id"] == "IN-0001":
                self.assertEqual([v["status"] for v in e["validation"]], ["reconciliation_documented"])
                e = {**e, "validation": []}
            self.assertEqual(e, old)
        # second run: nothing to do, file not rewritten
        snap = self.snapshot()
        p = self.run_script("audit_quality.py", "--apply")
        self.assertIn("Nothing to do.", p.stdout)
        self.assertEqual(snap, self.snapshot())

    def test_patch_edf_amounts_refuses_unclear_values(self):
        for bad in ("1,000.50", " 5", "5 000", "-5", "abc"):
            with self.subTest(value=bad):
                fake = json.loads(json.dumps(FAKE_DB))
                fake["entities"][1]["sources"]["edf_project"]["eu_contribution"] = bad
                scrivi(self.db, fake)
                before = md5(self.db)
                p = self.run_script("patch_edf_amounts.py", "--apply")
                self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
                self.assertIn("REFUSED EDF-0001 eu_contribution", p.stdout)
                self.assertEqual(before, md5(self.db))


if __name__ == "__main__":
    unittest.main(verbosity=1)
