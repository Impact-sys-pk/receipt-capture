# Report: the ledger check compares what IntelliBooks shows

Written 2026-12-26 at 12:33 GMT by Claude Code, from
`C:\LastingImpact\receipt_capture\PROMPT_claude_code_2026-12-26_the_check_compares_the_screen.md`.
Clock read in this session: `Sat Dec 26 12:32:12 GMTST 2026`, which is GMT.

**Commit `c56399e`** on `feat/console-phase0`. Not pushed. Nothing in
`2026-07-25_BUILD_STATUS.md` marked.

---

## 1. The shape, before the build

**It is right for my half, and it does not make the weighed problem worse.** It does not make it
better either. Section 6 has a proposal that would.

Five points the IntelliBooks half has to get right. I read each one in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`.

1. **Totals over every date, not the view on screen.** `rsTB()` totals up to `rsAsAt()`, which
   defaults to Today and can be set to any as-at date or to the Opening balances view. The ledger
   holds every transaction. The block must come from `rsCatTotals("","",null)` and
   `rsAcctBalance(id,"")`, with no date and no mode, and not from what the Trial Balance happens to
   be showing. Today no client has a transaction dated after 2026-12-26 (counted per books file), so
   Today and all-dates agree now. A future-dated transaction would make them differ.
2. **Categories are the Trial Balance's `bal`, which is the negated `rsCatTotals()`.** `rsCatTotals()`
   returns line amounts with the sign unchanged. `rsTB()` prints `-totals[k]`. Accounts are
   `rsAcctBalance()` as it stands, which is already debit positive. If the raw `rsCatTotals()` is
   written, every category will read `differs`. That would be loud, not silent, but it is the most
   likely slip.
3. **"One entry per bank account" has to mean every entry in `books.accounts`.** `rsTB()` loops over
   all of them. Client_007 holds a `personal` and a `platform` account beside the bank, and
   Client_004 holds a `personal` one. I match each on its id, including the Personal (notional)
   account, which the ledger names `Equity:3200-...:<Name>`.
4. **`""` and `"9995"` are both fine.** `rsCatTotals()` puts blank lines under `""` and an explicit
   9995 line under `"9995"`. The ledger posts both to 9995, so I add the two before comparing. No
   live books file holds an explicit 9995 line today.
5. **Nil rows can be written or left out.** A missing key reads as 0.00, because `rsTB()` drops nil
   rows. Strings with two decimals are what I expect. A number also reads, exactly, through
   `Decimal(str(value))`.

## 2. What the consultant session read, checked

- **Shaun's figures: confirmed.** Shaun is Client_007. Generating his books and summing the ledger
  Beancount loaded gave +548.53 on `amy1lfoaw`, which the ledger names `Assets:1200-Mettle`, and
  -623.53 on 9995. A positive ledger sum is a debit, so the sign convention in the brief holds. I
  then emulated `rsTB()` over all dates in Python for all six books files. Every account agreed on
  every client.
- **"`worker\ledger_check.py` already loads the file and discards the entries": confirmed.** It read
  `_, errors, _ = loader.load_file(...)`.
- **"Four of the five clients": the count is six, and none has the block.**
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\` holds six live books
  files: Client_001, 003, 004, 005, 006 and 007. None carries `displayedTotals`, Shaun's included,
  because the IntelliBooks half is not built yet.

## 3. What I built

`C:\LastingImpact\receipt_capture\worker\ledger_check.py`

- **`compare_displayed(books, entries)`.** It sums postings per account from Beancount's own
  entries. It matches a money account on its id, through the generator's own `money_account()`,
  because a bank's code can equal a category's (Client_004's bank is coded 1200). It matches a
  category on the code at the head of the ledger account's last component, so a generator that
  named the wrong account would show up as a difference. Comparison uses `Decimal` to the penny,
  never float. Any account on only one side is compared against 0.00.
- **Three new fields on every result:** `displayed_totals` (`agreed`, `differs`, `absent`, or null
  where Beancount did not pass), `displayed_saved_at`, and `differences`, a list of
  `{"account", "intellibooks", "ledger"}`.
- **No block: the outcome is `passed` and `reason` stays null.** `displayed_totals` reads `absent`.
  I first wrote the test to put this in `reason`, then saw that three existing tests and the
  Dashboard treat a pass as reason null. I changed my test before writing any code.
- **A block that will not read** (not an object, or a figure that is not an amount) is `refused`.
  The reason names `displayedTotals`.
- **`run()` logs a `differs` as it logs a refusal.** The message format is unchanged for `refused`.

`C:\LastingImpact\receipt_capture\check_ledger.py`: **exit code 7** for `differs`. A new line,
`IntelliBooks figures: agreed with the ledger | differ from the ledger | not compared, ...`, and
one `Difference: <account>, IntelliBooks <x>, ledger <y>` line per difference.

**The wording, from a real run** on a scratch copy of Client_007 with Mettle one penny out:

> IntelliBooks' Trial Balance figures differ from the ledger on 1 account. Assets:1200-Mettle:
> IntelliBooks 548.54, ledger 548.53. The usual cause is that the books file was edited outside
> IntelliBooks after the figures were written, for example by a migration. Then the ledger is right
> and nothing is wrong with the books: open Client_007 in IntelliBooks Desktop and save, which writes
> fresh figures, and this clears at the next check. If it is still here after a save, IntelliBooks is
> reading these lines differently from the ledger, and its Trial Balance and SA103F export are wrong.

If the block's `savedAt` is not the file's, one more sentence says the two were not written
together.

**Unchecked:** "and save" names no control, because I have not seen the save control on screen.
Put its label in if there is one.

## 4. Why a fourth outcome, `differs`, and not `refused`

- **`refused` says the books or the ledger are not fit to read.** On a difference the ledger was
  written and Beancount passed it.
- **The usual cause is a hand migration, and then nothing is wrong.** Paul decided the wording
  should read as an instruction rather than an alarm. `refused` would put it under the red REFUSED
  heading on the Dashboard, and under "The books were refused" in `Ledger.bat`, which says the
  opposite.
- **It still must not read as a pass**, because the second cause is a wrong figure on a tax return.
  So it gets its own outcome, its own exit code and a log line.

**What the IntelliBooks half has to change, read on screen:**

- **`renderLedgerLine()` in `IntelliBooks-Desktop-v3.html` shows any outcome that is not `passed`
  or `skipped` as REFUSED in red.** A `differs` will show that way until it learns the new word.
  This cannot happen before the block exists, because with no block nothing is compared.
- **`renderLedgerLine()` does not show `reason` on a pass.** That is why "absent" is a field and
  not a reason. Read `displayed_totals` if the Dashboard should say "figures not compared".
- **`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Ledger.bat` has no
  line for exit 7.** As it stands it prints nothing extra, pauses, and does not open Fava. Whether
  Fava should open on `differs` is Paul's decision. In the outside-edit case the ledger is the right
  one.

## 5. Tests

`C:\LastingImpact\receipt_capture\tests\test_ledger_displayed_totals.py`, 18 tests. **Red first:**
16 of 17 failed, for example `KeyError: 'displayed_totals'`,
`AssertionError: 'passed' != 'differs'`, and
`AttributeError: module 'check_ledger' has no attribute 'EXIT_DIFFERS'`. The 18th was added after
the change to the absent test. **One passed on red:**
`test_figures_written_as_numbers_are_read_exactly`. It asserts only `passed`, so it could not fail
before the comparison existed. Once the comparison was in, M1 and M6 below caught it.

**One existing test edited:** `test_a_pass_writes_the_ledger_and_a_result_with_both_times` in
`tests\test_ledger_check.py` asserts the whole result, so it gained the three new fields.

**Mutations.** Each anchor was asserted to match exactly once, each printed its unified diff, and
the file was restored byte-exact afterwards (`restored: True`). Run against the three ledger test
files:

| Mutation | Diff | Caught by |
|---|---|---|
| M1 agreeing figures read as a difference | `if theirs != ours:` to `if True:` | 10 tests, including `test_figures_that_agree_pass` |
| M2 a difference is not reported | `if theirs != ours:` to `if False:` | 10 tests, including `test_one_account_that_differs_is_named_with_both_figures` |
| M3 no block reads as agreed | `ABSENT` to `AGREED` in the early return | 3: `test_no_displayed_totals_compares_nothing_and_says_so`, `test_the_on_demand_route_says_when_nothing_was_compared`, and the existing exact-shape test |
| M4a a penny's tolerance | `if abs(theirs - ours) > _CENT:` | 1: `test_one_penny_is_a_difference` |
| M4b float sums, no rounding | three anchored lines | 1: `test_pennies_that_a_float_sum_would_get_wrong_agree` |
| M5 Awaiting a category not added to 9995 | drop the `or UNCATEGORISED_CODE` | 1: `test_awaiting_a_category_and_9995_are_one_ledger_account` |
| M6 money accounts matched on the name's code | `if name in money_names:` to `if False:` | 10 tests, including both id-matching tests |

**Suite**, `.\.venv\Scripts\python.exe -m pytest -q`:

- Baseline, before any change: **2478 passed, 2 skipped, 1963 subtests**
- Before the commit: **2496 passed, 2 skipped, 1963 subtests**
- After the commit, which added a file: **2496 passed, 2 skipped, 1963 subtests**

**On live data, read-only, with ledgers written only to my scratchpad:** `check_one()` over the six
books files gave `passed` and `absent` for all six. A scratch copy of Client_007, given the figures
emulated from `rsTB()`, gave `agreed`. With Mettle one penny out it gave `differs`, naming
`Assets:1200-Mettle`.

## 6. The thing to weigh

**The shape cannot tell a hand edit from a fault, and nothing I can build on my side can.** Both
leave `savedAt` alone. **A proposal for the IntelliBooks half:** write beside the totals a
fingerprint of the lines they were totalled from. One way is a SHA-256 over the transactions' `id`,
`category`, `accountId` and `amount`, serialised in a fixed order. Then:

- fingerprint differs: the books were edited since the save, which is certain
- fingerprint matches and the figures differ: IntelliBooks is reading a line differently, which is
  certain and is the real fault

**That turns a difference that is usually explained into one that never needs explaining.** It
needs one serialisation agreed by both halves. I have not built it, because it is a contract change
neither half has agreed.

**One existing behaviour makes the false differences rarer than the brief expects, and also later.**
`run()` rechecks a client only when its `savedAt` moves. A hand migration does not move it, so the
automatic route does not see the edit until the pipeline next restarts, when every client is
checked. `Ledger.bat` sees it straight away. So a migration's `differs` reaches the Dashboard at the
next restart, not at the next poll.

## 7. Flags

1. **`C:\LastingImpact\receipt_capture\generate_beancount.py` has an uncommitted change that is not
   mine.** It accepts a transfer leg coded 1260, from amendments 667 and 669. My three suite runs
   included it. Client_007 holds 1260 legs and passes only with it. Until it is committed, a
   pipeline run records a `pipeline_version` that does not describe the generator that ran. I did
   not stage it.
2. **The running pipeline does not have this change until it is restarted.** That is Paul's.
3. **This report is not committed**, matching the 2026-12-01 reports, which are untracked.

## 8. Confidence

- **High that the comparison does what section 3 says.** Every behaviour has a test that fails when
  its mutation is applied, and the real-data runs agree.
- **High that the sign convention matches what `rsTB()` prints.** I read `rsTB()`, `rsCatTotals()`
  and `rsAcctBalance()`, and the emulation agreed on all six clients.
- **Medium that the IntelliBooks half will agree on its first save.** The emulation is my own
  reading of that code in Python, not the browser's output, and points 1 to 3 of section 1 are the
  places it could slip.
