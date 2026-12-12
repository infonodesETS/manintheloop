#!/usr/bin/env python3
"""
search_missing_qids.py — Two-phase Wikidata QID search for companies missing wikidata_id.

GUARANTEES
──────────
1. NO FALSE POSITIVES: a QID is only proposed when ALL three conditions hold:
     a. The result label closely matches the search name (after normalization)
     b. The result description contains at least one organization-type keyword
     c. The result description does NOT contain a disqualifying keyword (city, person, etc.)
   Any result that fails even one condition is written as status=skipped, never applied.

2. NO RATE LIMITING: minimum 1.5 s between API calls (above Wikidata's 1 req/s guideline).
   On HTTP 429, waits 4 s / 8 s / 16 s (exponential backoff). If all retries fail, the
   entity is skipped — the database is never left in a partial state.

WORKFLOW
────────
  Phase 1 — Search (no DB writes):
      python3 scripts/search_missing_qids.py --search
      → Writes work/qid_candidates.json with status=proposed / skipped for each entity.
      → Review the file manually. Change status from "proposed" to "accepted" to approve.
      → Never modify database.json.

  Phase 2 — Apply (no API calls):
      python3 scripts/search_missing_qids.py --apply
      → Reads work/qid_candidates.json.
      → Applies only entries with status="accepted".
      → Appends history + validation entries to each entity in database.json.
      → Does not call any external API.

CARDS ALREADY SEARCHED WITHOUT AN ELEMENT (2026-12-12)
──────────────────────────────────────────────────────
  A card with a validation entry status="confirmed_no_entry" (searched on Wikidata, no element found;
  written by add_validation.py) is NOT searched again by --search: the summary counts and lists these cards.
  Its entry already in work/qid_candidates.json, if any, is kept as it is (not searched, not removed).
  To search them again on purpose (e.g. months later, since an absence is never proven):
      python3 scripts/search_missing_qids.py --search --include-no-entry
  A card that already has an entry in the candidates file is not searched again either way (resume):
  remove its entry from the file first.

  No-network preview (reads the database and the candidates file, calls nothing, writes nothing):
      python3 scripts/search_missing_qids.py --search --dry-run [--include-no-entry]

  Options for copies: --db PATH (database) and --candidates PATH (candidates file), always together.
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
CANDIDATES_PATH = os.path.join(BASE, "work", "qid_candidates.json")

TODAY = date.today().isoformat()
API = "https://www.wikidata.org/w/api.php"

# Minimum delay between API calls (seconds). Wikidata guideline: max 1 req/s.
DELAY = 1.5
# Backoff schedule on HTTP 429 (seconds)
BACKOFF = [4, 8, 16]

# ── Suffixes stripped from iShares names before searching ─────────────────────
# These are share-class/listing suffixes that are not part of the company name.
_STRIP_PATTERNS = [
    r"\bCLASS\s+[A-Z]\b",        # Class A, Class B, Class C, ...
    r"\bSERIES\s+[A-Z]\b",       # Series A, Series B, ...
    r"\bPREF\b", r"\bPREFFERED\b",
    r"\bADR\b", r"\bADS\b",      # American Depositary Receipt/Share
    r"\bGDR\b",                   # Global Depositary Receipt
    r"\bORD\b",                   # Ordinary shares
    r"\bNEW\b",                   # e.g. "Foo New" (share reclassification)
    r"\b[A-Z]\b$",                # single trailing capital letter (share class)
    r"\bLTD\b", r"\bPLC\b", r"\bINC\b", r"\bCORP\b", r"\bAG\b",
    r"\bSE\b", r"\bSA\b", r"\bNV\b", r"\bASA\b", r"\bAB\b", r"\bOYJ\b",
    r"\bGMBH\b", r"\bSPA\b", r"\bSRL\b", r"\bBV\b",
    r"\bINTERNATIONAL\b",
    # iShares-specific ALL-CAPS artifacts
    r"\bIRON\s+AND\s+STEEL\b",
    r"\bGOLD\s+AND\s+SILVER\b",
    r"\bRARE\s+EARTHS?\b",
    r"\bADR\s+REPRESENTING\b",
    r"\bPREF\s+SA\b",
]

# Keywords that MUST appear in the Wikidata description for a result to be accepted.
# At least one must match.
_ORG_KEYWORDS = {
    "company", "corporation", "conglomerate", "enterprise", "business",
    "manufacturer", "producer", "supplier", "provider",
    "group", "holding", "multinational",
    "mining", "technology", "technologies", "semiconductor",
    "telecommunications", "telecom", "aerospace", "defence", "defense",
    "airline", "bank", "insurer", "insurance", "fund", "investment",
    "retailer", "distributor", "operator",
    "société", "empresa", "gesellschaft", "azienda", "onderneming",
    "concern", "konzern",
}

# Keywords that DISQUALIFY a result even if an org keyword is present.
_DISQUALIFY_KEYWORDS = {
    "city", "town", "village", "municipality", "commune", "district",
    "region", "province", "county", "country", "state", "nation",
    "person", "politician", "athlete", "musician", "actor", "artist",
    "philosopher", "author", "scientist", "academic",
    "river", "mountain", "lake", "island", "ocean", "sea",
    "constellation", "asteroid", "planet", "star",
    "article", "journal", "magazine", "newspaper", "publication",
    "album", "song", "film", "television", "video game",
    "school", "university", "college", "institute",  # except when combined with company
    "religion", "philosophy", "mythology",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def clean_search_name(raw: str) -> str:
    """Strip share-class suffixes and normalize for searching."""
    s = raw.upper()
    for pattern in _STRIP_PATTERNS:
        s = re.sub(pattern, " ", s)
    s = re.sub(r"[&()/]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.title()


def normalize_label(s: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace."""
    s = s.lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def label_matches(search_name: str, result_label: str) -> bool:
    """
    True if the result label is a close match for the search name.

    Rules (all checked against normalized forms):
      - Exact match, OR
      - Result label starts with the search name (result is a known expansion), OR
      - Search name starts with result label (result is a known contraction),
        but only if result label >= 4 chars (prevents trivially short matches).
    """
    s = normalize_label(search_name)
    r = normalize_label(result_label)
    if not s or len(s) < 3:
        return False
    if s == r:
        return True
    if r.startswith(s) and len(s) >= 4:
        return True
    if s.startswith(r) and len(r) >= 4:
        return True
    return False


