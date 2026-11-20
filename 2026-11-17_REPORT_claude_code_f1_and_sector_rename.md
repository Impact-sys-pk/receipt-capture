# Report: push, F1 settled, and trade renamed to sector

Claude Code, 2026-11-17, from `PROMPT_claude_code_2026-11-17_push_f1_test_and_sector_rename.md`.
Uncommitted, like the work it describes. Times are GMT.

## 1. Push

**One commit pushed**: `5b36905`, `aa211c7..5b36905`, fast-forward, dry run first, no `--force`.
Counted with `git log origin/feat/console-phase0..HEAD` before pushing.

## 2. F1: did the capital sentence move Sodium's code?

**Your ruled-out cause, checked.** `git log --since=2026-11-01 -- worker/categorisation/receipt_accounts.csv`
returns nothing. The file's last change is `fbaad82`, 2026-09-05. `RECEIPT_ACCOUNTS_PATH` in
`worker/categorisation/receipt_accounts.py` points at that file, and `git status` shows nothing
uncommitted under `worker/categorisation/`. So the account list is the same as on 2026-11-13.

**How the calls were made.** Scratch script, not in the repository:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\8df03e8f-847d-401e-a83b-c07469906d4d\scratchpad\f1_probe.py`.

- The stored extraction `300eec58-8d7c-4c8b-b059-cd26df857373`, read-only. It is the same
  extraction the saved categorisation of 2026-11-13 was made from: I read both rows.
- Supplier `Sodium`, gross 21.06, no line items, client `Client_006`.
- Each call goes through `CategorisationEngine._ai_suggest()`.
- For the "without" calls, a wrapper removed the capital sentence from the message before sending.
  It asserted that the sentence was found exactly once, and absent afterwards.
- Model `gpt-4o`, temperature 0, seed 20260912, the engine's own constants. Nothing was written.

**All six codes:**

| # | Prompt | Code | Name | Capital? | Fingerprint | Input tokens |
|---|---|---|---|---|---|---|
| 1 | with the sentence | 5001 | Materials and consumables | no | fp_315007f291 | 1,117 |
| 2 | with the sentence | 5001 | Materials and consumables | no | fp_315007f291 | 1,117 |
| 3 | with the sentence | 5001 | Materials and consumables | no | fp_315007f291 | 1,117 |
| 4 | without | 5001 | Materials and consumables | no | fp_315007f291 | 1,063 |
| 5 | without | 5001 | Materials and consumables | no | fp_315007f291 | 1,063 |
| 6 | without | 5001 | Materials and consumables | no | fp_315007f291 | 1,063 |

**How I read it.**

- **Neither of the brief's two readings fits.** Each group agrees with itself, and the two groups
  agree with each other.
- **So the sentence did not move it, and the model did not vary between identical calls today.**
  F1's premise, that item 55's sentence moved the code, does not hold.
- **The move from 7601 on 2026-11-13 to 5001 today is still unexplained.** Two causes are not ruled
  out, and I have not tested either:
  - The capital field in the reply's schema. Item 55 added `looks_capital` to `AiAccountSuggestion`,
    and the brief's method kept it in both groups.
  - A change on OpenAI's side between the two dates. The 2026-11-13 call recorded no fingerprint to
    compare against.
- **Settling it means calling with the engine as it was before `aa211c7`.** That is more calls, and
  I have not made them.

**Measured on the way: the capital sentence costs 54 input tokens per call** (1,117 against
1,063). The item 55 report's estimate of "about 100" was mine and too high for the sentence alone.
The schema field's share is not measured.

**Cost:** 6 calls, 6,540 input and 114 output tokens. At gpt-4o's list price, $2.50 and $10.00
per million (https://developers.openai.com/api/docs/pricing, read 2026-11-17), that is **about
$0.018**.

## 3. Item 40: trade renamed to sector, pipeline half

### What was there before, counted at `HEAD` (`5b36905`)

**Method.** A script read every tracked `.py` file outside `archive/` with `git show HEAD:`, and
counted three patterns:
- `trade`, as a word (letters not allowed either side, so `UNSPECIFIED_TRADE` counts and
  `Trader` does not);
- `business_type`, any case;
- `sector`, as a word.

The script is
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\8df03e8f-847d-401e-a83b-c07469906d4d\scratchpad\count_words.py`.

