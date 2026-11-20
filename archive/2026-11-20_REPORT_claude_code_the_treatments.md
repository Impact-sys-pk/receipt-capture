# Report: the pipeline reads the published treatment list

Written 2026-11-20 at 14:30 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-20_the_pipeline_reads_the_treatments.md`. Clock read with `date`, which
prints `GMTST`, so Europe/London.

- Nothing is pushed.
- Nothing is marked in `2026-07-25_BUILD_STATUS.md`.
- Nothing outside `C:\LastingImpact\receipt_capture` was written. `run.log` and `receipts.db` were
  read only, the database through `?mode=ro`.

## When the pipeline is safe for `vat_rates.csv` to go

**Not yet. Committing `ec4deb1` is not enough on its own, and the order is this.**

1. **Paul restarts the pipeline.** The running process imported `worker\vat_rates.py` at 13:32:35
   today. The lock reads `pid=40492`, `started_at=2026-11-20T13:32:35`, and `run.log` has a start line
   at 13:32:35. That code still reads `vat_rates.csv`. Python does not re-import a module that is
   already loaded, so the change reaches the pipeline only at its next start.
2. **Check `run.log` after the restart.** The first extraction should log `VAT treatment list read:
   vat_treatments.csv, 9 row(s)`. Before the change it logged `VAT rate table read: vat_rates.csv,
   6 rate(s)`. This line appears only when a receipt is extracted, not at start-up. So it confirms
   the change only once a receipt has gone through.
3. **Then** `publish_master.py` can stop copying `vat_rates.csv`, and the two stop-gap copies can be
   deleted.

**If `vat_rates.csv` is removed before step 1, the running pipeline loses its rate table again**,
exactly as at 13:29. After step 1, the pipeline does not read `vat_rates.csv` at all. The test
`TheTreatmentListIsReadTest::test_a_bundle_holding_only_the_old_file_gives_no_rate` holds that, so
nothing breaks when the file goes.

**One more point for the order.** `pipeline_version` is read from git on each run. The log shows the
running process stamping `bc265bf` and then `e1d97ab` without a restart, so it will stamp `ec4deb1`
next. **That stamp will say `ec4deb1` while the running process is still the old code**, until the
restart. This is the existing behaviour of `config.check_git_status_on_startup()` and the
`pipeline_version` reading, and it is not new. It does mean a receipt extracted between now and the
restart would be stamped with a version it did not run.

## Part 1. `worker\vat_rates.py` reads `vat_treatments.csv`, `ec4deb1`

**What changed:**

- **`VAT_TREATMENTS_FILENAME = "vat_treatments.csv"`.** The old constant `VAT_RATES_FILENAME` is
  struck in a comment above it. No alias and no fallback.
- **A blank rate is a kept row with `rate` None, and is not logged.** `VatRate.rate` is now
  `Optional[float]`. Nought is still a rate (Zero-rated, 0.0); blank is not.
- **A present rate that will not parse** keeps its ERROR and is skipped, as before.
- **A file with no `rate` column** is now logged once by name and yields nothing. Before, every row
  failed to parse one at a time. Once a blank rate became a kept row, that old route would have
  turned a file with no `rate` column into rows that each carry no rate, silently. So the missing
  column is caught by name. **This is the one behaviour I added beyond the brief**, to keep the
  existing test's meaning: no rate, and an ERROR.
- **`impliable_rates()`:** the undated rows whose rate is not None and is above nought. Paul's
  decision of 2026-09-05 is unchanged.
- **Wording:** the module docstring, the `load_rates()` docstring and both log messages now say
  "treatment list". The superseded wording is struck in place.
- **Left as they are:** the class `VatRate` and the functions `load_rates()` and
  `impliable_rates()`. The production caller is `worker\extraction\openai_vision.py:214`, which uses
  `impliable_rates()`, enumerated from the syntax tree. A rename there was not asked for.

**Every tracked use of the module, enumerated from the syntax tree.** Production:

- `worker\extraction\openai_vision.py:214`, `vat_rates.impliable_rates()`.

The `_CACHE` hits in `chart.py` and `fallback.py` are those modules' own caches. Tests:

- `tests\chart_fixtures.py`, which writes the fixture file under the module's constant. Updated to
  the new name.
- `tests\live_paths.py` and other test files that clear `vat_rates._CACHE`. These are unaffected.
- `tests\test_vat_rates.py`.

**Tests, in `tests\test_vat_rates.py`.**

- The fixture now writes the literal `vat_treatments.csv` rather than the module's constant, so a
  test of which file is read cannot pass by both sides following one name.
- New: `TheTreatmentListIsReadTest` (the published nine-row list gives `(0.05, 0.2)`; a bundle holding
  only `vat_rates.csv` gives nothing and an ERROR naming `vat_treatments.csv`).
- New: `BlankRateTest` (kept with None, not logged at WARNING or above, implies nothing).
- New: `test_a_rate_that_will_not_parse_is_skipped_not_kept_as_blank`. I added it after seeing that
  nothing would catch a bad rate kept as a blank one.
- **Replaced:** `test_a_blank_rate_is_skipped_the_same_way` asserted the old behaviour, an ERROR and
  a skipped row. It is struck in a comment where it stood.
- **Amended:** `test_a_file_with_no_rate_column_...` now also checks that the ERROR names the column.
- The real-bundle test now looks for `vat_treatments.csv` before deciding whether to skip.

**Red before green.** Against the unchanged module: **15 failed, 11 passed**, every failure because
the module read `vat_rates.csv` from a folder holding `vat_treatments.csv`. That one cause masks the
blank-rate tests. The mutations below show each behaviour's own tests separately. After the change:
**27 passed**.

**Mutations,** with `tests\mutation_harness.py` against the whole suite. Each was anchored once,
printed its diff, and was restored byte for byte. Every failure came from `tests\test_vat_rates.py`
and no other file.

| Mutation | Behaviour | Tests that caught it |
|---|---|---|
| V1, reads `vat_rates.csv` | the file is read | 16, including both `TheTreatmentListIsReadTest` tests |
| V2, a blank rate is a parse failure | blank is kept and not logged | `test_a_blank_rate_is_kept_...`, `test_a_blank_rate_is_not_logged_...` (2) |
| V3, a blank rate becomes 0.0 | blank carries no rate | `test_a_blank_rate_is_kept_...` (1) |
| V4, a bad rate kept as blank | a bad rate is skipped | `test_a_rate_that_will_not_parse_is_skipped_not_kept_as_blank` (1) |
| V5, a bad rate not logged | a bad rate is logged | that test and `test_a_rate_written_as_a_percentage_...` (2) |
| V6, an unreadable file raises | unreadable returns empty | both `MissingFileTest` tests and `..._only_the_old_file_...` (3) |
| V7, an unreadable file not logged | unreadable is logged | the same 3 |

**Under V1 the real-bundle test did not fail.** That is because the stop-gap `vat_rates.csv` is back
in the live bundle. Once it is removed, V1 also fails that test.

**What `impliable_rates()` returns from the live published file.** Read at about 14:25 through
`LiveBundle` under pytest, from
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Charts\vat_treatments.csv`.
I did this through a throwaway test file in `tests\`, deleted straight after, because `CLAUDE.md`
forbids importing `config` to read a value. Printed whole:

```
VatRate(name='Standard', rate=0.2, start='', end='')
VatRate(name='Reduced', rate=0.05, start='', end='')
VatRate(name='Zero-rated', rate=0.0, start='', end='')
VatRate(name='Hospitality (2020-21)', rate=0.05, start='2020-07-15', end='2021-09-30')
VatRate(name='Hospitality (2021-22)', rate=0.125, start='2021-10-01', end='2022-03-31')
VatRate(name='Family Attractions (2026)', rate=0.05, start='2026-06-25', end='2026-09-01')
VatRate(name='Exempt', rate=None, start='', end='')
VatRate(name='Not set', rate=None, start='', end='')
VatRate(name='Outside scope', rate=None, start='', end='')
impliable_rates(): (0.05, 0.2)
```

`(0.05, 0.2)` is the same as the old table gave, so no receipt is treated differently.

## Part 2. What the outage cost: nothing

**`run.log`.** I ran:

```
grep -n "cannot read the VAT rate table\|cannot read the VAT treatment list" /c/Intellibills/logs/run.log
```

**0 matches.** The ERROR never appeared, because `load_rates()` runs only when a receipt is extracted,
and none was. Every line since 13:29 except the idle-poll lines, printed whole:

```
2026-11-20 13:32:35,569 GMT INFO __main__ — receipt capture started — poll every 300s
2026-11-20 13:32:35,700 GMT WARNING config — uncommitted changes detected at startup; pipeline_version=76762da may not reflect working tree. Changed files: 5 file(s)
2026-11-20 13:32:35,728 GMT WARNING __main__ — Stale pipeline lock detected, removing: pid 65312 is not running
2026-11-20 13:32:35,775 GMT INFO __main__ — --- run 65579800... start (pipeline_version=76762da) ---
2026-11-20 13:32:36,149 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 13:37:36,532 GMT INFO __main__ — --- run 477ecf69... start (pipeline_version=bc265bf) ---
2026-11-20 13:37:37,016 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 13:42:37,373 GMT INFO __main__ — --- run f841b22d... start (pipeline_version=e1d97ab) ---
2026-11-20 13:42:37,716 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 13:47:38,133 GMT INFO __main__ — --- run ee15c9a4... start (pipeline_version=e1d97ab) ---
2026-11-20 13:47:38,499 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 13:52:38,851 GMT INFO __main__ — --- run 88770362... start (pipeline_version=e1d97ab) ---
2026-11-20 13:52:39,200 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 13:57:39,541 GMT INFO __main__ — --- run f41b526c... start (pipeline_version=e1d97ab) ---
2026-11-20 13:57:39,898 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 14:02:40,247 GMT INFO __main__ — --- run eb20e845... start (pipeline_version=e1d97ab) ---
2026-11-20 14:02:40,598 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
2026-11-20 14:07:40,960 GMT INFO __main__ — --- run 93f52288... start (pipeline_version=e1d97ab) ---
2026-11-20 14:07:41,310 GMT INFO __main__ — retrying 3 receipt(s) with older pipeline_version
```

**What the "retrying 3" lines are.** In `_retry_failed_receipts()` in `app.py`, a receipt whose last
reply could not be used is skipped at DEBUG level, before the lock and before any extraction. That is
flag H4, Paul's decision of 2026-11-14. These three never reach `load_rates()`. **The rate table was
last read on 2026-11-18 at 09:29:29**, by the last of 37 `VAT rate table read` lines in the whole log.

**`receipts.db`.** The queries run, and what each returned:

```
SELECT COUNT(*) FROM extractions WHERE details LIKE '%gross_not_established%' OR validation_notes LIKE '%gross_not_established%'
 -> [(0,)]
