# Handover, consultant session, 2026-11-19

Written 2026-11-19 at 19:35 GMT, Cowork consultant session, at Paul's
instruction, for the session that takes over. Paul has said the next session is
to **deal with the three flags in section 3 immediately**, before anything else.

`2026-11-18_HANDOVER_consultant_session.md` is spent and belongs in `archive\`,
with `git mv` on Paul's machine, along with the handovers it names.

## 1. Read these first, in this order

1. `CLAUDE.md`, the section "How this project is worked". The traps live there
   and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`. This is the running list. No handover
   carries the list. Today's work was added to it as **section 6, "The double
   entry ledger, 2026-11-19"**, items L1 to L11. Sections 1 to 5 were not
   touched.
3. `2026-11-19_NOTE_ledger_decisions.md`. Paul's fifteen recorded decisions on
   the ledger work, in his own words.
4. `2026-11-19_REPORT_claude_code_books_migration.md` and
   `2026-11-19_REPORT_claude_code_beancount_generator.md`. Both written by
   Claude Code today. Read them in full before verifying anything in them.
5. `2026-07-25_BUILD_STATUS.md`, sections 16 and 17.
6. `2026-07-25_CONSOLE_DESIGN.md` when you need to know why something is as it
   is. Its amendment record is history and not direction.

## 2. What this session is, and what it owns

- The consultant session owns verification, `2026-07-25_CONSOLE_DESIGN.md`,
  `2026-07-25_BUILD_STATUS.md`, `2026-11-14_LIST_outstanding_items.md`, the
  `PROMPT_*.md` briefs, and `IntelliBooks-Desktop-v3.html`.
- Writing `IntelliBooks-Desktop-v3.html` is a standing instruction of
  2026-09-06, confirmed by Paul again today. It is not a breach and does not
  need disclosing case by case. The standard of evidence is unchanged:
  `node --check` on the whole script block with a negative control, the changed
  function driven directly over its cases, a `.bak-before-<change>` copy written
  first and proved byte-exact, and the written file staged back and md5
  compared.
