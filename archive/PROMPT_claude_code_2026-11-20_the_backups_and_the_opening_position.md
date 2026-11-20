# Brief: finish the root, and accept an opening position with no bank line

Written 2026-11-20 at 13:18 GMT by the Cowork consultant session, from Paul's decisions this
afternoon. Clock read in the reply that states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-11-20_REPORT_claude_code_the_backups.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired. If it is small and obviously right, say so and offer it in the same report.

**Figures.** Enumerate each set yourself and print the enumeration whole.

**Nothing is pushed in this brief.**

---

## Part 1. An opening position with no bank line is accepted

**Paul's decision, 2026-11-20, as the accounting authority.** An opening position does not have to
touch a bank account. His example: an accrued expense at the opening date is a debit to the expense
and a credit to accruals, and no bank line exists.

`generate_beancount.py` refuses any transaction that carries no money line. For a transaction
carrying `openingBalance` that refusal is wrong.

- Accept a transaction carrying `openingBalance` and no money line, provided its lines still sum to
  nil. Every other transaction keeps the rule as it is, because a bank line is what an imported or
  posted transaction is made of.
- Tests, red before green, and a mutation showing which tests catch it. One case is an opening
  position of category lines only that balances; another is one that does not balance and is still
  refused.

**Context, and it is already fixed on the consultant session's side, so it is not yours**: clearing
an opening balance used to leave an "Opening balances" transaction carrying one nil line, which the
generator refused as not in the lines shape. `obWrite()` in `IntelliBooks-Desktop-v3.html` now
writes nothing when every line is nil. The live books hold no such transaction today.

## Part 2. Delete the 78 backups git does not hold

**Paul's decision, 2026-11-20.** Your report of this morning lists them whole, in section 5.

- Delete the 78 `.bak-*` files in the repository root whose content git does not hold.
- Re-run your own content check first rather than working from this morning's list, because the
  repository has been committed to since, and say in the report where the two lists differ.
- Report the count deleted and the bytes freed, from the enumeration.

**Do nothing outside `C:\LastingImpact\receipt_capture`, and nothing in its subfolders except as
part 4 asks.**

## Part 3. The spent briefs and this morning's pair leave the root

Your offers 1 and 2, both agreed.

- `git mv` the 25 spent briefs of 2026-11-14 to 2026-11-17 into `archive\`. Each has a report of
  the same date, which is what makes it spent. **Check each one's tracked state before moving it**
  rather than trusting the count, and say where what you found differed.
- Move `PROMPT_claude_code_2026-11-20_the_migration_commit_and_the_root.md` and
  `2026-11-20_REPORT_claude_code_the_root.md` into `archive\`, and this brief and its own report
  when you have finished with them.

## Part 4. The 15 backups whose live files are in `archive\`

Your offer 3, agreed. Run the same content check against the `archive\` paths. Delete the ones git
holds, keep and name the rest.

## Part 5. Commit

One commit, or one per part if that reads better in the log. `git add` for every new file, and run
the suite again after any commit that adds one. Say what each run returned.

---

## What is not in this brief and is not yours

- `check_auto_retry.py`. The consultant session's, and it stays in the root for now.
- One published list of VAT treatments, item 62. With the consultant session.
- VAT posting to a control account, item 66. Paul's requirement, parked with its condition.
- `IntelliBooks-Desktop-v3.html` and the books files.
