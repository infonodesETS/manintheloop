# Update Protocol — database.json Reconciliation

> **Rule (Nelson, 2026-11-15): this file must be read, in full, before any change to the data** (`database.json`, `edf_orgs.json`, `work/qid_candidates.json`), by people and by AI. A change that has not been checked against it is not ready to commit.

## Purpose

This document defines the rules for updating `database.json` when new data is available, without corrupting existing IDs, history, or validation entries.

---

## Guiding principles

1. **IDs are permanent.** Once assigned, `IN-NNNN`, `IV-NNNN`, `PER-NNNN`, and `REL-NNNN` IDs must never be reused or reassigned.
2. **History is append-only.** Never delete existing history entries. Modification of an existing entry is only permitted to add missing provenance. No information may be removed.
3. **Validation survives updates.** Existing `validation[]` entries are preserved; new ones may be appended.
4. **IDs are assigned alphabetically.** New entities get the next available sequential ID in their class.
5. **Full provenance is required.** Every history entry must be traceable back to its raw source. Specify the raw source file, the exact field/value, and — when correcting — both the original entry and the evidence used.
6. **`sources.wikidata` is script-managed.** Never manually edit it; edits will be silently lost on the next `enrich_wikidata.py` run. The only exception is `scripts/patch_qid_removed.py --clear-wikidata-block`, which moves the whole block into the `history[]` entry (field `old`) and sets it to `null` when the `wikidata_id` is removed; nothing is lost and `enrich_wikidata.py` does not recreate a block for an entity without QID.
7. **Every data change must produce a dedicated git commit.** A commit modifying `database.json` must be atomic (one logical change), include a descriptive message naming affected entities, and pass `validate.py` before pushing.
8. **Text written into `history[]` and `validation[]` is in English** (decision of Nelson, 2026-11-14), with correct spelling; identifiers, QIDs, registry numbers and proper names stay as they are. Entries are append-only, so a wrong-language entry is not rewritten. Between 2026-11-12 and 2026-11-14 about 15 entries were written in Italian (cases `IN-0365`, `IN-0682`, `IN-0803`, `IN-0863`, `IN-1247`, `IN-1249`, `IN-1290`, `IN-1294`, `IN-1311`, `IN-1318`, `IN-1352`): they stay as they are. Notes, logs, documents and sheets outside `database.json` remain in Italian.

---

## Adding a new company (IN entity)

1. Choose the next unused `IN-NNNN` ID (check max existing + 1).
2. Create the entity with all required fields (`id`, `name`, `type`, `roles`, `history`).
3. Add a history entry:
   ```json
   {
     "date": "YYYY-MM-DD",
     "source": "manual",
     "author": "your-handle",
     "field": "*",
     "old": null,
     "new": null,
     "description": "New company added: <reason>"
   }
   ```
4. Add a `needs_review` validation entry.
5. Bump `_updated` at the top level to today's date.
6. Run `validate.py` before committing.

---

## Adding a new investor (IV entity)

Same as adding a company, but use the next `IV-NNNN` ID and set `roles: ["investor"]`.

> **Deduplication:** Before adding, search existing investor entities case-insensitively. If a match exists, use the existing ID — never create a duplicate.

---

## Adding a new person (PER entity)

1. Choose the next unused `PER-NNNN` ID.
2. Create the entity with required fields. Set `type: "person"`, `roles: ["board_member"]`.
3. Add a history entry:
   ```json
   {
     "date": "YYYY-MM-DD",
     "source": "crunchbase",
     "author": "your-handle",
     "field": "*",
     "old": null,
     "new": null,
     "description": "Person added: board member of <company> per Crunchbase"
   }
   ```
4. Create a `board_membership` relationship:
   ```json
   {
     "id": "REL-NNNN",
     "type": "board_membership",
     "source": "PER-NNNN",
     "target": "IN-NNNN",
     "details": { "role": "Board Member" },
     "sources": ["crunchbase"],
     "added_at": "YYYY-MM-DD",
     "author": "your-handle"
   }
   ```
5. Bump `_updated`. Run `validate.py` before committing.

> **Note (B1, 2026-11-12):** the relationship example above shows `id`, `details.role`, `sources`, `added_at` and `author`. The relationships actually in the database have none of those fields: see `reference/SCHEMA.md`, section *Relationships*. For SEC data (persons, ownership, roles) follow `reference/S1…S7` and the checks in `validate.py` (check 11); persons from the SEC release are created only after the manual check required by S7.