- Claude Code owns the Python at `C:\LastingImpact\receipt_capture` and writes
  nothing under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`.
- Paul is the only channel between the sessions and is the accounting authority.
- Paul's rule of 2026-08-24 applies to everything below: an agreed change that
  can be made immediately is made immediately and is not put on a list. He
  pulled this session up on it today.

## 3. FIRST TASK. The three flags from the generator report

These are Claude Code's three flags on `generate_beancount.py`. Paul said "Deal
with the three flags now" at 19:2x GMT. Work was in progress when the handover
was called. What follows is what has been **established by reading and
measuring**. It is not repeated from the report.

### 3.1 Flag 2, `either` not surviving into the books. ANSWERED. No defect

**Established**, by reading `IntelliBooks-Desktop-v3.html`:

- `parseChartCsv()` holds the line `if(rec.type==="either")rec.type="assets";`
  at line 1016 of the file as it stands at md5
  `2e4e860e1d21e49203efd87c26dcc86d`.
- The comment above it, lines 997 to 999, records why: the master's `type` has
  six values and the app has five; `either` means the side depends on the
  balance, which matters to accounts production and not to IntelliBooks. **Paul's
  ruling, 2026-09-01: the csv in IntelliCharts keeps `either`.**
- `VAT_TYPES` at line 927 is `["assets","liabilities","equity","income",
  "expenses"]` and `parseChartCsv()` throws on any other value, so `either`
  could not reach a books file even if the line were removed.
- The three `either` accounts in `Master_COA.csv` are **1201 Bank overdraft,
  1240 Credit card account, 1900 Suspense account - balance sheet**. Counted
  from the file rather than from memory. `FIN_ADVISER.csv` has two of the three and no
  1201.
- Arithmetic check that the conversion is what is happening: `PHV_DRIVER.csv`
  holds 20 `assets` and 3 `either`; Client_007's books hold 23 `assets` and no
  `either`.

**The obvious fix, and it is in Claude Code's file, so it is a brief rather than
an edit here**: `generate_beancount.py`'s `either` to `Assets` rule is
unreachable on any real books file. Either delete it, or keep it and carry a
one-line comment saying it is a guard against a books file written by something
other than IntelliBooks. Deleting it is the recommendation, because a branch
that cannot run is a branch nobody tests. Put it to Paul; it is his call which.

### 3.2 Flag 3, `vat_treatment` using two vocabularies. CAUSE FOUND. Needs Paul

Claude Code reported this as an age-of-chart-copy difference between clients.
**That framing is incomplete and one file disproves it.** Enumerated across all
six books files and all nine published charts:

| Books file | chartSource | chartPublished | `Standard` | `20%` | `Zero-rated` | `0% zero-rated` |
|---|---|---|---|---|---|---|
| Client_001 | SALE_OF_SERVICES.csv | 2026-09-04 12:10 BST | 0 | 37 | 0 | 2 |
| Client_003 | SALE_OF_SERVICES_LTD.csv | 2026-09-04 11:45 BST | 0 | 37 | 0 | 2 |
| Client_004 | PHV_DRIVER.csv | **2026-11-19 18:22 GMT** | **6** | **24** | **2** | 0 |
| Client_005 | SALE_OF_SERVICES_PARTNERSHIP.csv | 2026-09-04 12:10 BST | 0 | 37 | 0 | 2 |
| Client_006 | PHV_DRIVER.csv | 2026-09-05 15:09 BST | 23 | 0 | 2 | 0 |
| Client_007 | PHV_DRIVER.csv | 2026-11-19 18:22 GMT | 25 | 0 | 2 | 0 |

All nine charts in `IntelliCharts\Chart Library\` use `Standard` and
`Zero-rated` today. **None uses `20%` or `0% zero-rated`.** So those words in
four books files are a stale copy of a vocabulary the master no longer uses.

**The cause, read in the code**: `importChartToClient()` computes
`added=rows.filter(r=>!have.has(String(r.code)))` and then writes
`books.categories=(books.categories||[]).concat(added.map(r=>({...r})))`. **An
account whose code is already in the books file is never updated.** Only missing
codes are added. Client_004 is the proof: it was re-imported at 18:22 today and
still holds 24 `20%` rows beside the 6 `Standard` rows that arrived with the
import.

**The obvious fix, and it needs Paul's decision before it is made**: the import
should refresh the fields of an account that is already there, rather than only
adding the ones that are missing. It is his call because an operator may have edited an
account in the ledger and a refresh would write over that edit. Three options to
put to him, shortest first:

1. Refresh every chart field on an existing code, and say in the toast how many
   were refreshed.
2. Refresh only where the books value is not one the operator set, which means
   adding a flag to say which fields a person has touched.
3. Leave the import alone and have the generator normalise the vocabulary when
   it reads a books file.

Option 3 fixes the Beancount output and leaves the wrong words on screen in
IntelliBooks, so it is the weakest. Say so when you put it to him.

**Do not re-import the four stale clients' charts hoping to fix this.** It has
been measured and it does not.

### 3.3 Flag 1, transfers refused by the generator. NOT YET TESTED

**What is established:**

- No live books file holds a transfer today. All 36 transactions across the six
  files were read this afternoon and none carries a `transferId`.
- A transfer is two transactions, one per bank statement line, joined by a
  shared `transferId`. `linkTransfer()` is what sets it.
- IntelliBooks' `rsCatTotals()` skips any transaction carrying a `transferId`
  entirely, so a transfer contributes nothing to category totals there.
- After the lines migration, each leg carries a money line and an
  empty-category line, because `rebuildTxLines()` adds
  `{category:"",amount:rest}` whenever the category side does not balance the
  money side.
- The generator maps an empty category to 9995 Uncategorised.

**Claude Code's claim is that the two trial balances would then disagree on
Uncategorised by the size of every transfer. That claim has not been tested and
this session believes it may be wrong.** Both legs exist, they are equal and
opposite, so the two 9995 postings should net to nil and leave Beancount's
Uncategorised at nil, which is what IntelliBooks shows. **Test it before acting
on it.** The test is cheap: build a transfer pair in the new shape in a scratch
copy of a books file, run `generate_beancount.py` over it, run `bean-check`,
and compare Beancount's trial balance against IntelliBooks' own.

- If the two agree, there is nothing to fix and the generator's refusal of a
  transfer should become acceptance. Record the measurement in the design
  document.
- If they disagree, Claude Code's recommendation is one transaction carrying
  both money lines and nothing else. **Do not adopt that without thinking about
  the bank grid**, which shows one row per statement line. Merging two statement
  lines into one transaction changes what the operator sees on two screens.

Do not hand Claude Code the figure. Ask for the enumeration to be made again.

## 4. What was built today, and where it stands

### 4.1 The shape change

IntelliBooks transactions now hold a `lines` array in which the money side is a
posting of its own. A money line carries `accountId` and no `category`. A
category line carries `category` and no `accountId`. The two sides sum to nil.
The books hold money out as negative on a line and Beancount holds expenses
positive, so the generator negates every line.

Client_007's 2026-09-21 transaction, read from the file, is the worked example:

```json
{"id":1,"date":"2026-09-21","desc":"Shell Co-op Harborne","ref":"Paid personally",
 "receiptId":"53e274bc-8a9e-41d2-9148-db26b8934274",
 "lines":[{"category":"7301","amount":-64.88,"vat":5.95,"vatRate":"Auto"},
          {"category":"7391","amount":-3.6,"vat":null,"vatRate":"Auto"},
          {"category":"3210","amount":-3.2,"vat":null,"vatRate":"Auto"},
          {"accountId":"amwlw80f0","amount":71.68,"vat":null,"vatRate":"Auto"}]}
