#!/usr/bin/env python3
"""
fetch_edf_bulk.py — Fetch all EDF calls from the EU Participant Portal and save
to rawdata/edf_calls.json.

What it does
------------
1. Paginated bulk fetch of all EDF topic identifiers (same logic as the browser
   tab's autocomplete fetch, but with no CORS restrictions).
2. For every call: fetch full metadata (ccm2Id, title, status, description,
   budget) plus funded project list.
3. For every project: fetch participant-level details (budget, countries, roles).
4. Save structured output to rawdata/edf_calls.json.

Modes
-----
  (default)   Full fetch: all calls, all projects, all participants.
  --update    Incremental: re-check calls with no projects (any status), calls
              whose last fetch failed, open/forthcoming calls and calls never
              fetched. Merges into the existing data.
  --reenrich  Re-fetch project details for all calls that already have projects.
  --limit N   Stop after processing N calls (for testing). Default: 0 (no limit).
  --output F  Write the result to F (a new file) instead of rawdata/edf_calls.json.
              The existing data is always read from rawdata/edf_calls.json, which
              is then left untouched. F must not exist yet.

Usage
-----
  python3 scripts/fetch_edf_bulk.py
  python3 scripts/fetch_edf_bulk.py --output /path/to/edf_calls_fetch_YYYY-MM-DD.json
  python3 scripts/fetch_edf_bulk.py --update
  python3 scripts/fetch_edf_bulk.py --update --limit 10

Rules (2026-12-10, after the EDF diagnosis of 2026-12-09/10)
-----------------------------------------------------------
  - A ccm2Id already known is never replaced by an empty one (phase 1).
  - A missing ccm2Id is read from the public topic page
    (data/topicDetails/<identifier>.json); the search API is only a fallback.
  - EDF 2021: the portal lists the projects of each 2021 topic under a hidden
    twin topic "<identifier>-2" with its own ccm2Id. The fixed table
    scripts/data/edf_twin_topics_2021.json gives those ids; the projects are
    stored under the public topic, the twin ids in the call field
    "ccm2Id_projects". Each project document must name the twin topic in
    topicAbbreviation, otherwise the call is treated as an error.
  - A network/HTTP error is not an empty list. HTTP 429/5xx and network errors
    are retried; if a request still fails, the call keeps the projects it had,
    gets "_projects_error" (the reason) and keeps its old "_projects_fetched_at".
    --update re-checks it next time.
  - With --output the file has a "_fetch_report" block (rawdata/edf_calls.json
    never gets it; the summary is printed): failed requests, calls without a
    ccm2Id (not failures), calls that lost projects,
    projects per year.

API endpoints used
------------------
  Search API  POST https://api.tech.ec.europa.eu/search-api/prod/rest/search
              pageNumber is 1-indexed; parameters go in the POST body.
  Topic page  GET  https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails/{identifier lower case}.json
  Projects    GET  https://ec.europa.eu/info/funding-tenders/opportunities/api/topicProjectsList.json?topicId=...
  Doc API     GET  https://api.tech.ec.europa.eu/search-api/prod/rest/document/{programId}{businessId}?apiKey=SEDIA_NONH2020_PROD
"""

import argparse
import http.client
import json
import os
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlencode, quote
from urllib.request import urlopen, Request
from urllib.error import HTTPError

# ── Paths ─────────────────────────────────────────────────────────────────────
BASE        = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_PATH = os.path.join(BASE, "rawdata", "edf_calls.json")
TWIN_TABLE_PATH = os.path.join(BASE, "scripts", "data", "edf_twin_topics_2021.json")

# ── API constants ──────────────────────────────────────────────────────────────
SEARCH_API   = "https://api.tech.ec.europa.eu/search-api/prod/rest/search"
DOC_API      = "https://api.tech.ec.europa.eu/search-api/prod/rest/document"
PROJECTS_API = "https://ec.europa.eu/info/funding-tenders/opportunities/api/topicProjectsList.json"
TOPIC_DETAILS_API = "https://ec.europa.eu/info/funding-tenders/opportunities/data/topicDetails"
YEARS        = [2027, 2026, 2025, 2024, 2023, 2022, 2021]
PAGE_SIZE    = 50
MAX_PAGES    = 10    # safety cap per year

