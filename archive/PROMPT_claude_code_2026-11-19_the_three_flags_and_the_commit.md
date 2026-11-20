# Brief: the three flags on `generate_beancount.py`, the capital account, and the commit

Written 2026-11-19 at 20:36 GMT by the Cowork consultant session, from Paul's decisions of this
evening. Clock read in the reply that states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-11-19_REPORT_claude_code_the_three_flags.md`.**
Paul is the only channel between the sessions, so a report with no path exists only in your own chat.

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired. If it is small and obviously right, say so and offer it in the same report.

**Figures.** This brief deliberately hands you no counts. Where a part below asks for a number,
enumerate it yourself from the files and print the enumeration, not a summary of it.

---

## Part 1. A transfer leg is accepted, and a leg carrying a coded category line is refused

`generate_beancount.py` refuses the whole file when a transaction carries a `transferId`. Your
report of today says the two trial balances would then disagree on Uncategorised by the size of
every transfer.

**That was tested by the consultant session and the two agree.** A transfer is two legs, each with
an empty-category line for its whole amount and a money line. The generator negates every line, so
the two `9995` postings are equal and opposite and net to nil, which is what IntelliBooks shows,
because `rsCatTotals()` skips a transaction carrying a `transferId` entirely.

What to change:

1. A transaction carrying a `transferId` is generated rather than refused, where its category side
   is a single line whose `category` is the empty string.
2. A transaction carrying a `transferId` and a category line with a code on it is still refused,
   naming the transaction and the codes. That shape is reachable on screen and it is the one case
   where the two trial balances disagree: a transaction already split across categories can be made
   a transfer, and the split lines stay on it. `bean-check` passes such a file, so a refusal is the
   only thing that catches it.
3. Tests for both, red before green, and a mutation showing which tests catch each.

What to report: the number of transactions carrying a `transferId` across the six live books files,
enumerated by you, with the enumeration printed.

## Part 2. The `either` rule comes out

Paul's decision, 2026-11-19: delete it.

`ROOTS` in `generate_beancount.py` maps `either` to `Assets`. No books file can hold `either`:
`parseChartCsv()` in `IntelliBooks-Desktop-v3.html` converts it to `assets` on import, and
`VAT_TYPES` makes any other value throw. The branch cannot run, and a branch that cannot run is a
branch nobody tests.

Delete the mapping, so a `type` of `either` reaching the generator is refused like any other
unrecognised type. The test that asserts an `either` account lands under `Assets` becomes a test
that such a file is refused. Say in your report which test that was.

## Part 3. `Personal (notional)` is equity, not an asset

**Paul's decision of 2026-11-19 at 19:23, made after the generator was briefed at 18:52, so the
current behaviour is correct against the old brief and wrong against the decision.**

A `Personal (notional)` account in a books file's `accounts` is a notional bank account in
IntelliBooks and belongs under equity in Beancount:

```
Equity:3200-<CapitalIntroducedName>:<SluggedAccountName>
```

The parent's name is read from the client's own chart, from the capital introduced account, and not
hardcoded. The account name is slugged the way the generator already slugs a name.

Two cases to refuse rather than guess, both of which exist in the live books:

- a client whose `categories` hold no capital introduced account at all;
- a client whose `categories` hold more than one, as a partnership does.

Refuse the file, name the client and say which case it is. Do not pick one.

Which accounts are affected is for you to enumerate: the money accounts across the six books files,
with their `type`, printed whole.

## Part 4. `vat_treatment` is left out for a client who is not VAT registered

Paul's decision, 2026-11-19. For a client who is not VAT registered there is no VAT in the ledger at
all, so an account opening that states a treatment says something untrue of that client's books.

`IntelliBooks-Desktop-v3.html` now stamps `vatRegistered` on the books file at every save, written
in `saveAll()` from the client record. The consultant session made that change this evening.

In the generator:

- `vatRegistered` false: leave the `vat_treatment` metadata off every `open`.
- `vatRegistered` true: write it as now.
- **absent: write it as now.** Absent means unknown rather than false. Every books file written
  before this evening carries no flag, and the metadata must not vanish from a VAT registered
  client's file because it has not been saved since.

`sa103f_box` and `mtd_category` are unaffected and stay in every case.

## Part 5. The dependencies

Paul's answer to your flags 4 and 5: yes to both.

- `beancount==3.2.3` into `requirements-dev.txt`.
- Pin the three it brought in, at the versions you installed.

## Part 6. The commit

Commit parts 1 to 5 together with your report.

- `git add` is needed for every new file, including the report.
- **Run the suite again after the commit**, because the change adds files and two source guards
  sweep the git-tracked set rather than the working tree. The second run is the one that counts.
- Say in the report what both runs returned.

---

## What is not in this brief and is not yours

- The stale VAT value set in four books files. Corrected by the consultant session this evening.
- One published list of VAT treatments, generated from `COA_MASTER_v2.xlsx`. With the consultant
  session.
- VAT posting to a control account. Paul's requirement, recorded, not scheduled.
