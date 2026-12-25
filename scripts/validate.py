#!/usr/bin/env python3
"""
validate.py — Validates database.json against schema v3.0 rules.

Checks:
  1. No duplicate id in entities[]
  2. No duplicate id in relationships[]
  3. All relationship source/target IDs exist in entities[]
  4. roles values only: manufacturer, investor, board_member
  5. type values only: company, fund, government_agency, bank, institution, person, edf_project
  6. wikidata_id format: Q[digits] or null
  7. Date fields: YYYY-MM-DD format
  8. Required fields present: id, name, type, roles, history
  9. PER-NNNN IDs only on person entities
 10. Relationship type values only: investment, board_membership, edf_participation,
     ownership, role, parte_di
 11. Fields of the new relationship types (ownership, role, parte_di) — schema B1,
     decisions S1-S7 in reference/S*.md. Not applied to older relationship types.
 13. Structure of the JSON (F5.7): keys allowed in the file, in an entity, in each `sources` block and in each
     relationship type, with their types; an unknown key, a missing required key or a wrong type is an error.
     `history` and `validation` entries only need to be objects with a date. Warnings (not errors): the same
     country written in two ways in one field (retired entities are skipped, 2026-12-12), entity names with line breaks or extra spaces.
     Manual classifications in `sources.infonodes` (2026-12-20, issues #290 and #291): allowed values of
     `investor_category` (only on IV- and IN- entities with role investor) and `defence_tech` (only on IN- entities of type company).
     Same rule on retired entities: a merge leaves the loser as it was, so a retired entity may carry the two fields.
 12. A wikidata_id removed from an entity (history `null_wikidata_id`, history field wikidata_id
     old=QID new=null, validation `qid_removed` / `qid_nulled_duplicate`) must not come back on an
     active entity (retired entities are skipped). Known cases from before B3 are listed in
     work/qid-rimessi-noti.json: only NEW cases fail. To restore a QID on purpose add a validation
     entry status `qid_restored` with `wikidata_id` after the removal.

Usage: python3 scripts/validate.py [path/to/database.json]
"""

import json
import re
import os
import sys
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATABASE_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "docs", "data", "database.json")

VALID_ENTITY_TYPES = {"company", "fund", "investor", "public_fund", "government_agency", "bank", "institution", "person", "edf_project"}
VALID_ROLES = {"manufacturer", "investor", "board_member"}
VALID_REL_TYPES = {"investment", "board_membership", "edf_participation", "ownership", "role", "parte_di"}
# Types introduced by B1 (S2, S6): they carry their own `id` and are checked in [11].
NEW_REL_TYPES = {"ownership", "role", "parte_di"}
PARTE_DI_FORME = {"controllata", "divisione", "non_chiaro"}   # reference/S6-GESTORI.md (parte_di.forma)
HOLDER_TYPES = {"fund", "company", "person"}          # S2 (holder_type); to be confirmed with the first import
AS_OF_ORIGINS = {"proxy", "testo", "deposito"}         # S5
HISTORY_KEYS = {"date", "release", "source_ref", "field", "old", "new"}  # S5, new types only
# `role` relationships (S7, revised 2026-11-17): one relationship per (person, company), the roles inside `roles`.
# Vocabulary provisional (built from the 95 role rows of Release 1; to be reviewed with Release 2).
ROLE_CODES = {"director", "chair", "executive_chair", "lead_independent_director", "ceo", "co_ceo", "president",
              "cto", "founder", "secretary", "senior_advisor", "committee_member", "other"}
ROLE_FORBIDDEN_KEYS = {"eta", "age"}   # minimisation (S7): age is not imported
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
WIKIDATA_RE = re.compile(r"^Q\d+$")
PER_ID_RE = re.compile(r"^PER-\d{4,}$")   # S1: four digits or more
IN_ID_RE = re.compile(r"^IN-\d{4,}$")
IV_ID_RE = re.compile(r"^IV-\d{4,}$")
REL_ID_RE = re.compile(r"^REL-\d{4,}$")   # only the new relationship types have an id

QID_BASELINE_PATH = os.path.join(BASE, "work", "qid-rimessi-noti.json")


def qid_rimessi(entities):
    """Coppie 'ID:QID' di entita attive il cui QID e stato tolto e poi rimesso (senza qid_restored).
    La stessa logica e in scripts/search_missing_qids.py (qid_is_blocked): gli script girano con -I e
    non importano i fratelli, quindi la copia e voluta; tenerle allineate."""
    out = []
    for e in entities:
        if any(h.get("action") == "entity_retired" for h in e.get("history", [])):
            continue
        cur = e.get("wikidata_id")
        if not cur:
            continue
        removed, sets, restored = "", "", []
        for h in e.get("history", []):
            dt = h.get("date") or ""
            if h.get("action") == "null_wikidata_id" and h.get("old") == cur and not h.get("from_entity"):
                removed = max(removed, dt)
            elif h.get("field") == "wikidata_id" and h.get("old") == cur and h.get("new") is None:
                removed = max(removed, dt)
            elif h.get("field") == "wikidata_id" and h.get("old") is None and h.get("new") == cur:
                sets = max(sets, dt)
        for v in e.get("validation", []):
            dt = v.get("datestamp") or ""
            if v.get("status") in ("qid_removed", "qid_nulled_duplicate") and v.get("wikidata_id_removed") == cur and not v.get("from_entity"):
                removed = max(removed, dt)
            if v.get("status") == "qid_restored" and v.get("wikidata_id") == cur:
                restored.append(dt)
        if removed and sets and sets >= removed and not any(d >= removed for d in restored):
            out.append(f"{e['id']}:{cur}")
    return out


