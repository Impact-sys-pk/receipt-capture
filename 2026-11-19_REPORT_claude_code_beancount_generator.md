# Report: the Beancount generator, stage E

Written 2026-11-19, finished at 19:17 GMT, by Claude Code, from
`PROMPT_claude_code_2026-11-19_beancount_generator.md`, after reading
`2026-11-19_NOTE_ledger_decisions.md`. Clock read in Git Bash, which prints `GMTST`, Windows' "GMT
Standard Time" with the spaces stripped, so it is Europe/London.

**Nothing under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\` was written.** The books
and the published charts were read; every generated file went to the session scratchpad.
`IntelliBooks-Desktop-v3.html`, `reports.mjs` and `guards.mjs` were run, not changed.

---

## 1. The one-line fix, first

Added `"migrate_2026_11_19_books_to_lines.py::migrate_file"` to the allowed set in
`tests/test_statement_client_copy.py`, with a comment saying it writes the migration's backup beside a
books file under `IntelliBooks\Books\`, is not a `.json` and is nothing under `Clients\`.

- That test class alone: `2 passed in 0.72s`.
- The whole suite after it: `2008 passed, 2 skipped, 1668 subtests passed in 162.83s`.

## 2. What was written

| File | What |
|---|---|
| `generate_beancount.py` | The generator. Repository root |
| `tests/test_beancount_generator.py` | 16 tests |
| `tests/test_statement_client_copy.py` | The one-line fix above |

**Beancount 3.2.3**, installed into `.venv` with `pip install "beancount==3.2.3"`. It brought
`click-8.5.1`, `python-dateutil-4.0.0` and `regex-2026.11.19`. See flag 4.

**Running it:**

```
.\.venv\Scripts\python.exe generate_beancount.py "C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\Client_007-books.json" --out C:\somewhere\outside\OneDrive --charts "C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Charts"
```

then `.\.venv\Scripts\bean-check.exe C:\somewhere\outside\OneDrive\Client_007.beancount`.

**Choices the brief did not make, so they can be checked rather than found:**

- **The open date is the day before the earliest transaction in the file.** The brief left it to me.
  It is the latest date that is still before every transaction, so it is reproducible from the file
  alone and moves only if an earlier transaction is added, which regenerating the file picks up. A
  fixed early date such as 1970-01-01 would also work and would never move; I chose the derived date
  because it says something true about the books. **An account is opened only where a posting uses
  it**, so an empty client is a file with two option lines and nothing else, which `bean-check`
  passes.
- **`--charts` is a second source for a code the client's own `categories` does not hold.** This is
  needed today: Client_004 has 24 uncategorised lines and its `categories` is a copy of the chart
  taken 2026-09-04, before 9995 existed. The brief says to read 9995 "from the client's chart"; I read
  it from the client's `categories` first and from the published chart named by its `chartSource`
  second. A file that used the second source says so in a comment on line 3. Without `--charts`, such
  a code is refused. See flag 1.
- **The `vat_treatment` metadata comes from the books' `vat` field**, `mtd_category` from
  `mtdCategory` and `sa103f_box` from `sa103fBox`, because those are the books' own names for them.
  The published CSVs call them `vat_default`, `mtd_itsa_category` and `sa103f_box`, and the fallback
  reads those.
- **Refused, the whole file:** a transaction not in the lines shape; lines not summing to nil; a
  transfer leg (flag 3); a code in neither source; an account the books do not hold; two accounts
  that would share one Beancount name; a transaction in another currency.
- **It refuses an output folder inside the folder two above the books file**, which for the live
  books is the practice root. The rule depends on folder depth, which bit me once (section 8).
- **Transaction metadata is `books_id` and `receipt_id`**, both written as strings.

## 3. The counts, enumerated, beside the brief's

| Item | Brief | Enumerated | |
|---|---|---|---|
| Master accounts (`Intellibills\Charts\Master_COA.csv`) | 241 | 241 | agrees |
| expenses / assets / liabilities / income / equity / either | 101 / 75 / 30 / 21 / 11 / 3 | 101 / 75 / 30 / 21 / 11 / 3 | agrees |
| 9995 in the master and all eight sector charts | yes | yes, all nine files | agrees |
| Transactions across the six books files | 36 | 36: 1, 0, 32, 0, 1, 2 | agrees |
| All in the lines shape | yes | yes, 36 of 36 | agrees |

**The `either` accounts are 1201 Bank overdraft, 1240 Credit card account and 1900 Suspense account -
balance sheet** in the master and in seven sector charts. FIN_ADVISER has two: 1240 and 1900.

**Two things the counts do not show, and both matter:**

- **No books file's `categories` holds the type `either` at all.** All six carry 1201, 1240 and 1900
  as `assets`. So copying the chart into a client's books has already turned `either` into `assets`,
  and the generator's `either` rule never applies to live data. See flag 2.
- **Only Client_007's `categories` holds 9995.** Its `chartPublished` reads `2026-11-19 18:22 GMT`;
  the other five read 2026-09-04 or 2026-09-05.

## 4. The tests, red before green

**Red**, before the generator existed:

```
FileNotFoundError ... generate_beancount.py
16 errors in 0.72s
```

That red proves only that the file was absent. The mutations in section 5 carry the weight.

**Green:** `16 passed in 0.22s`.

The test the brief asked for first, the one that catches the consultant session's first attempt, is
`test_every_line_is_negated_the_money_line_included`: Shaun's Shell transaction must come out as
`+64.88, +3.60, +3.20, -71.68`. Every test that generates a file also loads it through Beancount's own
loader, which runs the same checks as `bean-check`, so a wrong file the assertions do not name still
fails.

## 5. The mutations

Run with `tests/mutation_harness.py` against the whole suite, each from a pristine copy, each printing
its diff and restoring byte for byte. **The generator refuses a transaction whose postings do not
total nil**, which by itself catches mutations 1 and 3. So those two were also run with that check
switched off, as 1b and 3b, to show the tests catch them without it.

| Mutation | Diff | Caught by |
|---|---|---|
| 1, money line not negated | `-money(...)` to `money(...)` where the line is a money line | 11 tests |
| 1b, as 1 and no balance check | the same, and `if total != 0:` to `if False:` | 10 tests |
| 2, `either` not under Assets | `"either": "Assets"` to `"either": "Liabilities"` | 1 test: `test_an_either_account_is_under_assets` |
| 3, empty category dropped | a `continue` for a line with `category: ""` | 5 tests |
| 3b, as 3 and no balance check | the same, and the check off | the same 5 |

**Every test that failed under every mutation is in `tests/test_beancount_generator.py`. No other test
in the suite moved.** Harness last lines: 11 failed, 2013 passed (1); 10 failed, 2014 passed (1b);
1 failed, 2023 passed (2); 5 failed, 2019 passed (3 and 3b). Each had 2 skipped and 1668 subtests
passed.

**Mutation 2 is caught by one test, and that test uses a made-up `either` category**, because no live
books file has one (section 3). A Liabilities root would produce the same balances with the wrong
name, and nothing in the live files could show it.

The five that failed under 3 and 3b are the three that test 9995 by name
(`test_an_empty_category_maps_to_9995_named_from_the_chart`, `test_9995_is_named_from_the_chart_not_hardcoded`,
`test_9995_missing_from_the_books_is_read_from_the_published_chart`), and two more through the
loader's balance error: `test_every_transaction_and_the_file_total_nil` and
`test_opens_are_dated_the_day_before_the_earliest_transaction`. **I first wrote this sentence as "two
that test 9995 by name" and counted wrong; corrected against the harness output above before
handing over.**

## 6. The trial balance, all six clients, whole

IntelliBooks' figures are rendered by the app's own reports block with `reports.mjs`'s PRELUDE, read
off the Trial Balance pane row by row, each row matched by its `rsDrill` link to an account id or a
category code. Beancount's figures are the sum of postings per account from Beancount's loader. **The
mapping from an IntelliBooks row to a Beancount account is done in the comparison, not borrowed from
the generator**: a category row by its code, the empty code to 9995, an account row by its name.

`IB debit-credit` is the IntelliBooks debit less its credit; positive is a debit, as in Beancount.

Run over a snapshot of the live books taken at 19:1x, after Client_001 and Client_004 were written
again at 18:54 and 19:01 (section 8). The figures are the same as the first snapshot's.

```
== Client_001: bean-check errors 0, postings total 0.00, TB check row ['60.00', '60.00']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
   Bank current                                        -60.00  Assets:BankCurrent                               -60.00  same
   7560 Computer costs                                  60.00  Expenses:7560-ComputerCosts                       60.00  same
