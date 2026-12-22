#!/usr/bin/env python3
"""
Automatic test, no network, of scripts/merge_entities.py with `confirmed_no_entry` validation entries (card searched
on Wikidata, no element found; 2026-12-12, review of Gambaro). Fake database and fake edf_orgs.json in a temporary
folder.

Checked:
  - loser with `confirmed_no_entry`, winner with a QID: the dry-run marks the entry `<-- SEGNALE` and prints a
    `SEGNALE:` line; --apply does not copy the entry to the winner, keeps it whole in
    preserved.loser_no_entry_entries_not_copied of the dedup_decision entry and in `absorbed`, leaves it on the
    retired loser; the other validation entries of the loser are copied as before; the result passes validate.py;
  - the same when the winner has no QID and adopts the loser's QID ("adottato dal perdente");
  - no QID on either card: the entry is copied with from_entity, as before, and no `SEGNALE:` line is printed;
  - winner with `confirmed_no_entry` that receives the loser's QID: `SEGNALE:` line; the winner's entry stays;
  - manual classifications in sources.infonodes (2026-12-20): `defence_tech` or `investor_category` different on the two
    cards: `DA DECIDERE a mano` line, the winner's value stays and the loser's is kept in `preserved`; a value only on
    the loser, or the same on both: no line; `defence_tech` on a loser merged into a card that cannot have it (not `IN-`,
    or not a company), or `investor_category` on a loser merged into a `PER-` card: line, not copied, kept in `preserved`. Every result passes validate.py, also with the retired
    loser that still carries the field.
  - (2026-12-22) a classification `null` (judgement withdrawn) on one card and a value on the other: `DA DECIDERE a mano`
    line, the value is the same as before (winner's, or loser's copied onto a null winner); absent and null: no line.
The real docs/data/database.json and docs/data/edf_orgs.json are never written (md5 checked before and after).

Usage (from the repo root):  python3 -B -I scripts/checks/test_merge_entities.py
(exit 0 if everything passes, 1 otherwise)
"""
import copy, hashlib, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPT = os.path.join(ROOT, "scripts", "merge_entities.py")
VALIDATE = os.path.join(ROOT, "scripts", "validate.py")
REAL_FILES = [os.path.join(ROOT, "docs", "data", "database.json"), os.path.join(ROOT, "docs", "data", "edf_orgs.json")]
NO_ENTRY = {"status": "confirmed_no_entry", "description": "No Wikidata entry found (test)", "author": "test",
            "datestamp": "2026-03-17"}
WHY = "Same legal entity imported twice (test)."


def card(eid, qid=None, no_entry=False):
    val = [{"status": "needs_review", "description": "test " + eid, "author": "test", "datestamp": "2026-04-01"}]
    if eid == "IN-0002":
        val.append({"status": "crunchbase_enriched", "description": "test", "author": "test",
                    "datestamp": "2026-04-02"})
    if no_entry:
        val.append(dict(NO_ENTRY))
    return {"id": eid, "name": "Card " + eid, "type": "company", "roles": ["manufacturer"], "wikidata_id": qid,
            "sector": None, "tags": [], "sources": {},
            "history": [{"date": "2026-04-01", "source": "manual", "author": "test", "field": "*", "old": None,
                         "new": None, "description": "created (test)"}],
            "validation": val}


