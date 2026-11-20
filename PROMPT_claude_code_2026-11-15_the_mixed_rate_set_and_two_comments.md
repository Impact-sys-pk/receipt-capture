# Brief: name the mixed-rate documents, and correct two comments

Written 2026-11-15 by the consultant session. Both parts are small.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## Part 1. Which documents carry more than one VAT rate

### Why you are being asked

`2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md` section 1.8
says the implied-rate check "would wrongly flag the five mixed-rate receipts",
and names "the RingGo receipts at 0% and 20%, and the TaxiPlus invoice at two
rates... about five of the 42 summary documents".

**That is a claim about a set with "about" in front of the number and no list.**
It is the fault this document records more than any other, and it matters here
because the number decides whether the check in option A is worth building.

**You are the only one who can answer it**, because you opened and counted all
65 documents and nobody else has.

### What to produce

**The list, not the count.** For every document of the 42 that prints a VAT
breakdown, say whether that breakdown shows one rate or more than one, and
give for each multi-rate document: the client, the supplier as printed, the
date, the rates shown, and the file it is. **Print the whole enumeration, not
a summary of it.**

**Say how you decided**, in one line: what on the document distinguishes a
second rate from a second line at the same rate.

**Where a document is too small or too faint to tell**, say so and count it
separately. **Do not put an unreadable document in either group.** A document
you could not read is a third answer and it is the honest one.

### What not to do

**Change nothing and build nothing. No model calls.** This is a reading task
over documents you have already opened.

**Do not use the implied rate from the database to decide.** The consultant
session has already built a candidate list that way, from 61 distinct readings,
and **it is deliberately not in this brief** so that your answer is independent
of it. The two will be compared afterwards. An odd implied rate cannot tell a
mixed-rate receipt from a misreading, which is exactly why the documents have
to be read.

---

## Part 2. The two comments. Paul's decision: correct them

Your flag F1 is retracted and no tests are being written. **The consultant
session verified both halves of the retraction in the code before Paul decided**:
`worker\validation\rules.py` sets `status = "ok"` only when the notes list is
empty, so the branch guarded by `validation.status == "ok"` never has notes to
keep; and after the override the only reads of `validation.notes` in
`resolve_receipt()` sit inside `if validation.status != "ok":`, which that path
has just made false.

**So correct the two comments you wrote in `39033c4`**, at the sites your report
calls 1252 and 1291. **Find them by what they say rather than by line number.**

**Both comments are the consultant session's doing**, by way of part 1 of
`PROMPT_claude_code_2026-11-15_two_tests_and_the_320px_image.md`, which told you
to record that the drop at the second site is on purpose. That instruction came
from a brief written off your flag without reading `rules.py` first.

**Comment-only.** If any line of code changes, stop and say so.

**What each comment should say instead is yours to word**, from what is true:
at the first site there are no existing notes to keep, and at the second the
failed checks are carried in `despite` and logged at WARNING while the field is
not read again on that path.

---

# Evidence expected

- For part 1, the enumeration printed whole.
- For part 2, the syntax tree of the file compared before and after to show that
  only comments changed.
- Flag, do not fix. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering both parts, to
`2026-11-15_REPORT_claude_code_mixed_rates_and_two_comments.md` in the
repository root, uncommitted. Say which commit part 2 is in, and say in terms
that part 1 produced no commit.

Commit on `feat/console-phase0`.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