# ── Structure (check 13, F5.7) ─────────────────────────────────────────────
# Keys and types as they are in the database and in reference/SCHEMA.md. A key that is not listed here is an
# error: a new field enters the database together with a line here and in SCHEMA.md.
S, N, B, L, O, Z = "string", "number", "boolean", "list", "object", "null"
TOP_KEYS = {"_schema": (S,), "_updated": (S,), "entities": (L,), "relationships": (L,)}
ENTITY_KEYS = {"id": (S,), "type": (S,), "roles": (L,), "name": (S,), "sector": (S, Z), "wikidata_id": (S, Z),
               "sources": (O,), "history": (L,), "validation": (L,), "tags": (L,)}   # all required
SOURCE_BLOCKS = {   # each block is null or an object (ishares: null or a list); keys inside are optional
    "crunchbase": dict(
        {k: (S, Z) for k in ("acquired_by", "acquired_by_url", "company_type", "description", "description_full",
                             "domain", "extracted_at", "founded_date", "funding_status", "headquarters",
                             "headquarters_regions", "investment_stage", "investor_type", "last_funding_date",
                             "last_funding_type", "operating_status", "primary_industry", "primary_industry_url",
                             "profile_url", "revenue_range", "source_file", "stage", "website")},
        **{k: (N, Z) for k in ("cb_rank", "last_funding_amount_usd", "num_funding_rounds", "num_investors",
                               "patents_granted", "total_equity_funding_usd", "total_funding_usd")},
        **{k: (L,) for k in ("board", "founders", "industries", "industry_groups", "top_investors")},
        total_funding_native=(O, Z)),
    "edf": dict(
        {k: (S,) for k in ("activity_type", "country", "country_code", "eu_url", "extracted_at", "pic",
                           "source_file", "type_code")},
        **{k: (N,) for k in ("call_count", "coordinator_count", "project_count", "total_eu_contribution")},
        city=(S, Z), web_link=(S, Z), sme=(B,)),
    "edf_project": dict({k: (S,) for k in ("acronym", "call_id", "call_title", "end_date", "objective", "project_id",
                                           "start_date", "status", "type_of_action", "url")},
                        # numbers since PR #200 point 6 (patch_edf_amounts.py); null when missing (EDF-0051)
                        eu_contribution=(N, Z), overall_budget=(N, Z)),
    "infonodes": dict({k: (S, Z) for k in ("country", "extracted_at", "main_focus", "sector", "tax_id", "website",
                                           "wikipedia_url")},
                      founded=(S, Z),   # patch_set_infonodes.py; format in check_founded
                      headquarters=(S,),   # only IN-1249 (AMD), set by hand: see reference/SCHEMA.md
                      investor_category=(S, Z), defence_tech=(S, Z)),   # import_classifications.py; values below
    "ishares": {k: (S, N, Z) for k in ("extracted_at", "etf_name", "etf_ticker", "gics_code", "gics_sector",
                                       "stock_ticker", "stock_sector", "weight_pct", "location", "exchange",
                                       "currency", "source_file")},   # keys of each element of the list
    "sec": {"release": (S,), "refs": (L,), "person_ids": (L,), "entity_ids": (L,), "ciks": (L,)},
    "wikidata": dict({k: (S, Z) for k in ("country", "description", "headquarters", "inception", "isin", "label",
                                          "official_website", "wikipedia_url")},
                     aliases=(L,), employees=(N, Z), retrieved_at=(S,), instance_of=(L,)),
}
# manual classifications in sources.infonodes: absent = never assessed, null = removed (see reference/SCHEMA.md)
# investor_category: the six categories of Davide (#292, 2026-12-21; reference/SCHEMA.md) plus public_body, being
# phased out: still accepted, with one warning, until its entities are reclassified as public_fund or government_agency
CLASSIFICATIONS = {"investor_category": {"venture_capital", "investment_fund", "bank", "company", "public_fund",
                                         "government_agency", "public_body"},
                   "defence_tech": {"yes", "no", "unclear"}}