# ── Polite delays (seconds) ────────────────────────────────────────────────────
DELAY_PAGE    = 0.5   # between paginated bulk-fetch pages
DELAY_YEAR    = 0.8   # between years during bulk fetch
DELAY_CALL    = 1.0   # between calls during detail fetch
DELAY_PROJECT = 0.8   # between projects during detail fetch

# ── Retries ───────────────────────────────────────────────────────────────────
NO_CCM2ID    = "ccm2Id not found"         # the portal answered; no ccm2Id for this topic
RETRY_STATUS = (429, 500, 502, 503, 504)   # HTTP codes worth a new attempt
MAX_WAIT     = 60                          # cap for Retry-After (seconds)


# ══════════════════════════════════════════════════════════════════════════════
# HTTP helpers
# ══════════════════════════════════════════════════════════════════════════════

class FetchError(Exception):
    """A request that did not give a usable answer (network, HTTP error, bad JSON)."""

    def __init__(self, url: str, reason: str, status: int | None = None):
        super().__init__(f"{reason} ({url[:100]})")
        self.url = url
        self.reason = reason
        self.status = status


def _retry_wait(err: HTTPError | None, attempt: int) -> float:
    """Seconds to wait before a new attempt: Retry-After if the server gives it, else 5, 10, 15…"""
    if err is not None and err.headers is not None:
        ra = (err.headers.get("Retry-After") or "").strip()
        if ra.isdigit():
            return min(int(ra), MAX_WAIT)
    return 5 * attempt


def _request_json(req: Request, method: str, url: str, timeout: int, retries: int):
    """Send req → parsed JSON. Retries on HTTP 429/5xx and network errors; raises FetchError."""
    for attempt in range(1, retries + 1):
        try:
            with urlopen(req, timeout=timeout) as r:
                raw = r.read()
        except HTTPError as e:
            if e.code in RETRY_STATUS and attempt < retries:
                wait = _retry_wait(e, attempt)
                print(f"    [retry {attempt}/{retries}] {method} HTTP {e.code} — waiting {wait}s…", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"    [warn] {method} {url[:80]}… → HTTP {e.code}", file=sys.stderr)
            raise FetchError(url, f"HTTP {e.code}", e.code) from e
        except (OSError, http.client.HTTPException) as e:   # URLError, timeouts, resets, IncompleteRead
            if attempt < retries:
                wait = _retry_wait(None, attempt)
                print(f"    [retry {attempt}/{retries}] {method} {e} — waiting {wait}s…", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"    [warn] {method} {url[:80]}… → {e}", file=sys.stderr)
            raise FetchError(url, f"network: {e}") from e
        try:
            return json.loads(raw.decode())
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            print(f"    [warn] {method} {url[:80]}… → invalid JSON", file=sys.stderr)
            raise FetchError(url, "invalid JSON") from e
    raise FetchError(url, "no attempt made")   # only if retries < 1


def http_get(url: str, timeout: int = 20, retries: int = 3) -> dict | list:
    """GET request → parsed JSON. Raises FetchError on failure (never returns None)."""
    req = Request(url, headers={"Accept": "application/json", "User-Agent": "infonodes-fetcher/1.0"})
    return _request_json(req, "GET", url, timeout, retries)


def http_post(url: str, params: dict, timeout: int = 20, retries: int = 3) -> dict | list:
    """POST with an application/x-www-form-urlencoded body → parsed JSON. Raises FetchError."""
    req = Request(
        url, data=urlencode(params).encode(),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
            "User-Agent": "infonodes-fetcher/1.0",
        }
    )
    return _request_json(req, "POST", url, timeout, retries)


# ══════════════════════════════════════════════════════════════════════════════
# Phase 1 — Bulk fetch: all EDF identifiers + metadata
# ══════════════════════════════════════════════════════════════════════════════

