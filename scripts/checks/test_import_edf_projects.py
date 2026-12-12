#!/usr/bin/env python3
"""
Automatic test, no network, of scripts/import_edf_projects.py (2026-12-10).

The script has fixed paths (docs/data/database.json, docs/data/edf_orgs.json, rawdata/edf_calls.json under the
folder above scripts/), so the test copies it into a fake root in a temporary folder and runs it there: it never
reads or writes the real docs/data/ or rawdata/. Checked:
  - rows of one project whose PICs lead to the same card make ONE relationship with the summed eu_contribution,
    rounded to cents: the same PIC twice (cases 5G COMPAD / Nokia IN-0911 and COUNTERACT / Inserm IN-0772 of the
    2026-12-10 extraction; until then the first row won) and two PICs of one card (case MB Pharma);
  - rows of one card with different roles: no relationship, a warning (no silent choice of the first row);
  - several rows of one card where one has no numeric eu_contribution (None or "abc"): no relationship, a
    warning (review of Mammolo, note 2);
  - a row with an empty role ("" or None): no relationship, a warning (verdict of Gongolo); a row without the
    `role` key still gets "participant";
  - a single row keeps the float of the raw value; a single row without a numeric eu_contribution (None or "abc")
    makes no relationship, a warning: until 2026-12-12 it got eu_contribution null, refused by check [13] of
    validate.py (review of Nelson on PR #200);
  - a new participant of an existing project gets its relationship; an existing relationship is not changed
    (that is patch_edf_participation.py); PICs missing from edf_orgs.json or without db_id are skipped with a
    warning;
  - the name of a new project is the raw title with its spaces normalised (line breaks, tabs, U+00A0, U+202F,
    double spaces -> one space; U+200B, U+FEFF removed; ends stripped; letters and case untouched); an existing
    project keeps its name (2026-12-11);
  - project amounts (overall_budget, eu_contribution) written as numbers, empty or non-numeric raw values as
    null with a warning (PR #200, point 6);
  - --dry-run and no argument write nothing, --apply writes (2026-12-11); a second run adds nothing; the result passes scripts/validate.py.

Usage (from the repo root):  python3 -B -I scripts/checks/test_import_edf_projects.py
(exit 0 if everything passes, 1 otherwise)
"""
import hashlib, json, os, shutil, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IMPORT = os.path.join(ROOT, "scripts", "import_edf_projects.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")


def card(eid):
    return {"id": eid, "name": "Card " + eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
            "sector": None, "tags": [], "sources": {}, "history": [{"date": "2026-04-01", "source": "edf", "author": "test", "field": "*",
                                        "old": None, "new": None, "description": "test"}], "validation": []}


FAKE_DB = {
    "_schema": "3.0", "_updated": "2026-01-01",
    "entities": [card("IN-0001"), card("IN-0002"), card("IN-0003"), card("IN-0005"), card("IN-0007"),
                 card("IN-0008"), card("IN-0009"), card("IN-0010"), card("IN-0011"), card("IN-0012"),
                 card("IN-0013"), card("IN-0014"),
                 {"id": "EDF-0001", "type": "edf_project", "name": "Old project", "roles": [], "sector": None,
                  "wikidata_id": None, "sources": {"edf_project": {"project_id": "1001", "acronym": "OLD"}},
                  "history": [{"date": "2026-04-23", "action": "created", "source": "edf_calls.json",
                               "author": "import_edf_projects.py", "note": "test"}],
                  "validation": [], "tags": []}],
    "relationships": [{"source": "IN-0001", "target": "EDF-0001", "type": "edf_participation",
                       "role": "coordinator", "eu_contribution": 100.0, "created_at": "2026-04-23"}],
}
FAKE_ORGS = {"orgs": {p: {"pic": p, "db_id": d} for p, d in (
    ("111", "IN-0001"), ("222", "IN-0002"), ("223", "IN-0002"), ("333", "IN-0003"), ("555", "IN-0005"),
    ("777", "IN-0007"), ("888", "IN-0008"), ("901", "IN-0009"), ("902", "IN-0010"), ("911", "IN-0011"),
    ("912", "IN-0012"), ("913", "IN-0013"), ("914", "IN-0014"), ("999", None))}}