CLASSIFICATIONS_OUTGOING = {"investor_category": {"public_body": ("public_fund", "government_agency")}}
REL_COMMON = {"source": (S,), "target": (S,), "type": (S,)}   # required on every relationship
REL_KEYS = {   # (required, optional) besides REL_COMMON; the values of the new types are checked in [11]
    "edf_participation": ({"created_at": (S,), "role": (S,), "eu_contribution": (N,)}, {"history": (L,)}),
    "investment": ({"created_at": (S,), "source_ref": (S,)}, {"as_of": (S,), "details": (O,), "history": (L,)}),
    "board_membership": ({"created_at": (S,)}, {"source_ref": (S,), "history": (L,)}),
    "ownership": ({}, {k: (S, N, B, L, O, Z) for k in (
        "id", "source_ref", "created_at", "current", "history", "classe", "holder_type", "pct", "pct_voti", "shares",
        "filing_date", "as_of", "as_of_origine", "release", "riga_documento", "note")}),   # note: #157
    "role": ({}, {k: (S, N, B, L, O, Z) for k in (
        "id", "source_ref", "created_at", "current", "history", "roles", "as_of", "as_of_origine", "release")}),
    "parte_di": ({}, {k: (S, N, B, L, O, Z) for k in (
        "id", "source_ref", "created_at", "current", "history", "forma", "as_of", "fino_al", "diretta")}),
}
# same country written in two ways in one field (warning; the form to keep is a decision of Nelson);
# retired entities (history action entity_retired, as retired_ids in [11]) are left out
COUNTRY_SAME = [{"United States", "USA", "United States of America"}, {"Russia", "Russian Federation"},
                {"Netherlands", "The Netherlands"}, {"Czechia", "Czech Republic"},
                {"China", "People's Republic of China"}, {"United Kingdom", "UK"}]


def type_of(v) -> str:
    if v is None:
        return Z
    if isinstance(v, bool):
        return B
    if isinstance(v, (int, float)):
        return N
    return {str: S, list: L, dict: O}.get(type(v), type(v).__name__)


def check_keys(where: str, obj: dict, allowed: dict, required=()) -> list[str]:
    """Unknown keys, missing required keys and wrong types of one object."""
    out = [f"{where}: unknown key '{k}'" for k in obj if k not in allowed]
    out += [f"{where}: missing key '{k}'" for k in required if k not in obj]
    out += [f"{where}.{k}: {type_of(v)}, expected {' or '.join(allowed[k])}"
            for k, v in obj.items() if k in allowed and type_of(v) not in allowed[k]]
    return out


def founded_ok(v) -> bool:
    """sources.infonodes.founded: YYYY, YYYY-MM or YYYY-MM-DD, a real date not in the future, or 'unclear'."""
    if v == "unclear":
        return True
    if not isinstance(v, str) or not re.fullmatch(r"[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?", v):
        return False
    try:
        return date.fromisoformat(v + "-01-01"[len(v) - 4:] if len(v) < 10 else v) <= date.today()
    except ValueError:
        return False


def check_founded(e: dict) -> list[str]:
    inf = e["sources"].get("infonodes") if isinstance(e.get("sources"), dict) else None
    v = inf.get("founded") if isinstance(inf, dict) else None
    if isinstance(v, str) and not founded_ok(v):   # another type is reported by check_keys
        return [f"{e.get('id')} sources.infonodes.founded: '{v}' is not YYYY, YYYY-MM, YYYY-MM-DD or 'unclear'"]
    return []


def check_classifications(e: dict) -> list[str]:
    """Values of the manual classifications of one entity and the entities that can carry them (retired ones included)."""
    inf = e["sources"].get("infonodes") if isinstance(e.get("sources"), dict) else None
    out = []
    for k, values in CLASSIFICATIONS.items() if isinstance(inf, dict) else []:
        v = inf.get(k)
        if v is None:
            continue
        where = f"{e.get('id')} sources.infonodes.{k}"
        if isinstance(v, str) and v not in values:   # another type is reported by check_keys
            out.append(f"{where}: '{v}' is not one of {sorted(values)}")
        if k == "investor_category" and not (str(e.get("id")).startswith(("IV-", "IN-")) and "investor" in (e.get("roles") or [])):
            out.append(f"{where}: only on IV- and IN- entities with role investor")
        if k == "defence_tech" and not (str(e.get("id")).startswith("IN-") and e.get("type") == "company"):
            out.append(f"{where}: only on IN- entities of type company")
    return out


