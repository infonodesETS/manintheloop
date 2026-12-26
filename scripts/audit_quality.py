#!/usr/bin/env python3
"""
audit_quality.py — Data quality audit for database.json

Audit B: Add reconciliation_documented validation entries for entities
         that combine data from multiple independent source datasets.

Audit C: Add field_conflict validation entries for entities where the same
         semantic field has conflicting values across sources.

Audit D: Add duplicate_wikidata_id validation entries for entities that share
         their wikidata_id with another entity.

Retired cards (history[] entry with action "entity_retired", same rule as
scripts/list_retired.py) are skipped by every audit: no entry is written on them,
and Audit D does not count them in the groups of shared wikidata_id. A retired card
stays as it was when it was retired.

Usage:
    python3 scripts/audit_quality.py [--db PATH]            # dry run (default): report only
    python3 scripts/audit_quality.py [--db PATH] --apply    # also writes the validation[] entries

Flags:
    --apply     Write the new validation[] entries (until 2026-12-26 this was the default, and an unknown
                argument was ignored: on 2026-12-25 a run meant to be read-only wrote 227 entries)
    --dry-run   Same as no flag; kept for the commands already written in the documents
    --db PATH   Database to read (and to write with --apply); default: docs/data/database.json of this repo

Output:
    Prints a summary report. With --apply and no new entry the file is not rewritten.
"""

import argparse
import json
import os
from datetime import date
from collections import defaultdict

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "data", "database.json")

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter,
                                 allow_abbrev=False)
mode = parser.add_mutually_exclusive_group()
mode.add_argument("--apply", action="store_true", help="write the new validation[] entries")
mode.add_argument("--dry-run", action="store_true", help="report only (default)")
parser.add_argument("--db", default=DEFAULT_DB, metavar="PATH", help="database file (default: %(default)s)")
args = parser.parse_args()
if not os.path.isfile(args.db):
    parser.error(f"database not found: {args.db}")

TODAY = date.today().isoformat()
DB_PATH = args.db

with open(DB_PATH, encoding="utf-8") as f:
    db = json.load(f)


def is_retired(entity):
    """Retired card (loser of a merge): history[] entry with action "entity_retired"."""
    return any(h.get("action") == "entity_retired" for h in entity.get("history") or [])


# Active cards only: retired cards are never audited (they keep their content as retired)
entities = [e for e in db["entities"] if not is_retired(e)]
n_retired = len(db["entities"]) - len(entities)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def has_validation_status(entity, status):
    return any(v.get("status") == status for v in entity.get("validation", []))


def add_validation(entity, status, description):
    if not has_validation_status(entity, status):
        entity.setdefault("validation", []).append({
            "status": status,
            "description": description,
            "author": "audit_quality.py",
            "datestamp": TODAY,
        })
        return True
    return False


def source_present(entity, *keys):
    src = entity.get("sources") or {}
    return all(src.get(k) for k in keys)


def source_any(entity, *keys):
    src = entity.get("sources") or {}
    return any(src.get(k) for k in keys)


# ---------------------------------------------------------------------------
# Audit B — Reconciliation documentation
# ---------------------------------------------------------------------------

b_counts = defaultdict(int)

for e in entities:
    src = e.get("sources") or {}

    # --- Group 1: edf + ishares (2 entities)
    # Company appears in both iShares ETF holdings AND EDF beneficiary datasets.
    # Match was made during build_edf_entities.py via name_key normalization.
    if src.get("edf") and src.get("ishares"):
        added = add_validation(
            e,
            "reconciliation_documented",
            (
                "Entity appears in both iShares ETF holdings and EDF beneficiary datasets. "
                "Cross-dataset match performed by build_edf_entities.py via normalised name_key. "
                "Basis: name normalisation (strip legal suffixes, uppercase, collapse whitespace)."
            ),
        )
        if added:
            b_counts["edf+ishares"] += 1

    # --- Group 2: crunchbase entities (130)
    # Migrated wholesale from refactoring/ legacy DB (investments.json v1).
    # All have double migration history entries confirming name-based match.
    elif src.get("crunchbase"):
        mig_descs = [
            h.get("description", "")
            for h in e.get("history", [])
            if h.get("source") == "migration"
        ]
        old_id = None
        for d in mig_descs:
            if "old id:" in d:
                # Extract old id from description
                try:
                    old_id = d.split("old id:")[1].split(",")[0].strip().split(")")[0].strip()
                except Exception:
                    pass
        basis = (
            f"Entity migrated from refactoring/ legacy DB "
            f"(investments.json v1 → refactoring/data/database.json"
            f"{', old id: ' + old_id if old_id else ''}). "
            "Match basis: name identity between legacy DB and new DB entity pool "
            "(startup name match, no universal ID available at migration time)."
        )
        added = add_validation(e, "reconciliation_documented", basis)
        if added:
            b_counts["crunchbase_migration"] += 1

    # --- Group 3: migration-only entities without crunchbase (33)
    # Existing iShares entities whose wikidata_id was matched from legacy DB
    # via normalised name comparison (import_by_wikidata.py pattern).
    elif any(h.get("source") == "migration" for h in e.get("history", [])):
        mig_hist = [
            h for h in e.get("history", []) if h.get("source") == "migration"
        ]
        desc_text = " ".join(h.get("description", "") for h in mig_hist)
        if "wikidata_id set from refactoring" in desc_text or "Match confirmed via normalized name" in desc_text:
            added = add_validation(
                e,
                "reconciliation_documented",
                (
                    "wikidata_id resolved by matching this entity against refactoring/ legacy DB "
                    "via normalised name comparison (strip legal suffixes, uppercase, collapse whitespace). "
                    "Cross-dataset enrichment only — entity was independently created in new DB from iShares data."
                ),
            )
            if added:
                b_counts["wikidata_name_match"] += 1

