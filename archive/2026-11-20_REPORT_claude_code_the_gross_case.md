# Report: the gross case goes to Review, and a stale count

Written 2026-11-20 at 21:46 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-20_the_gross_case_goes_to_review.md`. Clock read in this session.
Git Bash printed `GMTST`, which is Europe/London in November.

Nothing in `2026-07-25_BUILD_STATUS.md` was touched. Nothing was pushed.

## Commits

| Commit | What | Files |
|---|---|---|
| `5534a7c` | Part 1, the gross case | `worker\validation\rules.py`, `worker\extraction\postprocess.py`, `worker\vat_rates.py`, `tests\test_gross_case_review.py` (new), `tests\test_resolution_backfeed.py` |
| `c7eecf7` | Part 2, the stale count | `worker\database\repository.py` |

Both were committed by pathspec. The staged rename of `2026-11-14_HANDOVER_consultant_session.md`
into `archive\` is still staged and is in neither commit. I read that back from `git status`.

## Part 1. What changed

- **`gross_not_established_note(details)`** is new in `worker\extraction\postprocess.py`, beside
  the function that writes the note. It finds the note by its shape, `gross_not_established(...)`,
  rather than by the bare word, and returns the last match or None. The module still imports
  neither `config` nor `worker.vat_rates`.
- **`validate()`** in `worker\validation\rules.py` asks for that note only where the gross is
  missing. Where it finds one:
  - it adds the note to `validation_notes`, after `missing gross_amount`, which stays;
  - it counts the receipt as having a figure when it chooses the status.

  So this case is no longer sent to `failed` just because the gross is missing. The supplier
  branch uses the same test.
- **A choice I made, so you can check it.** I treated the case as "a receipt with a figure"
  rather than "always `needs_review`". That keeps the brief's rule that every other route to
  `failed` stays as it is. A gross case with no supplier and no usable date is still `failed`,
  which is what a receipt with a gross gets in that situation today. A gross case with no supplier
  and a valid date is `needs_review`, as with a gross. A test holds each.

**What the operator gets, checked in the code rather than taken from the brief:**

- `process_extraction_result()` passes `validation.notes` to `extra_for()`.
- `extra_for()` in `worker\publish.py` publishes them as `NOTES_KEY`, `validation_notes`.
- In `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
  line 7238 reads `NOTES_KEY` into `s.validationNotes`, and lines 7702 and 7790 put it on the row
  as `notes`.
- Nothing in either product reads `details` for the operator. That was re-established for the
  last report and has not changed.

The implied percentage is in the note, for example `gross_not_established(implied_rate=25.0%)`.
The other form of the note, where the VAT is not less than the figure, has no percentage to give.
It carries both figures instead: `gross_not_established(vat_not_less_than_amount, amount=5.00,
vat=5.00)`.