def fetch_all_topics(errors: list | None = None) -> dict:
    """
    Returns a dict keyed by identifier:
      { "EDF-2024-DA-...": { identifier, title, status, deadline, ccm2Id,
                             description, budget_overview, _fetched_at }, ... }
    A page that fails ends that year; the failure is appended to `errors`.
    """
    seen    = {}   # identifier → record
    query   = {"bool": {"must": [{"terms": {"type": ["1", "2", "8"]}}]}}

    for year in YEARS:
        print(f"\n  Year {year}:")
        new_this_year = 0

        for page in range(1, MAX_PAGES + 1):
            try:
                data = http_post(SEARCH_API, {
                    "apiKey":     "SEDIA",
                    "text":       f"EDF-{year}",
                    "query":      json.dumps(query),
                    "pageNumber": page,
                    "pageSize":   PAGE_SIZE,
                })
            except FetchError as e:
                if errors is not None:
                    errors.append(f"year {year} page {page}: {e.reason}")
                break
            if not data:
                break

            results    = data.get("results") or []
            new_page   = 0

            for r in results:
                meta   = r.get("metadata") or {}
                id_raw = meta.get("identifier") or []
                raw_id = (id_raw[0] if (isinstance(id_raw, list) and id_raw) else id_raw) or ""
                if not raw_id:
                    continue
                identifier = str(raw_id).upper()
                if not identifier.startswith("EDF-"):
                    continue
                if identifier in seen:
                    continue

                def get1(key):
                    v = meta.get(key) or []
                    return (v[0] if (isinstance(v, list) and v) else v) or ""

                budget_overview = None
                budget_raw = meta.get("budgetOverview") or []
                if budget_raw:
                    try:
                        budget_overview = json.loads(budget_raw[0] if isinstance(budget_raw, list) else budget_raw)
                    except (json.JSONDecodeError, TypeError):
                        pass

                seen[identifier] = {
                    "identifier":     identifier,
                    "title":          get1("title") or get1("topicTitle"),
                    "status":         get1("status"),
                    "deadline":       get1("deadlineDate") or get1("submissionDeadlineDate"),
                    "ccm2Id":         get1("ccm2Id"),
                    "description":    get1("descriptionByte"),
                    "budget_overview": budget_overview,
                    "_fetched_at":    datetime.now(timezone.utc).isoformat(),
                    "projects":       None,   # populated in phase 2
                }
                new_page += 1
                new_this_year += 1

            print(f"    p{page}: {len(results)} results, {new_page} new → {len(seen)} total")

            if new_page == 0 or len(results) < PAGE_SIZE:
                break
            time.sleep(DELAY_PAGE)

        time.sleep(DELAY_YEAR)

    # Sort by year desc, then identifier asc
    ordered = dict(sorted(
        seen.items(),
        key=lambda kv: (
            -(int(kv[0].split("-")[1]) if kv[0].split("-")[1].isdigit() else 0),
            kv[0]
        )
    ))
    print(f"\n  Total unique EDF topics: {len(ordered)}")
    return ordered


# ══════════════════════════════════════════════════════════════════════════════
# Phase 2 — Per-call detail: topic meta (if needed) + projects + participants
# ══════════════════════════════════════════════════════════════════════════════

def fetch_topic_ccm2id(identifier: str) -> str | None:
    """
    ccm2Id of a public topic from its topic page (GET data/topicDetails/<id>.json).
    Returns None if the page does not exist (404) or does not name this topic;
    raises FetchError on any other failure.
    """
    url = f"{TOPIC_DETAILS_API}/{quote(identifier.lower())}.json"
    try:
        data = http_get(url)
    except FetchError as e:
        if e.status == 404:
            return None
        raise
    td = data.get("TopicDetails") if isinstance(data, dict) else None
    if not isinstance(td, dict):
        return None
    if str(td.get("identifier") or "").upper() != identifier.upper():
        return None
    ccm2 = td.get("ccm2Id")
    return str(ccm2) if ccm2 not in (None, "") else None


def fetch_topic_meta(identifier: str) -> dict | None:
    """
    Fetch ccm2Id, description, budget_overview for a specific identifier.
    Uses suffix-only text search to avoid year-bucket result dilution.
    Raises FetchError if the search request fails.
    """
    parts  = identifier.split("-", 2)   # ["EDF", "2024", "DA-C4ISR-..."]
    suffix = parts[2] if len(parts) == 3 else identifier

    query = {
        "bool": {
            "must": [
                {"terms": {"type": ["1", "2", "8"]}},
                {"term":  {"identifier": identifier}},
            ]
        }
    }
    data = http_post(SEARCH_API, {
        "apiKey":     "SEDIA",
        "text":       suffix,
        "query":      json.dumps(query),
        "pageNumber": 1,
        "pageSize":   50,
    })
    if not data:
        return None

    results = data.get("results") or []
    id_upper = identifier.upper()

    match = None
    for r in results:
        meta   = r.get("metadata") or {}
        ids    = meta.get("identifier") or meta.get("topicCode") or []
        id_arr = ids if isinstance(ids, list) else [ids]
        if any((i or "").upper() == id_upper for i in id_arr):
            match = meta
            break

    if not match:
        return None

    def get1(key):
        v = match.get(key) or []
        return (v[0] if (isinstance(v, list) and v) else v) or ""

    budget_overview = None
    budget_raw = match.get("budgetOverview") or []
    if budget_raw:
        try:
            budget_overview = json.loads(budget_raw[0] if isinstance(budget_raw, list) else budget_raw)
        except (json.JSONDecodeError, TypeError):
            pass

    return {
        "ccm2Id":         get1("ccm2Id"),
        "description":    get1("descriptionByte"),
        "budget_overview": budget_overview,
    }


