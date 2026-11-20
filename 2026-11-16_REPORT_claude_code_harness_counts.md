# Report: the harness counts, K1 to K3

Written 2026-11-16, 15:00 to 15:30 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_the_harness_counts_wrong.md`.

**This report is uncommitted.**

| What | Outcome | Commit |
|---|---|---|
| Push `316d3cc` and `e043fe6` | **2 commits**, `7695bfd..e043fe6`, fast-forward, no `--force` | pushed |
| K1, failures keyed on the test | Fixed, red first, test strengthened twice | `7939106` |
| K2, a refused anchor shown whole | Fixed, red first | `7939106` |
| K3, the capitalisation wording | **Two** occurrences corrected, one more flagged | `17627df` |
| Today's mutation tables | **The ranking table re-run: its count of 19 was right, and the names were missing** | none |

**`7939106` and `17627df` are not pushed.** Neither needs a pipeline restart.

**The suite is not green, and the reason is outside this repository: see
section 5.** Two tests that read the live chart bundle began failing after the
bundle was republished at 15:05:36.

---

## 0. The push

1. After `git fetch`, I listed what local had and origin lacked: **two
   commits**, `316d3cc` and `e043fe6`.
2. I listed the other direction: nothing.
3. A dry run, then the push: `7695bfd..e043fe6`. A fast-forward, with no
   `--force`.
4. `git rev-parse` gives `e043fe68...` for both local and origin.

---

## 1. K1

### The shape, read from pytest rather than assumed

I ran a throwaway test file in the scratchpad with the harness's own command
(`-q --tb=no`). The summary lines were:

~~~~text
SUBFAILED(path='x', outcomes='a+b') ...test_shape.py::A::test_one
SUBFAILED(path='y', outcomes='c - d) (e') ...test_shape.py::A::test_one
FAILED ...test_shape.py::A::test_plain
SUBFAILED(path='x', outcomes='a+b') ...test_shape.py::B::test_one
~~~~

**With `--tb=no` there is no " - message" suffix.** `A::test_one` and
`B::test_one` share their first two words, `SUBFAILED(path='x',` and
`outcomes='a+b')`. That is the merge, in real output.

### The fix

`_failures()` now keys each line with `_failure_key()`:

- **the kind**
- **for a subtest, its parameters read to their closing bracket**, by
  `_subtest_end()`. That function tracks quotes and backslash escapes, so a
  space, a bracket or " - " inside a parameter string does not end them.
- **the node id**, with any " - message" dropped

Lines are deduplicated on that key, so the same test reported twice still counts
once. The old key is kept struck in the docstring.

Against the real output above, the fixed `_failures()` gives **four entries,
each naming its test.**

### Red first

`FailuresAreKeyedOnTheTestTest` in `tests\test_mutation_harness.py`. Before the
fix:

~~~~text
E   AssertionError: False is not true : tests/test_s.py::A::test_one is named by no entry: ['FAILED tests/test_s.py::A::test_plain', "SUBFAILED(path='x', outcomes='a+b')", "SUBFAILED(path='y', outcomes='c"]
E   AssertionError: False is not true : tests/test_s.py::B::test_one is named by no entry: [...the same three...]
E   AssertionError: 3 != 4 : [...]
E   AssertionError: 1 != 2 : two tests merged into one entry: ["SUBFAILED(path='x', outcomes='a+b')"]
4 failed, 1 passed
~~~~

**The one that passed before the fix is `test_the_same_line_twice_counts_once`.**
It guards the deduplication and is not evidence of the fix.

### Mutations, and the two weaknesses they found in my own test

| Mutation | Diff | Caught by |
|---|---|---|
| K1, the two-word key back | `-            seen[_failure_key(line)] = None` / `+            seen[" ".join(line.split(" ")[:2])] = None` | `test_every_entry_names_its_test`, `test_two_tests_with_the_same_parameters_stay_two`, and two `nodeid=` subtests of the first |
| K1, quotes ignored, first run | `-        elif char in "'\"":` / `+        elif False:` | **nothing of mine.** Only the two chart failures in section 5 |
| K1, quotes ignored, second run | the same | **nothing of mine again** |
| K1, quotes ignored, third run | the same | `test_each_entry_is_exactly_its_line` and `test_a_message_after_the_node_id_is_dropped` |
| K2, the cut back | `-            f"Anchor: {old!r}"` / `+            f"Anchor: {old[:120]!r}"` | `test_a_refused_anchor_is_shown_whole` |

**Each anchor matched once, each run reported one hunk, and each restored byte
for byte.**

The chart-bundle failures from section 5 appear in **every** run and are left
out of this table. The full lists, printed by the fixed harness, are in this
session's output.

**What the quote mutation showed, in order:**

1. **First run.** My test only asserted that each entry *contains* its node id.
   A parser that ignores quotes closed the brackets at the ")" inside
   `'c - d) (e'`, and the entry still contained the node id. I added
   `test_each_entry_is_exactly_its_line`, which asserts the exact entries.
2. **Second run.** It survived again, and the reason is worth keeping. **On
   that string the early close is invisible.** The key rejoins head and
   remainder with one space, which rebuilds the original line exactly, so the
   mutation was equivalent on that input. It only shows where a ")" inside the
   parameter is followed by a word and then " - ". The parser then takes that
   word as the node id and loses the test.
3. **Third run.** With the sample line changed to `'c) x - y'`, both strengthened
   tests catch it. The old sample is kept struck in the test file, with the
   reason.

`test_every_entry_names_its_test` still passes under that mutation. It checks
only that the name appears, and the exact-line test is what covers the
difference.

---

## 2. Are past mutation tables wrong?

### What could be affected, by construction

**A merge needs two lines sharing their first two words.**

- A `FAILED` or `ERROR` line's second word is its node id, so those lines never
  merged.
- A subtest line with **one** parameter has no space inside the brackets, so
  its second word is also the node id.
- **Only a subtest with two or more parameters**, or one whose value contains a
  space, could lose its name or merge.

### Today's tables

- The tables in the F3, F3 flags and line-items reports have only `route=` or
  plain `FAILED` lines, so they **could not be affected.**
- **The ranking mutation in `2026-11-16_REPORT_claude_code_two_flags.md` could
  be**: twelve of its 19 lines were `SUBFAILED(path=..., outcomes=...)`.

**I re-ran it with the fixed harness.** It gave 21 failures. **Two are the
chart-bundle failures from section 5, so 19 belong to the mutation, the same
count as reported.** All twelve multi-parameter entries now name their test:

- six in
  `tests/test_one_ranking_both_paths.py::TheWorstOutcomeWinsOnBothPathsTest::test_the_order_the_items_arrive_in_does_not_matter`
- six in `::test_each_pair_ranks_the_same_on_both_paths`

**No two shared a parameter pair, so nothing had merged.** The count was right
and the names were missing, as the two-flags report already said.

### Earlier reports, not re-run, and why

Four archived reports show multi-parameter `SUBFAILED` lines:

- `2026-09-08_REPORT_claude_code_one_ranking_both_paths.md`, seven lines
- `2026-09-10_REPORT_claude_code_reference_number_case.md`, three
- `2026-09-14_REPORT_claude_code_implausible_year_guard.md`, three
- `2026-09-14_REPORT_claude_code_two_year_flags.md`, one

**I have not re-run them.** The code they mutated has changed many times since,
so a re-run today would measure different code and say nothing about what those
runs saw.

**What the text itself shows:**

- **Thirteen of the fourteen lines name their test**, as `...::test_name`. So
  they were copied from pytest's own summary, not from the harness's merged
  list.
- **The one bare line** is
  `2026-09-10_REPORT_claude_code_reference_number_case.md:171`,
  `SUBFAILED(case='the same pair, reversed')`. It has the harness's shape.
  **Whether a second test merged into it is not knowable from the report.**

**I did not open the reports earlier than the harness.** It is tracked from
2026-09-08, per its docstring.

---

## 3. K2

`replace_once()` now prints the whole anchor. The old slice is kept struck in a
comment.

**Red:**

~~~~text
E   AssertionError: "'x = 1  # a long anchor ... END\\n'" not found in "the anchor appears 2 times and must appear once. Anchor: 'x = 1  # a long anchor that runs well past the old cut a long anchor that runs well past the old cut a long anchor that '\n..."
~~~~

---

## 4. K3

### Enumeration

I searched the whole repository, excluding `.history\`, for "item 33" and for
threshold wording such as "decided" or "open". **The hits in code:**

| Where | State |
|---|---|
| `worker\categorisation\engine.py` | corrected in `316d3cc` |
| `tests\test_layer5_context.py:13-14` | **the brief's occurrence. Corrected.** |
| `tests\test_receipt_accounts.py:108-109` | **a fifth occurrence in code: "Item 33, the materiality threshold, stays open". Corrected.** See decision D1. |
| `worker\resolution\service.py`, three comments, and `tests\test_correction_line_items.py:1` | "Item 33" there means the line-items work on the current list. Not about the threshold, so left. |

**In prose, left alone because none of it is mine to edit:**

- **`2026-09-05_DESIGN_receipt_accounts.md:82`** says "Item 33, the materiality
  threshold, stays open". This is the consultant session's document. See flag
  L2.
- `2026-07-25_BUILD_STATUS.md`, `2026-07-25_CONSOLE_DESIGN.md` and
  `2026-08-20_LIST_settings_firm_and_client.md` mention item 33 as history: "Paul's
  decision on outstanding item 33".
- `archive\` files are history.

### What the archive shows, which differs from the brief

`archive\2026-09-12_HANDOVER_consultant_session_25.md:87` says: **"Item 33
closed. The capitalisation threshold. Paul's decision: a firm setting, `F19`,
default £50; a client override, `C21`"**.

So **£50 was first decided on 2026-09-12** (amendment 349, step 10q) and
confirmed on 2026-11-16. The comments I wrote today, in `316d3cc` and
`17627df`, say "£50 by Paul's decision of 2026-11-16", following the brief.
**That is not wrong, but it omits the earlier decision.** See flag L3.

### The change

Both comments now say:

- the figure is £50, by Paul's decision of 2026-11-16
- there is still no gate, because nothing decides that a purchase is capital
- a potential capital item is referred to Paul and never posted by the system,
  in the docstring version

No item number is cited and the old wording is struck. The £ is UTF-8 in both
files.

---

## 5. The suite, and the live chart bundle

- **Before the mutations: 1948 passed, 2 skipped, 1644 subtests, green.**
- **The full suite after the commit-ready changes: 1950 passed, 2 skipped, 1642
  subtests, and 2 failed.** The two extra tests are the strengthened K1 tests.
  Both failures are:

~~~~text
SUBFAILED(chart='PHV_DRIVER.csv') tests/test_chart_bundle.py::RealBundleTest::test_load_chart_returns_the_published_eligible_counts
SUBFAILED(cls='RealBundleTest') tests/test_conftest_redirect.py::LivePathsSurviveTest::test_the_real_bundle_classes_are_not_skipping
~~~~

**The cause is outside the repository.**

- Run on their own, the assertion is `40 != 39`: the **live**
  `Intellibills\Charts\PHV_DRIVER.csv` now gives 40 eligible accounts, and the
  test pins 39.
- **Every file in `Intellibills\Charts\` except `coa_alt_names.csv` and
  `vat_rates.csv` carries the modification time 2026-11-16 15:05:36.** The
  bundle was republished then, and **not by this session.**
- My first full suite passed, and it ran after 15:05 by my clock. So the file
  most likely arrived through OneDrive after that run, carrying its original
  time. **I did not establish when it arrived.**
- **My commits touch only the harness, its test file and two comments**, and
  nothing that loads a chart.

**This is flag L1, and it is not mine to fix.**

---

## Decisions this brief did not settle

- **D1. I corrected the fifth occurrence** in `tests\test_receipt_accounts.py`,
  as well as the brief's. It is the same stale wording the same decision covers,
  it is a comment, and the brief asked me to find it. **If you wanted it only
  reported, it is one revert.**
- **D2. Subtest parameters stay in the key**, so two subtests of one test are
  two entries, as they always were. Every "caught by route='x' only" in my
  reports depends on that. The brief's "identified by the test it names" could be
  read as one entry per test. I read it as "never without the test it names".
- **D3. Two commits**: the harness, behaviour with tests; and K3, comments only.

## Flags, each with its fix

**L1. The live chart bundle changed and two tests now fail.** `PHV_DRIVER.csv`
gives 40 eligible accounts where `tests\test_chart_bundle.py` pins 39.

**Obvious fix:** if the new account is intended, update the pinned count to 40,
which is one number in one test. **That decision belongs to whoever republished
the bundle**, so it is not offered as mine. Until it is made, the suite is red
on every machine that reads the live bundle.

**L2. `2026-09-05_DESIGN_receipt_accounts.md:82`** still says the threshold
"stays open". It is the consultant session's document. **Obvious fix:** the same
correction as K3.

**L3. Today's three threshold comments name only 2026-11-16.** The figure was
first decided on 2026-09-12, per the archived handover. **Obvious fix:** add
"first set 2026-09-12, amendment 349" in each. Comment only. **Offered.**

## My own mistakes

1. **I cut the K2 red output to 160 characters**, the habit I had disclosed in
   the previous report. I caught it, and re-ran it uncut before reasoning from
   it. That uncut output is what is quoted above.
2. **My first K1 test was too weak, and so was my first attempt to strengthen
   it.** Both were caught by mutation, as section 1 sets out. Without the
   mutation runs, the quote handling would have shipped untested.
3. **I wrote "GBP 50" to keep the £ out of the shell.** I replaced it with a UTF-8
   £ written by `chr(163)`, and checked the bytes.
4. **An in-memory check of the mutation failed twice** on `exec` details before
   I abandoned it for the harness. That cost time and nothing else.

## State at the end

- `feat/console-phase0` is at `17627df` locally and `e043fe6` on origin.
  **`7939106` and `17627df` are unpushed.**
- The staged handover rename is still staged.
- The other sessions' `.md` files are untouched.
- `Intellibills\Charts\` was listed and read, not changed.
- No database writes and no OpenAI calls.
- The scratch test file is in the scratchpad, outside the repository.
- This report is untracked.
