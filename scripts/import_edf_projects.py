#!/usr/bin/env python3
"""
import_edf_projects.py — Creates EDF-NNNN project entities and edf_participation
relationships from rawdata/edf_calls.json.

Source data:
  rawdata/edf_calls.json  — calls, projects, participant slots
  docs/data/edf_orgs.json      — PIC→db_id crosswalk for EDF orgs

Output (written to docs/data/database.json):
  - EDF-NNNN entities  (type: edf_project, includes objective when available)
  - edf_participation relationships  (source=db_id, target=EDF-NNNN)

Re-run safe: skips existing EDF-NNNN entities and duplicate relationships.
Rows of one project whose PICs lead to the same card (the same PIC twice, or two
PICs of one card in edf_orgs.json) make one relationship with the summed
eu_contribution; rows with different roles, a row with an empty role ("" or None;
a missing `role` key still means "participant"), or several rows one of which has
no numeric eu_contribution, are skipped with a warning (2026-12-10). A single row without a
numeric eu_contribution is skipped with a warning too: until 2026-12-12 it made a relationship
with eu_contribution null, which check [13] of validate.py refuses.
Existing relationships and project fields are not updated here: see
scripts/patch_edf_participation.py.
The name of a new project is the raw `title` with its spaces normalised (clean_spaces: line breaks,
tabs, U+00A0/U+202F and double spaces -> one space, U+200B/U+FEFF removed, ends stripped; 2026-12-11).
Names of existing projects are not rewritten.
Project amounts (`overall_budget`, `eu_contribution` of sources.edf_project) are written as numbers, an empty
raw value as null (PR #200, point 6; until then the raw strings; cards made before: patch_edf_amounts.py).
Amounts are read with the rule of scripts/edf_amounts.py (2026-12-12): plain ASCII decimals and finite,
non-negative JSON numbers only. Until then float() also read "NaN", "inf", "1e6", "1_000", " 5 ", "-5" and
non-ASCII digits; now such a value is not a number (a warning, as for "abc").

Usage:
  python3 scripts/import_edf_projects.py            # dry run: prints what it would do, writes nothing
  python3 scripts/import_edf_projects.py --apply    # writes docs/data/database.json
Until 2026-12-11 the script wrote on every run and ignored its arguments (a `--help` made the import on
2026-12-10): now --help only prints, unknown arguments are an error, and only --apply writes.
"""

import argparse
import json
import os
import re
import sys
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
from edf_amounts import amount_or_reason, is_finite_amount  # noqa: E402  (one rule for EDF amounts, 2026-12-12)
DB_PATH = os.path.join(BASE, "docs", "data", "database.json")
EDF_CALLS_PATH = os.path.join(BASE, "rawdata", "edf_calls.json")
EDF_ORGS_PATH = os.path.join(BASE, "docs", "data", "edf_orgs.json")

TODAY = date.today().isoformat()


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def next_edf_id(existing_ids: set[str]) -> str:
    nums = []
    for eid in existing_ids:
        if eid.startswith("EDF-"):
            try:
                nums.append(int(eid[4:]))
            except ValueError:
                pass
    n = max(nums) + 1 if nums else 1
    return f"EDF-{n:04d}"


# Zero-width characters are removed, not turned into a space (U+200B zero width space, U+FEFF BOM).
_ZERO_WIDTH = re.compile("[\u200b\ufeff]")


def clean_spaces(text):
    """Normalise the spaces of a raw text, letters and case untouched (2026-12-11).

    Line breaks, tabs and special spaces (U+00A0, U+202F, any Unicode space) become one space;
    zero-width characters (U+200B, U+FEFF) are removed; runs of spaces become one; ends are stripped.
    Seven raw EDF titles had such characters (fixed on the cards by PR #248). Non-strings are returned as is.
    """
    if not isinstance(text, str):
        return text
    return re.sub(r"\s+", " ", _ZERO_WIDTH.sub("", text)).strip()


SKIP_OBJECTIVE_PATTERNS ={"n/a", "not provided", "restricted", "included in part b"}


def is_valid_objective(text: str) -> bool:
    if not text or len(text) < 60:
        return False
    # Only check skip patterns on short texts — they are placeholder phrases,
    # not words that can legitimately appear inside a long paragraph.
    if len(text) < 200:
        low = text.lower()
        if any(p in low for p in SKIP_OBJECTIVE_PATTERNS):
            return False
    return True


def project_amount(project: dict, field: str):
    """Project amount as a number (PR #200, point 6): the raw string -> float, empty -> None.
    A value that is not a plain amount (rule of edf_amounts.py, 2026-12-12: no NaN, inf, exponents, signs,
    blanks, non-ASCII digits) becomes None with a warning (the raw file keeps it)."""
    value = project.get(field)
    number, reason = amount_or_reason(value)
    if reason:
        print(f"  WARN: project {project.get('project_id')} {field} {value!r} is not a number ({reason})"
              f" — written as null")
    return number


