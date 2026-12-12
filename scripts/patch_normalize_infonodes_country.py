#!/usr/bin/env python3
"""
patch_normalize_infonodes_country.py - write sources.infonodes.country in one form per country.

Decision of PR #200 (Nelson and Andrea, 2026-12-11): four spellings of sources.infonodes.country are replaced by
the form used by the other cards, with a fixed table (no other value is touched):
    "USA"                -> "United States"
    "Russian Federation" -> "Russia"
    "The Netherlands"    -> "Netherlands"
    "Czech Republic"     -> "Czechia"
Exact match only (case and spaces included). Only sources.infonodes.country changes.

Skipped, left as they are:
  - retired cards (history[] with action "entity_retired"): they keep their original content (UPDATE_PROTOCOL);
  - cards whose sources.infonodes is null, absent or without country (the block is not created or changed).

For each changed card: one history[] entry at the end {date, source: "manual", author,
field: "sources.infonodes.country", old, new, description} (description: --why plus the fixed table and PR #200).
No validation[] entry: the value is the same country written in another form, nothing was enriched or checked
against a source, and the status table of reference/UPDATE_PROTOCOL.md has no status for it.
_updated is set to today when something is written. A second run prints "Nothing to do." and writes nothing.

The database is written with json.dumps(indent=2, ensure_ascii=False), like the other scripts; the script stops
before writing if reading and writing the file back unchanged would not give the same bytes.

Usage (from the repo root):
    python3 scripts/patch_normalize_infonodes_country.py                    # dry run: lists old -> new
    python3 scripts/patch_normalize_infonodes_country.py --history-letta --apply \\
        --why "text in English" --author "nelsonmau (...)"
    [--db PATH]  another database file (default docs/data/database.json)
Then: python3 scripts/validate.py
"""
import argparse
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "docs" / "data" / "database.json"
FIELD = "sources.infonodes.country"
TABLE = {
    "USA": "United States",
    "Russian Federation": "Russia",
    "The Netherlands": "Netherlands",
    "Czech Republic": "Czechia",
}


def retired(e):
    return any(h.get("action") == "entity_retired" for h in e.get("history") or [])


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Replace four spellings of sources.infonodes.country (USA, Russian Federation, The Netherlands, "
                    "Czech Republic) with United States, Russia, Netherlands, Czechia on active cards (PR #200). "
                    "Without --apply it is a dry run: it lists the cards with old -> new and writes nothing.")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true",
                   help="write the database (needs --history-letta, --why and --author)")
    g.add_argument("--dry-run", action="store_true", help="list what would change, write nothing (the default)")
    p.add_argument("--history-letta", action="store_true",
                   help="history[] and validation[] of the cards have been read (required with --apply)")
    p.add_argument("--why", help="reason, in English (required with --apply)")
    p.add_argument("--author", help="author of the history entries, with the approval (required with --apply)")
    p.add_argument("--db", default=str(DB), help="database file (default docs/data/database.json)")
    a = p.parse_args(argv)
    if a.apply:
        if not a.history_letta:
            p.error("--apply needs --history-letta (read history[] and validation[] of the cards first)")
        if not (a.why or "").strip():
            p.error("--apply needs a non-empty --why (in English)")
        if not (a.author or "").strip():
            p.error("--apply needs a non-empty --author")
    return a


def dump(db, newline):
    return json.dumps(db, indent=2, ensure_ascii=False) + ("\n" if newline else "")


def main(argv=None):
    a = parse_args(argv)
    path = Path(a.db)
    if not path.is_file():
        print(f"ERROR: {path} does not exist.", file=sys.stderr)
        return 2
    text = path.read_text(encoding="utf-8")
    db = json.loads(text)
    newline = text.endswith("\n")
    if dump(db, newline) != text:
        print(f"ERROR: {path} is not in the format json.dumps(indent=2, ensure_ascii=False): writing it back would "
              "change other parts of the file. Nothing written.", file=sys.stderr)
        return 2

    changes, skipped_retired = [], []
    for e in db["entities"]:
        inf = (e.get("sources") or {}).get("infonodes")
        if not isinstance(inf, dict):
            continue
        old = inf.get("country")
        if not isinstance(old, str) or old not in TABLE:
            continue
        if retired(e):
            skipped_retired.append((e["id"], e.get("name"), old))
            continue
        changes.append((e, inf, old, TABLE[old]))

    mode = "APPLY" if a.apply else "DRY-RUN"
    print(f"{mode} patch_normalize_infonodes_country ({path})")
    for e, _, old, new in changes:
        print(f"  {e['id']}  {e.get('name')}: {old!r} -> {new!r}")
    for eid, name, old in skipped_retired:
        print(f"  skipped (retired card, left as it is): {eid}  {name}: {old!r}")
    by_old = Counter(old for _, _, old, _ in changes)
    print(f"\nCards to change: {len(changes)}" +
          ("".join(f"\n  {old} -> {TABLE[old]}: {n}" for old, n in sorted(by_old.items())) if changes else ""))
    print(f"Retired cards skipped: {len(skipped_retired)}")

    if not changes:
        print("Nothing to do.")
        return 0
    if not a.apply:
        print("\nDRY-RUN: nothing written (use --history-letta --apply --why ... --author ...).")
        return 0

    today = date.today().isoformat()
    why = a.why.strip()
    for e, inf, old, new in changes:
        inf["country"] = new
        e.setdefault("history", []).append({
            "date": today,
            "source": "manual",
            "author": a.author.strip(),
            "field": FIELD,
            "old": old,
            "new": new,
            "description": f"{why} Country name normalized with the fixed table of PR #200 "
                           f"(USA -> United States, Russian Federation -> Russia, The Netherlands -> Netherlands, "
                           f"Czech Republic -> Czechia): {old!r} -> {new!r}. Same country, no new source.",
        })
    db["_updated"] = today
    path.write_text(dump(db, newline), encoding="utf-8")
    print(f"\nWrote {path} ({len(changes)} cards). Now: python3 scripts/validate.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
