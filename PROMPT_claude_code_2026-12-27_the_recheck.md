# Brief: a hand edit reaches the Dashboard at the next poll

Written 2026-12-27 at 09:57 GMT by the Cowork consultant session. Clock read in the reply that
states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-12-27_REPORT_claude_code_the_recheck.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired.

**Figures.** Enumerate each set yourself and print the enumeration whole. Where this brief states
what the consultant session read, check it against the code and say in your report what you found.
Do not repeat a figure back from here.

**Nothing is pushed in this brief.**

**Full paths, every time.** Never write either product name bare. `CLAUDE.md` carries the rule.

---

## Why this exists

Section 6 of `C:\LastingImpact\receipt_capture\2026-12-27_REPORT_claude_code_the_fingerprint.md`
recommends rechecking a client on the books file's modification time rather than on its `savedAt`,
because a hand edit moves one and not the other, and because a date-only edit changes what Beancount
checks while leaving the fingerprint alone. Paul read it and decided to have it.

**What it fixes, and for what.** Today a hand edit to a books file reaches the Dashboard only when
the pipeline next restarts. Every migration on this project has been a hand edit, and the whole
point of the fingerprint built this morning is to tell Paul when one has left the figures stale. A
check that does not run until a restart tells him late.

## Part 1. The change

`run()` in `C:\LastingImpact\receipt_capture\worker\ledger_check.py` keeps, per client, the
`savedAt` it last checked, and skips a client whose `savedAt` has not moved. The unreadable branch
already keys on `st_mtime_ns` instead, for the same reason.

**Key every client on the file itself, not on a value inside it.**

**Judge for yourself whether the key should be the modification time alone, or the modification time
with something else beside it**, and say in your report which you chose and why. One thing to weigh:
a restore from a backup can put old content back under a new or an old time, and this project's
Books folders are full of backups from migrations.

**The first run still takes every client.** `State.seen` is None until then, and its docstring names
`savedAt`, so it needs rewriting with whatever you choose.

## Part 2. The cost

OneDrive can rewrite a file's modification time with no change to its content, and every such touch
now costs a full check of that client: generate the ledger, load it in Beancount, compare.

**Measure and report, on the six live books files:**

- what one `check_one()` costs per client, worst and typical
- what a poll costs when nothing has changed
- what a poll costs when OneDrive has touched all six

**If that is too dear, say so and say what you would do instead.** Comparing the file's size and
content hash before generating is one answer. Do not build a second mechanism without reporting
first.

## Part 3. Tests

Red before green, with the failing output quoted, and a mutation per behaviour anchored once and
printing its own diff. The behaviours worth a mutation each: a file whose content changed but whose
`savedAt` did not, which must be rechecked; a file nothing has touched, which must be skipped; the
first run, which must take every client; and a client whose file has gone, which must still be
dropped from the results.

Run the whole suite and say what it returned. **Run a baseline before you change anything**, which
the 2026-12-27 report records as not done.

## Part 4. Commit

`git add` for every new file, and run the whole suite again after any commit that adds one, because
two source guards sweep the git-tracked set rather than the working tree. Say what each run
returned.

---

## What is not yours

Anything under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\` or
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\`.

## One thing you do not need to check again

`_js_number()` was compared against V8 this morning by the consultant session: 6,526 doubles,
including 4,000 random bit patterns and the layout boundaries, with no mismatch, and the whole
serialisation agreed on `Client_007-books.json`, on `Client_003-books.json` and on a synthetic file
holding integral floats, negative zero, subnormals, unicode, control characters and lines with
fields missing. Section 9 of your 2026-12-27 report rated that medium-high and asked for a browser
to print them. One has.
