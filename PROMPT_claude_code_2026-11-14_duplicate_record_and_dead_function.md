# Brief: a record on every refusal, and a function with no caller

Written 2026-11-14 by the consultant session, after reading
`2026-11-14_REPORT_claude_code_duplicates_and_two_flags.md` in full and
verifying its claims in the code. Both parts are your own flags 2 and 3 from
that report, each put to Paul on its own and each answered yes.

**Two parts, one commit each, in this order.** Part 1 adds, part 2 removes, so
part 1 first.

**Work this AFTER `PROMPT_claude_code_2026-11-14_three_one_line_fixes.md`**,
which edits the same three call sites in `app.py` and the same
`tests\test_attached_document.py`.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## Part 1. A duplicate refusal leaves a record on every route

### Paul's decision, 2026-11-14: do it

### What the three routes write today, read by the consultant session

| Route | `app.py` | On a refusal |
|---|---|---|
| Email attachment | 2236 | `_log_receipt(... "duplicate_skipped", duplicate_of=, duplicate_reason="file_hash_match")`, a `processed_attachments` row, and a WARNING |
| Embedded image | 1689 | A `processed_attachments` row naming the existing receipt, and an INFO line. No event-log row |
| Capture inbox | 2012 | The inbox pair moves to `Processed\`, and an INFO line. No event-log row and no database row |

**Line numbers go stale and this brief's may already have.** Find the three by
their `find_ok_by_hash()` call, not by number.

### What to build

The attachment route's `_log_receipt()` call, on the other two, writing the
same `duplicate_skipped` event with `duplicate_of` and
`duplicate_reason="file_hash_match"`.

**Decide and state what each route puts in the fields the attachment route
fills from an email**, since neither of the other two has a message or an
attachment. Say what you chose for each and why, rather than passing an empty
string without saying so.

### Why it is worth doing now rather than before

**Until 2026-11-14 the block could not fire before Post**, because it asked
`filed_path`, which the client folder copy writes at Post. Item 34 made it fire
on arrival. **So silent refusals start happening for real**, and a document
that vanishes with no searchable record is the one Paul would be trying to
explain.

### What it costs, established rather than assumed

**Nothing downstream reads these events.** The consultant session enumerated
`receipt_events` across the production tree: two writers, `app.py` and
`worker\extraction_pipeline.py`, and no reader, and
`IntelliBooks-Desktop-v3.html` holds zero references to it.

**Check that yourself before relying on it.** If you find a reader, say so and
stop, because a new event kind reaching a consumer is a different decision and
is Paul's.

---

## Part 2. `is_recorded_and_filed()` has no caller. Delete it

### Paul's decision, 2026-11-14: do it

### The set, enumerated by the consultant session and to be enumerated again by you

No production caller: the definition at `worker\database\repository.py:1521`
and nothing else across 66 production `.py` files, from the syntax tree.

Thirteen test calls in four files: `tests\test_discard_client_copy.py` 7,
`tests\test_step10f_duplicates.py` 3, `tests\test_attached_document.py` 2,
`tests\test_stage4_client_copy.py` 1. **Count again. Part 1 of this brief and
the previous brief both touch test files.**

### What to do with each test

**A test that exists only to exercise this function goes with it.** A test that
calls it to set up or assert something else is repointed at
`find_ok_by_hash()`, and you say which you judged to be which and on what
ground. **If a test's subject is the rule itself rather than the function**,
say so and keep it against the new function.

**`increment_firm_vendor_count()` was deleted the same way at amendment 344.
Follow that commit's shape.**

### What must be kept

**The reasoning in its docstring is history and stays.** Amendment 303 on why a
`needs_review` receipt must not count as filed, and Paul's decision of
2026-09-22 on `status <> 'discarded'`, are both in the amendment record of
`2026-07-25_CONSOLE_DESIGN.md` already. **Say in the report that you checked
they are there before the function went**, naming the amendments you found, so
nothing is lost with the code.

**Docstrings elsewhere that describe amendment 303 through this function** need
their sentence repointing rather than deleting, so no live comment names a
function that no longer exists. That is part 1 of the previous brief's rule
applied here.

---

# Evidence expected

- Red before green, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit, and run again after a commit that adds a
  file.
- Any claim about a set enumerated and printed whole, not estimated.
- For part 2, a guard or a test that fails if the name comes back, in the shape
  part 1 of the previous brief used for `_unique_path`.
- Flag, do not fix. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering both parts, to
`2026-11-14_REPORT_claude_code_duplicate_record_and_dead_function.md` in the
repository root, uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