def md5(p):
    if not os.path.exists(p):
        return None
    with open(p, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


class TestMergeNoEntry(unittest.TestCase):
    def setUp(self):
        self.real = {p: md5(p) for p in REAL_FILES}
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "database.json")
        self.eo = os.path.join(self.tmp.name, "edf_orgs.json")
        with open(self.eo, "w", encoding="utf-8") as f:
            json.dump({"orgs": {}}, f)

    def tearDown(self):
        for p, h in self.real.items():
            self.assertEqual(h, md5(p), "real file touched: %s" % p)
        self.tmp.cleanup()

    def write_db(self, winner, loser):
        with open(self.db, "w", encoding="utf-8") as f:
            json.dump({"_schema": "3.0", "_updated": "2026-01-01", "entities": [winner, loser],
                       "relationships": []}, f, ensure_ascii=False, indent=2)

    def run_merge(self, *extra):
        p = subprocess.run([sys.executable, "-B", "-I", SCRIPT, "IN-0001", "IN-0002", "--why", WHY,
                            "--db", self.db, "--edf-orgs", self.eo, *extra],
                           capture_output=True, text=True, cwd=self.tmp.name)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def apply(self):
        out = self.run_merge("--history-letta", "--apply")
        with open(self.db, encoding="utf-8") as f:
            db = json.load(f)
        ents = {e["id"]: e for e in db["entities"]}
        return out, ents["IN-0001"], ents["IN-0002"]

    def validate(self):
        p = subprocess.run([sys.executable, "-B", "-I", VALIDATE, self.db], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("VALIDATION PASSED", p.stdout)

    def check_not_copied(self, adopted):
        before = md5(self.db)
        out = self.run_merge()
        self.assertEqual(before, md5(self.db), "dry-run wrote the database")
        self.assertIn("| confirmed_no_entry | No Wikidata entry found (test)  <-- SEGNALE", out)
        self.assertIn("SEGNALE: il perdente IN-0002 ha 1 voci confirmed_no_entry", out)
        self.assertEqual("(adottato dal perdente)" in out, adopted, out)
        with open(self.db, encoding="utf-8") as f:
            loser_before = json.load(f)["entities"][1]
        out, w, l = self.apply()
        self.assertEqual(w["wikidata_id"], "Q42")
        self.assertNotIn("confirmed_no_entry", [v["status"] for v in w["validation"]])
        # the other validation entries of the loser are copied as before
        self.assertIn({"status": "crunchbase_enriched", "description": "test", "author": "test",
                       "datestamp": "2026-04-02", "from_entity": "IN-0002"}, w["validation"])
        dec = [h for h in w["history"] if h.get("action") == "dedup_decision"][-1]
        self.assertEqual(dec["preserved"]["loser_no_entry_entries_not_copied"], [NO_ENTRY])
        self.assertTrue(any("confirmed_no_entry" in x for x in dec["absorbed"]), dec["absorbed"])
        # the loser keeps its entry: only the two retirement entries are appended
        self.assertEqual(l["validation"][:-1], loser_before["validation"])
        self.assertEqual(l["validation"][-1]["status"], "retired")
        self.validate()

    def test_loser_no_entry_winner_has_qid(self):
        self.write_db(card("IN-0001", qid="Q42"), card("IN-0002", no_entry=True))
        self.check_not_copied(adopted=False)

    def test_loser_no_entry_qid_adopted_from_loser(self):
        self.write_db(card("IN-0001"), card("IN-0002", qid="Q42", no_entry=True))
        self.check_not_copied(adopted=True)

    def test_no_qid_entry_copied_as_before(self):
        self.write_db(card("IN-0001"), card("IN-0002", no_entry=True))
        out = self.run_merge()
        self.assertIn("<-- SEGNALE", out)
        self.assertNotIn("SEGNALE:", out)
        out, w, l = self.apply()
        self.assertIn(dict(NO_ENTRY, from_entity="IN-0002"), w["validation"])
        dec = [h for h in w["history"] if h.get("action") == "dedup_decision"][-1]
        self.assertNotIn("loser_no_entry_entries_not_copied", dec.get("preserved", {}))
        self.validate()

    def test_winner_no_entry_receives_qid(self):
        self.write_db(card("IN-0001", no_entry=True), card("IN-0002", qid="Q42"))
        out = self.run_merge()
        self.assertIn("SEGNALE: il vincitore IN-0001 ha una voce confirmed_no_entry e riceve dal perdente "
                      "il wikidata_id Q42", out)
        out, w, l = self.apply()
        self.assertEqual(w["wikidata_id"], "Q42")
        self.assertIn(NO_ENTRY, w["validation"])  # append-only: the winner's own entry stays
        self.validate()

    # manual classifications (2026-12-20)
    def merge(self, winner_inf, loser_inf, winner_id="IN-0001", **winner_fields):
        """Dry-run and --apply; returns the DA DECIDERE lines, the winner, the loser and `preserved`."""
        w, l = card("IN-0001"), card("IN-0002")
        w.update(winner_fields, id=winner_id)
        w["sources"]["infonodes"], l["sources"]["infonodes"] = winner_inf, loser_inf
        if any("investor_category" in (x or {}) for x in (winner_inf, loser_inf)):
            w["roles"], l["roles"] = ["investor"], ["investor"]
        self.write_db(w, l)
        cmd = [sys.executable, "-B", "-I", SCRIPT, winner_id, "IN-0002", "--why", WHY, "--db", self.db, "--edf-orgs", self.eo]
        out = []
        for extra in ([], ["--history-letta", "--apply"]):
            p = subprocess.run(cmd + extra, capture_output=True, text=True, cwd=self.tmp.name)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            out.append([x for x in p.stdout.splitlines() if "DA DECIDERE a mano: sources.infonodes." in x])
        self.assertEqual(out[0], out[1])
        with open(self.db, encoding="utf-8") as f:
            ents = {e["id"]: e for e in json.load(f)["entities"]}
        self.validate()
        dec = [h for h in ents[winner_id]["history"] if h.get("action") == "dedup_decision"][-1]
        self.assertEqual(ents["IN-0002"]["sources"]["infonodes"], loser_inf)   # the retired loser keeps its value
        return out[0], ents[winner_id], dec.get("preserved", {})

    def test_different_judgements(self):
        for field, a, b in (("defence_tech", "yes", "no"), ("investor_category", "bank", "public_body")):
            lines, w, preserved = self.merge({field: a}, {field: b})
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("sources.infonodes.%s: giudizi diversi ('%s' sul vincitore, '%s' sul perdente)" % (field, a, b), lines[0])
            self.assertEqual(w["sources"]["infonodes"][field], a)
            self.assertEqual(preserved["sources.infonodes"], {field: b})

    def test_no_line_when_nothing_to_decide(self):
        for winner_inf in (None, {"defence_tech": "no"}):
            lines, w, preserved = self.merge(winner_inf, {"defence_tech": "no"})
            self.assertEqual((lines, w["sources"]["infonodes"], preserved), ([], {"defence_tech": "no"}, {}))
        # the other fields keep the generic line only
        self.assertEqual(self.merge({"country": "Italy"}, {"country": "France"})[0], [])

    # judgement removed (null) on one card and present on the other (2026-12-22, review of Costacurta, point 3)
    def test_judgement_removed_on_winner(self):
        for field, val in (("defence_tech", "yes"), ("investor_category", "bank")):
            lines, w, preserved = self.merge({field: None}, {field: val})
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("sources.infonodes.%s: giudizio tolto sul vincitore (None), '%s' sul perdente: copiato quello "
                          "del perdente" % (field, val), lines[0])
            self.assertEqual(w["sources"]["infonodes"][field], val)   # same value as before the fix
            self.assertEqual(preserved, {})

    def test_judgement_removed_on_loser(self):
        for field, val in (("defence_tech", "no"), ("investor_category", "public_body")):
            lines, w, preserved = self.merge({field: val}, {field: None})
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("sources.infonodes.%s: giudizio tolto sul perdente (None), '%s' sul vincitore: tenuto quello "
                          "del vincitore" % (field, val), lines[0])
            self.assertEqual(w["sources"]["infonodes"][field], val)
            self.assertEqual(preserved, {})

    def test_absent_and_null_no_line(self):
        # absent and null are the same for the tools: no line, the field stays absent (or null)
        lines, w, preserved = self.merge({"country": "Italy"}, {"defence_tech": None})
        self.assertEqual((lines, w["sources"]["infonodes"], preserved), ([], {"country": "Italy"}, {}))
        lines, w, preserved = self.merge({"defence_tech": None}, {"defence_tech": None})
        self.assertEqual((lines, w["sources"]["infonodes"], preserved), ([], {"defence_tech": None}, {}))

    def test_winner_cannot_have_defence_tech(self):
        for k in ({"winner_id": "IV-0001", "type": "company", "roles": ["investor"]}, {"type": "institution"}):
            lines, w, preserved = self.merge(None, {"defence_tech": "yes", "country": "Italy"}, **k)
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("non puo avere il campo", lines[0])
            self.assertEqual(w["sources"]["infonodes"], {"country": "Italy"})
            self.assertEqual(preserved["sources.infonodes"], {"defence_tech": "yes"})

    def test_person_cannot_have_investor_category(self):
        lines, w, preserved = self.merge(None, {"investor_category": "bank"}, winner_id="PER-0001", type="person")
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("non puo avere il campo", lines[0])
        self.assertNotIn("investor_category", w["sources"]["infonodes"])
        self.assertEqual(preserved["sources.infonodes"], {"investor_category": "bank"})


if __name__ == "__main__":
    unittest.main(verbosity=1)
