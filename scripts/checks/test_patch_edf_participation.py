#!/usr/bin/env python3
"""
Automatic test, no network, of scripts/patch_edf_participation.py (2026-12-10).

Works only on a fake database, a fake edf_orgs.json and fake raw EDF files written into a temporary folder: it
never reads or writes docs/data/ or rawdata/. Checked:
  - amounts and roles of existing edf_participation relationships set to the raw rows; rows of the same PIC
    twice and of two PICs of the same card are summed and rounded to cents (83437.64 + 772175 -> 855612.64,
    no float residue, the second run changes nothing);
  - project fields status, start_date, end_date, overall_budget, eu_contribution, objective, with the same
    transformations as import_edf_projects.py (dates cut to YYYY-MM-DD, project amounts as numbers,
    objective stripped); differences of format only ("100" / "100.00", whitespace) are not changes; a card
    without objective and a placeholder objective are left alone;
  - refused and listed, the rest applied: a relationship without raw row (case IN-0775, the other relationships
    of the same project are updated), rows of one card with different roles, a retired source card, a project
    absent from the raw file, an empty raw value over a filled one, a raw row with an empty role, several rows
    to sum where one has no numeric amount (None or "abc"; review of Mammolo, notes 1 and 2);
  - no relationship created or removed; history entries with old, new, raw file, md5, call and
    _projects_fetched_at; one validation entry edf_participation_updated per changed card; _updated;
  - --ids by project and by card:project pair; errors for unknown ids; --apply without --why; a raw file whose
    _fetch_report has failed requests; dry-run writes nothing; the report CSV with the archive column;
  - the result passes scripts/validate.py.

Usage (from the repo root):  python3 -B -I scripts/checks/test_patch_edf_participation.py
(exit 0 if everything passes, 1 otherwise)
"""
import copy, csv, hashlib, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PATCH = os.path.join(ROOT, "scripts", "patch_edf_participation.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")
OBJ = "This project develops a new capability for European defence, with a long enough objective text."


def card(eid, name, retired=False):
    hist = [{"date": "2026-04-01", "source": "edf", "author": "test", "field": "*", "old": None, "new": None,
             "description": "created (test)"}]
    if retired:
        hist.append({"date": "2026-05-01", "action": "entity_retired", "canonical": None, "note": "test"})
    return {"id": eid, "name": name, "type": "company", "roles": ["manufacturer"], "wikidata_id": None,
            "sector": None, "tags": [], "sources": {}, "history": hist, "validation": []}


def project_card(eid, pid, **fields):
    src = {"project_id": pid, "acronym": "P" + pid, "call_id": "CALL-" + pid, "call_title": "t",
           "status": "Ongoing", "start_date": "2024-01-01", "end_date": "2026-12-31",
           "overall_budget": 1000000.0, "eu_contribution": 900000.0, "url": "u", "type_of_action": "x",
           "objective": OBJ}
    src.update(fields)
    if src["objective"] is None:
        del src["objective"]  # a card without objective has no key, as the import writes it (not null)
    return {"id": eid, "type": "edf_project", "name": "Project " + pid, "roles": [], "sector": None,
            "wikidata_id": None, "sources": {"edf_project": src},
            "history": [{"date": "2026-04-23", "action": "created", "source": "edf_calls.json",
                         "author": "import_edf_projects.py", "note": "test"}], "validation": [], "tags": []}


def rel(src, tgt, role, eu):
    return {"source": src, "target": tgt, "type": "edf_participation", "role": role, "eu_contribution": eu,
            "created_at": "2026-04-23"}


def row(pic, role, eu, name="Org"):
    return {"organization_name": name, "pic": pic, "role": role, "eu_contribution": eu, "type": "PRC"}