def fetch_projects(topic_id: str) -> list | None:
    """
    Funded projects of a topic (by ccm2Id). [] means the portal answered with no
    projects; None means the request failed or the answer was not a list.
    """
    url  = f"{PROJECTS_API}?topicId={quote(str(topic_id))}"
    try:
        data = http_get(url)
    except FetchError:
        return None
    if not isinstance(data, list):
        print(f"    [warn] project list for topicId {topic_id} is not a list", file=sys.stderr)
        return None
    return data


def norm_budget(val) -> str:
    if not val:
        return ""
    s = str(val).replace("€", "").replace("$", "").replace(",", "").strip()
    try:
        float(s)
        return s
    except ValueError:
        return ""


def fetch_project_details(program_id: str, business_id: str) -> dict | None:
    """
    Fetch participant-level details for a single project via DOC_API.
    Returns None if the request fails or the document is empty. The returned dict
    also has "_topic_abbreviation" (the topic named by the document), which the
    caller removes before storing the project.
    """
    url  = f"{DOC_API}/{program_id}{business_id}?apiKey=SEDIA_NONH2020_PROD"
    try:
        data = http_get(url)
    except FetchError:
        return None
    if not data or not isinstance(data, dict):
        print(f"    [warn] empty document for project {business_id}", file=sys.stderr)
        return None

    meta = data.get("metadata") or {}

    def get1(key, default=""):
        v = meta.get(key)
        if isinstance(v, list):
            return v[0] if v else default
        return v or default

    ORG_DETAILS_BASE = "https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/how-to-participate/org-details/"

    participants = []
    try:
        part_json = get1("participants", "[]")
        for p in json.loads(part_json):
            addr    = p.get("postalAddress") or {}
            cc      = addr.get("countryCode") or ""
            country      = cc.get("description", "") if isinstance(cc, dict) else cc
            country_code = cc.get("abbreviation", "") if isinstance(cc, dict) else ""
            pic = str(p.get("pic") or "")
            participants.append({
                "organization_name": p.get("legalName") or "",
                "pic":               pic,
                "eu_url":            f"{ORG_DETAILS_BASE}{pic}" if pic else "",
                "role":              p.get("role") or "",
                "order":             p.get("order"),
                "status":            p.get("status") or "",
                "activity_type":     p.get("activityType") or "",
                "organization_type": p.get("organizationType") or "",
                "type":              p.get("type") or "",
                "sme":               p.get("sme"),
                "country":           country,
                "country_code":      country_code,
                "city":              addr.get("city") or "",
                "postal_code":       addr.get("postalCode") or "",
                "street":            addr.get("street") or "",
                "latitude":          p.get("latitude") or "",
                "longitude":         p.get("longitude") or "",
                "web_link":          p.get("webLink") or "",
                "eu_contribution":   norm_budget(p.get("eucontribution") or ""),
            })
    except (json.JSONDecodeError, TypeError, AttributeError):
        pass

    return {
        "status":          get1("status"),
        "start_date":      get1("startDate"),
        "end_date":        get1("endDate"),
        "overall_budget":  norm_budget(get1("overallBudget")),
        "eu_contribution": norm_budget(get1("euContributionAmount")),
        "objective":       get1("objective"),
        "type_of_action":  get1("typeOfAction"),
        "participants":    participants,
        "_topic_abbreviation": get1("topicAbbreviation"),
    }