def make_edf_entity(edf_id: str, project: dict, call_key: str, call_title: str, objective: str | None) -> dict:
    start = project.get("start_date", "") or ""
    end = project.get("end_date", "") or ""
    edf_src = {
        "project_id": project.get("project_id"),
        "acronym": project.get("acronym"),
        "call_id": call_key,
        "call_title": call_title,
        "status": project.get("status"),
        "start_date": start[:10] if start else None,
        "end_date": end[:10] if end else None,
        "overall_budget": project_amount(project, "overall_budget"),
        "eu_contribution": project_amount(project, "eu_contribution"),
        "url": project.get("url"),
        "type_of_action": project.get("type_of_action"),
    }
    if objective:
        edf_src["objective"] = objective
    return {
        "id": edf_id,
        "type": "edf_project",
        "name": clean_spaces(project.get("title", edf_id)),
        "roles": [],
        "sector": None,
        "wikidata_id": None,
        "sources": {
            "edf_project": edf_src
        },
        "history": [
            {
                "date": TODAY,
                "action": "created",
                "source": "edf_calls.json",
                "author": "import_edf_projects.py",
                "note": f"EDF project {project.get('acronym', project.get('project_id'))} "
                        f"from call {call_key}",
            }
        ],
        "validation": [],
        "tags": [],
    }


