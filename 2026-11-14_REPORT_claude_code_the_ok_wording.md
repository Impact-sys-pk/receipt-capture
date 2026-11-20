# Report: the word "ok" in two places, a construction, and a stale example

Written 2026-11-14 at 23:09 GMT by Claude Code, working
`PROMPT_claude_code_2026-11-14_the_ok_wording_and_two_small_things.md`. The
time is from this machine's clock (`GMTST`, Europe/London in November).

**Nothing in `2026-07-25_BUILD_STATUS.md` or `2026-11-14_LIST_outstanding_items.md`
was touched.** Nothing was pushed. This report is uncommitted.

| Part | Commit | Suite after the commit |
|---|---|---|
| 1. The log lines and the function name | `4a82796` | 1909 passed, 2 skipped, 1543 subtests |
| 2. `type(validation)(...)` named as `ValidationResult(...)` | `2693342` | 1910 passed, 2 skipped |
| 3. The mutation harness's example | `e8f95b2` | 1910 passed, 2 skipped |

No commit added a file.

---

## Part 1. The log lines and the function name. Commit `4a82796`

### The set, before the change

From the syntax tree: **22 code references** to `find_ok_by_hash`:

- the definition in `worker/database/repository.py`;
- three calls in `app.py`, all in `process_once()`;
- 18 test calls, across `test_hash_duplicate_ok_only.py` (9),
  `test_discard_client_copy.py` (6), `test_attached_document.py` (3) and
  `test_step10f_duplicates.py` (1).

**Three more as strings inside source guards**: the call-site guard in
`test_step10f_duplicates.py`, the caller map in `test_stage4_client_copy.py`, and
the selector sweep in `test_attached_document.py`.

**61 lines in all** across nine `.py` files, prose included.

After the change, one line names the old name: a deliberate struck mention in
the new function's docstring.

### What was built

- **`Repository.find_blocker_by_hash()`**, returning a **`HashBlocker`** named
  tuple of `receipt_id` and `status`, or `None`. The query gained `r.status` in
  its `SELECT`. **The `WHERE` clause is unchanged**, so the set of receipts that
  block a resend is unchanged, and `config.HASH_DUPLICATE_STATUSES` is still the
  one place that set is written.
- **At each call site**, `blocker = repo.find_blocker_by_hash(...)`, then
  `if blocker:` and `existing = blocker.receipt_id`. Every line after it is
  unchanged, so the embedded and attachment routes log and record exactly what
  they did before.

### The two log lines, as written, and why

| Before | After |
|---|---|
| `capture duplicate by hash of ok receipt {id}, moving inbox pair to Processed: {name}` | `capture duplicate by hash of {status} receipt {id}, moving inbox pair to Processed: {name}` |
| `capture hash matches {id} but no ok receipt, allowing reprocessing {name}` | `capture hash matches {id} but nothing that blocks a resend, allowing reprocessing {name}` |

**Why**: the refusal line prints the status the lookup read, so it can never
assert one it did not read. The allow line matched nothing in the blocking set,
so it has no status to print, and it now says what it decided in the same word
the function uses. Both follow the brief's shape exactly; I found no reason to
depart from it.

**The two pinned tests** in `tests/test_hash_duplicate_ok_only.py` changed with
the wording:

- `test_a_refusal_names_the_ok_receipt` became
  `test_a_refusal_names_the_status_it_found`, with a subtest per blocking status.
- `test_an_allowance_names_no_status_it_did_not_test` now asserts
  "nothing that blocks a resend" and the absence of "ok receipt".
- The lookup tests now assert the whole return, for example
  `("r-att", "bank_attachment")`.

**Red first**: 24 failed, mostly `no attribute 'find_blocker_by_hash'`. One
failure is the fault itself:

```
AssertionError: 'by hash of bank_attachment receipt r-1,' not found in
'INFO:app:capture duplicate by hash of ok receipt r-1, moving inbox pair to Processed: shell.jpg'
```

**The call-site guard** (`test_all_three_hash_call_sites_read_the_same_way`) now
looks for `if blocker:`, with the old `if existing:` struck in its comment.

| Mutation | Caught by |
|---|---|
| refusal line asserts `ok` again | the `bank_attachment` subtest of `test_a_refusal_names_the_status_it_found` |
| lookup reports `"ok"` whatever it read | that subtest, and `test_a_bank_attachment_is_found_too` |

---

## Part 2. `type(validation)(...)` named. Commit `2693342`

**Read before changing.** `worker/extraction_pipeline.py`, the unresolved-client
branch: `type(validation)(status="needs_review", notes=list(validation.notes or [])
+ [reason])`. Correct today: it keeps the existing notes and adds the reason. It
is now `ValidationResult(...)`. The import was already there from `be2e534`.