def raw_project(pid, participants, **fields):
    p = {"title": "Project " + pid, "acronym": "P" + pid, "project_id": pid, "url": "u",
         "status": "Ongoing", "start_date": "2024-01-01T00:00:00.000+0100",
         "end_date": "2026-12-31T00:00:00.000+0100", "overall_budget": "1000000.00", "eu_contribution": "900000",
         "objective": "  " + OBJ.replace("European defence", "European   defence") + "\n",
         "type_of_action": "x", "participants": participants}
    p.update(fields)
    return p


FAKE_DB = {
    "_schema": "3.0", "_updated": "2026-01-01",
    "entities": [
        card("IN-0001", "Alpha"), card("IN-0002", "Beta"), card("IN-0003", "Gamma"), card("IN-0004", "Delta"),
        card("IN-0005", "Epsilon"), card("IN-0006", "Zeta (retired)", retired=True), card("IN-0007", "Eta"),
        card("IN-0008", "Theta"),
        # EDF-0001: amount and role changes, a relationship without raw row, project fields of format only
        project_card("EDF-0001", "1001"),
        # EDF-0002: same PIC twice (rounding), two PICs on one card, different roles, retired source card
        project_card("EDF-0002", "1002", status="Ongoing", end_date="2025-06-30", overall_budget=500.0,
                     eu_contribution=400.0, objective="Old objective text that is long enough to be a valid one, "
                                                      "it has more than sixty characters."),
        # EDF-0003: project not in the raw file
        project_card("EDF-0003", "1003"),
        # EDF-0004: no objective on the card; raw end_date empty
        project_card("EDF-0004", "1004", objective=None),
        # review of Mammolo (notes 1 and 2): empty raw role, rows without amount inside a sum
        card("IN-0009", "Iota"), card("IN-0010", "Kappa"), card("IN-0011", "Lambda"),
    ],
    "relationships": [
        rel("IN-0001", "EDF-0001", "coordinator", 100.0),       # format only: raw "100.00"
        rel("IN-0002", "EDF-0001", "participant", 200.0),       # amount -> 250.5
        rel("IN-0003", "EDF-0001", "participant", 300.0),       # role -> thirdParty
        rel("IN-0004", "EDF-0001", "participant", 436301.6),    # no raw row (like IN-0775)
        rel("IN-0001", "EDF-0002", "participant", 83437.64),    # same PIC twice -> 855612.64
        rel("IN-0002", "EDF-0002", "participant", 0.0),         # two PICs of one card -> 0.1 + 0.2 = 0.3 (not 0.30000000000000004)
        rel("IN-0005", "EDF-0002", "participant", 1.0),         # rows with different roles
        rel("IN-0006", "EDF-0002", "participant", 5.0),         # retired source card
        rel("IN-0001", "EDF-0003", "participant", 7.0),         # project not in raw
        rel("IN-0007", "EDF-0004", "participant", 9.0),         # -> 9.5
        rel("IN-0009", "EDF-0004", "coordinator", 3.0),         # raw role "": refused, role kept
        rel("IN-0010", "EDF-0004", "participant", 4.0),         # rows "4" + None: refused
        rel("IN-0011", "EDF-0004", "participant", 5.0),         # rows "5" + "abc": refused
        {"source": "IN-0008", "target": "IN-0001", "type": "investment", "source_ref": "x",
         "created_at": "2026-04-22"},
    ],
}
FAKE_ORGS = {"orgs": {
    "111": {"pic": "111", "db_id": "IN-0001", "total_eu_contribution": 0},
    "222": {"pic": "222", "db_id": "IN-0002", "total_eu_contribution": 0},
    "223": {"pic": "223", "db_id": "IN-0002", "total_eu_contribution": 0},
    "333": {"pic": "333", "db_id": "IN-0003", "total_eu_contribution": 0},
    "444": {"pic": "444", "db_id": "IN-0004", "total_eu_contribution": 0},
    "555": {"pic": "555", "db_id": "IN-0005", "total_eu_contribution": 0},
    "666": {"pic": "666", "db_id": "IN-0006", "total_eu_contribution": 0},
    "777": {"pic": "777", "db_id": "IN-0007", "total_eu_contribution": 0},
    "901": {"pic": "901", "db_id": "IN-0009", "total_eu_contribution": 0},
    "902": {"pic": "902", "db_id": "IN-0010", "total_eu_contribution": 0},
    "903": {"pic": "903", "db_id": "IN-0011", "total_eu_contribution": 0},
    "999": {"pic": "999", "db_id": None, "total_eu_contribution": 0},
}}
FAKE_RAW = {"_generated_at": "2026-12-10", "_total_calls": 3, "calls": {
    "CALL-A": {"identifier": "CALL-A", "_projects_fetched_at": "2026-12-10T06:00:00+00:00", "projects": [
        raw_project("1001", [row("111", "coordinator", "100.00"), row("222", "participant", "250.5"),
                             row("333", "thirdParty", "300"), row("999", "participant", "1")])]},
    "CALL-B": {"identifier": "CALL-B", "_projects_fetched_at": "2026-12-10T06:01:00+00:00", "projects": [
        raw_project("1002", [row("111", "participant", "83437.64"), row("111", "participant", "772175"),
                             row("222", "participant", "0.1"), row("223", "participant", "0.2"),
                             row("555", "participant", "1"), row("555", "coordinator", "2"),
                             row("666", "participant", "6")],
                    status="Ended", end_date="2026-03-31T00:00:00.000+0200", overall_budget="600.5",
                    eu_contribution="400.00",
                    objective="New objective text, long enough to be a valid one, with more than sixty chars.")]},
    "CALL-C": {"identifier": "CALL-C", "_projects_fetched_at": "2026-12-10T06:02:00+00:00", "projects": [
        raw_project("1004", [row("777", "participant", "9.5"), row("901", "", "3.5"),
                             row("902", "participant", "4"), row("902", "participant", None),
                             row("903", "participant", "5"), row("903", "participant", "abc")],
                    end_date="", objective=OBJ)]},
}}
ARCHIVE = {"calls": {"CALL-A": {"projects": [
    raw_project("1001", [row("111", "coordinator", "100"), row("222", "participant", "200"),
                         row("333", "participant", "300"), row("444", "participant", "436301.6")])]}}}