> **Persons from the SEC release (B5, 2026-11-17):** they are created by `scripts/import_sec_ownership.py`, not by hand. `roles` is `["investor"]` (a holder of 5% or more), **not** `board_member`; board seats, offices and committees are in one `role` relationship per (person, company) with `roles` inside (S7, `reference/SCHEMA.md`), never in `board_membership`. Age and addresses are never imported.

> **Deduplication:** Before adding, search existing PER entities. Same person at multiple companies → one PER entity, multiple REL entries.

---

## SEC relationships (`ownership`, `role`, `parte_di`)

Rules in `reference/S3-CLASSI-AZIONI.md` … `S7-RUOLI-E-PERSONE.md`; fields and checks in `reference/SCHEMA.md` and `scripts/validate.py` (check 11). In short:

1. Every new relationship of these types gets its own `REL-NNNN` id (the next free number; the older relationships have no id). IDs are never reused.
2. Re-import never deletes: a row that disappears becomes `current: false` with an entry in the relationship `history[]`; changed values are written to `history[]` with the old value (S5).
3. Before a re-import the script prints a report of new, changed and disappeared rows; a person looks at it the first time.
4. `rawdata/` is never modified; every imported or discarded row appears in the reconciliation report (S4).
5. Run `python3 scripts/validate.py` before every commit, as for any other change.
6. **How the SEC import is run** (`scripts/import_sec_ownership.py`, see `reference/SCRIPTS.md`): dry-run first and read it; try `--apply` on a **copy** of the database outside the repo (`--db`), run it twice (the second run must change nothing) and run `validate.py` on the copy; only then, with Nelson's decision, `--apply --database-reale` on the real file. The matching tables and `proposta-ruoli.csv` are reviewed by hand and signed by Nelson; the script stops on a row that is not reviewed. The site changes in the same PR (S4 rule 4).

### Group links (`parte_di`)

Model and rules: `reference/SCHEMA.md` and `reference/S6-GESTORI.md`. One link per case:

1. A primary source (registry, filing, GLEIF is only a pointer: see `diretta` in the schema) has been **reopened** and the phrase that names both child and parent has been copied; the parent card is checked to be that legal entity (name, registry number or QID, country).
2. `python3 scripts/add_parte_di.py CHILD PARENT --forma … --current … --diretta … --as-of … --source-ref … --why "text in English" --author "nelsonmau (proposed by Claude, approved YYYY-MM-DD)"` (dry-run: it prints `history[]` and `validation[]` of both cards, which must be read; then add `--history-letta --apply`). It writes the relationship and one `confirmed` validation on the child.
3. `python3 scripts/validate.py`, then `python3 -I scripts/check_parte_di_branch.py` (**not** `check_b3_branch.py`, which only knows the B3 cases and flags any other change). One commit per link.
4. Merging two cards that carry `parte_di` links is handled by `merge_entities.py` (links are redirected like the other relationships; the merge stops in its dry-run if the result would make a cycle).
5. When real data enters: regenerate the chatbot index (`scripts/build_chat_index.py`, it exports `tipo: parte_di`) only after telling the people who use it, and check how the site shows the new relationships.

---

## Updating an existing entity field

1. Locate the entity by `id`.
2. Update the field value.
3. **Append to `history[]`** (mandatory for every field change):
   ```json
   {
     "date": "YYYY-MM-DD",
     "source": "crunchbase",
     "author": "your-handle",
     "field": "sources.crunchbase.total_funding_usd",
     "old": 1000000,
     "new": 2000000,
     "description": "Funding updated from new Crunchbase scrape"
   }
   ```
