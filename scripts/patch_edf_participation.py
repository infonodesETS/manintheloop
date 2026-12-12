#!/usr/bin/env python3
"""
patch_edf_participation.py - bring existing EDF data in database.json in line with the raw EDF file.

`import_edf_projects.py` only creates: it skips projects and relationships that already exist, so an amount
or a project date changed on the EU portal never reaches the database (diagnosis of 2026-12-09/10,
work/agenti-2026-12-10/dotto3/PROPOSTA.md, section 4). This tool updates, never creates or removes:

  - every existing `edf_participation` relationship gets `eu_contribution` = the sum of the raw rows of that
    project whose PIC points to the relationship's source card in edf_orgs.json (the same PIC twice, or two
    PICs of the same card, are summed), and `role` = the role of those rows;
  - the project card (`EDF-NNNN`, `sources.edf_project`) gets `status`, `start_date`, `end_date`,
    `overall_budget`, `eu_contribution`, `objective` from the raw project.

Refused (listed in the report, nothing written for them; the rest is applied):
  - a relationship with no row in the raw project (e.g. IN-0775 -> EDF-0006 after the 2026-12-10 fetch);
  - a relationship whose rows have different roles, or a row with an empty role;
  - a relationship with several rows where one has no numeric eu_contribution (not dropped from the sum);
  - a relationship whose source card, or a project card, is retired (`entity_retired`);
  - a project card whose project_id is not in the raw file (its relationships too);
  - a raw project field that is empty while the card has a value (data is not erased).
Not changed: differences of whitespace only (text fields), of number format only ("100" and "100.0"), an
`objective` the card does not have yet (that is patch_edf_objectives.py) or a raw objective that is a
placeholder. Raw rows of a card without a relationship are only counted: import_edf_projects.py creates them.
Project amounts (`overall_budget`, `eu_contribution`) are written as numbers (floats), like the relationship
amounts (PR #200, point 6; until then the raw strings); a raw amount that is not a number is refused.
Amounts are read with the rule of scripts/edf_amounts.py (2026-12-12): plain ASCII decimals and finite,
non-negative JSON numbers only ("NaN", "inf", "1e6", "1_000", " 5 ", "-5", non-ASCII digits are not numbers).

Each changed value gets one history[] entry on the card that holds it (the source card for a relationship,
the project card for a project field) with `old`, `new`, the raw file, its md5 and the call's
`_projects_fetched_at`; each changed card gets one validation[] entry `edf_participation_updated`.

Dry-run by default. Usage (from the repo root):
    python3 scripts/patch_edf_participation.py [--ids EDF-0055,IN-0828:EDF-0055 ...] [--report FILE.csv]
        [--archive OLD_RAW.json] [--db PATH] [--edf-orgs PATH] [--raw PATH]
    python3 scripts/patch_edf_participation.py ... --why "reason, in English" --apply
Then: python3 scripts/validate.py
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import OrderedDict, defaultdict
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
from edf_amounts import amount_or_reason, is_finite_amount  # noqa: E402  (one rule for EDF amounts, 2026-12-12)
DB_PATH = os.path.join(BASE, "docs", "data", "database.json")
EDF_ORGS_PATH = os.path.join(BASE, "docs", "data", "edf_orgs.json")
RAW_PATH = os.path.join(BASE, "rawdata", "edf_calls.json")

AUTHOR = "patch_edf_participation.py"
STATUS = "edf_participation_updated"
TODAY = date.today().isoformat()

PROJECT_FIELDS = ("status", "start_date", "end_date", "overall_budget", "eu_contribution", "objective")
NUMBER_FIELDS = {"overall_budget", "eu_contribution"}
DATE_FIELDS = {"start_date", "end_date"}

# Same rule as import_edf_projects.py / patch_edf_objectives.py: placeholders are not objectives.
SKIP_OBJECTIVE_PATTERNS = {"n/a", "not provided", "restricted", "included in part b"}
EDF_ID_RE = re.compile(r"^EDF-\d{4}$")
PAIR_RE = re.compile(r"^([A-Z]+-\d{4}):(EDF-\d{4})$")


def is_valid_objective(text):
    if not text or len(text) < 60:
        return False
    if len(text) < 200 and any(p in text.lower() for p in SKIP_OBJECTIVE_PATTERNS):
        return False
    return True


def retired(entity):
    return any(h.get("action") == "entity_retired" for h in entity.get("history") or [])


def to_number(value):
    """Float for a raw amount (strings in the raw file), None when empty or not a number.
    Rule of edf_amounts.py (2026-12-12): plain ASCII decimals and finite, non-negative JSON numbers only;
    until then float() also read "NaN", "inf", "1e6", "1_000", " 5 ", "-5" and non-ASCII digits."""
    return amount_or_reason(value)[0]


def amount_reason(value):
    """Why a non-empty amount is not a number (None when it is a number or empty)."""
    return amount_or_reason(value)[1]


def squash(text):
    return re.sub(r"\s+", " ", text).strip() if isinstance(text, str) else text


def is_empty(value):
    return value is None or (isinstance(value, str) and not value.strip())


def raw_field_value(field, project):
    """The value import_edf_projects.py would store for this field (dates cut to YYYY-MM-DD)."""
    value = project.get(field)
    if field in DATE_FIELDS:
        return value[:10] if isinstance(value, str) and value.strip() else None
    if field == "objective":
        return value.strip() if isinstance(value, str) else value
    if field in NUMBER_FIELDS:
        return to_number(value)  # numbers since PR #200, point 6 (empty or not a number: None, refused below)
    return value


def same_value(field, old, new):
    if field in NUMBER_FIELDS:
        if is_empty(old) and is_empty(new):
            return True  # "" on a card not yet converted by patch_edf_amounts.py, null in the raw file
        a, b = to_number(old), to_number(new)
        if a is not None and b is not None:
            return round(a, 2) == round(b, 2)
    if isinstance(old, str) and isinstance(new, str):
        return squash(old) == squash(new)
    return old == new


def rel_label(rel):
    return "%s -> %s" % (rel["source"], rel["target"])


def repo_path(path):
    """Path written into history: relative to the repo when inside it, else the file name only
    (no personal absolute paths in database.json)."""
    full = os.path.abspath(path)
    if full.startswith(BASE + os.sep):
        return os.path.relpath(full, BASE)
    return os.path.basename(full)


def load_raw(path):
    with open(path, "rb") as f:
        blob = f.read()
    data = json.loads(blob.decode("utf-8"))
    report = data.get("_fetch_report")
    if isinstance(report, dict) and (report.get("phase1_errors") or report.get("calls_with_errors")):
        sys.exit("ERROR: %s has a _fetch_report with failed requests (phase1_errors / calls_with_errors): "
                 "its project lists may be incomplete. Fix the fetch first." % path)
    projects = {}
    for call_key, call in (data.get("calls") or {}).items():
        for proj in call.get("projects") or []:
            if not isinstance(proj, dict) or not proj.get("project_id"):
                continue
            pid = str(proj["project_id"])
            if pid in projects:
                sys.exit("ERROR: project_id %s appears twice in %s (calls %s and %s)."
                         % (pid, path, projects[pid][0], call_key))
            projects[pid] = (call_key, proj, call.get("_projects_fetched_at"))
    return projects, hashlib.md5(blob).hexdigest()


def parse_ids(values, by_id):
    """--ids: EDF-NNNN (the project and all its relationships) or CARD:EDF-NNNN (one relationship)."""
    projects, pairs = set(), set()
    for value in values or []:
        for item in value.split(","):
            item = item.strip()
            if not item:
                continue
            m = PAIR_RE.match(item)
            if m:
                pairs.add((m.group(1), m.group(2)))
                for eid in m.groups():
                    if eid not in by_id:
                        sys.exit("ERROR: --ids %s: %s does not exist." % (item, eid))
            elif EDF_ID_RE.match(item):
                if item not in by_id or by_id[item].get("type") != "edf_project":
                    sys.exit("ERROR: --ids %s is not an edf_project card." % item)
                projects.add(item)
            else:
                sys.exit("ERROR: --ids %r: expected EDF-NNNN or CARD:EDF-NNNN." % item)
    return projects, pairs


def main(argv=None):
    ap = argparse.ArgumentParser(description="Update existing edf_participation relationships and EDF project "
                                             "fields from the raw EDF file (dry-run by default).")
    ap.add_argument("--db", default=DB_PATH)
    ap.add_argument("--edf-orgs", default=EDF_ORGS_PATH)
    ap.add_argument("--raw", default=RAW_PATH, help="raw EDF file already adopted (default rawdata/edf_calls.json)")
    ap.add_argument("--ids", action="append",
                    help="EDF-NNNN or CARD:EDF-NNNN, comma-separated, repeatable (default: everything)")
    ap.add_argument("--archive", help="older raw file: only adds the column 'archive' to the report")
    ap.add_argument("--report", help="write the report of changes and refusals to this CSV file")
    ap.add_argument("--why", help="reason, in English (required with --apply)")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    if a.apply and not (a.why or "").strip():
        sys.exit("ERROR: --apply needs --why (reason, in English).")
    for p in (a.db, a.edf_orgs, a.raw) + ((a.archive,) if a.archive else ()):
        if not os.path.isfile(p):
            sys.exit("ERROR: file not found: %s" % p)

    with open(a.db, encoding="utf-8") as f:
        db = json.load(f)
    with open(a.edf_orgs, encoding="utf-8") as f:
        orgs = json.load(f).get("orgs") or {}
    raw, raw_md5 = load_raw(a.raw)
    archive = load_raw(a.archive)[0] if a.archive else None
    raw_name = repo_path(a.raw)

    by_id = {e["id"]: e for e in db["entities"]}
    only_projects, only_pairs = parse_ids(a.ids, by_id)
    scoped = bool(only_projects or only_pairs)
    rels = [r for r in db["relationships"] if r.get("type") == "edf_participation"]
    for pair in only_pairs:
        if not any((r["source"], r["target"]) == pair for r in rels):
            sys.exit("ERROR: --ids %s:%s: no edf_participation relationship." % pair)
    pic_to_card = {str(pic): o.get("db_id") for pic, o in orgs.items() if o.get("db_id")}

    def rows_by_card(project):
        grouped = defaultdict(list)
        for row in project.get("participants") or []:
            card = pic_to_card.get(str(row.get("pic", "")).strip())
            if card:
                grouped[card].append(row)
        return grouped

    def summed(rows):
        values = [to_number(x.get("eu_contribution")) for x in rows]
        values = [v for v in values if v is not None]
        if not values:
            return None
        return round(sum(values), 2) if len(rows) > 1 else values[0]

    changes = []   # dicts: card, kind, rel, field, old, new, project card, call
    refusals = []  # (what, reason)
    report_rows = []
    unlinked_rows = 0
    rels_by_target = defaultdict(list)
    for r in rels:
        rels_by_target[r["target"]].append(r)

    for proj_card in sorted(e["id"] for e in db["entities"] if e.get("type") == "edf_project"):
        pairs_here = {p for p in only_pairs if p[1] == proj_card}
        if scoped and proj_card not in only_projects and not pairs_here:
            continue
        pe = by_id[proj_card]
        src = (pe.get("sources") or {}).get("edf_project") or {}
        pid = str(src.get("project_id") or "")
        acronym = src.get("acronym") or ""
        my_rels = [r for r in rels_by_target.get(proj_card, [])
                   if proj_card in only_projects or not scoped or (r["source"], r["target"]) in pairs_here]
        if retired(pe):
            refusals.append((proj_card, "project card is retired"))
            continue
        if pid not in raw:
            refusals.append((proj_card, "project %s (%s) is not in the raw file; its %d relationships are not "
                                        "checked" % (pid or "?", acronym, len(my_rels))))
            continue
        call_key, project, fetched_at = raw[pid]
        grouped = rows_by_card(project)
        arch_grouped = rows_by_card(archive[pid][1]) if archive and pid in archive else None
        arch_project = archive[pid][1] if archive and pid in archive else None

        def archive_note(old, new, field, arch_value):
            if arch_project is None or arch_value is None:
                return "no row in archive"
            if same_value(field, old, arch_value):
                return "archive=DB"
            if same_value(field, new, arch_value):
                return "archive=raw"
            return "three values"

        for r in my_rels:
            card = by_id.get(r["source"])
            name = card.get("name", "") if card else ""
            if card is None or retired(card):
                refusals.append((rel_label(r), "source card is retired or missing"))
                continue
            rows = grouped.get(r["source"])
            if not rows:
                refusals.append((rel_label(r), "no row of %s (%s) in the raw file points to %s through edf_orgs.json"
                                 % (acronym, pid, r["source"])))
                report_rows.append([proj_card, pid, acronym, r["source"], name, "relationship", "", "", "", "",
                                    "refused: no raw row"])
                continue
            if any(is_empty(x.get("role")) for x in rows):
                # an empty raw role never overwrites the relationship's role (review of Mammolo, note 1)
                refusals.append((rel_label(r), "a raw row has an empty role; kept %r" % r.get("role")))
                report_rows.append([proj_card, pid, acronym, r["source"], name, "role", r.get("role"), "", "",
                                    "", "refused: empty raw role"])
                continue
            if len(rows) > 1 and any(to_number(x.get("eu_contribution")) is None for x in rows):
                # a row without a numeric amount is not dropped silently from a sum (Mammolo, note 2)
                bad = ", ".join("PIC %s %r" % (x.get("pic"), x.get("eu_contribution")) for x in rows
                                if to_number(x.get("eu_contribution")) is None)
                why_not = "; ".join("PIC %s: %s" % (x.get("pic"), amount_reason(x.get("eu_contribution")))
                                    for x in rows if amount_reason(x.get("eu_contribution")))
                refusals.append((rel_label(r), "%d raw rows to sum, but some have no numeric eu_contribution "
                                               "(%s); kept %r%s" % (len(rows), bad, r.get("eu_contribution"),
                                                                     " (%s)" % why_not if why_not else "")))
                report_rows.append([proj_card, pid, acronym, r["source"], name, "eu_contribution",
                                    r.get("eu_contribution"), "", "", "", "refused: row without amount in a sum"])
                continue
            roles = sorted({x.get("role") for x in rows})
            if len(roles) > 1:
                refusals.append((rel_label(r), "raw rows have different roles: %s" % ", ".join(roles)))
                report_rows.append([proj_card, pid, acronym, r["source"], name, "role", r.get("role"),
                                    "/".join(roles), "", "", "refused: different roles"])
                continue
            pics = sorted({str(x.get("pic")) for x in rows})
            new_values = {"eu_contribution": summed(rows), "role": roles[0]}
            if new_values["eu_contribution"] is not None and not is_finite_amount(new_values["eu_contribution"]):
                # valid amounts whose sum overflows: not a number, never Infinity in the file (2026-12-12)
                refusals.append((rel_label(r), "%d raw rows to sum, but the sum is not a finite number (%s); kept %r"
                                 % (len(rows), ", ".join("PIC %s %r" % (x.get("pic"), x.get("eu_contribution"))
                                                         for x in rows), r.get("eu_contribution"))))
                report_rows.append([proj_card, pid, acronym, r["source"], name, "eu_contribution",
                                    r.get("eu_contribution"), "", "", "", "refused: sum not finite"])
                continue
            arch_rows = arch_grouped.get(r["source"]) if arch_grouped is not None else None
            arch_values = {"eu_contribution": summed(arch_rows) if arch_rows else None,
                           "role": arch_rows[0].get("role") if arch_rows else None}
            for field in ("eu_contribution", "role"):
                old, new = r.get(field), new_values[field]
                if field == "eu_contribution":
                    if new is None:
                        why_not = "; ".join("PIC %s: %s" % (x.get("pic"), amount_reason(x.get("eu_contribution")))
                                            for x in rows if amount_reason(x.get("eu_contribution")))
                        if why_not:
                            # a raw amount that is not a number is never silent (2026-12-12)
                            refusals.append((rel_label(r), "raw eu_contribution is not a number (%s); kept %r"
                                             % (why_not, old)))
                            report_rows.append([proj_card, pid, acronym, r["source"], name, "eu_contribution",
                                                old, "", rows[0].get("eu_contribution"), "",
                                                "refused: raw value not a number"])
                        elif old is not None:
                            refusals.append((rel_label(r), "raw rows have no eu_contribution; kept %r" % old))
                        continue
                    if to_number(old) is not None and round(to_number(old), 2) == round(new, 2):
                        continue
                elif old == new:
                    continue
                note = archive_note(old, new, "eu_contribution" if field == "eu_contribution" else "role",
                                    arch_values[field]) if archive else ""
                changes.append({"card": r["source"], "kind": "relationship", "rel": r, "field": field,
                                "old": old, "new": new, "project": proj_card, "call": call_key,
                                "fetched_at": fetched_at, "pics": pics, "rows": len(rows)})
                report_rows.append([proj_card, pid, acronym, r["source"], name, field, old,
                                    arch_values[field] if arch_rows else "", new,
                                    note, "changed" + (" (%d raw rows summed)" % len(rows) if len(rows) > 1 else "")])
        unlinked_rows += sum(len(v) for k, v in grouped.items()
                             if k not in {r["source"] for r in rels_by_target.get(proj_card, [])})

        if scoped and proj_card not in only_projects:
            continue  # only single relationships were asked for this project
        for field in PROJECT_FIELDS:
            old = src.get(field)
            new = raw_field_value(field, project)
            if field == "objective":
                if is_empty(old) or not is_valid_objective(new or ""):
                    continue  # missing objective: patch_edf_objectives.py; placeholder: not an objective
            if same_value(field, old, new):
                continue
            if field in NUMBER_FIELDS and new is None and not is_empty(project.get(field)):
                refusals.append(("%s %s" % (proj_card, field),
                                 "raw value %r is not a number (%s); kept %r"
                                 % (project.get(field), amount_reason(project.get(field)), old)))
                report_rows.append([proj_card, pid, acronym, proj_card, pe.get("name", ""), field, old, "",
                                    project.get(field), "", "refused: raw value not a number"])
                continue
            if is_empty(new):
                refusals.append(("%s %s" % (proj_card, field), "raw value is empty; kept %r" % old))
                report_rows.append([proj_card, pid, acronym, proj_card, pe.get("name", ""), field, old, "", new, "",
                                    "refused: empty raw value"])
                continue
            note = ""
            arch_value = raw_field_value(field, arch_project) if arch_project is not None else None
            if archive:
                note = archive_note(old, new, field, arch_value)
            changes.append({"card": proj_card, "kind": "project", "rel": None, "field": field, "old": old,
                            "new": new, "project": proj_card, "call": call_key, "fetched_at": fetched_at})
            short = (lambda v: v[:80] if isinstance(v, str) else v)
            report_rows.append([proj_card, pid, acronym, proj_card, pe.get("name", ""), field, short(old),
                                short(arch_value) if arch_project is not None else "", short(new), note, "changed"])

    # ── report ──────────────────────────────────────────────────────────────
    n_rel = sum(1 for c in changes if c["kind"] == "relationship")
    n_rel_distinct = len({id(c["rel"]) for c in changes if c["kind"] == "relationship"})
    n_proj = sum(1 for c in changes if c["kind"] == "project")
    print("%s patch_edf_participation: raw %s (md5 %s)" % ("APPLY" if a.apply else "DRY-RUN", raw_name, raw_md5))
    for c in changes:
        if c["kind"] == "relationship":
            extra = " (%d rows summed, PIC %s)" % (c["rows"], ", ".join(c["pics"])) if c["rows"] > 1 else ""
            print("  rel  %-22s %-15s %r -> %r%s" % (rel_label(c["rel"]), c["field"], c["old"], c["new"], extra))
        else:
            fmt = (lambda v: (v[:60] + "...") if isinstance(v, str) and len(v) > 60 else v)
            print("  proj %-22s %-15s %r -> %r" % (c["project"], c["field"], fmt(c["old"]), fmt(c["new"])))
    for what, reason in refusals:
        print("  REFUSED %s: %s" % (what, reason))
    print("Relationships changed: %d (%d values) | project fields changed: %d | refused: %d | "
          "raw rows of cards without a relationship (import_edf_projects.py creates them): %d"
          % (n_rel_distinct, n_rel, n_proj, len(refusals), unlinked_rows))
    if a.report:
        with open(a.report, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["project", "project_id", "acronym", "card", "name", "field", "value_db", "value_archive",
                        "value_raw", "relation_to_archive", "outcome"])
            w.writerows(report_rows)
        print("Report: %s" % a.report)

    if not changes:
        print("Nothing to do.")
        return 0
    if not a.apply:
        print("DRY-RUN: nothing written (add --why \"...\" --apply).")
        return 0

    # ── apply ───────────────────────────────────────────────────────────────
    why = a.why.strip()
    per_card = OrderedDict()
    for c in changes:
        per_card.setdefault(c["card"], []).append(c)
    for card_id, items in per_card.items():
        card = by_id[card_id]
        for c in items:
            entry = {"date": TODAY, "source": raw_name, "author": AUTHOR}
            if c["kind"] == "relationship":
                c["rel"][c["field"]] = c["new"]
                entry.update({
                    "field": "relationships.%s" % c["field"],
                    "relationship": {"source": c["rel"]["source"], "target": c["rel"]["target"],
                                     "type": "edf_participation"},
                    "old": c["old"], "new": c["new"]})
                rows = "sum of %d rows" % c["rows"] if c["rows"] > 1 else "1 row"
                desc = ("edf_participation %s %s set to the raw value (%s, PIC %s)"
                        % (rel_label(c["rel"]), c["field"], rows, ", ".join(c["pics"])))
            else:
                by_id[card_id]["sources"]["edf_project"][c["field"]] = c["new"]
                entry.update({"field": "sources.edf_project.%s" % c["field"], "old": c["old"], "new": c["new"]})
                desc = "sources.edf_project.%s set to the raw value" % c["field"]
            entry.update({"raw_file": raw_name, "raw_md5": raw_md5, "call_id": c["call"],
                          "projects_fetched_at": c["fetched_at"],
                          "description": "%s (%s, call %s, projects fetched %s). %s"
                                         % (desc, raw_name, c["call"], c["fetched_at"], why)})
            card.setdefault("history", []).append(entry)
        n_r = sum(1 for c in items if c["kind"] == "relationship")
        n_p = len(items) - n_r
        parts = []
        if n_r:
            parts.append("%d edf_participation value(s) (%s)" % (n_r, ", ".join(sorted({c["project"] for c in items
                                                                                      if c["kind"] == "relationship"}))))
        if n_p:
            parts.append("%d sources.edf_project field(s)" % n_p)
        card.setdefault("validation", []).append({
            "status": STATUS,
            "description": "%s updated from %s (md5 %s); old values in history. %s"
                           % (" and ".join(parts), raw_name, raw_md5, why),
            "author": AUTHOR, "datestamp": TODAY})
    db["_updated"] = TODAY
    with open(a.db, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print("Wrote %s (%d cards). Next: python3 scripts/validate.py" % (a.db, len(per_card)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