**A correction to my last report.** Flag 1 there said the case "goes to `failed`, not to Review".
I have now read `validationPill()` at line 4036 of
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`.
It shows `failed` and `needs_review` alike as **Needs Review**, and `itemIsHeld()` holds both. So on
screen the receipt already sat in Review. **What it lacked was the note.** Moving from `failed` to
`needs_review` changes three other things:

- **Email arrivals** now go to `INBOX.Needs Review` instead of `INBOX.Failed Processing`, through
  `EMAIL_OUTCOME_FOLDERS` in `app.py`.
- **The capture report** in `capture_report.py` now says "Waiting on a check" instead of "Could not
  be read". The new wording is the accurate one.
- **The run statistics** count it under `review_flags_issued` instead of `extraction_failures`.

Auto-retry is the same either way: `find_failed_by_version()` selects both statuses.

**`treated_amount_as_gross` is unchanged.** That case verifies, rewrites the figure and stays
`ok`, and its note stays in `details` only. I left it because it is not this decision.
`save_extraction()`'s docstring also separates the two on purpose: `details` records changes the
system made, and `validation_notes` records validation outcomes. A test,
`test_treated_amount_as_gross_is_unchanged`, holds it: the status is `ok` and there are no notes.
See flag 2.

**The three docstrings, checked against the code as it now stands:**

1. `worker\vat_rates.py`, the module docstring: "routes the receipt to Review with
   `gross_not_established`". This is now true of the status as well as the screen. I added a
   dated sentence saying so and saying what it was before.
2. `establish_gross_from_vat()`: "route to Review". This is now true. I added that `validate()`
   is what does the routing, and what happened before 2026-11-20.
3. `load_rates()`: its log line says "those receipts go to Review instead", and its docstring
   points to the module docstring. Both are now true, so I left them alone.

## An existing test changed, and why

**`test_validate_can_append_exactly_seven_notes` in `tests\test_resolution_backfeed.py` went red,
and it was right to.** That source guard counts the `notes.append` calls in `validate()`. Its own
docstring says an eighth must make somebody decide whether `decided_by_operator` may force the new
note through. Option (b) adds an eighth append by necessity.

**My mistake, disclosed.** My first targeted run did not include that file, so I did not see the
guard fail. It surfaced in the first mutation run: it was red under M1 and M4 and green only under
M2, which removes the new append. Before that I had treated a partial run as green.

**The decision the guard asks for has an answer in the code, and it is no.** I enumerated every
`validate()` call and `ExtractionResult` construction from the syntax tree. The output, whole:

```
worker/extraction/openai_vision.py:220  in extract()  ExtractionResult  details=details
worker/extraction_pipeline.py:282  in raised_extraction()  ExtractionResult  details=<not passed>
worker/extraction_pipeline.py:350  in process_extraction_result()  validate  details=<not passed>
worker/resolution/service.py:1227  in resolve_receipt()  ExtractionResult  details=<not passed>
worker/resolution/service.py:1239  in resolve_receipt()  validate  details=<not passed>
worker/resolution/service.py:2362  in _apply_filed_note()  ExtractionResult  details=<not passed>
worker/resolution/service.py:2383  in _apply_filed_note()  validate  details=<not passed>
TOTAL 7 across 70 production files
```

(The `details=` column on the `validate` lines is the tool's generic column. It means nothing
there.)

Neither construction on the resolution path carries `details`, so the note cannot arise there. It
is also only ever appended beside `missing gross_amount`, which `parse_resolution_note()` already
refuses. Either reason is enough on its own.

I made three changes to the tests:

- The guard is renamed `test_validate_can_append_exactly_eight_notes`, with the count at 8 and
  `gross_note` added to the list.
- Both docstrings record the reason, with the superseded "seven" struck in place.
- **`ResolutionPathCannotCarryTheNoteTest`** is new, in `tests\test_gross_case_review.py`. It
  checks the syntax tree of `worker\resolution\service.py`: exactly two `ExtractionResult`
  constructions, neither passing `details` by keyword or by position. M5 below shows it can fail.

This is a decision I made rather than one you made. I made it because the code settles it, but
**the consultant session should check it**, because the guard exists to make a person look.

## Red before green

Here is the new file on the unchanged code. The short summary is quoted whole:

```
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_an_empty_rate_set_is_the_outage_and_also_goes_to_review
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_it_is_needs_review
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_no_supplier_with_a_valid_date_is_needs_review
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_the_implied_percentage_is_in_the_note
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_the_note_is_found_after_model_prose_and_before_a_date_note
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_the_note_is_in_validation_notes
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_the_note_reaches_the_published_item
FAILED tests/test_gross_case_review.py::TheGrossCaseReachesReviewTest::test_vat_not_less_than_the_figure_goes_to_review_with_both_figures
8 failed, 8 passed in 0.36s
```

Two of the failure messages:
`AssertionError: 'failed' != 'needs_review'` and
`AssertionError: 'gross_not_established(implied_rate=25.0%)' not found in ['missing gross_amount']`.

The 8 that passed are the unchanged-behaviour tests, which is correct: they describe today. The
resolution-path guard was added afterwards and has no red of its own, so M5 stands in for one.

Each test makes its note by calling `establish_gross_from_vat()` rather than typing the string, so
a change of wording there cannot leave these tests passing against a string the pipeline no
longer writes.

## Mutations

Each mutation was anchored on a string that matched exactly once, printed its own diff, ran the
whole suite, and restored the file byte-exact by md5. The script is
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\c7c170bd-0708-4b21-bbac-1eac244326c6\scratchpad\mutate.py`.
These are the results of the final runs, against the final tree before the Part 2 edit.

| Mutation | Diff | Caught by |
|---|---|---|
| M1, reaches `needs_review` | `if not has_figure:` → `if result.gross_amount is None:` | 4, all in `TheGrossCaseReachesReviewTest`: the outage case, `test_it_is_needs_review`, no supplier with a valid date, VAT not less than the figure |
| M2, the note is in `validation_notes` | `notes.append(gross_note)` → `pass` | 6 in `TheGrossCaseReachesReviewTest`, plus `test_validate_can_append_exactly_eight_notes`, which is correct because this removes the eighth |
| M3, the implied percentage is in it | `return found[-1] if found else None` → `return found[-1].split("(")[0] if found else None` | 6 in `TheGrossCaseReachesReviewTest`, including `test_the_implied_percentage_is_in_the_note` |
| M4, other missing gross unchanged, by the note's shape | the regex made to accept the bare word | 1: `test_the_word_in_details_is_not_enough_without_the_note_shape` |
| M5, the resolution path carries no `details` | `details=None,` added to `resolve_receipt()`'s `ExtractionResult` | 1: `ResolutionPathCannotCarryTheNoteTest`, subtest `line=1227` |
| M6, other missing gross unchanged, by status | `has_figure = ...` → `has_figure = True` | 32 failures and subtest failures across 13 files. Every one is a `failed` route: email routing, the client copy, publishing, the reason log, and 3 in `EveryOtherMissingGrossIsUnchangedTest` |

