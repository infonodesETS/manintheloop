# Schema v3.0 — database.json

## Overview

`database.json` is a graph-based database integrating iShares ETF holdings (Mining, Tech, Comm Services) with EDF beneficiary data. It follows the same graph structure as the `refactoring/` v2.0 schema, extended with a `person` entity type and an `ishares` source block.

**Structure check (F5.7, 2026-12-06).** `scripts/validate.py` (check 13) accepts only the keys listed in its tables `TOP_KEYS`, `ENTITY_KEYS`, `SOURCE_BLOCKS` and `REL_KEYS`, with their types: an unknown key, a missing required key or a wrong type is an error. A new field enters the database together with a line in those tables and in this file. Entries of `history` and `validation` only need to be objects with a date (`date` or `datestamp`).

---

## Top-level structure

```json
{
  "_schema": "3.0",
  "_updated": "YYYY-MM-DD",
  "entities": [...],
  "relationships": [...]
}
```

| Field | Type | Description |
|-------|------|-------------|
| `_schema` | string | Schema version |
| `_updated` | string (YYYY-MM-DD) | Date of last update |
| `entities` | array | All nodes (companies + investors + persons) |
| `relationships` | array | All edges (investments, board memberships, etc.) |

---

## Entity

```json
{
  "id": "IN-0001",
  "type": "company",
  "roles": ["manufacturer"],
  "name": "Apple",
  "sector": null,
  "wikidata_id": null,
  "sources": {
    "ishares": [...],
    "crunchbase": null,
    "infonodes": null,
    "wikidata": null
  },
  "history": [...],
  "validation": [],
  "tags": []
}
```

### Required fields

All ten keys of an entity: `id`, `type`, `roles`, `name`, `sector`, `wikidata_id`, `sources`, `history`, `validation`, `tags`. `sector` and `wikidata_id` can be `null`, the others cannot. A missing key, an unknown key or a wrong type is an error of `validate.py` (check 13).

### ID prefixes

| Prefix | Entity class |
|--------|-------------|
| `IN-NNNN` | Companies (manufacturers, tracked entities) |
| `IV-NNNN` | Investor entities (funds, agencies, banks) |
| `PER-NNNN` | Persons (board members, executives) |

IDs are zero-padded to 4 digits and assigned in alphabetical order by name within each class.

### Entity types

| `type` | Description |
|--------|-------------|
| `company` | Manufacturer, startup, tech company, mining company |
| `fund` | VC, PE, family office, CVC, accelerator |
| `government_agency` | EDF, EIB, DARPA, NATO, national agencies |
| `bank` | Commercial/investment banks |
| `institution` | University, think tank, foundation |
| `person` | Individual (board member, executive) |
| `investor` | Investor entity (393 in use at 2026-11-12; `IV-` class) |
| `public_fund` | Public fund (52 in use) |
| `edf_project` | EDF project (`EDF-NNNN`, 301 in use on 2026-12-11; see `UPDATE_PROTOCOL.md`) |

> The list above is the set accepted by `scripts/validate.py` (check 5). `investor`, `public_fund` and `edf_project` were in use but missing from this table until B1 (2026-11).

### Roles

| `role` | Description |
|--------|-------------|
| `manufacturer` | Entity tracked as a company/producer |
| `investor` | Entity that invests in others |
| `board_member` | Person serving on a board of directors |

An entity can have multiple roles.

> **Not to be confused with** the `role` field of an `edf_participation` relationship (`participant`, `coordinator`, …) and with the relationship type `role` and its `roles` object (see *Relationships* below).

---

## Sources

### `sources.ishares`

Array — one entry per ETF the entity appears in.

```json
"ishares": [
  {
    "extracted_at": "2026-04-01",
    "etf_name": "iShares MSCI Global Metals & Mining Producers ETF",
    "etf_ticker": "PICK",
    "gics_code": "151040",
    "stock_ticker": "BHP",
    "stock_sector": "Materials",
    "weight_pct": 12.25,
    "location": "Australia",
    "exchange": "Asx - All Markets",
    "currency": "USD",
    "source_file": "ishares_metals_mining_gics151040.csv"
  }
]
```

If a company appears in only one ETF, the array has one element. If it appears in multiple ETFs (e.g. a company in both GICS 45 and GICS 50), each appearance is a separate array element.

### `sources.crunchbase`

`null` at initial import. Populated by `scripts/import_crunchbase_csv.py`.

Script-managed — do not edit manually. Re-run the import script to refresh.

