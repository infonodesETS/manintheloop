"""
patch_edf_objectives.py — add sources.edf_project.objective to all EDF-NNNN entities.

Reads:  rawdata/edf_calls.json, docs/data/database.json
Writes: docs/data/database.json (sources.edf_project.objective + history[])
Safe:   skips entities that already have objective set

Usage:
  python3 scripts/patch_edf_objectives.py            # dry run: prints what it would do, writes nothing
  python3 scripts/patch_edf_objectives.py --apply    # writes docs/data/database.json
Until 2026-12-11 the script wrote on every run and ignored unknown arguments (also --help), and wrote the
database on one line: now --help only prints, unknown arguments are an error, only --apply writes, and the
database is written with indent=2 like the other scripts.
"""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent.parent
RAW  = ROOT / "rawdata" / "edf_calls.json"
DB   = ROOT / "docs" / "data" / "database.json"


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Add sources.edf_project.objective to EDF-NNNN entities of docs/data/database.json "
                    "that do not have it, from rawdata/edf_calls.json. Without --apply it is a dry run: "
                    "it prints what it would do and writes nothing.")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="write docs/data/database.json")
    g.add_argument("--dry-run", action="store_true",
                   help="print what would change, write nothing (the default; kept for old commands)")
    return p.parse_args(argv)


def main(argv=None):
    dry_run = not parse_args(argv).apply
    with open(RAW, encoding="utf-8") as f:
        raw = json.load(f)
    with open(DB, encoding="utf-8") as f:
        db = json.load(f)

    SKIP_PATTERNS = {"n/a", "not provided", "restricted", "included in part b"}

    def is_valid_objective(text: str) -> bool:
        if len(text) < 60:
            return False
        if len(text) < 200:
            low = text.lower()
            if any(p in low for p in SKIP_PATTERNS):
                return False
        return True

    # Build project_id → objective index
    obj_map: dict[str, str] = {}
    for call in raw["calls"].values():
        for proj in call.get("projects", []):
            if not isinstance(proj, dict):
                continue
            pid = proj.get("project_id")
            obj = proj.get("objective", "").strip()
            if pid and is_valid_objective(obj):
                obj_map[pid] = obj

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    updated = 0
    skipped = 0

    for e in db["entities"]:
        if e.get("type") != "edf_project":
            continue
        ps = e.get("sources", {}).get("edf_project", {})
        pid = ps.get("project_id")
        if not pid:
            continue
        if ps.get("objective"):
            skipped += 1
            continue
        obj = obj_map.get(pid)
        if not obj:
            print(f"  WARNING: no objective found for {e['id']} (project_id={pid})")
            continue

        if not dry_run:
            ps["objective"] = obj
            e.setdefault("history", []).append({
                "date":   now,
                "action": "field_added",
                "fields": ["sources.edf_project.objective"],
                "note":   "patch_edf_objectives: added project objective from edf_calls.json",
            })

        updated += 1
        acronym = ps.get("acronym") or e["id"]
        prefix = "[DRY-RUN] " if dry_run else ""
        print(f"  {prefix}{e['id']} {acronym}: objective added ({len(obj)} chars)")

    if not dry_run:
        with open(DB, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)
        print(f"\nWrote {DB}")

    print(f"\nDone — updated: {updated}, already had objective: {skipped}")
    if dry_run:
        print("(dry-run — no writes; use --apply to write)")


if __name__ == "__main__":
    main()
