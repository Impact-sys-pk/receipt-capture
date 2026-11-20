# Push, run the capital probe, and one comment

Paul's decisions, 2026-11-17, on the flags at the end of
`2026-11-16_REPORT_claude_code_capital_items.md`.

**First, push `aa211c7`.** Count what is going and say the count.

---

## 1. N5, approved. Find out whether the capital question works

Paul has approved the OpenAI calls, one per receipt.

**He has not chosen the receipts.** Pick a handful yourself from the live
database and say why you picked each. A useful set has at least one purchase a
person would call capital and several that are plainly running costs, so a wrong
yes shows up as well as a missed one.

**Report what the classifier answered against what the receipt actually is**,
receipt by receipt, and say plainly where it was wrong. **Paul is the authority
on whether an answer is right. Do not argue with his reading and do not present
your own as settled.**

Say what the calls cost.

---

## 2. N6, fix. The comment in `probe_extract.py`

It says the classifier is off. It is on: `classifier_enabled` is `true` on
`FIRM001` in `firms.json`. Correct it, old wording struck. Comment only.

---

## 3. N4 is already done and is not yours

The consultant session removed the greying on 2026-11-16 and Paul tested it on
screen the same evening. The capitalisation threshold box is live for every
client, and `saveClientSettings()` reads it on both bases. **Nothing for you
here. Stop carrying it as open.**

---

## 4. N1, N2 and N3: decided, and none of them is yours

- **N1, only the AI layer asks the capital question. Paul's decision: leave it**
  and decide after he has seen it work. On the record: of 130 categorisations in
  the live database 58 came from a taught mapping and 44 from the AI layer.
- **N2, a remembered mapping to a capital account. Decided and built** by the
  consultant session on the Desktop side: both cards that offer Remember now
  refuse a capital account out loud and clear the tick. **Do not build a
  pipeline guard for it without being asked.**
- **N3, gross against net. Paul's decision: leave it**, recorded against the
  parked VAT item.

---

## Report

`2026-11-17_REPORT_claude_code_capital_probe.md`.

Carry the push count, the receipts you chose and why, what the classifier said
against what each receipt is, the cost, and your own mistakes.
Flag, do not fix, anything else.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs.
