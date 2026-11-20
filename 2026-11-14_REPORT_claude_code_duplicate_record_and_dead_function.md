# Report: a record on every refusal, and a function with no caller

Written 2026-11-14 at 22:28 GMT by Claude Code, working
`PROMPT_claude_code_2026-11-14_duplicate_record_and_dead_function.md`, after
`PROMPT_claude_code_2026-11-14_three_one_line_fixes.md` as that brief required.
The time was read from this machine's clock (`GMTST`), which is Europe/London in
November.

**Nothing in `2026-07-25_BUILD_STATUS.md` or `2026-11-14_LIST_outstanding_items.md`
was touched.** Nothing was pushed. This report is uncommitted.

| Part | Commit | Suite after the commit |
|---|---|---|
| 1. A refusal leaves a record on every route | `b7bb736` | 1910 passed, 2 skipped |
| 2. `is_recorded_and_filed()` deleted | `3628c35` | 1909 passed, 2 skipped, 1541 subtests |

Neither commit added a file.

---

## Part 1. A refusal leaves a record on every route. Commit `b7bb736`

### The stop condition, checked first

The brief said to stop if anything reads `receipt_events`. **Nothing does.**

- **By name across production `.py`**, `.history`, `archive`, `.venv` and
  `tests` excluded: two writers (`app.py` `_log_receipt()` and
  `worker/extraction_pipeline.py` `_log_receipt()`). The other hits are comments
  in `config.py`, `app.py` and `worker/client_copy.py`.
- **By glob or directory listing**: a search for any read, open, glob, `iterdir`
  or `listdir` on `LOGS_DIR` or `*.ndjson` found nothing.
- **Desktop**: zero occurrences of `receipt_events` in
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
  counted read-only.

### The three routes, found by their `find_ok_by_hash()` call

All three are in `process_once()` in `app.py`. Before this change, only the email
attachment route wrote an event; the red run confirms it (below).

### What each route now writes, and why

The same `duplicate_skipped` event the attachment route writes, through
`app.py`'s `_log_receipt()`, with `duplicate_of` set to the matched receipt and
`duplicate_reason="file_hash_match"`.

| Field | Email attachment (unchanged) | Embedded image | Capture inbox |
|---|---|---|---|
| first argument, stored as `receipt_id` | a fresh UUID | a fresh UUID | a fresh UUID |
| `message_id` | the email's | **the email's**: the embedded route has one | **`{source}:{original_name}`** |
| `filename` | the attachment's name | the image's name | `intake.filename` |
| `firm_id` | the sender's firm | the sender's firm | `receipt_firm_id`, the value the route already computes |
| `run_id` | the run | the run | the run |

**Why each choice**:

- **The embedded route needed no choice.** It has the email's `message_id`, the
  image's name and the sender's firm, so it fills every field exactly as the
  attachment route does.
- **The capture route has no email.** I used `{source}:{original_name}` because
  it is the value this route already writes into `receipts.message_id` and into
  its own `created` event. A refusal is then findable beside the intake it
  belongs to, and no field is an empty string.
- **The first argument is a fresh UUID** on both, because that is the attachment
  route's existing convention. No receipt is created, and `duplicate_of` names
  the one matched. Flagged below.

**Tests**: `EveryRefusalLeavesARecordTest` in
`tests/test_hash_duplicate_ok_only.py`. It checks one event per refusal on all
four arrival routes, with `duplicate_of`, the reason, the `message_id` and the
filename each asserted. It also checks that an allowed resend writes none.

**Red first**:

```
AssertionError: 0 != 1 : embedded image: []
AssertionError: 0 != 1 : phone: []
AssertionError: 0 != 1 : Add Receipts: []
```

The email attachment route passed, which is the state the brief described.

| Mutation | Caught by |
|---|---|
| the embedded event removed | the `embedded image` subtest, alone |
| the capture event removed | the `phone` and `Add Receipts` subtests |
| the capture event's `message_id` replaced by the filename | the `phone` and `Add Receipts` subtests |

---

## Part 2. `is_recorded_and_filed()` deleted. Commit `3628c35`

### The set, enumerated again from the syntax tree

No production caller. Thirteen test calls in four files, the same as the
brief's count:

```
tests/test_attached_document.py   683, 697
tests/test_discard_client_copy.py 653, 661, 920, 1351, 1364, 1382, 1408
tests/test_stage4_client_copy.py  1166
tests/test_step10f_duplicates.py  172, 513, 517
```

After the change, the same walk finds **0** references.

### The reasoning, checked before the function went

Both pieces of its docstring are already in the amendment record of
`2026-07-25_CONSOLE_DESIGN.md`:

- **Amendment 303**: a `needs_review` receipt must not count as filed, so a file
  an operator puts back by hand is reprocessed. Its text includes that sentence.
- **Amendment 538**: the 2026-09-22 row that was discarded but kept its
  `filed_path`, and the `status <> 'discarded'` fix in commit `435d1b5`.

The tombstone in `worker/database/repository.py` names both. Amendment 293 (every
status publishes) is named where it was the reason for not widening.

### Each test, and what I judged it to be