4. **Append to `validation[]`** when the update is part of an enrichment pass (mandatory):
   ```json
   {
     "status": "<enrichment_type>",
     "description": "<what was enriched and from which source>",
     "author": "<script-name or your-handle>",
     "datestamp": "YYYY-MM-DD"
   }
   ```
   Use the following `status` values:

   | Status | When to use |
   |---|---|
   | `needs_review` | Initial import — entity added but not yet verified |
   | `website_enriched` | `sources.infonodes.website` added from EDF, Wikidata P856, or web research |
   | `crunchbase_enriched` | Crunchbase CSV import applied to this entity |
   | `wikidata_enriched` | Wikidata QID or `sources.wikidata` block written |
   | `confirmed` | Human review confirmed a specific field (e.g., QID, merge) |
   | `merged_from` | Set on the **winner** entity: records which loser ID was absorbed (set by `dedup_entities.py`) |
   | `merged_duplicate` | Legacy alias for `merged_from` — do not use for new merges |
   | `reconciliation_documented` | Cross-dataset match basis documented (set by `audit_quality.py` Audit B) |
   | `field_conflict` | Field value differs across sources — manual review required (set by `audit_quality.py` Audit C). Closed by appending a `confirmed` entry that names the source value matching a primary record (`add_validation.py`); rules for headquarters in `reference/B3-METODO.md` |
   | `field_conflict_resolved` | Legacy (April 2026, `patch_hq_conflicts.py`): a headquarters conflict explained without a cited source. Not used for new entries; use `confirmed` |
   | `compatible_sources` | Legacy (April 2026): two different headquarters values declared both valid, without a cited source. Not used for new entries; such notes are not evidence (see `IN-0403`, 2026-11-30) |
   | `duplicate_wikidata_id` | Two or more entities share the same `wikidata_id` — set by `audit_quality.py` Audit D; resolved by merge, `share_class_variant`, or `qid_removed` |
   | `share_class_variant` | Entity is an intentional separate listing of the same company (different share class, exchange, or depositary receipt); `duplicate_wikidata_id` expected and correct |
   | `qid_removed` | A previously assigned `wikidata_id` was removed because it belonged to a different entity (parent, sibling subsidiary, or mismatched CB profile); entry must state the old QID, its Wikidata label, and the reason for removal; when the removal follows an agent check it also states `Decisive evidence` and `Weak point` (`--evidence`, `--weak-point`; see `reference/METODO-AGENTICO.md`) |
   | `qid_restored` | A `wikidata_id` that had been removed and set again was checked and **stays**: the entry carries `wikidata_id` (the kept QID) and states the evidence (registry identifier on Wikidata and in a reopened primary source) and the weak point; read by `validate.py` check 12 and by `search_missing_qids.py` (`add_validation.py --status qid_restored --wikidata-id`) |
   | `infonodes_field_removed` | A field of `sources.infonodes` (`tax_id`, `website`, …) was set to `null` because it described another entity or does not exist; the old value is in the `history[]` entry (`patch_clear_infonodes.py`) |
   | `infonodes_field_set` | A `sources.infonodes` field that was empty was written with a value taken from a primary source named in `source_ref` (`patch_set_infonodes.py`, only `tax_id` for now) |
   | `relationships_removed` | Duplicate `edf_participation` relationships were removed from a card because each is an identical copy (same project, role and EU contribution) of a relationship on another active card; the full relationships are in the `history[]` entry (`patch_remove_edf_duplicates.py`) |
   | `bad_crunchbase_match` | `sources.crunchbase` block contains data from a wrong Crunchbase match; block should be removed and re-matched in a future Crunchbase cycle |

   > **Rule:** `history[]` is the granular provenance trail (one entry per field per change). `validation[]` is the entity-level enrichment ledger (one entry per enrichment pass per entity). Both are append-only.

5. Bump `_updated`. Run `validate.py` before committing.

---

## EDF data refresh pipeline

Run this pipeline whenever new EDF call/project data is available from the EU Participant Portal.
The goal is: raw data fetched → new org entities created → project entities created → relationships wired → objectives patched → validated → committed.

### Step 1 — Fetch raw data

```bash
# Full re-fetch (discovers new calls + re-fetches all project/participant details)
# Overwrites rawdata/edf_calls.json in place
python3 scripts/fetch_edf_bulk.py
```

> **Why not `--update`?** The `--update` flag re-checks only calls whose `status` field contains "open" or "forthcoming". In practice the API returns empty or numeric status strings, so `--update` finds 0 calls to re-check. Always use the full fetch.

### Step 2 — Create entities for new participant organisations

New calls may include organisations not seen before — their PICs will not be in `docs/data/edf_orgs.json`, so Step 3 would silently skip their relationships. Fix this first.