def leggi(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def scrivi(p, data):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def md5(p):
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def find_rel(db, s, t):
    return next(r for r in db["relationships"] if r["source"] == s and r["target"] == t)


def ent(db, eid):
    return next(e for e in db["entities"] if e["id"] == eid)


class TestPatchEdfParticipation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        self.db, self.orgs, self.raw, self.arch = (os.path.join(d, n) for n in
                                                   ("database.json", "edf_orgs.json", "edf_calls.json", "arch.json"))
        scrivi(self.db, FAKE_DB)
        scrivi(self.orgs, FAKE_ORGS)
        scrivi(self.raw, FAKE_RAW)
        scrivi(self.arch, ARCHIVE)
        self.real = [os.path.join(ROOT, "docs", "data", "database.json"), os.path.join(ROOT, "rawdata", "edf_calls.json")]
        self.real_md5 = [md5(p) for p in self.real if os.path.exists(p)]

    def tearDown(self):
        self.assertEqual(self.real_md5, [md5(p) for p in self.real if os.path.exists(p)], "real data touched")
        self.tmp.cleanup()

    def run_patch(self, *args):
        cmd = [sys.executable, "-B", "-I", PATCH, "--db", self.db, "--edf-orgs", self.orgs, "--raw", self.raw]
        p = subprocess.run(cmd + list(args), capture_output=True, text=True, cwd=self.tmp.name)
        return p.returncode, p.stdout + p.stderr

    def apply(self, *extra):
        code, out = self.run_patch(*extra, "--why", "Test reason.", "--apply")
        self.assertEqual(code, 0, out)
        return out, leggi(self.db)

    def test_dry_run_writes_nothing(self):
        before = md5(self.db)
        code, out = self.run_patch()
        self.assertEqual(code, 0, out)
        self.assertIn("DRY-RUN: nothing written", out)
        self.assertEqual(before, md5(self.db))

    def test_apply_needs_why(self):
        before = md5(self.db)
        code, out = self.run_patch("--apply")
        self.assertNotEqual(code, 0)
        self.assertIn("--apply needs --why", out)
        self.assertEqual(before, md5(self.db))

    def test_relationships(self):
        out, db = self.apply()
        self.assertEqual(find_rel(db, "IN-0001", "EDF-0001")["eu_contribution"], 100.0)   # format only
        self.assertEqual(find_rel(db, "IN-0002", "EDF-0001")["eu_contribution"], 250.5)
        self.assertEqual(find_rel(db, "IN-0003", "EDF-0001")["role"], "thirdParty")
        self.assertEqual(find_rel(db, "IN-0003", "EDF-0001")["eu_contribution"], 300.0)
        self.assertEqual(find_rel(db, "IN-0001", "EDF-0002")["eu_contribution"], 855612.64)  # rounded sum
        self.assertEqual(find_rel(db, "IN-0002", "EDF-0002")["eu_contribution"], 0.3)        # two PICs, rounded
        self.assertEqual(find_rel(db, "IN-0007", "EDF-0004")["eu_contribution"], 9.5)
        # refused: untouched, the rest of the same project applied
        for s, t, v in (("IN-0004", "EDF-0001", 436301.6), ("IN-0005", "EDF-0002", 1.0),
                        ("IN-0006", "EDF-0002", 5.0), ("IN-0001", "EDF-0003", 7.0)):
            self.assertEqual(find_rel(db, s, t)["eu_contribution"], v)
        self.assertIn("REFUSED IN-0004 -> EDF-0001: no row", out)
        self.assertIn("REFUSED IN-0005 -> EDF-0002: raw rows have different roles: coordinator, participant", out)
        self.assertIn("REFUSED IN-0006 -> EDF-0002: source card is retired", out)
        self.assertIn("REFUSED EDF-0003: project 1003", out)
        # no relationship created or removed, other types untouched
        self.assertEqual(len(db["relationships"]), len(FAKE_DB["relationships"]))
        self.assertEqual(db["relationships"][-1], FAKE_DB["relationships"][-1])
        self.assertEqual(db["_updated"], ent(db, "IN-0001")["history"][-1]["date"])

    def test_project_fields(self):
        out, db = self.apply()
        s1 = ent(db, "EDF-0001")["sources"]["edf_project"]
        self.assertEqual(s1, FAKE_DB["entities"][8]["sources"]["edf_project"])  # format / whitespace only
        self.assertEqual(ent(db, "EDF-0001")["history"], FAKE_DB["entities"][8]["history"])
        s2 = ent(db, "EDF-0002")["sources"]["edf_project"]
        self.assertEqual((s2["status"], s2["end_date"], s2["overall_budget"], s2["eu_contribution"]),
                         ("Ended", "2026-03-31", 600.5, 400.0))  # 400.0 vs "400.00": format only; numbers (PR #200, point 6)
        self.assertTrue(s2["objective"].startswith("New objective text"))
        s4 = ent(db, "EDF-0004")["sources"]["edf_project"]
        self.assertNotIn("objective", s4)                    # patch_edf_objectives.py adds it, not this tool
        self.assertEqual(s4["end_date"], "2026-12-31")       # empty raw value: kept
        self.assertIn("REFUSED EDF-0004 end_date: raw value is empty", out)
        fields = [h["field"] for h in ent(db, "EDF-0002")["history"][1:]]
        self.assertEqual(fields, ["sources.edf_project.status", "sources.edf_project.end_date",
                                  "sources.edf_project.overall_budget", "sources.edf_project.objective"])

    def test_project_amounts_numbers(self):
        # PR #200, point 6: a changed amount is written as a number; a raw amount that is not a number is
        # refused; an empty amount on a card not yet converted ("") and empty in the raw file is not a change
        db0 = copy.deepcopy(FAKE_DB)
        ent(db0, "EDF-0001")["sources"]["edf_project"].update(overall_budget="", eu_contribution="900000")
        scrivi(self.db, db0)
        raw = copy.deepcopy(FAKE_RAW)
        raw["calls"]["CALL-A"]["projects"][0].update(overall_budget="", eu_contribution="1,000,000")
        scrivi(self.raw, raw)
        out, db = self.apply("--ids", "EDF-0001")
        s1 = ent(db, "EDF-0001")["sources"]["edf_project"]
        self.assertEqual((s1["overall_budget"], s1["eu_contribution"]), ("", "900000"))
        self.assertIn("REFUSED EDF-0001 eu_contribution: raw value '1,000,000' is not a number", out)
        self.assertNotIn("EDF-0001 overall_budget", out)
        raw["calls"]["CALL-A"]["projects"][0].update(eu_contribution="950000.5")
        scrivi(self.raw, raw)
        out, db = self.apply("--ids", "EDF-0001")
        self.assertEqual(ent(db, "EDF-0001")["sources"]["edf_project"]["eu_contribution"], 950000.5)
        h = ent(db, "EDF-0001")["history"][-1]
        self.assertEqual((h["field"], h["old"], h["new"]), ("sources.edf_project.eu_contribution", "900000", 950000.5))

    def test_history_and_validation(self):
        _, db = self.apply()
        e = ent(db, "IN-0001")
        self.assertEqual(e["history"][0], FAKE_DB["entities"][0]["history"][0])  # append-only
        h = e["history"][-1]
        self.assertEqual((h["field"], h["old"], h["new"]), ("relationships.eu_contribution", 83437.64, 855612.64))
        self.assertEqual(h["relationship"], {"source": "IN-0001", "target": "EDF-0002", "type": "edf_participation"})
        self.assertEqual((h["raw_file"], h["raw_md5"], h["call_id"], h["projects_fetched_at"]),
                         ("edf_calls.json", md5(self.raw), "CALL-B", "2026-12-10T06:01:00+00:00"))
        self.assertIn("sum of 2 rows", h["description"])
        self.assertTrue(h["description"].endswith("Test reason."))
        self.assertEqual(len(e["history"]), 2)  # the EDF-0001 amount was format only
        v = e["validation"]
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0]["status"], "edf_participation_updated")
        # one validation entry per changed card, none on untouched cards
        self.assertEqual(len(ent(db, "EDF-0002")["validation"]), 1)
        for eid in ("IN-0004", "IN-0005", "IN-0006", "EDF-0001", "EDF-0003"):
            self.assertEqual(ent(db, eid), next(x for x in FAKE_DB["entities"] if x["id"] == eid), eid)

    def test_second_run_changes_nothing(self):
        self.apply()
        before = md5(self.db)
        code, out = self.run_patch("--why", "Again.", "--apply")
        self.assertEqual(code, 0, out)
        self.assertIn("Nothing to do.", out)
        self.assertEqual(before, md5(self.db))

    def test_ids_project_and_pair(self):
        _, db = self.apply("--ids", "EDF-0004")
        self.assertEqual(find_rel(db, "IN-0007", "EDF-0004")["eu_contribution"], 9.5)
        self.assertEqual(find_rel(db, "IN-0002", "EDF-0001")["eu_contribution"], 200.0)
        scrivi(self.db, FAKE_DB)
        out, db = self.apply("--ids", "IN-0002:EDF-0002")
        self.assertEqual(find_rel(db, "IN-0002", "EDF-0002")["eu_contribution"], 0.3)
        self.assertEqual(find_rel(db, "IN-0001", "EDF-0002")["eu_contribution"], 83437.64)
        self.assertEqual(ent(db, "EDF-0002")["sources"], FAKE_DB["entities"][9]["sources"])  # pair: no project fields
        self.assertNotIn("IN-0005", out)

    def test_ids_errors(self):
        before = md5(self.db)
        for ids, msg in (("EDF-0099", "is not an edf_project card"), ("IN-0001", "expected EDF-NNNN"),
                         ("IN-0004:EDF-0002", "no edf_participation relationship"), ("IN-0099:EDF-0001", "does not exist")):
            code, out = self.run_patch("--ids", ids, "--why", "x", "--apply")
            self.assertNotEqual(code, 0, ids)
            self.assertIn(msg, out, ids)
        self.assertEqual(before, md5(self.db))

    def test_fetch_report_with_errors_refused(self):
        raw = copy.deepcopy(FAKE_RAW)
        raw["_fetch_report"] = {"phase1_errors": [], "calls_with_errors": {"CALL-A": "HTTP 500"}}
        scrivi(self.raw, raw)
        before = md5(self.db)
        code, out = self.run_patch("--why", "x", "--apply")
        self.assertNotEqual(code, 0)
        self.assertIn("failed requests", out)
        self.assertEqual(before, md5(self.db))
        raw["_fetch_report"] = {"phase1_errors": [], "calls_with_errors": {}}
        scrivi(self.raw, raw)
        self.apply()

    def test_report_csv(self):
        rep = os.path.join(self.tmp.name, "report.csv")
        code, out = self.run_patch("--archive", self.arch, "--report", rep)
        self.assertEqual(code, 0, out)
        with open(rep, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        by = {(r["card"], r["project"], r["field"]): r for r in rows}
        self.assertEqual(by[("IN-0002", "EDF-0001", "eu_contribution")]["relation_to_archive"], "archive=DB")
        self.assertEqual(by[("IN-0003", "EDF-0001", "role")]["relation_to_archive"], "archive=DB")
        self.assertEqual(by[("IN-0001", "EDF-0002", "eu_contribution")]["relation_to_archive"], "no row in archive")
        self.assertEqual(by[("IN-0004", "EDF-0001", "relationship")]["outcome"], "refused: no raw row")

    def test_empty_role_and_rows_without_amount(self):
        # review of Mammolo, notes 1 and 2: refused with a message, values kept, the rest applied
        out, db = self.apply()
        self.assertEqual((find_rel(db, "IN-0009", "EDF-0004")["role"],
                          find_rel(db, "IN-0009", "EDF-0004")["eu_contribution"]), ("coordinator", 3.0))
        self.assertIn("REFUSED IN-0009 -> EDF-0004: a raw row has an empty role; kept 'coordinator'", out)
        self.assertEqual(find_rel(db, "IN-0010", "EDF-0004")["eu_contribution"], 4.0)
        self.assertIn("REFUSED IN-0010 -> EDF-0004: 2 raw rows to sum, but some have no numeric eu_contribution "
                      "(PIC 902 None); kept 4.0", out)
        self.assertEqual(find_rel(db, "IN-0011", "EDF-0004")["eu_contribution"], 5.0)
        self.assertIn("REFUSED IN-0011 -> EDF-0004: 2 raw rows to sum, but some have no numeric eu_contribution "
                      "(PIC 903 'abc'); kept 5.0", out)
        self.assertEqual(find_rel(db, "IN-0007", "EDF-0004")["eu_contribution"], 9.5)  # same project, applied
        for eid in ("IN-0009", "IN-0010", "IN-0011"):
            self.assertEqual(ent(db, eid), next(x for x in FAKE_DB["entities"] if x["id"] == eid), eid)

    def test_validate_passes(self):
        self.apply()
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout[-2000:])
        self.assertIn("VALIDATION PASSED", p.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=1)
