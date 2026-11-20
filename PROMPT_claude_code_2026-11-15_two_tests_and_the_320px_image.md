# Brief: two tests you offered, and where a 320-pixel receipt came from

Written 2026-11-15 by the consultant session, from your flags in
`2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md`.

**Two parts. Part 1 is a commit. Part 2 is an investigation and changes
nothing.**

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## Part 1. The two tests you offered. Paul's decision: do it

Your flag: no test covers the notes at either `ValidationResult` site in
`worker\resolution\service.py`, and you changed each by hand and the whole
suite still passed both times.

**That is the reason this is worth doing and it is worth saying plainly in the
commit message**: 1,910 tests pass whether or not the unresolved-client branch
keeps the operator's notes, and whether or not the override branch drops them.
A suite that cannot tell those apart is not protecting either.

One test per site, each asserting the notes rather than the status:

- **1247**, the unresolved-client branch: the existing notes survive and the
  reason is added.
- **1282**, the override: the notes are dropped **on purpose**, and the failed
  checks are logged at WARNING on the line above. **Assert both halves**, the
  empty notes and the WARNING, so a later session cannot read the drop as an
  accident and "fix" it.

**Red first by removing each behaviour in turn**, which is the hand change you
already made, and show the new test failing on it.

---

## Part 2. What produced a 320-pixel photo of a till roll

**This changes nothing. Report only.** It is your own recommendation and Paul
wants it established before anything is built on it.

**What is known**, from your report and recorded as yours: the 2026-07-08 Shell
image is 320 pixels wide, the printed VAT table on it is tiny, and the old
prompt reads the other four Shell receipts correctly. **Your inference that the
size is the cause is untested and stays labelled as inference until something
tests it.**

### What to establish, and enumerate rather than sample

1. **The pixel dimensions of every receipt document in the store**, not a
   sample. Print the distribution, and say how many are under 1,000 pixels wide.
2. **Dimensions against `receipts.source`**, which has four values: `email`,
   `phone`, `desktop`, `other`. **If small images come from one route, that
   route is the answer.**
3. **Whether anything in this system reduces an image.** Walk the intake and
   publish paths from the syntax tree rather than grepping for "resize": the
   phone app's `netlify\functions\upload.js`, `worker\intake\`, the archive
   write in section 20.2, and anything that re-encodes. **Say what you found
   and what you ruled out**, including where you looked and found nothing.
4. **Whether the 320-pixel file is what arrived or what was stored.** If the
   original is still reachable anywhere, compare.

### What not to do

**Do not change an image path, and do not add a resize or a minimum-size
refusal.** Both are decisions for Paul once the cause is known, and one of them
is an accounting decision about receipts he cannot re-obtain.

**Do not spend money.** No live model calls in this part.

---

# Evidence expected

- Red before green for part 1, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff.
- The whole suite after the commit.
- Any claim about a set enumerated and printed whole, not estimated. **Part 2
  is almost entirely claims about sets.**
- Flag, do not fix. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about. **Keep
  inference labelled as inference.**

# Reporting

One report covering both parts, to
`2026-11-15_REPORT_claude_code_two_tests_and_the_image.md` in the repository
root, uncommitted. Say which commit part 1 is in, and say in terms that part 2
produced no commit.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