== Client_003: bean-check errors 0, postings total 0, TB check row ['0.00', '0.00']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
== Client_004: bean-check errors 0, postings total 0.00, TB check row ['5,036.79', '5,036.79']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
   1200-1 Bank current                                4756.85  Assets:1200-BankCurrent                         4756.85  same
   1200-2 Personal (notional)                          -75.00  Assets:1200-PersonalNotional                     -75.00  same
   4000 Sales                                        -1320.00  Income:4000-Sales                              -1320.00  same
   7105 Insurance                                       38.99  Expenses:7105-Insurance                           38.99  same
   7301 Fuel and oil                                    50.00  Expenses:7301-FuelAndOil                          50.00  same
   7310 Vehicle repairs and servicing                   50.90  Expenses:7310-VehicleRepairsAndServicing          50.90  same
   7340 Parking and tolls                                7.50  Expenses:7340-ParkingAndTolls                      7.50  same
   7510 Postage & Courier Services                       2.40  Expenses:7510-PostageCourierServices               2.40  same
   7551 Telephone and mobile                            20.15  Expenses:7551-TelephoneAndMobile                  20.15  same
   7942 Card processing fees                            35.00  Expenses:7942-CardProcessingFees                  35.00  same
   8240 Licences and statutory fees                     75.00  Expenses:8240-LicencesAndStatutoryFees            75.00  same
   Uncategorised                                     -3641.79  Expenses:9995-Uncategorised                    -3641.79  same
