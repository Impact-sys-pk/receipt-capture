# Migrate the books files to the lines shape

Written 2026-11-19 at 17:55 GMT by the consultant session, from Paul's decisions of the same day.

**Read `2026-11-19_NOTE_ledger_decisions.md` in the repository root first.** It carries the
decisions behind this and the finding that decides the order. This brief does not repeat them.

**WRITE THE SCRIPT. DO NOT RUN IT AGAINST THE LIVE BOOKS.** The books files are under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\`, which is outside this
repository, and item 2 of the AUTOMATIC list in `CLAUDE.md` forbids you to write there. Prove the
script on copies in a temporary folder. Paul runs it on the live files himself, after reading your
report.

---

## 1. What the script does

One transaction at a time, in every `Client_*-books.json` it is pointed at:

- A transaction keeps its `lines`, or gets them.
- The money side leaves the header and becomes a line carrying `accountId` and no `category`.
- Where the categorised lines do not account for the whole amount, the remainder becomes a line
  carrying an empty `category`.
- The lines then sum to nil.
- `amount`, `accountId` and `category` are removed from the header.

A transaction that already carries a money line is left exactly as it is. The script is safe to run
twice.

An opening balance transaction, flagged `openingBalance`, is already in the new shape if it was
written by the current `IntelliBooks-Desktop-v3.html`. Leave those alone. If you find one in the
old shape, report it and do not convert it: openings are one transaction carrying every line, and
that is a different conversion from this one.

## 2. The arithmetic, stated so you can check it rather than trust it

For one transaction, with `A` the header `amount`:

- `cats` = the existing `lines` that carry a `category`, or one line built from the header
  `category` and `A` where there are no lines, or nothing where there is no category either.
- `S` = the sum of `cats`.
- `rest` = `A - S`. Write a line `{category:"", amount:rest}` only where `rest` is not nil.
- Write a line `{accountId: <the header accountId>, amount: -A}`.
- Assert the whole set sums to nil before writing anything.

Every amount is rounded to two decimal places at each step.

## 3. Before and after, from the live `Client_007-books.json`

```
before
  amount: -71.68
  accountId: "amwlw80f0"
  lines: [ {category:"7301", amount:-64.88, vat:5.95},
           {category:"7391", amount: -3.60, vat:null},
           {category:"3210", amount: -3.20, vat:null} ]

after
  lines: [ {category:"7301",       amount:-64.88, vat:5.95},
           {category:"7391",       amount: -3.60, vat:null},
           {category:"3210",       amount: -3.20, vat:null},
           {accountId:"amwlw80f0", amount: 71.68, vat:null} ]
```

## 4. What the script must do for safety

- Take the books folder as an argument. Do not hardcode a path.
- Write a `.bak-before-lines-migration` copy of each file before touching it, and read it back and
  compare it byte for byte with the original before going on.
- Refuse the whole file, writing nothing, if any transaction in it fails the sum assertion.
- Print a per-file summary: transactions read, converted, already converted, skipped and why.
- Leave every other key in the file untouched, including `bankRecs`, `balances`, `rules`,
  `mappings`, `categories`, `accounts`, `chartSource` and `chartPublished`.
- Preserve `vat` and `vatRate` on each category line exactly as they are.

## 5. How to prove it

**Enumerate the set yourself. Do not take any count from this brief.** The counts below are what
the consultant session read on 2026-11-19 and they are here so a disagreement is visible, not so
they can be repeated back.

| Client | Transactions | With lines | Header category | Neither |
|---|---|---|---|---|
| Client_001 | 1 | 0 | 1 | 0 |
| Client_003 | 0 | 0 | 0 | 0 |
| Client_004 | 32 | 2 | 6 | 24 |
| Client_005 | 0 | 0 | 0 | 0 |
| Client_006 | 0 | 0 | 0 | 0 |
| Client_007 | 2 | 2 | 0 | 0 |

**Red before green.** Write the test first. Where that is not possible, mutate the script from a
pristine copy and show which test catches each mutation and that no others do. At least these
three mutations, because each one produces a file that loads and is wrong:

1. The uncategorised remainder line is not written. The transaction stops balancing while the bank
   balance and the category totals both stay correct, so only a sum assertion catches it.
2. The money line is written with the same sign as the header rather than the opposite.
3. The header `amount` and `accountId` are left in place beside the new lines.

**Then run the arithmetic harness over the converted copies.**

```
cd "C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App"
```

```
node reports.mjs
```

It takes `BOOKS_DIR` from the environment, so point it at your temporary folder rather than the
live one. Check twelve asserts that a transaction carrying a money line sums to nil, and check
eleven asserts that the trial balance is identical in both shapes. Both must pass on every file.

## 6. What to report, and where

Write your report to `2026-11-19_REPORT_claude_code_books_migration.md` in the repository root.

Carry in it:

- The counts you enumerated, beside the ones in section 5, and say plainly where they disagree.
- The tests you wrote, red before green, with the failing output quoted.
- Each mutation and which test caught it.
- The harness output over your converted copies, whole.
- Anything you found that this brief did not ask about. Report it, do not repair it.
- Any mistake you made, including one you caught and corrected.

## 7. What not to do

- Do not write to anything under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`.
- Do not change `IntelliBooks-Desktop-v3.html`, `reports.mjs` or `guards.mjs`. Those are the
  consultant session's and are already done.
- Do not mark anything built in `2026-07-25_BUILD_STATUS.md`. The consultant session writes that
  file and verifies the work first.
- Do not convert an opening balance transaction. See section 1.
