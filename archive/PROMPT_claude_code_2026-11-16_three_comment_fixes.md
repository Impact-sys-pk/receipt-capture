# Push, then three small things from your own report

Paul's decisions, 2026-11-16, on the three flags at the end of
`2026-11-16_REPORT_claude_code_line_items.md`.

**First, push `2091e86` and `7695bfd`.** Count what is going and say the count.

**One commit for the three below, or three, as you judge. Say which and why.**

---

## 1. J1, fix. Four claims that line items are not stored

Your own flag. Two in `worker\categorisation\engine.py`, two in
`probe_extract.py`. All four say the item lines are not kept anywhere, which
stopped being true when the column was added in September.

**This is not cosmetic.** The consultant session read one of them on 2026-11-16,
believed it, and was a sentence from telling Paul the lines were not stored.

Strike each claim and say where the lines actually live and how they are read
back. Comment only.

**Find them yourself.** Your report names four; say so if your own search finds
a different number.

---

## 2. J2, fix. The harness cuts the diff it printed

Your own flag, and the same shape as the one you just fixed. The printout of the
change a mutation made is cut at 12 lines.

That diff is the proof the break landed in one place and one only, which is the
whole reason a mutation is anchored. Print it all, with a test, as you did for
the caught list.

---

## 3. J3, fix the comment. The question behind it is settled and the design is not

`worker\categorisation\engine.py` says "the figure is outstanding item 33 and is
not decided", about the capitalisation threshold. **Two things are wrong with
that sentence and one thing is right.**

**Wrong, one.** Item 33 on `2026-11-14_LIST_outstanding_items.md` is the line
items work you have just done. The comment means an older list.

**Wrong, two.** The figure IS decided. **Paul's decision of 2026-11-16: the firm
default is £50.** There is also a Capitalisation threshold field on the Client
Settings tab in IntelliBooks Desktop and a firm-level default beside it, built
in September.

**Right.** There is still no gate. Paul's decisions of 2026-11-16, in his words
and in his order:

1. Something decides the purchase is an asset by its nature.
2. **Only then** is the amount compared with the threshold.
3. **A potential capital item is referred to Paul and is never posted by the
   system.**

**Step 1 does not exist**, and that is the real open question rather than the
figure.

### What has to be true at the end

The comment states: the figure is £50 by Paul's decision of 2026-11-16; the
field exists on Client Settings; no gate exists because nothing decides an item
is capital; and a potential capital item goes to Paul. **It does not cite an
item number from any list.**

**Do not build a gate and do not read the threshold anywhere.** Nothing in the
pipeline reads `capitalisation_threshold` today and nothing should start to in
this commit.

### Two things to flag, not fix

- **No client has a threshold value.** All six rows in the client registry have
  it empty. Check that yourself.
- **The pipeline has no reference to `capitalisation_threshold` at all.** Check
  that too and say what you find.

---

## Report

`2026-11-16_REPORT_claude_code_three_comment_fixes.md`.

Carry the push count, what you found for each of the three, anything you decided
that this brief did not settle, and your own mistakes. Flag, do not fix,
anything else.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs.