```bash
# Dry-run: shows new IN-NNNN entities that would be created + any name-match merges
python3 scripts/build_edf_entities.py --dry-run

# Review output carefully:
#   - New entities: check names look correct (not truncated / garbled)
#   - Name matches: confirm the matched existing entity is truly the same org
#   - edf_orgs.json: existing db_id mappings must not be changed

# Apply
python3 scripts/build_edf_entities.py
```

**Constraints:**
- `build_edf_entities.py` deduplicates by PIC — same PIC can never produce two entities.
- It also tries to match new orgs against existing entities by normalised name. Verify the dry-run: a wrong name match would assign the wrong `db_id` in `edf_orgs.json`, causing a future project relationship to point at the wrong entity.
- New `IN-NNNN` IDs are assigned sequentially after the current max — correct per schema rules, no action needed.
- `edf_orgs.json` is rewritten by this script. After running, spot-check a few existing PICs to confirm their `db_id` values are unchanged.

### Step 3 — Import project entities and relationships

```bash
# Dry-run: shows new EDF-NNNN entities + new edf_participation rels
# Also reports any PICs still missing from edf_orgs.json (should be 0 after Step 2)
python3 scripts/import_edf_projects.py --dry-run

# Apply (re-run safe: skips existing EDF-NNNN entities and duplicate rels)
python3 scripts/import_edf_projects.py
```

### Step 4 — Patch objectives for any new project entities

```bash
# Adds sources.edf_project.objective to EDF-NNNN entities that lack it
# Skips entities that already have objective set — safe to re-run
python3 scripts/patch_edf_objectives.py --dry-run
python3 scripts/patch_edf_objectives.py
```

> **Note:** `import_edf_projects.py` already writes `objective` at creation time for newly created entities. This patch is only needed for entities created before that logic was added (EDF-0001–0084 created before 2026-06-03), or if the API later adds objectives to projects that previously had none.

### Step 5 — Sync the site copy, validate and commit

The site (served from `docs/`) uses a copy of the raw file in `docs/data/edf_calls.json`. Keep it aligned:

```bash
python3 scripts/sync_site_data.py --write   # copies rawdata/edf_calls.json -> docs/data/edf_calls.json
python3 scripts/sync_site_data.py --check   # must print OK
python3 scripts/validate.py
```

```
# Commit format:
data: update EDF — +N project entities, +N edf_participation rels (YYYY-MM-DD)

Full re-fetch of rawdata/edf_calls.json (X→Y calls, X→Y projects).
Import: N new EDF-NNNN entities, N new edf_participation relationships.
N participant PICs skipped (not in edf_orgs.json) [if any].
Validation: all checks passed.
```

### What "WARN: PIC not in edf_orgs" means

If Step 3 still prints PIC warnings after Step 2, it means those organisations were returned by the API but `build_edf_entities.py` could not create entities for them (e.g., the org data was malformed). Each warning represents a missing edge in the graph — that participant has no entity and no `edf_participation` relationship. Document them and investigate manually if coverage matters.

---

## Safe script execution (dry-run protocol)

### Scripts with built-in `--dry-run` (preferred)

The following scripts support `--dry-run` and should always be previewed that way first:

| Script | Dry-run flag | Notes |
|---|---|---|
| `enrich_wikidata.py` | `--dry-run` | Fetches from Wikidata, prints what would be written |
| `import_edf_websites.py` | `--dry-run` | Prints website assignments without writing |
| `fetch_wikidata_websites.py` | `--dry-run` | Prints P856 lookups without writing |
| `audit_quality.py` | `--dry-run` | Prints audit report without writing |
| `dedup_entities.py --merge` | `--dry-run` | Previews merge result (absorbed fields, redirected rels) without writing |
| `import_crunchbase_csv.py` | `--dry-run` | Prints field-level diff without writing |

Workflow for `--dry-run` scripts:
1. Run with `--dry-run`, review output.
2. If output looks correct, run without the flag.
3. Run `validate.py`, then commit.

### Scripts without `--dry-run` (manual backup required)

For scripts that do not support `--dry-run`:

1. **Backup** before running:
   ```bash
   cp docs/data/database.json docs/data/database.json.bak
   ```
2. **Run** the script.
3. **Restore**, compare, then re-run after review:
   ```bash
   cp docs/data/database.json.bak docs/data/database.json
   ```
4. Run `validate.py`, then commit.
5. **Remove** the backup:
   ```bash
   rm docs/data/database.json.bak
   ```

