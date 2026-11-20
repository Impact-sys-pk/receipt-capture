# Report: the push, and three comment fixes

Written 2026-11-16, 14:17 to 14:24 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_three_comment_fixes.md`.

**This report is uncommitted.**

| What | Outcome | Commit |
|---|---|---|
| Push `2091e86` and `7695bfd` | **2 commits**, `1f9bb91..7695bfd`, fast-forward, no `--force` | pushed |
| J1, line items said not to be stored | 4 claims struck and corrected | `316d3cc` |
| J3, the capitalisation comment | Rewritten, no item number | `316d3cc` |
| J2, the harness cut the diff | Prints it whole, with a test | `e043fe6` |

**`316d3cc` and `e043fe6` are not pushed.** Neither needs a pipeline restart:
one is comments and the other is test tooling.

**Two commits rather than three or one.** J1 and J3 are comment-only, in the same
file and in neighbouring docstrings, so they share `316d3cc`. J2 changes how the
harness behaves and carries a test, so it stands alone.

---

## 0. The push

1. After `git fetch`, I listed what local had and origin lacked: **two commits**,
   `2091e86` and `7695bfd`.
2. I listed the other direction: nothing.
3. A dry run, then the push: `1f9bb91..7695bfd`, a fast-forward. `--force` was
   neither used nor needed.
4. `git rev-parse` gives `7695bfd63c04...` for both local and origin.

---

## 1. J1

### Enumeration

I searched production code (`*.py` at the root and under `worker\`) for claims
that something is not stored, nowhere, or has no column, then read every hit.

**Four live claims, matching my report's count:**

| Where | Claim |
|---|---|
| `worker\categorisation\engine.py`, `categorise()` docstring | "cannot have the item lines, because line items are not stored" |
| `worker\categorisation\engine.py`, the `line_items` argument in the layer-5 docstring | "not stored anywhere, so a caller reading an extraction back out of the database passes None" |
| `probe_extract.py` module docstring, the "Why it exists" paragraph | "nothing stores it: there is no column on `extractions`", and that `probe_layer5.py` passes `line_items=None` |
| `probe_extract.py` module docstring, two paragraphs later | "`probe_layer5.py` cannot do that: ... line items are not stored there" |

**Hits I read and left, because they are true or already struck:**

- **`worker\database\schema.py:76`** is about `categorisation_rules`: a rule may
  not have a line-items column, by Paul's decision 1 of amendment 559. That is
  true and unrelated.
- **Already struck:** `probe_layer5.py:125`, `app.py:826` and
  `worker\extraction\base.py:34`.
- **Written as history, in the past tense:** `worker\line_items.py:8` and
  `worker\database\schema.py:249`.

### The change

Each claim is struck through. Beside each strike, the text now says:

- where the lines live: `extractions.line_items`, as JSON, since step 10p on
  2026-09-12
- how they are read back: `line_items.from_json()` of that column
- that a row written before that date holds NULL

**In `probe_extract.py` I kept the reason the probe still exists.** It reads the
file afresh, so it shows what the model returns now, where the database holds
what an earlier run returned. Before writing that, I checked `probe_layer5.py`:
it builds an engine with `enable_ai_fallback=True` and passes
`line_items.from_json(r["line_items"])` at line 134, so "does the same from the
database" is accurate.

---

## 2. J3

### The facts the brief asked me to check

- **£50.** `Intellibills\firms.json`, read read-only, holds
  `firms[0].capitalisation_threshold = 50`. **That agrees with the brief.** I
  have only the brief's word that it is Paul's decision of 2026-11-16, and the
  comment says so.
- **The fields in Desktop.** `IntelliBooks-Desktop-v3.html`, read read-only:
  - **the per-client field** is on Client Settings, at line 494, label
    "Capitalisation threshold", id `cs-threshold`
  - **the firm default** is at line 608, label "Capitalisation threshold
    (default)", id `fs-threshold`
  - **it is on Firm Settings, not beside the client field.** Line 9560 says the
    default "is on Firm Settings, IntelliBooks Settings card".
  - **This differs from the brief**, which puts the firm default beside the
    client field on Client Settings. The comment says what the file shows.
- **No client has a value.** `Intellibills\clients.json`, read read-only, holds
  **six records**:
  - **Client_004 and Client_007** have `capitalisation_threshold: null`
  - **the other four have no such key**
  - **no client has a value, which agrees with the brief.** "All six rows have it
    empty" is two kinds of empty: a stated null and an absent key.
- **No pipeline reference.** A search for `capitali[sz]ation.threshold` over
  `*.py`, `worker\` and `tests\` finds **two hits, both prose**:
  - the `engine.py` comment being corrected
  - the `tests\test_layer5_context.py` module docstring, line 13
  - **no code reads the key. That agrees with the brief.**

### The change

**The comment no longer cites an item number.** It now says:

- the figure is £50, by Paul's decision of 2026-11-16
- it is the firm default on the firm record
- Desktop has the per-client field on Client Settings and the default on Firm
  Settings
- **there is still no gate, because nothing decides that a purchase is capital**
- Paul's order: nature first, then the amount against the threshold, and a
  potential capital item is referred to Paul and is never posted by the system
- nothing in this pipeline reads the threshold

The old clause is struck through.

**No gate was built and nothing reads the threshold.** The edit script compared
`engine.py`'s syntax tree before and after with every docstring blanked: **they
are equal, so only docstrings changed.**

**Paul's 2026-09-05 ruling is kept in the comment**, unchanged, as history. Read
beside the correction, "the five asset accounts are gated on amount" now sits
next to the order that puts nature first. See decision D1.

---

## 3. J2

`report()` printed `result.changed[:12]` and `... N more line(s)`. **It now
prints every line.** The old slice is kept struck in a comment.

**Test, red first.** In `tests\test_mutation_harness.py`,
`test_twenty_changed_lines_print_twenty_lines` passes 20 changed lines and
asserts each is printed and no "more line(s)" line follows.

**Red:**

~~~~text
E   AssertionError: '+    changed_line_12 = 12' not found in '=== m ===  expects: caught\none place changed: 1 hunk(s), 20 line(s)\n ...
(and the same for lines 13 to 19)
E   AssertionError: 'more line(s)' unexpectedly found in ...
9 failed, 12 subtests passed
~~~~

**Green after: 29 passed, 43 subtests in that file.**

**A search of the harness for any other slice** finds one at `[:120]`, in the
error message `replace_once()` raises for an anchor that is not unique. **It
truncates a refusal, not evidence**, so I left it. See flag K2.

---

## 4. Suite

**1944 passed, 2 skipped, 1641 subtests**: one more test and 20 more subtests
than before, all from the J2 test. **No commit added a file**, so this
pre-commit run stands.

**No mutations were run.** J1 and J3 are comment-only, and the syntax-tree
comparison is the evidence for that. J2's red run is the old behaviour itself,
and the harness cannot measure itself honestly.

---

## Decisions this brief did not settle

- **D1. Paul's 2026-09-05 ruling is left standing in the J3 comment.** It is
  history, and the brief asked for a correction rather than a rewrite. **A case
  for striking it:** "gated on amount" alone now reads as incomplete beside the
  new order. If Paul wants it struck, it is one more strike.
- **D2. The comment says "Firm Settings"** where the brief says the default is
  "beside" the client field on Client Settings. I followed the file.

## Flags, each with its fix

**K1. The harness can merge two different failures into one entry, and cuts
test names.** `_failures()` in `tests\mutation_harness.py` keys each line on its
first two space-separated tokens.

- **The visible symptom:** when a subtest's parameters contain a space, such as
  `SUBFAILED(path='email_attachment', outcomes='failed+ok')`, the second token is
  the rest of the parameters, so **the test's name is dropped**. That is why
  twelve lines in the ranking mutation of 2026-11-16 printed no test name.
- **The worse half:** two different tests failing with the same subtest
  parameters give the same key, so **they merge and the count is short.** It is
  the same class of fault as H2 and J2: the evidence understates what happened.
- **Obvious fix:** key on the whole line up to pytest's ` - ` message separator,
  with a test of two tests sharing one subtest parameter set.
- **Offered.**

**K2. `replace_once()` shows only the first 120 characters of a refused
anchor.** It is minor, because the anchor is in the mutation script the author
just wrote. **Obvious fix:** print it whole. **Offered, low priority.**

**K3. A second stale "item 33".** `tests\test_layer5_context.py:13-14` says
there must be no threshold in the engine "until outstanding item 33 is decided".
That is the same older-list number, and the figure is now decided. **Obvious
fix:** the same correction as J3, in that docstring. Comment only. **Offered.**

## My own mistakes

1. **I cut the J2 red output to 200 characters per line before reading it.** The
   assertion messages I reasoned from sit at the start of each line, so nothing
   I relied on was hidden. But it is the habit `CLAUDE.md` warns against, in the
   brief about truncation of all places.
2. **None otherwise that I found.** The £ printed as a replacement character in
   the console, and I checked the bytes (`c2 a3`) before treating it as a
   display matter.

## State at the end

- `feat/console-phase0` is at `e043fe6` locally and `7695bfd` on origin.
  **`316d3cc` and `e043fe6` are unpushed.**
- The staged handover rename is still staged.
- The other sessions' `.md` files are untouched.
- `clients.json`, `firms.json`, the Desktop file and the database were read
  only. No writes outside the repository and no OpenAI calls.
- This report is untracked.