```json
{
  "extracted_at": "YYYY-MM-DD",
  "source_file": "crunchbase-export-YYYY-MM-DD.csv",
  "profile_url": "https://www.crunchbase.com/organization/...",
  "stage": "",
  "description": "Short description from Crunchbase",
  "description_full": "Full description (may be null)",
  "website": "https://...",
  "cb_rank": null,
  "headquarters": "City, State, Country",
  "headquarters_regions": "Region1, Region2",
  "operating_status": "Active",
  "founded_date": "YYYY-MM-DD",
  "company_type": "For Profit",
  "investment_stage": null,
  "investor_type": "",
  "primary_industry": "Industry name",
  "primary_industry_url": "https://www.crunchbase.com/...",
  "industry_groups": ["Group1", "Group2"],
  "industries": ["Industry1", "Industry2"],
  "founders": ["Name1", "Name2"],
  "num_funding_rounds": null,
  "funding_status": null,
  "last_funding_date": "YYYY-MM-DD",
  "last_funding_amount_usd": null,
  "last_funding_type": null,
  "total_equity_funding_usd": null,
  "total_funding_usd": null,
  "total_funding_native": {"amount": 0, "currency": "USD"},
  "top_investors": ["Investor1", "Investor2"],
  "num_investors": null,
  "revenue_range": null,
  "patents_granted": null,
  "domain": null,
  "acquired_by": null,
  "acquired_by_url": null,
  "board": []
}
```

| Field | Source | Notes |
|---|---|---|
| `extracted_at` | import script | Date of this import run |
| `source_file` | import script | Filename of the CB export used — provenance |
| `profile_url` | `Organization Name URL` | |
| `stage` | `Stage` | |
| `description` | `Description` | Short |
| `description_full` | `Full Description` | Long form |
| `website` | `Website` | |
| `cb_rank` | `CB Rank (Company)` | int |
| `headquarters` | `Headquarters Location` | City, State, Country |
| `headquarters_regions` | `Headquarters Regions` | |
| `operating_status` | `Operating Status` | |
| `founded_date` | `Founded Date` | YYYY-MM-DD |
| `company_type` | `Company Type` | |
| `investment_stage` | `Investment Stage` | |
| `investor_type` | `Investor Type` | |
| `primary_industry` | `Primary Industry` | |
| `primary_industry_url` | `Primary Industry URL` | |
| `industry_groups` | `Industry Groups` | list |
| `industries` | `Industries` | list |
| `founders` | `Founders` | list |
| `num_funding_rounds` | `Number of Funding Rounds` | int |
| `funding_status` | `Funding Status` | |
| `last_funding_date` | `Last Funding Date` | |
| `last_funding_amount_usd` | `Last Funding Amount (in USD)` | int |
| `last_funding_type` | `Last Funding Type` | |
| `total_equity_funding_usd` | `Total Equity Funding Amount (in USD)` | int |
| `total_funding_usd` | `Total Funding Amount (in USD)` | int |
| `total_funding_native` | `Total Funding Amount` + currency | `{amount, currency}` |
| `top_investors` | `Top 5 Investors` | list |
| `num_investors` | `Number of Investors` | int |
| `revenue_range` | — | Not in bulk export; preserved if set manually |
| `patents_granted` | — | Not in bulk export |
| `domain` | — | Not in bulk export |
| `acquired_by` | — | Not in bulk export |
| `acquired_by_url` | — | Not in bulk export |
| `board` | — | Not in bulk export; populated separately |

### `sources.sec`

Added in B1 (decisions S1, S4, S7 in `reference/S1…S7`). **Reference to the source only**: the data lives in the relationships and in `rawdata/sec-edgar/`, which is never modified. **Addresses never go in the DB** (S4); `validate.py` rejects `indirizzo` / `address` keys inside this block.

```json
"sec": {
  "release": "2026-10-17",
  "refs": [{"file": "detentori-oltre-5.csv", "row": 12}],
  "person_ids": ["P0551"],
  "ciks": ["0001234567"]
}
```