> `docs/data/database.json.bak` must never be committed.

---

## Running validate.py

```bash
python3 scripts/validate.py
```

All checks must pass before any commit that modifies `database.json`.

---

## Commit message formats

**iShares import:**
```
data: import ishares <ETF> — <N> entities added (YYYY-MM-DD)

Script: scripts/build_database.py
Validation: all checks passed.
```

**Crunchbase enrichment:**
```
data: enrich crunchbase — IN-XXXX..IN-YYYY updated (YYYY-MM-DD)

<brief description of changes>

Script: manual / scripts/enrich_crunchbase.py
Validation: all checks passed.
```

**Board member addition:**
```
data: add board members — <company> PER-XXXX..PER-YYYY (YYYY-MM-DD)

Script: manual
Validation: all checks passed.
```

**Wikidata enrichment:**
```
data: enrich wikidata — sources.wikidata populated for N entities (YYYY-MM-DD)

Script: scripts/enrich_wikidata.py [--force]
Validation: all checks passed.
```

**Field correction:**
```
data: correct <field> — IN-XXXX <company> (YYYY-MM-DD)

<what was wrong, what source confirmed the correction>
```

**SEC import (B5):**
```
data: import SEC release YYYY-MM-DD — +N PER, +N IV, +N ownership, +N role (YYYY-MM-DD)

Script: scripts/import_sec_ownership.py --apply [--database-reale]
Reconciliation: 571 rows = 546 imported + 25 discarded (reasons in the report).
Validation: all checks passed; second run: 0 changes.
```

**Entity deduplication (merge):**
```
data: merge duplicate — IN-XXXX ← IN-YYYY (<winner name> ← <loser name>) (YYYY-MM-DD)

Reason: <why they are the same entity>
Absorbed: <what data moved from loser to winner>
Validation: all checks passed.
```

**Entity deduplication (QID removal):**
```
data: remove wrong QID — IN-XXXX <entity name> (YYYY-MM-DD)

Old QID: QNNNNNN (<Wikidata label>)
Reason: <why the QID was wrong>
Validation: all checks passed.
```

---

## Merging a duplicate entity

> **Note (2026-11-30): since 2026-11-12 merges are done with `scripts/merge_entities.py`, not with `dedup_entities.py --merge`** (which deletes the loser and drops blocks and relationships). `merge_entities.py` keeps the loser as a retired card (`entity_retired` in its history, `canonical` = winner), moves the relationships, keeps identical duplicates in history, updates `edf_orgs.json`, requires `--history-letta`, and writes the `dedup_decision` entry on the winner from `--why`. Known limit: it also copies the loser's validation entries to the winner, including a `retired` entry if the loser has one (`IV-0617`, PR #140). The procedure below is kept as history and has not been rewritten yet; the steps that still apply are the choice of winner and the decision types. Usage and examples: `reference/B3-METODO.md`, `reference/SCRIPTS.md`.

Use `scripts/dedup_entities.py`, which handles all merge mechanics automatically.

### Choosing winner vs loser

**Do not use the lower ID as the rule.** The winner is the entity with the higher data-richness score (computed by `dedup_entities.py --list`): more source blocks, Crunchbase data, Wikidata data, history entries, and relationships each add weight. Run `--list` to see scores before deciding.

Tiebreakers (in order):
1. Higher relationship count (`rels=`)
2. More source blocks present
3. Entity that came from the primary enrichment pipeline (not a bare iShares ticker entry)

### Decision types

Before merging, classify the duplicate pair:

| Type | Action | Tool |
|---|---|---|
| Same legal entity, name alias (ticker, old name, legal suffix) | `--merge WINNER LOSER` | `dedup_entities.py` |
| Share class / different exchange listing (A/B shares, GDR, A-share/H-share) | Set `share_class_variant` on both; remove `duplicate_wikidata_id` | manual patch |
| Subsidiary or division with parent's QID | Set `wikidata_id = null` on subsidiary; add `qid_removed` validation | manual patch |

### Procedure

