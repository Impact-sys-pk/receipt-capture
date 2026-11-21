# The double entry ledger: decisions and state, 2026-11-19

Written 2026-11-19 at 17:12 GMT by the consultant session, Cowork, from Paul's decisions of the
same day. Nothing in this note is inferred. Where a decision is recorded as Paul's it is one he
made, in the words he used.

**WHY THIS EXISTS.** Everything below was agreed in one chat session and would otherwise be lost.
It is not the design document. When the amendment record is next written, these decisions go into
`2026-07-25_CONSOLE_DESIGN.md` and this note becomes spent.

---

## 1. What Paul decided

| # | Decision | His words, where he gave them |
|---|---|---|
| 1 | IntelliBooks becomes a double entry ledger. Beancount is the proof and the reporting layer behind it, not the store of record | "I want IntelliBooks to effectively be a double entry ledger" |
| 2 | The money side moves out of the transaction header and into `lines`, so every transaction sums to zero. The sign convention does NOT change, and `category` and `accountId` stay as two separate fields | Asked whether to take 1, 2 or 3 of the Beancount-like options, he answered "1" |
| 3 | Migrate Client_004 and Client_007 only | "we need to migrate two accounts, clients 4 and 7" |
| 4 | `Personal (notional)` maps to a capital account. Which one is not settled | "It'll map to a capital account. That's all you need to know" |
| 5 | The SA103F disallowable column is handled on the IntelliBooks side | "surely that can be handled from the IntelliBook side" |
| 6 | An opening position that does not balance posts the difference to suspense | "Should go on the suspense account" |
| 7 | Messages appear at the top of the screen, centred, and go after 5 seconds | "top of screen, center, and display for 5 seconds and then disappear" |
| 8 | Claude Code builds the migration and the Beancount generator. The consultant session builds the rest and supervises | "Claude Code will build it, you will supervise. And build the parts that you're able to" |
| 9 | The standing instruction of 2026-09-06 stands: the consultant session writes `IntelliBooks-Desktop-v3.html` | Asked directly, he answered "Yes, it does" |

**Open, and Paul's to settle.**

- The capital account for `Personal (notional)`: `3200 Capital introduced`, or a new master code.
  29 codes are free between 3200 and 3229.
- Whether opening balance differences need their own suspense account apart from
  `1900 Suspense account - balance sheet`. Paul: "Strictly speaking, we should have a special type
  of suspense account for opening balances." Not settled, and nothing is blocked by it.
- Whether the console is in scope. Paul parked it: "I don't know, and I can't face discussing that
  with you right now."

---

## 2. The stages

| Stage | What | Who | State at 17:12 GMT |
|---|---|---|---|
| A | The arithmetic harness runs clean and catches what it should | Consultant | Check EIGHT fixed, check ELEVEN added |
| B | An opening position cannot be written one-sided | Consultant | **Built** |
| C | The money side becomes a line | Consultant | **Piece 1 built.** Pieces 2 to 4 outstanding |
| D | Migrate Client_004 and Client_007 | Claude Code | Not started |
| E | The Beancount generator | Claude Code | Drafted in session only, nothing on disk |

---

## 3. The transaction shape

Today, Shaun's 2026-09-21 Shell transaction in `Client_007-books.json`:

```
amount:    -71.68
accountId: amwlw80f0
lines: [ {category:"7301", amount:-64.88, vat:5.95},
         {category:"7391", amount: -3.60, vat:null},
         {category:"3210", amount: -3.20, vat:null} ]
```

After stage D:

```
lines: [ {category:"7301",       amount:-64.88, vat:5.95},
         {category:"7391",       amount: -3.60, vat:null},
         {category:"3210",       amount: -3.20, vat:null},
         {accountId:"amwlw80f0", amount: 71.68, vat:null} ]
```

`amount` and `accountId` leave the header. A line carries either a `category` or an `accountId`,
never both. The lines sum to 0.00.