def row(pic, role, eu):
    return {"organization_name": "Org " + pic, "pic": pic, "role": role, "eu_contribution": eu}


def project(pid, acronym, rows):
    return {"title": "Project " + acronym, "acronym": acronym, "project_id": pid, "status": "Ongoing",
            "start_date": "2025-01-01T00:00:00.000+0100", "end_date": "2027-12-31T00:00:00.000+0100",
            "overall_budget": "10", "eu_contribution": "9", "url": "u", "type_of_action": "x",
            "objective": "", "participants": rows}


FAKE_RAW = {"calls": {
    "CALL-OLD": {"title": "Old call", "projects": [project("1001", "OLD", [
        row("111", "coordinator", "150"),          # existing relationship: amount NOT changed here
        row("333", "participant", "42.5"),         # new participant of an existing project
        row("999", "participant", "1"),            # PIC without db_id
        row("000", "participant", "1"),            # PIC not in edf_orgs.json
    ])]},
    "CALL-NEW": {"title": "New call", "projects": [project("2001", "NEW", [
        row("111", "thirdParty", "83437.64"), row("111", "thirdParty", "772175"),   # same PIC twice
        row("222", "participant", "0.1"), row("223", "participant", "0.2"),         # two PICs, one card
        row("555", "participant", "1"), row("555", "coordinator", "2"),             # different roles
        row("777", "participant", "9.5"),                                           # single row
        row("888", "participant", None),                                            # single row, no amount: skipped
        row("914", "participant", "abc"),                                           # single row, non-number: skipped
        row("901", "participant", "5"), row("901", "participant", None),            # sum with a None row
        row("902", "participant", "5"), row("902", "participant", "abc"),           # sum with a non-number
        row("911", "", "11"),                                                       # empty role: skipped
        row("912", None, "12"),                                                     # role None: skipped
        {"organization_name": "Org 913", "pic": "913", "eu_contribution": "13"},    # no role key: participant
    ])]},
    # title with the characters of the 7 raw titles fixed by PR #248 (line break, U+00A0, U+202F, U+200B,
    # double spaces) plus tab, CR and U+FEFF: the new card gets the spaces normalised, letters and case untouched
    "CALL-SPACES": {"title": "Spaces call", "projects": [dict(project("3001", "SPC", []), title=(
        " \ufeffNaval systEm of systems and \nintegRatEd\u00a0sUrvivability\u202fof  hiG\u200bhly\t"
        "deployable\r\nplatformS\u200b\u00a0"))]},
}}
CLEAN_TITLE = "Naval systEm of systems and integRatEd sUrvivability of hiGhly deployable platformS"


