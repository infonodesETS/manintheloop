#!/usr/bin/env python3
"""
build_edf_entities.py — Extract EDF participant organisations from edf_calls.json
and merge them into database.json.

For each unique organisation (by PIC):
  - Aggregates stats: total EU contribution, project count, call count, coordinator count.
  - Maps EDF type code to entity type:
      PRC → company
      HES → institution  (Higher Education)
      REC → institution  (Research org)
      PUB → government_agency
      OTH → institution
  - Tries to match against existing database.json entities by normalized name.
  - Match: adds sources.edf block + history entry (no new entity created).
    The block is compared without its extracted_at date: when nothing else
    changed, the entity is left untouched (no history entry, extracted_at
    kept), so extracted_at is the date the block content last changed.
    When several PICs lead to the same entity (crosswalk or exact name match),
    one block is written for all of them: identity fields (pic, eu_url,
    activity_type, type_code, sme, country, country_code, city, web_link) come
    from the primary PIC (the one already in the entity's block, else the first
    PIC met in edf_calls.json); total_eu_contribution is summed;
    project_count, call_count and coordinator_count count distinct projects,
    calls and coordinated projects.
    Every PIC keeps its own record in edf_orgs.json.
  - No match: creates new IN-NNNN entity with sources.edf.

PIC exceptions (scripts/data/edf_pic_exceptions.json, versioned, read when
present; --exceptions FILE for another file): one row per PIC with a reason and
a source, decided by a person. "new_entity": the PIC gets a new entity, no name
matching. "assign": the PIC goes to the given IN-/IV-NNNN entity, which must
exist and be active. A PIC already in edf_orgs.json keeps its db_id; a row that
contradicts it stops the script before anything is written.

The history entry of an updated sources.edf block keeps the previous block whole
in "old" (UPDATE_PROTOCOL principle 5).

Also writes docs/data/edf_orgs.json — a flat PIC-keyed index for reference.

Usage:
    python3 scripts/build_edf_entities.py [--dry-run] [--exceptions FILE]

Run from the refactoringDB/ root directory.
"""

import argparse
import copy
import json
import os
import re
import sys
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EDF_CALLS_PATH = os.path.join(BASE, "rawdata", "edf_calls.json")
DATABASE_PATH = os.path.join(BASE, "docs", "data", "database.json")
EDF_ORGS_PATH = os.path.join(BASE, "docs", "data", "edf_orgs.json")
# Versioned PIC exceptions (one row per PIC, with reason and source): read when present.
EXCEPTIONS_PATH = os.path.join(BASE, "scripts", "data", "edf_pic_exceptions.json")

TODAY = date.today().isoformat()

# ── Type code → entity type mapping ──────────────────────────────────────────
TYPE_MAP = {
    "PRC": "company",          # Private company
    "HES": "institution",      # Higher Education & Secondary
    "REC": "institution",      # Research organisation
    "PUB": "government_agency",
    "OTH": "institution",
}

# Legal suffixes to strip for name normalization (same pattern as parse_ishares.py)
_LEGAL_SUFFIXES = [
    r"\bCORPORATION\b", r"\bCORPORATE\b", r"\bCORPORA[TT]ION\b",
    r"\bCORP\b", r"\bLIMITED\b", r"\bLTD\b",
    r"\bINCORPORATED\b", r"\bINC\b",
    r"\bPUBLIC LIMITED COMPANY\b", r"\bPLC\b",
    r"\bSOCIETE ANONYME\b", r"\bS\.?A\.?\b",
    r"\bN\.?V\.?\b", r"\bGMBH\b", r"\bKGAA\b",
    r"\bAKTIENGESELLSCHAFT\b", r"\bAG\b",
    r"\bSE\b", r"\bSPA\b", r"\bS\.?P\.?A\.?\b",
    r"\bAB\b", r"\bASA\b", r"\bOYJ\b", r"\bOY\b",
    r"\bCOMPANY\b", r"\bCO\b",
    r"\bGROUP\b", r"\bGROUPE\b",
    r"\bHOLDINGS?\b",
    r"\bINTERNATIONAL\b", r"\bINTL\b",
    r"\bSH\b", r"\bCIA\b",
    r"\bGMBH\b", r"\bKG\b",
    r"\bSARL\b", r"\bSAS\b", r"\bSNC\b",
    r"\bBV\b", r"\bSRL\b",
    # German eingetragener Verein / eingetragene Genossenschaft, only at the end of the name (2026-12-12):
    # "FORSCHUNGSVERBUND BERLIN EV" -> "Forschungsverbund Berlin", as the cards were renamed in 2026-12.
    r"\bE\.?\s?V\.?\s*$", r"\bE\.?\s?G\.?\s*$",
]
# Stripped for matching only: kept in the display name of a new entity
# ("Universidad De Oviedo", not "De Oviedo"; fix of 2026-12-10).
_UNIVERSITY_WORDS = [
    r"\bUNIVERSITY\b", r"\bUNIVERSITÀ\b", r"\bUNIVERSIDAD\b",
    r"\bUNIVERSITÄT\b", r"\bUNIVERSITEIT\b", r"\bUNIVERSITE\b",
]


