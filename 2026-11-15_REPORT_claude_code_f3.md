# Report: the push, and F3

Written 2026-11-15, 12:12 to 12:30 GMT, by the clock (Europe/London; the
Windows shell prints `GMTST`, GMT Standard Time). By Claude Code, for the
consultant session. Instructions from Paul, in this session: push the branch,
make the F3 fix, leave F2 alone. F4 is confirmed.

**This report is uncommitted.**

| What | Outcome | Commit |
|---|---|---|
| Push `feat/console-phase0` | Done, a fast-forward of **66 commits**, not three | up to `a3e4b5d` |
| F3, a late raise writes nothing over its row | Built | **`a7dfcaa`**, **not pushed** |
| F2, the nine requests | Left alone, as instructed | none |
| F4, the inverted test | Paul confirmed: the design document has no ruling | none |

**Restart the pipeline to get `a7dfcaa`.** It runs the code it started with.

---

## 1. The push

**The push sent 66 commits, not three.** After `git fetch`,
`origin/feat/console-phase0` stood at `4ceada7`. The three commits sat on top
of 63 others that were never pushed, the oldest `f69aba8`, so they could not
go alone. **I asked before pushing, and Paul chose to push all 66.**

- `git push --dry-run origin feat/console-phase0`: `4ceada7..a3e4b5d`, a
  fast-forward.
- `git push origin feat/console-phase0`: `4ceada7..a3e4b5d`. No `--force`.
- After a fresh fetch, `git rev-parse HEAD origin/feat/console-phase0` gives
  `a3e4b5deb057d49ae314dca727a23674f4def11e` for both.

**`a7dfcaa`, this report's commit, is not pushed.**

---

## 2. F3, `a7dfcaa`

### 2.1 What was wrong

Each arrival route wraps both the extraction and `process_extraction_result()`
in one `try`. When that function raised after it had already saved this
attempt's row, published, filed any Review copy and logged the event, the
route's `except` wrote on top of it:

- a `failed` extraction row, which also set `receipts.status` to `failed`
  through `save_extraction()`'s default `update_status=True`