== Client_005: bean-check errors 0, postings total 0, TB check row ['0.00', '0.00']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
== Client_006: bean-check errors 0, postings total 0.00, TB check row ['54.99', '54.99']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
   1200 Starling                                        54.99  Assets:1200-Starling                              54.99  same
   1900 Suspense account - balance sheet               -54.99  Assets:1900-SuspenseAccountBalanceSheet          -54.99  same
== Client_007: bean-check errors 0, postings total 0.00, TB check row ['100.68', '100.68']
   IntelliBooks row                           IB debit-credit  Beancount account                             Beancount  result
   Personal (notional)                                -100.68  Assets:PersonalNotional                         -100.68  same
   3210 Drawings                                         3.20  Equity:3210-Drawings                               3.20  same
   7301 Fuel and oil                                    89.88  Expenses:7301-FuelAndOil                          89.88  same
   7391 Car wash                                         7.60  Expenses:7391-CarWash                              7.60  same

RESULT: every account agrees
```

**`bean-check` on each of the six generated files: exit 0, no output**, on both snapshots. **Every
file's postings total nil**, in the lines above.

## 7. The negative controls, on copies of the generated Client_007 file

**One sign flipped**, `Equity:3210-Drawings 3.20` to `-3.20`:

```
bean-check: Client_007.beancount:26: Transaction does not balance: (-6.40 GBP)
comparison:
   3210 Drawings                                         3.20  Equity:3210-Drawings                              -3.20  DIFFERS
RESULT: 2 difference(s)
```

**A whole transaction flipped**, all three postings of the 2026-07-11 Shell transaction negated. It
still balances, so this is the error `bean-check` cannot see:

```
bean-check: exit 0, no output
comparison:
   Personal (notional)                                -100.68  Assets:PersonalNotional                          -42.68  DIFFERS
   7301 Fuel and oil                                    89.88  Expenses:7301-FuelAndOil                          39.88  DIFFERS
   7391 Car wash                                         7.60  Expenses:7391-CarWash                             -0.40  DIFFERS