SELECT e.receipt_id, e.extracted_at, r.status, r.filename FROM extractions e JOIN receipts r ON r.receipt_id = e.receipt_id WHERE (e.details LIKE '%gross_not_established%' OR e.validation_notes LIKE '%gross_not_established%') AND e.extracted_at >= '2026-11-20T13:29' ORDER BY e.extracted_at
 -> []
SELECT COUNT(*), MIN(extracted_at), MAX(extracted_at) FROM extractions WHERE extracted_at >= '2026-11-20T13:29'
 -> [(0, None, None)]
SELECT MAX(extracted_at) FROM extractions
 -> [('2026-11-18T10:09:58.765739+00:00',)]
SELECT COUNT(*) FROM receipts WHERE created_at >= '2026-11-20T13:29'
 -> [(0,)]
SELECT COUNT(*) FROM extractions WHERE details LIKE '%treated_amount_as_gross%'
 -> [(0,)]
```

**No receipt was routed to Review for this reason, because no receipt was extracted.** There have
been 0 extractions and 0 receipts since 13:29, and the last extraction was 2026-11-18 at 10:09 UTC.
That conclusion rests on the extraction count, not on the note.

**Disclosed: my first query failed.** It joined on `r.original_filename`, a column that does not
exist (it is `filename`). It failed loudly and wrote nothing, and it is fixed in the queries above.

## Part 3. The 8 backups

I re-checked them first: all 8 still exist, and none is held by git, across 54 committed versions of
`2026-08-20_LIST_outstanding_items_and_decisions.md` under both paths. **Deleted 8, freeing
1,173,047 bytes.**

`before-145-close`, `before-item168-move`, `before-item37`, `before-item50`, `before-item87`,
`before-sec10-four`, `before-sec3-moves`, `before-section11-move`.

**What is left in the root, listed whole:**

```
95066    2026-11-17 11:24  AGENTS.md.bak-before-sector-sweep
37975    2026-11-20 12:56  2026-11-14_LIST_outstanding_items.md.bak-before-closing-L1-to-L4
39591    2026-11-20 12:57  2026-11-14_LIST_outstanding_items.md.bak-before-closing-67
39498    2026-11-20 13:00  2026-11-14_LIST_outstanding_items.md.bak-before-closing-63
39322    2026-11-20 13:11  2026-11-14_LIST_outstanding_items.md.bak-before-closing-64-65
1684652  2026-11-20 13:36  2026-07-25_CONSOLE_DESIGN.md.bak-before-614-622
```

The last one is new since this morning. The consultant session wrote it at 13:36. It is not mine and
not in this brief.

## Part 4. Commits and suite runs

| When | Result |
|---|---|
| Before `ec4deb1`, the whole suite | `2042 passed, 2 skipped, 1670 subtests passed in 170.18s` |
| `ec4deb1`, part 1, adds no file | (the run above is of exactly this tree) |
| `fe33b66`, this report and its brief into `archive\`, which adds files | **after it:** `2042 passed, 2 skipped, 1670 subtests passed in 199.39s`. The two skips are the long-standing ones: the symlink privilege in `tests\test_discard_sidecar_and_cli.py` and the fixture regeneration switch in `tests\test_review_seam.py` |

**Green, as the brief predicted.** The two VAT tests that skipped this morning now run, against
`vat_treatments.csv`. The skip-guard in `tests\test_conftest_redirect.py` passes too.

## Flags

1. **Two comments still describe the old file.** Each is a one-line change, offered rather than made:
   - `config.py`, the comment starting "VAT_RATES and VAT_RATES_IMPLIABLE were here until
     2026-09-05". It says "the rates are published into CHARTS_DIR as vat_rates.csv by
     publish_master.py", in the present tense. This one is worth correcting.
   - `tests\chart_fixtures.py`, the comment above `DEFAULT_VAT_RATES`. It names the real
     `vat_rates.csv` as what three test files used to read. That is history, so it can stay.

   **Disclosed:** my first draft of this flag named the wrong neighbours,
   `VAT_RATE_ROUNDING_ALLOWANCE` and `DEFAULT_VAT_RATE_ROWS`. I corrected it after reading both files.
2. **The search for the note cannot fail as things stand.** Neither `gross_not_established` nor
   `treated_amount_as_gross` appears anywhere in `extractions.details` or
   `extractions.validation_notes`, in the whole database. So either neither has ever happened, or
   the note from `establish_gross_from_vat()` is not stored in either column. **I have not traced
   where that `details` string goes.** It decides whether the next outage can be measured by query
   or only through `run.log`. Tracing it is read-only work, and I can do it on your yes.
3. **`pipeline_version` is stamped from git on each run, not at start-up.** See the section on when
   it is safe. Not new, but it matters until the restart.

## My mistakes

- The failed query in part 2, disclosed above.

## Confidence

**High that the pipeline reads the treatment list correctly once restarted.** Each behaviour the
brief names has a mutation caught by its own test, and the live file gives `(0.05, 0.2)`, read
through the module itself.

**High that the outage cost no receipt.** There were 0 extractions since 13:29, from both the log
and the database.

**Medium on whether the note is stored anywhere** (flag 2).