def load_twin_table(path: str = None) -> dict:
    """
    Read the fixed table of EDF 2021 twin topics (scripts/data/edf_twin_topics_2021.json).
    Returns { public_identifier (upper case): [row, ...] }. Exits on a malformed table:
    a wrong row would file projects under the wrong call.
    """
    path = path or TWIN_TABLE_PATH
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"twin topic table unreadable ({path}): {e}")
    table: dict = {}
    seen_ids = set()
    for i, row in enumerate(data.get("rows") or []):
        tid  = str(row.get("twin_ccm2Id") or "")
        pub  = str(row.get("public_identifier") or "")
        twin = str(row.get("twin_identifier") or "")
        if not tid.isdigit() or not pub.startswith("EDF-") or twin.upper() != pub.upper() + "-2":
            sys.exit(f"twin topic table, row {i}: bad row {row!r}")
        if tid in seen_ids:
            sys.exit(f"twin topic table, row {i}: twin_ccm2Id {tid} repeated")
        seen_ids.add(tid)
        table.setdefault(pub.upper(), []).append({"twin_ccm2Id": tid, "twin_identifier": twin})
    return table


def _mark_error(record: dict, reason: str) -> dict:
    """A request failed: keep the projects the call had, record why, keep the old date."""
    print(f"    [error] {record.get('identifier')}: {reason} — previous projects kept", file=sys.stderr)
    record["_projects_error"] = reason
    return record


def fetch_call_detail(record: dict, twins: dict | None = None) -> dict:
    """
    Enrich a call record with full project + participant data.
    Mutates and returns the record. On any failed request the previous
    "projects" list is left as it was and "_projects_error" is set.
    `twins` is the table from load_twin_table() (EDF 2021).
    """
    identifier = record["identifier"]
    ccm2_id    = record.get("ccm2Id")
    twin_rows  = (twins or {}).get(identifier.upper(), [])

    # If we don't have ccm2Id yet: topic page first, then the search API
    try:
        if not ccm2_id:
            print(f"    fetching topic meta for {identifier}…")
            found = fetch_topic_ccm2id(identifier)
            if found:
                record["ccm2Id"] = found
            else:
                meta = fetch_topic_meta(identifier)
                if meta and meta.get("ccm2Id"):
                    record["ccm2Id"]          = meta["ccm2Id"]
                    for key in ("description", "budget_overview"):
                        if meta.get(key):
                            record[key] = meta[key]
            ccm2_id = record.get("ccm2Id")
    except FetchError as e:
        return _mark_error(record, f"ccm2Id lookup failed: {e.reason}")

    twin_ids  = [r["twin_ccm2Id"] for r in twin_rows]
    expected  = {r["twin_ccm2Id"]: r["twin_identifier"].upper() for r in twin_rows}
    topic_ids = ([str(ccm2_id)] if ccm2_id else []) + twin_ids
    if not topic_ids:
        print(f"    [warn] could not resolve ccm2Id for {identifier}")
        if record.get("projects") is None:
            record["projects"] = []
        record["_projects_error"] = NO_CCM2ID
        return record

    # Fetch funded project lists (public topic + EDF 2021 twin topics)
    raw_projects = []
    seen_ids = set()
    for tid in topic_ids:
        lst = fetch_projects(tid)
        if lst is None:
            return _mark_error(record, f"project list failed for topicId {tid}")
        for p in lst:
            bid = str(p.get("businessIdentifier") or "")
            if bid in seen_ids:
                continue
            seen_ids.add(bid)
            raw_projects.append((tid, p))

    if raw_projects:
        print(f"    {len(raw_projects)} project(s) found — fetching details…")
    detailed = []
    for i, (tid, p) in enumerate(raw_projects):
        program_id  = str(p.get("programId") or "")
        business_id = str(p.get("businessIdentifier") or "")
        details     = fetch_project_details(program_id, business_id)
        if details is None:
            return _mark_error(record, f"project document failed for {business_id}")
        abbr = str(details.pop("_topic_abbreviation", "") or "")
        if tid in expected and abbr.upper() != expected[tid]:
            return _mark_error(record, f"twin topic {tid}: document of {business_id} names "
                                       f"{abbr!r}, table says {expected[tid]!r}")
        project = {
            "title":       p.get("title") or "",
            "acronym":     p.get("acronym") or "",
            "project_id":  business_id,
            "url":         f"https://ec.europa.eu/info/funding-tenders/opportunities/portal/screen/opportunities/projects-details/{program_id}/{business_id}",
            **details,
        }
        detailed.append(project)
        if i < len(raw_projects) - 1:
            time.sleep(DELAY_PROJECT)

    record["projects"]             = detailed
    record["_projects_fetched_at"] = datetime.now(timezone.utc).isoformat()
    record.pop("_projects_error", None)
    if twin_ids:
        record["ccm2Id_projects"] = twin_ids
    else:
        record.pop("ccm2Id_projects", None)
    return record


