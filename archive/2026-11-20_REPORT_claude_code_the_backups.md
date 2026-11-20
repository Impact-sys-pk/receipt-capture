# Report: an opening position with no bank line, and the rest of the root

Written 2026-11-20 at 13:29 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-20_the_backups_and_the_opening_position.md`. Clock read with `date`, which
prints `GMTST`, so Europe/London.

- Nothing is pushed.
- Nothing is marked in `2026-07-25_BUILD_STATUS.md`.
- Nothing outside `C:\LastingImpact\receipt_capture` was touched. In its subfolders, only `archive\`
  was written, by the moves in part 3.

**The other session's staged rename is still staged and is in none of my commits.**
`2026-11-14_HANDOVER_consultant_session.md -> archive/...`. Every commit was made by explicit path.

## Part 1. An opening position with no bank line, `355d4c2`

**What changed in `generate_beancount.py`:**

- A transaction carrying `openingBalance` is accepted when every line is a category line and it has
  at least one.
- The existing check that lines sum to nil still applies to it, unchanged.
- Every other transaction must still have its bank line.
- The module docstring says so.

**Tests, in `tests\test_beancount_generator.py`.** An accruals account, `2109`, was added to the
fixture chart, along with Paul's example: an opening accrual of 120.00, debit `7301` and credit `2109`.

- `test_an_opening_position_with_no_bank_line_is_accepted`: Beancount shows
  `Expenses:7301-FuelAndOil 120.00` and `Liabilities:2109-Accruals -120.00`.
- `test_an_opening_position_with_no_bank_line_that_does_not_balance_is_refused`: refused with "not nil".
- `test_any_other_transaction_with_no_bank_line_is_still_refused`: covers `openingBalance` false and
  `openingBalance` absent.
- `test_an_opening_position_with_no_lines_at_all_is_refused`: my addition. An opening position with
  no lines sums to nil trivially, and it describes nothing.

**Red before green.** Against the unchanged generator: **2 failed, 27 passed**. The two were the
accepted case, refused "not in the lines shape", and the unbalanced case, refused for that reason
rather than "not nil". The other two new tests passed, as they should: they guard behaviour that must
not change, and the mutations below show they discriminate. After the change: **29 passed**.

**Mutations,** each run against the whole suite with `tests\mutation_harness.py`. Each changed one
place, and the file was restored byte for byte afterwards. Every failure came from the new tests only.

| Mutation | Tests that caught it |
|---|---|
| O1, any transaction may lack a bank line (the `openingBalance` condition dropped) | `test_any_other_transaction_with_no_bank_line_is_still_refused` (1) |
| O2, the exception removed | `test_an_opening_position_with_no_bank_line_is_accepted`, `..._that_does_not_balance_is_refused` (2) |
| O3, an opening with no lines accepted | `test_an_opening_position_with_no_lines_at_all_is_refused` (1) |

## Part 2. The 78 backups git does not hold

**I re-ran the content check first.** It found **72** candidates, all still not held, against this
morning's 78.

- **The 6 that differ** are the backups of `2026-11-14_LIST_outstanding_items.md`. That list has had
  uncommitted changes since about 12:56 today, so the check no longer treats them as candidates.
- **Git still does not hold their content**, and they are among the 78 named in your decision.
- **4 new backups of the same list** were written between 12:56 and 13:11 today. They are not among
  the 78 and they belong to work still in progress, so **I left them**:
  `-before-closing-L1-to-L4`, `-before-closing-67`, `-before-closing-63`, `-before-closing-64-65`.

**So I deleted exactly this morning's 78, by name.** Before deleting, each one was checked again to
confirm it still exists and that git still does not hold its content. **Deleted 78, failed 0, freeing
62,765,832 bytes.** That is the figure in this morning's report, re-measured from disk.

## Part 3. Briefs and this morning's pair, `76762da`

**What I found differed from the brief in two ways.**

1. **There were 26 briefs of 14 to 17 November in the root, not 25.** All 26 were tracked. The 25 was
   my own miscount this morning: `04f47ee` committed **23** briefs and **23** reports, where I wrote
   25 and 22. The total of 53 was right. The other 3 briefs were tracked before today:
   `..._2026-11-14_mapping_edit_and_delete`, `..._receipt_rules_pipeline` and `..._rule_scope_order`.
2. **A same-date report was not what made each one spent.** I checked which report names each brief:
   - 24 are named by a report, in one case the next day's: `vat_summary` by
     `2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md`.
   - 2 are named by no report, and both say at their head that they are superseded:
     `PROMPT_claude_code_2026-11-14_declined_receipt_no_retry.md` was replaced the same day by
     `..._2026-11-14_three_flags.md`, with nothing executed from it.
     `PROMPT_claude_code_2026-11-17_sector_rename.md` was never issued, and is part 3 of
     `..._2026-11-17_push_f1_test_and_sector_rename.md`.

   Executed-or-superseded is the `CLAUDE.md` definition of spent, so all 26 moved.

All 26 moved with `git mv` and show as R100 renames.
`PROMPT_claude_code_2026-11-20_the_migration_commit_and_the_root.md` and
`2026-11-20_REPORT_claude_code_the_root.md` were untracked, so they were moved and then added in
`archive\`. This brief and this report follow in the last commit.

## Part 4. The 15 backups whose live files are in `archive\`

The content check was run against each live file's history under both paths, the root name and
`archive\<name>`, through git's filter for the `archive\` path.

**Deleted 7, which git holds (878,655 bytes):**

- `2026-08-20_LIST_outstanding_items_and_decisions.md.bak-`: `before-177-178`,
  `before-item145-reframe`, `before-item35`, `before-item38-move`, `before-items-66-161-179`,
  `before-section9`;
- `2026-09-19_HANDOVER_consultant_session.md.bak-before-527`.

**Kept 8, which git does not hold (1,173,047 bytes).** Each is an in-between state of
`2026-08-20_LIST_outstanding_items_and_decisions.md`, from 12 and 13 September:

- `before-145-close`, `before-item168-move`, `before-item37`, `before-item50`, `before-item87`,
  `before-sec10-four`, `before-sec3-moves`, `before-section11-move`.

They are the same kind of file as the 78 you decided this morning to delete. I have not extended that
decision to them. **The obvious next step is to delete them too, which is one command.** I can do it
on your yes.

## What is left in the root

13 `.bak-*` files, listed whole:

```
151092  2026-09-13 10:01  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-145-close
144794  2026-09-12 14:30  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item87
145629  2026-09-12 14:36  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-section11-move
142416  2026-09-12 17:47  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item37
146281  2026-09-12 20:16  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item50
146473  2026-09-12 20:24  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item168-move
147489  2026-09-12 20:36  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-sec3-moves
148873  2026-09-12 22:16  2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-sec10-four
 95066  2026-11-17 11:24  AGENTS.md.bak-before-sector-sweep
 37975  2026-11-20 12:56  2026-11-14_LIST_outstanding_items.md.bak-before-closing-L1-to-L4
 39591  2026-11-20 12:57  2026-11-14_LIST_outstanding_items.md.bak-before-closing-67
 39498  2026-11-20 13:00  2026-11-14_LIST_outstanding_items.md.bak-before-closing-63
 39322  2026-11-20 13:11  2026-11-14_LIST_outstanding_items.md.bak-before-closing-64-65
