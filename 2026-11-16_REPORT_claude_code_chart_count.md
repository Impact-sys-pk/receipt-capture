# Report: the chart count, and the September date

Written 2026-11-16, 18:35 to 18:40 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_the_chart_count_is_mine.md`.

**This report is uncommitted.**

| What | Outcome | Commit |
|---|---|---|
| Push `7939106` and `17627df` | **2 commits**, `e043fe6..17627df`, fast-forward, no `--force` | pushed |
| L1, the PHV_DRIVER count | 39 struck, 40 asserted, **suite green** | `3cb9aea` |
| L3, the September date | Added to all three threshold comments | `e984433` |
| L2 | Not touched, as instructed | none |

**`3cb9aea` and `e984433` are not pushed.** Neither needs a pipeline restart.

---

## 0. The push

1. After `git fetch`, I listed what local had and origin lacked: **two
   commits**, `7939106` and `17627df`.
2. I listed the other direction: nothing.
3. A dry run, then the push: `e043fe6..17627df`. A fast-forward, with no
   `--force`.
4. `git rev-parse` gives `17627df5...` for both local and origin.

---

## 1. L1

### Counted from the published file

I read `Intellibills\Charts\` directly, with the csv module, applying
`_parse_chart()`'s own rule: `classifier_eligible == "Yes"`, `status ==
"active"`, and a non-empty code and name. **Nothing was written.**
`PUBLISHED.txt` reads `2026-11-16 15:05 GMT`.

| File | Rows | Eligible |
|---|---|---|
| `PHV_DRIVER.csv` | 87 | **40** |
| `Master_COA.csv` | 240 | **95** |

**The six office equipment rows in `PHV_DRIVER.csv`:**

| Code | Name | Status | Eligible |
|---|---|---|---|
| 0060 | Office equipment - cost brought forward | active | No |
| 0061 | Office equipment - additions | active | **Yes** |
| 0062 | Office equipment - disposals | active | No |
| 0063 | Office equipment - depreciation brought forward | active | No |
| 0064 | Office equipment - depreciation charge | active | No |
| 0065 | Office equipment - depreciation on disposals | active | No |

**This agrees with the brief.**

- 0060 to 0065, and only 0061 eligible.
- The master's 95 is unchanged, and its 0060 to 0065 rows carry the same flags.

**One thing I could not check myself is that the count was 39 before.** The
old file is not in this repository. 40 minus the one new eligible account gives
39, which agrees with the old test.

### The change

`tests\test_chart_bundle.py` now expects 40 for `PHV_DRIVER.csv`. The old 39 is
struck in a comment, which also names the class, the six codes and the one
eligible account. **The master's 95 is untouched.**

**Red before:**

~~~~text
E   AssertionError: 40 != 39
~~~~

**Green after.** It also clears the second failure,
`tests\test_conftest_redirect.py::...test_the_real_bundle_classes_are_not_skipping`,
which is the same assertion run again inside a guard.

### Does any other count move?

**No.** I checked this three ways.

1. **Every test that reads the live bundle.** Four test files reference
   `LiveBundle` or the live practice root (`tests\live_paths.py` is the helper
   itself). I read the three real-bundle classes whole:
   - `RealBundleTest` pins 95 and the PHV figure.
   - `RealBundleFallbackTest` checks `7391` falls back to `7310` and that the
     table is not a chain.
   - `RealBundleRatesTest` checks the two VAT rates and a dated row.

   **Only the PHV figure depends on what changed.**
2. **Integer constants, from the syntax tree, in 196 files** (the root, `worker\`
   and `tests\`). I looked for 39, 40, 66, 67, 81, 87, 95 and 240, and found six:
   - two are the `test_chart_bundle.py` pair
   - **none of the other four is a chart count**: a Windows error code in
     `app.py`, a print-width slice in `check_client_match.py`, a subtest-label
     slice in `tests\test_declined_receipt_no_retry.py`, and `MAX_LINE_ITEMS` in
     `worker\line_items.py`
3. **Empirically.** The full suite run after the republish, in the previous
   brief, failed on this one assertion only.

**The 66 that layer 5 is offered does not move.** `test_these_counts_are_no_longer_what_layer_5_sees`
asserts the shipped list "does not depend on any chart", and the suite still
passes with 66. **The brief's section 3 says 0061 is to join, making 67, at
item 55. That is not built, as instructed.**

---

## 2. L3

### Checked before writing

`2026-07-25_CONSOLE_DESIGN.md`, amendment 349's row, says: **"Paul, 2026-09-12,
closing outstanding item 33 ... A firm setting, `F19` ... holds the default
threshold, £50."** That agrees with my previous report's finding.

### The change

**Three comments name £50.** I enumerated them with a search for the £ sign
across code and tests:

- `worker\categorisation\engine.py`
- `tests\test_layer5_context.py`
- `tests\test_receipt_accounts.py`

Each now says the figure was **first decided by Paul on 2026-09-12, amendment
349, and restated by him on 2026-11-16**, and "by Paul's decision of 2026-11-16"
is struck. The edit script asserted each anchor once, kept each file's line
endings (CRLF for the first two, LF for the third), and **checked each file's
syntax tree was unchanged once docstrings were blanked.** I rewrapped two lines
afterwards and read them back.

**Suite: 1950 passed, 2 skipped, 1644 subtests, green.** No commit added a file.

---

## 3. L2

**Not touched.** `2026-09-05_DESIGN_receipt_accounts.md` now shows as modified
in the working tree. That is the consultant session's correction, and it is in
no commit of mine.

---

## Flags

**M1. Amendment 349 says the threshold is gated by accounting method. The brief
says the new rule applies on both bases alike.**

- Amendment 349's heading is "A CAPITALISATION THRESHOLD IS ADDED AS A FIRM
  SETTING WITH A PER-CLIENT OVERRIDE, **GATED BY ACCOUNTING METHOD**".
- In `2026-08-20_LIST_settings_firm_and_client.md`, C22 greys out C21 when the
  client is on the cash basis.
- **The brief's section 3 says the 0061 rule "applies on the cash basis and the
  accruals basis alike."**

These may be two different things: the threshold field's visibility on the one
hand, and the referral to Paul on the other. But read side by side they
disagree. **Obvious fix:** the design document says which governs when item 55
is briefed. **That is the consultant session's call, so it is not offered as
mine.**

**M2. One docstring line in `tests\test_layer5_context.py` runs to about 95
characters** after the rewrap. Cosmetic, and left.

## My own mistakes

1. **My first search for the 0060 to 0065 rows (`grep "^006"`) found nothing**,
   because each row starts with `PHV_DRIVER,`. I switched to the csv module and
   counted with the parser's own rule, which is the better evidence anyway.
2. **I cut amendment 349's row at 600 characters while reading it.** The £50
   was past the cut, so I searched the full row for it before relying on it.
   That is the truncation habit again, caught this time before it misled me.

## State at the end

- `feat/console-phase0` is at `e984433` locally and `17627df` on origin.
  **`3cb9aea` and `e984433` are unpushed.**
- The staged handover rename is still staged.
- The other sessions' `.md` files, including the newly modified design note,
  are untouched.
- `Intellibills\Charts\` was read only. No database writes and no OpenAI calls.
- This report is untracked.