```

### 4.2 Readers and writers, all in `IntelliBooks-Desktop-v3.html`

One reader, one writer, one guard, which is the pattern the file already used
for `obWrite`.

- Money side readers: `txMoneyLines()`, `txMoneyLine()`, `txAccountId()`,
  `txAmount()`, `txAmountFor()`. The money side is plural because an opening
  position states several bank accounts at once.
- Money side writers: `rebuildTxLines()`, `setTxMoney()`, `setTxLines()`.
- Category readers and writers: `txLines()`, `txCategory()`, `setTxCategory()`,
  `isSplit()`, `isCategorised()`.
- VAT readers and writers: `txVat()`, `txVatRate()`, `txVatRateSet()`,
  `setTxVat()`, `setTxVatRate()`. The header `vat`, `vatRate` and `vatRateSet`
  keys are deleted by the writers.
- `obWrite()` now balances the opening position before writing and writes **one**
  lined transaction. A difference goes to `OB_SUSPENSE_CODE`, which is 1900, and
  raises a toast.
- `bankFilter()` excludes a transaction carrying `openingBalance`.
- `migrateBooks()` carries a guard: a transaction with neither a header
  `accountId` nor a money line takes `books.accounts[0].id`.

### 4.3 Guards and harness, in `IntelliBooks\App\`

- `guards.mjs`: guard TEN, only `setTxMoney()` assigns `accountId` or `amount`
  and only `setTxLines()` assigns or deletes `lines`. Guard ELEVEN, only
  `setTxCategory()` assigns a transaction's `category`. Guard TWELVE, only
  `setTxVat()` and `setTxVatRate()` assign `vat`, `vatRate` or `vatRateSet` on a
  transaction. Each has an allowlist; read it before adding a caller.
- `reports.mjs`: check EIGHT fixed so a nil balance account still prints. Check
  ELEVEN added, which converts a books file to the new shape in memory and
  asserts the Trial Balance is identical in both shapes. Check TWELVE added,
  which asserts a transaction carrying a money line sums to nil.

**The harness lies when a helper changes shape in the app.** `reports.mjs`
slices the reports block out of the HTML and supplies its own copies of the
helpers in a PRELUDE. It cost a stack overflow today that both harnesses passed.
**When you change a helper in the app, change the PRELUDE copy in the same
edit, and prove the negative control fires against the harness copy.**

### 4.4 The chart

- `COA_MASTER_v2.xlsx` went from 240 accounts to 241. **9995 Uncategorised**,
  expenses, active, all. Added to the Master sheet and to the Charts sheet with
  an `x` in all eight chart columns, using `publish_master.py`'s own
  `capture_validations()` and `restore_validations()`. Sixteen
  `x14:dataValidation` blocks before and sixteen after, counted.
- `mapping_coa_sage_final_accounts.csv` went from 672 data rows to 675. Three
  rows for 9995, one per entity type, all mapping to 9999 Suspense.
- 9995 is deliberately kept apart from 9999. Paul's decision.
- **Only Client_004 and Client_007 have re-imported and hold 9995.** Client_001,
  Client_003, Client_005 and Client_006 do not. None of the four holds an
  uncategorised line today, so nothing is broken by it. This is item L11.

### 4.5 The generator

`generate_beancount.py` at the repository root, Claude Code's file. Takes
`books [books ...] --out OUT --charts CHARTS`. Verified by this session:
`bean-check` clean on all six live clients, postings total nil, and every figure
identical to this session's own independent generator on Client_004 except two
naming differences. Beancount's trial balance for Client_004 matches
IntelliBooks' own line for line.

## 5. Open with Paul

| # | What | Who |
|---|---|---|
| L8 | Whether an opening balance difference needs a suspense account apart from 1900 | Paul |
| L9 | Whether the console is in scope for the ledger work. Parked | Paul |
| 3.2 above | Which of the three options fixes the stale VAT vocabulary | Paul |
| 3.1 above | Delete the unreachable `either` rule from the generator, or comment it | Paul |
| asked once, unanswered | May the fourteen section 4 items that passed on screen on 2026-11-18 be closed, and may it be recorded against item 61 that its gross refusal does not refuse | Paul |

**A decision already made and not yet briefed.** Paul decided at 19:23 that
`Personal (notional)` is a notional bank account in IntelliBooks and goes to
`Equity:3200-<CapitalIntroducedName>:<SluggedAccountName>` in Beancount, with
the parent's name read from the client's own chart. **The generator brief was
written at 18:52, before the decision existed, so the generator puts
`Personal (notional)` under `Assets` today. It is correct against the brief and
wrong against the decision.** The treatment was proved working by hand:
`bean-check` clean, leaf `-100.68`, parent roll-up `-100.68`. Brief it.

**Also to tell Claude Code:** yes to adding `beancount==3.2.3` to
`requirements-dev.txt` and to pinning the three dependencies it pulled in.

## 6. Flagged today and not repaired

- **L10.** Client_005's books copy holds `3200 Capital introduced - Partner 1`,
  `3201 Capital introduced - Partner 2`, `3210 Drawings - Partner 1` and
  `3211 Drawings - Partner 2`, which exist in neither the master nor the
  published partnership chart. **The cause was found this evening and is not a
  defect**: `applyPartnerBlocks()` replaces the master's single 3200 and 3210
  with one capital and one drawings account per partner, taking 3200+n and
  3210+n. It is deliberate and the comment above it explains why.
- **The 3211 collision is real and is already Paul's.** The reserved drawings
  block 3210 to 3219 overlaps 3211 Taxation paid from capital in the master, so
  a partnership with two or more partners produces two accounts numbered 3211.
  Found 2026-09-04. `chartDuplicateCodes()` refuses the import rather than
  letting it through silently. Whether the drawings block moves or 3211 moves is
  a decision about the master and it is his.
- **L11**, the four clients without 9995, covered at 4.4 above.

## 7. Files changed today

On Paul's machine, under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`:

