#!/usr/bin/env python3
"""
import_ishares_aerospace.py — Import iShares Aerospace & Defense (GICS 201010) ETF holdings.

Input:  rawdata/ishare_aerospace_defense_GICS201010_en.csv  (converted from Italian locale)
Output: docs/data/database.json

For each equity row:
  - If a matching company already exists: append a new sources.ishares entry (if this ETF not
    already recorded). Matching (parse_ishares.MatchIndex, since 2026-12-12): MANUAL_ALIASES, then
    ticker and exchange already in the sources.ishares of one active card, then the normalized name
    (normalize_name; a retired card is followed to its canonical), then the matching key (match_key:
    "SA", accents and punctuation ignored) of one active card. A card renamed after the import is
    therefore found again, not duplicated.
  - If no match: create a new IN-NNNN entity
  - A row whose ticker is on several active cards and whose name does not decide, or whose matching
    key is on several active cards, is REFUSED: nothing is written (exit 1), the rows are listed.

Usage:
    python3 scripts/import_ishares_aerospace.py [--dry-run]

Run from the refactoringDB/ root directory.
Validate after running:
    python3 scripts/validate.py
"""

import argparse
import json
import os
import sys
from datetime import date

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts"))

from parse_ishares import parse_csv, MatchIndex

DATABASE_PATH = os.path.join(BASE, "docs", "data", "database.json")
CSV_PATH = os.path.join(BASE, "rawdata", "ishare_aerospace_defense_GICS201010_en.csv")

ETF_NAME = "iShares Global Aerospace & Defence UCITS ETF"
ETF_TICKER = "DFND"
GICS_CODE = "201010"
EXTRACTED_AT = "2026-03-30"

TODAY = date.today().isoformat()
SCRIPT = "import_ishares_aerospace.py"

