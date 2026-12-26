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
6. **`sources.wikidata` is script-managed.** Never manually edit it; edits will be silently lost on the next `enrich_wikidata.py` run. Since 2026-12-11, when `enrich_wikidata.py --force` replaces an existing block, its `history[]` entry keeps the whole previous block in `old` (before, `old` was `null` and the replaced block was lost); a first write has `old: null`. The only exception is `scripts/patch_qid_removed.py --clear-wikidata-block`, which moves the whole block into the `history[]` entry (field `old`) and sets it to `null` when the `wikidata_id` is removed; nothing is lost and `enrich_wikidata.py` does not recreate a block for an entity without QID. A second exception (2026-12-03) is `scripts/patch_qid_removed.py --orphan-wikidata-block`, for a block left on a card whose `wikidata_id` had already been removed earlier (cases `IN-1300`, `IN-1338`): the script checks that the history records the removal of that QID and that the block was written for it, then moves the whole block into a `history[]` entry (field `old`), sets it to `null` and appends a `qid_removed` entry with `orphan_block: true`. A third exception (2026-12-22) is `scripts/patch_wikidata_inception_precision.py`: it rewrites only `sources.wikidata.inception` from `YYYY-01-01` to `YYYY` when Wikidata gives one best P571 value with year precision and the same year (the format `enrich_wikidata.py` writes since #338), with one `history[]` entry per card; the rest of the block, `retrieved_at` included, is left as it is.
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

## Adding an investment relationship

**Rule (Nelson, 2026-12-05):** an `investment` relationship that was removed because it was "not found" in any source is restored when a primary source, reopened, names both parties. Dropping out of the Crunchbase Top 5 is not a reason to remove an `investment` relationship: the Top 5 is a ranking and changes between exports (case `IV-0625` Entropy Industrial Capital → `IN-1233` Delian, removed on 2026-03-28 after the export of 2026-03-06 had replaced it in the Top 5). The rule is about relationships removed in the past; adding an investor that was never linked to the company is a different case and goes to Nelson first.

A removed relationship comes back only this way. `import_investors_crunchbase.py` does not create again a pair whose `investment` relationship was removed and recorded in `history[]` (since 2026-12-09; the entries it reads are listed in `reference/SCRIPTS.md`, *Investor pipeline*), and lists the skipped pairs in its report. A pair put back with `add_investment.py` is no longer counted as removed.

One relationship per case:

1. **Source.** A primary source has been reopened (a statement by the investor, by the company, or by a co-investor in the same round; not Crunchbase or an aggregator) and the sentence that names both parties has been copied. The investor card is checked to be that investor (name, website, country), and the history of the target card is read for the removal being reversed.
2. **Dry-run:** `python3 -I scripts/add_investment.py INVESTOR TARGET --source-ref URL --as-of YYYY-MM-DD --why "text in English" --author "nelsonmau (proposed by Claude, approved YYYY-MM-DD)"`. It prints `history[]` and `validation[]` of both cards and the entries of the target's history about relationships removed with that investor. `--why` names the removal it reverses, the decisive evidence (quoted) and the weak point. `--as-of` (optional) is the date of the source: a real date, not in the future. The dry-run prints a visible warning, without stopping, when the target's history has no earlier removal of the pair (a new link: it goes to Nelson first) and when the reverse relationship (target → investor) already exists; the warnings are repeated after `--apply`.
3. **Apply** with `--history-letta --apply`. The script writes:
   - the relationship, with the fields of today's `investment` relationships: `source`, `target`, `type`, `source_ref` (the URL), `created_at`; plus `as_of` if given and a `history` with one `{date, author, description}` entry. No `id` (`investment` relationships have none; the key is `(source, target, type)`) and no `details.lead`;
   - on the **target** card one `history[]` entry (`field: "relationships"`, `old: null`, `new`: the whole relationship, `source_ref`) and one `confirmed` `validation[]` entry with `source_ref`;
   - `_updated` set to the day of the run.

   It refuses (exit 1, nothing written): a card that does not exist or is retired; an investor that is not an `IV-` or `IN-` card with role `investor`; a target that is not an `IN-` card; the same card twice; an `investment` relationship that already exists for the pair (whatever its `source_ref`: the script does not change existing relationships); a `--source-ref` that is not an `http(s)://` URL; an `--author` without the approval; `--apply` without `--history-letta`.
4. **Checks:** `python3 scripts/validate.py` must pass, then `python3 -I scripts/check_investment_branch.py` (after `git fetch`; by default it compares with `git merge-base origin/main HEAD`, the point the branch starts from; exit 1 lists the errors). It makes the structural checks (only `investment` relationships added at the end of `relationships`, on each target card only `history[]` and `validation[]` entries added at the end, `_updated`) and the checks on the content of the new entries (the keys `add_investment.py` writes, the same author with the approval in all three entries, the same date, non-empty descriptions, the `source_ref`), and repeats without failing the warning about a pair never removed before. Read the diff anyway for the text of `--why`, which the script only checks is not empty. `check_b3_branch.py` and `check_parte_di_branch.py` do not accept an added `investment` relationship (the first reports the target card as unexpected and the relationship as "relazione nuova non prevista"): do not use them for this commit. One commit per relationship, naming both IDs.
5. **Site:** the relationship shows as an investment on both cards (investors of the target, portfolio of the investor) and in the networks page; the site does not show `source_ref` or `as_of` of `investment` relationships. To undo: `python3 -I scripts/patch_remove_relationships.py TARGET --source-ref URL --only INVESTOR --why "..."` (dry-run, then `--history-letta --apply`).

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
   | `website_enriched` | `sources.infonodes.website` added from EDF, Wikidata P856, or web research (enrichment scripts). A `website` written by `patch_set_infonodes.py` gets `infonodes_field_set` instead |
   | `crunchbase_enriched` | Crunchbase CSV import applied to this entity |
   | `wikidata_enriched` | Wikidata QID or `sources.wikidata` block written |
   | `confirmed` | Human review confirmed a specific field (e.g., QID, merge), a group link (`add_parte_di.py`) or an `investment` relationship added from a primary source named in `source_ref` (`add_investment.py`, see *Adding an investment relationship*) |
   | `merged_from` | Set on the **winner** entity: records which loser ID was absorbed (set by `merge_entities.py`; before 2026-11-12 by `dedup_entities.py`) |
   | `merged_duplicate` | Legacy alias for `merged_from` — do not use for new merges |
   | `reconciliation_documented` | Cross-dataset match basis documented (set by `audit_quality.py` Audit B) |
   | `field_conflict` | Field value differs across sources — manual review required (set by `audit_quality.py` Audit C). Closed by appending a `confirmed` entry that names the source value matching a primary record (`add_validation.py`); rules for headquarters in `reference/B3-METODO.md` |
   | `field_conflict_resolved` | Legacy (April 2026, `patch_hq_conflicts.py`): a headquarters conflict explained without a cited source. Not used for new entries; use `confirmed` |
   | `compatible_sources` | Legacy (April 2026): two different headquarters values declared both valid, without a cited source. Not used for new entries; such notes are not evidence (see `IN-0403`, 2026-11-30) |
   | `duplicate_wikidata_id` | Two or more entities share the same `wikidata_id` — set by `audit_quality.py` Audit D; resolved by merge, `share_class_variant`, or `qid_removed` |
   | `share_class_variant` | Entity is an intentional separate listing of the same company (different share class, exchange, or depositary receipt); `duplicate_wikidata_id` expected and correct |
   | `qid_removed` | A previously assigned `wikidata_id` was removed because it belonged to a different entity (parent, sibling subsidiary, or mismatched CB profile); entry must state the old QID, its Wikidata label, and the reason for removal; when the removal follows an agent check it also states `Decisive evidence` and `Weak point` (`--evidence`, `--weak-point`; see `reference/METODO-AGENTICO.md`). On a retired card (`--retired-duplicate`, 2026-12-10) the entry has `retired_duplicate: true` and `qid_kept_on` (the canonical card): there the QID is right for the company but had been removed from the duplicate card and set again by mistake (see *Removing a wrong QID instead of merging*) |
   | `qid_restored` | A `wikidata_id` that had been removed and set again was checked and **stays**: the entry carries `wikidata_id` (the kept QID) and states the evidence (registry identifier on Wikidata and in a reopened primary source) and the weak point; read by `validate.py` check 12 and by `search_missing_qids.py` (`add_validation.py --status qid_restored --wikidata-id`) |
   | `confirmed_no_entry` | The card was searched on Wikidata and no element was found; its `wikidata_id` stays `null`. Only on a card without `wikidata_id`. Not on `edf_project` cards (`EDF-NNNN`), which never get a QID. The entry has the usual keys (`status`, `description`, `author`, `datestamp`; the same keys, in the same order, as the two entries of 2026-03-17 on `IN-1353` and `IN-1356`, whose text has no `Decisive evidence` / `Weak point`) and its description states what was searched and when (`Decisive evidence`: identifiers such as PIC on P5785, SIREN, LEI, ROR, label and website searches, with the date) and what the search does not exclude (`Weak point`: an absence is never proven). Written with `add_validation.py --status confirmed_no_entry --why … --evidence … --weak-point …` (2026-12-12); nothing else on the card changes. A later search that finds an element does not remove the entry: the QID is set with its own `history[]` entry |
   | `infonodes_field_removed` | A field of `sources.infonodes` (`tax_id`, `website`, …) was set to `null` because it described another entity or does not exist; the old value is in the `history[]` entry (`patch_clear_infonodes.py`). Since 2026-12-20 also for a judgement of the editorial team (`investor_category`, `defence_tech`) that was withdrawn, written by `clear_classifications.py` (see *Manual classifications*) |
   | `infonodes_field_set` | A `sources.infonodes` field that was empty was written with a value taken from a primary source named in `source_ref` (`patch_set_infonodes.py`: `tax_id`, and since 2026-12-06 `website`, whose value and `source_ref` must be http(s) URLs, and since 2026-12-20 `country`, whose `source_ref` must be an http(s) URL and whose value must be a country name already used by active cards; since 2026-12-23 the value may also be one of the names in `COUNTRIES_ADDED` of the script (Singapore, Cayman Islands, British Virgin Islands), and since 2026-12-25 `founded`, whose `source_ref` must be an http(s) URL and whose value is `YYYY`, `YYYY-MM`, `YYYY-MM-DD` or `unclear`: the origin declared by the organisation, see `reference/SCHEMA.md`; and `country` may also be written on a card whose `sources.infonodes` is `null`, which then gets a block holding only `country`; the `history[]` entry also carries `source_ref`). A `website` written this way gets `infonodes_field_set`, not `website_enriched`. Since 2026-12-20 also for a judgement of the editorial team (`investor_category`, `defence_tech`), written by `import_classifications.py`: there `source_ref` is the row of the sheet, or of the file of public bodies, saved under `rawdata/classificazioni/`, not a primary source, and `evidence_url` is the link given in that row (see *Manual classifications*) |
   | `relationships_removed` | Duplicate `edf_participation` relationships were removed from a card because each is an identical copy (same project, role and EU contribution) of a relationship on another active card; the full relationships are in the `history[]` entry (`patch_remove_edf_duplicates.py`); or `investment` relationships created from a wrong Crunchbase profile were removed from the target card without being moved to another card, with the `source_ref` and the sources in the entry (`patch_remove_relationships.py`, 2026-12-03); or `investment` relationships from a right Crunchbase profile whose investor held a stake only in a subsidiary of the target company, which has no card of its own (rule approved by Nelson on 2026-12-05: a stake held in a subsidiary is not an investment in its parent; cases BT `IN-0059` and Saab `IN-1329`, earlier POSCO) |
   | `edf_participation_updated` | Existing EDF data set to the value of the raw EDF file (`patch_edf_participation.py`, 2026-12-10): on a participant card, the `eu_contribution` or `role` of its `edf_participation` relationships; on a project card (`EDF-NNNN`), fields of `sources.edf_project`. One entry per changed card per run; each changed value has its own `history[]` entry with `old`, `new`, the raw file, its md5 and the call's `_projects_fetched_at` |
   | `cb_wrong_entity` | The `sources.crunchbase` block described another entity (a subsidiary, the parent group, a namesake) and was removed: the block is kept whole in the `history[]` entry (field `old`), the URL in `cb_url_removed` (`patch_clear_crunchbase.py`). In use before this table listed it (25 entries on 2026-12-03) |
   | `bad_crunchbase_match` | `sources.crunchbase` block contains data from a wrong Crunchbase match; block should be removed and re-matched in a future Crunchbase cycle |

   > **Rule:** `history[]` is the granular provenance trail (one entry per field per change). `validation[]` is the entity-level enrichment ledger (one entry per enrichment pass per entity). Both are append-only.

   > **Spelling of a value (2026-12-11, PR #200):** writing the same value in another form is not an enrichment and gets a `history[]` entry only, no `validation[]` entry. Country names in `sources.infonodes.country` are written as `United States`, `Russia`, `Netherlands`, `Czechia` (not `USA`, `Russian Federation`, `The Netherlands`, `Czech Republic`): `python3 scripts/patch_normalize_infonodes_country.py` (dry-run, then `--history-letta --apply --why … --author …`) applies this fixed table to active cards; retired cards keep their original value.

5. Bump `_updated`. Run `validate.py` before committing.

---

## Manual classifications (`investor_category`, `defence_tech`)

Two fields of `sources.infonodes` hold a judgement of the editorial team, not a fact taken from a source (issues #290, #291; fields and values in `reference/SCHEMA.md`). The values of `investor_category` are the six categories of issue #292 (2026-12-21): `investment_fund`, `venture_capital`, `bank`, `company`, `public_fund`, `government_agency`, written in the sheet or in `enti-pubblici.csv` as `Investment Fund`, `Venture Capital`, `Bank`, `Company`, `Public Fund`, `Government Agency`. `public_body` (`Public Body`) is being phased out: `validate.py` accepts it with one warning until its entities are reclassified. They are written only by `scripts/import_classifications.py` and removed only by `scripts/clear_classifications.py`, never by hand.

1. **Sheet first.** The judgement is changed in the sheet. The sheet is saved as CSV in `rawdata/classificazioni/YYYY-MM-DD/` (steps in `reference/PIANO-CLASSIFICAZIONI.md`, section 4). The category is read only from the judgement column; nothing is inferred from other columns or from `type`. Public bodies decided by the editorial team and sheet rows left out of the import have their own files (*Public bodies and excluded rows*, below).
2. **Dry-run:** `python3 scripts/import_classifications.py --campo investor_category|defence_tech --csv FILE --author "..." [--criterio "criterion, in English"] [--integrazioni FILE] [--esclusi FILE] --rapporto REPORT`. `--criterio` is required for `defence_tech`. `--author` and `--criterio` are public text and cannot be rewritten later.
3. **Read the report.** It holds every text that will be written, with the source row and the link of each card. A row on a retired card passes to its canonical card. When two rows give the same judgement to one card, `evidence_url` and `source_ref` come from the first row with a valid link (the row of the active card first); the other row and its link are in the description. A link that is not a URL is not written, and the report says so.
4. **Rows marked `FERMA` stop the whole import** (nothing is written): unknown value, missing card, wrong role or type, different judgements for the same card, a value that differs from the database without `--update`, a value in the database that is no longer in the sheet. Correct the sheet, or add `--update` if the new value is intended: it writes two `history[]` entries (removed, then set). **A judgement removed from the sheet is not solved by `--update`:** remove it from the database first (*Removing a judgement*, below), then run the import again.
5. **Apply:** the same command with `--apply --rapporto-md5 MD5`, the md5 of the report that was read. Then `python3 scripts/validate.py` and `python3 -I scripts/check_b3_branch.py`.

**Public bodies and excluded rows** (2026-12-20). Two optional CSV files, in the same `YYYY-MM-DD` folder as the sheet:

- `--integrazioni enti-pubblici.csv` (only with `investor_category`; columns `id,name,type,source,reason`): investors that the editorial team classifies as public funds or government agencies under the rule of issue #292 and that have no judgement in the sheet. `type` is `Public Fund` (`public_fund`) or `Government Agency` (`government_agency`), with the definitions of `reference/SCHEMA.md`; `Public Body` (`public_body`, being phased out since 2026-12-22) is still accepted for the rows already imported, not for new ones. Any other value stops the import. `reason` is required, in English: it is public text, written at the end of the `history[]` description ("Manual classification as a public fund", "as a government agency" or "as a public body"), which says that the judgement was not taken from the sheet. `source_ref` is the row of this file; `evidence_url` is `source`, if it is an http(s) URL. `--criterio` is not added to these entries.
- `--esclusi esclusi.csv` (both fields; columns `id,name,reason`): rows of the sheet that are not imported. Nothing is written on their cards; the report lists them with the reason. A new dated folder needs a copy of both files: the script stops when `enti-pubblici.csv` or `esclusi.csv` is in the folder but not given as an option, but it cannot know about a file that was not copied (without `esclusi.csv` the excluded rows would be written). Read the counts in the dry-run.

Both files are part of every later import, copied into the new folder and updated. Without the first one, every public body already in the database stops the import as a judgement "no longer in the sheet": add the file, do not clear the judgements. These cases also stop the import: a card with a judgement both in the sheet (also through a retired card) and in `enti-pubblici.csv`; a retired card in `enti-pubblici.csv` (the row must name the canonical one); another value in `type`; an excluded row that has no judgement in the sheet, whose card gets a judgement from another row or file, or already has one in the database. A repeated ID, an empty `reason` or a missing column ends the script with an error. The md5 of the report depends on the content of both files.

**Removing a judgement** (2026-12-20): to undo an import, when a judgement was removed from the sheet, or when a classified card changes type or loses the role (`validate.py` fails until the field is removed).

```bash
python3 scripts/clear_classifications.py --campo investor_category|defence_tech ID[=value] ... [--file LIST] \
    --why "reason, in English" --author "..."      # dry-run; then the same command with --apply
python3 scripts/validate.py
python3 -I scripts/check_b3_branch.py
```

The field becomes `null` (judgement removed), it is not deleted: field absent means never assessed. Each card gets one `history[]` entry with the old value and one `infonodes_field_removed` entry; `--why` and `--author` are public text. With `ID=value` the card must hold that value. One row that cannot be applied (unknown or retired card, field absent, another value) stops the whole run; a card already cleared is skipped. Later imports treat `null` as an empty field: an empty cell does not stop them and a new judgement is written without `--update`. To undo an import the judgement must also leave the sheet (or `enti-pubblici.csv`), otherwise the next import writes it again.

After a merge of two classified cards, see *What the script writes* below: the rows of both cards stay in the sheet and must agree, otherwise the next import stops. If the winner cannot have the field (for example `defence_tech` on a card that is not an `IN-` company), agreement is not enough: the loser's row stops the import until its judgement cell is emptied in the sheet. The value stays on the retired card and in `preserved`.

---

## EDF data refresh pipeline

Run this pipeline whenever new EDF call/project data is available from the EU Participant Portal.
The goal is: raw data fetched → new org entities created → project entities created → relationships wired → existing relationships and project fields updated → objectives patched → validated → committed.

### Step 1 — Fetch raw data

`fetch_edf_bulk.py` uses the network. Agents do not run it; a run needs Nelson's yes (rule of 2026-12-10). Write the fetch to a separate file, never straight over the archive:

```bash
# 1. Full fetch into a new file; rawdata/edf_calls.json is only read
python3 scripts/fetch_edf_bulk.py --output /path/edf_calls_fetch_YYYY-MM-DD.json

# 2. Read the _fetch_report block of the new file before anything else:
#    phase1_errors and calls_with_errors (failed requests: the call kept its old
#    projects) must both be empty, otherwise run again (--update --output <new file>);
#    calls_without_ccm2id lists calls the portal answered but with no ccm2Id
#    (e.g. future or unpublished topics): not failures, read them, do not rerun for them;
#    calls_that_lost_projects, projects_per_year (2021: ~60 expected,
#    2022: 37 signed grants; DG DEFIS figures)

# 3. Merge into the archive (dry-run first; see merge_edf_calls.py)
cp rawdata/edf_calls.json rawdata/edf_calls_YYYY-MM-DD.json
python3 scripts/merge_edf_calls.py rawdata/edf_calls_YYYY-MM-DD.json /path/edf_calls_fetch_YYYY-MM-DD.json
```

**When the fetch contains the whole archive (decision of Nelson, 2026-12-10).** `merge_edf_calls.py` keeps the archived version of a project the fetch also returns, so amounts changed on the portal never enter. On 2026-12-10 the full fetch contained every archived call and project (checked before: same calls, every archived `project_id` in the same call), so it was adopted as `rawdata/edf_calls.json` instead (without `_fetch_report`), with the archive kept unchanged as `rawdata/edf_calls_2026-12-10.json`. For projects the portal still returns, the fetch wins; existing relationships and project fields are then updated with `scripts/patch_edf_participation.py` (Step 3b). A later `--update --output` run on the same day is merged with `merge_edf_calls.py rawdata/edf_calls.json <file>` **without a second `cp`**, which would overwrite the dated copy. Build, import and `patch_edf_participation.py` go into one data PR: published alone, the build would show page totals that do not match the relationships. `check_b3_branch.py` does not apply to an import (it rejects new cards and relationships by design): that PR was checked with `work/agenti-2026-12-10-b/coordinatore/confronto_import.py` (not tracked) against `origin/main`.

What the fetcher does since 2026-12-10 (details in `reference/SCRIPTS.md`, *EDF raw data fetch*):

- A network or HTTP error is not an empty list: the call keeps its projects, gets `_projects_error` and keeps its old `_projects_fetched_at`. HTTP 429/5xx and network errors are retried.
- A known `ccm2Id`, `description` or `budget_overview` is never emptied; a missing `ccm2Id` is read from `data/topicDetails/<identifier>.json`.
- EDF 2021 projects are listed by the portal under hidden twin topics `<identifier>-2`. The fixed table `scripts/data/edf_twin_topics_2021.json` (one source per row) gives their ids; projects are stored under the public topic, the twin ids in `ccm2Id_projects`. A new twin topic goes into the table with its source (portal project document naming it in `topicAbbreviation`), never by probing id ranges from the fetcher.
- `--update` now re-checks every call without projects (any `status`), every call with `_projects_error` and every call whose `status` is a numeric code (the portal gives `''` or codes such as `31094502`, never words). A full fetch is still the reference for a refresh.
- HTTP transfer errors such as `IncompleteRead` count as a failed request (retried), they no longer stop the run without saving.
- `_fetch_report` is written only into a separate `--output` file; `rawdata/edf_calls.json` keeps its usual top-level keys.

> Before 2026-12-10 the fetcher wrote an empty project list when a request failed, emptied `ccm2Id` values in phase 1 and missed all 2021 projects (diagnosis: `work/agenti-2026-12-10/pisolo/VERDETTO.md`, `dotto2/REVISIONE.md`). Fetches made before that date may lack projects without saying so.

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
- (2026-12-10) A card whose `sources.edf` block differs only by `extracted_at` is left untouched: a history entry means the EDF data of that card changed. The entry keeps the previous block whole in `old`. Several PICs on one card give one block (identity fields of the primary PIC, amounts summed, projects, calls and coordinated projects counted once); the dry-run lists these cards. Details in `reference/SCRIPTS.md`.
- **PIC exceptions** (2026-12-10, rule of Nelson). When the identity review of the dry-run decides that a name match is wrong, or that a new PIC belongs to an existing card, add one row per PIC to `scripts/data/edf_pic_exceptions.json` (versioned) with `reason` and `source` (both are copied into the history entry of the card): `"action": "new_entity"` (new card, no name matching) or `"action": "assign", "db_id": "IN-NNNN"` (or `IV-NNNN`; existing, not retired). Then run the dry-run again and read the "PIC exceptions applied" lines. A PIC already in `edf_orgs.json` keeps its `db_id`: a row that contradicts it stops the script, nothing is written. The row goes in the same PR as the build it changes.

### Step 3 — Import project entities and relationships

```bash
# Dry-run: shows new EDF-NNNN entities + new edf_participation rels
# Also reports any PICs still missing from edf_orgs.json (should be 0 after Step 2)
# Without arguments it is a dry run (since 2026-12-11; --dry-run still accepted)
python3 scripts/import_edf_projects.py

# Apply (re-run safe: skips existing EDF-NNNN entities and duplicate rels)
python3 scripts/import_edf_projects.py --apply
```

Since 2026-12-10, rows of one project whose PICs lead to the same card (the same PIC twice, or two PICs of one card) make one relationship with the summed `eu_contribution`, rounded to cents; rows of one card with different roles, a row with an empty role (`""` or `null`; a row without the `role` key still counts as `participant`), or several rows of one card one of which has no numeric amount, make no relationship and print a `WARN` (read them: the relationship is then missing). New participants of projects already in the database get their relationship. Existing relationships and project cards are **not** updated by the import: that is the next step.

#### Step 3b — Update existing relationships and project fields

The import only creates. Amounts, roles and project fields (`status`, dates, budget, contribution, objective) that changed on the portal are brought in with `patch_edf_participation.py`, on the same raw file, in the same data PR as Step 2 and Step 3: published alone, the import leaves entity pages whose top figure (from `edf_orgs.json`) differs from the sum of their project shares (91 pages with the 2026-12-10 extraction, 1 after this step).

```bash
python3 scripts/patch_edf_participation.py --report /path/report.csv [--archive rawdata/edf_calls_YYYY-MM-DD.json]
# read the report: every change, and every REFUSED line
python3 scripts/patch_edf_participation.py --why "reason, in English" --apply
python3 scripts/validate.py
```

- It never creates or removes a relationship. A relationship with no row in the raw project is refused and stays as it is (case `IN-0775` → `EDF-0006`, decision of Nelson pending); so are rows of one card with different roles, a raw row with an empty role, several rows to sum one of which has no numeric amount, retired cards, projects absent from the raw file and empty raw values. Refusals are listed and the rest is applied; each one goes to Nelson.
- Values are compared and written as the import writes them (dates `YYYY-MM-DD`, project amounts and relationship amounts as numbers since PR #200 point 6, sums rounded to cents): a difference of format or whitespace only is not a change. A raw project amount that is not a number is refused. What counts as a number is the same in the import, in this tool and in `patch_edf_amounts.py` since 2026-12-12 (`scripts/edf_amounts.py`): ASCII digits with at most one decimal point, or a finite, non-negative JSON number; `"NaN"`, `"inf"`, `"1e6"`, `"-5"`, `" 5 "` or non-ASCII digits are not numbers (until then the import and this tool read them with `float()`).
- Each changed value gets a `history[]` entry on the card that holds it (`old`, `new`, raw file, md5, call, `_projects_fetched_at`, `--why`), and each changed card one `edf_participation_updated` validation entry. A second run prints "Nothing to do.".

#### Project amounts as numbers (one-off, PR #200 point 6)

`overall_budget` and `eu_contribution` of `sources.edf_project` were strings until PR #200; `validate.py` (check 13) now wants a number or `null`. The cards already in the database are converted once with `scripts/patch_edf_amounts.py` (it does not read the raw file: it converts the value on the card, same value checked with `Decimal`; `""` becomes `null`; anything else stops it with nothing written). Dry-run, then `--apply`, then `validate.py`; one `history[]` entry per converted field, no `validation[]` entry (a change of format only). The code (check 13, import, `patch_edf_participation.py`) and the converted data go into the same PR: with only one of the two `validate.py` fails.

### Step 4 — Patch objectives for any new project entities

```bash
# Adds sources.edf_project.objective to EDF-NNNN entities that lack it
# Skips entities that already have objective set — safe to re-run
# Without arguments it is a dry run; only --apply writes (since 2026-12-11)
python3 scripts/patch_edf_objectives.py
python3 scripts/patch_edf_objectives.py --apply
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
| `fetch_wikidata_websites.py` | `--dry-run` (`--db PATH` for a copy) | Prints P856 lookups without writing (SPARQL queries are still sent); skips retired cards (`entity_retired`) since 2026-12-09 |
| `audit_quality.py` | default (no `--apply`; `--db PATH` for a copy) | Prints audit report without writing |
| `import_classifications.py` | default (no `--apply`) | Prints the rows that stop and the md5 of the report; `--rapporto FILE` writes the report to read; `--apply` also requires `--rapporto-md5` |
| `clear_classifications.py` | default (no `--apply`) | Prints the cards whose judgement would be removed, with the old value, and the rows that stop |
| `merge_entities.py` | default (no `--apply`) | Previews the merge (history and validation of both cards, absorbed blocks, redirected relationships, PICs); `--apply` also requires `--why` and `--history-letta`. `dedup_entities.py --merge` is legacy: do not use it (see *Merging a duplicate entity*) |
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

Since 2026-11-12 merges are done with `scripts/merge_entities.py`. Do not use `dedup_entities.py --merge`: it deletes the loser card (see *Legacy (before 2026-11-12)* at the end of this section). Method and B3 cases: `reference/B3-METODO.md`. Command list: `reference/SCRIPTS.md`.

### When to merge, and when not

Merge two cards only when they describe **the same legal entity**: a name alias (ticker, former name, legal suffix), the same company imported twice from two sources, or the same body created once as a company (`IN-`) and once as an investor (`IV-`). Real examples: `IV-0617` ← `IV-0240` (Government of Canada, commit `356c25a`, PR #148) and `IV-0242` ← `IV-0840` (federal government of the United States, commit `f90ce79`, PR #149).

| Case | Action | Tool |
|---|---|---|
| Same legal entity: name alias (ticker, old name, legal suffix), or the same body as `IN-` and `IV-` | Merge | `merge_entities.py` |
| Share class, listing on another exchange, depositary receipt (A/B shares, GDR, A-share/H-share) | Keep separate and mark `share_class_variant`, unless **all** conditions of the share-class rule in `reference/B3-METODO.md` hold (approved by Nelson on 2026-11-12) | `add_validation.py --status share_class_variant` |
| Subsidiary or division, even if wholly owned | Keep separate. If it carries the parent's QID, remove it (`qid_removed`, see below); the group link is a `parte_di` relationship | `patch_qid_removed.py`, `add_parte_di.py` |
| A government and one of its ministries or agencies | Keep separate. A merge states that two cards are one entity; it is not the way to record who holds a stake (US government case, 2026-12-01) | none |

The script refuses some pairs by itself: two different `wikidata_id` values, a card that is already retired (`entity_retired` in its history), the same ID given twice.

### Choosing the winner

**Do not use the lower ID as the rule.** The winner is the card whose data already belong to the legal entity: its QID, its Crunchbase profile and its EDF PIC are those of that entity. Case 3 of the B3 pilot (IBM) shows why: the winner of the April 2026 patch was inverted because its Crunchbase profile was a wrong match (`reference/B3-METODO.md`). The score printed by `dedup_entities.py --list` counts how much data a card has; it does not say whether the data are right.

If the winner's name is wrong or less precise, correct it in the same merge with `--rename "New name"`. The script writes a `field_corrected` history entry with the old and the new name (Canada case: "Canadian Government" to "Government of Canada").

> **Dual-role note (IV-* loser merged into IN-* winner):** after this merge the IN-* card is the source of investment relationships; the script gives it the union of the two `roles` lists. As of 2026-05-14 the frontend (map, networks, search) handles this: `docs/index.html` renders both investors and portfolio in the detail panel; `docs/networks.html` assigns `kind='entity'` styling to IN-* investment sources; `docs/web/app.js` shows a Portfolio card and stat in the entity profile. Say in `--why` that the card has both roles.

### Procedure (one merge at a time)

```bash
# 1. Dry-run (the default: nothing is written)
python3 -I scripts/merge_entities.py WINNER LOSER --why "reason, in English"

# 2. Apply, after reading the dry-run
python3 -I scripts/merge_entities.py WINNER LOSER --why "reason, in English" [--rename "New name"] --history-letta --apply

# 3. Checks
python3 scripts/validate.py
python3 -I scripts/check_b3_branch.py
```

1. **Dry-run.** It prints every `history[]` and `validation[]` entry of both cards. Validation entries with one of these statuses are marked `<-- SEGNALE`: `qid_removed`, `cb_wrong_entity`, `accepted_duplicate`, `share_class_variant`, `retired`, `qid_nulled_duplicate`, `duplicate_wikidata_id`, `field_conflict`, `merged_from`, `confirmed_no_entry` (since 2026-12-12). After the report a line `SEGNALE: …` is printed (since 2026-12-12) when the loser has a `confirmed_no_entry` entry and the winner has a `wikidata_id` after the merge (its own or the loser's), and when the winner has a `confirmed_no_entry` entry and receives the loser's QID. Then it prints what would be absorbed, how many history and validation entries would be copied to the winner, and the PICs of `docs/data/edf_orgs.json` to reassign.
2. **Read the history and validation of both cards in full** (rule of Nelson, 2026-11-12). A signal does not stop the merge, but `--why` must explain it.
3. **Write `--why` in English** with what was read: why the two cards are the same entity, which primary source was reopened, what the history and validation show. The text goes into the `dedup_decision` entry of the winner and into the `entity_retired` and `retired` entries of the loser.
4. **Conflicts.** The script stops with exit code 2 and lists them. Solve them and run the dry-run again:
   - two relationships with the same key after the redirect (source, target, type, `classe`, `role_code`) but different content: for each pair give `--prefer-winner SOURCE:TARGET` (keeps the winner's relationship; the loser's goes to `preserved.relationships_conflicting_dropped`) or `--prefer-loser SOURCE:TARGET` (the winner's relationship takes the loser's content; the old content goes to `preserved.relationships_conflicting_replaced` and to the relationship's own history). Use the IDs after the merge (the winner's ID). Both options can be repeated. The same pair in both options, or a pair that is not in conflict, is an error;
   - a relationship between loser and winner, which would point from the winner to itself: `--drop-self-loop SOURCE:TARGET`, with the IDs before the merge. The relationship is removed and kept in `preserved.self_loop_dropped`. A pair that would not become a self-loop is an error;
   - current `parte_di` links that would form a cycle after the merge: no option; close one of the links first.

   Relationships identical to one of the winner (same key, same content apart from `id`, `created_at` and `history`) need no option: they are removed and kept in `preserved.relationships_dropped`.
5. **Apply** with `--history-letta --apply`. The script refuses `--apply` without `--why` or without `--history-letta`.
6. **Check:** `validate.py` must pass. `check_b3_branch.py` compares the working tree with `origin/main` (`--base` for another reference): every changed card must be a new retired card, its canonical card, or a card with a new `qid_removed`, `relationships_removed` or `cb_wrong_entity` entry (for `cb_wrong_entity`: `sources.crunchbase` goes from a block to `null`, the old block is kept whole in one new `history[]` entry and its URL in `cb_url_removed`, as `patch_clear_crunchbase.py` writes them; it may then be set to another profile by `patch_set_crunchbase.py`, with its own `history[]` entry and a new `crunchbase_enriched` entry; on a canonical card only its own `cb_wrong_entity` entries are checked, not those copied by the merge, and a block set afterwards is not checked), a card where a QID was set (a new `history[]` entry `wikidata_id` from `null` to the QID, `search_missing_qids.py --apply`; the `sources.wikidata` block is optional and, if written, only by `enrich_wikidata.py`: the check looks at the `history[]` entries, not at the content of the block), or a card with a new `infonodes_field_removed` or `infonodes_field_set` entry (`patch_clear_infonodes.py`, `patch_set_infonodes.py`; every changed field of `sources.infonodes` has its own `history[]` entry; not checked on canonical cards, where the merge copies fields without such entries); since 2026-12-13 also: a card renamed by `patch_rename_entity.py` (each new `field_corrected` entry on `name` starts from the name of that moment and has its `confirmed` entry "Name corrected: 'old' -> 'new'."), a card whose `sources.wikidata` goes from `null` to a block written by `enrich_wikidata.py` with its `wikidata_id` unchanged (one `history[]` entry and one `wikidata_enriched` entry with that QID and the block's label; a replaced block is refused), or a card with one new `confirmed_no_entry` entry from `add_validation.py` and no other change, on a card without `wikidata_id` that is not an `edf_project` card; these three cases are refused on a card that is retired in the base). A `wikidata_id` may change only as the new `history[]` entries record it: a removed QID needs its `qid_removed` entry, a new QID its own entry (a `qid_removed` entry does not justify a new QID). A relationship removed without an equivalent must be kept, identical, in a new `history[]` entry of that card; history and validation are append-only; no relationship points to a retired card; no `edf_orgs.json` PIC points to a retired card.
7. **SEC tables (B5).** If the loser is named in the matching tables of `work/b5-release1/` (for example `proposta-gestori.csv`), point the row to the winner in a separate commit and run the dry-run of `import_sec_ownership.py`: the import blocks a row whose holder or company is a retired card. Example: commit `0990f84` (row E0099 moved from `IV-0840` to `IV-0242`).
8. **Commit:** one commit per merge, with `database.json` (and `edf_orgs.json` if the script changed it).

To try a merge on copies, give `--db PATH` and `--edf-orgs PATH` (`check_b3_branch.py` accepts the same two options).

### What the script writes

On the **winner**:
- `wikidata_id`: the loser's QID, if the winner has none;
- `sources.ishares`: the loser's entries that are not already there (same ETF, ticker and source file);
- other `sources` blocks: a block the winner lacks is copied; a different block stays on the winner and the loser's is kept in `preserved`. Two exceptions: an EDF block with the same PIC keeps the version with the later `extracted_at`; two Crunchbase blocks with different `profile_url` keep the winner's, and the dry-run prints a warning ("ATTENZIONE crunchbase … DA DECIDERE a mano") to decide by hand;
- `sources.infonodes`: field by field; an empty field takes the loser's value, a different value is kept in `preserved`. Since 2026-12-20, when `investor_category` or `defence_tech` differ, the winner's value stays and the dry-run prints a line "DA DECIDERE a mano": decide which judgement holds before the merge, say it in `--why`, and align both rows of the sheet. A field that the winner cannot have is not copied (`defence_tech` on a card that is not an `IN-` company, `investor_category` on a card that is not `IV-` or `IN-`): same line, value kept in `preserved`. Since 2026-12-22 the same line is printed when one of the two fields is `null` (judgement withdrawn) on one card and has a value on the other: the value stays as before (the winner's, or the loser's copied onto an empty winner), so decide whether the withdrawal or the judgement holds before the merge. A field absent on one card and `null` on the other gives no line (for the tools they are the same);
- `roles`: union of both cards;
- `history[]`: the loser's entries, except `entity_retired`, each with `from_entity`; then the `field_corrected` entry if `--rename` was given; then one `dedup_decision` entry (`note` with `--why`, `absorbed`, `loser_name`, `preserved`);
- `validation[]`: the loser's entries whose status the winner does not have yet, except `retired`, each with `from_entity`; then one `merged_from` entry. Since 2026-12-12 a loser's `confirmed_no_entry` entry (no Wikidata element) is not copied when the winner has a `wikidata_id` after the merge (its own or adopted from the loser): copied, it would state something false on the winner. It stays on the retired loser and, as a copy, in `preserved.loser_no_entry_entries_not_copied` of the `dedup_decision` entry, like the retirement entries; nothing is lost and no entry is removed or rewritten. Without a QID after the merge the entry is copied as before (same entity, the search holds for the winner too). A `confirmed_no_entry` entry of the winner itself stays when it receives the loser's QID (validation is append-only; the dry-run prints a `SEGNALE:` line, explain it in `--why`). Test: `scripts/checks/test_merge_entities.py`;
- relationships: those of the loser are redirected to the winner, each with a new entry in its own `history`.

On the **loser**, which stays in the database as a retired card: name, `wikidata_id`, `sources` and old entries are unchanged (one later exception: a QID that had been removed from the card before the merge and set again by mistake, see *QID set again on a retired card* below). The script appends a history entry `action: entity_retired` and a validation entry `status: retired`, both with `canonical` = winner and the reason. After the merge no relationship points to the loser.

In `docs/data/edf_orgs.json` every PIC whose `db_id` is the loser is set to the winner. No manual step is needed. If the file does not exist at the given path, this step is skipped without a message.

The script also sets `_updated` to the day of the run.

> **Known limits (checked in the code of `merge_entities.py` on 2026-12-02):**
> - Retirement entries: since PR #144 (commit `0975178`) the loser's `retired` validation entries and `entity_retired` history entries are no longer copied to the winner; copies are kept in `preserved.loser_retirement_entries`. The case of `IV-0617` (PR #140, closed unmerged) does not happen again.
> - The older April 2026 marker `action: retire` is not a retirement for the script. A card with only that marker counts as active, and the entry is copied into the winner's history with `from_entity` (example: `IV-0617`, commit `356c25a`). A filter for it was not added (2026-11-30).
> - A loser validation entry whose status the winner already has is not copied: it stays only on the retired card.
> - The fixed texts written by the script are in Italian (the `dedup_decision` note "Unita … Motivo:", the `entity_retired` note, the `field_corrected` note, the `absorbed` list), while principle 8 asks for English. Only the `--why` part is in English. Entries are append-only and are not rewritten.

### Commit message

Title as in *Commit message formats* (Entity deduplication, merge). Body as in commits `356c25a` and `f90ce79`:

```
Reason: <why the two cards are the same entity; source reopened; what history and validation showed>
Absorbed: <from the dry-run report: blocks, history entries, relationships moved or removed, PICs>
Validation: validate.py PASSED (N entities, N relationships);
check_b3_branch.py passed (N retired card, N canonical).
```

### Removing a wrong QID instead of merging

For `qid_removed` actions (subsidiaries with wrong parent QID), the `wikidata_id` history entry must state:
- The old QID and its Wikidata label
- Why the entity got it (CB name-match propagation, QID pipeline false positive, etc.)
- What the entity actually is (national subsidiary, product division, etc.)
- Whether a correct QID may exist (run QID pipeline to find it)
- **Parent / group (rule of 2026-11-15):** when the entity is a subsidiary, the text names the legal parent as found in the source (name and registry number). The ID of a database card is written as the parent only if that card is the legal parent; if the card that keeps the QID is something else (a sibling, a division, another country), the text says only "the QID stays on IN-NNNN". The structured form (`parte_di` relationship, S6, model fixed on 2026-11-16) is added case by case with `scripts/add_parte_di.py` (see *Group links* above); until a link is written there, the group link exists only in this text. A subsidiary is **not** a duplicate: do not merge it into its parent.

A `sources.wikidata` block with no label (`label: null` on 56 active cards with a QID on 2026-12-10, e.g. `IN-0728`) made `patch_qid_removed.py` stop with a `TypeError` before writing, until 2026-12-10. The normal path now works as for any other card: it never compares `--label` with the block, so take the label from Wikidata. `--retired-duplicate` compares it with the canonical card's block; `--orphan-wikidata-block` refuses a block without a label.

#### QID set again on a retired card (2026-12-10)

`patch_qid_removed.py` refuses retired cards. The only exception is `--retired-duplicate`, for a retired card whose QID had been removed (history `null_wikidata_id` or `wikidata_id` to `null`, or a `qid_removed` / `qid_nulled_duplicate` entry), was set again after the removal without a later `qid_restored` entry, and is the QID of its active canonical card. Cases: `IN-0287`, `IN-0366`, `IN-0401`, `IN-1014`, `IN-1253`, where the QID removed on 2026-04-23 was put back on 2026-06-18 by `search_missing_qids.py --apply` (an older `accepted` candidate), before the cards were retired. A QID that the merge left on the retired card, with no earlier removal, stays: the script stops.

```bash
python3 -I scripts/patch_qid_removed.py RETIRED QID --retired-duplicate --label "Wikidata label" \
    --is "what the card is" --why "why it had the QID, in English" [--evidence "..."] [--weak-point "..."]
# read the dry-run (history and validation of the card are printed), then add --history-letta --apply
python3 scripts/validate.py
python3 -I scripts/check_b3_branch.py
```

The script sets `wikidata_id` to `null`, appends a `history[]` entry (field `wikidata_id`, old QID, new `null`, with the dates of the removal and of the second setting and the canonical card that keeps the QID) and a `qid_removed` entry with `retired_duplicate: true` and `qid_kept_on`, and marks the candidate `rejected` in `work/qid_candidates.json`. Name, `sources` (the `sources.wikidata` block too) and the other fields of the retired card do not change: it is not combined with `--clear-wikidata-block` or `--orphan-wikidata-block`. Most pages drop retired cards when they load the data (`docs/web/app.js`, `index.html`, `networks.html`, `key-figures.html`); `docs/reports/countries/index.html` does not, so its "entities with Wikidata QID" tile goes down for the countries of the five cards (on the data of 2026-12-10: Australia 71.1% to 66.7%, Brazil 80.0% to 73.3%, Italy 25.7% to 24.8%, Sweden 34.9% to 33.3%). The canonical cards keep their QID. A `--label` different from the label of the card's `sources.wikidata` block is refused, as with `--orphan-wikidata-block`. When that block has no label (`label: null`, or no block), the `--label` is checked against the label of the canonical card's block (same QID); if that has no label either, the script stops (2026-12-10). `check_b3_branch.py` accepts the card as a `qid_removed` case. Commit format as *Entity deduplication (QID removal)*, one commit per card.

### Legacy (before 2026-11-12)

Until 2026-11-12 merges were done with `scripts/dedup_entities.py --merge WINNER LOSER [--dry-run]`. That script removes the loser from `entities`, copies only the blocks the winner lacks, does not update `edf_orgs.json` (a manual step did it) and does not ask for the history to be read. The April 2026 merges recorded in the old *Retired IDs* table date from that period (see *ID retirement*). Do not use `--merge` any more.

`python3 scripts/dedup_entities.py --list` is read-only and still lists the QIDs shared by two or more cards, with a data score and a tag for each group. It also lists retired cards, and the commands it prints use `--merge`: do not run them.

The full text of this section before 2026-12-02 (winner by data score with tiebreakers, the old procedure with the manual `edf_orgs.json` step, the manual `dedup_decision` entry) is in git: `git show aeed9fd:reference/UPDATE_PROTOCOL.md`, lines 382-446.

---

## ID retirement

A retired entity is the loser of a merge. It stays in `docs/data/database.json` with its original content and carries a `history[]` entry with `action: "entity_retired"` and a `validation[]` entry with `status: "retired"`; both name the winner in `canonical` (`null` when there is none). `merge_entities.py` writes both. The reason for each merge is in the `note` of the `entity_retired` entry and in the `dedup_decision` entry of the winner.

The list of retired entities is the data. Print it with:

```bash
python3 -I scripts/list_retired.py             # one tab-separated row per retired entity
python3 -I scripts/list_retired.py --markdown  # the same as a markdown table
```

Columns: retired ID, winner ID, retired name, winner name today, date and author of the `entity_retired` entry. The script counts only `entity_retired`: the older April 2026 marker `action: "retire"` is not a retirement (see *Known limits* above).

Until 2026-12-02 this section held a hand-written table of retired IDs. It did not match the data (on 2026-11-29, 7 of its 34 rows matched a retired entity and its winner, and 36 retired entities were missing from it), so it was replaced by the command. Rows of that table (written 2026-04-01/2026-04-15) that are not retired entities today: the merges of 2026-04-15 were made with `dedup_entities.py`, which deleted the loser, and were lost on 2026-04-23 when merge `209f788` kept the other branch's `database.json`; the `IV-` IDs of that table were renumbered on 2026-04-22 and now belong to other investors (the dual-role merges were redone on 2026-11-15 with the new IDs). Not merged by decision: IN-0473, IN-0502, IN-0784, IN-1168 (separate national companies), IN-0897, IN-1118 (subsidiaries), IN-0151 (`share_class_variant`). Merged in the opposite direction: Fortescue, Arafura, Indra, Alphabet, Meta (IN-1310 into IN-0228, 2026-11-30). Still open: IN-1335/IN-1150 (TKMS). The old table is in git history: `git show 0fe8885:reference/UPDATE_PROTOCOL.md`.
