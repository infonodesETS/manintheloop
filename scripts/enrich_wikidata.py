#!/usr/bin/env python3
"""
enrich_wikidata.py — Fetch Wikidata API data for entities with a confirmed wikidata_id
and populate sources.wikidata in database.json.

Wikidata properties extracted:
  P31   instance_of      → list[str]  (item labels; [] when the item has no P31)
  P17   country          → str        (item label)
  P571  inception        → str        (YYYY, YYYY-MM, or YYYY-MM-DD, by the Wikidata precision:
                                       9 or less = year, 10 = month, 11 = day; since 2026-12-22)
  P159  headquarters     → str        (item label)
  P856  official_website → str        (URL)
  P946  isin             → str
  P1128 employees        → int
  sitelinks.enwiki       → wikipedia_url str

Uses wbgetentities API (batches of 50, 2 s delay between batches).
On HTTP 429: exponential backoff [5, 10, 20] s before retrying the batch.

Retired cards are never enriched, in any mode (also with --force): a card is retired
if its history[] has an entry with action "entity_retired" (written by merge_entities.py
on the loser of a merge; same rule as scripts/list_retired.py). A retired card stays as
it was when it was retired, wikidata_id and sources included. A run without --ids prints
how many retired cards with a wikidata_id were skipped (after the --types filter).

Usage:
  python3 scripts/enrich_wikidata.py [--dry-run] [--force] [--diff]
                                     [--types TYPE,... | --ids ID,...] [--db PATH]
  python3 scripts/enrich_wikidata.py --help    (or -h: print the options and exit; no network, no DB read;
                                                works with python3 -OO too)

  --dry-run         Fetch from Wikidata and print what would be written; no DB changes.
  --force           Re-enrich entities that already have sources.wikidata populated.
                    Without --force, already-enriched entities are skipped.
                    The replaced block is kept whole in the "old" field of the new
                    history[] entry (since 2026-12-11; before, "old" was null).
  --diff            After --force run, print field-level changes (old → new) for every
                    entity where at least one field changed. Also prints a summary table
                    of which fields changed most. Works with --dry-run too.
  --types TYPE,...  Comma-separated list of entity types to restrict enrichment to.
                    Example: --types investor,fund,public_fund
  --ids ID,...      Comma-separated entity IDs (the option can be repeated): work only on
                    these cards; with --force only these are re-enriched. An ID that does
                    not exist, is a retired card (entity_retired) or has no wikidata_id
                    stops the script before any network call or write (exit 2).
                    Cannot be combined with --types.
                    Example: --ids IN-0497,IN-0673 --force --diff --dry-run
  --db PATH         Database file to read and write (default: docs/data/database.json).
                    Use it to try a run on a copy. A file that does not exist is an error
                    (exit 2). With --db, the final "Next:" line names this file.

Unknown arguments are an error (exit 2).
Safe to re-run without --force: skips entities that already have sources.wikidata.
With --ids and without --force, the already-enriched cards among the given IDs are listed
by ID, with a reminder that --force is needed to re-enrich them.
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = os.path.join(BASE, "docs", "data", "database.json")

TODAY = date.today().isoformat()
API = "https://www.wikidata.org/w/api.php"
BATCH_SIZE = 50
DELAY = 2.0       # seconds between batches (same as fetch_wikidata_websites.py)
BACKOFF = [5, 10, 20]  # seconds on HTTP 429


# ── API helpers ───────────────────────────────────────────────────────────────

def api_get(params: dict) -> dict:
    """Call Wikidata API with retry on 429. Raises on non-429 errors."""
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": "infonodes-refactoringDB/1.0 (https://github.com/infonodesETS/manintheloop)"
    })
    for attempt, wait in enumerate([0] + BACKOFF):
        if wait:
            print(f"    [429] rate limit — waiting {wait}s (attempt {attempt + 1}/{len(BACKOFF) + 1})")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < len(BACKOFF):
                continue
            raise
    raise RuntimeError(f"All retries exhausted for: {url}")


def fetch_entities(qids: list[str], props: str = "labels|descriptions|aliases|claims|sitelinks") -> dict:
    """Fetch a batch of up to 50 QIDs. Returns raw entities dict."""
    data = api_get({
        "action": "wbgetentities",
        "ids": "|".join(qids),
        "languages": "en",
        "props": props,
    })
    return data.get("entities", {})


def resolve_item_labels(qids: list[str]) -> dict[str, str]:
    """Resolve a list of QIDs to their English labels. Returns {qid: label}."""
    if not qids:
        return {}
    result = {}
    for i in range(0, len(qids), BATCH_SIZE):
        chunk = qids[i:i + BATCH_SIZE]
        entities = fetch_entities(chunk, props="labels")
        for qid, ent in entities.items():
            label = ent.get("labels", {}).get("en", {}).get("value")
            if label:
                result[qid] = label
        if i + BATCH_SIZE < len(qids):
            time.sleep(DELAY)
    return result


# ── Value extraction ──────────────────────────────────────────────────────────

def format_time_value(value: dict) -> str:
    """Format a Wikidata time value as YYYY, YYYY-MM or YYYY-MM-DD, following its precision.

    Wikidata writes a year-only date (precision 9) as "+2010-00-00T00:00:00Z" or, often,
    as "+2010-01-01T00:00:00Z"; the "-01-01" is padding, not a day. Before 2026-12-22 the
    script read only the digits and wrote "2010-01-01" for the second form (ROADMAP,
    "Residui del 2026-12-13", point 2). Rule (reference/SCHEMA.md, sources.wikidata):
      precision 11 or more (day, hour, ...)  -> YYYY-MM-DD
      precision 10 (month)                   -> YYYY-MM
      precision 9 or less (year, decade, ...) -> YYYY
    Without a precision the old rule applies: "00" in month or day shortens the date.
    A time that does not start with a 4-digit year (e.g. BCE) is returned as written.
    """
    raw = value.get("time", "")
    m = re.match(r"^\+?(\d{4})-(\d{2})-(\d{2})", raw)
    if not m:
        return raw
    y, mo, d = m.group(1), m.group(2), m.group(3)
    precision = value.get("precision")
    if isinstance(precision, int):
        if precision <= 9 or mo == "00":
            return y
        if precision == 10 or d == "00":
            return f"{y}-{mo}"
        return f"{y}-{mo}-{d}"
    if mo == "00":
        return y
    if d == "00":
        return f"{y}-{mo}"
    return f"{y}-{mo}-{d}"


def extract_claim_value(snak: dict, item_labels: dict) -> str | int | None:
    """Extract a human-readable value from a claim snak."""
    sv = snak.get("datavalue", {})
    vtype = sv.get("type")
    value = sv.get("value")

    if vtype == "wikibase-entityid":
        qid = value.get("id")
        return item_labels.get(qid, qid)  # fallback to QID if label not resolved

    if vtype == "time":
        return format_time_value(value)

    if vtype == "string":
        return str(value)

    if vtype == "monolingualtext":
        return value.get("text")

    if vtype == "quantity":
        amount = value.get("amount", "").lstrip("+")
        try:
            return int(float(amount))
        except (ValueError, TypeError):
            return amount

    return None  # globecoordinate and others


def get_best_claim_value(claims: dict, pid: str, item_labels: dict):
    """Get best-rank claim value(s) for a property.
    P31 (instance_of) returns a list, empty when the item has no P31 value
    (SCHEMA.md: lists are never null); all others return the first value or None.
    """
    is_list = pid == "P31"
    stmts = claims.get(pid, [])
    if not stmts:
        return [] if is_list else None

    preferred = [s for s in stmts if s.get("rank") == "preferred"]
    normal    = [s for s in stmts if s.get("rank") == "normal"]
    active = preferred or normal

    values = []
    for stmt in active:
        snak = stmt.get("mainsnak", {})
        if snak.get("snaktype") != "value":
            continue
        val = extract_claim_value(snak, item_labels)
        if val is not None:
            values.append(val)

    if not values:
        return [] if is_list else None
    return values if is_list else values[0]


def parse_entity(ent: dict, item_labels: dict) -> dict:
    """Build the sources.wikidata dict from a raw Wikidata entity."""
    claims   = ent.get("claims", {})
    sitelinks = ent.get("sitelinks", {})

    label       = ent.get("labels", {}).get("en", {}).get("value")
    description = ent.get("descriptions", {}).get("en", {}).get("value")
    aliases     = [a["value"] for a in ent.get("aliases", {}).get("en", [])]

    wiki_title = sitelinks.get("enwiki", {}).get("title")
    wikipedia_url = (
        f"https://en.wikipedia.org/wiki/{urllib.parse.quote(wiki_title)}"
        if wiki_title else None
    )

    return {
        "retrieved_at": TODAY,
        "label": label,
        "description": description,
        "aliases": aliases,
        "instance_of": get_best_claim_value(claims, "P31", item_labels),
        "country": get_best_claim_value(claims, "P17", item_labels),
        "inception": get_best_claim_value(claims, "P571", item_labels),
        "headquarters": get_best_claim_value(claims, "P159", item_labels),
        "official_website": get_best_claim_value(claims, "P856", item_labels),
        "isin": get_best_claim_value(claims, "P946", item_labels),
        "employees": get_best_claim_value(claims, "P1128", item_labels),
        "wikipedia_url": wikipedia_url,
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def _split_csv(value: str) -> list[str]:
    """Split a comma-separated option value, dropping blanks."""
    return [t.strip() for t in value.split(",") if t.strip()]


def parse_args(argv: list[str]) -> argparse.Namespace:
    """Parse command-line options. Unknown arguments are an error (exit 2).
    Help text is built here, not from __doc__, so --help also works under python3 -OO.
    """
    parser = argparse.ArgumentParser(
        prog="enrich_wikidata.py",
        description=(
            "Fetch Wikidata (wbgetentities) for entities with a wikidata_id and write "
            "sources.wikidata, plus one history[] and one validation[wikidata_enriched] "
            "entry per entity, into the database."
        ),
        epilog=("Safe to re-run without --force: entities that already have sources.wikidata are skipped. "
                "Retired cards (history action entity_retired) are always skipped, also with --force."),
        allow_abbrev=False,
    )
    parser.add_argument("--dry-run", action="store_true",
                        help="fetch from Wikidata and print what would be written; no DB changes")
    parser.add_argument("--force", action="store_true",
                        help="re-enrich entities that already have sources.wikidata")
    parser.add_argument("--diff", action="store_true",
                        help="print field-level changes (old -> new) and a summary of changed fields")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--types", metavar="TYPE,...",
                       help="comma-separated entity types to restrict enrichment to")
    group.add_argument("--ids", metavar="ID,...", action="append",
                       help=("comma-separated entity IDs (repeatable): work only on these cards; "
                             "an ID that does not exist, is a retired card (entity_retired) "
                             "or has no wikidata_id is an error (exit 2, before any network call)"))
    parser.add_argument("--db", metavar="PATH", default=None,
                        help="database file to read and write (default: docs/data/database.json)")
    args = parser.parse_args(argv)

    args.type_filter = set(_split_csv(args.types)) if args.types is not None else None
    if args.ids is not None:
        ids: list[str] = []
        for value in args.ids:
            for eid in _split_csv(value):
                if eid not in ids:
                    ids.append(eid)
        if not ids:
            parser.error("--ids: no entity ID given")
        args.id_filter = ids
    else:
        args.id_filter = None
    args.db_path = args.db if args.db is not None else DATABASE_PATH
    if not os.path.isfile(args.db_path):
        if args.db is not None:
            parser.error(f"--db: database file not found: {args.db_path}")
        parser.error(f"default database file not found: {args.db_path}")
    return args


def is_retired(entity: dict) -> bool:
    """Retired card (loser of a merge): its history[] has an entry with action
    "entity_retired". Same rule as scripts/list_retired.py and merge_entities.py."""
    return any(h.get("action") == "entity_retired" for h in entity.get("history") or [])


def select_by_ids(entities: list[dict], ids: list[str]) -> tuple[list[dict], list[str]]:
    """Return (entities in the order of ids, errors). An ID that does not exist,
    is a retired card or has no wikidata_id is an error."""
    by_id = {e["id"]: e for e in entities}
    selected, errors = [], []
    for eid in ids:
        entity = by_id.get(eid)
        if entity is None:
            errors.append(f"{eid}: no such entity")
        elif is_retired(entity):
            errors.append(f"{eid} {entity.get('name')!r}: retired card (entity_retired), never enriched")
        elif not entity.get("wikidata_id"):
            errors.append(f"{eid} {entity.get('name')!r}: no wikidata_id")
        else:
            selected.append(entity)
    return selected, errors


def history_entry(qid: str, old_wd: dict | None) -> dict:
    """history[] entry for a write of sources.wikidata. When a block already existed
    (--force), "old" is the whole previous block (UPDATE_PROTOCOL principles 2 and 5,
    as patch_clear_crunchbase.py does for sources.crunchbase); otherwise "old" is null.
    "new" keeps the text this script has always written ("sources.wikidata populated (QID)"),
    which check_b3_branch.py reads for the QID."""
    description = f"Wikidata entity data fetched via wbgetentities API ({qid})"
    if old_wd:
        description += (f"; previous sources.wikidata block (retrieved_at "
                        f"{old_wd.get('retrieved_at')}) replaced and kept whole in old")
    return {
        "date": TODAY,
        "source": "wikidata",
        "author": "enrich_wikidata.py",
        "field": "sources.wikidata",
        "old": old_wd if old_wd else None,
        "new": f"sources.wikidata populated ({qid})",
        "description": description,
    }


def _diff_wd(old: dict | None, new: dict) -> list[tuple[str, object, object]]:
    """Return list of (field, old_val, new_val) for fields that changed.
    Skips retrieved_at (always changes) and aliases (list comparison noise).
    """
    SKIP = {"retrieved_at", "aliases"}
    FIELDS = ["label", "description", "instance_of", "country", "inception",
              "headquarters", "official_website", "isin", "employees", "wikipedia_url"]
    changes = []
    if old is None:
        return changes  # first-time enrichment — no meaningful diff
    for f in FIELDS:
        if f in SKIP:
            continue
        o, n = old.get(f), new.get(f)
        if o != n:
            changes.append((f, o, n))
    return changes


def main():
    # argparse handles --help/-h before the database is read or the network is touched
    args = parse_args(sys.argv[1:])
    dry_run     = args.dry_run
    force       = args.force
    show_diff   = args.diff
    type_filter = args.type_filter
    id_filter   = args.id_filter
    db_path     = args.db_path

    if dry_run:
        print("DRY RUN — no changes will be written to database.json")
    if args.db is not None:
        print(f"Database: {db_path}")
    if type_filter:
        print(f"Type filter: {sorted(type_filter)}")
    if id_filter:
        print(f"ID filter: {id_filter}")
    print("=" * 60)

    with open(db_path, encoding="utf-8") as f:
        db = json.load(f)

    if id_filter:
        all_with_qid, errors = select_by_ids(db["entities"], id_filter)
        if errors:
            for err in errors:
                print(f"ERROR --ids {err}", file=sys.stderr)
            print("Stopped: nothing fetched, nothing written.", file=sys.stderr)
            sys.exit(2)
        print(f"Entities with wikidata_id (ID-filtered): {len(all_with_qid)}")
    else:
        # All entity types (company, institution, government_agency, …) with a wikidata_id,
        # retired cards excluded (counted below, after the --types filter)
        with_qid = [e for e in db["entities"] if e.get("wikidata_id")]
        retired_with_qid = [e for e in with_qid if is_retired(e)]
        all_with_qid = [e for e in with_qid if not is_retired(e)]

    if type_filter:
        all_with_qid = [e for e in all_with_qid if e.get("type") in type_filter]
        print(f"Entities with wikidata_id (type-filtered): {len(all_with_qid)}")
    if not id_filter:
        if type_filter:
            retired_with_qid = [e for e in retired_with_qid if e.get("type") in type_filter]
        print(f"Retired cards with wikidata_id (skipped): {len(retired_with_qid)}")

    if force:
        targets = all_with_qid
        print(f"--force: enriching all {len(targets)} matching entities with wikidata_id")
    else:
        targets = [e for e in all_with_qid if not e.get("sources", {}).get("wikidata")]
        already = len(all_with_qid) - len(targets)
        print(f"Entities with wikidata_id:    {len(all_with_qid)}")
        print(f"  already enriched (skip):   {already}")
        print(f"  to enrich this run:        {len(targets)}")
        if id_filter and already:
            skipped_ids = [e["id"] for e in all_with_qid if e.get("sources", {}).get("wikidata")]
            print(f"  already enriched, not re-enriched: {', '.join(skipped_ids)}")
            print("  (use --force to re-enrich them)")

    if not targets:
        if id_filter and not force:
            print("\nNothing to do: all the given cards are already enriched. "
                  "Use --force to re-enrich them.")
        else:
            print("\nNothing to do.")
        return

    qids = [e["wikidata_id"] for e in targets]

    # ── Pass 1: fetch all target entities ─────────────────────────────────────
    print(f"\nFetching {len(qids)} entities from Wikidata (batches of {BATCH_SIZE})...")
    raw_entities: dict[str, dict] = {}
    total_batches = (len(qids) + BATCH_SIZE - 1) // BATCH_SIZE
    for i in range(0, len(qids), BATCH_SIZE):
        chunk = qids[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        print(f"  Batch {batch_num}/{total_batches}: {chunk[0]} … {chunk[-1]}")
        try:
            entities = fetch_entities(chunk)
            raw_entities.update(entities)
        except Exception as ex:
            print(f"  ERROR fetching batch {batch_num}: {ex}")
        if i + BATCH_SIZE < len(qids):
            time.sleep(DELAY)

    # ── Pass 2: collect all item QIDs needed for label resolution ──────────────
    print("\nResolving item labels (P17 country, P31 instance_of, P159 headquarters)...")
    item_qids_needed: set[str] = set()
    for ent in raw_entities.values():
        for pid in ("P31", "P17", "P159"):
            for stmt in ent.get("claims", {}).get(pid, []):
                sv = stmt.get("mainsnak", {}).get("datavalue", {})
                if sv.get("type") == "wikibase-entityid":
                    qid = sv.get("value", {}).get("id")
                    if qid:
                        item_qids_needed.add(qid)

    item_labels = resolve_item_labels(list(item_qids_needed))
    print(f"  Resolved {len(item_labels)} item labels")

    # ── Pass 3: apply to database ──────────────────────────────────────────────
    print("\nApplying to database.json...")
    enriched = 0
    skipped_missing = 0
    diff_records: list[tuple[str, str, list]] = []  # (id, name, changes)
    from collections import Counter
    field_change_counts: Counter = Counter()

    entity_map = {e["id"]: e for e in db["entities"]}

    for entity in targets:
        qid = entity["wikidata_id"]
        raw = raw_entities.get(qid)

        if not raw or raw.get("missing"):
            print(f"  ✗ {entity['id']} {entity['name']!r} ({qid}): not found on Wikidata")
            skipped_missing += 1
            continue

        wd_data = parse_entity(raw, item_labels)
        old_wd  = entity.get("sources", {}).get("wikidata")
        changes = _diff_wd(old_wd, wd_data) if show_diff else []

        if dry_run:
            print(f"  [dry] {entity['id']} {entity['name']!r} → {qid}")
            print(f"        label={wd_data['label']!r}  country={wd_data['country']!r}"
                  f"  HQ={wd_data['headquarters']!r}  inception={wd_data['inception']!r}")
            if old_wd:
                print(f"        previous block (retrieved_at={old_wd.get('retrieved_at')!r}) "
                      f"would be replaced and kept whole in history old")
            enriched += 1
            if show_diff and changes:
                diff_records.append((entity["id"], entity["name"], changes))
                for f, _, _ in changes:
                    field_change_counts[f] += 1
            continue

        entity["sources"]["wikidata"] = wd_data
        entity["history"].append(history_entry(qid, old_wd))
        entity["validation"].append({
            "status": "wikidata_enriched",
            "description": (
                f"sources.wikidata populated from Wikidata API ({qid}). "
                f"label={wd_data['label']!r}"
            ),
            "author": "enrich_wikidata.py",
            "datestamp": TODAY,
        })
        enriched += 1
        if show_diff and changes:
            diff_records.append((entity["id"], entity["name"], changes))
            for f, _, _ in changes:
                field_change_counts[f] += 1
        if not show_diff:
            print(f"  ✓ {entity['id']} {entity['name']!r} → {qid}")

    if not dry_run:
        db["_updated"] = TODAY
        with open(db_path, "w", encoding="utf-8") as f:
            json.dump(db, f, ensure_ascii=False, indent=2)

    # ── Diff report ───────────────────────────────────────────────────────────
    if show_diff:
        print(f"\n{'=' * 60}")
        print(f"DIFF REPORT — {len(diff_records)} entities with field changes\n")
        for eid, ename, changes in diff_records:
            print(f"  {eid}  {ename}")
            for field, old_val, new_val in changes:
                print(f"    {field}:")
                print(f"      - {old_val!r}")
                print(f"      + {new_val!r}")
        if field_change_counts:
            print(f"\n  Field change frequency:")
            for field, count in field_change_counts.most_common():
                print(f"    {field:25s}  {count:4d} entities")
        else:
            print("  No field changes detected.")

    print(f"\n{'=' * 60}")
    if dry_run:
        print(f"DRY RUN complete — would enrich: {enriched}  |  not found: {skipped_missing}")
        print("Re-run without --dry-run to apply.")
    else:
        print(f"Enriched: {enriched}  |  not found on Wikidata: {skipped_missing}")
        if args.db is not None:
            print(f"Next: python3 scripts/validate.py {db_path}")
        else:
            print(f"Next: python3 scripts/validate.py")


if __name__ == "__main__":
    main()