# ── Manual aliases ─────────────────────────────────────────────────────────────
# name_key (from parse_ishares.py normalize_name) → existing entity ID
# Used when the ETF name_key doesn't exactly match the DB entity's normalized name,
# but both refer to the same company.
MANUAL_ALIASES: dict[str, str] = {
    # "THALES SA" normalizes to "THALES SA" but DB has IN-1132 "Thales" → "THALES"
    "THALES SA": "IN-1132",
    # "DASSAULT AVIATION SA" → "DASSAULT AVIATION SA" vs DB "Dassault Aviation" → "DASSAULT AVIATION"
    "DASSAULT AVIATION SA": "IN-1276",
    # "LEONARDO FINMECCANICA" (after stripping SPA) vs DB "Leonardo Societa Per Azioni" → different keys
    "LEONARDO FINMECCANICA": "IN-0841",
    # "SAAB CLASS B" → DB IN-1329 "Saab" (Saab AB parent, Q219501)
    "SAAB CLASS B": "IN-1329",
    # Cards renamed in the iShares name batch of 2026-12-12 (legal form "SA" or a name cut at 34 characters
    # by the iShares export): key of the CSV row (normalize_name) -> card. Only IN-1394 and IN-1401 are in
    # the DFND file; the other rows come from PICK, IXN and IXP, which have no incremental import: their
    # aliases are here so that a row with that name never makes a new card if ticker or exchange change.
    "ACERINOX SA": "IN-0003",  # Acerinox
    "APERAM SA": "IN-0030",  # Aperam
    "ARCELORMITTAL SA": "IN-0036",  # ArcelorMittal
    "ATALAYA MINING COPPER SA": "IN-0043",  # Atalaya Mining Copper
    "BEKAERT (D) SA": "IN-0052",  # Bekaert
    "BRADESPAR PREF SA": "IN-0056",  # Bradespar
    "CAP SA": "IN-0065",  # CAP
    "COMPANHIA SIDERURGICA NACIONAL SA": "IN-0098",  # Companhia Siderurgica Nacional
    "ERAMET SA": "IN-0121",  # Eramet
    "GERDAU PREF SA": "IN-0142",  # Gerdau
    "GRUPA KETY SA": "IN-0150",  # Grupa Kety
    "JASTRZEBSKA SPOLKA WEGLOWA SA": "IN-0181",  # Jastrzebska Spolka Weglowa
    "KGHM POLSKA MIEDZ SA": "IN-0198",  # KGHM Polska Miedz
    "LOGITECH SA": "IN-0214",  # Logitech International
    "METALURGICA GERDAU PREF SA": "IN-0230",  # Metalurgica Gerdau
    "ORANGE SA": "IN-0279",  # Orange
    "PUBLICIS GROUPE SA": "IN-0293",  # Publicis Groupe
    "TELEFONICA SA": "IN-0369",  # Telefonica
    "VIOHALCO SA": "IN-0407",  # Viohalco
    "EXOSENS SA": "IN-1394",  # Exosens
    "EXAIL TECHNOLOGIES SA": "IN-1401",  # Exail Technologies
    "AMERICAN BATTERY TECHNOLOGY COMPAN": "IN-0022",  # American Battery Technology Company
    "CHINA NONFERROUS MINING CORPORATIO": "IN-0081",  # China Nonferrous Mining Corporation
    "CHINA RARE EARTH RESOURCES AND TEC": "IN-0083",  # China Rare Earth Resources and Technology
    "CHINA TUNGSTEN AND HIGHTECH MATERI": "IN-0085",  # China Tungsten and Hightech Materials
    "COGNIZANT TECHNOLOGY SOLUTIONS COR": "IN-0092",  # Cognizant Technology Solutions
    "INNER MONGOLIA XINGYE SILVER&TIN M": "IN-0174",  # Inner Mongolia Xingye Silver&Tin Mining
    "KARDEMIR KARABUK DEMIR CELIK SANAY": "IN-0194",  # Kardemir Karabuk Demir Celik Sanayi ve Ticaret
    "ROGERS COMMUNICATIONS NON-VOTING I": "IN-0307",  # Rogers Communications
    "SHANDONG HONGQIAO ALUMINUM INDUSTR": "IN-0327",  # Shandong Hongqiao Aluminum Industry Holding
    "TR ANADOLU METAL MADENCILIK ISLETM": "IN-0387",  # TR Anadolu Metal Madencilik Isletmeleri
    "USINAS SIDERURGICAS DE MINAS GERAI": "IN-0400",  # Usinas Siderurgicas de Minas Gerais
    "WESTERN SUPERCONDUCTING TECHNOLOGI": "IN-0420",  # Western Superconducting Technologies
    "XINJIANG XINXIN MINING INDUSTRY LT": "IN-0428",  # Xinjiang Xinxin Mining Industry
    "CHINA METAL RECYCLING () L": "IN-0079",  # China Metal Recycling (Holdings)
    "GUANGDONG HEC TECHNOLOGY L": "IN-0152",  # Guangdong HEC Technology Holding
    "JIAXIN RESOURCES INV": "IN-0185",  # Jiaxin International Resources Investment
    "JINCHUAN RESOU": "IN-0186",  # Jinchuan Group International Resources
    "SHOPIFY SUBORDINATE VOTING CLA": "IN-0330",  # Shopify
    "SHOUGANG FUSHAN RESOURCES LT": "IN-0331",  # Shougang Fushan Resources Group
    "TONGLING NONFERROUS METALS L": "IN-0386",  # Tongling Nonferrous Metals Group
    # Names chosen by Nelson on 2026-12-12 (share class kept: IN-0313 is the share_class_variant of IN-0312)
    "SAMSUNG ELECTRONICS NON VOTING PRE": "IN-0313",  # Samsung Electronics Preferred (005935)
    "TELEFONICA BRASIL ADS REPRESENTING": "IN-0368",  # Telefonica Brasil (ADS, NYSE VIV)
    # Batch of 2026-12-13 (Evani, review Fuser): share class in the name
    "MECHEL PREF": "IN-0225",  # Mechel (preferred, MTLRP)
    # Names chosen by Nelson on 2026-12-13 (proposals of Fuser)
    "BUENAVENTURA ADR REPRESENTING": "IN-0060",  # Buenaventura (ADR, NYSE BVN)
    "FERBASA PREF": "IN-0129",  # Ferbasa (preferred, FESA4)
    # Cards renamed before the aliases existed: until 2026-12-26 their rows were found by ticker and exchange only
    "ALUMINUM OF CHINA": "IN-0020",  # Chalco: one key for both listings, 2600 (Hong Kong) and 601600 (Shanghai)
    "APPLIED MATERIAL": "IN-0033",  # Applied Materials ("APPLIED MATERIAL INC" in the CSV)
    "ERICSSON B": "IN-0123",  # Ericsson, the parent company (not IN-0655 Ericsson AB, a subsidiary)
    "META PLATFORMS CLASS A": "IN-0228",  # Meta Platforms
}


