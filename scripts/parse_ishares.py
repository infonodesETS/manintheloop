#!/usr/bin/env python3
"""
parse_ishares.py — Parse iShares ETF CSV holdings files.

iShares CSVs have a multi-row metadata header before the actual column headers.
This module finds the real header row (starts with "Ticker,"), parses all equity
rows, and returns normalized dicts.

Usage as module:
    from parse_ishares import parse_csv
    rows = parse_csv("rawdata/ishares_metals_mining_gics151040.csv",
                     etf_name="iShares MSCI Global Metals & Mining Producers ETF",
                     etf_ticker="PICK",
                     gics_code="151040")

Usage as CLI (prints JSON):
    python3 parse_ishares.py <csvfile> --etf-name "..." --etf-ticker "..." --gics-code "..."
"""

import csv
import json
import argparse
import os
import re
import sys
import unicodedata


# Legal suffixes to strip when building a normalized name for deduplication.
# Applied in order (longest first) to avoid partial matches.
_LEGAL_SUFFIXES = [
    r"\bCORPORATION\b",
    r"\bCORP\b",
    r"\bLIMITED\b",
    r"\bLTD\b",
    r"\bINCORPORATED\b",
    r"\bINC\b",
    r"\bPUBLIC LIMITED COMPANY\b",
    r"\bPLC\b",
    r"\bSOCIETE ANONYME\b",
    r"\bS\.A\.\b",
    r"\bS\.A\b",
    r"\bNAAMLOZE VENNOOTSCHAP\b",
    r"\bN\.V\.\b",
    r"\bN\.V\b",
    r"\bNV\b",
    r"\bAKTIENGESELLSCHAFT\b",
    r"\bAG\b",
    r"\bSE\b",
    r"\bSPA\b",
    r"\bS\.P\.A\.\b",
    r"\bAB\b",
    r"\bASA\b",
    r"\bOYJ\b",
    r"\bOY\b",
    r"\bCOMPANY\b",
    r"\bCO\b",
    r"\bGROUP\b",
    r"\bHOLDINGS\b",
    r"\bHOLDING\b",
    r"\bINTERNATIONAL\b",
    r"\bINTL\b",
    r"\bSH\b",        # e.g. "CIA VALE DO RIO DOCE SH"
    r"\bCIA\b",       # Compañía
    r"\bGMBH\b",
    r"\bKGAA\b",
]


def normalize_name(raw: str) -> str:
    """
    Strip legal suffixes and normalize for deduplication.
    Returns uppercase with extra whitespace collapsed.
    """
    s = raw.upper().strip()
    for pattern in _LEGAL_SUFFIXES:
        s = re.sub(pattern, "", s)
    # Remove trailing punctuation and whitespace
    s = re.sub(r"[,.\-]+$", "", s).strip()
    # Collapse multiple spaces
    s = re.sub(r"\s+", " ", s).strip()
    return s


# ── Matching an iShares row to an existing card (2026-12-12) ─────────────────
#
# normalize_name() is kept as it was: build_database.py uses it for its keys and display_name() for the
# names of new cards, and their output must not change. Matching uses the functions below, so that a card
# renamed after the import ("Exosens SA" -> "Exosens", or a name truncated at 34 characters by the iShares
# export written in full) is still found by the next import instead of getting a duplicate.

# Forms left in the key by normalize_name() (it strips "S.A." but not "SA"), stripped from the end of
# the key for matching only, repeatedly ("PUBLICIS GROUPE SA" -> "PUBLICIS"). Same forms that
# build_edf_entities.py strips.
_MATCH_TAIL = re.compile(r"(?:^|\s)(?:SA|S A|SAS|SARL|SRL|BV|KG|GROUPE)$")

# Two spellings of the same exchange in the CSVs: the UCITS file (DFND) writes
# "New York Stock Exchange Inc.", the US files (PICK, IXN, IXP) write "NYSE".
_EXCHANGE_ALIASES = {"NEW YORK STOCK EXCHANGE INC.": "NYSE"}


