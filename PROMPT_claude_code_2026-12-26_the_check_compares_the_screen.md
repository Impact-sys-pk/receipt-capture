# Brief: the ledger check compares what IntelliBooks shows

Written 2026-12-26 at 12:10 GMT by the Cowork consultant session. Clock read in the reply that
states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-12-26_REPORT_claude_code_the_check_compares_the_screen.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired.

**Figures.** Enumerate each set yourself and print the enumeration whole. Where this brief states
what the consultant session read, check it against the code and say in your report what you found.
Do not repeat a figure back from here.

**Nothing is pushed in this brief.**

**Full paths, every time.** Never write either product name bare. `CLAUDE.md` carries the rule.

---

## Why this exists

The Dashboard's Ledger check turns a client's books file into a Beancount file and lets Beancount
verify it. That proves the stored data is valid double entry.

**It never looks at what IntelliBooks displays.** The Trial Balance figure is worked out in the
browser and is gone when the page closes, so the pipeline cannot see it. The two products pass only
the books file one way and the result file the other, and neither carries a displayed total.

This matters because IntelliBooks' own reading of a transaction's lines feeds both the Trial Balance
and the SA103F export. If that reading ever differs from the way the generator posts the same lines,
a wrong figure reaches a tax return and nothing says so. **That is not hypothetical.** Until
2026-12-26 IntelliBooks left transfers out of its category totals while the generator posted them.
It stood for months and was found by Paul looking at the Trial Balance and asking why there was no
transfer line on it. Amendments 667 and 669 of `2026-07-25_CONSOLE_DESIGN.md` carry that history.

**Paul's decision of 2026-12-26: the check compares the two.** He weighed it against the cost below
and chose to have it.

## The two halves

**Not yours: IntelliBooks writes its own totals into the books file when it saves.** The consultant
session builds that half under Paul's standing instruction on
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`.
The shape it will write is in the next section, so your half can be built against it.

**Yours: the comparison, and what the result says.**

## Part 1. The shape IntelliBooks will write

A top-level key in the books file, written on every save beside `savedAt`, holding the figures the
Trial Balance shows for that client at that moment:

    "displayedTotals": {
      "savedAt": "2026-12-26T10:22:38.211Z",
      "accounts": {"<account id>": "548.53", ...},
      "categories": {"<four digit code>": "0.00", ..., "": "-623.53"}
    }

- One entry per bank account the client holds, keyed by the account's own id
- One entry per category code that carries a figure, plus `""` for the remainder of transactions
  carrying no category, which IntelliBooks labels Awaiting a category
- Amounts as strings, two decimals, **debit positive and credit negative**
- Its own `savedAt`, copied from the file's, so your half can say whether the two were written
  together

**Say in your report if that shape is wrong for your half**, and the consultant session will change
it. It is written from one side only and has not been built yet.

## Part 2. The comparison

Per client, where `displayedTotals` is present:

- Sum the ledger's postings for every account, from Beancount's own loaded entries rather than by
  parsing the file text. `worker\ledger_check.py` already loads the file and discards the entries
- Match each sum to the figure IntelliBooks wrote. The generator builds an account name from a
  code and a name, so the two sides have to be matched on the code rather than on the name
- Report every account where they differ, naming the account, IntelliBooks' figure and the ledger's

**The consultant session's reading, for you to check rather than repeat:** running the generator
over Shaun Brzyski's books on 2026-12-26 gave a ledger whose postings summed to +548.53 on the
Mettle account and -623.53 on 9995, against a Trial Balance showing 548.53 debit and 623.53 credit.
So a positive sum in the ledger is a debit, and the sign convention above matches. Verify it.

**Where `displayedTotals` is absent, compare nothing and say so.** Four of the five clients will have
no such block until they are next opened and saved, and a books file written by hand may have none.

## Part 3. What the result says, and this is the part Paul decided

A difference has two causes and the wording must tell them apart.

1. **The books file was edited outside IntelliBooks.** Then the stored totals are from before that
   edit, the ledger is right, and nothing is wrong with the books. This happens on this project:
   every client's Books folder carries backups from hand migrations, and the consultant session did
   two on Shaun in three days. **A hand edit leaves `savedAt` untouched, so no timestamp tells this
   case apart from the next one.**
2. **IntelliBooks is reading a line differently from the generator.** That is the fault this exists
   to catch.

**Paul's decision: the wording names the first case and says how to clear it.** Opening the client
in IntelliBooks and saving writes fresh totals. The message has to carry that, so a difference after
a migration reads as an instruction rather than an alarm.

Judge for yourself whether a difference should make the outcome `refused` or a fourth outcome
beside `passed`, `refused` and `skipped`, and say in your report which you chose and why. The
consultant session has no view worth repeating here, and the Dashboard half is written from your
report.

## Part 4. Tests

Red before green, with the failing output quoted, and a mutation per behaviour anchored once and
printing its own diff. The behaviours worth a mutation each: a client whose figures agree; a client
where one account differs; a client with no `displayedTotals` at all; a difference of one penny,
because the comparison must not be a float equality.

Run the whole suite and say what it returned.

## Part 5. Commit

`git add` for every new file, and run the whole suite again after any commit that adds one, because
two source guards sweep the git-tracked set rather than the working tree. Say what each run
returned.

---

## What is not yours

`IntelliBooks-Desktop-v3.html`, which writes the totals and shows the Dashboard line. The chart of
accounts and the publish scripts in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\`.

## One thing to weigh and report on rather than accept

On this project's own history this check would have produced two false differences in its first
week, from the consultant session's two hand migrations, and caught one real fault in several
months. The ledger check's own header records that a log nobody reads is how a check stops being a
check, and a difference that is usually explained by a migration goes the same way.

Paul has decided to have it. **If, having read the code, you think the shape above makes that worse
rather than better, say so in your report before you build it.**