def leggi(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def scrivi(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


class TestImportEdfProjects(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.tmp.name
        for d in ("scripts", "rawdata", os.path.join("docs", "data")):
            os.makedirs(os.path.join(r, d))
        shutil.copy(IMPORT, os.path.join(r, "scripts", "import_edf_projects.py"))
        # module with the rule for amounts, imported by the script (2026-12-12)
        shutil.copy(os.path.join(ROOT, "scripts", "edf_amounts.py"), os.path.join(r, "scripts", "edf_amounts.py"))
        self.db = os.path.join(r, "docs", "data", "database.json")
        scrivi(self.db, FAKE_DB)
        scrivi(os.path.join(r, "docs", "data", "edf_orgs.json"), FAKE_ORGS)
        scrivi(os.path.join(r, "rawdata", "edf_calls.json"), FAKE_RAW)
        self.real = [os.path.join(ROOT, "docs", "data", "database.json"), os.path.join(ROOT, "rawdata", "edf_calls.json")]
        self.real_md5 = [md5(p) for p in self.real if os.path.exists(p)]

    def tearDown(self):
        self.assertEqual(self.real_md5, [md5(p) for p in self.real if os.path.exists(p)], "real data touched")
        self.tmp.cleanup()

    def run_import(self, *args):
        p = subprocess.run([sys.executable, "-B", "-I", os.path.join(self.tmp.name, "scripts", "import_edf_projects.py")]
                           + list(args), capture_output=True, text=True, cwd=self.tmp.name)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def rels(self, db, target):
        return {r["source"]: r for r in db["relationships"] if r["target"] == target}

    def test_dry_run_writes_nothing(self):
        before = md5(self.db)
        out = self.run_import("--dry-run")
        self.assertIn("[DRY RUN]", out)
        self.assertEqual(before, md5(self.db))
        out = self.run_import()                       # no argument: dry run since 2026-12-11
        self.assertIn("[DRY RUN]", out)
        self.assertEqual(before, md5(self.db))

    def test_rows_of_one_card_summed(self):
        out = self.run_import("--apply")
        db = leggi(self.db)
        new_id = next(e["id"] for e in db["entities"] if e.get("type") == "edf_project" and e["id"] != "EDF-0001")
        rels = self.rels(db, new_id)
        self.assertEqual(sorted(rels), ["IN-0001", "IN-0002", "IN-0007", "IN-0013"])
        self.assertEqual((rels["IN-0001"]["role"], rels["IN-0001"]["eu_contribution"]), ("thirdParty", 855612.64))
        self.assertEqual(rels["IN-0002"]["eu_contribution"], 0.3)       # not 0.30000000000000004
        self.assertEqual(rels["IN-0007"]["eu_contribution"], 9.5)
        self.assertIn("2 rows summed (PIC 111) -> 855612.64", out)
        self.assertIn("2 rows summed (PIC 222, 223)", out)
        self.assertIn("Rels from several rows (sum):  2", out)

    def test_different_roles_skipped_with_warning(self):
        out = self.run_import("--apply")
        db = leggi(self.db)
        self.assertFalse(any(r["source"] == "IN-0005" for r in db["relationships"]))
        self.assertIn("IN-0005 in EDF-0002 (NEW): 2 rows with different roles ['coordinator', 'participant']", out)
        self.assertIn("Skipped (rows, different role): 1", out)

    def test_rows_without_amount_in_a_sum_skipped_with_warning(self):
        # review of Mammolo, note 2: such a row is not dropped silently from the sum
        out = self.run_import("--apply")
        db = leggi(self.db)
        self.assertFalse(any(r["source"] in ("IN-0009", "IN-0010") for r in db["relationships"]))
        self.assertIn("IN-0009 in EDF-0002 (NEW): 2 rows to sum, some without a numeric eu_contribution "
                      "(PIC 901 '5', PIC 901 None) — skipping", out)
        self.assertIn("IN-0010 in EDF-0002 (NEW): 2 rows to sum, some without a numeric eu_contribution "
                      "(PIC 902 '5', PIC 902 'abc') — skipping", out)
        self.assertIn("Skipped (rows, missing amount): 4", out)

    def test_single_row_without_amount_skipped_with_warning(self):
        # review of Nelson on PR #200 (2026-12-11): a relationship with eu_contribution null fails check [13]
        out = self.run_import("--apply")
        db = leggi(self.db)
        self.assertFalse(any(r["source"] in ("IN-0008", "IN-0014") for r in db["relationships"]))
        self.assertIn("IN-0008 in EDF-0002 (NEW): 1 row without a numeric eu_contribution (PIC 888 None) — skipping", out)
        self.assertIn("IN-0014 in EDF-0002 (NEW): 1 row without a numeric eu_contribution (PIC 914 'abc') — skipping", out)

    def test_empty_role_skipped_with_warning(self):
        # verdict of Gongolo (VERDETTO-C): "" or None is not a role; until 2026-12-10 the relationship got role ""
        # or None. A missing `role` key still gives "participant", as before.
        out = self.run_import("--apply")
        db = leggi(self.db)
        self.assertFalse(any(r["source"] in ("IN-0011", "IN-0012") for r in db["relationships"]))
        self.assertIn("IN-0011 in EDF-0002 (NEW): a row has an empty role [''] — skipping", out)
        self.assertIn("IN-0012 in EDF-0002 (NEW): a row has an empty role [None] — skipping", out)
        self.assertIn("Skipped (rows, empty role):     2", out)
        r13 = next(r for r in db["relationships"] if r["source"] == "IN-0013")
        self.assertEqual((r13["role"], r13["eu_contribution"]), ("participant", 13.0))

    def test_existing_project(self):
        out = self.run_import("--apply")
        db = leggi(self.db)
        rels = self.rels(db, "EDF-0001")
        self.assertEqual(rels["IN-0001"], FAKE_DB["relationships"][0])  # unchanged: patch_edf_participation.py
        self.assertEqual((rels["IN-0003"]["role"], rels["IN-0003"]["eu_contribution"]), ("participant", 42.5))
        self.assertEqual(len(rels), 2)
        self.assertIn("PIC 999 (Org 999) has no db_id", out)
        self.assertIn("PIC 000 (Org 000) not in edf_orgs", out)
        self.assertEqual(sum(1 for e in db["entities"] if e.get("type") == "edf_project"), 3)

    def test_title_spaces_normalised(self):
        # 2026-12-11: a new project gets the raw title with its spaces normalised (7 raw titles had line breaks,
        # double spaces, U+00A0, U+202F or U+200B; fixed on the cards by PR #248). An existing card keeps its name.
        self.run_import("--apply")
        db = leggi(self.db)
        by_pid = {e["sources"]["edf_project"]["project_id"]: e for e in db["entities"] if e.get("type") == "edf_project"}
        self.assertEqual(by_pid["3001"]["name"], CLEAN_TITLE)
        self.assertEqual(by_pid["2001"]["name"], "Project NEW")
        self.assertEqual(by_pid["1001"]["name"], "Old project")     # raw title "Project OLD": not rewritten

    def test_second_run_adds_nothing(self):
        self.run_import("--apply")
        first = leggi(self.db)
        out = self.run_import("--apply")
        self.assertIn("New edf_participation rels:    0", out)
        self.assertEqual(first, leggi(self.db))

    def test_project_amounts_are_numbers(self):
        # PR #200, point 6: sources.edf_project amounts as numbers, an empty raw value as null
        raw = json.loads(json.dumps(FAKE_RAW))
        raw["calls"]["CALL-EMPTY"] = {"title": "Empty amounts", "projects": [
            dict(project("3002", "EMPTY", []), overall_budget="", eu_contribution="n/a")]}
        scrivi(os.path.join(self.tmp.name, "rawdata", "edf_calls.json"), raw)
        out = self.run_import("--apply")
        db = leggi(self.db)
        src = {e["sources"]["edf_project"]["acronym"]: e["sources"]["edf_project"]
               for e in db["entities"] if e.get("type") == "edf_project"}
        self.assertEqual((src["NEW"]["overall_budget"], src["NEW"]["eu_contribution"]), (10.0, 9.0))
        self.assertIsInstance(src["NEW"]["overall_budget"], float)
        self.assertEqual((src["EMPTY"]["overall_budget"], src["EMPTY"]["eu_contribution"]), (None, None))
        self.assertIn("project 3002 eu_contribution 'n/a' is not a number", out)
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True)
        self.assertNotIn("sources.edf_project", p.stdout)   # check 13 on the project amounts

    def test_validate_passes(self):
        self.run_import("--apply")
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:])
        self.assertIn("VALIDATION PASSED", p.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
