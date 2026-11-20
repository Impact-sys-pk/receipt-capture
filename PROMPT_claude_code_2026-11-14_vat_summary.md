# Brief: where the extractor reads net and VAT, and two small things

Written 2026-11-14 by the consultant session, **and extended 2026-11-15 with items 41 and 42**,
which are your own flags from `2026-11-14_REPORT_claude_code_the_ok_wording.md`.
For Claude Code.

**Three parts, one commit each. Item 36 is part 1 and is the whole of the work;
41 and 42 are small and ride along because they touch other files.**

**36 IS PROVED DIFFERENTLY FROM THE OTHER TWO AND THE REPORT MUST KEEP THEM
APART.** No test can prove the model now reads the printed VAT summary, so part
1's proof is a live run and Paul's eyes, while parts 2 and 3 are settled by the
suite. **Do not let the confidence from one carry into the other**: say for each
part what its claim rests on.

---

## Part 1. Item 36, where the extractor reads net and VAT

### What you own in this part

`worker\extraction\openai_vision.py` and whatever it needs around it. **Parts 2 and 3 name their own files and touch nothing here.**

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`.** This is an
outstanding item rather than a step.

### Why this exists

**Amendment 569 of `2026-07-25_CONSOLE_DESIGN.md`, item 36. Read it there.** In
short, and all of it read off Paul's machine on 2026-11-14:

One Shell forecourt receipt went through the pipeline twice within two seconds.
The receipt prints its own VAT summary, two lines and a total of
`Nett 42.60, VAT 8.51`. One extraction returned those figures. The other
returned `42.63` and `8.48`, **which appear nowhere on the document**. Both are
`gpt-4o`'s own, read from `extractions.raw_response`, and nothing downstream
computed them.

**The validator cannot catch it.** 42.63 plus 8.48 is 51.11, so the wrong read
is internally consistent and published `ok` at high confidence carrying a VAT
figure that is not on the receipt. That figure goes into a VAT return.

`_SYSTEM_PROMPT` asks for `"net_amount": number or null` and
`"vat_amount": number or null` and says nothing about where they come from. It
is specific about line items, with a worked example and rules about subtotal,
VAT, total and payment lines.

### Establish these before you change anything

1. **The prompt as it stands**, quoted whole in the report, so a later reader
   can see what was changed against what.
2. **Whether anything in post-processing already prefers a printed figure.**
   This session read `establish_gross_from_vat()` in
   `worker\extraction\postprocess.py` and found it fills only a missing gross.
   Enumerate the rest rather than taking that from me.
3. **How often a live receipt carries a VAT summary at all.** Read-only, from
   whatever the database holds. A till receipt usually does; a handwritten note
   or a screenshot does not. The answer decides how much of the estate this
   touches and belongs in the report as a number rather than an impression.

### What has to be true when you are done

**The prompt tells the extractor to take net and VAT from the receipt's own VAT
summary where it has one, and to derive them only where it has none.** That is
the whole of the change asked for here.

Two things to get right in the wording, and they are yours:

- **A summary with more than one VAT line.** The Shell receipt has two, codes 6
  and 3, both at 20.00 per cent, with a total line under them. The totals are
  what the fields want.
- **What to do when the summary and the arithmetic disagree.** Say what you
  chose. This session's view is that the printed figure wins and the
  disagreement is worth recording somewhere a human can see, but that is a
  recommendation rather than a decision.

### The hard part, and do not paper over it

**A prompt change cannot be proved by a unit test.** `gpt-4o` is not
deterministic: this item exists because one image gave two different answers
two seconds apart.

So say plainly in the report what your evidence actually is. What this session
would accept:

- **A source guard** that fails if the instruction is absent from
  `_SYSTEM_PROMPT`, parsed rather than string-matched where that is possible.
- **A live re-run on the receipt that caused this**, the 2026-07-08 Shell
  Harborne receipt at £51.11, several times, with every `raw_response` quoted.
  Several, because once proves nothing about a non-deterministic reader.
- **A count**: how many of those runs returned `42.60` and `8.51`.

What this session will not accept is a test that asserts the model's output on
one run and is described as holding the behaviour.

**Flag rather than build**: whether anything should check a stored net and VAT
against the document at all, given the validator cannot. Recommend, with your
reasoning, and say what it would cost.

---

## Part 2. Item 41, the last two `type(x)(...)` constructions

**Paul's decision of 2026-11-15: do it.**

The same change `2693342` made in `worker\extraction_pipeline.py`. **The
consultant session walked the tree on 2026-11-15 and two remain**, both in
`worker\resolution\service.py`, at roughly 1247 and 1282. **Walk it again
yourself and print the set**: part 1 of this brief may add or move lines.

**Read each before changing it. They are not the same.**

- 1247 is the unresolved-client branch on the resolve path and keeps the
  existing notes.
- 1282 builds `status="ok"` with `notes=[]` and **drops the notes on purpose**,
  the failed checks it overrides having been logged at WARNING on the line
  above. **That deliberate drop must survive this change.** If naming the class
  makes it read as an accident, say so and leave it, with your reasoning.

Both are correct today. **The reason for changing them is the construction, not
the lines**: `type(x)(...)` reads as though it handles any type, which is why
the arm that dropped a note went unread for months until `be2e534`.

Add the import to `service.py` and extend the existing guard,
`test_the_pipeline_names_the_class_it_builds`, to cover that file. **One guard,
not a second one.**

---

## Part 3. Item 42, the test file's name

**Paul's decision of 2026-11-15: do it.**

`tests\test_hash_duplicate_ok_only.py` is named for `ok` and its subject is now
the blocking set, `ok` and `bank_attachment`. `git mv` it to
`tests\test_hash_duplicate_blocker.py`.

**`git mv`, so the history follows it**, which is this repository's rule for a
file that moves.

You reported that two docstrings and one comment cite it by name. **Find them
again rather than using that count**, and say how many there were.

**Nothing else changes.** If a test's behaviour moves by a character, stop and
say so.

---

## Evidence

`CLAUDE.md`'s standard for everything that is code. Red before green with the
failing output quoted, mutations anchored to match exactly once with their
diffs printed, and the suite run again after the commit if it adds a file.

Flag anything else you find, with a recommendation attached, and if the obvious
fix is to remove something, say that first.

## What to report, and where

One report covering all three parts, to
`2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md` in the
repository root, uncommitted, and say so. Say which commit each part is in.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do not
close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.

**This brief was written by a session that has read `_SYSTEM_PROMPT`,
`establish_gross_from_vat()` and the two stored `raw_response` values, and has
read neither `worker\extraction\openai_vision.py` nor
`worker\extraction\postprocess.py` whole.** Where it states something about the
code that you find to be untrue, the code is right and the brief is wrong. Say
so in the report rather than building to the brief.