| Test | Judged | Ground |
|---|---|---|
| `test_the_shared_helper_still_answers_the_filed_question` (`test_step10f_duplicates.py`) | **deleted** | it existed only to pin that the helper was not widened from `filed_path` to a `published` row. The rule it protected is now held by status, and the item 34 status table seeds every status published |
| `test_every_other_status_answers_exactly_as_the_column_does` (`test_discard_client_copy.py`) | **deleted** | it pinned the helper's answer per status when every row carried a `filed_path`. `find_ok_by_hash()` never reads `filed_path` |
| `test_the_receipt_is_no_longer_recorded_and_filed` | **the rule, kept against `find_ok_by_hash()`** | its subject is "a discard stops blocking a resend" |
| `test_a_discarded_receipt_with_a_filed_path_is_not_recorded_and_filed` | **the rule, kept** | the live 2026-09-22 row's shape must not block a resend |
| `test_an_ok_receipt_with_a_filed_path_still_counts_as_filed` | **the rule, kept** | its control |
| `test_a_needs_review_receipt_is_still_not_filed` | **the rule, kept** | amendment 303 |
| `test_the_identical_file_can_be_sent_again` | **repointed** | the call was a precondition (the arrival is a duplicate while the receipt is `ok`) |
| `test_an_attachment_row_whose_receipt_is_gone_matches_nobody` | **repointed** | the call asserted "the caller's outcome is unchanged", and the caller is now `find_ok_by_hash()` |
| `test_the_file_hash_check_does_find_it_and_the_paired_guard_decides` (`test_attached_document.py`) | **repointed** | its subject is what the hash block does with an attached document. It now asserts the document blocks a resend **before Post and after**, and that another client's identical bytes do not |
| `test_a_filed_receipt_that_never_published_is_not_duplicated_against` (`test_stage4_client_copy.py`) | **repointed, but not at `find_ok_by_hash()`** | see below |

**One departure from the brief.** The stage 4 test's precondition is "this
receipt is filed", which is the column. `find_ok_by_hash()` would assert the
status is `ok`, which is a different claim and is already given by the seed. So
it reads `filed_path` directly, with a comment saying why. Raised here so you can
overrule it.

**Two source guards updated.** `tests/test_attached_document.py`'s selector
sweep drops the name from its expected set, with a struck entry. The call-site
guard in `tests/test_stage4_client_copy.py` keeps `"is_recorded_and_filed": []`
as the answer to "who calls the old name", with its failure message and docstring
corrected.

**The guard that the name stays gone**: `TheOldGuardIsGoneTest` in
`tests/test_hash_duplicate_ok_only.py`. It uses `source_guards.defines()` on
`worker/database/repository.py`, the amendment 344 shape for
`increment_firm_vendor_count()`. **Red first**: `AssertionError: True is not
false : it was deleted on 2026-11-14 and is back.`

| Mutation | Caught by |
|---|---|
| the function put back into `Repository` | `test_it_has_not_come_back`, and the selector sweep in `test_attached_document.py` |

### Prose naming the function

**The rule I applied**: a sentence describing current behaviour through the
function is repointed, with the old wording struck beside it. A sentence that is
dated history is left as written, because it is true of its date.

**Repointed** (present tense and now false):

- `app.py`, `_move_inbox_pair_to_processed()`'s docstring.
- `worker/database/repository.py`: `find_by_hash()`, `get_filed_path()` and
  `clear_receipt_filed_path()`'s docstrings, and `is_discarded()`'s "gives"
  (now "gave").
- `worker/extraction_pipeline.py`, the 10f.24 comment's "Its three other callers
  are".
- `tests/test_step10f_duplicates.py`, `seed_receipt()`'s docstring and the
  call-site guard's last sentence.
- `tests/test_discard_client_copy.py`, the resend class's two-arm description.
- `tests/test_attached_document.py`, the paragraph in the attached-document test.

`app.py` and `worker/extraction_pipeline.py` compared equal to HEAD on the
syntax tree, so only prose changed there.

**Left as dated history**:

- `repository.py`'s "It replaced `is_recorded_and_filed()`", the 10f.24 notes at
  two places, and `is_discarded()`'s "on the precedent of".
- `worker/client_copy.py`'s struck paragraph.
- `tests/test_embedded_shared_pipeline.py` and `tests/test_inbox_processed_move.py`
  module docstrings, both describing faults as they stood when fixed.
- Struck sentences already in the test files.

---

## Flags. Not repaired

1. **The capture route's two log lines still say "ok receipt"**, and a
   `bank_attachment` match is now refused under that wording. Raised in
   `2026-11-14_REPORT_claude_code_three_one_line_fixes.md`; still open. Fix:
   "finished receipt". Offered.
2. **The event's `receipt_id` field holds a fresh UUID on a refusal**, on all
   three routes. It is the attachment route's existing convention, which I
   copied rather than changed. **I copied the line and must say why it is right,
   per `CLAUDE.md`**: only partly. It keeps the three routes identical. But a
   reader searching the log for a receipt id will find an id that names no
   receipt. `duplicate_of` carries the real one. The obvious alternative, putting
   the matched id in `receipt_id`, would change the attachment route's existing
   event, so it is Paul's call. No reader exists today, so nothing is misled yet.

## My own mistakes

- **In brief A part 1 I missed a stale paragraph** in
  `tests/test_attached_document.py`. It said an attached document "blocks
  nothing before Post or after it", which became untrue with `e4e1d47`. Found
  while repointing that test here, and corrected in `3628c35` with the old
  wording struck. The neighbouring sweep comment I did correct in `e4e1d47`.
- **The mutation run exceeded the 600-second tool limit** and finished in the
  background. Nothing was lost; I made no change to the tree until it reported.

## Confidence

- **High that a refusal now leaves one event on every route**, and that an
  allowed resend leaves none. That rests on the red run quoted, three mutations
  each caught by the route subtests they should be, and the whole suite after the
  commit.
- **High that nothing reads these events today.** That rests on a by-name search,
  a by-glob search and a read-only count of Desktop. It is about today's code
  only.
- **High that the function is gone and stays gone.** That rests on a syntax-tree
  walk returning zero references, and on the guard being red against the restored
  function.
- **Medium on my prose classification** (repointed or left as history). It is a
  judgement per sentence, listed above so it can be checked.