def check_structure(db: dict) -> tuple[list[str], list[str]]:
    """Check 13: returns (errors, warnings)."""
    errs = check_keys("file", db, TOP_KEYS, TOP_KEYS)
    warns: list[str] = []
    for i, e in enumerate(db.get("entities") or []):
        if not isinstance(e, dict):
            errs.append(f"entities[{i}]: {type_of(e)}, expected object")
            continue
        eid = e.get("id", f"entities[{i}]")
        errs += check_keys(eid, e, ENTITY_KEYS, ENTITY_KEYS)
        for b, blk in (e.get("sources") or {}).items() if isinstance(e.get("sources"), dict) else []:
            if b not in SOURCE_BLOCKS:
                errs.append(f"{eid}: unknown sources block '{b}'")
            elif b == "ishares" and isinstance(blk, list):
                for j, x in enumerate(blk):
                    errs += (check_keys(f"{eid} sources.ishares[{j}]", x, SOURCE_BLOCKS[b]) if isinstance(x, dict)
                             else [f"{eid} sources.ishares[{j}]: {type_of(x)}, expected object"])
            elif isinstance(blk, dict) and b != "ishares":
                errs += check_keys(f"{eid} sources.{b}", blk, SOURCE_BLOCKS[b])
            elif blk is not None:
                errs.append(f"{eid} sources.{b}: {type_of(blk)}, expected {'list' if b == 'ishares' else 'object'} or null")
        errs += check_classifications(e)
        errs += check_founded(e)
        for f, date_keys in (("history", ("date", "datestamp")), ("validation", ("datestamp", "date"))):
            for j, h in enumerate(e.get(f) or []) if isinstance(e.get(f), list) else []:
                if not isinstance(h, dict) or not any(isinstance(h.get(k), str) for k in date_keys):
                    errs.append(f"{eid} {f}[{j}]: expected an object with '{date_keys[0]}'")
        name = e.get("name")
        if isinstance(name, str) and (name != name.strip() or "  " in name or re.search(r"[\n\r\t]", name)):
            warns.append(f"{eid}: name with a line break or extra spaces: {name!r}")
    for i, r in enumerate(db.get("relationships") or []):
        if not isinstance(r, dict):
            errs.append(f"relationships[{i}]: {type_of(r)}, expected object")
            continue
        where = f"relationship {r.get('id') or i} ({r.get('type')} {r.get('source')}->{r.get('target')})"
        req, opt = REL_KEYS.get(r.get("type"), ({}, {}))   # an unknown type is reported by [10]
        errs += check_keys(where, r, {**REL_COMMON, **req, **opt}, {**REL_COMMON, **req})
        for j, h in enumerate(r.get("history") or []) if isinstance(r.get("history"), list) else []:
            if not isinstance(h, dict) or not isinstance(h.get("date"), str):
                errs.append(f"{where} history[{j}]: expected an object with 'date'")
    for k, outgoing in CLASSIFICATIONS_OUTGOING.items():   # retired entities left out, as below
        for v, new in outgoing.items():
            n = sum(1 for e in db.get("entities") or [] if isinstance(e, dict) and isinstance(e.get("sources"), dict)
                    and isinstance(e["sources"].get("infonodes"), dict) and e["sources"]["infonodes"].get(k) == v
                    and not (isinstance(e.get("history"), list) and any(
                        isinstance(h, dict) and h.get("action") == "entity_retired" for h in e["history"])))
            if n:
                warns.append(f"sources.infonodes.{k}: '{v}' on {n} active entities, value being phased out: "
                             f"to be reclassified as {' or '.join(new)}")
    for b in ("infonodes", "wikidata", "edf"):
        seen: dict[str, int] = {}
        for e in db.get("entities") or []:
            if isinstance(e, dict) and isinstance(e.get("history"), list) and any(
                    isinstance(h, dict) and h.get("action") == "entity_retired" for h in e["history"]):
                continue   # retired entities: not on the site, not corrected (Nelson, 2026-12-12)
            blk = (e.get("sources") or {}).get(b) if isinstance(e, dict) and isinstance(e.get("sources"), dict) else None
            v = blk.get("country") if isinstance(blk, dict) else None
            if isinstance(v, str):
                seen[v] = seen.get(v, 0) + 1
        for grp in COUNTRY_SAME:
            forms = sorted(f for f in grp if f in seen)
            if len(forms) > 1:
                warns.append(f"sources.{b}.country: the same country in {len(forms)} forms: "
                             + ", ".join(f"{f!r} ({seen[f]})" for f in forms))
    return errs, warns


def own_group_key(r: dict) -> tuple[str, str]:
    """Group of an `ownership` with `riga_documento` (SCHEMA.md): ("current", riga_documento) for a current row;
    ("left in <release>", riga_documento) for a row with current: false, <release> taken from its last history entry
    current -> false (the release field when there is none). Same rule as ownGroupKey() in docs/web/app.js."""
    if r.get("current") is not False:
        return ("current", r["riga_documento"])
    uscita = next((h.get("release") for h in reversed(r.get("history") or [])
                   if isinstance(h, dict) and h.get("field") == "current" and h.get("new") is False), None)
    return (f"left in {uscita or r.get('release')}", r["riga_documento"])


def err(msg: str):
    print(f"  ✗ {msg}")


def ok(msg: str):
    print(f"  ✓ {msg}")


