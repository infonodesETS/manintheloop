#!/usr/bin/env python3
"""
import_investors_crunchbase.py — Create IV-* investor entities and investment
relationships from the crunchbase.top_investors field already present on IN-* entities.

WHAT IT DOES
────────────
  1. Collects all unique investor names from sources.crunchbase.top_investors
     across all IN-* entities.
  2. For each unique name: creates an IV-NNNN entity (skips if already present).
     If the name is that of an active IN-* entity (and no IV-* exists), the IV-*
     is NOT created: the name is listed as "possible dual role" for a person to
     review (merge rule: UPDATE_PROTOCOL.md, dual-role note).
  3. For each IN-* / investor pair: creates an "investment" relationship
     (idempotent — skips if the pair already exists). If the IV-* entity has been
     retired by a merge (history action entity_retired), the relationship uses its
     canonical entity as source, so no relationship ever points to a retired entity.
     The same applies to the target: a retired IN-* company is resolved to its winner.
     A relationship that would link an entity to itself is never created.
     A pair whose investment relationship was removed earlier, and recorded in a
     history[] entry, is NOT created again (see REMOVED RELATIONSHIPS below); the
     report lists each skipped pair with the date and author of the removal.
  4. Optionally runs a Wikidata SPARQL search to find the QID + HQ country for
     each new investor (--wikidata flag). Results are stored in sources.wikidata
     so the map can draw cross-border arcs.

USAGE
─────
  python3 scripts/import_investors_crunchbase.py [--dry-run] [--wikidata] [--db PATH]

  --dry-run   Print what would be done; no DB changes.
  --db PATH   Database file to read and write (default: docs/data/database.json).
              A file that does not exist stops the script (exit 2).
  --wikidata  After creating IV entities, search Wikidata for each one to get
              the country/HQ. Adds ~2s delay per investor (rate-limit friendly).
              Skip if you only want the entities/relationships without geo data.

RE-RUN SAFETY
─────────────
  Fully idempotent. Existing IV-* entities and relationships are never duplicated.
  On re-run with --wikidata, only investors without sources.wikidata are looked up
  (use --force-wikidata to re-fetch all).

REMOVED RELATIONSHIPS (2026-12-09)
──────────────────────────────────
  Until 2026-12-09 a re-run created again the investment relationships that had been
  removed on purpose (7 on that day: Sekunjalo, AEEI, AYO -> BT and Saab; Mirae Asset,
  IMM -> POSCO), because the Crunchbase top_investors of the company still name them.
  Now a pair (investor, company) is skipped when the history[] of the cards records
  the removal of an investment relationship for that pair. Entries read:
    (a) field "relationships", new null, old = one relationship or a list of them
        (patch_remove_relationships.py, patch_move_relationships.py
        "relationships_removed"): every old relationship of type "investment";
    (b) action "relationships_moved_out" (patch_move_relationships.py): every id in
        relationship_sources -> this card (the relationship now lives on another card);
    (c) action "relationship_removed" on the INVESTOR card with a "target"
        (patch_orange_cb.py, 2026-10-19): this card -> target;
    (d) the entries of 2026-03-28 with field "relationships", new null and old = a
        legacy id string ("REL-0009"; these ids are NOT today's relationship ids).
        The three known ones are in the fixed table LEGACY_REMOVALS ((old id, name in
        the description) -> investor, checked by hand on 2026-12-09; the company is
        the card that carries the entry); any other such entry is resolved
        from the description "Removed spurious relationship: <name> not found ..."
        against the IV-* cards whose name contains <name> as whole words; if no card or
        more than one canonical card matches, the entry is listed as unresolved and
        nothing is skipped.
  Every id is resolved to its canonical card (merges), so a removal recorded on a card
  that was later merged still counts. Relationships of other types are ignored.
  A removal followed, later in history, by an entry that adds the same pair back
  (field "relationships", old null, new = the relationship, as add_investment.py
  writes it) no longer counts: a deliberate restore is never undone by this script.
  Order of the entries of a pair: date (or datestamp), then reading order (cards in
  database order, entries in history order). On the same date, an entry on a card that
  comes later in the database wins: e.g. a (c) removal on an IV-* card beats a restore
  on the IN-* target written the same day, whatever the real order was.
  Restoring a removed pair is done with add_investment.py (primary source), never by
  this import; this script does not block it.
  The report also lists: pairs skipped because the investor (or the company) is a
  retired card without an active canonical card; and every new relationship towards
  a company that has removed investors, with their names, so that a renamed investor
  (another spelling on Crunchbase, hence a new IV-*) can be checked by a person.
  When nothing changes (no new IV-*, no new relationship, no Wikidata match) the file
  is not written, so _updated does not move.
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

# Flags are parsed with argparse so that --help and any unknown flag stop the script before it touches the
# database (until 2026-11-19 sys.argv was searched by hand: `--help` ran the import and wrote the file).
_ap = argparse.ArgumentParser(description="Create IV-* entities and investment relationships from "
                                          "sources.crunchbase.top_investors (writes docs/data/database.json, "
                                          "or the --db file, unless --dry-run). Pairs removed earlier and "
                                          "recorded in history[] are skipped and listed.")
_ap.add_argument("--dry-run", action="store_true", help="print what would be done; no DB changes")
_ap.add_argument("--wikidata", action="store_true", help="search Wikidata (country/HQ) for the new investors (~2 s each)")
_ap.add_argument("--force-wikidata", action="store_true", help="with --wikidata, re-fetch all investors, not only those without sources.wikidata")
_ap.add_argument("--db", metavar="PATH", default=None,
                 help="database file to read and write (default: docs/data/database.json)")
_args = _ap.parse_args()
if _args.db is not None:
    DATABASE_PATH = os.path.abspath(_args.db)
    if not os.path.isfile(DATABASE_PATH):
        _ap.error(f"--db: database file not found: {_args.db}")   # exit 2, nothing written
DRY_RUN        = _args.dry_run
DO_WIKIDATA    = _args.wikidata
FORCE_WIKIDATA = _args.force_wikidata

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
WD_API          = "https://www.wikidata.org/w/api.php"
USER_AGENT      = "infonodes-refactoringDB/1.0 (https://github.com/infonodesETS/manintheloop)"
DELAY           = 2.0   # seconds between Wikidata requests
BACKOFF         = [5, 10, 20]

# Known types for common VC / PE firm keywords → stored in entity.type
_VC_KEYWORDS  = {"ventures", "venture", "capital", "partners", "fund", "equity",
                 "growth", "invest", "asset", "management", "advisors", "advisory"}
_GOV_KEYWORDS = {"bank", "agency", "authority", "government", "ministry",
                 "department", "commission", "bundesbank", "bpifrance"}

# Wikidata descriptions that clearly indicate a non-investor entity.
# Used to reject label matches that pass P31/Q43229 only because Wikidata's
# "organisation" class is broad enough to include restaurants, bands, etc.
_NON_INVESTOR_SIGNALS = frozenset([
    "restaurant",   # e.g. "Restaurant in Dublin, Ireland"
    "hamlet",       # e.g. "hamlet in Berkshire County, Massachusetts"
    "municipality", # e.g. "city and municipality in the Netherlands"
    "parish",       # e.g. "parish of Stapylton County, New South Wales"
    " band",        # e.g. "American Band", "Japanese rock band" (space guards against "broadband")
    "record label", # e.g. "record label"
    "legal entity", # e.g. "legal entity in Latvia" (non-investor holding structure)
])


def investor_type(name: str) -> str:
    low = name.lower()
    words = set(re.split(r"[\s\-&]+", low))
    if words & _GOV_KEYWORDS:
        return "public_fund"
    if words & _VC_KEYWORDS:
        return "fund"
    return "investor"


# ── Wikidata helpers ──────────────────────────────────────────────────────────

def _http_get(url: str, params: dict | None = None, post_data: bytes | None = None) -> dict:
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(
        url,
        data=post_data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    for attempt, wait in enumerate([0] + BACKOFF):
        if wait:
            print(f"    [429] rate limit — waiting {wait}s")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < len(BACKOFF):
                continue
            raise
    raise RuntimeError(f"All retries exhausted: {url}")


def sparql_query(q: str) -> list[dict]:
    data = _http_get(
        SPARQL_ENDPOINT,
        params={"query": q, "format": "json"},
    )
    return data.get("results", {}).get("bindings", [])


def search_investor_wikidata(name: str) -> dict | None:
    """
    Search Wikidata for an investor/fund by name.
    Returns dict with {qid, label, description, country, hq_city} or None.
    """
    # SPARQL: find org with matching label + is-a organisation/company/fund/bank
    q = f"""