# Zero-width characters are removed, not turned into a space (U+200B zero width space, U+FEFF BOM).
_ZERO_WIDTH = re.compile("[\u200b\ufeff]")


def clean_spaces(text):
    """Normalise the spaces of a raw text, letters and case untouched (2026-12-11).

    Same function as in import_edf_projects.py. Line breaks, tabs and special spaces (U+00A0, U+202F,
    any Unicode space) become one space; zero-width characters (U+200B, U+FEFF) are removed; runs of
    spaces become one; ends are stripped. Seven raw organisation names have double spaces (e.g. PIC
    998627417 "LEONARDO - SOCIETA PER  AZIONI"): normalize_name already collapsed Unicode spaces, the
    zero-width characters were the gap. Non-strings are returned as is.
    """
    if not isinstance(text, str):
        return text
    return re.sub(r"\s+", " ", _ZERO_WIDTH.sub("", text)).strip()


def normalize_name(raw: str, strip_university: bool = True) -> str:
    """Strip legal suffixes and normalize to uppercase for comparison.

    strip_university=False keeps the words for "university" (display names only).
    Spaces are normalised first with clean_spaces (2026-12-11).
    """
    s = clean_spaces(raw).upper()
    for pattern in _LEGAL_SUFFIXES + (_UNIVERSITY_WORDS if strip_university else []):
        s = re.sub(pattern, " ", s)
    s = re.sub(r"[,.\-/&]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def significant_tokens(name_key: str, min_len: int = 3) -> list[str]:
    """Return tokens of length >= min_len for subset matching."""
    return [t for t in name_key.split() if len(t) >= min_len]


def clean_csv_name(raw: str) -> str:
    # Strip outer CSV quoting and unescape doubled double-quotes.
    # e.g. input:  '"NAME WITH ""NICKNAME"""'  →  output: 'NAME WITH "NICKNAME"'
    s = raw.strip()
    if s.startswith('"') and s.endswith('"'):
        s = s[1:-1]
    s = s.replace('""', '"')
    return s.strip()


def display_name(raw: str) -> str:
    """Title-case the name with CSV artifacts and legal suffixes stripped.

    The words for "university" are kept: stripping them left names such as
    "De Oviedo" or "Technische Eindhoven" (matching still ignores them).
    """
    cleaned = clean_csv_name(raw)
    key = normalize_name(cleaned, strip_university=False)
    # Preserve quoted nicknames (e.g. "Elie Carafoli") with title case
    result = key.title()
    return result


# ── Step 1: Extract and aggregate unique orgs from edf_calls.json ─────────────

def extract_edf_orgs(edf_calls_path: str) -> dict[str, dict]:
    """
    Returns a dict: pic → aggregated org record.

    Each record:
        pic, organization_name, activity_type, type_code, entity_type,
        sme, country, country_code, city, postal_code, street,
        web_link, eu_url,
        total_eu_contribution (float),
        project_count (int), call_count (int), coordinator_count (int),
        _call_set (set of call identifiers), _project_set (set of project ids),
        _coord_project_set (set of project ids coordinated by this PIC):
        internal, used to combine several PICs of one entity; never written out.
    """
    with open(edf_calls_path, encoding="utf-8") as f:
        data = json.load(f)

    orgs: dict[str, dict] = {}
    calls_dict = data.get("calls", {})

    for call_id, call in calls_dict.items():
        for proj in (call.get("projects") or []):
            proj_id = proj.get("project_id") or proj.get("acronym") or "?"
            for part in (proj.get("participants") or []):
                pic = str(part.get("pic", "")).strip()
                if not pic:
                    continue

                contribution = 0.0
                try:
                    contribution = float(part.get("eu_contribution") or 0)
                except (ValueError, TypeError):
                    pass

                is_coordinator = (part.get("role") or "").lower() == "coordinator"
                type_code = (part.get("type") or "OTH").upper()

                if pic not in orgs:
                    orgs[pic] = {
                        "pic": pic,
                        "organization_name": part.get("organization_name", ""),
                        "activity_type": part.get("activity_type") or "",
                        "type_code": type_code,
                        "entity_type": TYPE_MAP.get(type_code, "institution"),
                        "sme": part.get("sme"),
                        "country": part.get("country") or None,
                        "country_code": part.get("country_code") or None,
                        "city": part.get("city") or None,
                        "postal_code": part.get("postal_code") or None,
                        "street": part.get("street") or None,
                        "web_link": part.get("web_link") or None,
                        "eu_url": part.get("eu_url") or None,
                        "total_eu_contribution": 0.0,
                        "project_count": 0,
                        "call_count": 0,
                        "coordinator_count": 0,
                        "_call_set": set(),
                        "_project_set": set(),
                        "_coord_project_set": set(),
                    }

                org = orgs[pic]
                org["total_eu_contribution"] += contribution
                org["_project_set"].add(proj_id)
                org["_call_set"].add(call_id)
                if is_coordinator:
                    org["coordinator_count"] += 1
                    org["_coord_project_set"].add(proj_id)

    # Finalize counts and remove internal sets
    for org in orgs.values():
        org["project_count"] = len(org["_project_set"])
        org["call_count"] = len(org["_call_set"])
        org["total_eu_contribution"] = round(org["total_eu_contribution"], 2)

    return orgs


def combine_orgs(orgs: list[dict]) -> dict:
    """Combine the records of several PICs that lead to one entity.

    The first record is the primary PIC: its identity fields are kept.
    Contributions are summed; projects, calls and coordinated projects are
    counted once even when two PICs share them.
    """
    if len(orgs) == 1:
        return orgs[0]
    combined = dict(orgs[0])
    projects: set = set()
    calls: set = set()
    coordinated: set = set()
    for o in orgs:
        projects |= o["_project_set"]
        calls |= o["_call_set"]
        coordinated |= o["_coord_project_set"]
    combined["total_eu_contribution"] = round(sum(o["total_eu_contribution"] for o in orgs), 2)
    combined["coordinator_count"] = len(coordinated)
    combined["project_count"] = len(projects)
    combined["call_count"] = len(calls)
    return combined


def same_edf_block(old, new: dict) -> bool:
    """True if two sources.edf blocks hold the same data, extracted_at aside."""
    if not isinstance(old, dict):
        return False
    strip = lambda b: {k: v for k, v in b.items() if k != "extracted_at"}
    return strip(old) == strip(new)


def build_sources_edf_block(org: dict) -> dict:
    """Build a sources.edf block from an aggregated org record."""
    return {
        "extracted_at": TODAY,
        "pic": org["pic"],
        "eu_url": org["eu_url"],
        "activity_type": org["activity_type"],
        "type_code": org["type_code"],
        "sme": org["sme"],
        "country": org["country"],
        "country_code": org["country_code"],
        "city": org["city"],
        "web_link": org["web_link"],
        "total_eu_contribution": org["total_eu_contribution"],
        "project_count": org["project_count"],
        "call_count": org["call_count"],
        "coordinator_count": org["coordinator_count"],
        "source_file": "edf_calls.json",
    }


# ── Step 2: Build name index for existing entities ────────────────────────────

def build_name_index(entities: list[dict]) -> dict[str, str]:
    """
    Returns: normalized_name_key → entity_id
    Used for matching EDF orgs against existing database entities.
    """
    index = {}
    for e in entities:
        key = normalize_name(e.get("name", ""))
        if key:
            index[key] = e["id"]
    return index


def find_match(
    org_name: str,
    name_index: dict[str, str],
    entities_by_id: dict[str, dict],
) -> str | None:
    """
    Try to match an EDF org name against existing entities.
    Returns matched entity id or None.

    Tier 1: exact normalized name match.
    Tier 2: subset token match — all ≥3-char tokens of the shorter name
            appear in the longer name's token set.
    """
    org_key = normalize_name(org_name)
    if not org_key:
        return None

    # Tier 1: exact
    if org_key in name_index:
        return name_index[org_key]

    # Tier 2: subset tokens
    # All tokens of the shorter name must appear in the longer AND must cover
    # at least 60% of the longer name's tokens to avoid false positives.
    org_tokens = set(significant_tokens(org_key))
    if len(org_tokens) < 2:
        return None  # too ambiguous with a single token

    for db_key, eid in name_index.items():
        db_tokens = set(significant_tokens(db_key))
        if len(db_tokens) < 2:
            continue
        shorter = org_tokens if len(org_tokens) <= len(db_tokens) else db_tokens
        longer = db_tokens if len(org_tokens) <= len(db_tokens) else org_tokens
        if shorter and shorter.issubset(longer):
            coverage = len(shorter) / len(longer)
            if coverage >= 0.6:
                return eid

    return None


def find_exact(org_name: str, name_index: dict[str, str]) -> str | None:
    """Tier 1 only: exact normalized name match."""
    key = normalize_name(org_name)
    return name_index.get(key) if key else None


def load_crosswalk() -> dict[str, dict]:
    """Existing PIC → record map from edf_orgs.json ({} if the file is missing)."""
    if not os.path.exists(EDF_ORGS_PATH):
        return {}
    with open(EDF_ORGS_PATH, encoding="utf-8") as f:
        return json.load(f).get("orgs", {})


# ── Main ──────────────────────────────────────────────────────────────────────

def exc_text(row: dict) -> str:
    """Reason and source of a PIC exceptions row, as written in history."""
    return f"{str(row['reason']).strip()} (source: {str(row['source']).strip()})"


def is_retired(entity: dict) -> bool:
    return any(h.get("action") == "entity_retired" for h in entity.get("history") or [])


def created_for_pic(entity: dict, pic: str) -> bool:
    """True if this script created the entity for this PIC (its initial history entry)."""
    return any(h.get("author") == "build_edf_entities.py" and h.get("field") == "*"
               and str(h.get("description", "")).startswith(f"Initial import from EDF calls data: PIC {pic},")
               for h in entity.get("history") or [])


def load_exceptions(path, entities_by_id: dict, crosswalk: dict, edf_orgs: dict) -> dict[str, dict]:
    """Read the PIC exceptions file (versioned; see reference/SCRIPTS.md) and check every row.

    Row: {"pic", "action": "new_entity" | "assign", "db_id" (assign only: IN-/IV-NNNN), "reason", "source"}.
      new_entity: the PIC gets a new entity, no name matching;
      assign:     the PIC goes to db_id, an existing active entity, no name matching.
    A PIC already in edf_orgs.json keeps its db_id (mappings are permanent): a row that contradicts it is an
    error, not a remap. Any error stops the script before anything is written. Returns PIC → row.
    """
    if not path or not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    rows = data.get("rows") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        sys.exit(f"ERROR: {path}: expected an object with a 'rows' list")
    errors, out = [], {}
    for i, r in enumerate(rows):
        where = f"{os.path.basename(path)} row {i + 1}"
        if not isinstance(r, dict):
            errors.append(f"{where}: not an object")
            continue
        pic = str(r.get("pic") or "").strip()
        action = r.get("action")
        if not pic:
            errors.append(f"{where}: missing pic")
            continue
        if pic in out:
            errors.append(f"{where}: PIC {pic} listed twice")
        for key in ("reason", "source"):
            if not str(r.get(key) or "").strip():
                errors.append(f"{where}: PIC {pic}: missing {key}")
        prev_id = crosswalk.get(pic, {}).get("db_id")
        prev_ok = prev_id in entities_by_id
        if action == "assign":
            target = r.get("db_id")
            if not isinstance(target, str) or not re.fullmatch(r"(IN|IV)-\d{4,}", target):
                errors.append(f"{where}: PIC {pic}: assign needs db_id IN-NNNN or IV-NNNN, got {target!r}")
            elif target not in entities_by_id:
                errors.append(f"{where}: PIC {pic}: entity {target} does not exist")
            elif is_retired(entities_by_id[target]):
                errors.append(f"{where}: PIC {pic}: entity {target} is retired")
            elif prev_ok and prev_id != target:
                errors.append(f"{where}: PIC {pic} is already mapped to {prev_id} in edf_orgs.json, not {target}")
        elif action == "new_entity":
            if "db_id" in r:
                errors.append(f"{where}: PIC {pic}: new_entity takes no db_id")
            elif prev_ok and not created_for_pic(entities_by_id[prev_id], pic):
                errors.append(f"{where}: PIC {pic} is already mapped to {prev_id} in edf_orgs.json "
                              f"(not an entity created for this PIC)")
        else:
            errors.append(f"{where}: PIC {pic}: action must be 'new_entity' or 'assign', got {action!r}")
        out[pic] = r
    if errors:
        sys.exit("ERROR in the PIC exceptions file, nothing written:\n  " + "\n  ".join(errors))
    unused = [p for p in out if p not in edf_orgs]
    print(f"  PIC exceptions: {len(out)} rows read from {path}")
    if unused:
        print(f"  NOTE: PIC exceptions not in edf_calls.json (no effect): {', '.join(unused)}")
    return out


def main(dry_run: bool = False, exceptions_path: str = EXCEPTIONS_PATH):
    # ── Load inputs ───────────────────────────────────────────────────────────
    print("Extracting EDF organisations...")
    edf_orgs = extract_edf_orgs(EDF_CALLS_PATH)
    print(f"  Unique orgs (by PIC): {len(edf_orgs)}")

    type_counts: dict[str, int] = {}
    for o in edf_orgs.values():
        t = o["entity_type"]
        type_counts[t] = type_counts.get(t, 0) + 1
    for t, n in sorted(type_counts.items()):
        print(f"    {t}: {n}")

    print(f"\nLoading database.json...")
    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    entities: list[dict] = db["entities"]
    print(f"  Existing entities: {len(entities)}")

    # Find max IN-NNNN ID
    max_in = 0
    for e in entities:
        eid = e.get("id", "")
        if eid.startswith("IN-"):
            try:
                n = int(eid[3:])
                if n > max_in:
                    max_in = n
            except ValueError:
                pass

    entities_by_id: dict[str, dict] = {e["id"]: e for e in entities}
    name_index = build_name_index(entities)

    # ── Match and merge ───────────────────────────────────────────────────────
    print(f"\nMatching EDF orgs against existing entities...")
    matched = 0
    created = 0
    next_in = max_in + 1

    # Collect new entities separately (sort alphabetically before assigning IDs)
    new_entities_staging: list[dict] = []  # list of org dicts that need new IDs

    pic_to_db_id: dict[str, str] = {}  # pic → db entity id (for edf_orgs.json)

    # Existing PIC → db_id mappings are permanent (UPDATE_PROTOCOL): never recomputed.
    crosswalk = load_crosswalk()
    fuzzy_candidates: list[tuple[str, str, str]] = []  # (org name, entity id, entity name)
    kept = 0

    # PICs matched to existing entities, grouped by entity (in edf_calls.json order):
    # one sources.edf block per entity, written after all PICs are matched.
    matched_pics: dict[str, list[str]] = {}

    exceptions = load_exceptions(exceptions_path, entities_by_id, crosswalk, edf_orgs)
    assign_reasons: dict[str, str] = {}  # PIC → reason, for PICs assigned by the exceptions file

    for pic, org in edf_orgs.items():
        org_name = org["organization_name"]
        prev = crosswalk.get(pic, {})
        exc = exceptions.get(pic)
        if prev.get("db_id") in entities_by_id:
            match_id = prev["db_id"]
            kept += 1
        elif exc and exc["action"] == "assign":
            if prev.get("db_id"):
                print(f"  WARN: PIC {pic} maps to missing entity {prev['db_id']} — assigned to {exc['db_id']} "
                      f"by the PIC exceptions file")
            match_id = exc["db_id"]
            assign_reasons[pic] = exc_text(exc)
        elif exc and exc["action"] == "new_entity":
            if prev.get("db_id"):
                print(f"  WARN: PIC {pic} maps to missing entity {prev['db_id']} — new entity "
                      f"by the PIC exceptions file")
            match_id = None  # no name matching: a new entity is created for this PIC
        else:
            if prev.get("db_id"):
                print(f"  WARN: PIC {pic} maps to missing entity {prev['db_id']} — re-matching")
            # New PICs: exact name only. Fuzzy hits are listed for review, not applied.
            match_id = find_exact(org_name, name_index)
            if not match_id:
                fuzzy = find_match(org_name, name_index, entities_by_id)
                if fuzzy:
                    fuzzy_candidates.append((org_name, fuzzy, entities_by_id[fuzzy].get("name", "")))

        if match_id:
            matched_pics.setdefault(match_id, []).append(pic)
            pic_to_db_id[pic] = match_id
            matched += 1
        else:
            new_entities_staging.append(org)

    # Add sources.edf to existing entities
    multi_pic: list[tuple[str, list[str]]] = []  # (entity id, PICs with the primary first)
    for match_id, pics in matched_pics.items():
        entity = entities_by_id[match_id]
        if "sources" not in entity or entity["sources"] is None:
            entity["sources"] = {}
        old_block = entity["sources"].get("edf")
        old_pic = old_block.get("pic") if isinstance(old_block, dict) else None
        if old_pic in pics:  # the PIC already on the entity stays the primary one
            pics = [old_pic] + [p for p in pics if p != old_pic]
        if len(pics) > 1:
            multi_pic.append((match_id, pics))
        org = combine_orgs([edf_orgs[p] for p in pics])
        block = build_sources_edf_block(org)
        if not same_edf_block(old_block, block):
            entity["sources"]["edf"] = block
            pic_text = f"PIC {pics[0]}" if len(pics) == 1 else "PICs " + ", ".join(pics)
            assigned = [p for p in pics if p in assign_reasons]
            entity["history"].append({
                "date": TODAY,
                "source": "edf",
                "author": "build_edf_entities.py",
                "field": "sources.edf",
                # the previous block is kept whole (UPDATE_PROTOCOL principle 5); the new one is sources.edf
                "old": copy.deepcopy(old_block) if old_block else None,
                "new": None,
                "description": (
                    f"EDF participant data {'updated' if old_block else 'added'}: {pic_text}, "
                    f"{org['project_count']} projects, "
                    f"€{org['total_eu_contribution']:,.0f} EU contribution (from {os.path.basename(EDF_CALLS_PATH)})"
                    + "".join(f"; PIC {p} assigned to this entity by the PIC exceptions file: "
                              f"{assign_reasons[p]}" for p in assigned)
                ),
            })

    # Sort new entities alphabetically and assign IN-NNNN IDs
    new_entities_staging.sort(key=lambda o: normalize_name(o["organization_name"]))

    for org in new_entities_staging:
        in_id = f"IN-{next_in:04d}"
        next_in += 1
        pic = org["pic"]

        entity = {
            "id": in_id,
            "type": org["entity_type"],
            "roles": ["manufacturer"],
            "name": display_name(org["organization_name"]),
            "sector": None,
            "wikidata_id": None,
            "sources": {
                "edf": build_sources_edf_block(org),
                "ishares": None,
                "crunchbase": None,
                "infonodes": None,
                "wikidata": None,
            },
            "history": [
                {
                    "date": TODAY,
                    "source": "edf",
                    "author": "build_edf_entities.py",
                    "field": "*",
                    "old": None,
                    "new": None,
                    "description": (
                        f"Initial import from EDF calls data: PIC {pic}, "
                        f"{org['project_count']} projects, "
                        f"€{org['total_eu_contribution']:,.0f} EU contribution"
                        + (f"; new entity without name matching, by the PIC exceptions file: "
                           f"{exc_text(exceptions[pic])}" if pic in exceptions else "")
                    ),
                }
            ],
            "validation": [
                {
                    "status": "needs_review",
                    "description": (
                        "Entity added from EDF participant data. "
                        "Roles and sector need manual review. "
                        "Check if this org appears in iShares ETFs or Crunchbase."
                    ),
                    "author": "build_edf_entities.py",
                    "datestamp": TODAY,
                }
            ],
            "tags": [],
        }
        entities.append(entity)
        entities_by_id[in_id] = entity
        # Rebuild name index entry
        key = normalize_name(org["organization_name"])
        if key:
            name_index[key] = in_id
        pic_to_db_id[pic] = in_id
        created += 1

    # ── Build edf_orgs.json ───────────────────────────────────────────────────
    edf_orgs_output: dict[str, dict] = {}
    for pic, org in edf_orgs.items():
        db_id = pic_to_db_id.get(pic)
        edf_orgs_output[pic] = {
            "pic": pic,
            "organization_name": org["organization_name"],
            "activity_type": org["activity_type"],
            "type_code": org["type_code"],
            "country": org["country"],
            "country_code": org["country_code"],
            "city": org["city"],
            "web_link": org["web_link"],
            "total_eu_contribution": org["total_eu_contribution"],
            "project_count": org["project_count"],
            "call_count": org["call_count"],
            "coordinator_count": org["coordinator_count"],
            "db_id": db_id,
            "match_method": "auto_name" if db_id else None,
            "match_confidence": "suggested" if db_id else None,
        }
        if db_id and pic in exceptions:  # decided by a person in the PIC exceptions file
            edf_orgs_output[pic]["match_method"] = "manual"
            edf_orgs_output[pic]["match_confidence"] = "confirmed"
        prev = crosswalk.get(pic, {})
        if db_id and prev.get("db_id") == db_id:
            edf_orgs_output[pic]["match_method"] = prev.get("match_method")
            edf_orgs_output[pic]["match_confidence"] = prev.get("match_confidence")
    for pic, prev in crosswalk.items():  # PICs no longer returned by the API: keep as-is
        edf_orgs_output.setdefault(pic, prev)

    # ── Summary ───────────────────────────────────────────────────────────────
    print(f"\n  Kept from existing crosswalk: {kept}")
    print(f"  Matched to existing entities: {matched}")
    print(f"  New entities created:         {created}")
    print(f"  Total entities after merge:   {len(entities)}")

    applied = [p for p in exceptions if p in edf_orgs]
    if applied:
        print(f"\n  PIC exceptions applied — {len(applied)}:")
        for p in applied:
            what = "assign" if exceptions[p]["action"] == "assign" else "new entity"
            print(f"    PIC {p} {edf_orgs[p]['organization_name']}: {what} -> {pic_to_db_id.get(p)}")

    if multi_pic:
        print(f"\n  Entities with more than one PIC (one combined sources.edf block, primary PIC first) — {len(multi_pic)}:")
        for eid, pics in multi_pic:
            print(f"    {eid} {entities_by_id[eid].get('name', '')}: {', '.join(pics)}")

    if fuzzy_candidates:
        print(f"\n  Fuzzy candidates NOT applied (created as new entities) — {len(fuzzy_candidates)}:")
        for name, eid, ename in fuzzy_candidates:
            print(f"    {name}  ~  {eid} {ename}")

    if dry_run:
        print("\n[DRY RUN] No files written.")
        return

    # ── Write outputs ─────────────────────────────────────────────────────────
    db["entities"] = entities
    db["_updated"] = TODAY

    with open(DATABASE_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print(f"\n✓ database.json updated.")

    with open(EDF_ORGS_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "_generated_at": TODAY,
            "_total_orgs": len(edf_orgs_output),
            "_matched": matched,
            "_new": created,
            "orgs": edf_orgs_output,
        }, f, ensure_ascii=False, indent=2)
    print(f"✓ edf_orgs.json written ({len(edf_orgs_output)} orgs).")
    print(f"\nNext steps:")
    print(f"  1. python3 scripts/validate.py")
    print(f"  2. Review auto-matched entries in docs/data/edf_orgs.json")
    print(f"     (set match_confidence: 'confirmed' after manual check)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build EDF participant entities into docs/data/database.json "
                                             "and docs/data/edf_orgs.json (fixed paths).")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--exceptions", default=EXCEPTIONS_PATH, metavar="FILE",
                    help="PIC exceptions file (default: scripts/data/edf_pic_exceptions.json, if present)")
    args = ap.parse_args()
    if args.exceptions != EXCEPTIONS_PATH and not os.path.exists(args.exceptions):
        sys.exit(f"ERROR: exceptions file not found: {args.exceptions}")
    main(dry_run=args.dry_run, exceptions_path=args.exceptions)
