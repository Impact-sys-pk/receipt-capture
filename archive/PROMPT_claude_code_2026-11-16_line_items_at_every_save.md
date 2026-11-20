# Line items at every `save_extraction()` call site, and your mutation tool

Paul's decision, 2026-11-16: do outstanding item 33, and take your H2 offer.

**First, push `1f9bb91`.** Count what is going and say the count in the report.

---

## 1. Item 33: the call sites that drop line items

### What Paul sees, and why he wants it now

The **Lines** column on the Receipts list in IntelliBooks Desktop tells him a
receipt may have several lines on it. In his words, from 2026-11-15: "Its
purpose at the moment is to alert me that there may be line items. That is it."

**A blank in that column means two different things today**: the extractor read
one line or none, or nobody passed the lines to the row that was saved. He is
about to work through a client's records reading that column, and he cannot tell
those apart.

### What has to be true at the end

Every `save_extraction()` call that has line items in hand passes them.

### Enumerate it yourself, and judge each one on its own

The outstanding list says **eight call sites do not pass line items, five in
`app.py` and three in `worker\resolution\service.py`**. **That is a claim from an
earlier session, not a fact.** Find every call site yourself from the syntax
tree, say how many there are, and say so in the report if your count differs.

**Then take them one at a time.** For each, say:

- whether line items are in hand at that point in the code
- whether passing them is correct there, or whether the row being saved is a
  different thing from the reading that produced them
- what you did, or why you left it

**Do not change a call site you cannot justify on its own.** The list says one at
a time for a reason: these are not eight copies of one change. If some are right
to change and some are not, that split is the finding, and one commit carrying
only the justified ones is the right outcome.

### Two things the consultant session established, to be checked not repeated

- **The column is in use.** 39 of 186 rows in `extractions` carry `line_items`,
  queried read-only on 2026-11-16.
- **A docstring says the opposite.** `worker\categorisation\engine.py` says "line
  items are not stored", in the docstring of the function that categorises a
  receipt. If that is stale, **flag it, do not fix it**, and say which line.

---

## 2. H2, your own offer

Your mutation tool lists only the first 15 tests that catch a break. Print them
all.

It is the tool that produces the evidence the consultant session checks your
work against, so a truncated list is the one thing it must not do. You hit this
yourself yesterday: you nearly took a ranking break as proof before the new
test's name was in the list.

---

## Tests and mutations

Red before green on anything that changes behaviour. Full suite green before you
start mutating. Mutations anchored, asserted to match exactly once, each printing
its own diff.

If item 33 turns out to change no behaviour that any test can see, say so plainly
rather than writing a test that cannot fail.

## Report

`2026-11-16_REPORT_claude_code_line_items.md`.

Carry the enumeration, your per-call-site judgement, the red output quoted, the
mutation diffs, anything you decided that this brief did not settle, and your own
mistakes including ones you caught. Flag, do not fix, anything else you find.

**Do not take any fact in this brief as established.** Check each yourself and
say so if yours differs.