**Production Python, 15 files: trade 67, business_type 85, sector 25.**

| File | trade | business_type | sector |
|---|---|---|---|
| app.py | 5 | 2 | 0 |
| config.py | 11 | 2 | 6 |
| probe_extract.py | 2 | 1 | 0 |
| probe_layer5.py | 6 | 1 | 0 |
| retroactive_categorise.py | 3 | 4 | 0 |
| schema_info.py | 0 | 0 | 1 |
| worker/categorisation/engine.py | 2 | 27 | 0 |
| worker/database/repository.py | 12 | 22 | 13 |
| worker/database/schema.py | 2 | 3 | 1 |
| worker/extraction_pipeline.py | 4 | 2 | 0 |
| worker/logging_setup.py | 1 | 0 | 0 |
| worker/receipt_rules.py | 4 | 0 | 2 |
| worker/resolution/service.py | 8 | 21 | 0 |
| worker/supplier_mappings.py | 7 | 0 | 0 |
| worker/vat_rates.py | 0 | 0 | 2 |

**Tests, 46 files: trade 108, business_type 65, sector 31.** The full per-file list is the
script's output. The largest:

| File | trade | business_type | sector |
|---|---|---|---|
| test_receipt_rules.py | 21 | 6 | 24 |
| test_firm_vendor_writer.py | 3 | 18 | 0 |
| test_layer_two_row.py | 5 | 15 | 0 |
| test_firm_pool_disagreement.py | 7 | 0 | 0 |
| test_rule_mapping_events.py | 6 | 2 | 6 |
| test_unspecified_trade.py | 5 | 0 | 0 |
| resolution_fixtures.py, test_category_hold.py, test_vendor_lookup_by_name.py | 5 each | 2, 1, 3 | 0 |

Twenty-eight test files held only a client fixture written as `"trade": "UNSPECIFIED"`, once to
three times each.

**The schema.**
- `worker/database/schema.py`: `categorisations_firm_vendors.business_type`, its `UNIQUE(business_type, vendor_key, vendor_name)`, `idx_firm_vendor_key` on `(business_type, vendor_key)`, `categorisations.trade`, and one comment.
- **The live database matches**, read read-only today:
  - `categorisations.trade`: 131 rows, all `UNSPECIFIED`.
  - `categorisations_firm_vendors.business_type`: 9 rows, all `UNSPECIFIED`.
  - The index is on `business_type`.

**JSON the pipeline writes.** One place only: `rule_mapping_events.before_json` and `after_json`,
which hold a firm pool row as `dict(row)`, so its column name became a JSON key.
- Live: no such row exists. The table holds 2 rows, both scope `client`.
- No published file carries the key: not the items, the sidecars, the rules file or the supplier
  mappings file. `payload_for()` in `worker/receipt_rules.py` reads the sector to choose rules and
  does not publish it.