```bash
# 1. List all duplicate QID groups (safe, read-only)
python3 scripts/dedup_entities.py --list

# 2. Preview a specific merge (safe, no writes)
python3 scripts/dedup_entities.py --merge WINNER_ID LOSER_ID --dry-run

# 3. Apply
python3 scripts/dedup_entities.py --merge WINNER_ID LOSER_ID

# 4. If the loser had a sources.edf block, update edf_orgs.json:
#    Find all entries in docs/data/edf_orgs.json where db_id == LOSER_ID and set db_id = WINNER_ID
python3 -c "
import json
LOSER, WINNER = 'LOSER_ID', 'WINNER_ID'
with open('docs/data/edf_orgs.json') as f: d = json.load(f)
fixed = [pic for pic, o in d['orgs'].items() if o.get('db_id') == LOSER]
for pic in fixed: d['orgs'][pic]['db_id'] = WINNER
with open('docs/data/edf_orgs.json', 'w') as f: json.dump(d, f, indent=2, ensure_ascii=False)
print(f'Updated {len(fixed)} edf_orgs.json entries: {LOSER} → {WINNER}')
"

# 5. Validate
python3 scripts/validate.py
```

> **Rule:** `dedup_entities.py` only updates `database.json`. If the loser entity had a `sources.edf` block, its PIC will still point to the loser ID in `docs/data/edf_orgs.json`. Always run step 4 after any merge involving an EDF entity — skipping it leaves stale `db_id` references that break the web UI registry.

> **⚠ Dual-role note (IV-* loser merged into IN-* winner):** After this merge, the winning IN-* entity becomes the source of investment relationships. As of 2026-05-14 the frontend (map, networks, search) handles this correctly: `docs/index.html` renders both investors and portfolio in the detail panel; `docs/networks.html` assigns `kind='entity'` styling to IN-* investment sources; `docs/web/app.js` shows a Portfolio card and stat in the entity profile. Document the dual-role nature in the `dedup_decision` history entry.

After applying a merge, add a `dedup_decision` history entry on the winner explaining **why** the pair was identified as the same entity (name pattern, Wikidata label match, iShares ticker-as-name, etc.). The script's auto-generated history entry records *what* was absorbed; the manual annotation records *why* the decision was made.

For `qid_removed` actions (subsidiaries with wrong parent QID), the `wikidata_id` history entry must state:
- The old QID and its Wikidata label
- Why the entity got it (CB name-match propagation, QID pipeline false positive, etc.)
- What the entity actually is (national subsidiary, product division, etc.)
- Whether a correct QID may exist (run QID pipeline to find it)
- **Parent / group (rule of 2026-11-15):** when the entity is a subsidiary, the text names the legal parent as found in the source (name and registry number). The ID of a database card is written as the parent only if that card is the legal parent; if the card that keeps the QID is something else (a sibling, a division, another country), the text says only "the QID stays on IN-NNNN". The structured form (`parte_di` relationship, S6, model fixed on 2026-11-16) is added case by case with `scripts/add_parte_di.py` (see *Group links* above); until a link is written there, the group link exists only in this text. A subsidiary is **not** a duplicate: do not merge it into its parent.

---

## ID retirement

Retired IDs must be documented below.

### Retired IDs

Retired IDs are loser entities from merges. Their data was fully absorbed into the winner.

> **Warning (measured 2026-11-15): this table is not a reliable list of retired entities.** The marker of a merge is a `history[]` entry with `action: entity_retired` on the loser card. On 2026-11-15 the database had 13 retired entities, and of the 34 IDs in the table below only 4 carry one (`IN-0366`, `IN-0062`, `IN-0282`, `IN-0242`); the other 30 are still active entities, so the merges recorded here were not applied (or were undone). Example: `IN-0897` Nammo Raufoss AS is active and, according to the 2026-11-15 agent check (primary sources, phrases re-found by `check_risultato.py`; org. no. 980 038 300), is a separate company wholly owned by Nammo AS, not "the same legal entity" as `IN-1312`. **Do not treat a row as a merge that happened: check the database.** Reconciling the table with the data is an open task (see the B3 row of `reference/PIANO-RIORGANIZZAZIONE.md`); until then the table is history, not state. Findings of 2026-11-15 (batch 2): Saab, Indra, Arafura and PLS were real duplicates and have been merged; Airbus Operations, ArianeGroup, Integrasys and United Monolithic Semiconductors are listed here as duplicates but are separate national companies (the EDF participant legal names are GmbH/SAS or SARL/SA), so they must not be merged.