def build_ishares_block(row: dict) -> dict:
    return {
        "extracted_at": row["extracted_at"],
        "etf_name": row["etf_name"],
        "etf_ticker": row["etf_ticker"],
        "gics_code": row["gics_code"],
        "stock_ticker": row["stock_ticker"],
        "stock_sector": row["stock_sector"],
        "weight_pct": row["weight_pct"],
        "location": row["location"],
        "exchange": row["exchange"],
        "currency": row["currency"],
        "source_file": row["source_file"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="Print actions without modifying database.json")
    args = parser.parse_args()
    dry = args.dry_run

    # ── Load DB ────────────────────────────────────────────────────────────────
    with open(DATABASE_PATH, encoding="utf-8") as f:
        db = json.load(f)

    entities = db["entities"]

    # ── Matching indexes (ticker, name; see parse_ishares.MatchIndex) ─────────
    index = MatchIndex(entities)

    # ── Find max IN-NNNN ID ───────────────────────────────────────────────────
    max_in = max(
        int(e["id"][3:]) for e in entities if e["id"].startswith("IN-")
    )

    # ── Parse ETF CSV ──────────────────────────────────────────────────────────
    rows = parse_csv(
        CSV_PATH,
        etf_name=ETF_NAME,
        etf_ticker=ETF_TICKER,
        gics_code=GICS_CODE,
        extracted_at=EXTRACTED_AT,
    )
    print(f"Parsed {len(rows)} equity rows from {os.path.basename(CSV_PATH)}")

    # ── Dedup within ETF (share classes: same name_key → keep higher weight) ──
    seen: dict[str, dict] = {}
    for row in rows:
        nk = row["name_key"]
        if nk not in seen or (row["weight_pct"] or 0) > (seen[nk]["weight_pct"] or 0):
            seen[nk] = row
    rows = list(seen.values())
    print(f"  After intra-ETF dedup: {len(rows)} rows")

    # ── Match / create ─────────────────────────────────────────────────────────
    stats = {"updated": 0, "created": 0, "skipped": 0, "refused": 0}
    new_entities: list[dict] = []
    refused: list[str] = []

    for row in rows:
        block = build_ishares_block(row)

        entity, match_method, note = index.find(row, MANUAL_ALIASES)
        if note and entity is not None:
            print(f"  NOTE {row['stock_ticker']} {row['name_raw']}: matched by {match_method} "
                  f"to {entity['id']} {entity['name']} ({note})")

        if match_method == "REFUSED":
            print(f"  REFUSED {row['stock_ticker']} {row['name_raw']}: {note}")
            refused.append(f"{row['stock_ticker']} {row['name_raw']}: {note}")
            stats["refused"] += 1
            continue

        if entity is not None:
            # ── Update existing entity ─────────────────────────────────────
            src = entity.setdefault("sources", {})
            if src.get("ishares") is None:
                src["ishares"] = []

            existing_etfs = {b["etf_name"] for b in src["ishares"]}
            if ETF_NAME in existing_etfs:
                print(f"  SKIP (already has this ETF): {entity['id']} {entity['name']}")
                stats["skipped"] += 1
                continue

            print(f"  UPDATE ({match_method}): {entity['id']} {entity['name']}")
            if not dry:
                src["ishares"].append(block)
                entity.setdefault("history", []).append({
                    "date": TODAY,
                    "source": "ishares",
                    "author": SCRIPT,
                    "field": "sources.ishares",
                    "old": None,
                    "new": f"{ETF_NAME} ({ETF_TICKER})",
                    "description": (
                        f"Added iShares entry from {ETF_NAME} "
                        f"(GICS {GICS_CODE}, {os.path.basename(CSV_PATH)})"
                    ),
                })
            stats["updated"] += 1

        else:
            # ── Create new entity ──────────────────────────────────────────
            max_in += 1
            new_id = f"IN-{max_in:04d}"
            print(f"  CREATE {new_id}: {row['name']}")
            new_entity = {
                "id": new_id,
                "type": "company",
                "roles": ["manufacturer"],
                "name": row["name"],
                "sector": None,
                "wikidata_id": None,
                "sources": {
                    "ishares": [block],
                    "crunchbase": None,
                    "infonodes": None,
                    "wikidata": None,
                    "edf": None,
                    "edf_project": None,
                },
                "history": [{
                    "date": TODAY,
                    "source": "ishares",
                    "author": SCRIPT,
                    "field": "*",
                    "old": None,
                    "new": None,
                    "description": (
                        f"Initial import from {ETF_NAME} "
                        f"(GICS {GICS_CODE}, {os.path.basename(CSV_PATH)})"
                    ),
                }],
                "validation": [{
                    "status": "needs_review",
                    "description": (
                        "Roles and sector inferred from iShares ETF import only. "
                        "Confirm manufacturer status and enrich with Crunchbase."
                    ),
                    "author": SCRIPT,
                    "datestamp": TODAY,
                }],
                "tags": [],
            }
            new_entities.append(new_entity)
            if not dry:
                entities.append(new_entity)
                index.add(new_entity)
            stats["created"] += 1

    # ── Summary ────────────────────────────────────────────────────────────────
    print(f"\n{'DRY RUN — ' if dry else ''}Results:")
    print(f"  Updated (existing entities): {stats['updated']}")
    print(f"  Created (new entities):      {stats['created']}")
    print(f"  Skipped (ETF already set):   {stats['skipped']}")
    if refused:
        print(f"  Refused (decide by hand):    {stats['refused']}")

    if new_entities:
        print(f"\nNew entities ({len(new_entities)}):")
        for e in new_entities:
            ishares = e["sources"]["ishares"][0]
            print(f"  {e['id']}  {e['name']:45s}  ({ishares['location']})")

    if refused:
        print(f"\nREFUSED rows ({len(refused)}): nothing written. Add a MANUAL_ALIASES row for each "
              f"(name_key -> card ID) after checking the card, then run again.")
        for r in refused:
            print(f"  {r}")
        sys.exit(1)

    if dry:
        print("\nDry run — no changes written.")
        return

    # ── Write DB ───────────────────────────────────────────────────────────────
    db["_updated"] = TODAY
    with open(DATABASE_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)
    print(f"\nWritten {DATABASE_PATH}")
    print("Next: python3 scripts/validate.py")


if __name__ == "__main__":
    main()