# ══════════════════════════════════════════════════════════════════════════════
# Load / save
# ══════════════════════════════════════════════════════════════════════════════

def load_existing(path: str = None) -> dict:
    path = path or OUTPUT_PATH
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        calls = data.get("calls") or {}
        print(f"  Loaded {len(calls)} existing calls from {path}")
        return calls
    except (json.JSONDecodeError, OSError) as e:
        print(f"  [warn] Could not read existing file: {e}", file=sys.stderr)
        return {}


def save(calls: dict, path: str = None, report: dict | None = None) -> None:
    path = path or OUTPUT_PATH
    output = {
        "_generated_at": datetime.now(timezone.utc).isoformat(),
        "_total_calls":  len(calls),
        "calls":         calls,
    }
    if report is not None:
        output["_fetch_report"] = report
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)   # no half-written file if the run is interrupted
    print(f"\n  Saved {len(calls)} calls → {path}")


def needs_detail(record: dict) -> bool:
    """--update: which calls to re-check."""
    status   = (record.get("status") or "").lower()
    projects = record.get("projects")
    if record.get("_projects_error"):
        return True   # last fetch failed
    if projects is None:
        return True   # never fetched
    if isinstance(projects, list) and len(projects) == 0:
        return True   # no projects yet, whatever the status (2021 calls have status "")
    # Open/forthcoming: re-check metadata (status may have changed)
    if "open" in status or "forthcoming" in status:
        return True
    # A numeric status code (e.g. 31094502) cannot be read safely here: re-check it
    if status.isdigit():
        return True
    return False


def merge_phase1(fresh: dict, existing: dict) -> dict:
    """
    Full mode: fresh metadata from the search, project data from the existing file.
    A ccm2Id already known is never replaced by an empty one.
    """
    calls = {}
    for identifier, record in fresh.items():
        if identifier in existing:
            old = existing[identifier]
            record["projects"]             = old.get("projects")
            record["_projects_fetched_at"] = old.get("_projects_fetched_at")
            for key in ("ccm2Id", "description", "budget_overview"):
                if not record.get(key) and old.get(key):
                    record[key] = old[key]   # never replace a known value with an empty one
            for key in ("ccm2Id_projects", "_projects_error"):
                if key in old:
                    record[key] = old[key]
        calls[identifier] = record

    # Keep any existing calls not returned by fresh fetch (shouldn't happen, but safe)
    for identifier, record in existing.items():
        if identifier not in calls:
            calls[identifier] = record
    return calls


def build_report(mode: str, calls: dict, before: dict, phase1_errors: list,
                 twins: dict, processed: list) -> dict:
    """Summary stored in the output (_fetch_report) and printed at the end."""
    errors = {k: c["_projects_error"] for k, c in calls.items()
              if c.get("_projects_error") and c["_projects_error"] != NO_CCM2ID}
    no_ccm2 = sorted(k for k, c in calls.items() if c.get("_projects_error") == NO_CCM2ID)
    lost = {}
    for k, old_ids in before.items():
        new_ids = {p.get("project_id") for p in (calls.get(k, {}).get("projects") or [])}
        gone = sorted(i for i in old_ids - new_ids if i)
        if gone:
            lost[k] = gone
    per_year: dict = {}
    for k, c in calls.items():
        year = k.split("-")[1] if k.count("-") >= 2 else "?"
        per_year[year] = per_year.get(year, 0) + len(c.get("projects") or [])
    return {
        "mode":                   mode,
        "calls_processed":        len(processed),
        "phase1_errors":          phase1_errors,
        "calls_with_errors":      errors,     # failed requests only: must be empty
        "calls_without_ccm2id":   no_ccm2,    # portal answered, no ccm2Id found (not a failure)
        "calls_that_lost_projects": lost,
        "twin_topics_without_public_call": sorted(k for k in twins if k not in calls),
        "projects_per_year":      dict(sorted(per_year.items())),
        "total_projects":         sum(per_year.values()),
    }