**The client registry, checked as the brief asked.**
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\clients.json`, read only:
- six records;
- `Client_001`, `003`, `004` and `005` carry `trade: "UNSPECIFIED"`;
- `Client_006` and `007` carry neither key;
- none carries `sector` yet.

That matches the brief.

**What is not this concept and was left alone:**

| Where | What |
|---|---|
| worker/logging_setup.py:5, tests/test_logging_setup.py:5 | "trade-off" |
| worker/extraction_pipeline.py:172, tests/test_reference_veto_removed.py:17, tests/test_step10f_duplicates.py:1091 | "the trade, accepted by Paul", meaning a trade-off |
| app.py:282, tests/test_capture_report.py:923, tests/test_discard_sidecar_and_cli.py:9, tests/test_step10d_pipeline.py:47, 48, 171, 178, 464, 469 | "Sole Trader", a client name |
| tests/chart_fixtures.py:68, tests/test_chart_bundle.py:41 | `sole_trader`, an entity type |
| worker/vat_rates.py:55, 139, tests/test_vat_rates.py:135 | "temporary sector relief", a VAT term |
| `worker/categorisation/receipt_accounts.csv`:55, two `Test Receipts/` CSVs | "trade bodies", "Trade Debtors" |

**Two counting mistakes I caught.** My first enumeration used `git grep -c -w`, which misses
`UNSPECIFIED_TRADE` because `_` is a word character. I replaced it with the script above.

### What changed

**The registry read, `config.load_clients()`.**
- New constants: `SECTOR_FIELD = "sector"` and `LEGACY_SECTOR_FIELD = "trade"`. The second is the
  one deliberate fallback the brief allows.
- If the record has the key `sector`, its value is used. Otherwise the old key is used. If the
  result is empty, it becomes `UNSPECIFIED_SECTOR`.
- **Presence decides, the same as Desktop.** I read `IntelliBooks-Desktop-v3.html`: it takes
  `trade` only `if(out.sector===undefined && typeof rec.trade!=="undefined")`. A record with
  `sector: null` beside an old `trade` value therefore reads as unspecified in both products.
- **The old key is removed from the loaded record**, so nothing downstream can read it.
  `clients.json` is never written; a test compares its bytes before and after loading.

**Renamed to `sector`:**
- `config.UNSPECIFIED_TRADE` → `UNSPECIFIED_SECTOR`.
- The engine's `categorise()` and `_first_matching_rule()` parameters, and the
  `CategorisationResult` field.
- `ResolutionView.business_type`. Nothing serialises it: I checked both CLIs that use the view.
- Every repository parameter and SQL column reference.
- `save_categorisation()`'s `trade` parameter.
- Every caller: `app.py`, `extraction_pipeline.py`, `resolution/service.py`, `receipt_rules.py`,
  `supplier_mappings.py`, `retroactive_categorise.py` and both probe scripts.
- The log line `"{sector} client of this firm"` in `service.py`, which was the only log field.
- The schema: both columns, the UNIQUE key and the index.
- Every test, and `tests/test_unspecified_trade.py` → `tests/test_unspecified_sector.py` by `git mv`.

**How:** a regex sweep over tracked Python, 320 substitutions in 55 files. It skipped lines holding
"trade-off" or "the trade, accepted". I then read the whole diff. It made seven results I fixed
by hand:

1. `config.py`'s history comment came out as "what the CSV called sector". Rewritten, old wording
   struck.
2. `repository.py`, `save_categorisation()`'s docstring: the history became "renames the column
   `categorisations.sector` to `sector`". Rewritten, old wording struck.
3. `repository.py`, `get_client_rules()`: `sector = sector if sector and ...`. The local is now
   `rule_sector`.
4. `engine.py`: "It was sector until 2026-09-04" became "It was the client's sector until
   2026-09-04".
5. `tests/test_step10d_pipeline.py`: `assertIn("sector")` beside `assertNotIn("sector")`, which is
   a contradiction. The second is replaced by a struck note pointing at `tests/test_sector_name.py`.
6. Three tautologies in test prose ("sector for a sector", "the `sector` ... which is the
   `sector`"), and one continuation line left misaligned.
7. `schema.py`: two column lines lost their alignment.

**Struck wording, a judgement call to check.** Where history prose named the old words, I struck
it and paraphrased it without them. The repository's convention keeps the original wording struck.
Requirement 5 says no code may say the old words. I chose requirement 5 for the code and the strike
for the trail. `config.py:636-638` still holds the original words, struck, inside a comment. If
you want the original wording back everywhere, it is in `git show HEAD`.

**The migration, `migrate_2026_11_17_sector.py`.**
- Modelled on `migrate_2026_09_12_line_items.py`: dry run by default, `--write` to act, `--db` to
  rehearse on a copy, its own backup beside the database first.
- Two `ALTER TABLE ... RENAME COLUMN` statements. SQLite moves the values, the UNIQUE key and the
  index with each one.
- After writing it checks rather than trusts: row counts, values column by column against a
  snapshot taken before, the old names gone and the index on `sector`.
- It refuses a table that has both names or neither.
- It is idempotent.
- `rule_mapping_events` JSON is deliberately not rewritten. Its docstring says why.

**Proved by querying a copy of the live database, before and after.** The copy was made with
SQLite's backup API from a read-only connection, so it includes anything still in the WAL file.

| | Before | After |
|---|---|---|
| categorisations | `trade`, 131 rows, all UNSPECIFIED | `sector`, 131 rows, all UNSPECIFIED |
| categorisations_firm_vendors | `business_type`, 9 rows, all UNSPECIFIED | `sector`, 9 rows, all UNSPECIFIED |
| idx_firm_vendor_key | business_type, vendor_key | sector, vendor_key |
| tables / receipts | 13 / 100 | 13 / 100 |
| `schema_drift_message()` | missing `categorisations.sector`, `categorisations_firm_vendors.sector` | None |

The dry run changed nothing. `--write` reported "values identical" on both tables. A second
`--write` said "Nothing to do". The script is
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\8df03e8f-847d-401e-a83b-c07469906d4d\scratchpad\rehearse_sector.py`.