def make_rel(db_id: str, edf_id: str, role: str, eu_contribution) -> dict:
    return {
        "source": db_id,
        "target": edf_id,
        "type": "edf_participation",
        "role": role,
        "eu_contribution": eu_contribution,
        "created_at": TODAY,
    }


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Create EDF-NNNN project entities and edf_participation relationships in "
                    "docs/data/database.json from rawdata/edf_calls.json and docs/data/edf_orgs.json. "
                    "Without --apply it is a dry run: it prints what it would do and writes nothing.")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="write docs/data/database.json")
    g.add_argument("--dry-run", action="store_true",
                   help="print what would change, write nothing (the default; kept for old commands)")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    dry_run = not args.apply
    db = load_json(DB_PATH)
    edf_calls_data = load_json(EDF_CALLS_PATH)
    edf_orgs_data = load_json(EDF_ORGS_PATH)

    calls = edf_calls_data["calls"]
    orgs = edf_orgs_data["orgs"]

    # Build project_id → objective index
    obj_map: dict[str, str] = {}
    for call in calls.values():
        for proj in call.get("projects") or []:
            if not isinstance(proj, dict):
                continue
            pid = proj.get("project_id")
            obj = (proj.get("objective") or "").strip()
            if pid and is_valid_objective(obj):
                obj_map[pid] = obj

    entities: list = db["entities"]
    relationships: list = db["relationships"]

    # Index existing state
    existing_entity_ids: set[str] = {e["id"] for e in entities}
    existing_rels: set[tuple] = {
        (r.get("source"), r.get("target"), r.get("type"))
        for r in relationships
    }

    # Index project_id → EDF-NNNN (for re-run safety)
    existing_project_ids: dict[str, str] = {}
    for e in entities:
        if e.get("type") == "edf_project":
            proj_src = (e.get("sources") or {}).get("edf_project") or {}
            pid = proj_src.get("project_id")
            if pid:
                existing_project_ids[pid] = e["id"]

    new_entities: list[dict] = []
    new_rels: list[dict] = []
    skipped_entities = 0
    skipped_rels = 0
    missing_pic = 0
    summed_rels = 0
    role_conflicts = 0
    amount_gaps = 0
    empty_roles = 0

    for call_key, call in calls.items():
        projects = call.get("projects") or []
        call_title = call.get("title", "")

        for project in projects:
            project_id = project.get("project_id")

            # Find or create EDF entity for this project
            if project_id in existing_project_ids:
                edf_id = existing_project_ids[project_id]
                skipped_entities += 1
            else:
                all_ids = existing_entity_ids | {e["id"] for e in new_entities}
                edf_id = next_edf_id(all_ids)
                entity = make_edf_entity(edf_id, project, call_key, call_title, obj_map.get(project_id))
                new_entities.append(entity)
                existing_project_ids[project_id] = edf_id
                existing_entity_ids.add(edf_id)

            # Rows of this project grouped by card: the same PIC twice, or two PICs whose
            # edf_orgs.json db_id is the same card, give ONE relationship with the summed
            # eu_contribution (until 2026-12-10 the first row won and the others were lost).
            grouped: dict[str, list] = {}
            for participant in project.get("participants") or []:
                pic = str(participant.get("pic", ""))
                if pic not in orgs:
                    missing_pic += 1
                    print(f"  WARN: PIC {pic} ({participant.get('organization_name')}) "
                          f"not in edf_orgs — skipping")
                    continue

                db_id = orgs[pic].get("db_id")
                if not db_id:
                    missing_pic += 1
                    print(f"  WARN: PIC {pic} ({participant.get('organization_name')}) "
                          f"has no db_id — skipping")
                    continue
                grouped.setdefault(db_id, []).append(participant)

            for db_id, rows in grouped.items():
                rel_key = (db_id, edf_id, "edf_participation")
                if rel_key in existing_rels:
                    # Existing relationships are never changed here: patch_edf_participation.py
                    skipped_rels += 1
                    continue

                # An empty role ("" or None, key present) is not a role: no relationship, a warning.
                # A missing `role` key still means "participant", as before.
                if any("role" in r and not str(r["role"] or "").strip() for r in rows):
                    empty_roles += 1
                    print(f"  WARN: {db_id} in {edf_id} ({project.get('acronym')}): "
                          f"a row has an empty role {[r.get('role') for r in rows]} — skipping")
                    continue
                roles = {r.get("role", "participant") for r in rows}
                if len(roles) > 1:
                    role_conflicts += 1
                    print(f"  WARN: {db_id} in {edf_id} ({project.get('acronym')}): "
                          f"{len(rows)} rows with different roles {sorted(roles)} — skipping")
                    continue
                role = roles.pop()

                amounts, reasons = [], []
                for r in rows:
                    # rule of edf_amounts.py (2026-12-12): empty -> None; "NaN", "inf", "1e6", "-5", " 5 ",
                    # non-ASCII digits -> None with the reason (until then float() accepted them)
                    eu_contrib, reason = amount_or_reason(r.get("eu_contribution"))
                    if reason:
                        reasons.append(f"PIC {r.get('pic')}: {reason}")
                    if eu_contrib is not None:
                        amounts.append(eu_contrib)
                if len(amounts) < len(rows):
                    # A row without a numeric amount is not dropped silently from a sum, and a single
                    # one does not make a relationship with eu_contribution null (check [13], 2026-12-12).
                    amount_gaps += 1
                    bad = ", ".join(f"PIC {r.get('pic')} {r.get('eu_contribution')!r}" for r in rows)
                    what = f"{len(rows)} rows to sum, some" if len(rows) > 1 else "1 row"
                    print(f"  WARN: {db_id} in {edf_id} ({project.get('acronym')}): "
                          f"{what} without a numeric eu_contribution ({bad}) — skipping")
                    for reason in reasons:
                        print(f"        not a number: {reason}")
                    continue
                if len(rows) == 1:
                    eu_contrib = amounts[0]
                else:
                    eu_contrib = round(sum(amounts), 2)
                    if not is_finite_amount(eu_contrib):
                        # valid amounts whose sum overflows: not a number, never Infinity in the file
                        amount_gaps += 1
                        bad = ", ".join(f"PIC {r.get('pic')} {r.get('eu_contribution')!r}" for r in rows)
                        print(f"  WARN: {db_id} in {edf_id} ({project.get('acronym')}): "
                              f"{len(rows)} rows to sum, the sum is not a finite number ({bad}) — skipping")
                        continue
                    summed_rels += 1
                    pics = ", ".join(sorted({str(r.get("pic")) for r in rows}))
                    print(f"  INFO: {db_id} in {edf_id} ({project.get('acronym')}): "
                          f"{len(rows)} rows summed (PIC {pics}) -> {eu_contrib}")

                rel = make_rel(db_id, edf_id, role, eu_contrib)
                new_rels.append(rel)
                existing_rels.add(rel_key)

    print(f"\nSummary:")
    print(f"  New EDF project entities:      {len(new_entities)}")
    print(f"  Skipped (already exist):       {skipped_entities}")
    print(f"  New edf_participation rels:    {len(new_rels)}")
    print(f"  Skipped rels (duplicate):      {skipped_rels}")
    print(f"  Missing PIC / no db_id:        {missing_pic}")
    print(f"  Rels from several rows (sum):  {summed_rels}")
    print(f"  Skipped (rows, different role): {role_conflicts}")
    print(f"  Skipped (rows, missing amount): {amount_gaps}")
    print(f"  Skipped (rows, empty role):     {empty_roles}")

    if dry_run:
        print("\n[DRY RUN] No changes written (use --apply to write).")
        return

    entities.extend(new_entities)
    relationships.extend(new_rels)
    db["_updated"] = TODAY

    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

    print(f"\nWrote {DB_PATH}")
    print(f"  Total entities:      {len(entities)}")
    print(f"  Total relationships: {len(relationships)}")
    print("\nNext step: python3 scripts/validate.py")


if __name__ == "__main__":
    main()