# ---------------------------------------------------------------------------
# Audit C — Field-level conflict detection
# ---------------------------------------------------------------------------

c_counts = defaultdict(int)

for e in entities:
    src = e.get("sources") or {}
    info = src.get("infonodes") or {}
    cb = src.get("crunchbase") or {}
    wd = src.get("wikidata") or {}

    conflict_notes = []

    # --- Country conflict (wikidata vs infonodes) ---
    wd_country = wd.get("country") or ""
    info_country = info.get("country") or ""
    if wd_country and info_country and wd_country != info_country:
        wd_norm = (
            wd_country.lower()
            .replace("people's republic of ", "")
            .replace("republic of ", "")
        )
        info_norm = info_country.lower()

        if wd_norm == info_norm:
            # Normalisation difference only (e.g. "People's Republic of China" vs "China")
            conflict_notes.append(
                f"country normalisation gap: sources.wikidata.country='{wd_country}' "
                f"vs sources.infonodes.country='{info_country}' — same country, different form; "
                "recommend standardising to ISO 3166 short name."
            )
            c_counts["country_normalization"] += 1
        else:
            # Real conflict
            conflict_notes.append(
                f"country real conflict: sources.wikidata.country='{wd_country}' "
                f"vs sources.infonodes.country='{info_country}' — "
                "sources disagree; manual review required to set canonical value."
            )
            c_counts["country_real"] += 1

    # --- Headquarters conflict (wikidata vs crunchbase) ---
    wd_hq = wd.get("headquarters") or ""
    cb_hq = cb.get("headquarters") or ""
    if wd_hq and cb_hq and wd_hq != cb_hq:
        if wd_hq.lower() in cb_hq.lower():
            # Granularity difference only (wikidata=city, crunchbase=city+region+country)
            # Document but do not flag as conflict
            c_counts["hq_granularity"] += 1
        else:
            conflict_notes.append(
                f"headquarters real conflict: sources.wikidata.headquarters='{wd_hq}' "
                f"vs sources.crunchbase.headquarters='{cb_hq}' — "
                "sources disagree; manual review required to set canonical value."
            )
            c_counts["hq_real"] += 1

    if conflict_notes:
        description = " | ".join(conflict_notes)
        added = add_validation(e, "field_conflict", description)
        if added:
            c_counts["field_conflict_entries"] += 1

# ---------------------------------------------------------------------------
# Audit D — Duplicate wikidata_id detection
# ---------------------------------------------------------------------------

d_counts = defaultdict(int)

qid_groups = defaultdict(list)
for e in entities:
    qid = e.get("wikidata_id")
    if qid:
        qid_groups[qid].append(e)

for qid, group in qid_groups.items():
    if len(group) < 2:
        continue
    for e in group:
        siblings = [x for x in group if x["id"] != e["id"]]
        sibling_str = ", ".join(f"{x['id']} ({x['name']})" for x in siblings)
        description = (
            f"wikidata_id {qid} shared with {len(siblings)} other "
            f"{'entity' if len(siblings) == 1 else 'entities'}: {sibling_str}. "
            "Requires review: true duplicate (→ dedup_entities.py --merge), "
            "share class variant (keep both, remove this flag), "
            "or subsidiary with wrong QID (→ fix wikidata_id)."
        )
        added = add_validation(e, "duplicate_wikidata_id", description)
        if added:
            d_counts["flagged"] += 1

# ---------------------------------------------------------------------------
# Write DB and report
# ---------------------------------------------------------------------------

n_new = sum(b_counts.values()) + c_counts["field_conflict_entries"] + d_counts["flagged"]
if args.apply and n_new:
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)
    print(f"Written: {DB_PATH} ({n_new} new validation entries)")
elif args.apply:
    print("Nothing to do.")
else:
    print(f"DRY RUN — no changes written ({n_new} new validation entries with --apply).\n")

print(f"Retired cards skipped (entity_retired): {n_retired}")
print()

print("=" * 60)
print("AUDIT B — Reconciliation documentation")
print("=" * 60)
print(f"  edf+ishares cross-dataset matches documented:  {b_counts['edf+ishares']}")
print(f"  crunchbase legacy-DB migrations documented:    {b_counts['crunchbase_migration']}")
print(f"  wikidata name-match enrichments documented:    {b_counts['wikidata_name_match']}")
b_total = sum(b_counts.values())
print(f"  TOTAL new reconciliation_documented entries:   {b_total}")

print()
print("=" * 60)
print("AUDIT C — Field conflict detection")
print("=" * 60)
print(f"  country normalisation gaps (same country):     {c_counts['country_normalization']}")
print(f"  country real conflicts (sources disagree):     {c_counts['country_real']}")
print(f"  HQ granularity differences (city vs full):     {c_counts['hq_granularity']}  [not flagged]")
print(f"  HQ real conflicts (sources disagree):          {c_counts['hq_real']}")
print(f"  TOTAL new field_conflict entries:              {c_counts['field_conflict_entries']}")

print()
print("=" * 60)
print("AUDIT D — Duplicate wikidata_id detection")
print("=" * 60)
print(f"  QIDs shared by 2+ active entities:             {sum(1 for g in qid_groups.values() if len(g) > 1)}")
print(f"  entities flagged with duplicate_wikidata_id:   {d_counts['flagged']}")