def main():
    if not os.path.exists(DATABASE_PATH):
        print(f"ERROR: {DATABASE_PATH} not found. Run build_database.py first.")
        sys.exit(1)

    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    entities = db.get("entities", [])
    relationships = db.get("relationships", [])
    errors: list[str] = []

    # ── Check 1: No duplicate entity IDs ──────────────────────────────────────
    print("\n[1] Checking entity ID uniqueness...")
    entity_ids = [e["id"] for e in entities]
    seen: set[str] = set()
    dups = []
    for eid in entity_ids:
        if eid in seen:
            dups.append(eid)
        seen.add(eid)
    if dups:
        for d in dups:
            err(f"Duplicate entity id: {d}")
            errors.append(f"Duplicate entity id: {d}")
    else:
        ok(f"All {len(entities)} entity IDs are unique")

    entity_id_set = set(entity_ids)

    # ── Check 2: No duplicate relationships ───────────────────────────────────
    # Key: (source, target, type); ownership adds `classe` (S3 R2). `role` has one relationship per (source, target).
    print("\n[2] Checking relationship uniqueness...")
    seen_r: set[tuple] = set()
    dup_rels = []
    for r in relationships:
        key = (r.get("source"), r.get("target"), r.get("type"))
        if r.get("type") == "ownership":
            key += (r.get("classe"),)
        if key in seen_r:
            dup_rels.append(key)
        seen_r.add(key)
    if dup_rels:
        for d in dup_rels:
            err(f"Duplicate relationship: {d}")
            errors.append(f"Duplicate relationship: {d}")
    else:
        ok(f"All {len(relationships)} relationships are unique")

    # ── Check 3: Relationship source/target exist in entities ─────────────────
    print("\n[3] Checking relationship source/target references...")
    dangling = []
    for r in relationships:
        rid = r.get("id", "?")
        src = r.get("source")
        tgt = r.get("target")
        if src not in entity_id_set:
            msg = f"{rid}: source '{src}' not in entities"
            dangling.append(msg)
            errors.append(msg)
        if tgt not in entity_id_set:
            msg = f"{rid}: target '{tgt}' not in entities"
            dangling.append(msg)
            errors.append(msg)
    if dangling:
        for d in dangling:
            err(d)
    else:
        ok("All relationship source/target references are valid")

    # ── Check 4: Roles values ──────────────────────────────────────────────────
    print("\n[4] Checking roles values...")
    invalid_roles = []
    for e in entities:
        for role in e.get("roles", []):
            if role not in VALID_ROLES:
                msg = f"{e.get('id','?')} ({e.get('name','?')}): invalid role '{role}'"
                invalid_roles.append(msg)
                errors.append(msg)
    if invalid_roles:
        for m in invalid_roles:
            err(m)
    else:
        ok("All roles values are valid")

    # ── Check 5: Entity type values ────────────────────────────────────────────
    print("\n[5] Checking entity type values...")
    invalid_types = []
    for e in entities:
        t = e.get("type")
        if t not in VALID_ENTITY_TYPES:
            msg = f"{e.get('id','?')} ({e.get('name','?')}): invalid type '{t}'"
            invalid_types.append(msg)
            errors.append(msg)
    if invalid_types:
        for m in invalid_types:
            err(m)
    else:
        ok("All entity types are valid")

    # ── Check 6: wikidata_id format ────────────────────────────────────────────
    print("\n[6] Checking wikidata_id format...")
    invalid_wikidata = []
    for e in entities:
        wid = e.get("wikidata_id")
        if wid is not None:
            if not WIKIDATA_RE.match(str(wid)):
                msg = f"{e.get('id','?')} ({e.get('name','?')}): invalid wikidata_id '{wid}'"
                invalid_wikidata.append(msg)
                errors.append(msg)
    if invalid_wikidata:
        for m in invalid_wikidata:
            err(m)
    else:
        ok("All wikidata_id values are valid (Q\\d+ or null)")

    # ── Check 7: Date fields format ────────────────────────────────────────────
    print("\n[7] Checking date fields (YYYY-MM-DD)...")
    date_errors = []

    def check_date(context: str, val):
        if val is not None and not DATE_RE.match(str(val)):
            msg = f"{context}: invalid date '{val}'"
            date_errors.append(msg)
            errors.append(msg)

    for e in entities:
        eid = e.get("id", "?")
        ename = e.get("name", "?")
        ctx = f"{eid} ({ename})"

        for h in e.get("history", []):
            check_date(f"{ctx} history.date", h.get("date"))

        cb = (e.get("sources") or {}).get("crunchbase") or {}
        if isinstance(cb, dict):
            check_date(f"{ctx} crunchbase.extracted_at", cb.get("extracted_at"))

        inf = (e.get("sources") or {}).get("infonodes") or {}
        if isinstance(inf, dict):
            check_date(f"{ctx} infonodes.extracted_at", inf.get("extracted_at"))

        ishares_list = (e.get("sources") or {}).get("ishares") or []
        if isinstance(ishares_list, list):
            for j, ish in enumerate(ishares_list):
                if isinstance(ish, dict):
                    check_date(f"{ctx} ishares[{j}].extracted_at", ish.get("extracted_at"))

        edf = (e.get("sources") or {}).get("edf") or {}
        if isinstance(edf, dict):
            check_date(f"{ctx} edf.extracted_at", edf.get("extracted_at"))

        for v in e.get("validation", []):
            ds = v.get("datestamp")
            if ds is not None:
                check_date(f"{ctx} validation.datestamp", ds)

    for r in relationships:
        rctx = f"{r.get('type','?')} {r.get('source','?')}->{r.get('target','?')}"
        for field in ("added_at", "created_at", "filing_date", "as_of", "release"):
            check_date(f"{rctx} {field}", r.get(field))
        for h in r.get("history") or []:
            if isinstance(h, dict):
                check_date(f"{rctx} history.date", h.get("date"))

    if date_errors:
        for m in date_errors[:20]:
            err(m)
        if len(date_errors) > 20:
            print(f"  ... and {len(date_errors) - 20} more date errors")
    else:
        ok("All date fields are in YYYY-MM-DD format")

    # ── Check 8: Required fields ───────────────────────────────────────────────
    print("\n[8] Checking required fields (id, name, type, roles, history)...")
    REQUIRED = ["id", "name", "type", "roles", "history"]
    missing_fields = []
    for e in entities:
        for field in REQUIRED:
            if field not in e or e[field] is None:
                msg = f"{e.get('id','?')} ({e.get('name','?')}): missing required field '{field}'"
                missing_fields.append(msg)
                errors.append(msg)
    if missing_fields:
        for m in missing_fields:
            err(m)
    else:
        ok("All entities have required fields")

    # ── Check 9: PER-NNNN IDs only on person entities ─────────────────────────
    print("\n[9] Checking PER-NNNN ID consistency...")
    per_errors = []
    for e in entities:
        eid = e.get("id", "")
        etype = e.get("type", "")
        is_per = PER_ID_RE.match(eid) is not None
        if is_per and etype != "person":
            msg = f"{eid} ({e.get('name','?')}): PER-NNNN ID but type is '{etype}'"
            per_errors.append(msg)
            errors.append(msg)
        if not is_per and etype == "person":
            msg = f"{eid} ({e.get('name','?')}): type 'person' but ID is not PER-NNNN"
            per_errors.append(msg)
            errors.append(msg)
    if per_errors:
        for m in per_errors:
            err(m)
    else:
        ok("All PER-NNNN IDs are consistent with person type")

    # ── Check 10: Relationship type values ────────────────────────────────────
    print("\n[10] Checking relationship type values...")
    invalid_rel_types = []
    for r in relationships:
        rt = r.get("type")
        if rt not in VALID_REL_TYPES:
            msg = f"{r.get('id','?')}: invalid relationship type '{rt}'"
            invalid_rel_types.append(msg)
            errors.append(msg)
    if invalid_rel_types:
        for m in invalid_rel_types:
            err(m)
    else:
        ok("All relationship type values are valid")

    # ── Check 11: new relationship types (ownership, role, parte_di) ─────────
    print("\n[11] Checking ownership / role / parte_di relationships...")
    new_errors: list[str] = []

    def bad(r, msg):
        m = f"{r.get('id','?')} ({r.get('type')} {r.get('source')}->{r.get('target')}): {msg}"
        new_errors.append(m)
        errors.append(m)

    def is_num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    def prefix(eid):
        return str(eid).split("-")[0] if eid else ""

    retired_ids = {e["id"] for e in entities if any(h.get("action") == "entity_retired" for h in e.get("history", []))}

    seen_rel_ids: set[str] = set()
    n_new = 0
    for r in relationships:
        t = r.get("type")
        if t not in NEW_REL_TYPES:
            continue
        n_new += 1
        rid = r.get("id")
        if not isinstance(rid, str) or not REL_ID_RE.match(rid):
            bad(r, f"missing or invalid id '{rid}' (expected REL-NNNN)")
        elif rid in seen_rel_ids:
            bad(r, f"duplicate relationship id '{rid}'")
        else:
            seen_rel_ids.add(rid)
        sr = r.get("source_ref")
        if t == "role":   # one relationship, several source rows: a non-empty string or a non-empty list of strings
            lista = sr if isinstance(sr, list) else [sr]
            if not lista or not all(isinstance(x, str) and x for x in lista):
                bad(r, "source_ref is required (non-empty string or non-empty list of strings)")
        elif not isinstance(sr, str) or not sr:
            bad(r, "source_ref is required (non-empty string)")
        if not DATE_RE.match(str(r.get("created_at"))):
            bad(r, "created_at is required (YYYY-MM-DD)")
        if "current" in r and not isinstance(r["current"], bool):
            bad(r, "current must be true or false")
        hist = r.get("history")
        if hist is not None:
            if not isinstance(hist, list):
                bad(r, "history must be a list")
            else:
                for i, h in enumerate(hist):
                    if not isinstance(h, dict):
                        bad(r, f"history[{i}] is not an object")
                        continue
                    miss = HISTORY_KEYS - set(h.keys())
                    if miss:
                        bad(r, f"history[{i}] missing keys: {sorted(miss)}")

        sp, tp = prefix(r.get("source")), prefix(r.get("target"))
        if t == "ownership":
            if sp not in ("IV", "IN", "PER") or tp != "IN":
                bad(r, "ownership goes from IV-/IN-/PER- (holder) to IN- (company)")
            if not isinstance(r.get("classe"), str) or not r.get("classe"):
                bad(r, "classe is required (non-empty string, as in the filing)")
            if r.get("holder_type") not in HOLDER_TYPES:
                bad(r, f"holder_type must be one of {sorted(HOLDER_TYPES)}")
            for f in ("pct", "pct_voti"):
                v = r.get(f)
                if v is not None and (not is_num(v) or v < 0 or v > 100):
                    bad(r, f"{f} must be a number between 0 and 100, or null")
            v = r.get("shares")
            if v is not None and (not is_num(v) or v < 0):
                bad(r, "shares must be a non-negative number or null")
            if r.get("pct") is None and r.get("pct_voti") is None and r.get("shares") is None:
                bad(r, "at least one of pct, pct_voti, shares is required")
            if r.get("as_of") is not None and r.get("as_of_origine") not in AS_OF_ORIGINS:
                bad(r, f"as_of_origine must be one of {sorted(AS_OF_ORIGINS)} when as_of is set")
            if r.get("as_of") is None and r.get("as_of_origine") is not None:
                bad(r, "as_of_origine set but as_of is null")
            # note (#157, Nelson 2026-12-12): English text of the source document, copied as is; absent when there is none
            if "note" in r and (not isinstance(r["note"], str) or not r["note"].strip()):
                bad(r, "note must be a non-empty string when present")
        elif t == "role":
            if sp != "PER" or tp != "IN":
                bad(r, "role goes from PER- (person) to IN- (company)")
            if r.get("as_of") is not None and r.get("as_of_origine") not in AS_OF_ORIGINS:
                bad(r, f"as_of_origine must be one of {sorted(AS_OF_ORIGINS)} when as_of is set")
            roles = r.get("roles")
            if not isinstance(roles, dict) or not roles:
                bad(r, "roles is required: a non-empty object {role_code: details} with only the roles that are present")
                roles = {}
            for code, d in roles.items():
                if code not in ROLE_CODES:
                    bad(r, f"roles: '{code}' is not in the vocabulary {sorted(ROLE_CODES)}")
                if not isinstance(d, dict):
                    bad(r, f"roles.{code} must be an object")
                    continue
                if not isinstance(d.get("role_text"), str) or not d.get("role_text"):
                    bad(r, f"roles.{code}.role_text is required (original wording, non-empty)")
                if set(d) & ROLE_FORBIDDEN_KEYS:
                    bad(r, f"roles.{code} contains a field that is not imported (age)")
                y, m = d.get("since_year"), d.get("since_month")
                if y is not None and (not isinstance(y, int) or isinstance(y, bool) or not 1900 <= y <= 2100):
                    bad(r, f"roles.{code}.since_year must be an integer year")
                if m is not None and (not isinstance(m, int) or isinstance(m, bool) or not 1 <= m <= 12 or y is None):
                    bad(r, f"roles.{code}.since_month must be 1-12 and needs since_year")
                if "independent" in d and not isinstance(d["independent"], bool):
                    bad(r, f"roles.{code}.independent must be true or false")
                for c in d.get("committees", []):
                    if not isinstance(c, dict) or not isinstance(c.get("name"), str) or not c.get("name") or not isinstance(c.get("chair"), bool):
                        bad(r, f"roles.{code}.committees: each entry needs name (text) and chair (true/false)")
        elif t == "parte_di":
            if sp not in ("IV", "IN") or tp not in ("IV", "IN"):
                bad(r, "parte_di links two IV-/IN- entities")
            if r.get("source") == r.get("target"):
                bad(r, "parte_di cannot link an entity to itself")
            if not isinstance(r.get("current"), bool):
                bad(r, "parte_di requires current (true or false)")
            if r.get("forma") not in PARTE_DI_FORME:
                bad(r, f"forma must be one of {sorted(PARTE_DI_FORME)}")
            if "diretta" not in r or not (r["diretta"] is None or isinstance(r["diretta"], bool)):
                bad(r, "diretta is required: true (immediate parent), false (a company in between has no card) or null (not established)")
            for f in ("as_of", "fino_al"):
                v = r.get(f)
                if v is not None and not DATE_RE.match(str(v)):
                    bad(r, f"{f} must be YYYY-MM-DD or null")
            if r.get("current") is True and r.get("as_of") is None:
                bad(r, "as_of (date of the latest primary source) is required when current is true")
            if r.get("fino_al") is not None and r.get("current") is True:
                bad(r, "fino_al is set but current is true")
            for end in ("source", "target"):
                if r.get(end) in retired_ids:
                    bad(r, f"parte_di {end} {r.get(end)} is a retired entity")
    # parte_di: no cycles among the links marked current (A part of B ... part of A)
    parent_of: dict[str, set[str]] = {}
    for r in relationships:
        if r.get("type") == "parte_di" and r.get("current") is True:
            parent_of.setdefault(r.get("source"), set()).add(r.get("target"))
    for start in parent_of:
        stack, seen = list(parent_of[start]), set()
        while stack:
            x = stack.pop()
            if x == start:
                bad({"type": "parte_di", "source": start, "target": start}, f"parte_di links marked current form a cycle through {start}")
                break
            if x in seen:
                continue
            seen.add(x)
            stack.extend(parent_of.get(x, ()))
    # ownership rows from the same row of the source document (`riga_documento`, schema B1): same quantity per class,
    # same voting share for the whole group; to sum, count one row per (riga_documento, classe) among the current rows.
    # Group key (SCHEMA.md, D3 and D4 of 2026-12-12): `release` is NOT in the key, because the import updates it only on
    # the rows whose values changed (S5 rules 2 and 4), so one group can carry two releases; a current row always has the
    # riga_documento of the latest imported release. A row with current: false keeps the field (where it came from) and
    # groups only with the rows that left in the same release (release of its history entry current -> false).
    gruppi = {}
    for r in relationships:
        if r.get("type") != "ownership" or "riga_documento" not in r:
            continue
        if not isinstance(r["riga_documento"], str) or not r["riga_documento"]:
            bad(r, "riga_documento must be a non-empty string when present")
            continue
        gruppi.setdefault(own_group_key(r), []).append(r)
    for (rel_, rd), rs in gruppi.items():
        if rel_ == "current" and len(rs) < 2:
            bad(rs[0], f"riga_documento {rd} ({rel_}): the only current row of its group (the field is set only on groups of two or more rows)")
        if len({x.get("pct_voti") for x in rs}) > 1:
            bad(rs[0], f"riga_documento {rd} ({rel_}): pct_voti differs inside the group")
        per_classe = {}
        for x in rs:
            per_classe.setdefault(x.get("classe"), []).append(x)
        for cl, xs in per_classe.items():
            for f in ("target", "pct", "shares"):
                if len({x.get(f) for x in xs}) > 1:
                    bad(xs[0], f"riga_documento {rd} ({rel_}), classe {cl}: {f} differs inside the group")
    if new_errors:
        for m in new_errors[:30]:
            err(m)
        if len(new_errors) > 30:
            print(f"  ... and {len(new_errors) - 30} more")
    else:
        ok(f"{n_new} ownership/role/parte_di relationships checked, all valid")

    # sources.sec (S4): reference to the source only, never addresses
    FORBIDDEN_SEC_KEYS = {"indirizzo", "address", "indirizzi", "addresses"}

    def walk_keys(x):
        if isinstance(x, dict):
            for k, v in x.items():
                yield k
                yield from walk_keys(v)
        elif isinstance(x, list):
            for v in x:
                yield from walk_keys(v)

    sec_errors = []
    cik_di: dict[str, list[str]] = {}   # CIK of the person -> active cards (S7: one person, one card)
    for e in entities:
        sec = (e.get("sources") or {}).get("sec")
        if sec is None:
            continue
        if not isinstance(sec, dict):
            sec_errors.append(f"{e.get('id','?')}: sources.sec must be an object")
            continue
        ciks = sec.get("ciks")
        if ciks is not None:
            if not isinstance(ciks, list) or not ciks or len(set(ciks)) != len(ciks) \
                    or not all(isinstance(c, str) and re.fullmatch(r"\d{10}", c) for c in ciks):
                sec_errors.append(f"{e.get('id','?')}: sources.sec.ciks must be a non-empty list of distinct 10-digit strings")
            elif e.get("id") not in retired_ids:
                for c in ciks:
                    cik_di.setdefault(c, []).append(e["id"])
        bad_keys = {str(k).lower() for k in walk_keys(sec)} & FORBIDDEN_SEC_KEYS
        if bad_keys:
            sec_errors.append(f"{e.get('id','?')}: sources.sec contains address fields {sorted(bad_keys)} (S4: addresses stay out of the DB)")
    for c, ids in sorted(cik_di.items()):
        if len(ids) > 1:
            sec_errors.append(f"CIK {c} on more than one active card {ids}: same person (manual check, S7)")
    for m in sec_errors:
        err(m)
        errors.append(m)
    if not sec_errors:
        ok("sources.sec blocks contain no address fields")

    # ── 12. QID removed and put back ─────────────────────────────────────────
    print("\n[12] Checking that removed wikidata_id values did not come back...")
    known = set()
    if os.path.exists(QID_BASELINE_PATH):
        with open(QID_BASELINE_PATH, encoding="utf-8") as f:
            known = set(json.load(f).get("coppie", []))
    now = set(qid_rimessi(entities))
    new_cases = sorted(now - known)
    for c in new_cases:
        m = f"{c}: wikidata_id was removed and then set again (add a 'qid_restored' validation entry only if intended)"
        err(m)
        errors.append(m)
    solved = len(known - now)
    if not new_cases:
        ok(f"no new cases ({len(now & known)} known cases from before B3 still to review in work/qid-rimessi-noti.json, {solved} solved)")

    # ── 13. Structure of the JSON (F5.7) ──────────────────────────────────────
    print("\n[13] Checking the structure of the JSON (keys and types)...")
    s_errs, s_warns = check_structure(db)
    for m in s_errs[:50]:
        err(m)
    if len(s_errs) > 50:
        print(f"  ... and {len(s_errs) - 50} more")
    errors += s_errs
    if not s_errs:
        ok("file, entities, sources blocks and relationships have only known keys, with the expected types")
    for m in s_warns:
        print(f"  ! {m}")

    # ── Summary ────────────────────────────────────────────────────────────────
    print("\n" + "─" * 60)
    if errors:
        print(f"VALIDATION FAILED: {len(errors)} error(s) found.")
        sys.exit(1)
    else:
        companies = sum(1 for e in entities if e.get("type") == "company")
        persons = sum(1 for e in entities if e.get("type") == "person")
        other = len(entities) - companies - persons
        print("VALIDATION PASSED ✓")
        print(f"  Total entities:  {len(entities)}  ({companies} companies, {persons} persons, {other} other)")
        print(f"  Relationships:   {len(relationships)}")
        print(f"  Schema:          {db.get('_schema', '?')}")
        print(f"  Last updated:    {db.get('_updated', '?')}")


if __name__ == "__main__":
    main()