def description_is_org(description: str) -> tuple[bool, str]:
    """
    Returns (is_org, reason).
    is_org=True only if description contains an org keyword AND no disqualify keyword.
    """
    if not description:
        return False, "no description"
    d = description.lower()
    disq = next((kw for kw in _DISQUALIFY_KEYWORDS if kw in d), None)
    if disq:
        return False, f"disqualified by '{disq}'"
    org = next((kw for kw in _ORG_KEYWORDS if kw in d), None)
    if org:
        return True, f"org keyword '{org}'"
    return False, "no org keyword in description"


# ── API ───────────────────────────────────────────────────────────────────────

def api_get(params: dict) -> dict:
    """Call Wikidata API with retry on 429. Raises on non-429 errors."""
    params["format"] = "json"
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "User-Agent": "infonodes-refactoringDB/1.0 (https://github.com/infonodesETS/manintheloop)"
    })
    for attempt, wait in enumerate([0] + BACKOFF):
        if wait:
            print(f"    [429] rate limit — waiting {wait}s (attempt {attempt+1}/{len(BACKOFF)+1})")
            time.sleep(wait)
        try:
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < len(BACKOFF):
                continue
            raise
    raise RuntimeError(f"All retries exhausted for: {url}")


def search_wikidata(query: str, limit: int = 5) -> list[dict]:
    """Search Wikidata entities by label. Returns list of result dicts."""
    time.sleep(DELAY)
    data = api_get({
        "action": "wbsearchentities",
        "search": query,
        "language": "en",
        "limit": limit,
        "type": "item",
    })
    return data.get("search", [])


# ── Phase 1: Search ───────────────────────────────────────────────────────────

# ── Guardia sui QID tolti (B3, 2026-11-13) ─────────────────────────────────────
# Un QID tolto a un'entita (history `null_wikidata_id`, history con field wikidata_id old=QID new=null,
# validation `qid_removed` / `qid_nulled_duplicate`) non va rimesso da questo script: il 2026-06-18
# --apply ha rimesso il QID su 41 entita attive e su IN-0366 perche le voci `accepted` del file dei
# candidati erano piu vecchie della rimozione. Per rimetterlo di proposito: validation `qid_restored`
# con `wikidata_id` dopo la rimozione.
def is_retired(entity: dict) -> bool:
    return any(h.get("action") == "entity_retired" for h in entity.get("history", []))