RESULT: 3 difference(s)
```

**This is the case for the comparison over `bean-check` alone.** An inside-out transaction is exactly
the sign error section 1 of the brief describes, and only the account-for-account comparison finds it.

## 8. Flags. Reported, not repaired

**1. Five of the six books files carry a copy of the chart without 9995.** The generator reads it from
the published chart when given `--charts`, and refuses without it. **Recommendation: re-adopt the
published chart into each client's books** so the books hold 9995 themselves, as Client_007's now
does, and `--charts` becomes a safety net rather than a requirement. **Unchecked**: I have not seen
how Desktop re-adopts a chart, and whether it overwrites a client's own edits to its categories is for
the consultant session to say.

**2. `either` does not survive into the books.** Every books file has 1201, 1240 and 1900 as `assets`,
so a credit card or overdraft in credit would be typed as an asset in IntelliBooks whatever the
master says. Decision 12 maps `either` to `Assets` in Beancount, so the generated names are the same
either way today. **Recommendation: the consultant session checks where the chart is copied into the
books and whether `either` should be kept as `either` there.** If it is, the generator already handles
it.

**3. Transfers are refused.** No live file holds one. After stage D a transfer leg carries an
empty-category line for its whole amount, and IntelliBooks' `rsCatTotals()` skips any transaction with
a `transferId`. Beancount would post that line to 9995, so the two trial balances would disagree on
Uncategorised by the size of every transfer. **Recommendation: decide how a transfer is shaped in the
lines world.** One transaction carrying both money lines and nothing else would need no special case
in either engine. Until then a transfer stops the generator rather than producing a disagreeing file.

**4. A dependency arrived dated today.** `pip` resolved `regex` to `2026.11.19`, released on the day
it was installed; `regex` versions by date, so it is the current release, not a pre-release.
Beancount is pinned at 3.2.3 and the rest float. **Recommendation: pin all four in a requirements
file** (flag 5).

**5. Beancount is in no requirements file.** The new tests import it, so a fresh checkout following
the comment in `requirements-dev.txt` would fail them. **Recommendation, one line: add
`beancount==3.2.3` to `requirements-dev.txt`.** It belongs there rather than in `requirements.txt`
because the pipeline does not use it. Checked by `pip install -r requirements-dev.txt` in a fresh
environment. Not done, because it is outside the brief.

**6. Two books files were written while I worked, by something other than me.** Client_001 at
18:54:56 and Client_004 at 19:01:03, both GMT; Client_004 shrank from 48,957 to 44,743 bytes. I took
my first snapshot just before both, so I re-ran the generator, `bean-check` and the comparison over a
second snapshot. The figures did not change. I did not look into what changed in the files.

**7. `vat_treatment` uses two vocabularies.** Client_004's categories say `20%` and `Exempt`; Client_007's
say `Standard` and `Outside scope`. The generator copies what the books hold. A report built on that
metadata will see both words for one treatment. It comes from the age of each client's chart copy, and
re-adopting the chart (flag 1) would likely settle it. **Unchecked.**

**8. Uncategorised is a credit balance under Expenses in Client_004**, -3,641.79, because more
uncategorised money came in than went out. Beancount accepts it, but anything that reports on the
Expenses root alone will be wrong until those 24 lines are categorised. Noted because 9995's own note
in the chart says it "must be nil at each period end".

## 9. My mistakes

- **The red run proved only that the generator was absent.** The mutations carry the weight.
- **My first generation run was refused by my own guard**, because the scratch snapshot sat one folder
  deep and "two above the books file" landed on the session folder. The guard did what it was written
  to do. I re-laid the snapshot as `practice\IntelliBooks\Books\`. The episode shows the guard depends
  on folder depth, which is recorded in section 2.
- **A combined shell command for the negative controls was refused by the permission layer**, because
  it chained a delete with other commands. I moved the copying into a scratch script and ran each check
  on its own.
- **I first headed this report "19:20 GMT" without reading the clock.** The clock, read afterwards,
  said 19:17. Corrected. That is the guessed timestamp `CLAUDE.md` warns about.
- **I passed a stray argument to the trial balance script once**, and it failed with "no such file".
  Re-run without it; no result came from the bad run.

## 10. Not done, as the brief says

Nothing written under the practice root. The three consultant files run and not changed. Nothing
marked in `2026-07-25_BUILD_STATUS.md`. The generator does not write to the books in any form. Nothing
committed.

## 11. The suite

**Green on the final tree: `2024 passed, 2 skipped, 1668 subtests passed in 167.16s`.** That is the
2008 after the one-line fix plus the 16 new tests. Run after the mutation harness had restored the
generator, which it asserted byte for byte after each mutation.

## 12. Suggested commit

```
feat(beancount): generate a Beancount file from a books file

Stage E. Every line negated, either under Assets, an empty category to 9995
named from the chart, open dated the day before the first transaction. The
trial balance agrees with IntelliBooks' own, account for account, on all six
clients. Also allows the stage D migration's backup in the sidecar guard.
Files: generate_beancount.py, tests/test_beancount_generator.py,
tests/test_statement_client_copy.py,
2026-11-19_REPORT_claude_code_beancount_generator.md
Suggested branch: feat/console-phase0 (current)
```

**Confidence: high that the generated files agree with IntelliBooks' trial balance for all six
clients today**, because the comparison is account for account, it reads IntelliBooks' figures off the
app's own reports block, and it caught an inside-out transaction that `bean-check` passed. **Medium
that it stays right as the books grow**, because `either` and transfers are untested against real
data, and both are flagged above.
