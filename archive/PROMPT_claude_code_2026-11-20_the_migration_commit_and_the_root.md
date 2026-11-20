# Brief: commit the stage D migration, then clear the repository root

Written 2026-11-20 at 12:21 GMT by the Cowork consultant session, from Paul's decisions this
morning. Clock read in the reply that states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-11-20_REPORT_claude_code_the_root.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired. If it is small and obviously right, say so and offer it in the same report.

**Figures.** This brief hands you no counts. Enumerate each set yourself and print the enumeration
whole, not a summary of it.

**Nothing is pushed in this brief.** Paul has not asked for a push.

---

## Part 1. Commit the stage D migration

Paul's decision, 2026-11-20. Your own recommendation in
`2026-11-19_REPORT_claude_code_the_three_flags.md` section 7 item 4.

- `migrate_2026_11_19_books_to_lines.py`
- `tests\test_books_lines_migration.py`
- `2026-11-19_REPORT_claude_code_books_migration.md`
- the allowed-set line in `tests\test_statement_client_copy.py`, if it is not already committed

`git add` each new file. Run the suite after the commit, because the change adds files and two
source guards sweep the git-tracked set. Say what both runs returned.

The index already holds a staged rename that is not yours,
`2026-11-14_HANDOVER_consultant_session.md -> archive/...`. Commit by explicit path again so it stays
out, and say in the report that it is still staged.

## Part 2. Commit the consultant session's document changes

The consultant session wrote `2026-11-14_LIST_outstanding_items.md` last night and this morning, and
those changes are uncommitted. Enumerate what is uncommitted and untracked in the working tree with
`git --no-optional-locks status`, print it whole, and commit the document changes that belong to the
list and to this project's own records.

**Do not commit** anything matching `*.bak` or `*.bak-*`: `.gitignore` ignores both.

## Part 3. Move the spent files out of the root

`CLAUDE.md`, "Spent files leave the root". These are spent: executed and reported, or superseded.

Tracked, so `git mv`:

- `2026-11-17_HANDOVER_consultant_session.md`
- `2026-11-18_HANDOVER_consultant_session.md`

Untracked, so a plain move:

- `PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md`
- `PROMPT_claude_code_2026-11-19_beancount_generator.md`
- `PROMPT_claude_code_2026-11-19_the_three_flags_and_the_commit.md`
- `2026-11-19_REPORT_claude_code_beancount_generator.md`
- `2026-11-19_REPORT_claude_code_the_three_flags.md`

**Check each one's tracked state before moving it rather than trusting this list**, and say in the
report where the two lists differed from what you found.

`2026-11-19_REPORT_claude_code_books_migration.md` is committed in part 1 first and moved after, so
its history follows it.

**`2026-11-19_HANDOVER_consultant_session.md` stays.** Its successor does not exist yet.
**`PROMPT_intellibooks_desktop_changes.md` stays.** It is the standing brief.

## Part 4. Delete `generate_beancount.py.pristine`

14,224 bytes in the repository root, the mutation harness's restore copy, left behind by yesterday's
run. Check it is not tracked, then delete it. **Flag rather than fix** anything that suggests the
harness is meant to leave it.

## Part 5. The `.bak-*` files in the root

Paul: the root is littered. `.gitignore` lines for `*.bak` and `*.bak-*` say why they can go, in
terms: "git holds the real before-state once the edit is committed".

So the test for each one is whether git holds the before-state of the file it belongs to.

1. **Enumerate first, and print it whole**: every file in the repository root matching `*.bak` or
   `*.bak-*`, with its size, its date, and the name of the live file it belongs to.
2. For each live file named, say whether it is tracked and whether it has uncommitted changes.
3. **Delete only those whose live file is tracked and has no uncommitted changes.** Git holds those
   before-states.
4. **Keep** any whose live file is untracked, or has uncommitted changes, or does not exist, and name
   each one you kept and why.
5. Report the count deleted, the count kept and the bytes freed, from the enumeration rather than
   from an estimate.

**Do nothing outside `C:\LastingImpact\receipt_capture`.** The consultant session's own backups from
last night are under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\` and are not yours.

**Subfolders are out of scope.** The root only.

---

## What is not in this brief and is not yours

- One published list of VAT treatments, generated from `COA_MASTER_v2.xlsx`. With the consultant
  session, item 62.
- VAT posting to a control account. Paul's requirement, item 66, parked with its condition.
- `IntelliBooks-Desktop-v3.html` and the books files. The consultant session's.
