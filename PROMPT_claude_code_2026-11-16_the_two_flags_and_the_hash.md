# Two of your three flags, and a stale hash

Paul's decisions, 2026-11-16, on the three flags at the end of
`2026-11-15_REPORT_claude_code_f3_flags.md`.

| Your flag | Decision |
|---|---|
| No test drives a multi-receipt email through a late raise | **Do it** |
| A second stale comment on the capture route | **Do it** |
| Narrow the F3d check to the live `resolve.log` | **Leave it.** Reasons below |

---

## 1. The multi-receipt email test

Your report establishes by **reading** where an email carrying several receipts
goes when one of them raises late. Paul wants it driven.

### What has to be true at the end

A test that fails if the ranking changes, driving a real `process_once()` over
**one email carrying two receipts**: one that ends `ok` after raising late, and
one that genuinely fails. It asserts the folder the email is moved to.

Work out yourself which routes can carry two receipts on one email and whether
the test needs to cover more than one of them. Say what you decided and why.

### Why Paul chose it

The rule that an email goes to the folder of its worst receipt is believed and
not driven, and his clients email batches of photographs, so this is the normal
case rather than an edge one.

### Red first

It has to fail before it passes. If the only way to make it fail is to mutate
the ranking, say so and show the mutation and its diff, because a test that
cannot be made to fail is not evidence.

---

## 2. The second stale comment on the capture route

Comment only. No behaviour changes.

The capture inbox `except` handler's comment ends:

> A raise AFTER the row was written came from inside that function, which has
> already published, and keeps the handling below unchanged.

`a7dfcaa` changed that handling. It now writes nothing and logs.

### What has to be true at the end

1. The comment says what the handling below actually does now.
2. The old clause is **struck through, not deleted**.
3. Nothing else in that handler changes.

While you are there, read the rest of that handler's comment and say whether any
other clause in it has gone stale. Do not fix anything else you find; flag it.

---

## 3. The F3d check: leave it

Paul's decision, and the reasons are his to have on record rather than yours to
act on:

- Your cause is unproven. You say so: the failing run's output was not kept.
- The test as it stands catches **any** live log written during the suite, which
  is a wider net than its stated subject. Narrowing it makes the guard smaller
  to make a symptom go away.
- It has failed once, and your own mutation runs happened with the pipeline up
  without tripping it.

**Your prediction stands as the test of the theory**: if it fails again, the
file that differs will be `run.log` in the live directory. If that happens, the
theory is proven and narrowing it is the right move then.

Change nothing. Do not narrow it, and do not add a skip or a tolerance.

---

## 4. A stale commit hash in your own report

`2026-11-15_REPORT_claude_code_f3_flags.md` names `d51fb28` in several places.
That commit is on no branch now.

**Strike the old hash. Do not replace it.** A reader who finds `d51fb28` and
cannot locate it needs the report to say what happened to it. Deleting the hash
makes it a mystery; striking it and naming the commit that replaced it makes it
a record. Add one line saying why it changed.

The report is untracked, so this is a text edit and nothing else.

---

## Tests and mutations

Red before green on item 1. Mutations anchored, asserted to match exactly once,
each printing its own diff. Full suite green before you start mutating.

## Report

`2026-11-16_REPORT_claude_code_two_flags.md`.

Carry the red output quoted, the mutation diffs, what you decided that this
brief did not settle, and your own mistakes including ones you caught.
Flag, do not fix, anything else you find.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs. The consultant session has read the same code and will
compare; two independent readings that agree are worth something, one reading
quoted twice is not.