| File | md5 as left |
|---|---|
| `IntelliBooks\App\IntelliBooks-Desktop-v3.html` | `2e4e860e1d21e49203efd87c26dcc86d` |
| `IntelliBooks\App\reports.mjs` | `f69e949a5ab1b7a2a257016ad6b18607` |
| `IntelliBooks\App\guards.mjs` | `6afcc62099d232e4922a69f10a0e5c28` |

All six files in `IntelliBooks\Books\` were migrated to the lines shape.
**36 transactions in total, every one balanced, and no header `amount`,
`accountId`, `vat`, `vatRate` or `vatRateSet` key left anywhere.** Counts as
read at 19:10: Client_001 one, Client_003 none, Client_004 thirty-two,
Client_005 none, Client_006 one, Client_007 two.

`IntelliCharts\COA_MASTER_v2.xlsx` and
`IntelliCharts\Accounts production mapping tables\mapping_coa_sage_final_accounts.csv`
as described at 4.4.

### Needs `git add` in `C:\LastingImpact\receipt_capture`

- `2026-11-19_NOTE_ledger_decisions.md`
- `PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md`
- `PROMPT_claude_code_2026-11-19_beancount_generator.md`
- `2026-11-19_HANDOVER_consultant_session.md`, this file

Claude Code's migration and generator work is also uncommitted. `git add` is
needed before a commit of a new file, and the suite is run **again after** the
commit when the change adds a file, because two source guards sweep the
git-tracked set.

## 8. Mistakes this session made today, disclosed

Listed because a report that hides a corrected error is worth less than one that
shows it.

- **Invented Beancount account names and presented them as real.**
  `Expenses:Motor:Fuel`, `Equity:Proprietor:Capital`, `Cash`, `PersonalCard`,
  `Equity:Shaun:CashIntroduced`. None came from Paul's files. He caught it. The
  example was regenerated from his own file.
- **Inflated a problem.** Client_004's two identical bank reconciliation records
  were presented as a fault needing correction. Nothing reads those records. The
  cause was carrying a failing harness check across without asking whether
  anything consumed the data.
- **Used a banned construction.** "Derived, not stored".
- **Listed work instead of doing it**, against Paul's rule of 2026-08-24. He
  pulled it up. The VAT header migration was then done at once.
- **Stack overflow on first render**, from mutual recursion between `isSplit()`
  and `txLines()`. Both harnesses passed because `reports.mjs` uses its own
  PRELUDE copies. Caught by the browser smoke test.
- **Stamped Client_006's opening on the wrong bank account.** `obWrite()` wrote
  category rows with `accountId: null` and `migrateBooks()` backfilled
  `books.accounts[0].id`. Fixed by `obWrite()` writing one lined transaction and
  by the `migrateBooks()` guard. Paul repaired the data on screen.
- **Added 9995 to the master without checking that each account needs a row per
  entity type in `mapping_coa_sage_final_accounts.csv`.** The publish failed
  validation, which runs before anything is written, so nothing was damaged.
- **A first negative control that did not fire**, because the app's `txAmount()`
  was mutated and the harness used its PRELUDE copy. Re-run against the harness
  copy.
- **A `node --check` negative control that did not fail**, disclosed as weak at
  the time. A later one, an unterminated function, failed correctly.
- **Said "Bank Reconciliation tab".** It is a button inside the Reports tab.
- **Told Paul to run `npm install acorn acorn-walk`.** Both are already in
  `IntelliBooks\App\node_modules`. The message came from this session's sandbox.
- **Briefed the generator before the decision existed**, covered at section 5.
- **Answered about his chart when he asked about Beancount.**

## 9. Things not to raise

- A leftover `C:\Intellibills\pipeline.lock`. Normal. It is not a fault.
- `AGENTS.md` at the repository root. Untracked, gitignored, nothing reads it.
- `receipt_events_INTELLITAX.ndjson` in `Intellibills\Backups\`. Paul's own
  history and settled.
- The Windows scheduled task at logon. Deliberately not set until the system
  goes live.