| Field | Notes |
|---|---|
| `release` | Release date of the SEC data set (`rawdata/sec-edgar/<release>/`) |
| `refs` | One entry per source row used to create or update the entity: file and row |
| `person_ids` | `PER-` entities only: the `P####` of Andrea's registry. If two `P####` turn out to be the same person, **both** are kept (S7) |
| `ciks` | `PER-` entities only, optional: the SEC CIK of the person, from the Forms 3, 4 and 5 (`cik` column of `persone.csv`, #33). A list of distinct 10-digit strings, because a person can have more than one. Absent when the release has none or more than one not yet checked by hand. `validate.py` rejects a CIK on two active cards: the same CIK means the same person, to be checked by hand before the second card is created (S7) |
| `entity_ids` | `IV-` entities created by the import only: the `E####` of the SEC release (`entita_id`). Used by `import_sec_ownership.py` to recognise its own cards on a re-run (never by name) |

> Field names confirmed by `scripts/import_sec_ownership.py` (B5, 2026-11-17, tried on a copy of the database). Not otherwise checked by `validate.py`, except `ciks` (2026-11-22).

### `sources.infonodes`

`null` at initial import. A block may hold only some of the keys: `import_classifications.py` and, since 2026-12-23, `patch_set_infonodes.py` (field `country`) create it with only the field they write when it was `null`.

```json
{
  "extracted_at": "YYYY-MM-DD",
  "sector": "Mining",
  "country": "Australia",
  "tax_id": null,
  "main_focus": null,
  "wikipedia_url": null,
  "website": null
}
```

`founded` (string, optional, 2026-12-25): the year or date the organisation gives as its own origin (criterion of Nelson: the declared origin, not the incorporation of today's legal entity), written only when Wikidata or Crunchbase give another one. Values: `YYYY`, `YYYY-MM`, `YYYY-MM-DD`, or `unclear` (looked at, no reliable year). Written by `scripts/patch_set_infonodes.py`, with the source in `source_ref`; checked by `validate.py` (check 13). The entity page and the map read it before Wikidata and Crunchbase; with `unclear` they show no year. `sources.wikidata.inception` stays as Wikidata gives it.

`headquarters` (string) is only in `IN-1249` (AMD): the headquarters set by hand on 2026-04-23 by `patch_hq_conflicts.py` after a conflict with Crunchbase, which then gave Cologne; checked against the 10-K on 2026-12-02 and kept.

**Manual classifications** (2026-12-20, issues #290, #291 and #292): two optional fields with the judgement of the editorial team, written by `scripts/import_classifications.py` from the sheets and checked by `validate.py` (check 13).

| Field | Values | Only on |
|---|---|---|
| `investor_category` | `investment_fund`, `venture_capital`, `bank`, `company`, `public_fund`, `government_agency` (definitions below); `public_body` is being phased out | `IV-` and `IN-` entities with role `investor` (not persons) |
| `defence_tech` | `yes`, `no`, `unclear` (looked at, without a yes or a no) | `IN-` entities of type `company` |

Values of `investor_category`: the six categories defined by Davide (info.nodes) in issue #292 on 2026-12-21 (`reference/PIANO-CLASSIFICAZIONI.md`, section 1 bis). "investor" is the parent category: an investor without the field is shown as "investor" only.

| Value | Definition | Examples |
|---|---|---|
| `investment_fund` | A private firm that pools and manages capital from investors and invests it in mostly established companies, listed or not (asset managers, private equity, hedge funds, holding vehicles). | BlackRock, The Vanguard |
| `venture_capital` | A firm or fund that invests in startups and early or growth-stage companies in exchange for equity, accepting high risk for high returns. | Founders Fund, Sequoia, General Catalyst |
| `bank` | A licensed financial institution that takes deposits, lends or provides investment banking services, and may also hold stakes in companies. | BNP Paribas, Goldman Sachs, Deutsche Bank |
| `company` | A business whose core activity is producing goods or services, which invests in other companies on the side, often for strategic reasons. | NVIDIA, Tencent, Palantir |
| `public_fund` | An investment vehicle owned or capitalised by a state or public body that invests public money, usually in exchange for equity or returns (sovereign wealth funds, state investment funds). | Abu Dhabi Investment Authority, European Investment Bank |
| `government_agency` | A public body that finances companies or projects through grants, contracts or programmes as part of its policy mandate, not mainly to earn a return. | US Department of Defense, US Department of Energy, EISMEA |
| `public_body` | Being phased out (2026-12-22): "public body" (ministries, authorities, public universities and similar), used from 2026-12-20 to 2026-12-22. Still accepted, and shown on the site, until its entities are reclassified as `public_fund` or `government_agency`; `validate.py` prints one warning with their number. Not to be used for new judgements. | |

The `investor_category` value `public_fund` is not the entity `type` `public_fund`, which comes from Crunchbase and does not change.

- **Field absent: never assessed.** For an investor it means the generic "investor": no value is written. `null` means that a judgement was removed (its old value is in `history[]`). Neither is a "no".
- `investor_category` does not change `type`, and `defence_tech` does not change `sector`. `defence_tech` is our working definition, not an official classification.
- Who judged, the row of the sheet (`source_ref`) and the link to the evidence (`evidence_url`, when the sheet has a URL) are in the `history[]` and `validation[]` entries of the field. For a public fund, a government agency or a public body decided by the editorial team (rule of issue #292) and absent from the sheet, `source_ref` is the row of `enti-pubblici.csv` in the same folder.
- Retired entities: the import writes only on active ones, but the loser of a later merge keeps the fields it had. `validate.py` applies the same rules to them and does not report them.

### `sources.edf`

Companies and other organisations that took part in a European Defence Fund (EDF) project, built by `scripts/build_edf_entities.py` from `edf_calls.json` (EU Funding & Tenders portal). `null` for entities with no EDF participation. Keys and types as checked by `validate.py` (check 13, 2026-12-06):

| Field | Type | Notes |
|---|---|---|
| `pic` | string | Participant Identification Code of the portal, 9 digits |
| `eu_url` | string | page of the organisation on the portal |
| `activity_type`, `type_code` | string | type of organisation as written by the portal (for example `Private for profit organisation`, `PRC`) |
| `sme` | boolean | small or medium-sized enterprise, as declared on the portal |
| `country`, `country_code` | string | country name and two-letter code given by the portal |
| `city` | string or `null` | |
| `web_link` | string or `null` | website given by the portal |
| `total_eu_contribution` | number | sum of the EU contribution over its participations, euro, two decimals |
| `project_count`, `call_count`, `coordinator_count` | number | distinct projects, distinct calls, projects it coordinates |
| `extracted_at` | string | `YYYY-MM-DD` |
| `source_file` | string | `edf_calls.json` |

### `sources.edf_project`

Only on `EDF-NNNN` entities (type `edf_project`), written by `scripts/import_edf_projects.py`; `objective` added by `scripts/patch_edf_objectives.py` when the portal has one.

| Field | Type | Notes |
|---|---|---|
| `project_id` | string | project number on the portal |
| `acronym`, `call_id`, `call_title`, `status`, `type_of_action` | string | as written by the portal |
| `start_date`, `end_date` | string | `YYYY-MM-DD` |
| `overall_budget`, `eu_contribution` | number or `null` | euro, a float like the `eu_contribution` of `edf_participation` relationships; `null` when the portal gives no amount (`EDF-0051` RESILIENCE, empty in the raw file too). Until PR #200 (point 6) the raw strings (for example `"99999977"`): the cards made before were converted by `scripts/patch_edf_amounts.py`, with one `history[]` entry per field |
| `url` | string | project page on the portal |
| `objective` | string, optional | project summary from the portal |

### `sources.wikidata`

`null` at initial import. Script-managed cache (`scripts/enrich_wikidata.py`) — never edit manually.

| Field | Type | Notes |
|---|---|---|
| `label`, `description` | string or `null` | English label and description of the item |
| `aliases` | list | English aliases |
| `instance_of` | list | labels of P31; `[]` when the item has no P31 (`null` on 5 entities until 2026-12-11, corrected by PR #251, PR #200 point 8). `validate.py` check 13 accepts only a list (2026-12-12) |
| `country` | string or `null` | label of P17 |
| `headquarters` | string or `null` | label of P159 |
| `inception` | string or `null` | P571: `YYYY`, `YYYY-MM` or `YYYY-MM-DD`, by the precision of the Wikidata value: 9 or less (year, decade, century) → `YYYY`, 10 (month) → `YYYY-MM`, 11 or more (day) → `YYYY-MM-DD`. Wikidata often stores a year-only date as `+YYYY-01-01`: the `-01-01` is padding, not a day. Until 2026-12-22 the script ignored the precision and wrote such dates as `YYYY-01-01` (241 blocks on 2026-12-22, 236 on active cards). On 2026-12-22 `scripts/patch_wikidata_inception_precision.py` rewrote only `inception` on those 236 by the precision read on Wikidata: 199 became `YYYY`, 19 are true 1 January dates (precision 11) and stay `YYYY-01-01`, 18 were left as they are (several P571 values, or another year on Wikidata; list in `ROADMAP.md`, *Residui del 2026-12-13*, point 2). The 5 retired cards keep `YYYY-01-01`. The site shows only the year (`slice(0,4)`), and only if `sources.infonodes.founded` is absent (see `sources.infonodes`); the map reads Crunchbase before Wikidata |
| `employees` | number or `null` | P1128 |
| `isin` | string or `null` | P946 |
| `official_website` | string or `null` | P856 |
| `wikipedia_url` | string or `null` | English Wikipedia article |
| `retrieved_at` | string | `YYYY-MM-DD` |

---

## History

Append-only log of changes. Every data modification appends one entry.

```json
{
  "date": "2026-04-01",
  "source": "ishares",
  "author": "build_database.py",
  "field": "*",
  "old": null,
  "new": null,
  "description": "Initial import from iShares ETF CSV"
}
```

| Field | Description |
|-------|-------------|
| `date` | YYYY-MM-DD |
| `source` | `"ishares"`, `"crunchbase"`, `"infonodes"`, `"manual"`, `"migration"` (more values exist in practice) |
| `action` | Optional. `"entity_retired"` marks a retired entity: **the site and `build_chat_index.py` hide any entity with a history entry whose `action` is `entity_retired`** (`app.js`, `networks.html`, `key-figures.html`) |
| `author` | Script name or user handle |
| `field` | Field name changed (`"*"` for full record creation/import) |
| `old` | Previous value (null on creation) |
| `new` | New value (null on creation) |
| `description` | Human-readable description |

---

## Validation

```json
{
  "status": "needs_review",
  "description": "roles inferred from iShares ETF only — confirm manufacturer/investor status",
  "author": "build_database.py",
  "datestamp": "2026-04-01"
}
```

| `status` | Meaning |
|----------|---------|
| `needs_review` | Requires manual verification |
| `flagged` | Known issue, correction pending |
| `merged_duplicate` | Entity merged from duplicate rows (legacy; use `merged_from`) |
| `confirmed` | Data point manually verified |

The authoritative list of statuses with their meaning and when to use them is in `reference/UPDATE_PROTOCOL.md` (*Updating an existing entity field*). Statuses found in the database at 2026-11-12 (count of entries): `needs_review` 3331, `wikidata_enriched` 3283, `website_enriched` 1202, `crunchbase_enriched` 960, `reconciliation_documented` 731, `field_conflict` 188, `cb_hq_mismatch_subsidiary` 42, `duplicate_wikidata_id` 40, `qid_nulled_subsidiary` 35, `confirmed` 27, `accepted_duplicate` 22, `field_conflict_resolved` 22, `compatible_sources` 19, `cb_wrong_entity` 18, `expected_iv_in_duplicate` 16, `wikidata_false_positive` 9, `qid_nulled_duplicate` 8, `qid_nulled_sibling_subsidiary` 8, `retired` 5, `wikidata_country_corrected` 4, `resolved` 4, `merged_duplicate` 4, `confirmed_no_entry` 2, `qid_removed` 1, `merged_from` 1, `wikidata_stale` 1, `uncertain_match` 1, `country_confirmed` 1. Documented but never used so far: `share_class_variant` (S3 will use it). `confirmed_no_entry` (card searched on Wikidata, no element found; `wikidata_id` stays `null`; not on `edf_project` cards, which never get a QID) is written since 2026-12-12 by `scripts/add_validation.py --status confirmed_no_entry` with `--evidence` and `--weak-point`, with the same keys, in the same order, as the two entries of 2026-03-17 (`IN-1353`, `IN-1356`; those have no `Decisive evidence` / `Weak point` in their text): `{"status": "confirmed_no_entry", "description": "… Decisive evidence: …. Weak point: ….", "author": "…", "datestamp": "YYYY-MM-DD"}`. Statuses without a definition in `UPDATE_PROTOCOL.md` are listed here for completeness only.

**Retired entities.** A retired entity keeps all its content. It has (a) a `history[]` entry with `action: "entity_retired"` (read by the site) and (b) a `validation[]` entry with `status: "retired"` and a pointer to the winner (`canonical` or `merged_into`; `null` if there is none). Never delete the entity.

---

## Relationships

> **Correction (B1, 2026-11-12).** Until now this section described `id`, `sources`, `added_at`, `author` and `details` on every relationship. The 3,490 relationships in the database do not have those fields (no `id`, no `sources`, no `added_at`, no `author`). This section now describes what the data really has, plus the new types.

### Fields in use today (types `investment`, `board_membership`, `edf_participation`)

```json
{ "source": "IV-0336", "target": "IN-0001", "type": "investment",
  "source_ref": "crunchbase_top_investors", "created_at": "2026-04-22" }

{ "source": "IN-0468", "target": "EDF-0001", "type": "edf_participation",
  "role": "coordinator", "eu_contribution": 22975375.01, "created_at": "2026-04-23" }
```

| Field | Present in | Notes |
|---|---|---|
| `source`, `target`, `type` | all | identify the relationship; key `(source, target, type)` is unique (check 2) |
| `created_at` | all | `YYYY-MM-DD`. This is the date field of relationships (there is no `added_at`) |
| `source_ref` | `investment` | provenance: a label (`crunchbase_top_investors` 1,039, `legacy_db_migration` 89 on 2026-12-06; 1,083 and 94 when this table was written) or, for a relationship added from a primary source with `scripts/add_investment.py` (rule of Nelson, 2026-12-05), the **URL** of that source (`http://` or `https://`). A URL value means the relationship does not come from a Crunchbase import: `patch_remove_relationships.py --source-ref crunchbase_top_investors` does not touch it |
| `as_of` | `investment` added by `add_investment.py` | optional, `YYYY-MM-DD`: date of the primary source in `source_ref` (not the date of the investment) |
| `details` | 94 `investment` | free object, only `lead` is used |
| `role` | `edf_participation` | `participant`, `thirdParty`, `coordinator`, `associatedPartner` |
| `eu_contribution` | `edf_participation` | number |
| `history` | 49 `investment` (2026-12-06) | `[{date, author, description}]` (poorer than the form below; tolerated on old relationships). Written by `merge_entities.py` (redirects) and by `add_investment.py` (one entry; the reason is in the `history[]` and `validation[]` of the target card) |

These relationships have **no `id`**. Do not assume `REL-NNNN` exists for them.

### Relationship types

| `type` | source → target | Description |
|--------|-----------------|-------------|
| `investment` | IV-* (or IN-* with role `investor`) → IN-* | Investor holds stake in company (Crunchbase / legacy / a primary source in `source_ref`, see *Adding an investment relationship* in `reference/UPDATE_PROTOCOL.md`) |
| `board_membership` | PER-* → IN-* | Person on board of company (kept for compatibility; not used in the data yet) |
| `edf_participation` | IN-* → EDF-* | Company participated in EDF project |
| `ownership` | IV-* / IN-* / PER-* → IN-* | **New (S2).** Stake of ≥5% of capital or of votes (threshold S4) |
| `role` | PER-* → IN-* | **New (S2, S7, revised 2026-11-17).** One relationship per (person, company); the person's roles in it live in `roles`. First data: the 57 persons of Release 1 |
| `parte_di` | IV-*/IN-* → IV-*/IN-* | **New (S6).** Group link: the source (child) is part of the target (its legal parent). Added only after a person has checked it against a primary source; always with `source_ref`. Model fixed 2026-11-16, see below |

### New types: `ownership`, `role`, `parte_di`

These carry their **own `id`** (`REL-NNNN`, four digits or more, unique) and are checked by `validate.py` check 11. Older relationships are not changed and get no `id`.

```json
{
  "id": "REL-3491", "type": "ownership",
  "source": "IV-0077", "target": "IN-0034",
  "classe": "Class A", "holder_type": "fund",
  "pct": 7.0, "pct_voti": null, "shares": null,
  "filing_date": "2025-10-17", "as_of": "2025-10-17", "as_of_origine": "deposito",
  "release": "2026-10-17", "current": true,
  "source_ref": "2026-10-17/detentori-oltre-5.csv#12",
  "created_at": "2026-11-20",
  "history": []
}
```

**Common fields** (all three types): `id`, `type`, `source`, `target`, `source_ref` (non-empty), `created_at`, `current` (boolean; optional, but required for `parte_di`), optional `history`.

**`ownership`** (S3, S4, S5):

| Field | Rule |
|---|---|
| `classe` | required, non-empty string, as written in the filing (S3 R2). Part of the key |
| `holder_type` | `fund`, `company` or `person` (S2; to be confirmed at the first import) |
| `pct`, `pct_voti`, `shares` | number or `null`; `pct` and `pct_voti` between 0 and 100; at least one of the three is not `null`. `pct` is the share of the class in `classe` ("Percent of class", Item 403 of Regulation S-K), **not of the total capital**; `pct_voti` is the total voting share, over all classes. An empty percentage in the SEC file means "below 1%", **not zero** (S4) |
| `filing_date`, `as_of`, `release` | `YYYY-MM-DD` or `null` |
| `as_of_origine` | `proxy`, `testo` or `deposito`; required when `as_of` is set (S5) |
| `current` | `true` while the row is in the latest imported release; `false` when it disappears (never delete, S5) |
| `riga_documento` | optional string, from the release (`riga_documento` column, #80): set only when the same row of the source document produced more than one row, because it has more than one holder (Charles Liang and Sara Liu in SMCI) or more than one class (Alexander Karp in Palantir). **Group** (since 2026-12-12, D3 and D4 of Antonioli's review, point (a) of the review of #114): the rows with `current: true` and the same `riga_documento`. `release` is **not** part of the group: the import updates `release` and `source_ref` only on the rows whose values changed (S5, rules 2 and 4), so when one class of a group changes in a later release the rows of one group carry two releases; a current row always has the `riga_documento` of the latest imported release (it is a value like the others). A row that leaves (`current: false`, S5 rule 3) keeps the field, as the record of where it came from, and is grouped only with the rows that left in the same release (the `release` of its `history[]` entry `current` → `false`), never with the current rows. **To sum** (current rows): rows of the same group and the same `classe` are the same quantity, counted once; `pct_voti` is the total voting share of the holder over all classes, counted once per group. **Whoever reads `database.json` sums only the rows with `current: true`**: a row with `current: false` is a past value, and grouping it by `riga_documento` alone mixes rows of different holders, because the numbers change between releases. `validate.py` checks that inside a group `target`, `pct` and `shares` match per class and `pct_voti` matches for the whole group, and that no current row is alone in its group; the site (`ownGroupKey()` in `docs/web/app.js`) uses the same groups for «(all classes)» and «joint position». Groups are counted only on the rows that become relationships (above the 5% threshold, S4); when a re-import leaves a group with a single such row, `import_sec_ownership.py` removes the field instead of writing `null`, and the old value stays in the relationship's `history` (PR #199, applied with the release 2026-11-21 on 2026-12-12) |
| `note` | optional, non-empty string (#157, decision of Nelson, 2026-12-12). A note of the source document that **changes the meaning of the number**, copied in English as written, never summarised (`import_sec_ownership.py` removes only the whitespace at both ends, non-breaking spaces included; the rest of the text, line breaks and typographic quotes included, stays as it is): shares held in the name of another subject (Intel: "Shareholding is in the name of the United States Department of Commerce"); a quantity that includes shares not yet owned (escrow, warrants, options; Intel: the 8.4% "assumes full release of 149,438,785 shares held in escrow ..."); a percentage computed on a different base. Other footnotes do not enter. The source is the row in `source_ref`. From the column `nota` of `detentori-oltre-5.csv` (from Release 2; earlier releases do not have it). Absent when there is no note: never `null` or `""` (`validate.py` checks 11 and 13). Only on `ownership`. On re-import it is a value like the others (S5): a note that appears, changes or is removed gets a `history[]` entry with the old value, and a removed note removes the field; a release without the column leaves the field as it is. On 2026-12-12 no relationship has it |

Unique key: `(source, target, type, classe)`.

**`role`** (S7, revised by Nelson on 2026-11-17): **one relationship per (person, company)**, however many roles the person has there; a person with a relationship to a company always has this connection, also when they are not a shareholder. Unique key: `(source, target, type)`. The roles are inside `roles`, an object `{role_code: details}` with **only the roles that are present** (absent means false; a table with `true`/`false` for every code is produced when exporting, not stored). Nothing in the source rows is dropped.

```json
{ "id": "REL-0601", "type": "role", "source": "PER-0001", "target": "IN-0034",
  "current": true, "as_of": "2026-03-31", "as_of_origine": "proxy", "release": "2026-10-17",
  "roles": {
    "ceo":      { "role_text": "Chief Executive Officer and Co-Founder", "fonte": "DEF 14A",
                  "role_text_alt": ["Chief Executive Officer and Co-Founder; Director"] },
    "founder":  { "role_text": "Chief Executive Officer and Co-Founder", "fonte": "DEF 14A" },
    "director": { "role_text": "Chief Executive Officer and Co-Founder; Director",
                  "since_year": 2011, "since_month": 12, "independent": false }
  },
  "source_ref": ["2026-10-17/dirigenti.csv#94", "2026-10-17/consiglieri.csv#145"],
  "created_at": "2026-11-17", "history": [] }
```

| Field | Rule |
|---|---|
| `roles` | required, non-empty object; each key is a `role_code` of the vocabulary below |
| `roles.<code>.role_text` | required, the original wording of the source row, unchanged; `role_text_alt`: the other wordings when the same role comes from several rows |
| `since_year`, `since_month` | integers (the source gives a year or a year and month, never a day: no invented date); month needs year; only on `director` today (`nel_consiglio_dal`) |
| `independent` | `true`/`false`, board members only (`indipendente`) |
| `fonte` | `DEF 14A` or `10-K`, for officers (`dirigenti.csv`) |
| `committees` | on `committee_member`: list of `{name, chair, meetings, year}`; a committee chair is `chair: true`, not a separate code |
| `implied_by` | on a `director` that the source row does not name but the file lists as board member (`consiglieri.csv`) |
| `as_of`, `as_of_origine`, `release`, `current` | as in `ownership` (S5); `as_of` is the `quote_al` of the company's proxy |
| `source_ref` | a non-empty string **or a non-empty list of strings** (one per source row) |
| **never imported** | age (`eta`): minimisation, as for addresses; `validate.py` rejects `eta`/`age` |

**Vocabulary of `role_code`** (provisional: built from the 95 role rows of Release 1, to be reviewed with Release 2; the original wording always stays in `role_text`): `director`, `chair`, `executive_chair`, `lead_independent_director`, `ceo`, `co_ceo`, `president`, `cto`, `founder`, `secretary`, `senior_advisor`, `committee_member`, `other` (anything that cannot be classified, for example a role in another company; listed in the report, never dropped). The mapping from wording to codes is `work/b5-release1/proposta-ruoli.csv`, reviewed by hand. `role_code` is not a field of the relationship any more; `roles` on the *entity* is unrelated (see *Roles* above).

**`parte_di`** (S6, model fixed by Nelson on 2026-11-16): group link between two cards already in the database. `source` is the company that is part of the group (the child); `target` is its **legal parent as named by the primary source**, which is not necessarily the card that holds the group's Wikidata QID. Both cards must exist and not be retired. Unique key: `(source, target, type)`. Example: `IN-1290` HII Mission Technologies → `IN-1375` Huntington Ingalls.

| Field | Rule |
|---|---|
| `forma` | required: `controllata` (the source says controlled or owned company), `divisione` (the source says division or business unit), `non_chiaro` (the source does not say) |
| `current` | required boolean: `true` while the link holds, `false` when it has ended (the link is never deleted) |
| `as_of` | `YYYY-MM-DD`, date of the latest **primary** source that shows the link. Required (not `null`) when `current` is `true`, so that "current" always says as of when |
| `fino_al` | `YYYY-MM-DD` or `null`: end date of the link; only with `current: false` |
| `diretta` | required key: `true` the target is the immediate parent; `false` a company in between exists and has no card; `null` not established. Neither a GLEIF "direct parent" (an accounting-consolidation relation) nor an SEC Exhibit 21 (it lists direct and indirect subsidiaries) is enough for `true` |
| `source_ref` | primary source (URL or reference to a document), not an aggregator |

Rules: **no percentages** here (they stay in `ownership`); **no cycles** among the links with `current: true` (`validate.py`, and `merge_entities.py` already in its dry-run); no endpoint may be a retired card; a link is added **only by a person's decision after a primary source has been reopened**, with `scripts/add_parte_di.py`, never derived automatically (for example not from the `qid_removed` entries, which hold no parent ID). A link that has ended stays with `current: false` and `fino_al`; closing an existing link is not scripted yet and is a separate case. The site does not read this type yet (it shows every relation that is not `edf_participation` as an investment): first data waits for that decision.

**`history[]` of the new types** (S5, append-only): each entry has `date`, `release`, `source_ref`, `field`, `old`, `new`. Old values are never lost.

## Person entity

```json
{
  "id": "PER-0001",
  "type": "person",
  "roles": ["board_member"],
  "name": "Nome Cognome",
  "sector": null,
  "wikidata_id": null,
  "sources": {
    "crunchbase": null,
    "infonodes": null,
    "wikidata": null
  },
  "history": [...],
  "validation": [],
  "tags": []
}
```

Note: `sources.ishares` is not applicable to `person` entities. IDs are `PER-NNNN`, four digits or more (S1): the permanent ID is assigned once; the `P####` of the SEC release is kept only as a source reference in `sources.sec.person_ids`.

---

## Date format

All date fields use **ISO 8601**: `YYYY-MM-DD`.

## Null conventions

- Empty string `""` → `null` for optional fields
- `0` is a valid integer
- `null` means unknown/not available
- `[]` is a valid empty array (never `null` for arrays)

## Spostato da `STATUS.md` (2026-11-29, F6.3): sintesi delle decisioni di B1 (S1-S7) e memo di schema

> Testo spostato senza modifiche dalla versione di `STATUS.md` precedente a F6.3 (la versione resta nella storia di git). Le date e le misure sono quelle di allora.

- **B1 — decisioni di schema (G7): S1-S7 prese il 2026-11-10/11; diff di schema e `validate.py` applicato il 2026-11-12 (vedi il log del 2026-11-12).** Una riga per decisione; le regole complete stanno nei file indicati e **vanno rispettate**:
  - **S1** persone: `PER-NNNN` permanente, `P####` della release SEC come riferimento di fonte in `sources.sec` (Andrea, 2026-11-10). Il CIK delle persone non esiste nei proxy/10-K (issue #33); la release 2026-11-21 lo aggiunge in `persone.csv` (colonna `cik`, dai Form 3, 4 e 5): come usarlo nello schema è da decidere.
  - **S2** tipi di relazione: opzione (a), `ownership` (quote) + `role` (ruoli). Esito riferito da Nelson come «sì»; chi ha risposto e quando non è registrato.
  - **S3** doppie classi: opzione (c), nessun merge in B1, `classe` nella relazione, tabella ticker+classe → entità, scheda ritirata `entity_retired` se un giorno si unisce → [`reference/S3-CLASSI-AZIONI.md`](reference/S3-CLASSI-AZIONI.md).
  - **S4** dove vivono i dati: opzione (c), entità e relazioni nel DB, **indirizzi delle persone fuori dal DB**, **soglia «capitale o voti ≥5%», 5,0 incluso (546 righe su 571, 25 scartate con motivo)**, riconciliazione riga per riga, front-end adattato nella stessa PR → [`reference/S4-DATI-SEC.md`](reference/S4-DATI-SEC.md).
  - **S5** storicità: opzione (c), valori correnti + cambi in `history[]` della relazione, `as_of` con `as_of_origine`, righe scomparse `current: false` mai cancellate, report dei cambi prima di ogni re-import → [`reference/S5-STORICITA.md`](reference/S5-STORICITA.md).
  - **S6** gestori: opzione (c), un nodo per ogni depositante, legame di gruppo solo dopo verifica di una persona, abbinamenti con tabella rivista a mano, **State Street resta `IN-1468`**; FMR LLC non è Fidelity International `IV-0214` → [`reference/S6-GESTORI.md`](reference/S6-GESTORI.md).
  - **S7** ruoli e persone (ruoli rivisti il 2026-11-17): una relazione `role` per (persona, scheda) con `roles` dentro (solo i ruoli presenti, `role_text` originale, nessuna riga scartata), già per le 57 persone di Release 1; persone con registro di Andrea e controllo a mano dei casi nei controlli manuali (4 in Release 1: Durban `P0551`, L. Murdoch `P1197`, Blitzer `P1464`, Gundermann `P1690`) → [`reference/S7-RUOLI-E-PERSONE.md`](reference/S7-RUOLI-E-PERSONE.md).

Memo delle scelte di schema di B1 (oltre a S1-S7; testo completo in `reference/SCHEMA.md` e nel log del 2026-11-12): relazioni reali **senza `id`**; `id` proprio (`REL-NNNN`, 4 cifre o più) solo per le nuove `ownership`, `role`, `parte_di`; campi di `ownership` al livello superiore, chiave `(source, target, type, classe)`; **`role_code`** (non `role`) + `role_text`; `sources.sec` senza indirizzi (`validate.py` lo impone); `validate.py [file]` con percorso opzionale.

**Da confermare in B5:** valori di `holder_type` (oggi solo `company` e `person`), vocabolario dei ruoli (13 codici provvisori, `proposta-ruoli.csv` da approvare). I campi di `sources.sec` sono confermati (`release`, `refs`, `person_ids`, `entity_ids`).
