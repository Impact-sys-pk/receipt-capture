# Report: the config comment, and where the note goes

Written 2026-11-20 at 21:02 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-20_the_config_comment_and_the_note.md`. Clock read in this session.
Git Bash on this machine printed `GMTST`, which is Windows' "GMT Standard Time", so Europe/London
in November with no conversion.

Nothing in `2026-07-25_BUILD_STATUS.md` was touched. Nothing was pushed.

## Part 1. The `config.py` comment

**Done, commit `0da6524`.** The comment beginning "VAT_RATES and VAT_RATES_IMPLIABLE were here
until 2026-09-05" now says:

- `vat_rates.csv` was published into `CHARTS_DIR` until 2026-11-20.
- From that day `publish_master.py` publishes `vat_treatments.csv`, generated from the Rules sheet
  and from `vat_rates.csv`.
- `vat_rates.csv` is a source file only, in
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\`.
- Neither bundle holds it.
- `impliable_rates()` gives `(0.05, 0.2)` against both the 2026-09-05 table and the 2026-11-20
  treatment list.

The old present-tense clause and the word "table" are struck in place with `~~`.

**What I checked before writing it, on disk, today:**

- `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Charts\` holds 15 files.
  `vat_treatments.csv` is there and `vat_rates.csv` is not.
- `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Charts\` holds 14 files.
  Again `vat_treatments.csv` is there and `vat_rates.csv` is not.
- `BUNDLE_DIRS` in `publish_master.py` names exactly those two folders. That is where "neither
  bundle" comes from.
- A `find` for `vat_rates.csv` to depth 4 under
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\` found one file:
  `IntelliCharts\vat_rates.csv`.
- `read_vat_rates()` in `publish_master.py` does a plain `open()` on that file, so a missing file
  stops the publish.
- The live `vat_treatments.csv` has 9 rows. `Standard` (20) and `Reduced` (5) are the only undated
  rates above nought, so `impliable_rates()` gives `(0.05, 0.2)`. I worked that out by reading the
  file against the function. I did not run it.

`tests\chart_fixtures.py` was not touched, as the brief said.

## Part 2. Where the note goes

**The note is stored. The query was right. It returns nought because the case has never happened
in any row on the table.** Below is the trace from the code, then the evidence that the query can
return a non-zero count.

### The path, named from the code

1. `establish_gross_from_vat()` in `worker\extraction\postprocess.py` adds
   `gross_not_established(...)` or `treated_amount_as_gross(...)` to the `details` string it
   returns.
2. Its only production caller is `OpenAIVisionExtractor.extract()` in
   `worker\extraction\openai_vision.py`. That passes `details` on to `resolve_invoice_date()`,
   which adds its own date notes to the same string. It then sets `ExtractionResult(details=details)`.
3. `process_extraction_result()` in `worker\extraction_pipeline.py` passes
   `details=getattr(extraction, 'details', None)` to `Repository.save_extraction()`.
4. `save_extraction()` in `worker\database\repository.py` inserts it into `extractions.details`.

**The set of writers, from the syntax tree.** I walked the tree of the 70 git-tracked production
`.py` files, leaving out `tests\` and `archive\`. Here is the output, whole:

```
app.py:1422  in _retry_failed_receipts()  save_extraction  details=<not passed>
app.py:1513  in _retry_failed_receipts()  save_extraction  details=<not passed>
worker/extraction_pipeline.py:416  in process_extraction_result()  save_extraction  details=getattr(extraction, 'details', None)
worker/resolution/service.py:1356  in resolve_receipt()  save_extraction  details=<not passed>
worker/resolution/service.py:2395  in _apply_filed_note()  save_extraction  details=<not passed>
worker/resolution/service.py:1313  in resolve_receipt()  save_extraction  details=<not passed>
TOTAL 6 across 70 production files
```

None of the five that pass no `details` follows an extraction:

- The two in `app.py` record a missing file, or an exception, with every amount `None`.
- The three in `worker\resolution\service.py` write the operator's resolution.

I checked that every model reading goes through `process_extraction_result()` by listing calls to
`extract`, `extract_with_transient_retry` and `process_extraction_result`. That found 13 calls:

- 3 `extract_with_transient_retry()` calls in `process_once()` and 1 in
  `_retry_failed_receipts()`.
- 7 `process_extraction_result()` calls in `app.py`.
- `retry_helper.py`'s own call to `extract()`.
- `probe_extract.py`, a diagnostic script that only prints.

**When the column started being written.** `git log -S` dates the `details=getattr(...)` line to
`4aeadcd`, 2026-07-27. The oldest row on `extractions` is 2026-09-03. So every row on the table was
written by code that stores the note.

### The query can return a non-zero count

I ran these against `C:\Intellibills\db\receipts.db`, opened `mode=ro`:

```
all rows, non-null details, min/max extracted_at:
  [(223, 81, '2026-09-03T10:17:15.049968+00:00', '2026-11-20T16:19:14.564804+00:00')]