- an `extraction_failed` event, for a receipt that had been extracted
- **on the capture route only**, a copy of the inbox original into
  `Intellibills\Review\`

So an `ok` receipt became `failed`, and the record showed a failure that did
not happen.

### 2.2 The change

**The condition already existed.** Part 1 (`3fe5540`) added
`if repo.get_extraction_for_receipt(receipt_id) is None:` to each arrival
route's `except`. That branch handles a raise before any row was written, then
`continue`s. On an arrival route the receipt is new, so a row existing means
this attempt wrote it. **That is the same test `_retry_failed_receipts()`
makes since sub-step 10ay, expressed for a new receipt.**

**What changed is the other branch, in all three routes.** I listed every call
after the guard from the syntax tree before editing:

| Route | Removed | Kept |
|---|---|---|
| Capture inbox | `repo.save_extraction`, `file_review`, `_log_receipt` | `stats["extraction_failures"] += 1` |
| Email embedded image | `repo.save_extraction`, `_log_receipt` | the counter, `email_outcomes.append("failed")`, and the loop's `mark_processed()` after the `try` |
| Email attachment | `repo.save_extraction`, `_log_receipt` | the counter, `email_outcomes.append("failed")`, `repo.mark_processed` |

Each removed block was replaced by one `logger.info` line, worded as the retry
route's is. **Each replacement was made by a script that asserted its block
matched exactly once**, because the two email branches are near-copies.
Superseded wording is kept struck in the comments.

**Why the counter, the outcome and `mark_processed()` stay.** They are not
records of the receipt. The retry route keeps its equivalent counter in the
same situation. `mark_processed()` is `INSERT OR IGNORE`. `email_outcomes`
decides which mailbox folder the email moves to, and that is flag F3a.

### 2.3 The test, red first

`test_a_late_raise_writes_nothing_over_the_row`, in
`tests\test_raised_extraction.py`, has one subtest per arrival route. Each
drives an `ok` extraction through a real `process_once()`, makes
`copy_for_published_receipt()` raise after the publish, and asserts three
things: one extraction row, status `ok`, and no `extraction_failed` event.

**Red, quoted, on all three routes before the change:**

~~~~text
E               AssertionError: 2 != 1 : a failed row was written on top
SUBFAILED(route='inbox') ...
SUBFAILED(route='email_attachment') ...
SUBFAILED(route='embedded_image') ...
~~~~

**Green after.**

**Three mutations, one per route.** Each puts a write back
(`repo.update_receipt_status(receipt_id, "failed")`) in front of that route's
new log line, anchored once. Each changed one hunk, and each was caught by its
own route's subtest. They also tripped the test in 2.4, because they ran
before I corrected it; see mistake 1.

### 2.4 An existing test that pinned the old mechanism

The full suite went red once after the change, with
`tests\test_embedded_shared_pipeline.py::TheSharedFunctionIsCalledTest::test_the_exception_branch_still_writes_its_own_row`.
It asserted that `repo.save_extraction` is called somewhere inside the
embedded-image loop, so that "a failed extraction leaves a receipt with no
extraction at all" could not happen.

**What it protects still holds.** Since part 1 a raised extraction gets its row
from `process_extraction_result()` through `raised_note`, and
`tests\test_raised_extraction.py` asserts one row per route. **Only the
mechanism it named has gone.** I rewrote it, old wording struck, to assert the
loop makes exactly one `process_extraction_result(..., raised_note=...)` call.
I also struck one sentence in the neighbouring test's docstring that said
`save_extraction()` "survives in the `except` branch".

### 2.5 Suite

**1932 passed, 2 skipped, 1589 subtests** after the change, run before the
commit. The commit adds no file, so that run stands.

---

## Flags

**F3a. On the email routes, a late raise still moves the email to
`INBOX.Failed Processing`.** The branch still appends `"failed"` to
`email_outcomes`, so an email whose receipt is `ok` lands in the failed folder.
That is a mailbox move, not a database record, so I left it under "write
nothing". **Obvious fix:** append the receipt's real status, read with
`repo.get_receipt(receipt_id)["status"]`, in both email branches. One line
each, one test. **Offered.**

**F3b. The `extraction_failures` counter still counts a late raise as a failed
extraction** in `runs.ndjson`, although the extraction succeeded. The retry
route does the same with `auto_retry_errors`, which is at least honestly named.
**Obvious fix:** count it under a name that says what happened, such as
`post_extraction_errors`, on the three arrival routes. **Offered, and it
changes a field in the run summary, so it is your call.**

**F3c. A stale comment.** The capture route's `finally` says the move must come
after "the failure branch above copies the original into the Review folder",
and that branch no longer does. **Obvious fix:** strike the clause. Comment
only. **Offered.**

**F3d. A test failed once and has not failed since.**
`tests\test_logging_setup.py::SuiteWritesNoLogsTest::test_running_a_cli_writes_to_the_redirected_logs_dir_not_the_real_one`
failed in the embedded-image mutation run only. It passed in two full runs
since and when run alone. **I have not investigated it.** If it fails again, it
is worth a look, because it guards the live log folder.

---

## My own mistakes

1. **I ran the F3 mutations before the full suite was green.** The full run
   that came just before them had one failure, the stale test in 2.4, and I
   started the mutations anyway. Their verdicts still hold, because each was
   caught by the route subtest written for it, and that is what each lists. But
   the baseline should have been green first.
2. **I was ready to push without counting the commits.** The fetch and the log
   showed 66, not the three the instruction named, before anything was sent.
   That is why I asked first.

## State at the end

- `feat/console-phase0` is at `a7dfcaa` locally and `a3e4b5d` on origin.
- No database writes and no OpenAI calls.
- The other sessions' modified `.md` files and the staged handover rename are
  untouched and in no commit of mine.
- This report is untracked and uncommitted.
