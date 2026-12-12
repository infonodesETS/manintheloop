#!/usr/bin/env python3
"""
patch_edf_amounts.py - write the amounts of EDF project cards as numbers (PR #200, point 6).

`sources.edf_project.eu_contribution` and `sources.edf_project.overall_budget` of the EDF-NNNN cards were
written by import_edf_projects.py as the raw strings of rawdata/edf_calls.json (for example "44936143.62").
The `eu_contribution` of the `edf_participation` relationships and `sources.edf.total_eu_contribution` are
numbers (floats). This tool converts the two project fields of the cards already in the database; new cards
get numbers from import_edf_projects.py, and patch_edf_participation.py writes numbers too.

Rules:
  - a string that is a plain decimal number ("60000000", "44936143.62") -> float, with the same value
    (checked digit by digit with Decimal; no rounding);
  - an empty string ("" or blanks, e.g. EDF-0051 RESILIENCE, empty in the raw file too) -> null;
  - a number or null: left as it is (a second run prints "Nothing to do.");
  - anything else (commas, spaces inside, signs, letters, a float that would not keep the value): the card is
    REFUSED, listed, and nothing is written for any card (exit 1), so the case is looked at first.
    Since 2026-12-12 the rule is the one of scripts/edf_amounts.py, shared with import_edf_projects.py and
    patch_edf_participation.py: ASCII digits only (the regex used \\d before), and a number already on the
    card that is NaN, infinite or negative is refused too.
Each converted field gets one history[] entry on its card (`field`, `old`, `new`, `author`, `source`,
`description`);
no validation[] entry (a change of format, not of value). `_updated` is set to the day of the run.
The raw file is not read: the value converted is the one already on the card.

Usage (from the repo root):
  python3 -I scripts/patch_edf_amounts.py                      # dry run: prints what it would do, writes nothing
  python3 -I scripts/patch_edf_amounts.py --apply              # writes docs/data/database.json
  python3 -I scripts/patch_edf_amounts.py --db COPY.json [--apply]   # works on a copy
Then: python3 scripts/validate.py
"""

import argparse
import json
import os
import sys
from datetime import date
from decimal import Decimal

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))
from edf_amounts import amount_or_reason, is_empty_amount  # noqa: E402  (one rule for EDF amounts, 2026-12-12)
DB_PATH = os.path.join(BASE, "docs", "data", "database.json")
AUTHOR = "patch_edf_amounts.py"
FIELDS = ("eu_contribution", "overall_budget")
TODAY = date.today().isoformat()


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Write sources.edf_project.eu_contribution and overall_budget of the EDF-NNNN cards as "
                    "numbers (an empty string becomes null), with one history[] entry per converted field. "
                    "Without --apply it is a dry run: it prints what it would do and writes nothing.")
    p.add_argument("--db", default=DB_PATH, help="database to read and write (default docs/data/database.json)")
    g = p.add_mutually_exclusive_group()
    g.add_argument("--apply", action="store_true", help="write the database")
    g.add_argument("--dry-run", action="store_true",
                   help="print what would change, write nothing (the default)")
    return p.parse_args(argv)


def convert(value):
    """(new value, None) for a value to convert, (value, None) when nothing to do, (None, reason) if refused.
    The rule is the one of edf_amounts.py (2026-12-12), shared with import_edf_projects.py and
    patch_edf_participation.py: until then the regex here used \\d, which also matches non-ASCII digits, and a
    number already on the card was left as it was even if NaN, infinite or negative."""
    number, reason = amount_or_reason(value)
    if reason:
        return None, reason
    if value is None or (isinstance(value, (int, float)) and not isinstance(value, bool)):
        return value, None
    if is_empty_amount(value):
        return None, None
    if Decimal(repr(number)) != Decimal(value):
        return None, "%r would become %r as a float" % (value, number)
    return number, None


def main(argv=None):
    args = parse_args(argv)
    if not os.path.isfile(args.db):
        print("error: database not found: %s" % args.db, file=sys.stderr)
        return 2
    with open(args.db, encoding="utf-8") as f:
        db = json.load(f)

    changes, refusals, cards, already = [], [], 0, 0
    for e in db["entities"]:
        if e.get("type") != "edf_project":
            continue
        cards += 1
        src = (e.get("sources") or {}).get("edf_project")
        if not isinstance(src, dict):
            continue
        for field in FIELDS:
            if field not in src:
                continue
            old = src[field]
            new, reason = convert(old)
            if reason:
                refusals.append("%s %s: %s" % (e["id"], field, reason))
            elif new is old:
                already += 1
            else:
                changes.append((e, src, field, old, new))

    retired = {e["id"] for e, *_ in changes
               if any(h.get("action") == "entity_retired" for h in e.get("history") or [])}
    print("%s patch_edf_amounts: %s" % ("APPLY" if args.apply else "DRY-RUN", args.db))
    print("  EDF project cards:               %d" % cards)
    for field in FIELDS:
        conv = [c for c in changes if c[2] == field]
        print("  %-16s to convert:  %d (string -> number %d, empty -> null %d)"
              % (field, len(conv), sum(1 for c in conv if c[4] is not None), sum(1 for c in conv if c[4] is None)))
    print("  fields already number or null:   %d" % already)
    if retired:
        print("  retired cards among them:        %s" % ", ".join(sorted(retired)))
    for e, _, field, old, new in changes:
        if new is None:
            print("  %s %s: %r -> null" % (e["id"], field, old))
    for r in refusals:
        print("  REFUSED %s" % r)
    if refusals:
        print("\n%d refused value(s): nothing written. Look at them first." % len(refusals))
        return 1
    if not changes:
        print("\nNothing to do.")
        return 0
    if not args.apply:
        print("\n[DRY RUN] No changes written (use --apply to write).")
        return 0

    for e, src, field, old, new in changes:
        src[field] = new
        e.setdefault("history", []).append({
            "date": TODAY,
            "author": AUTHOR,
            "source": "database.json (value already on the card, from edf_calls.json at import)",
            "field": "sources.edf_project." + field,
            "old": old,
            "new": new,
            "description": ("Amount written as a number instead of a string (same value; decision on PR #200, "
                            "point 6)." if new is not None else
                            "Empty string replaced by null: the amount is missing, also in the raw EDF file "
                            "(decision on PR #200, point 6)."),
        })
    db["_updated"] = TODAY
    with open(args.db, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print("\nWrote %s (%d fields on %d cards)" % (args.db, len(changes), len({id(c[0]) for c in changes})))
    print("Next step: python3 scripts/validate.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
