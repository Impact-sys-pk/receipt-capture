# Report: the four F3 flags

Written 2026-11-15, 14:26 to 14:50 GMT, by the clock (Europe/London; the
Windows shell prints `GMTST`). By Claude Code, for the consultant session.
Brief: `PROMPT_claude_code_2026-11-15_the_four_f3_flags.md`.

**This report is uncommitted.**

**Hash corrected 2026-11-16.** `d51fb28` swept in a rename another session had staged, so it was remade as `f3850b0` holding only `app.py` and `tests\test_raised_extraction.py`, byte-identical, and pushed; `d51fb28` is on no branch. See `2026-11-16_REPORT_claude_code_the_remade_commit.md`.

| Flag | Outcome | Commit |
|---|---|---|
| F3a, an ok receipt's email goes to Failed Processing | Fixed | ~~`d51fb28`~~ `f3850b0` |
| F3b, a late raise counted as a failed extraction | Fixed, as a new key | ~~`d51fb28`~~ `f3850b0` |
| F3c, the capture `finally`'s stale comment | Corrected, old wording struck | ~~`d51fb28`~~ `f3850b0` |
| F3d, the logging test that failed once | Left, as decided. A likelier cause is in section 4 | none |

**One commit for the three.** All three changes sit in the same late-raise
branches of `app.py`, and in the email branches the counter line and the outcome
line are adjacent. Three commits would have meant staging parts of hunks, and the
tests for F3a and F3b share one helper. **~~`d51fb28`~~ is not pushed.**

**~~`d51fb28`~~ also carries a file it should not: see mistake 1.**

**Restart the pipeline to get ~~`d51fb28`~~ `f3850b0`.**

---

## 0. The enumerations