**The live database is untouched.** Running the migration on it is yours.

**Order for Paul, and the pipeline stops you getting it wrong:**
1. Pull this commit.
2. Close the pipeline window.
3. Run `.\.venv\Scripts\python.exe migrate_2026_11_17_sector.py`, then the same with `--write`.
4. Start `IntelliBooks.bat`.

If you start it before step 3, it refuses with the drift message and does nothing. That refusal
is `app.py`'s existing drift check, and the rehearsal shows the message it prints.

### Red before green

`tests/test_sector_name.py` was written first, with 19 tests. Against the old code: **17 failed,
6 passed.**

- The failures included `AttributeError: module 'config' has no attribute 'UNSPECIFIED_SECTOR'`.
- Also `KeyError: 'sector'` where only `trade` was present.
- Also `'trade' unexpectedly found` on the loaded record.
- The index test failed with `['business_type', 'vendor_key'] != ['sector', 'vendor_key']`.
- The two source sweeps failed, and the migration tests failed because the script did not exist.

**Three of the six that passed did so for a real reason.** `load_clients()` already passed every
key through, so a record carrying `sector` already read as `sector`. The same holds for "sector
wins over trade", and loading never wrote the file. They pin behaviour and were never going to go
red.

**One passed for the wrong reason, and I fixed it.** My first migration test built the old tables
by hand with few columns. "Before the migration there is drift" then passed because of the missing
columns, and its pair could never pass. I now build the old shape from `schema.SCHEMA_SQL` with the
two columns renamed back, so there is no second definition of the schema.

**The source guards walk the syntax tree.** They check identifiers, arguments, keywords and
non-docstring strings, and never prose. Exceptions:
- `config.py`, which holds the string `"trade"` exactly once (asserted);
- the `migrate_*.py` scripts;
- `tests/test_sector_name.py` itself.

**Suite:** 1987 passed, 2 skipped, 1667 subtests. The first full run had one failure, mine:
`tests/test_test_firm_id.py` caught my test using the production firm id `FIRM001`. Changed to
`TESTFIRM001`, then green.

**Committed as `b7dd500`**, 57 files with named paths only. No document went in, and the other
session's staged handover rename is untouched. **Not pushed**, as the brief says. Suite after the
commit: **1987 passed, 2 skipped, 1668 subtests**. The one extra subtest is the tracked-file
guards seeing the two new files, which is why the run after the commit is the one that counts.

### Mutations