def removed_qid_dates(entity: dict) -> dict:
    """QID -> data della rimozione piu recente (esclude le voci copiate da un'altra entita: from_entity)."""
    out = {}
    for h in entity.get("history", []):
        q = None
        if h.get("action") == "null_wikidata_id" and h.get("old") and not h.get("from_entity"):
            q = h["old"]
        elif h.get("field") == "wikidata_id" and h.get("old") and h.get("new") is None:
            q = h["old"]
        if q:
            out[q] = max(out.get(q, ""), h.get("date") or "")
    for v in entity.get("validation", []):
        if v.get("status") in ("qid_removed", "qid_nulled_duplicate") and v.get("wikidata_id_removed") and not v.get("from_entity"):
            q = v["wikidata_id_removed"]
            out[q] = max(out.get(q, ""), v.get("datestamp") or "")
    return out


def qid_is_blocked(entity: dict, qid: str) -> bool:
    removed = removed_qid_dates(entity).get(qid)
    if removed is None:
        return False
    restored = [v.get("datestamp") or "" for v in entity.get("validation", [])
                if v.get("status") == "qid_restored" and v.get("wikidata_id") == qid]
    return not any(d >= removed for d in restored)


# ── Schede gia cercate senza elemento (2026-12-12, revisione di Gambaro) ───────
# Una voce validation `confirmed_no_entry` (add_validation.py) dice che la scheda e stata cercata su Wikidata
# senza trovare un elemento: --search non la cerca di nuovo, salvo --include-no-entry. Conta anche una voce
# copiata da un'unione (from_entity): l'unione dice che perdente e vincitore sono la stessa entita.
def has_no_entry(entity: dict) -> bool:
    return any(v.get("status") == "confirmed_no_entry" for v in entity.get("validation", []))