```

**`AGENTS.md.bak-before-sector-sweep` stays, because its live file is untracked.** `CLAUDE.md` says
not to raise `AGENTS.md` itself, and I am not raising it: this line only accounts for the backup.

## Part 5. Commits and suite runs

| Commit | What | Suite |
|---|---|---|
| `355d4c2` | part 1, code and tests, adds no file | No separate clean run. Each mutation run counted 2037 tests in all, with only the named tests failing. The run after `76762da` covers this commit. |
| `76762da` | part 3, 26 renames and 2 files added | **after it:** `2037 passed, 2 skipped, 1670 subtests passed in 193.01s` |
| `bc265bf` | this brief and this report into `archive\` | **after it:** `2035 passed, 4 skipped, 1670 subtests passed in 198.88s`, then on a rerun with `-rs`: **`1 failed, 2035 passed, 4 skipped, 1669 subtests passed in 191.01s`**. See flag 0. The cause is not in any commit of mine. |

## Flags

0. **The live pipeline has had no VAT rate table since 13:29 GMT today. This is the one that
   matters.**
   - **What happened.** `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Charts\`
     was republished at 13:29 (`PUBLISHED.txt` reads `2026-11-20 13:29 GMT`). The bundle now
     carries `vat_treatments.csv` and **no `vat_rates.csv`**. Listed read-only at 13:3x.
   - **What reads it.** `worker\vat_rates.py` reads `VAT_RATES_FILENAME = "vat_rates.csv"`.
     `load_rates()` logs an ERROR and returns an empty table. Its own docstring says the receipts
     then "go to Review instead". **So from 13:29, every receipt with a VAT figure goes to Review**,
     while the pipeline is running.
   - **What caught it.** `tests\test_vat_rates.py::RealBundleRatesTest` now skips its two tests:
     "no VAT rate table at ...\Charts". That turned 2037 passed and 2 skipped into 2035 and 4. On the
     rerun, `tests\test_conftest_redirect.py::LivePathsSurviveTest::test_the_real_bundle_classes_are_not_skipping`
     **failed, as it was written to**. It exists so a skip cannot pass as success. The first run
     showed only the two skips; the guard failed on the second. Why one run failed and the other did
     not is not established. It may depend on test order.
   - **The new file is not a drop-in replacement.** Its header is the same, `name,rate,start,end`,
     but three rows have no rate: `Exempt`, `Not set` and `Outside scope`. `_parse_rates()` logs an
     ERROR for each row whose rate is not a number. Read from `worker\vat_rates.py`.
     `vat_treatments.csv`, read whole:
     ```
     name,rate,start,end
     Standard,20,,
     Reduced,5,,
     Zero-rated,0,,
     Hospitality (2020-21),5,2020-07-15,2021-09-30
     Hospitality (2021-22),12.5,2021-10-01,2022-03-31
     Family Attractions (2026),5,2026-06-25,2026-09-01
     Exempt,,,
     Not set,,,
     Outside scope,,,
     ```
   - **Recommendation, and the obvious fix is on the publishing side.** The bundle should carry
     `vat_rates.csv` again, alongside `vat_treatments.csv`, until the pipeline is changed to read the
     new list. The pipeline's contract was never changed, and restoring the file restores
     everything. That is item 62's work and the consultant session's.
   - **The pipeline-side alternative needs a decision rather than a one-line edit.** It would point
     `VAT_RATES_FILENAME` at `vat_treatments.csv` and treat a blank rate as "no rate" rather than an
     error. I have changed nothing.
   - **I did not check whether the pipeline is running now**, or whether any receipt has gone to
     Review for this reason since 13:29. Both are read-only checks, `run.log` and a query, and I can
     do them on your yes.

1. **`2026-11-14_LIST_outstanding_items.md` has uncommitted changes** from the consultant session's
   work today. I left them alone, because that work is in progress.
2. **The 8 kept backups** are covered in part 4.

## My mistakes

- **This morning's report gave the breakdown of part 2's commit as 22 reports and 25 briefs.** It was
  23 and 23. The brief carried the wrong 25 forward, which is how a miscount spreads. Found here by
  listing the tracked briefs. That report is now in `archive\` and is not corrected.

## Confidence

**High that the opening position change is right and pinned.** Each of the three mutations is caught
by its own test and nothing else.

**High that every deleted backup was not needed by git's reckoning or was named in your decision.**
The 7 in part 4 matched committed content. The 78 in part 2 were checked again by name, and the bytes
match this morning's figure exactly.
