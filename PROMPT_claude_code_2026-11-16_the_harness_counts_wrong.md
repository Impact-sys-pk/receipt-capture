# Push, then your three flags K1, K2 and K3

Paul's decisions, 2026-11-16, on the three flags at the end of
`2026-11-16_REPORT_claude_code_three_comment_fixes.md`. **All three: fix.**

**First, push `316d3cc` and `e043fe6`.** Count what is going and say the count.

---

## 1. K1, and it is the serious one

Your flag, and the consultant session has read `_failures()` in
`tests\mutation_harness.py` and agrees with you.

**Why it matters more than the two you fixed today.** Those truncated the
evidence. **This one corrupts it.** `_failures()` keys its dictionary on the
first two space-separated words of each failure line. Two different tests whose
lines share those first two words collapse into one entry, so the count comes
out short and the list is missing a name.

**Every "caught by that test only" in your reports rests on this list.** If two
tests caught a break and the list merged them, the claim that one test caught it
is wrong, and neither of us would have seen it.

### What has to be true at the end

1. A failure line is identified by the test it names, whatever its parameters
   contain, including spaces.
2. Two distinct tests never merge into one entry.
3. The same test reported twice still counts once, which is what the
   deduplication is for.

### Red first, and say how far back it goes

A test that fails before the change and passes after, driving `_failures()` with
lines of the shape that break it. **Then say whether any mutation table in any
report of yours is wrong because of this**, by re-running the ones from today
with the fixed harness, or by saying plainly that you have not and why.

---

## 2. K2, fix

The refusal message for an ambiguous anchor shows the first 120 characters of
it. Print it whole. The run stops either way, so this only decides whether the
person reading can see which anchor was ambiguous.

---

## 3. K3, fix

`tests\test_layer5_context.py` carries the same outdated wording you corrected
in `worker\categorisation\engine.py`: "there must not be one until outstanding
item 33 is decided".

**The figure is decided. Paul's decision of 2026-11-16: £50, which is what
`firms.json` already held.** The gate still does not exist, because nothing
decides a purchase is capital.

Correct it the way you corrected the other, old wording struck, and cite no item
number from any list. **Check whether there is a fifth occurrence anywhere**: the
consultant session found this one by searching and does not claim the set is
complete.

---

## Tests and mutations

Red before green on K1. Full suite green before mutating. Anchors asserted to
match once, each printing its own diff.

## Report

`2026-11-16_REPORT_claude_code_harness_counts.md`.

Carry the push count, the red output, what you found on whether past tables are
affected, anything this brief did not settle, and your own mistakes.
Flag, do not fix, anything else.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs.