All of them come from one script that walks the syntax tree of **66 production
files**: every `*.py` at the repository root and under `worker\`, with `tests\`,
`archive\` and `.history\` excluded. Line numbers are those **before** the
change.

**Arrival late-raise branches.** These are the `except` handlers that hold the
`repo.get_extraction_for_receipt(receipt_id) is None` guard, in
`process_once()`. There are three:

- the embedded-image handler, `except` at `app.py:1791`
- the capture inbox handler, `except` at `app.py:2140`
- the email attachment handler, `except` at `app.py:2354`

**Two of them are email routes.** The capture route has no `email_outcomes`.

---

## 1. F3a

### Enumeration

**There are 10 `email_outcomes.append` calls in `app.py` and none elsewhere.**

- **Two were the literal `"failed"` inside a late-raise branch**: `:1824`
  (embedded) and `:2396` (attachment). **These are the two that changed.**
- Two append `status` inside the same handlers' raised-before-any-row branch
  (`:1818`, `:2380`). Unchanged.
- The other six are outside any handler: `'duplicate'` three times,
  `'unsupported'` once, and the success branch's `status` twice.

### The change

Both late-raise branches now append `repo.get_receipt(receipt_id)["status"]`.
Nothing else in either branch changed:

- it still writes nothing over the row
- it still counts, under the new key from F3b
- `mark_processed()` is still called (inside the attachment branch, and after
  the `try` on the embedded loop)

### What the status read back can be

**Always one of four values, each named in `EMAIL_OUTCOME_FOLDERS`.** Read
rather than assumed:

- The branch is reached only when an extraction row exists. The one writer of
  that row on these routes is `process_extraction_result()`'s
  `repo.save_extraction()`.
- `save_extraction()` defaults to `update_status=True`, so it stamps
  `receipts.status` with `validation.status` in the same commit
  (`worker\database\repository.py`).
- By that point `validation.status` is one of `ok`, `needs_review`, `failed` or
  `possible_duplicate`. The `possible_duplicate` substitution happens before the
  save.
- The function's two later status writes (`"ok"`, and `validation.status`) write
  values from the same set.

So the table always names the status read back.

**Absent is not reachable.** `repo.save_receipt()` runs before the `try` on both
email routes, so the receipt row exists before any extraction row can.

**If it ever were absent**, `get_receipt()` returns `None` and the subscript
raises `TypeError` inside the `except`. That error would leave `process_once()`
and end the poll. **I did not guard it**, because it cannot happen today and the
brief settled nothing about it. See decision D1.

**What the chooser does with a value it does not name.** `_worst_outcome_folder()`
returns `None`, the email is not moved, and it is offered again on the next
poll. That is its docstring's stated behaviour, read at `app.py:161`.

### Several receipts on one email

`_worst_outcome_folder()` walks `EMAIL_OUTCOME_FOLDERS` in order and returns the
first status present in the list. **The order is unsupported, failed,
needs_review, possible_duplicate, ok, duplicate.**

After the fix, a late raise contributes its receipt's real status like any other
attachment:

- One late-raise `ok` and one genuinely `failed` attachment: the email goes to
  **Failed Processing**, because of the second one.
- Late-raise `ok` plus clean `ok`: **Processed Receipts**.
- Late-raise `needs_review` plus clean `ok`: **Needs Review**.

**Before the fix**, any late raise forced Failed Processing, whatever the other
attachments were. I established this by reading, and **no test drives a
multi-receipt email through a late raise**.

### Test, red first

`ALateRaiseMovesTheEmailByTheReceiptTest` in `tests\test_raised_extraction.py`
drives one `ok` receipt down each email route through a real `process_once()`.
It makes `copy_for_published_receipt()` raise after the publish, then asserts
the folder the email landed in, using `Routes.only_landing()`.

**Red on both routes before the change:**

~~~~text
E               AssertionError: 'INBOX.Failed Processing' != 'INBOX.Processed Receipts'
E                : an ok receipt's email went to the failed folder
SUBFAILED(route='email_attachment') ...
SUBFAILED(route='embedded_image') ...
~~~~

**Green after.** No existing test pinned the old literal.

---

## 2. F3b

### Enumeration of every increment of `extraction_failures`

**There are four increments in the production tree, plus the key's
initialisation.**

| Where | What reaches it | Judged |
|---|---|---|
| `worker\extraction_pipeline.py:616`, in `process_extraction_result()` | `validation.status == "failed"`. This covers a validation failure, and a raised extraction routed through `raised_note` since part 1 | **Genuine failure, unchanged** |
| `app.py:1821`, embedded late-raise branch | a raise after the row was written | **Late raise, moved** |
| `app.py:2171`, capture late-raise branch | the same | **Late raise, moved** |
| `app.py:2386`, attachment late-raise branch | the same | **Late raise, moved** |
| `app.py:1528`, the `stats` dict | initialisation to 0 | not an increment |

**Three moved and one stayed.** The brief's claim that the counter is
incremented in more places than the arrival routes holds: the fourth increment
is the shared function's.

**The move also removes a double count the flag did not mention.** Suppose a
genuinely `failed` validation goes through `:616`, and then something later in
the same call raises. The old late-raise branch counted it a second time. Now it
counts once as a failure and once as a post-extraction error, which is what
happened. **I found this by reading. No test covers it.**

`auto_retry_errors` in `_retry_failed_receipts()` (`app.py:1449`) is the retry
route's equivalent. It was not in scope and is unchanged.

### Does anything read `extraction_failures` back?

**Nothing does.** I searched in three places, excluding `.history\`:

- **The repository.** The key appears only at the five places above, in this
  brief, in the earlier F3 report, and in one line of
  `2026-07-25_CONSOLE_DESIGN.md`'s amendment record that describes F3b. **No
  test names it.**
- **IntelliBooks Desktop's folder.** `IntelliBooks\App\` in OneDrive has no
  occurrence of it.
- **The run summary.** The whole `stats` dict reaches `runs.ndjson` through
  `**stats` at `app.py:89`, and no code parses a run line back by key, apart from
  tests on other keys.

### The name

**I kept `post_extraction_errors`.** It says when the error happened, and it
keeps the plural-noun shape of its neighbours, such as `auto_retry_errors`. It
also avoids "failure", which is the word that caused the confusion.

### Present on every run

The key is set to 0 in the starting `stats` dict, so every `runs.ndjson` line
from this commit on carries it. **Older lines lack it, and its absence on a line
means the line came before ~~`d51fb28`~~ `f3850b0`.**

### Tests, red first

In `ALateRaiseIsCountedUnderItsOwnKeyTest`:

1. **`test_the_late_raise_is_counted_as_a_post_extraction_error`**, all three
   routes. It reads the last line of `runs.ndjson` and asserts that
   `post_extraction_errors == 1` and `extraction_failures == 0`.
2. **`test_the_key_is_on_a_run_with_none`**: the key is 0 on a clean run.
3. **`test_a_raised_extraction_is_still_an_extraction_failure`**, all three
   routes: a raise before any row gives `extraction_failures == 1` and
   `post_extraction_errors == 0`.

**Red before the change:**

~~~~text
E               AssertionError: None != 1 : the late raise was not counted under its own key
SUBFAILED(route='inbox') ...test_the_late_raise_is_counted_as_a_post_extraction_error
SUBFAILED(route='email_attachment') ...
SUBFAILED(route='embedded_image') ...
E           AssertionError: None != 0
FAILED ...test_the_key_is_on_a_run_with_none
~~~~

**Test 3 was red only on its second assertion**, because the key did not exist
yet. Its first assertion, `extraction_failures == 1`, **passed before the
change**. So test 3 guards against a regression and does not by itself show the
fix. I say so to avoid presenting it as discriminating evidence.

---

## 3. F3c

### Enumeration of every `file_review` call

**There are three calls in the production tree.**

| Where | Branch | Source copied |
|---|---|---|
| `app.py:1975` | capture, **statement** branch, unresolved client | `intake.source_path`, the inbox original |
| `app.py:1983` | capture, **statement** branch, missing metadata | `intake.source_path` |
| `worker\extraction_pipeline.py:601` | `process_extraction_result()`, any non-ok status | its `file_path` argument |

### What that showed, which differs from the brief

The brief says the copy still happens inside `process_extraction_result()`, so
the `finally` is still correct and still necessary for the reason it gives.

**The first half is right. The reason is not.** On the capture route,
`process_extraction_result()` is passed `file_path=file_path`. That is the
**document-store** copy, which `save_inbox_file()` made before the `try`. And
`file_review()` copies its first argument with `shutil.copy2`
(`worker\filing.py`). So the Review copy on the receipt branch no longer reads
the inbox original at all, and the move does not have to wait for it.

The two calls that do read the inbox original are on the statement branch. That
branch has its own `try`/`finally`.

**So I corrected the comment to say what is true:**

- where the copy happens, on either branch above
- what it copies
- that the ordering reason has gone
- that the `finally` stays, because it is the one place that covers both
  branches

The old clause is struck through, not deleted. No behaviour changed.

**Decision D2.** The brief said the reason still held. I wrote what the code
shows instead, and I flag it here for you to check.

---

## 4. F3d, left. One thing for the next sighting

As decided, there is no investigation and no change.

**The brief's correction of my report is right.** "In the embedded-image
mutation run only" read as if the mutation had caused it. The test runs
`resolve_receipt.main()` and does not execute the embedded route, so the
mutation could not have reached it.

**I checked the brief's alternative, and a third candidate fits better.**

- `_live_sizes()` compares the sizes of the four process logs in the **live**
  `C:\Intellibills\logs`, before and after the CLI runs.
- The live pipeline writes `run.log` there.
- `C:\Intellibills\logs\run.log`, read read-only, shows a poll every five
  minutes all through 12:01 to 12:36 today, with each poll writing for a few
  seconds.

**So if a poll lands inside the test's window, the live `run.log` grows and the
test fails. That has nothing to do with test ordering or shared state.**

This is unproven, because the failing run's output was not kept. **But it
predicts the next failure: the file that differs will be `run.log`, in the live
directory.**

**Flag, with the obvious fix.** The test's subject is the live `resolve.log`,
the one this suite once appended to. Comparing only that file in the live
directory would remove the outside writer and keep the check. That is one line
in `_live_sizes()`. **Offered, not done**, because you said to leave F3d.

**This also bears on the mutation runs.** The pipeline was up while they ran,
and none of them tripped this test.

---

## 5. Mutations

These were run through `tests\mutation_harness.py`. Each anchor is asserted to
match exactly once, each run prints its diff and runs the whole suite, and each
file is restored byte for byte. **The full suite was green first: 1936 passed,
2 skipped, 1597 subtests.**

| Mutation | Diff | Caught by |
|---|---|---|
| F3a embedded, literal back | `-email_outcomes.append(repo.get_receipt(receipt_id)["status"])` / `+email_outcomes.append("failed")` at 24 spaces | `ALateRaiseMovesTheEmailByTheReceiptTest` (route=embedded_image) only |
| F3a attachment, literal back | the same at 20 spaces | the same test (route=email_attachment) only |
| F3b capture, old key back | `-stats["post_extraction_errors"] += 1` / `+stats["extraction_failures"] += 1` at 16 spaces | `test_the_late_raise_is_counted_as_a_post_extraction_error` (route=inbox) only |
| F3b attachment, old key back | the same at 20 spaces | the same test (route=email_attachment) only |
| F3b embedded, old key back | the same at 24 spaces | the same test (route=embedded_image) only |
| F3b key not preset | `-"post_extraction_errors": 0,` | 13 failures, all in `tests\test_raised_extraction.py` |

**Each anchor needed its indentation.** The three counter lines are identical
apart from leading spaces, so every anchor starts with a newline. That way the
16-space line cannot match inside the 20- or 24-space ones. **Each mutation
reported one hunk.**

**The thirteen failures from the last mutation are expected.** Without the
preset key, the `+=` raises `KeyError` inside the `except`, which ends the poll.
Every late-raise test fails, along with the zero test.

---

## 6. Suite

**1936 passed, 2 skipped, 1597 subtests**, run before the commit. The figure
before this brief was 1932 and 1589.

- 4 new tests: the F3a test and the three F3b tests.
- 8 new subtests: 2 + 3 + 3.

**The commit adds no file to the production or test tree**, so the pre-commit
run stands.

---

## Decisions this brief did not settle

- **D1.** No guard for a missing receipt row in the F3a read. The row cannot be
  absent, as section 1 shows. A guard would add behaviour for a case that cannot
  arise.
- **D2.** The F3c comment states what the code shows, which differs from the
  brief's reasoning. See section 3.
- **D3.** One commit for the three, for the reasons given at the top.

## Flags, each with its fix

- **G1. A second stale comment on the capture route.** The `except` handler's
  comment ends "A raise AFTER the row was written came from inside that
  function, which has already published, and keeps the handling below
  unchanged." `a7dfcaa` changed that handling. **Obvious fix:** strike
  "and keeps the handling below unchanged" and say that it writes nothing.
  Comment only. **Offered.**
- **G2. No test drives a multi-receipt email through a late raise.** The ranking
  in section 1 was read, not driven. **Obvious fix:** one test with two
  attachments, one late-raising `ok` and one clean `failed`, asserting Failed
  Processing. **Offered.**
- **G3. The F3d check compares four live logs where one is its subject.** See
  section 4. **Offered, against your decision to leave it**, so only on your
  word.

## My own mistakes

1. **~~`d51fb28`~~ carries a file that is not mine.** The rename
   `2026-11-14_HANDOVER_consultant_session.md` to `archive\` was already staged
   by another session's work. I ran `git commit` without naming paths, so the
   rename went in with my two files. It is a 100% rename with no content
   change. **The fix is your call**, because it rewrites a commit:
   `git reset --soft HEAD~1`, then commit naming only `app.py` and
   `tests\test_raised_extraction.py`. The commit is unpushed, so nothing
   published changes. Next time, I will commit with paths named.
2. **I nearly accepted the brief's F3c reasoning without checking the copy's
   source.** I caught this by reading `file_review()` before writing the comment.

## State at the end

- `feat/console-phase0` is at ~~`d51fb28`~~ locally and `a3e4b5d` on origin.
  `a7dfcaa` and ~~`d51fb28`~~ are unpushed.
- No database writes and no OpenAI calls. `C:\Intellibills\logs\run.log` was
  only read.
- This report is untracked and uncommitted.