No mutation was caught by a test unrelated to it. M6's spread is the existing suite holding every
other route to `failed`, which is the brief's "do not widen it", held by tests that are not mine.

**Disclosed:**

- The first run refused M3, because its anchor matched 0 times. The anchor ended in `\n` and
  `worker\extraction\postprocess.py` has CRLF line endings. I re-anchored it without the line end
  and ran it again.
- In the first run, M5 printed no failing test name, because the harness printed only `FAILED`
  lines and that failure was a `SUBFAILED`. I widened the filter and re-ran it.
- I wrote M6 after the first run because M4 alone tested only the shape.

## Part 2. The stale count

`Serialised here rather than at the nine call sites` → `Serialised here rather than at each call
site`. The sentence does not need a number, so the number was removed and nothing else changed.

## Suite runs

| When | Result |
|---|---|
| Final tree, before either commit | `2059 passed, 2 skipped, 1672 subtests passed in 140.23s` |
| After `5534a7c` (adds `tests\test_gross_case_review.py`) and `c7eecf7` | `2059 passed, 2 skipped, 1672 subtests passed in 158.47s` |

The second run is the one that counts. The two skips are the long-standing ones.

## Flags

1. **`CLAUDE.md`, Validation Logic, still says "`failed` — missing gross or supplier, or extraction
   error".** That was already incomplete before today: a missing supplier with a gross and a valid
   date is `needs_review`. It is more incomplete now. `CLAUDE.md`'s "When to Stop" says validation
   rules are not changed without updating it. I have not edited it, because it carries another
   session's uncommitted changes and it was overwritten once before when two sessions wrote it.
   **Suggested replacement:** "`failed`: no gross and no figure to review, or no supplier and no
   usable date, or an extraction error. A figure and VAT figure that do not verify as a gross go to
   `needs_review` with a `gross_not_established(...)` note." Whoever writes `CLAUDE.md` should
   make it.
2. **`treated_amount_as_gross` changes two financial figures and the operator is never told.**
   This needs your decision. Its note stays in `details`, which nothing on screen reads. I left it,
   as the brief said. The options are:
   - leave it, because a verified figure is not a review matter; or
   - also put the note into `validation_notes`, so it travels to the books on an `ok` item.

   I have no recommendation, because the second option would put a note on `ok` items, which carry
   an empty list today.
3. **The new note's longer form contains `", "`.** `save_extraction()` joins `validation_notes`
   with `", "`. `extra_for()`'s docstring already records that the gross-mismatch note cannot be
   split back once joined. `gross_not_established(vat_not_less_than_amount, amount=5.00,
   vat=5.00)` has the same property. It matters only to the recovery sweep in `app.py`, which reads
   the notes back from the database. It is not new in kind and I changed nothing.
4. **The published item is tested at the `extra_for()` seam.** I did not drive
   `process_extraction_result()` end to end for this case. The seam is the call that function
   makes with `validation.notes`, and I read that rather than ran it.

## My mistakes

- I treated a partial test run as green and missed the eight-notes guard until the mutation run.
  Disclosed above.
- An edit to that guard left the old seven-item assertion behind as dead code after a `return`. I
  removed it before any run counted.
- M3's anchor had the wrong line ending, and M5's failure was hidden by my own output filter. Both
  were re-run.
- My last report said the case did not reach Review. On screen it already did. Corrected above.

## Confidence

**High that the gross case now reaches `needs_review` with its note and implied percentage in
`validation_notes`.** Each behaviour has a mutation caught by its own tests, and the whole suite is
green after the commits.

**High that the note reaches Desktop's review row.** I read the code on both sides. It has not
been seen on screen, because no receipt has hit this case.

**High that `decided_by_operator` cannot force the new note through.** The syntax tree gives the
complete set of constructions, and a guard holds it. That answers the eight-notes guard's
question, and the consultant session should verify it.

**High that every other route to `failed` is unchanged.** M6 is caught across 13 files.
