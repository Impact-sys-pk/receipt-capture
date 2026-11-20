# Brief: the pipeline reads the published treatment list

Written 2026-11-20 at 14:06 GMT by the Cowork consultant session. Clock read in the reply that
states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-11-20_REPORT_claude_code_the_treatments.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired.

**Figures.** Enumerate each set yourself and print the enumeration whole.

**Nothing is pushed in this brief.**

---

## What happened, so the change is read in context

**The consultant session took `vat_rates.csv` out of both bundles at 13:29 without checking what
read them.** It enumerated the readers in `IntelliBooks-Desktop-v3.html` and treated that as the
set. `worker\vat_rates.py` reads the same bundle and was missed, so from 13:29 the running pipeline
had no rate table. **You found it. The file is back in both bundles now**, which is a stop-gap and
leaves each bundle holding two lists where one is a subset of the other.

The published list is `vat_treatments.csv`, amendment 619. One row per permitted `vat_default`
value, plus the dated specials. A rate and no dates is the rate in force; a rate and both dates is a
temporary relief; **a blank rate is a treatment that carries no rate at all**, which is Exempt,
Outside scope and Not set.

## Part 1. `worker\vat_rates.py` reads `vat_treatments.csv`

- Read `vat_treatments.csv` from `config.CHARTS_DIR` in place of `vat_rates.csv`.
- **A blank rate is a row that is kept, carrying no rate.** It is not a parse failure and must not
  be logged as one. A rate that is present and will not parse keeps the ERROR it has today.
- `impliable_rates()` is unchanged in meaning: the undated rows that carry a rate above nought.
  Paul's decision of 2026-09-05 stands, and a treatment carrying no rate can imply nothing.
- The module docstring and the constant name say what the file now is. Strike the superseded
  wording in place rather than deleting it, which is this project's convention.
- Tests, red before green, and a mutation for each behaviour: the file is read, a blank rate is
  kept and implies nothing, a bad rate is still skipped and logged, and an unreadable file still
  returns empty with its ERROR.
- **Say in the report what `impliable_rates()` returns from the live published file**, enumerated.

**Do not add a fallback to `vat_rates.csv`.** A fallback is the second copy this change removes.

## Part 2. What the outage cost, read-only

You offered this and Paul has said yes.

- Read `C:\Intellibills\logs\run.log` for the ERROR from `load_rates()` and say when it first
  appeared and how many times.
- Query `receipts.db` read-only for receipts routed to Review with `gross_not_established` since
  13:29 today, and name each one.
- **Enumerate rather than estimate, and print what you ran.** Write nothing.

## Part 3. The 8 remaining backups

Paul has said yes. Delete the 8 in-between states of
`2026-08-20_LIST_outstanding_items_and_decisions.md` whose content git does not hold, on the same
test as the 78. Report the count and the bytes freed.

## Part 4. Commit

`git add` for every new file, and run the suite again after any commit that adds one. Say what each
run returned.

**The suite should come back green on part 1**, because the two VAT tests that skipped did so for
want of the rate table.

---

## What happens after this, and it is the consultant session's, not yours

`publish_master.py` goes back to not copying `vat_rates.csv` into a bundle, and the two stop-gap
copies are deleted, once your change is committed. **Say in your report when the pipeline is safe
for that**, so the order is yours to confirm rather than mine to assume.