**Eight mutations, all caught.** They ran through `tests/mutation_harness.py` from
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\8df03e8f-847d-401e-a83b-c07469906d4d\scratchpad\mut_sector.py`.
- Each anchor matched once and changed one place, and each printed its diff.
- Each ran the whole suite.
- Each target was restored byte for byte.

| Mutation | Caught by |
|---|---|
| The old key is never read | `test_the_old_key_is_read_where_sector_is_absent` |
| Truthiness instead of presence | `test_a_sector_key_that_is_present_and_empty_still_wins`, both subtests |
| The old key is left on the loaded record | `test_the_loaded_record_does_not_carry_the_old_key` |
| No UNSPECIFIED default | `test_neither_key_gives_unspecified`, and both subtests above |
| The migration skips the firm pool | `test_write_renames_both_and_keeps_every_value`, `test_after_it_the_schema_reports_no_drift` |
| The migration takes no backup | `test_it_takes_a_backup_before_writing` |
| The migration writes on a dry run | `test_a_dry_run_changes_nothing` |
| A sector rule answers for UNSPECIFIED (`rule_sector` → `sector`) | `tests/test_receipt_rules.py::test_a_sector_rule_never_answers_for_unspecified` |

The last one checks the one hand-made logic change in the sweep, the `rule_sector` local. The
existing rule test still guards it.

## Flags

**F1, from part 2: the remaining cause is untested.** If you want Sodium's 7601-to-5001 move
explained, the next step is three calls with the reply schema as it was before `aa211c7`. Whether
Sodium belongs on 7561 is yours, as the brief says.

**F2. The documents still say `trade` and `business_type`.** Live, non-archive documents:
- `CATEGORISATION.md` 10;
- `CLAUDE.md` 4;
- `RECEIPT_CAPTURE_GUIDE.md` 5;
- `2026-07-25_CONSOLE_DESIGN.md` 70;
- `2026-07-25_BUILD_STATUS.md` 15;
- `EMAIL_PROCESSING_MICROSTEPS.md` 14;
- a few others.

These counts are lines, from a case-insensitive `git grep -c` that also matches "Sole Trader" and
"trade-off", so they overstate the concept. They show where to look, and they are not a measure. The brief scoped me to Python, the schema and JSON. Two
of these files are the consultant session's, and several have uncommitted changes from another
session. **Fix:** a sweep of the live documents' present-tense text, with dated history left
alone. That is yours to assign.

**F3. The drift message gives the wrong fix for a rename.** It ends "Send this line on and the
columns will be added" (`worker/database/schema.py:565`). For this change, adding a `sector` column
beside `trade` would leave every existing row's value behind, and the pipeline would then start.
**Fix:** one sentence in the message saying a missing column may be a rename and needs its
migration. It is small, but it changes the operator-facing wording, so I have not touched it.

**F4. The two `migrate_*` scripts from September are outside the guard.** They are dated history
and the guard skips every `migrate_*.py`. Nothing in them names this concept today: `git grep`
found no hit. If one is ever edited, the guard will not see it.

## My mistakes

1. The first enumeration's `-w` missed `UNSPECIFIED_TRADE`, as above.
2. The sweep produced the seven results listed above, including one contradictory assertion. All
   were found by reading the diff, before any test ran.
3. The first migration test passed one assertion for the wrong reason, as above.
4. My new test used the production firm id, and an existing guard caught it.
5. **In part 2, the item 55 report's "about 100 tokens" was an overestimate.** The sentence
   measures 54.

## Confidence

- **High** that the pipeline reads `sector`, falls back to `trade` only when `sector` is absent,
  and says neither old word in code. The tree-walking guard enforces it, and each behaviour has a
  test that a mutation breaks.
- **High** that the migration keeps every value. It was proved on a copy of the live database by
  query before and after, rather than by reading it.
- **Medium** that I found every place prose describes this concept in the present tense. The guard
  deliberately does not read prose, and I fixed the prose by reading the diff, which is a human
  check.
- **High** on part 2's six results. They are printed from the calls' own replies.
