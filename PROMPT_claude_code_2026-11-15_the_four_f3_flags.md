# The four flags from your F3 report. Paul's decisions, 2026-11-15

These are your own flags F3a to F3d from `2026-11-15_REPORT_claude_code_f3.md`.
Paul has decided all four. Three are to be fixed, one is to be left.

**First, push `a7dfcaa`.** Paul's decision, 2026-11-15. Pushing is a backup and
not a deployment: the pipeline runs the code it started with, so nothing live
changes, and unpushed is the only state where that fix exists in one place.
Count what is going before you send it, as you did last time, and say the count
in the report.

**Then the three fixes. One commit per flag, or one commit for the three, as you
judge. Say which you chose and why.**

## Do not take any fact from this brief

**No count, line number, route list or function name below is to be repeated
back as established.** Find each place yourself from the syntax tree, say how
many there are and how you found them. The consultant session has read the same
code and will compare. Two independent enumerations that agree are worth
something; one enumeration quoted twice is worth nothing and looks like two
sessions agreeing.

Where this brief says a number, treat it as a claim to be checked, and **say so
in the report if yours differs.**

---

## 1. F3a, fix. An email whose receipt is ok must not go to Failed Processing

### What has to be true at the end

1. On each email arrival route, the branch handling a raise that came **after**
   this attempt's extraction row was written puts the receipt's **real status**
   into `email_outcomes`, not the literal `"failed"`.
2. An email carrying one receipt that ends `ok` moves to the folder `ok` maps
   to, not to Failed Processing.
3. Nothing else in that branch changes. It still writes nothing over the row,
   still counts, still marks the attachment processed.

### Two things to establish, because they decide whether the fix is complete

- `email_outcomes` is a list for the **whole email** and the folder is chosen by
  ranking it. Work out what happens when one attachment on a multi-receipt email
  hits this branch and the others are fine. Say what the code does after your
  fix, with the ranking read rather than assumed.
- Whether the status read back can be absent or a value the folder table does
  not name, and what the chooser does with it.

---

## 2. F3b, fix, and as a NEW FIELD rather than a redefinition

Paul's decision, and the reason is his: if the late-raise branches start writing
a new name, every historical `runs.ndjson` line keeps its old meaning and the
two can be told apart. If `extraction_failures` is redefined in place, old lines
and new lines mean different things under one name and nothing on the line says
which.

### What has to be true at the end

1. The late-raise branches on the arrival routes count under a **new** key whose
   name says what happened. `post_extraction_errors` was your suggestion; use it
   or a better one and say why.
2. `extraction_failures` keeps its meaning: an extraction that genuinely failed.
3. The new key is present on every run summary, including runs where it is zero,
   so its absence never has to be interpreted.

### One thing the flag did not say, and you should check it yourself

`extraction_failures` is incremented in **more places than the arrival routes**.
Enumerate every increment in the production tree before you change any of them,
and say which ones you judged to be genuine failures and which to be late
raises. Only the late raises move.

Also establish whether anything reads the field back: a test, a report, or
anything outside the two files that write it. Say what you found, including if
the answer is nothing.

---

## 3. F3c, fix, but NOT the way you offered

You proposed striking the clause. **Do not strike it. Correct it.**

The capture route's `finally` carries a comment saying the move must come last
because the failure branch above copies the original into the Review folder.
That branch no longer copies anything, because `a7dfcaa` removed the call.

**But the copy still happens**, on the other branch, inside
`process_extraction_result()`. So the `finally` is still correct and still
necessary, and only the branch the comment names is wrong. Striking the clause
would throw away a true reason and leave the next reader wondering why the
`finally` is there at all.

### What has to be true at the end

1. The comment names where the Review copy actually happens now, established by
   enumerating every `file_review` call in the production tree yourself.
2. The old wording is struck through, not deleted.
3. No behaviour changes. This is a comment.

---

## 4. F3d, leave it, and watch

Paul's decision: leave it. There is nothing left to investigate. The run is
gone, no output was kept, and a cause guessed at from a test that has passed
twice since would be theory.

**One thing the report got wrong, and it matters for next time.** You reported it
as failing "in the embedded-image mutation run only", which reads as the mutation
having caused it. That test runs `resolve_receipt.main()` and does not execute
the embedded-image route at all, so the mutation cannot have reached it through
the code you changed. Shared state or test ordering is the likelier cause. Check
that for yourself before accepting it.

### What to do instead of investigating

Nothing now. **If it fails again**, the report says which file differed and by
how many bytes, and whether it was the redirected logs directory or the live
one. That turns a second failure into evidence rather than another sighting.

---

## Tests

Red before green on F3a and F3b. A test that fails before each change and passes
after, on every route you found. For F3a assert the folder the email is moved
to, not only the contents of the list. For F3b assert the key and the count.

If an existing test pins the old behaviour, say so and rewrite it with the old
wording struck, as you did in `a7dfcaa`.

Mutations: one per route, anchored, asserting the anchor matches exactly once,
each printing its own diff.

**Run the full suite green before you start mutating.** You did not last time
and said so, which was the right disclosure; this is the correction.

## Report

`2026-11-15_REPORT_claude_code_f3_flags.md`.

Carry the enumerations, the red output quoted per route, the mutations with
their diffs, anything you had to decide that this brief did not settle, and your
own mistakes including ones you caught. Flag, do not fix, anything else you find.
