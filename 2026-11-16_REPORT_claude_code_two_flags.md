# Report: two flags and the stale hash

Written 2026-11-16, 12:17 to 12:52 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_the_two_flags_and_the_hash.md`.

**This report is uncommitted.**

| Item | Outcome | Commit |
|---|---|---|
| 1. A test of an email carrying several receipts through a late raise | Built, both email routes, two cases | `1f9bb91` |
| 2. The second stale comment on the capture route | Corrected, old clause struck | `1f9bb91` |
| 3. The F3d check | Left untouched, as decided | none |
| 4. The stale hash in my F3 flags report | Struck and named, with one line saying why | untracked file |

**`1f9bb91` is not pushed.** It changes a comment and adds tests, so a restart of
the pipeline gains nothing from it.

Items 1 and 2 share one commit. The production change is three comment lines, and
the brief's two items touch the same handler's behaviour.

---

## 1. The multi-receipt test

### Which routes, and why both

**Two routes can carry several receipts on one email**: the attachment loop
(several attachments) and the embedded-image loop (several images in the body).

**One email reaches only one of them.** I read this in `worker\email\reader.py`:
`fetch_emails_without_attachments()` keeps an email only if
`not _has_attachments(msg)`, and that function is what feeds the embedded loop.
So an email with any attachment never reaches the embedded loop.

**Each route has its own late-raise branch**, so **the test covers both** as
subtests.

The capture route carries one file per item and moves no email, so it is out of
scope.

### The test

`AnEmailOfSeveralReceiptsGoesByItsWorstTest` in `tests\test_raised_extraction.py`
drives a real `process_once()` through `resolution_fixtures.Routes`:

- **The extractor** is `test_embedded_email_routing.Extractor`, which gives a
  result per filename.
- **The two payloads differ**, so the second document is not a hash duplicate of
  the first.
- **Only `late_ok.pdf` raises late.** The patched `copy_for_published_receipt()`:
  - raises for that receipt
  - asserts the receipt is `ok` when it does
  - calls the real function for the other receipt, so that one publishes as it
    would live
- **The test checks the late raise happened exactly once**, so it cannot pass
  with no late raise at all.

**Two cases, on both routes:**

1. **`test_a_late_raising_ok_and_a_failed_receipt_go_to_failed_processing`.** This
   is the brief's case: a late-raising `ok` receipt plus a genuinely `failed` one
   goes to `INBOX.Failed Processing`.
2. **`test_a_late_raising_ok_and_a_clean_ok_go_to_processed_receipts`.** This is
   my addition: a late-raising `ok` receipt plus a clean `ok` one goes to
   `INBOX.Processed Receipts`. See decision D1.

### Red first, and why it had to be by mutation

**Both cases passed against the code as committed**, which is expected:

- **The brief's case cannot be made red through F3a.** Before F3a, the late raise
  appended `"failed"`, and the other receipt is `failed` anyway, so the folder was
  Failed Processing before and after.
- **Only a change to the ranking turns it red.** As the brief allows, the
  evidence is a mutation.

**Ranking mutation: `ok` moved above `failed` in `EMAIL_OUTCOME_FOLDERS`:**

~~~~diff
+    ("ok", "INBOX.Processed Receipts"),
     ("failed", "INBOX.Failed Processing"),
     ("needs_review", "INBOX.Needs Review"),
     ("possible_duplicate", "INBOX.Possible Duplicate"),
-    ("ok", "INBOX.Processed Receipts"),
~~~~

The anchor was the four-row block, matched once. The diff shows two hunks
because a moved line is a deletion plus an insertion.

**The result was 19 failures. Both routes of the new test are among them:**

~~~~text
SUBFAILED(route='email_attachment') tests/test_raised_extraction.py::AnEmailOfSeveralReceiptsGoesByItsWorstTest::test_a_late_raising_ok_and_a_failed_receipt_go_to_failed_processing
SUBFAILED(route='embedded_image') tests/test_raised_extraction.py::AnEmailOfSeveralReceiptsGoesByItsWorstTest::test_a_late_raising_ok_and_a_failed_receipt_go_to_failed_processing
~~~~

**The other 17 failures are existing tests.** That includes four in
`TheWorstOutcomeWinsTest` in `tests\test_embedded_email_routing.py`, one in
`tests\test_one_ranking_both_paths.py`, and twelve mixed-outcome subtests across
both paths. **That differs from the brief.** The rule that an email goes to its
worst receipt was already driven, including emails mixing `ok` and `raised` on
both paths. **What had not been driven was a late raise on an email carrying
several receipts**, and that is what this test adds.

**The companion case is red without F3a**, on each route, by mutation:

| Mutation | Diff | Caught by |
|---|---|---|
| F3a embedded reverted | `-email_outcomes.append(repo.get_receipt(receipt_id)["status"])` / `+email_outcomes.append("failed")`, 24 spaces | `test_an_ok_receipt_moves_its_email_to_processed_receipts` and **`test_a_late_raising_ok_and_a_clean_ok_go_to_processed_receipts`**, both `route='embedded_image'` only |
| F3a attachment reverted | the same at 20 spaces | the same two, `route='email_attachment'` only |

**The anchors started with a newline**, so the 20-space line cannot match inside
the 24-space one. Each reported one hunk, and each file was restored byte for
byte.

---

## 2. The capture route's comment

The clause was struck, not deleted, with the new wording beside it:

~~~~diff
                 # written came from inside that function, which has already
-                # published, and keeps the handling below unchanged.
+                # published, ~~and keeps the handling below unchanged.~~ and
+                # the handling below writes nothing over that row and logs the
+                # raise. Changed by F3, commit a7dfcaa, 2026-11-15.
~~~~

Nothing else in the handler changed. `git diff app.py` before the commit showed
only this hunk.

### Other clauses in that comment: one is wrong, flagged and not fixed

**"which has already published" is not always true. See flag H1.** The rest reads
true:

- the raise-before-row branch
- `failed`
- that it is published
- the history about the photo of four receipts

---

## 3. The F3d check

**Unchanged.** It is not narrowed, and has no skip and no tolerance.

**The prediction stands**: if it fails again, the file that differs will be the
live `run.log`.

**It did not fail in this brief's runs:**

- the full suite before the mutations
- the three mutation runs
- the rerun described in mistake 2

---

## 4. The hash

The report `2026-11-15_REPORT_claude_code_f3_flags.md` mentions `d51fb28`
**10 times**: I counted 10 lines with grep and confirmed it with a string count.
**All 10 are struck.**

The struck hash is followed by `f3850b0` **only where the sentence is true of
`f3850b0`**:

- the three table rows
- "Restart the pipeline to get"
- the `runs.ndjson` line

**Where the sentence is true only of the old commit**, the struck hash stands
alone:

- "is not pushed"
- "also carries a file it should not"
- "carries a file that is not mine"
- the two lines under "State at the end"

**One line was added under "This report is uncommitted"**, saying why the hash
changed and naming `2026-11-16_REPORT_claude_code_the_remade_commit.md`.

I read the file back afterwards: no unstruck `d51fb28` remains, and there are no
tab characters. See mistake 1.

---

## 5. Suite

- **The full suite was green before the mutations started: 1938 passed, 2 skipped,
  1601 subtests**, with the comment and the tests already in place.
- That is up from 1936 and 1597 by **2 tests and 4 subtests**: two cases, two
  routes each.
- **That run took 445 seconds against about 140 yesterday.** The mutation runs
  took 323 to 353 seconds each. I did not investigate why.
- **The commit adds no file**, so the pre-commit run stands.

---

## Decisions this brief did not settle

- **D1. A second case.** The brief asked for a late-raising `ok` plus a genuine
  failure. That case is decided by the ranking alone and cannot tell whether F3a
  is there. The companion case (late `ok` plus clean `ok` goes to Processed
  Receipts) is the one that shows F3a holds on an email carrying several receipts,
  and it was cheap beside the first. **Remove it if you would rather keep to the
  letter.**
- **D2. The late raise is selected by filename** in the patched copy (rather than
  by status), with the status asserted. Selecting by status would have raised for
  both receipts in the companion case.

## Flags, each with its obvious fix

**H1. A raise between the row and the publish leaves a receipt that is saved and
never published.**

In `process_extraction_result()`, these calls sit after `repo.save_extraction()`
and before `publish_receipt()`, enumerated from the syntax tree:

- `categorisation_engine.categorise`
- `resolve_against_chart`
- `repo.save_categorisation`
- `make_enriched_sidecar` (twice)
- `categorisation_engine.vendor_key_for`
- `file_review`
- `repo.update_receipt_status` (twice)
- `repo.set_duplicate_of`

**If any of them raises:**

- the row exists, so the route takes the late-raise branch
- that branch has written nothing since `a7dfcaa`
- **so no item reaches `Intellibills\Incoming\` and the receipt is on no screen**

That is the same failure the raised-extraction brief closed for raises *before*
the row.

**It predates F3.** Before `a7dfcaa`, the branch wrote a `failed` row but still
published nothing. Every late-raise test so far raises in
`copy_for_published_receipt()`, which comes after the publish, so none of them
reaches this window.

**Obvious fix:** in the late-raise branch, publish when the receipt has no
`published` row in `publish_events`.

**That is a decision about behaviour, so it is flagged and not offered as small.**
The comment's "which has already published" is wrong in exactly this window, and
should be corrected with whatever is decided.

**H2. The harness lists only the first 15 tests that caught a mutation.**
`tests\mutation_harness.py` prints `... N more`. Both of the new test's failures
were in the hidden four. See mistake 2.

**Obvious fix:** print the whole list. It is one line in the harness, and a test
file change only. **Offered.**

## My own mistakes

1. **The first edit of the hash produced three errors, all caught on reading back
   and corrected before anything else ran.**
   - **I asserted 11 occurrences where there are 10.** I had counted grep lines
     carelessly. The assertion stopped the script, which is what it was for.
   - **A blind replace wrote `f3850b0` into five sentences true only of
     `d51fb28`**, such as "carries a file that is not mine". I corrected each by
     an anchored edit asserted to match once.
   - **A `\t` in a path became a real tab**, because the backslash was consumed on
     its way into Python. **I then misread the `repr` output and thought it was
     fixed when it was not**: a real tab and a backslash followed by `t` both
     print as `\t` in a `repr`. A character count found it, and I rewrote it with
     `chr(92)`.
2. **I nearly read the ranking mutation as evidence for the new test** when its
   name was not in the visible list. The harness cut the list at 15. I reran that
   mutation and printed all 19 before claiming it. That rerun is a fourth full
   suite run, also clean apart from the mutation.

## State at the end

- `feat/console-phase0` is at `1f9bb91` locally and `f3850b0` on origin.
  **`1f9bb91` is unpushed.**
- The staged handover rename is still staged.
- The other sessions' modified `.md` files are untouched.
- No database writes and no OpenAI calls.
- This report and the edited F3 flags report are untracked.