**AN UNCATEGORISED TRANSACTION CARRIES AN EXPLICIT UNCATEGORISED LINE.** Found 2026-11-19 on
Client_004's 24 imported bank rows while building check ELEVEN. Today the uncategorised remainder
is implicit: `rsCatTotals()` computes it as the header amount less the lines. In the new shape
there is no header amount, so a transaction with no category has nothing for the money line to
balance against, and dropping the remainder loses the money from BOTH the bank balance and the
Uncategorised row. So:

```
lines: [ {category:"",   amount:-8.25},
         {accountId:"a1", amount: 8.25} ]
```

Categorising it later fills in that line's `category`. The Uncategorised row on the Trial Balance
stops being derived and becomes data.

---

## 4. The finding that decides how stage D is sequenced

**RUN THE NEW SHAPE THROUGH THE OLD READERS AND THE TRIAL BALANCE STILL BALANCES.** Measured on
2026-11-19 against a copy of Client_007 converted to the new shape:

```
Trial Balance   Account                    Debit     Credit
                3210 Drawings               3.20
                7301 Fuel and oil          89.88
                7391 Car wash               7.60
                Uncategorised                        100.68
                Trial balance check       100.68     100.68
```

The bank row has vanished and a phantom Uncategorised row of exactly the same size has taken its
place. The columns agree. The same is true of a sign error inside `txAmount()`: the columns agree,
at twice the right figure.

**So the readers are switched before the data is migrated, and check ONE cannot police it.**
Comparing the two shapes row by row is the only thing that tells them apart, which is what check
ELEVEN now does.

---

## 5. What was built today, and where

All four files are in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\`.

| Change | File | Backup written first |
|---|---|---|
| Check EIGHT gives each account a movement before testing the shared-code labels | `reports.mjs` | `.bak-before-check8-probe` |
| `obWrite()` balances the opening position to `OB_SUSPENSE_CODE` | `IntelliBooks-Desktop-v3.html` | `.bak-before-ob-balance` |
| Messages at the top, centred, `TOAST_MS=5000` | `IntelliBooks-Desktop-v3.html` | `.bak-before-toast-top` |
| `txMoneyLine()`, `txAccountId()`, `txAmount()`; `rsAcctBalance()` and `rsCatTotals()` switched to them; check ELEVEN added | both | `.bak-before-stageC1` |

Every backup was proved byte-identical to the file it replaced, and every written file was staged
back from the device and compared by md5.

`reports.mjs` carries its own copy of the three new helpers in its PRELUDE. That is the harness's
documented weakness, written down here because it bit once today: a negative control run against
the app's copy did not fire, because the harness was using its own.

**`obSave()` still carries its own copy of the opening balance arithmetic.** It asks the operator
first and `obWrite()` guarantees the answer. Two copies exist, the second is a no-op once the first
has run, and the comment in the file says so. Paul has not been asked whether to collapse them.

---

## 6. Corrections to earlier readings, so they are not repeated

- **`seq` is not a save counter.** It is a transaction id counter, incremented at three places only.
  `savedAt` is assigned once, in `saveAll()`, on every books write. A generator that wants to know
  whether a client's books have moved reads `savedAt`.
- **The pipeline does not write the books files.** `config.py` names no path under
  `IntelliBooks\Books\`. 57 call sites in the browser call `scheduleSave()`, which writes 400ms
  later.
- **There is no Bank Reconciliation tab.** It is a button inside the Reports tab.
- **Client_004's two identical bank reconciliation records are not a fault.** They are residue from
  2026-09-22, before amendment 534's one-per-account-and-period rule. Nothing reads them. The two
  harness failures they cause are the harness assuming `bankRecs` starts empty.
- **Client_007's two accounts are not a fault.** They carry no chart code at all. The `1200` in the
  harness failure was synthetic, forced by check EIGHT itself.

---

## 7. Next

Stage C piece 2: the writers. Every place that creates or edits a transaction has to write the
money line. `.accountId` is read in 27 functions and `.amount` on 60 transaction-level lines,
counted from the file with comments stripped.

Nothing in any books file has changed. All six are still in today's shape.

**This file is new and needs `git add` before it can be committed.**