def match_key(raw: str) -> str:
    """Name key for matching: normalize_name(), accents and punctuation ignored, "SA" and the forms of
    _MATCH_TAIL stripped from the end. "ORANGE SA", "Orange S.A.", "Orange S A" and "Orange" give "ORANGE".
    Never empty when normalize_name() is not: a name made only of forms keeps its last form."""
    s = unicodedata.normalize("NFKD", normalize_name(raw or ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^0-9A-Z]+", " ", s.upper()).strip()
    while True:
        t = _MATCH_TAIL.sub("", s).strip()
        if t == s or not t:
            return s
        s = t


def exchange_key(exchange) -> str:
    """Exchange name for matching: upper case, known aliases merged."""
    x = (exchange or "").strip().upper()
    return _EXCHANGE_ALIASES.get(x, x)


def is_retired(entity: dict) -> bool:
    """Retired card: history entry action == "entity_retired" (the rule of list_retired.py)."""
    return any(isinstance(h, dict) and h.get("action") == "entity_retired"
               for h in entity.get("history") or [])


def canonical_of(entity: dict, by_id: dict) -> dict | None:
    """The active card a retired card was merged into (following the chain), else None."""
    seen = set()
    while entity is not None and is_retired(entity):
        if entity["id"] in seen:
            return None
        seen.add(entity["id"])
        target = None
        for h in entity.get("history") or []:
            if isinstance(h, dict) and h.get("action") == "entity_retired":
                target = h.get("canonical")
        entity = by_id.get(target) if target else None
    return entity


class MatchIndex:
    """Indexes of the company cards of a database for matching iShares rows.

    by_ticker: (stock_ticker, exchange_key) of every sources.ishares entry of an active card -> card IDs.
    by_key:    normalize_name(name) -> card, on every company card, last one wins (the index used by
               import_ishares_aerospace.py before 2026-12-12; a retired card is followed to its canonical).
    by_match:  match_key(name) -> card IDs, active cards only.
    """

    def __init__(self, entities: list[dict]):
        self.by_id = {e["id"]: e for e in entities}
        self.by_ticker: dict[tuple, list[str]] = {}
        self.by_key: dict[str, dict] = {}
        self.by_match: dict[str, list[str]] = {}
        for e in entities:
            self.add(e)

    def add(self, e: dict) -> None:
        self.by_id[e["id"]] = e
        if e.get("type") != "company":
            return
        self.by_key[normalize_name(e["name"])] = e
        if is_retired(e):
            return
        for b in (e.get("sources") or {}).get("ishares") or []:
            if isinstance(b, dict) and b.get("stock_ticker"):
                k = (b["stock_ticker"].strip().upper(), exchange_key(b.get("exchange")))
                ids = self.by_ticker.setdefault(k, [])
                if e["id"] not in ids:
                    ids.append(e["id"])
        ids = self.by_match.setdefault(match_key(e["name"]), [])
        if e["id"] not in ids:
            ids.append(e["id"])

    def find(self, row: dict, aliases: dict | None = None):
        """Return (card, method, note) for a parsed CSV row.

        Order: (1) manual alias on the row's name_key; (2) ticker and exchange already recorded in the
        sources.ishares of one active card; (3) normalize_name() of the card name, as before 2026-12-12
        (a retired card is followed to its active canonical); (4) match_key() of the card name, one active
        card only. card is None when nothing matches (a new card may be created) and also when the row must
        not be imported automatically: then method is "REFUSED" and note says why.

        Refused (2026-12-12): ticker on several active cards and the name does not pick one of them; ticker
        on one card X while the exact name (3) leads to another active card Y (ticker reassigned, or a wrong
        card); match_key on several active cards. A note is always given for a match by match_key (it can
        tie a listed company to a subsidiary with the same name) and for a match by ticker whose name key is
        not a prefix of the card's key nor the other way round (ticker possibly reassigned, or card renamed).
        """
        nk = row["name_key"]
        if aliases and nk in aliases and aliases[nk] in self.by_id:
            return self.by_id[aliases[nk]], f"manual_alias→{aliases[nk]}", ""

        by_name, name_method = None, None
        hit = self.by_key.get(nk)
        if hit is not None:
            if is_retired(hit):
                hit = canonical_of(hit, self.by_id)
                name_method = "name_key→canonical"
            else:
                name_method = "name_key"
            by_name = hit
        if by_name is None:
            ids = self.by_match.get(match_key(row.get("name_raw") or nk), [])
            if len(ids) == 1:
                by_name, name_method = self.by_id[ids[0]], "match_key"
            elif len(ids) > 1:
                name_method = "match_key ambiguous: " + ", ".join(ids)

        tk = ((row.get("stock_ticker") or "").strip().upper(), exchange_key(row.get("exchange")))
        t_ids = self.by_ticker.get(tk, []) if tk[0] else []
        if len(t_ids) == 1:
            card = self.by_id[t_ids[0]]
            if by_name is not None and by_name["id"] != card["id"]:
                if name_method.startswith("name_key"):
                    return None, "REFUSED", (f"ticker {tk[0]} ({tk[1]}) on {card['id']} {card['name']}, "
                                             f"exact name on {by_name['id']} {by_name['name']}")
                return card, "ticker", f"match_key points to {by_name['id']} {by_name['name']}"
            rk, ck = match_key(row.get("name_raw") or nk), match_key(card["name"])
            if not (rk.startswith(ck) or ck.startswith(rk)):
                return card, "ticker", f"name differs from the card (CSV key {rk!r}, card key {ck!r})"
            return card, "ticker", ""
        if len(t_ids) > 1:
            if by_name is not None and by_name["id"] in t_ids:
                return by_name, name_method, f"ticker on {', '.join(t_ids)}"
            return None, "REFUSED", f"ticker {tk[0]} ({tk[1]}) on {', '.join(t_ids)}, name does not decide"

        if by_name is not None:
            if name_method == "match_key":
                return by_name, name_method, "matched without legal forms, accents and punctuation: check the card"
            return by_name, name_method, ""
        if name_method and name_method.startswith("match_key ambiguous"):
            return None, "REFUSED", name_method
        return None, None, ""


def display_name(raw: str) -> str:
    """
    Convert ALL-CAPS CSV name to title case with legal suffixes stripped.
    e.g. "BHP GROUP LTD" → "BHP Group"
    """
    stripped = normalize_name(raw)
    # Title-case word by word, but keep known all-caps acronyms
    words = stripped.split()
    titled = []
    for w in words:
        # Keep if it looks like an acronym (all letters, ≤4 chars)
        if w.isalpha() and len(w) <= 4:
            titled.append(w)
        else:
            titled.append(w.capitalize())
    return " ".join(titled)


def parse_float(val: str) -> float | None:
    """Parse a numeric string that may contain commas."""
    if not val or not val.strip() or val.strip() == "-":
        return None
    try:
        return float(val.replace(",", ""))
    except ValueError:
        return None


def parse_csv(
    filepath: str,
    etf_name: str,
    etf_ticker: str,
    gics_code: str,
    extracted_at: str | None = None,
) -> list[dict]:
    """
    Parse an iShares ETF CSV file and return a list of equity holding dicts.

    Each dict contains:
        name            - display name (title case, legal suffixes stripped)
        name_raw        - original name from CSV (ALL CAPS)
        name_key        - normalized key for deduplication
        stock_ticker    - ticker symbol from CSV
        stock_sector    - GICS sector from CSV (e.g. "Materials", "Information Technology")
        weight_pct      - portfolio weight as float (e.g. 12.25)
        location        - country of domicile
        exchange        - exchange name
        currency        - trading currency
        etf_name        - ETF full name
        etf_ticker      - ETF ticker
        gics_code       - ETF GICS classification code (e.g. "151040", "45", "50")
        extracted_at    - extraction date (YYYY-MM-DD)
        source_file     - basename of source CSV
    """
    if extracted_at is None:
        from datetime import date
        extracted_at = date.today().isoformat()

    with open(filepath, encoding="utf-8-sig") as f:
        lines = f.readlines()

    # Find the real header row (starts with "Ticker,")
    header_idx = None
    for i, line in enumerate(lines):
        if line.strip().startswith("Ticker,"):
            header_idx = i
            break

    if header_idx is None:
        raise ValueError(f"Could not find header row in {filepath}")

    reader = csv.DictReader(lines[header_idx:])
    results = []

    for row in reader:
        # Skip non-equity rows (Cash, Money Market, Futures, etc.)
        # Use `or ""` to handle None values from short/malformed footer rows
        if (row.get("Asset Class") or "").strip() != "Equity":
            continue

        name_raw = (row.get("Name") or "").strip()
        if not name_raw:
            continue

        results.append({
            "name": display_name(name_raw),
            "name_raw": name_raw,
            "name_key": normalize_name(name_raw),
            "stock_ticker": row.get("Ticker", "").strip(),
            "stock_sector": row.get("Sector", "").strip() or None,
            "weight_pct": parse_float(row.get("Weight (%)", "")),
            "location": row.get("Location", "").strip() or None,
            "exchange": row.get("Exchange", "").strip() or None,
            "currency": row.get("Currency", "").strip() or None,
            "etf_name": etf_name,
            "etf_ticker": etf_ticker,
            "gics_code": gics_code,
            "extracted_at": extracted_at,
            "source_file": os.path.basename(filepath),
        })

    return results


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse an iShares ETF CSV file to JSON")
    parser.add_argument("filepath", help="Path to the iShares CSV file")
    parser.add_argument("--etf-name", required=True, help="Full ETF name")
    parser.add_argument("--etf-ticker", required=True, help="ETF ticker symbol")
    parser.add_argument("--gics-code", required=True, help="GICS code for this ETF")
    parser.add_argument("--extracted-at", help="Extraction date YYYY-MM-DD (default: today)")
    args = parser.parse_args()

    rows = parse_csv(
        args.filepath,
        etf_name=args.etf_name,
        etf_ticker=args.etf_ticker,
        gics_code=args.gics_code,
        extracted_at=args.extracted_at,
    )
    print(json.dumps(rows, ensure_ascii=False, indent=2))
    print(f"\n# {len(rows)} equity rows", file=sys.stderr)