| Retired ID | Merged into | Loser name | Winner name | Reason | Date |
|---|---|---|---|---|---|
| IN-0366 | IN-0365 | Telecom Italia S.p.a | Telecom Italia | Identical name, same legal entity | 2026-04-01 |
| IN-0473 | IN-0472 | Airbus Operations (duplicate) | Airbus Operations | Identical name, same legal entity | 2026-04-01 |
| IN-0502 | IN-0501 | Arianegroup (duplicate) | Arianegroup | Identical name, same legal entity | 2026-04-01 |
| IN-0784 | IN-0783 | Integrasys (duplicate) | Integrasys | Identical name, same legal entity | 2026-04-01 |
| IN-1168 | IN-1167 | United Monolithic Semiconductors (duplicate) | United Monolithic Semiconductors | Identical name, same legal entity | 2026-04-01 |
| IN-0062 | IN-1294 | Business Machines | IBM | "International Business Machines" = IBM; different iShares entry point | 2026-04-15 |
| IN-0401 | IN-1344 | VALE DO RIO DOCE | Vale | Former full legal name pre-2009 rebrand | 2026-04-15 |
| IN-0133 | IN-1282 | Fortescue | Fortescue Metals Group | Same company, abbreviated entry | 2026-04-15 |
| IN-0035 | IN-1253 | Arafura RARE Earths | Arafura Resources | Company rebranded 2022 | 2026-04-15 |
| IN-0282 | IN-1318 | Palantir Technologies Class A | Palantir Technologies | "Class A" = iShares naming artifact; only one public share class | 2026-04-15 |
| IN-0242 | IN-1311 | MP Materials Class A | MP Materials | "Class A" = iShares naming artifact | 2026-04-15 |
| IN-1014 | IN-1329 | Saab Aktiebolag | Saab | "Aktiebolag" = Swedish for "company" (legal suffix) | 2026-04-15 |
| IN-1118 | IN-1241 | Tekever Uas | TEKEVER | UAS division registered under parent name; same QID confirmed same entity | 2026-04-15 |
| IN-0897 | IN-1312 | Nammo Raufoss As | Nammo | Raufoss = factory town; same legal entity | 2026-04-15 |
| IN-0151 | IN-1286 | Grupo Mexico B | Grupo Mexico | B-share iShares entry merged into primary entity | 2026-04-15 |
| IN-0287 | IN-1320 | PLS | Pilbara Minerals | PLS = ASX ticker for Pilbara Minerals | 2026-04-15 |
| IN-1247 | IN-0017 | Alphabet | Alphabet Class A | Generic EDF entity merged into canonical Class A listing | 2026-04-15 |
| IN-0228 | IN-1310 | META Platforms Class A | Meta for Developers | Only one public Meta share class; "Class A" = iShares artifact | 2026-04-15 |
| IN-1335 | IN-1150 | ThyssenKrupp Marine Systems | Tkms | TKMS = acronym for ThyssenKrupp Marine Systems; same entity | 2026-04-15 |
| IN-0753 | IN-1298 | Indra Sistemas | Indra | Same legal entity (Indra Sistemas S.A.) with two separate EDF PICs | 2026-04-15 |
| IV-0043 | IN-0032 | Apple | Apple | Dual-role entity: same company appears as iShares holding (IN-) and CB investor (IV-); name-based merge | 2026-04-15 |
| IV-0445 | IN-0233 | Microsoft | Microsoft | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0466 | IN-0271 | NVIDIA | Nvidia | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0575 | IN-0312 | Samsung Electronics | Samsung Electronics | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0602 | IN-0339 | SoftBank | Softbank | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0608 | IN-0341 | South32 | South32 | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0647 | IN-0375 | Tencent | Tencent | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0701 | IN-0409 | Vodafone | Vodafone | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0374 | IN-0812 | Kaitseministeerium | Kaitseministeerium | Dual-role entity (government agency + investor): name-based merge | 2026-04-15 |
| IV-0025 | IN-1245 | Agnico-Eagle Mines Limited | Agnico-Eagle Mines Limited | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0036 | IN-1248 | Amazon | Amazon | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0439 | IN-1307 | Ma'aden | Ma'aden | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0658 | IN-1336 | Tianqi Lithium | Tianqi Lithium | Dual-role entity: name-based merge | 2026-04-15 |
| IV-0718 | IN-1350 | Zijin Mining | Zijin Mining | Dual-role entity: name-based merge | 2026-04-15 |