# ══════════════════════════════════════════════════════════════════════════════
# Main
# ══════════════════════════════════════════════════════════════════════════════

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--update", action="store_true",
                        help="Incremental mode: re-check calls with no projects, failed calls and open/forthcoming calls")
    parser.add_argument("--reenrich", action="store_true",
                        help="Re-fetch project details for all calls that already have projects (use after script changes)")
    parser.add_argument("--limit", type=int, default=0, metavar="N",
                        help="Stop after processing N calls (0 = no limit, default 0)")
    parser.add_argument("--output", metavar="FILE", default=None,
                        help="Write to FILE (must not exist) instead of rawdata/edf_calls.json; "
                             "rawdata/edf_calls.json is only read")
    args = parser.parse_args(argv)

    out_path = os.path.abspath(args.output) if args.output else OUTPUT_PATH
    if args.output and out_path != os.path.abspath(OUTPUT_PATH) and os.path.exists(out_path):
        print(f"--output: {out_path} already exists; choose a new file name", file=sys.stderr)
        sys.exit(2)
    twins = load_twin_table()

    mode = "reenrich" if args.reenrich else ("update" if args.update else "full")
    print("=" * 60)
    print("EDF Bulk Fetch")
    print(f"Mode : {mode}")
    print(f"Out  : {out_path}")
    if args.limit:
        print(f"Limit: {args.limit} calls")
    print("=" * 60)

    # ── Phase 1: get identifier list ──────────────────────────────────────────
    phase1_errors: list = []
    if args.reenrich or args.update:
        print(f"\n[Phase 1] Loading existing data ({mode} mode — skipping bulk fetch)…")
        calls = load_existing(OUTPUT_PATH)
        if not calls:
            print("  No existing data found. Run without --update/--reenrich first.")
            sys.exit(1)
    else:
        print("\n[Phase 1] Fetching all EDF topic identifiers…")
        fresh    = fetch_all_topics(phase1_errors)
        existing = load_existing(OUTPUT_PATH)
        calls    = merge_phase1(fresh, existing)

    before = {k: {p.get("project_id") for p in (c.get("projects") or [])} for k, c in calls.items()}

    # ── Phase 2: per-call detail fetch ────────────────────────────────────────
    if args.reenrich:
        to_fetch = [r for r in calls.values() if isinstance(r.get("projects"), list) and len(r["projects"]) > 0]
        print(f"\n[Phase 2] Reenrich mode: re-fetching project details for {len(to_fetch)} calls with existing projects…")
    elif args.update:
        to_fetch = [r for r in calls.values() if needs_detail(r)]
        print(f"\n[Phase 2] Update mode: {len(to_fetch)} calls need re-checking…")
    else:
        to_fetch = list(calls.values())
        print(f"\n[Phase 2] Fetching details for all {len(to_fetch)} calls…")

    if args.limit:
        to_fetch = to_fetch[: args.limit]
        print(f"  (limited to {args.limit})")

    for i, record in enumerate(to_fetch):
        identifier = record["identifier"]
        status     = record.get("status") or "unknown"
        n_projects = len(record["projects"]) if isinstance(record.get("projects"), list) else "?"
        print(f"\n  [{i+1}/{len(to_fetch)}] {identifier}  [{status}]  projects={n_projects}")

        fetch_call_detail(record, twins)

        n_after = len(record["projects"]) if isinstance(record.get("projects"), list) else 0
        print(f"    → {n_after} project(s) stored")

        if i < len(to_fetch) - 1:
            time.sleep(DELAY_CALL)

    # ── Save ──────────────────────────────────────────────────────────────────
    report = build_report(mode, calls, before, phase1_errors, twins, to_fetch)
    # The report goes into a separate extract only: rawdata/edf_calls.json keeps its
    # old top-level keys, so a stale report can never be carried on by merges.
    keep_report = os.path.abspath(out_path) != os.path.abspath(OUTPUT_PATH)
    save(calls, out_path, report if keep_report else None)
    print(f"\n  Phase 1 errors      : {len(report['phase1_errors'])}")
    print(f"  Calls with errors   : {len(report['calls_with_errors'])}")
    print(f"  Calls without ccm2Id: {len(report['calls_without_ccm2id'])}")
    print(f"  Calls that lost projects: {len(report['calls_that_lost_projects'])}")
    print(f"  Projects per year   : {report['projects_per_year']}")
    print("\nDone.")


if __name__ == "__main__":
    main()