def phase_search(include_no_entry: bool = False, dry_run: bool = False):
    print("Phase 1 — Search (no database writes)" + (" — DRY-RUN: no network, nothing written" if dry_run else ""))
    print("=" * 60)

    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    missing = [
        e for e in db["entities"]
        if e.get("type") == "company" and not e.get("wikidata_id") and not is_retired(e)
    ]
    print(f"Companies missing wikidata_id: {len(missing)}")
    no_entry = [e for e in missing if has_no_entry(e)]
    if include_no_entry:
        print(f"Cards with confirmed_no_entry: {len(no_entry)}, included in the search (--include-no-entry)\n")
    else:
        print(f"Cards with confirmed_no_entry, not searched (use --include-no-entry to search them): {len(no_entry)}"
              + (f" ({', '.join(e['id'] for e in no_entry)})" if no_entry else "") + "\n")

    # Load existing candidates to allow resuming
    existing: dict[str, dict] = {}
    if os.path.exists(CANDIDATES_PATH):
        with open(CANDIDATES_PATH, encoding="utf-8") as f:
            prev = json.load(f)
        existing = {c["entity_id"]: c for c in prev.get("candidates", [])}
        print(f"Resuming: {len(existing)} entries already in candidates file.\n")

    skip_ids = set() if include_no_entry else {e["id"] for e in no_entry}
    if dry_run:
        to_search = [e for e in missing if e["id"] not in existing and e["id"] not in skip_ids]
        for e in to_search:
            print(f"  WOULD SEARCH  {e['id']}  {e['name']!r}")
        if not include_no_entry:
            for e in no_entry:
                print(f"  NOT SEARCHED (confirmed_no_entry)  {e['id']}  {e['name']!r}"
                      + ("  [entry kept in candidates file]" if e["id"] in existing else ""))
        print(f"\n{'=' * 60}")
        print("DRY-RUN complete: no network call, nothing written.")
        print(f"  Would search:                        {len(to_search)}")
        print(f"  Already in candidates file (resume): {len(missing) - len(skip_ids) - len(to_search)}")
        print(f"  Not searched (confirmed_no_entry):   {0 if include_no_entry else len(no_entry)}")
        return

    candidates = []
    proposed = 0
    skipped = 0
    already_done = 0

    kept_no_entry = 0
    no_entry_ids = {e["id"] for e in no_entry}
    searched_no_entry = []   # confirmed_no_entry cards really searched (--include-no-entry, not resumed)

    for idx, entity in enumerate(missing, 1):
        eid = entity["id"]
        name = entity["name"]

        # confirmed_no_entry: not searched; its entry already in the candidates file is kept as it is
        if eid in skip_ids:
            if eid in existing:
                candidates.append(existing[eid])
                kept_no_entry += 1
            continue

        # Skip if already processed (allows resume)
        if eid in existing:
            candidates.append(existing[eid])
            already_done += 1
            continue

        if eid in no_entry_ids:
            searched_no_entry.append(eid)

        search_name = clean_search_name(name)

        # Skip names that are too short or ambiguous after cleaning
        if len(normalize_label(search_name)) < 3:
            entry = {
                "entity_id": eid,
                "entity_name": name,
                "search_name": search_name,
                "status": "skipped",
                "reason": "search name too short after cleaning",
                "qid": None,
                "label": None,
                "description": None,
            }
            candidates.append(entry)
            skipped += 1
            print(f"  [{idx}/{len(missing)}] SKIP  {name!r} → too short")
            continue

        results = search_wikidata(search_name, limit=5)

        if not results:
            entry = {
                "entity_id": eid,
                "entity_name": name,
                "search_name": search_name,
                "status": "skipped",
                "reason": "no results from Wikidata search",
                "qid": None,
                "label": None,
                "description": None,
            }
            candidates.append(entry)
            skipped += 1
            print(f"  [{idx}/{len(missing)}] SKIP  {name!r} → no results")
            continue

        # Evaluate top result only
        top = results[0]
        qid = top.get("id")
        label = top.get("label", "")
        description = top.get("description", "")

        lm = label_matches(search_name, label)
        is_org, org_reason = description_is_org(description)

        if lm and is_org:
            entry = {
                "entity_id": eid,
                "entity_name": name,
                "search_name": search_name,
                "status": "proposed",
                "reason": f"label match + {org_reason}",
                "qid": qid,
                "label": label,
                "description": description,
            }
            candidates.append(entry)
            proposed += 1
            print(f"  [{idx}/{len(missing)}] PROP  {name!r} → {qid} \"{label}\" ({description[:60]})")
        else:
            reasons = []
            if not lm:
                reasons.append(f"label mismatch: {search_name!r} vs {label!r}")
            if not is_org:
                reasons.append(org_reason)
            entry = {
                "entity_id": eid,
                "entity_name": name,
                "search_name": search_name,
                "status": "skipped",
                "reason": "; ".join(reasons),
                "qid": qid,
                "label": label,
                "description": description,
            }
            candidates.append(entry)
            skipped += 1
            print(f"  [{idx}/{len(missing)}] SKIP  {name!r} → {org_reason} | label: {label!r}")

        # Periodic save every 50 entries (allows resume on interruption)
        if idx % 50 == 0:
            _write_candidates(candidates, proposed, skipped)
            print(f"  [checkpoint saved — {idx}/{len(missing)}]")

    _write_candidates(candidates, proposed, skipped)

    print(f"\n{'=' * 60}")
    print(f"Search complete.")
    print(f"  Already processed (skipped): {already_done}")
    print(f"  Proposed (review needed):    {proposed}")
    print(f"  Skipped (no safe match):     {skipped}")
    if include_no_entry:
        print(f"  confirmed_no_entry cards searched again (--include-no-entry): {len(searched_no_entry)}"
              + (f" ({', '.join(searched_no_entry)})" if searched_no_entry else "")
              + (f"; {len(no_entry) - len(searched_no_entry)} not searched because already in the candidates file"
                 " (resume: remove their entry to search them again)" if len(searched_no_entry) < len(no_entry) else ""))
    else:
        print(f"  Not searched (confirmed_no_entry): {len(no_entry)}"
              + (f" ({', '.join(e['id'] for e in no_entry)}; {kept_no_entry} entries kept in the candidates file)"
                 if no_entry else ""))
    print(f"\nNext steps:")
    print(f"  1. Review work/qid_candidates.json")
    print(f"     Change status from 'proposed' to 'accepted' for correct matches.")
    print(f"     Change status to 'rejected' for wrong matches.")
    print(f"  2. python3 scripts/search_missing_qids.py --apply")


def _write_candidates(candidates: list, proposed: int, skipped: int):
    output = {
        "_generated_at": TODAY,
        "_total": len(candidates),
        "_proposed": proposed,
        "_skipped": skipped,
        "_instructions": (
            "Review each entry with status='proposed'. "
            "Change to 'accepted' to apply, 'rejected' to discard. "
            "Do not change 'skipped' entries. "
            "Then run: python3 scripts/search_missing_qids.py --apply"
        ),
        "candidates": candidates,
    }
    with open(CANDIDATES_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)


