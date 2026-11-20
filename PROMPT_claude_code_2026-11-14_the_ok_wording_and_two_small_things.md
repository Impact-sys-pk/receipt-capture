# Brief: the word "ok" in two places, a construction, and a stale example

Written 2026-11-14 by the consultant session, after reading both of the
evening's reports in full and verifying their claims in the code. Every part is
one of your own flags, each put to Paul on its own and each answered.

**Three parts, one commit each, in this order.** Parts 1 and 2 of your flags go
together as part 1 here, because they are the same change to the same lines.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## Part 1. The log lines and the function name. Paul's decisions: both

### The problem, in one sentence

`find_ok_by_hash()` now finds a `bank_attachment` as well as an `ok` receipt,
and two log lines and the function's own name still say `ok`.

### Not "finished". Paul's decision, and the reason is the one that matters

You offered "finished receipt" and `find_finished_by_hash()`. **He took the
other option.** "Finished" is a new word for this system, so it would have to be
defined and then kept in step with
`config.HASH_DUPLICATE_STATUSES` by hand. **The fault these two lines keep
repeating is that they assert a status nobody read**, which is what amendment
571 corrected in them this morning and what tonight's `e4e1d47` reintroduced.
Renaming the assertion does not remove it.

### What to build

**The refusal line prints the status it actually found.** That means
`find_ok_by_hash()` returns the matched receipt's status beside its id, and the
line reads, in this shape:

    capture duplicate by hash of bank_attachment receipt {id}, moving inbox pair to Processed: {name}

**The allow line has no status to print**, because it matched nothing in the
refused set. It says what it did, in this shape:

    capture hash matches {id} but nothing that blocks a resend, allowing reprocessing {name}

**The function is renamed `find_blocker_by_hash()`. Paul's decision**, taken so
the code and the log use one word for one idea: it answers whether there is a
receipt with these bytes that blocks a resend.

**The wording above is a shape, not a string to copy.** Say in the report what
you wrote and why, and check `tests\test_hash_duplicate_ok_only.py` lines 409
and 416, which pin the current wording and will need changing with it.

### Where it reaches

Three call sites in `app.py`, found by the call and not by line number; two
source guards; the new test file; and the two log lines at roughly `app.py` 2027
and 2056. **Enumerate the references yourself and print the set.**

### What must not change

**No behaviour.** The set of receipts that block a resend is unchanged, and
`config.HASH_DUPLICATE_STATUSES` stays the one place it is written. If any
outcome changes by a receipt, stop and say so.

---

## Part 2. `type(validation)(...)` at `worker\extraction_pipeline.py:418`. Paul's decision: change it

That line is **not** the defect `be2e534` fixed. It passes `notes` and keeps the
existing ones, and it is correct today. Read it before changing it.

**Why it is being changed anyway, and this is the reason to write into the
commit message rather than "consistency".** `type(x)(...)` is the construction
that hid the dropped note: it reads as though it handles any type, and that is
why the arm which dropped `notes` went unread for months. Naming the class
removes the disguise. Two lines up, the same function now says
`ValidationResult(...)` by name.

Build it as `ValidationResult(...)`, the import being there already.

**Flag anything else in the tree built the same way** rather than sweeping for
it unasked, and say how many you found.

---

## Part 3. The mutation harness's own worked example. Paul's decision: do it

`tests\mutation_harness.py`'s module docstring shows how to write a mutation,
and its example is anchored on
`'if existing and repo.is_recorded_and_filed(existing):'`, a line that no longer
occurs in `app.py` after `3628c35`.

**The consultant session confirmed on the syntax tree that the example is inside
the module docstring**, so nothing runs it and no test reads it. **It is still
worth fixing**: the harness is what every session uses to prove a mutation, and
its own example now shows an anchor that would match zero times, which is the
failure the same docstring warns about two paragraphs later.

Repoint it at a line that exists. The natural one is the guard the three routes
share after part 1's rename. **Part 1 changes that function's name and its
return, so this part goes last or the example is written twice.**

**Check the rest of that docstring at the same time** for any other sentence
that names something deleted on 2026-11-14, and say what you found.

---

# Evidence expected

- Red before green, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit, and run again after a commit that adds a
  file.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering all three parts, to
`2026-11-14_REPORT_claude_code_the_ok_wording.md` in the repository root,
uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