SELECT ?item ?itemLabel ?itemDescription ?countryLabel ?hqLabel WHERE {{
  ?item rdfs:label "{name}"@en.
  ?item wdt:P31/wdt:P279* wd:Q43229.
  OPTIONAL {{ ?item wdt:P17 ?country. }}
  OPTIONAL {{ ?item wdt:P159 ?hq. }}
  SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }}
}}
LIMIT 3
"""
    try:
        rows = sparql_query(q)
    except Exception as e:
        print(f"    SPARQL error for '{name}': {e}")
        return None

    if not rows:
        return None

    row = rows[0]
    qid     = row["item"]["value"].rsplit("/", 1)[-1]
    label   = row.get("itemLabel", {}).get("value", name)
    desc    = row.get("itemDescription", {}).get("value", "")
    country = row.get("countryLabel", {}).get("value")
    hq      = row.get("hqLabel", {}).get("value")

    # Reject if description contains a clear non-investor signal.
    # Wikidata Q43229 (organisation) is too broad — it includes restaurants,
    # bands, record labels, and geographic entities that share investor names.
    if desc:
        low = desc.lower()
        for sig in _NON_INVESTOR_SIGNALS:
            if sig in low:
                print(f"    [skipped {qid}] non-investor description: {desc!r}")
                return None

    return {"qid": qid, "label": label, "description": desc, "country": country, "hq": hq}


# ── ID generator ──────────────────────────────────────────────────────────────

def next_iv_id(entities: list[dict]) -> str:
    nums = [int(e["id"].split("-")[1]) for e in entities if e["id"].startswith("IV-")]
    n = max(nums, default=0) + 1
    return f"IV-{n:04d}"


def make_iv_entity(name: str, iv_id: str) -> dict:
    return {
        "id":         iv_id,
        "type":       investor_type(name),
        "roles":      ["investor"],
        "name":       name,
        "sector":     None,
        "wikidata_id": None,
        "sources": {
            "edf":        None,
            "ishares":    None,
            "crunchbase": None,
            "infonodes":  {"extracted_at": TODAY, "sector": None, "country": None,
                           "tax_id": None, "main_focus": None, "wikipedia_url": None, "website": None},
            "wikidata":   None,
        },
        "history": [{
            "date":        TODAY,
            "source":      "crunchbase",
            "author":      "import_investors_crunchbase.py",
            "field":       "*",
            "old":         None,
            "new":         None,
            "description": f"Investor entity created from crunchbase.top_investors reference",
        }],
        "validation": [{
            "status":      "needs_review",
            "description": "Auto-created from Crunchbase top_investors list. Country/HQ pending Wikidata enrichment.",
            "author":      "import_investors_crunchbase.py",
            "datestamp":   TODAY,
        }],
        "tags": [],
    }


def make_relationship(inv_id: str, co_id: str) -> dict:
    return {
        "source":     inv_id,
        "target":     co_id,
        "type":       "investment",
        "source_ref": "crunchbase_top_investors",
        "created_at": TODAY,
    }


# ── Main ──────────────────────────────────────────────────────────────────────

def canonical_of(e: dict, by_id: dict) -> dict:
    """Follow entity_retired -> canonical until an active entity is reached."""
    for _ in range(10):
        cano = next((h.get("canonical") for h in e.get("history", []) if h.get("action") == "entity_retired"), None)
        if not cano or cano not in by_id:
            return e
        e = by_id[cano]
    return e


def is_retired(e: dict) -> bool:
    return any(h.get("action") == "entity_retired" for h in e.get("history") or [])


_LEGACY_REMOVED = re.compile(r"^Removed spurious relationship: (.+?) not found", re.IGNORECASE)

# Form (d), known entries of 2026-03-28, resolved by hand on 2026-12-09 (Gongolo's review): (old legacy id,
# name in the description) -> investor card. The legacy ids are those of the old database (today REL-0009 etc.
# are other relationships), so the key also holds the name. The target is the card that carries the entry.
# The 4th entry of that day (REL-0017, Amazon -> Amazon) is a self-loop and is not a removal to block.
LEGACY_REMOVALS = {
    ("REL-0009", "HTGF"):                        "IV-0630",   # -> IN-1227 Alpine Eagle
    ("REL-0094", "Entropy Industrial Capital"):  "IV-0625",   # -> IN-1233 Delian (restored 2026-12-06)
    ("REL-0134", "European Investment Fund"):    "IV-0196",   # -> IN-1235 ICEYE
}


def removed_investment_pairs(entities: list[dict], by_id: dict) -> tuple[dict, list]:
    """Pairs (canonical investor id, canonical company id) whose investment relationship was removed
    and not added back afterwards, read from history[] (rules in the module docstring, REMOVED
    RELATIONSHIPS). Returns ({pair: info of the last removal}, [unresolved legacy entries])."""
    def cid(x):
        e = by_id.get(x)
        return canonical_of(e, by_id)["id"] if e else x

    iv_cards = [e for e in entities if e["id"].startswith("IV-")]
    events: dict[tuple[str, str], tuple] = {}   # pair -> (order key, "removed"/"added", info)
    unresolved: list[tuple[str, str]] = []
    seq = 0

    def note(pair, kind, card, h):
        nonlocal seq
        seq += 1
        key = (str(h.get("date") or h.get("datestamp") or ""), seq)
        if pair not in events or key >= events[pair][0]:
            events[pair] = (key, kind, {"card": card, "date": h.get("date") or h.get("datestamp"),
                                        "author": h.get("author"), "action": h.get("action")})

    for e in entities:
        for h in e.get("history") or []:
            old, new = h.get("old"), h.get("new")
            if h.get("field") == "relationships" and new is None and old is not None:
                if isinstance(old, str):                                   # (d) legacy REL id, 2026-03-28
                    m = _LEGACY_REMOVED.match(str(h.get("description") or ""))
                    if not m:
                        continue                                           # e.g. the Amazon self-loop
                    fixed = LEGACY_REMOVALS.get((old, m.group(1).strip()))
                    if fixed and fixed in by_id:
                        hits = {cid(fixed)}                                # fixed table first
                    else:
                        pat = re.compile(r"(?<!\w)" + re.escape(m.group(1).strip()) + r"(?!\w)", re.IGNORECASE)
                        hits = {cid(iv["id"]) for iv in iv_cards if pat.search(iv.get("name") or "")}
                    if len(hits) == 1:
                        note((hits.pop(), cid(e["id"])), "removed", e["id"], h)
                    else:
                        unresolved.append((e["id"], f"{old}: {m.group(1)!r} matches {len(hits)} IV-* cards"))
                    continue
                for r in (old if isinstance(old, list) else [old]):       # (a)
                    if isinstance(r, dict) and r.get("type") == "investment" and r.get("source") and r.get("target"):
                        note((cid(r["source"]), cid(r["target"])), "removed", e["id"], h)
            elif h.get("action") == "relationships_moved_out":            # (b)
                for s in h.get("relationship_sources") or []:
                    note((cid(s), cid(e["id"])), "removed", e["id"], h)
            elif h.get("action") == "relationship_removed" and h.get("target"):   # (c) on the investor card
                note((cid(e["id"]), cid(h["target"])), "removed", e["id"], h)
            elif (h.get("field") == "relationships" and old is None and isinstance(new, dict)
                  and new.get("type") == "investment" and new.get("source") and new.get("target")):
                note((cid(new["source"]), cid(new["target"])), "added", e["id"], h)   # add_investment.py

    return {p: info for p, (_, kind, info) in events.items() if kind == "removed"}, unresolved


def main():
    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    entities      = db["entities"]
    relationships = db["relationships"]

    # Build lookup: name (lowercased) → IV entity
    name_to_iv: dict[str, dict] = {}
    for e in entities:
        if e["id"].startswith("IV-"):
            name_to_iv[e["name"].lower()] = e

    by_id = {e["id"]: e for e in entities}
    # Active IN-* entities by lowercased name (to flag possible dual-role investors)
    name_to_in: dict[str, dict] = {}
    for e in entities:
        if e["id"].startswith("IN-") and canonical_of(e, by_id) is e:
            name_to_in.setdefault(e["name"].lower(), e)
    possible_dual_role: list[tuple[str, str]] = []

    # Build lookup: (inv_id, co_id) → existing relationship
    rel_pairs: set[tuple[str, str]] = {(r["source"], r["target"]) for r in relationships}
    # Pairs removed on purpose and recorded in history[]: never created again here (2026-12-09)
    removed_pairs, unresolved_removals = removed_investment_pairs(entities, by_id)
    skipped_removed: list[tuple[str, str, dict]] = []

    new_entities: list[dict]      = []
    new_relationships: list[dict] = []

    companies_with_investors = [
        e for e in entities
        if e["id"].startswith("IN-") and e.get("sources", {}).get("crunchbase", {}) and
           e["sources"]["crunchbase"].get("top_investors")
    ]

    print(f"Companies with top_investors: {len(companies_with_investors)}")

    # Collect all unique investor names (preserving first-seen casing)
    seen_names: dict[str, str] = {}  # lowercase → canonical name
    for co in companies_with_investors:
        for name in co["sources"]["crunchbase"]["top_investors"]:
            key = name.strip().lower()
            if key and key not in seen_names:
                seen_names[key] = name.strip()

    print(f"Unique investor names: {len(seen_names)}")

    # Create IV entities for new investors
    for key, name in sorted(seen_names.items()):
        if key in name_to_iv:
            continue  # already exists
        if key in name_to_in:
            possible_dual_role.append((name, name_to_in[key]["id"]))
            continue  # same name as an active company: reviewed by a person, not created here
        iv_id  = next_iv_id(entities + new_entities)
        iv_ent = make_iv_entity(name, iv_id)
        new_entities.append(iv_ent)
        name_to_iv[key] = iv_ent
        entities.append(iv_ent)  # keep next_iv_id consistent

    print(f"New IV entities to create: {len(new_entities)}")

    # Create relationships
    skipped_retired: list[tuple[str, str]] = []   # (investor id or name, company id): retired without canonical
    for co in companies_with_investors:
        co = canonical_of(co, by_id)   # retired IN-* (merged duplicate) -> its winner, which carries the same block
        if is_retired(co):             # retired without an active canonical card: no relationship towards it
            skipped_retired.append(("*", co["id"]))
            continue
        for name in ((co["sources"].get("crunchbase") or {}).get("top_investors") or []):
            key    = name.strip().lower()
            iv_ent = name_to_iv.get(key)
            if not iv_ent:
                continue
            iv_ent = canonical_of(iv_ent, by_id)   # retired IV-* -> its winner
            if is_retired(iv_ent):                  # retired without canonical (e.g. IV-0388): never a source
                if (iv_ent["id"], co["id"]) not in skipped_retired:
                    skipped_retired.append((iv_ent["id"], co["id"]))
                continue
            if iv_ent["id"] == co["id"]:
                continue                            # never a self-loop (Amazon -> Amazon)
            pair = (iv_ent["id"], co["id"])
            if pair in rel_pairs:
                continue
            if pair in removed_pairs and iv_ent["id"] in by_id:   # a new IV-* has no history: never skipped
                if all(p[:2] != pair for p in skipped_removed):
                    skipped_removed.append((pair[0], pair[1], removed_pairs[pair]))
                continue                            # removed earlier on purpose (history): not re-created
            new_relationships.append(make_relationship(iv_ent["id"], co["id"]))
            rel_pairs.add(pair)

    print(f"New relationships to create: {len(new_relationships)}")
    print(f"Skipped, removed earlier (recorded in history[]): {len(skipped_removed)}")
    for s, t, info in skipped_removed:
        print(f"  - {s} ({by_id[s].get('name')}) -> {t} ({by_id[t].get('name')}): removed {info['date']} "
              f"by {info['author']} (history of {info['card']})")
    if unresolved_removals:
        print(f"Legacy removal entries not resolved to one investor (nothing skipped for them): "
              f"{len(unresolved_removals)}")
        for card, why in unresolved_removals:
            print(f"  - {card}: {why}")
    if skipped_retired:
        print(f"Skipped, card retired without an active canonical card: {len(skipped_retired)}")
        for s, t in skipped_retired:
            print(f"  - {s} -> {t}" if s != "*" else f"  - company {t}: all its top_investors")
    # Names that may be a removed investor under another spelling (a new IV-* escapes the id check)
    removed_by_target: dict[str, list[str]] = {}
    existing_pairs = {(r["source"], r["target"]) for r in relationships}   # before this run
    for (s, t) in removed_pairs:
        if (s, t) in existing_pairs:
            continue                                # removed once, present again (e.g. HTGF -> Alpine Eagle)
        removed_by_target.setdefault(t, []).append(s)
    to_check = [r for r in new_relationships if r["target"] in removed_by_target]
    print(f"New relationships towards a company with removed investors (check the name is not one of them): "
          f"{len(to_check)}")
    for r in to_check:
        src = next((e for e in entities if e["id"] == r["source"]), {})
        gone = ", ".join(f"{s} ({(by_id.get(s) or {}).get('name')})" for s in sorted(removed_by_target[r["target"]]))
        print(f"  - {r['source']} ({src.get('name')}) -> {r['target']} ({by_id[r['target']].get('name')}); "
              f"removed earlier: {gone}")
    if possible_dual_role:
        print(f"Possible dual role (IV-* not created, same name as an active IN-*): {len(possible_dual_role)}")
        for n, i in possible_dual_role:
            print(f"  - {n!r} = {i}")

    # Wikidata enrichment
    matched = 0
    if DO_WIKIDATA:
        to_enrich = [
            e for e in (new_entities if not FORCE_WIKIDATA
                        else [e for e in entities if e["id"].startswith("IV-")])
            if not e.get("wikidata_id") and not (e.get("sources", {}).get("wikidata"))
        ]
        print(f"\nWikidata lookup for {len(to_enrich)} investors (~{len(to_enrich)*2}s)…")
        for i, iv in enumerate(to_enrich, 1):
            print(f"  [{i}/{len(to_enrich)}] {iv['name']}", end="", flush=True)
            time.sleep(DELAY)
            result = search_investor_wikidata(iv["name"])
            if result:
                iv["wikidata_id"] = result["qid"]
                iv["sources"]["wikidata"] = {
                    "retrieved_at": TODAY,
                    "label":        result["label"],
                    "description":  result["description"],
                    "country":      result["country"],
                    "headquarters": result["hq"],
                    "official_website": None,
                    "isin": None, "employees": None, "wikipedia_url": None,
                    "instance_of": [], "inception": None, "aliases": [],
                }
                iv["history"].append({
                    "date":        TODAY,
                    "source":      "wikidata",
                    "author":      "import_investors_crunchbase.py",
                    "field":       "sources.wikidata",
                    "old":         None,
                    "new":         f"QID {result['qid']}, country={result['country']}",
                    "description": f"Wikidata enrichment via SPARQL label search",
                })
                print(f" → {result['qid']} ({result.get('country', 'no country')})")
                matched += 1
            else:
                print(" → not found")
        print(f"\nWikidata matched: {matched}/{len(to_enrich)}")

    if DRY_RUN:
        print("\n[DRY RUN] No changes written.")
        return

    if not new_entities and not new_relationships and not matched:
        print(f"\nNothing to write: +0 IV entities, +0 relationships ({len(skipped_removed)} removed earlier, "
              f"skipped); {DATABASE_PATH} not rewritten, _updated unchanged")
        return

    # Commit (entities list is already mutated in-place via append above)
    db["relationships"] = relationships + new_relationships
    db["_updated"]      = TODAY

    with open(DATABASE_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

    print(f"\nDB updated: +{len(new_entities)} IV entities, +{len(new_relationships)} relationships "
          f"({len(skipped_removed)} removed earlier, skipped) -> {DATABASE_PATH}")


if __name__ == "__main__":
    main()