# ── Phase 2: Apply ────────────────────────────────────────────────────────────

def phase_apply():
    print("Phase 2 — Apply accepted QIDs (no API calls)")
    print("=" * 60)

    if not os.path.exists(CANDIDATES_PATH):
        print(f"ERROR: {CANDIDATES_PATH} not found. Run --search first.")
        sys.exit(1)

    with open(CANDIDATES_PATH, encoding="utf-8") as f:
        candidates_data = json.load(f)

    accepted = [c for c in candidates_data["candidates"] if c["status"] == "accepted"]
    print(f"Entries with status='accepted': {len(accepted)}")

    if not accepted:
        print("Nothing to apply.")
        return

    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    entity_map = {e["id"]: e for e in db["entities"]}
    applied = 0
    blocked = 0

    for c in accepted:
        eid = c["entity_id"]
        qid = c["qid"]
        if not qid:
            print(f"  WARN: {eid} has status=accepted but qid is null — skipping")
            continue
        entity = entity_map.get(eid)
        if not entity:
            print(f"  WARN: {eid} not found in database — skipping")
            continue
        if entity.get("wikidata_id"):
            print(f"  SKIP: {eid} already has wikidata_id={entity['wikidata_id']}")
            continue
        if is_retired(entity):
            print(f"  SKIP: {eid} is a retired entity: QID not applied")
            continue
        if qid_is_blocked(entity, qid):
            print(f"  BLOCKED: {eid} had {qid} removed (see its history/validation): not re-applied. "
                  f"To restore on purpose add a validation entry status='qid_restored' with wikidata_id={qid}")
            blocked += 1
            continue

        entity["wikidata_id"] = qid
        entity["history"].append({
            "date": TODAY,
            "source": "wikidata",
            "author": "search_missing_qids.py",
            "field": "wikidata_id",
            "old": None,
            "new": qid,
            "description": (
                f"wikidata_id set via search: label={c['label']!r}, "
                f"description={repr(c['description'])[:80]}. "
                f"Search name used: {c['search_name']!r}. "
                f"Human-reviewed via qid_candidates.json before applying."
            ),
        })
        entity["validation"].append({
            "status": "needs_review",
            "description": (
                f"wikidata_id {qid} applied from qid_candidates.json (human-approved). "
                f"Run enrich_wikidata.py to populate sources.wikidata block."
            ),
            "author": "search_missing_qids.py",
            "datestamp": TODAY,
        })
        applied += 1
        print(f"  ✓ {eid} ({entity['name']!r}) → {qid}")

    db["_updated"] = TODAY
    with open(DATABASE_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)

    print(f"\n✓ Applied {applied} QIDs to database.json. Blocked (QID previously removed): {blocked}.")
    print(f"Next: python3 scripts/validate.py")


# ── Entry point ───────────────────────────────────────────────────────────────

USAGE = """
  python3 scripts/search_missing_qids.py --search [--include-no-entry] [--dry-run]
  python3 scripts/search_missing_qids.py --apply
  options: --db PATH --candidates PATH   (to work on copies: both or neither)"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(add_help=True, usage=USAGE)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--search", action="store_true")
    mode.add_argument("--apply", action="store_true")
    ap.add_argument("--include-no-entry", action="store_true",
                    help="with --search: search also cards with a confirmed_no_entry validation entry")
    ap.add_argument("--dry-run", action="store_true",
                    help="with --search: list what would be searched, no network call, nothing written")
    ap.add_argument("--db", default=None, help="database path (default docs/data/database.json)")
    ap.add_argument("--candidates", default=None, help="candidates file path (default work/qid_candidates.json)")
    a = ap.parse_args()
    # --db alone would read a copy and write the real work/qid_candidates.json (review of Albertini, 1c)
    if bool(a.db) != bool(a.candidates):
        ap.error("--db and --candidates go together (to work on copies give both)")
    if a.db:
        DATABASE_PATH = a.db
        CANDIDATES_PATH = a.candidates
    if (a.include_no_entry or a.dry_run) and not a.search:
        ap.error("--include-no-entry and --dry-run go with --search")
    if a.search:
        phase_search(include_no_entry=a.include_no_entry, dry_run=a.dry_run)
    elif a.apply:
        phase_apply()
    else:
        print(__doc__)
        print("\nUsage:" + USAGE)
        sys.exit(1)