date notes in details (the sibling note on the same path):  [(28,)]
gross_not_established or treated_amount_as_gross in details: [(0,)]
rows with a numeric net and vat and no gross:                [(0,)]
rows with net, vat and gross all present:                    [(120,)]
```

- **28 rows carry `ambiguous_invoice_date_unparsed_raw(...)` or
  `auto_parsed_invoice_date_from_raw(...)`.** Those notes are added to the same `details` string
  one step later, in the same function, and they reach the column. So the chain works from end to
  end. The gross note would get there the same way.
- **The last count gives an independent check for one of the two notes.** `gross_not_established`
  changes nothing, so the row it leaves behind has a net and a VAT figure and no gross. There are
  none of those. That agrees with the note count by a route that does not read the note.
  `treated_amount_as_gross` has no such check, because its result looks like any ordinary receipt.
- All 81 non-null `details` values were printed whole and read. Most are the model's own `details`
  field, which shares the column: fuel pump lines, car registrations, "Thank you for choosing
  Shell". The rest are the date notes. None is a gross note.

**The outage window, re-run now that the pipeline has been restarted.** There are 2 extractions
since 13:29, both at 16:19:11 and 16:19:14 GMT on `pipeline_version` `d5a940d`. That is after
`C:\Intellibills\logs\run.log` line 57353, `16:19:11,231 ... VAT treatment list read:
vat_treatments.csv, 9 row(s)`. One is `failed` with all amounts null. The other is `ok` with
4.42 + 0.88 = 5.30. Neither falls in the outage, so the conclusion of this morning's report
stands: the outage cost no receipt.

### Whether anything reads it

**Nothing that the operator sees.** I searched the tracked production `.py` files for the quoted
key `details`, `.details`, `get('details')` and SQL selecting it. Each hit is listed:

- `check_raw_response.py:38`, a diagnostic script that prints it.
- `probe_extract.py:116`, a diagnostic script that prints the `ExtractionResult`.
- `worker\extraction\openai_vision.py`, which writes it.
- `worker\extraction_pipeline.py:434`, which stores it.

`worker\publish.py` carries `validation_notes` to the books (`NOTES_KEY`) and not `details`.
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`
contains none of `gross_not_established`, `treated_amount_as_gross`, `extraction_details` or
`ambiguous_invoice_date` (count 0).

**So the answer to "can the next outage be measured by query" is yes.** Use
`extractions.details LIKE '%gross_not_established%'`. Cross-check it with the count of rows that
have a net, a VAT figure and no gross. A non-zero result is possible and would mean something.

## Flags

1. **`gross_not_established` sends a receipt to `failed`, not to Review.** Three docstrings say it
   goes to Review:
   - the module docstring of `worker\vat_rates.py`: "routes the receipt to Review with
     `gross_not_established`";
   - `establish_gross_from_vat()`: "route to Review";
   - `load_rates()`, through the module docstring it points to.

   The code works differently. The note leaves `gross_amount` as `None`. `validate()` in
   `worker\validation\rules.py` then adds "missing gross_amount", and its first branch sets
   `failed` whenever the gross is missing. The note goes to `details`, which nothing shows. That
   means the implied percentage never reaches the operator, even though the function's own comment
   calls it "the one thing a person needs".

   **This needs your decision.** The options are:
   - (a) the docstrings are wrong and `failed` is right; or
   - (b) `validate()` should send this case to `needs_review`, and put the note into
     `validation_notes`, which does reach the books.

   **My recommendation is (b).** The function's own reasoning is that a person decides what the
   figure was, and a `failed` receipt with an all-but-empty note gives them nothing to decide from.
   I have changed nothing. It has happened to 0 receipts so far, on the count above.
2. **`save_extraction()`'s comment says "the nine call sites". The syntax tree finds six.** That is
   a stale count in a comment in `worker\database\repository.py`. It is not in this brief, so I
   have left it alone. The fix is to remove the number, or change it to six.

## My mistakes

- My first run of the read-only query script crashed partway through printing. The Windows console
  is cp1252 and one `details` value contains a subscript two in "CO₂". I ran it again with
  `PYTHONIOENCODING=utf-8` and it printed in full. Nothing was written.
- I ran the first suite before rewrapping one over-long comment line in `config.py`. That run was
  of the unwrapped text. The rewrap was compiled with `py_compile`, and the second suite run, after
  the commit, covers the final text.

## Suite runs

| When | Result |
|---|---|
| Before the commit, `config.py` edited but not yet rewrapped | `2042 passed, 2 skipped, 1670 subtests passed in 147.91s` |
| After `0da6524`, which adds no file | `2042 passed, 2 skipped, 1670 subtests passed in 151.52s` |

`0da6524` was committed with a pathspec, `-- config.py`. The staged rename of
`2026-11-14_HANDOVER_consultant_session.md` into `archive\` is still staged and is not in it.

This report is untracked and not committed. The brief committed Part 1 only.

## Confidence

**High that the note is stored in `extractions.details`.** I read every link in the path from the
code. The syntax tree gives the complete set of writers. 28 sibling notes on the same string are in
the column.

**High that neither note has ever been written to any row.** The note count is 0, and so is the
independent count of rows with a net and VAT figure but no gross. That independent count covers
`gross_not_established` only. For `treated_amount_as_gross` the confidence rests on the note count
alone.

**High that the gross case goes to `failed`.** I read `validate()` branch by branch. I did not run
it against that case.
