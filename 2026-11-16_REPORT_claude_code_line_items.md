# Report: line items at every save, and the mutation tool

Written 2026-11-16, 13:10 to 13:33 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_line_items_at_every_save.md`.

**This report is uncommitted.**

| What | Outcome | Commit |
|---|---|---|
| Push `1f9bb91` | **1 commit**, `f3850b0..1f9bb91`, fast-forward, no `--force` | pushed |
| Item 33 | **3 of 5 call sites changed, 2 left with reasons** | `2091e86` |
| H2, the harness lists every catching test | Done | `7695bfd` |

**`2091e86` and `7695bfd` are not pushed.**

**Restart the pipeline to get `2091e86`.** It changes `worker\resolution\service.py`,
and the pipeline applies resolution notes from Desktop through it.

---

## 0. The push

1. `git fetch origin`, then I listed what local had and origin lacked: **one
   commit, `1f9bb91`**.
2. I listed the other direction: nothing.
3. A dry run, then the push: `f3850b0..1f9bb91`, a fast-forward. `--force` was
   neither used nor needed.

---

## 1. Item 33

### Enumeration, from the syntax tree

I scanned **66 production files**: every `*.py` at the root and under `worker\`.
**There are six `save_extraction()` calls. Five pass no `line_items`.**

| # | Where | Function | `line_items` before |
|---|---|---|---|
| 1 | `app.py:1398` | `_retry_failed_receipts()`, source file missing | no |
| 2 | `app.py:1489` | `_retry_failed_receipts()`, `except` branch | no |
| 3 | `worker\extraction_pipeline.py:415` | `process_extraction_result()` | **yes** |
| 4 | `worker\resolution\service.py:1312` | `resolve_receipt()`, still invalid | no |
| 5 | `worker\resolution\service.py:1350` | `resolve_receipt()`, filed | no |
| 6 | `worker\resolution\service.py:2384` | `_apply_filed_note()` | no |

**This differs from the outstanding list, which says eight sites: five in
`app.py` and three in `service.py`.** The `service.py` three agree. **`app.py`
has two, not five.** `git show a3e4b5d:app.py` holds six calls of
`repo.save_extraction(`, and the three in the late-raise branches went in
`a7dfcaa` (F3, 2026-11-15). So the list was right when it was written and was
overtaken by F3. **The list counts eight not passing, and the true figure is
five.**

### The two claims the brief asked me to check

- **The column is in use.** Read-only against `C:\Intellibills\db\receipts.db`:
  **186 rows, 39 carrying `line_items`. This agrees with the brief.** Broken down
  by engine: `openai_vision` has 134 rows and 39 with lines; **`manual_correction`
  has 52 rows and none with lines.** That last figure is the defect, measured.
- **The docstring is stale, in more places than the brief names.** See flag J1.

### Where the Lines column comes from, because it decides who sees this

The Lines column reads `line_item_count` on the published item, which
`publish_receipt()` sets from the `ExtractionResult` in hand
(`worker\publish.py`, `LINE_ITEM_COUNT_KEY`).

**Two readers take line items from the latest extraction row instead:**

- **the recovery sweep**, `_publish_unpublished_receipts()`, at `app.py:814`.
  That count reaches Desktop.
- **`retroactive_categorise.py`**, where the lines go to the classifier.

So after a correction the latest row is a `manual_correction` row. Without its
lines, both readers see a document with none.

**A correction does not itself publish**, so this does not change the Lines
value on an item Desktop already holds. **It decides what a later republish of
that receipt says.**

### Call site by call site

**1. `app.py:1398`, auto-retry, source file missing. Left.**

- **In hand?** No. Nothing was read: the file is missing, and the row is written
  with every figure `None` and a note saying so.
- **Correct to pass?** No. This row records that a retry could not run. It is
  not a reading, and lines on it would claim a reading that did not happen.
- **Effect of leaving it:** this row becomes the latest, with no lines. The
  receipt's status is not stamped (`update_status=False`) and stays `failed`.
  The recovery sweep selects `ok` receipts only, so it does not publish from
  this row.

**2. `app.py:1489`, auto-retry `except`. Left.**

- **In hand?** Not reliably. The branch is reached when nothing was written for
  this attempt, so the raise came before `process_extraction_result()` saved. If
  `extract_with_transient_retry()` raised, **this iteration has no
  `extraction`**, and the name still holds **the previous receipt's result**,
  because this is a loop. Passing it would put one receipt's lines on another.
- **Correct to pass?** No, for the same reason as site 1: every figure on this
  row is `None`, and it records an attempt that read nothing.

**3. `worker\extraction_pipeline.py:415`.** This site already passes
`extraction.line_items`. Nothing to do.

**4. `service.py:1312`, `resolve_receipt()`, still invalid. Changed.**

- **In hand?** Yes. `extraction` is the latest row, read at the top of the
  function, and its `line_items` column holds the stored JSON.
  `line_items.from_json()` turns that back into the list `save_extraction()`
  takes. It never raises.
- **Correct to pass?** Yes. `_merge_corrections()` merges by key presence, so
  every field the correction does not name keeps the extraction's value. **Line
  items are not in `CORRECTABLE_FIELDS`, so no correction route can change
  them.** This attempt row is the receipt's latest, so leaving them off says the
  document has none.

**5. `service.py:1350`, `resolve_receipt()`, filed. Changed.** The same reasoning
as site 4. This row is the receipt's record from now on.

**6. `service.py:2384`, `_apply_filed_note()`. Changed.**

- **In hand?** Yes, in `previous`, read at the top of the function.
- **Correct to pass?** Yes, and **the function already states the principle.**
  It carries `receipt_ref_number` and `receipt_time` forward "because the
  extractor read them and nobody has contradicted them", since Desktop has no
  input for them. **Desktop has no input for line items either.** They were the
  one such field left out.

**The split:**

- **sites 4, 5 and 6 carry forward a reading the correction did not touch**
- **sites 1 and 2 record an attempt that read nothing**

**One commit carries only the three.**

### Tests, red first

`tests\test_correction_line_items.py` is new, with four tests:

- **One per changed site.** Each seeds a receipt whose extraction has two lines,
  drives the real entry point, and asserts the latest row is
  `manual_correction` and its `line_items` equals the seed's.
  - Sites 4 and 5 go through `resolve_receipt()`.
  - Site 6 goes through `apply_resolution_note()` with a `filed` note.
- **A regression guard:** no lines in gives `NULL` out, never `"[]"`. **This one
  was green before the change and is not evidence of the fix.**

**Red before the change:**

~~~~text
E       AssertionError: None != '[{"description": "Parking 2 hours", "amo[64 chars].2}]' : the still-invalid attempt row dropped the lines
E       AssertionError: None != '[{"description": "Parking 2 hours", "amo[64 chars].2}]' : the correction row dropped the lines the extractor read
E       AssertionError: None != '[{"description": "Parking 2 hours", "amo[64 chars].2}]' : the filed note's row dropped the lines
3 failed, 1 passed
~~~~

**Green after.**

### Mutations, one per changed site

Each anchor was asserted to match once, and each run used the new harness, so
the lists below are whole.

| Mutation | Diff | Caught by |
|---|---|---|
| still-invalid drops lines | `-                line_items=line_items_from_json(extraction.get("line_items")),` (16 spaces) | `test_a_correction_still_invalid_keeps_them` **only** |
| filed drops lines | `-            line_items=line_items_from_json(extraction.get("line_items")),` (12 spaces) | `test_a_correction_that_files_keeps_them` **only** |
| filed note drops lines | `-            line_items=line_items_from_json(previous.get("line_items")),` | `test_a_filed_note_keeps_them` **only** |

**The anchors started with a newline and named the exact indentation.** The two
`extraction.get` lines differ only in indentation, and the 12-space one is a
substring of the 16-space one without that. **Each run reported one hunk and one
line, and restored byte for byte.**

---

## 2. H2

`report()` in `tests\mutation_harness.py` printed `result.caught[:15]` and then
`... N more`. **It now prints every entry.** The old slice is kept struck in a
comment.

**Test, red first.** `TheReportListsEveryCatchTest` in
`tests\test_mutation_harness.py` passes `report()` a `Result` with 20 catches,
asserts each of the 20 names is printed, and asserts no "more" line follows.

**Red:**

~~~~text
E   AssertionError: 'FAILED tests/test_x.py::T::test_15' not found in '... ... FAILED tests/test_x.py::T::test_14\n  ... 5 more\n ...'
(and the same for test_16 to test_19)
E   AssertionError: 'more\n' unexpectedly found in ' 20 reported failure(s): ... ... 5 more\n...'
6 failed
~~~~

**Green after.**

**No mutation was run on H2.** The change removes a slice, the red run above is
the mutation in effect (the old code is the broken state), and the harness
cannot honestly test itself.

---

## 3. Suite

- **Before mutating: 1943 passed, 2 skipped, 1621 subtests.** That is up from
  1938 and 1601 by 5 tests (4 + 1) and 20 subtests (the harness test's 20).
- **`2091e86` adds a file, so I ran the suite again after the commit: 1943
  passed, 2 skipped, 1621 subtests.** That is the run that counts, and it agrees.

---

## Decisions this brief did not settle

- **D1. Carry forward rather than leave blank on a still-invalid attempt** (site
  4). That row is a failed correction attempt, and I counted it as a reading
  because it is the latest row and it carries the merged figures. **A case for
  leaving it:** it is not a filed record. I chose to carry, because a reader of
  the latest row would otherwise see "no lines" on a receipt that has them.
- **D2. Two commits, item 33 and H2,** because they touch unrelated files and
  each stands alone.
- **D3. The H2 change covers the caught list only.** The diff in the same report
  is also cut, at 12 lines. That is flag J2.

## Flags, each with its fix

**J1. Four stale claims that line items are not stored.**

- **`worker\categorisation\engine.py:257-261`**, the `categorise()` docstring.
  This is the one the brief names. It says "a caller that reads an extraction
  back out of the database has the amount but cannot have the item lines,
  because line items are not stored."
- **`worker\categorisation\engine.py:452-454`**, the `line_items` argument in the
  layer-5 docstring. It says they "are not stored anywhere, so a caller reading
  an extraction back out of the database passes None".
- **`probe_extract.py:18-23` and `:28`**, the module docstring. It says "nothing
  stores it: there is no column on `extractions`", and that `probe_layer5.py`
  passes `line_items=None`. **`probe_layer5.py:134` passes
  `line_items.from_json(r["line_items"])`.**

All four have been wrong since step 10p added the column on 2026-09-12.

**Obvious fix:** strike each claim and say the lines are stored on
`extractions.line_items` and read back with `line_items.from_json()`. Comment
only. **Offered.**

**J2. The harness also cuts the mutation's diff at 12 lines** (`... N more
line(s)`). That diff is the proof that a mutation changed one place.

**Obvious fix:** the same as H2, print it all. One line plus a test. **Offered.**

**J3. "Item 33" means two different things.** `engine.py:445` says "the figure
is outstanding item 33 and is not decided", about the capitalisation threshold.
In `2026-11-14_LIST_outstanding_items.md`, item 33 is this line-items work. **One
of them refers to an older list.**

**Obvious fix:** name the list in the `engine.py` comment, or say what the item
is. Comment only. **Offered, though which list it means is for the consultant
session to say.**

**J4. Git warns that `worker\resolution\service.py`'s CRLF "will be replaced by
LF the next time Git touches it".** The working copy was CRLF before I touched
it: I counted 3020 CRLF in 3020 newlines first, and wrote it back in CRLF. I did
not investigate. Not mine, so only noted.

## My own mistakes

1. **My first comment wording was clumsy and one line ran long.** I reworded it
   before testing.
2. **My first wording at the two `resolve_receipt()` sites said "Desktop has no
   input for them".** That function serves the CLI, the console and notes as
   well. I checked `CORRECTABLE_FIELDS` and reworded both to "no correction
   route can change them". Both were caught by reading back before any test ran.

## State at the end

- `feat/console-phase0` is at `7695bfd` locally and `1f9bb91` on origin.
  **`2091e86` and `7695bfd` are unpushed.**
- The staged handover rename is still staged.
- The other sessions' `.md` files are untouched.
- **The database was only read.** No writes and no OpenAI calls.
- This report is untracked.