**Red first**, with a source guard, because the behaviour cannot differ:
`test_the_pipeline_names_the_class_it_builds` in
`tests/test_reference_veto_removed.py` walks the syntax tree for a call of the
shape `type(x)(...)`. Before the change: `Lists differ: [422] != []`.

**The commit message gives the reason the brief asked for**: `type(x)(...)` is
the construction that hid the dropped note, and naming the class removes the
disguise.

**The same construction elsewhere, enumerated from the syntax tree across every
`.py` outside `.history`, `archive` and `.venv`: three, of which this was one.**
The other two are flagged, not changed:

- `worker/resolution/service.py:1247`. The same unresolved-client branch on the
  resolve path. It keeps the existing notes.
- `worker/resolution/service.py:1282`. `type(validation)(status="ok", notes=[])`,
  which **drops the notes on purpose**: a person filed the receipt, and the
  failed checks it overrides are logged at WARNING on the line above.

Both are correct today. The fix for each is `ValidationResult(...)`, with the
import added to `service.py`, and the same guard extended to that file. Small;
offered.

| Mutation | Caught by |
|---|---|
| `type(validation)(` put back | `test_the_pipeline_names_the_class_it_builds`, alone |

---

## Part 3. The mutation harness's example. Commit `e8f95b2`

**The new anchor** is
`blocker = repo.find_blocker_by_hash(intake.file_hash, receipt_client_id)`, the
capture route's call after part 1, with `new='blocker = None'`.

**Evidence, from the harness's own `replace_once()` against `app.py`**:

```
old example: REFUSED, the anchor appears 0 times and must appear once.
shared line: REFUSED, the anchor appears 2 times and must appear once.
new example: matches once, accepted
```

**Why not the shared line.** The embedded and attachment routes both read
`blocker = repo.find_blocker_by_hash(file_hash, client_id)`, at 20 and 16 spaces.
The shorter is a substring of the longer, so it matches twice. That is the trap
the same docstring describes, so I added a paragraph saying why the example uses
the capture line.

**Then run for real** as a mutation: the docstring's example, unchanged, was
caught by twelve failures across five test files. These included the 10f.22
route-verdict test, the call-site guard, and the incident and refusal-record
subtests on the phone and Add Receipts routes.

**The rest of the file, checked for names deleted on 2026-11-14.** I searched
the whole file, not only the docstring, for `is_recorded_and_filed`,
`find_ok_by_hash`, `_unique_path`, `_on_disk`, `INTELLITAX` and `FIRM001`. The
only hit was the example's old anchor. Nothing else.

No test reads the docstring, and I did not add one, because a check on code must
not read prose (`CLAUDE.md`). The `replace_once()` run above is the evidence.

---

## Flags. Not repaired

1. **The two `type(validation)(...)` constructions in
   `worker/resolution/service.py`**: see part 2. Offered.
2. **The test file is still called `tests/test_hash_duplicate_ok_only.py`**, and
   its subject is now the blocking set, not `ok` alone. Fix:
   `git mv` to `tests/test_hash_duplicate_blocker.py`. Two docstrings and one
   comment cite it by name, and they would follow. Small; offered.

## My own mistakes

- **`sed -i` in this shell rewrote three files from CRLF to LF**: `config.py`,
  `worker/database/repository.py` and `worker/extraction_pipeline.py`. Found by
  counting line endings after the edit.
  - **No harm to the history**: `.gitattributes` says `* text=auto eol=lf`, Git
    stores them as LF either way, and the commit is 2 lines in `config.py`, not a
    rewrite.
  - **Why I left them LF**: LF is the repository's declared convention, and 142
    of the 192 tracked `.py` files were already LF in the working tree against 42
    CRLF.
  - **The same is likely true of earlier `sed -i` sweeps tonight**, for example
    the test files in the TESTFIRM001 commit. I did not check which files were
    CRLF before them.
  - **Stated so nobody is surprised** by a working copy whose endings changed
    under them.
- **I confirmed the harness anchors only after editing the docstring's prose**,
  in the same step. The anchor was checked before the commit, so nothing wrong
  was committed.

## Confidence

- **High that no outcome changed in part 1.** That rests on the `WHERE` clause
  being untouched, every route test passing, and the full suite after the
  commit.
- **High that each of the three changes is pinned.** That rests on the red runs
  quoted above and on each mutation caught where expected.
- **High that the three `type(x)(...)` calls are the whole set**, because they
  were walked from the tree. That claim is about `.py` files outside `.history`,
  `archive` and `.venv`.
