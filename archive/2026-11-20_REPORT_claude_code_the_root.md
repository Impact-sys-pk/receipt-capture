# Report: the migration commit, the consultant's records, and the root

Written 2026-11-20 at 12:33 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-20_the_migration_commit_and_the_root.md`. Clock read with `date` in this
reply's work. The shell prints `GMTST`, which is Europe/London.

- Nothing is pushed. The branch is 6 commits ahead of `origin/feat/console-phase0`.
- Nothing is marked in `2026-07-25_BUILD_STATUS.md`.
- Nothing outside `C:\LastingImpact\receipt_capture` was touched.

## Summary

| Part | Result |
|---|---|
| 1 | Committed as `a9f3b70`. The suite is green before and after. |
| 2 | 62 document files committed as `04f47ee`. |
| 3 | 7 files moved into `archive\`, committed as `71c3262`. |
| 4 | `generate_beancount.py.pristine` does not exist, so nothing was deleted. |
| 5 | 109 `.bak-*` files deleted (89,786,108 bytes). 94 kept, 78 of them in a way the brief did not foresee. |

**The other session's staged rename is still staged and is in none of my commits.**
`2026-11-14_HANDOVER_consultant_session.md -> archive/2026-11-14_HANDOVER_consultant_session.md`.
Every commit here was made by explicit path.

## Part 1. The stage D migration, `a9f3b70`

Committed:

- `migrate_2026_11_19_books_to_lines.py`;
- `tests\test_books_lines_migration.py`;
- the allowed-set line in `tests\test_statement_client_copy.py`, which was not yet committed;
- `archive\2026-11-19_REPORT_claude_code_books_migration.md`.

**The report was already in `archive\` when I started, untracked.** Somebody moved it there between
21:12 last night and 12:24 today. So it is committed straight into `archive\`. The brief's order of
commit then move would have produced the same end state, but a plain move of an untracked file has
no history to keep.

Suite runs:

- **Before the commit:** `2033 passed, 2 skipped, 1669 subtests passed in 162.48s`.
- **After the commit:** `2033 passed, 2 skipped, 1670 subtests passed in 149.05s`. One more subtest,
  because the source guards that sweep the git-tracked set now include the migration script.

## Part 2. The consultant session's documents, `04f47ee`

`git --no-optional-locks status` at 12:24, printed whole:

```
On branch feat/console-phase0
Your branch is ahead of 'origin/feat/console-phase0' by 3 commits.

Changes to be committed:
	renamed:    2026-11-14_HANDOVER_consultant_session.md -> archive/2026-11-14_HANDOVER_consultant_session.md

Changes not staged for commit:
	modified:   2026-07-25_BUILD_STATUS.md
	modified:   2026-07-25_CONSOLE_DESIGN.md
	modified:   2026-08-20_LIST_settings_firm_and_client.md
	modified:   2026-09-01_DESIGN_cloud_multi_firm.md
	modified:   2026-09-05_DESIGN_receipt_accounts.md
	deleted:    2026-11-19_REPORT_claude_code_the_three_flags.md
	modified:   CATEGORISATION.md
	modified:   CLAUDE.md
	modified:   EMAIL_PROCESSING_MICROSTEPS.md
	modified:   RECEIPT_CAPTURE_GUIDE.md
	modified:   tests/test_statement_client_copy.py

Untracked files:
	2026-11-14_HANDOVER_consultant_session_2.md
	2026-11-14_HANDOVER_consultant_session_3.md
	2026-11-14_LIST_outstanding_items.md
	2026-11-14_REPORT_claude_code_duplicate_record_and_dead_function.md
	2026-11-14_REPORT_claude_code_duplicates_and_two_flags.md
	2026-11-14_REPORT_claude_code_five_small_flags.md
	2026-11-14_REPORT_claude_code_mapping_edit_and_delete.md
	2026-11-14_REPORT_claude_code_rule_audit.md
	2026-11-14_REPORT_claude_code_the_ok_wording.md
	2026-11-14_REPORT_claude_code_three_flags.md
	2026-11-14_REPORT_claude_code_three_one_line_fixes.md
	2026-11-15_NOTE_vat_reading_what_was_learned.md
	2026-11-15_REPORT_claude_code_f3.md
	2026-11-15_REPORT_claude_code_f3_flags.md
	2026-11-15_REPORT_claude_code_mixed_rates_and_two_comments.md
	2026-11-15_REPORT_claude_code_raised_extraction.md
	2026-11-15_REPORT_claude_code_two_tests_and_the_image.md
	2026-11-15_REPORT_claude_code_vat_summary_and_two_small_things.md
	2026-11-16_NOTE_one_word_for_sector.md
	2026-11-16_REPORT_claude_code_capital_items.md
	2026-11-16_REPORT_claude_code_chart_count.md
	2026-11-16_REPORT_claude_code_harness_counts.md
	2026-11-16_REPORT_claude_code_line_items.md
	2026-11-16_REPORT_claude_code_the_remade_commit.md
	2026-11-16_REPORT_claude_code_three_comment_fixes.md
	2026-11-16_REPORT_claude_code_two_flags.md
	2026-11-17_HANDOVER_consultant_session.md
	2026-11-17_REPORT_claude_code_capital_probe.md
	2026-11-17_REPORT_claude_code_f1_and_sector_rename.md
	2026-11-18_HANDOVER_consultant_session.md
	2026-11-19_HANDOVER_consultant_session.md
	2026-11-19_NOTE_ledger_decisions.md
	PROMPT_claude_code_2026-11-14_declined_receipt_no_retry.md
	PROMPT_claude_code_2026-11-14_duplicate_record_and_dead_function.md
	PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md
	PROMPT_claude_code_2026-11-14_five_small_flags.md
	PROMPT_claude_code_2026-11-14_rule_audit_and_two_flags.md
	PROMPT_claude_code_2026-11-14_the_ok_wording_and_two_small_things.md
	PROMPT_claude_code_2026-11-14_three_flags.md
	PROMPT_claude_code_2026-11-14_three_one_line_fixes.md
	PROMPT_claude_code_2026-11-14_vat_summary.md
	PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md
	PROMPT_claude_code_2026-11-15_the_four_f3_flags.md
	PROMPT_claude_code_2026-11-15_the_mixed_rate_set_and_two_comments.md
	PROMPT_claude_code_2026-11-15_two_tests_and_the_320px_image.md
	PROMPT_claude_code_2026-11-16_capital_items.md
	PROMPT_claude_code_2026-11-16_line_items_at_every_save.md
	PROMPT_claude_code_2026-11-16_remake_the_commit_and_push.md
	PROMPT_claude_code_2026-11-16_the_chart_count_is_mine.md
	PROMPT_claude_code_2026-11-16_the_harness_counts_wrong.md
	PROMPT_claude_code_2026-11-16_the_two_flags_and_the_hash.md
	PROMPT_claude_code_2026-11-16_three_comment_fixes.md
	PROMPT_claude_code_2026-11-17_push_f1_test_and_sector_rename.md
	PROMPT_claude_code_2026-11-17_push_probe_and_a_comment.md
	PROMPT_claude_code_2026-11-17_sector_rename.md
	PROMPT_claude_code_2026-11-20_the_migration_commit_and_the_root.md
	archive/2026-11-19_REPORT_claude_code_books_migration.md
	archive/2026-11-19_REPORT_claude_code_the_three_flags.md
	archive/PROMPT_claude_code_2026-11-19_beancount_generator.md
	archive/PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md
	archive/PROMPT_claude_code_2026-11-19_the_three_flags_and_the_commit.md
	check_auto_retry.py
	migrate_2026_11_19_books_to_lines.py
	tests/test_books_lines_migration.py
```

**Committed: 62 files.** These are every modified or untracked `.md` in the root except:

- this brief, which is still live while I execute it;
- the two handovers moved in part 3;
- the three-flags report, also handled in part 3.

That gives the 9 modified documents (`BUILD_STATUS`, `CONSOLE_DESIGN`, `LIST_settings_firm_and_client`,
`DESIGN_cloud_multi_firm`, `DESIGN_receipt_accounts`, `CATEGORISATION`, `CLAUDE.md`,
`EMAIL_PROCESSING_MICROSTEPS`, `RECEIPT_CAPTURE_GUIDE`), plus 53 untracked records:

- the outstanding items list;
- the handovers of 2026-11-14 (`_2`, `_3`) and 2026-11-19;
- 3 notes;
- 22 reports;
- 25 briefs of 2026-11-14 to 2026-11-17.

The briefs went in because this repository has always committed briefs, reports and handovers.
`git ls-files archive/` lists more than 250 of them. No `*.bak` file can be among the 62: the list
was filtered to names ending `.md`.

`git add` warned about CRLF line endings on four files: `CLAUDE.md`, `RECEIPT_CAPTURE_GUIDE.md` and
two of the 2026-11-15 reports. Git stores them with LF, as it does for every other file. Nothing to do.

**Left out: `check_auto_retry.py`.** It is a read-only script the consultant session wrote on
2026-11-14 for flag H4, not a document. See flag 2.

## Part 3. Spent files out of the root, `71c3262`

**Where the brief's two lists differed from what I found:**

| File | Brief said | Found |
|---|---|---|
| `2026-11-17_HANDOVER_consultant_session.md` | tracked, `git mv` | **untracked**. Plain move, then `git add` in `archive\` |
| `2026-11-18_HANDOVER_consultant_session.md` | tracked, `git mv` | **untracked**. Plain move, then `git add` in `archive\` |
| `2026-11-19_REPORT_claude_code_beancount_generator.md` | untracked, plain move | **tracked** since `70ff789` last night. `git mv` |
| `2026-11-19_REPORT_claude_code_the_three_flags.md` | untracked, plain move | **tracked** since `70ff789`, and **already plain-moved** to `archive\` by somebody. `cmp` against `HEAD` was identical, so I recorded it as a rename (`git rm --cached` plus `git add`). Git shows R100 |
| the three `PROMPT_claude_code_2026-11-19_*` briefs | untracked, plain move | untracked, and **already in `archive\`**. Added there |
| `2026-11-19_REPORT_claude_code_books_migration.md` | commit, then move | already in `archive\`. Committed there in part 1 |

**Who moved six of these files into `archive\` overnight is not recorded anywhere I can read.** It
was not this session. Each file's modification time is the time it was written, so the moves kept
the timestamps.

Both tracked reports are recorded as R100 renames, so their history follows them. As the brief says,
`2026-11-19_HANDOVER_consultant_session.md` and `PROMPT_intellibooks_desktop_changes.md` stay in the
root.

## Part 4. `generate_beancount.py.pristine`

**It does not exist.** I searched the root and the whole repository and found no `*.pristine` file.
Nothing was deleted.

**The harness is not meant to leave it, and nothing suggests it did.** `tests\mutation_harness.py`
creates `<target>.pristine` before each mutation, and its `finally` block restores the target from it
and then calls `backup.unlink()`.

**14,224 bytes is exactly the size of `generate_beancount.py` today**, after last night's change.
So the file the brief describes is consistent with one seen during last night's mutation run, from
about 20:47 to 21:05. The copy exists by design while a mutation runs. All eight runs reported
"restored, byte for byte". I cannot prove when it was seen, so this explanation is inference.

## Part 5. The `.bak-*` files in the root

**What I did differs from the brief's rule, and here is why.** The brief states the test as "whether
git holds the before-state of the file it belongs to". Its rule is to delete when the live file is
tracked and clean. The rule is a stand-in for the test, and for 78 files the two disagree.

A file edited several times between commits leaves a backup of each in-between state. Git never
holds those, however clean the file is now. So for each candidate I compared its exact content with
every version of its live file in git, across all refs, through git's own filters
(`git hash-object --path=<live>`).

- **Control 1:** the live `CLAUDE.md` hashes to `HEAD:CLAUDE.md`'s blob, `4871525`, so the method
  sees through line endings.
- **Control 2:** `CLAUDE.md.bak-before-sector-sweep` differs from the last committed `CLAUDE.md`
  before today, with line endings stripped, so "not held" is a real difference.

**I deleted only what git holds byte for byte, and kept the 78 it does not.** A deletion cannot be
undone, and keeping a file can be reversed with one command.

**Counts, from the enumeration:**

| | Files | Bytes |
|---|---|---|
| Found in the root (`*.bak` matched none; all are `*.bak-*`) | 203 | 154,698,708 |
| Live file tracked and clean, the brief's rule | 187 | 152,551,940 |
| **Deleted: content held by git** | **109** | **89,786,108** |
| Kept: live file tracked and clean, content **not** held by git | 78 | 62,765,832 |
| Kept: live file does not exist | 15 | 2,051,702 |
| Kept: live file untracked | 1 | 95,066 |
| **Left in the root, counted on disk afterwards** | **94** | **64,912,600** |

203 − 109 = 94, and 154,698,708 − 89,786,108 = 64,912,600. The delete run reported "deleted 109,
failed 0".

**The 16 kept because of the live file:**

- 14 × `2026-08-20_LIST_outstanding_items_and_decisions.md.bak-*`. The live file is not in the root.
- 1 × `2026-09-19_HANDOVER_consultant_session.md.bak-before-527`. The live file is not in the root.
- 1 × `AGENTS.md.bak-before-sector-sweep`. `AGENTS.md` is untracked and gitignored.

**The 78 not held by git, listed whole:**

- `2026-07-25_BUILD_STATUS.md` (10): `-before-10am-10bl-built`, `-10ba`, `-10bs`, `-464`, `-471`,
  `-501-cancel-10w`, `-535`, `-570`, `-598`, `-sector-sweep`.
- `2026-07-25_CONSOLE_DESIGN.md` (42): `-before-357`, `-362`, `-366`, `-367`, `-369`, `-457`, `-459`,
  `-460`, `-461`, `-462`, `-464`, `-465-correction`, `-478b`, `-486`, `-490-491`, `-492`, `-493`,
  `-494`, `-495`, `-496`, `-497`, `-498`, `-525`, `-535`, `-565`, `-569`, `-570`, `-572`, `-573`,
  `-574`, `-575`, `-amendment-298`, `-amendment-312`, `-amendment-313`, `-amendment-314`,
  `-amendment-315`, `-amendment-353`, `-amendment-354`, `-amendment-355`, `-amendment-356`,
  `-rows-473-475`, `-section16-heads`.
- `2026-08-20_LIST_settings_firm_and_client.md` (6): `-before-10q-C21-C22`, `-356`, `-357`,
  `-F16-F17-move`, `-F19`, `-receipt-publishing-rename`.
- `2026-09-05_DESIGN_receipt_accounts.md` (1): `-before-sector-sweep`.
- `2026-11-14_HANDOVER_consultant_session_2.md` (2): `-before-571-correction`, `-before-items-37-39`.
- `2026-11-14_LIST_outstanding_items.md` (6): `.bak-2026-11-17`, `-before-2026-11-16-restructure`,
  `-before-closing-the-fourteen`, `-before-f7-f8-close`, `-before-group-6`, `-before-item-61-close`.
- `CATEGORISATION.md` (3): `-before-f12b`, `-before-f12c`, `-before-sector-sweep`.
- `CLAUDE.md` (4): `-before-agents-note`, `-before-events-note`, `-before-reupload-note`,
  `-before-sector-sweep`.
- `PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md` (1): `-before-k1`.
- `PROMPT_claude_code_2026-11-14_three_one_line_fixes.md` (1): `-before-guard`.
- `PROMPT_claude_code_2026-11-14_vat_summary.md` (1): `-before-41-42`.
- `RECEIPT_CAPTURE_GUIDE.md` (1): `-before-sector-sweep`.

**Your decision:** if the in-between states are not wanted, the 78 can go too, freeing another
62,765,832 bytes. If they are wanted, the obvious alternative is to move them into a folder outside
the repository. I have done neither.

The enumeration printed whole, as the brief asks, is the appendix below. It is the table of all 203
files taken before any deletion, then the held/not-held check of the 187 candidates.

## Flags

1. **This brief is now spent and is still in the root, untracked**:
   `PROMPT_claude_code_2026-11-20_the_migration_commit_and_the_root.md`. Moving it into `archive\`
   with this report is one command and one commit. I can do it on your yes.
2. **`check_auto_retry.py` is untracked in the root.** It is the consultant session's read-only
   script for flag H4, 2026-11-14. Commit it if it is kept, or move it out if it is spent. That is
   the consultant session's call.
3. **The 25 briefs of 2026-11-14 to 2026-11-17 committed in part 2 are spent**: each one has a
   report of the same date. They are now tracked in the root, so `git mv` into `archive\` keeps
   their history. I can do it on your yes, and it is one commit.
4. **15 `.bak-*` files belong to live files that now sit in `archive\`**: 14 for
   `2026-08-20_LIST_outstanding_items_and_decisions.md` and 1 for
   `2026-09-19_HANDOVER_consultant_session.md`. I checked with `git ls-files` that both are tracked
   in `archive\`. The brief's rule keeps them, because the live file is not in the root. The same
   content check could be run against the `archive\` paths in one command. I can do that on your yes.

## My mistakes

None that I have found in this brief's work. One correction to my own reasoning: I nearly applied the
brief's rule as written, and deleted 187. Checking the content first is what found the 78.

## Confidence

**High that git holds the content of every file I deleted.** Each one's hash was found among the
committed versions of its live file, and the method passed both controls.

**High that the four commits contain exactly what is listed.** Each was made by explicit path, and
the staged rename was checked afterwards.

**Medium on part 4's explanation**, because it is inferred from a size match.

---

## Appendix A. The 203 `.bak-*` files before any deletion, with the brief's rule applied

```
bak file                                                                                         bytes  date              live file                                            exists tracked dirty  verdict
.gitignore.bak-before-agents-md                                                                    936  2026-11-14 11:28  .gitignore                                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ai-10an                                                 325550  2026-09-18 15:03  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10aj-built                                                303249  2026-09-16 18:25  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10aj-producer                                             296274  2026-09-16 13:45  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10al-built                                                357808  2026-09-19 15:54  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10am-10bl-built                                           371470  2026-09-20 11:45  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ao1                                                     348723  2026-09-19 09:53  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ao2                                                     365991  2026-09-19 16:33  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10at-built                                                298668  2026-09-16 15:00  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10aw-built                                                319253  2026-09-17 17:28  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ba                                                      292174  2026-09-16 11:46  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ba-built                                                295181  2026-09-16 11:50  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10ba15-built                                              312314  2026-09-17 10:33  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10bb                                                      305086  2026-09-16 18:28  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10bk-built                                                354033  2026-09-19 14:56  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10bl                                                      368696  2026-09-20 10:24  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10bs                                                      412550  2026-11-13 15:32  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10bu-f2                                                   429494  2026-11-14 19:56  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10v-built                                                 322811  2026-09-18 13:08  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-10x-built                                                 362543  2026-09-19 16:24  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-459                                                       284504  2026-09-14 11:35  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-463                                                       285147  2026-09-14 12:09  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-464                                                       285435  2026-09-14 12:13  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-469                                                       286516  2026-09-14 13:25  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-470                                                       287901  2026-09-14 13:27  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-471                                                       289054  2026-09-14 15:08  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-472                                                       289677  2026-09-14 15:13  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-501-cancel-10w                                            296738  2026-09-16 13:57  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-520                                                       356520  2026-09-19 15:02  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-527                                                       377917  2026-09-20 11:51  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-528                                                       378674  2026-09-20 16:16  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-530                                                       375721  2026-09-20 16:36  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-531                                                       376173  2026-09-22 11:55  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-532                                                       376372  2026-09-22 12:04  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-533                                                       376916  2026-09-22 12:06  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-534                                                       377135  2026-09-22 12:12  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-535                                                       377433  2026-09-22 13:55  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-537                                                       379520  2026-09-22 14:08  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-565                                                       427019  2026-11-14 11:37  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-567                                                       427648  2026-11-14 12:19  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-568                                                       428127  2026-11-14 12:25  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-570                                                       428823  2026-11-14 13:53  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-598                                                       430306  2026-11-16 12:43  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-change-A-built                                            300443  2026-09-16 15:26  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-change-B-built                                            307570  2026-09-17 09:42  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-s20-corrections                                           291149  2026-09-16 11:39  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_BUILD_STATUS.md.bak-before-sector-sweep                                              433653  2026-11-17 11:25  2026-07-25_BUILD_STATUS.md                           True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-10ao1                                                  1381232  2026-09-19 09:53  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-357                                                    1386490  2026-09-12 17:06  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-359                                                    1394627  2026-09-12 17:47  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-360                                                    1399885  2026-09-12 17:53  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-361                                                    1405262  2026-09-12 18:01  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-362                                                    1407729  2026-09-12 20:16  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-365                                                    1412862  2026-09-12 20:34  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-366                                                    1415736  2026-09-12 20:36  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-367                                                    1417534  2026-09-12 22:16  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-368                                                    1419837  2026-09-13 09:41  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-369                                                    1422041  2026-09-13 10:01  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-457                                                    1555555  2026-09-14 09:12  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-458                                                    1276429  2026-09-14 11:21  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-459                                                    1279353  2026-09-14 11:36  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-460                                                    1282355  2026-09-14 11:49  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-461                                                    1285799  2026-09-14 11:56  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-462                                                    1288916  2026-09-14 12:00  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-463                                                    1291218  2026-09-14 12:09  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-464                                                    1294489  2026-09-14 12:13  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-465                                                    1296718  2026-09-14 12:20  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-465-correction                                         1299680  2026-09-14 12:23  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-466                                                    1300405  2026-09-14 12:32  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-473                                                    1319618  2026-09-15 10:31  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-476                                                    1323655  2026-09-15 10:35  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-477                                                    1326362  2026-09-15 10:39  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-478                                                    1329627  2026-09-15 10:46  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-478b                                                   1334691  2026-09-15 10:53  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-479                                                    1332947  2026-09-15 10:51  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-480                                                    1335014  2026-09-15 11:12  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-481                                                    1337829  2026-09-15 11:14  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-482                                                    1339193  2026-09-15 11:21  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-483                                                    1341662  2026-09-15 16:42  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-484                                                    1355643  2026-09-15 17:38  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-486                                                    1360986  2026-09-15 18:34  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-490                                                    1372748  2026-09-16 10:16  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-490-491                                                1375000  2026-09-16 10:38  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-492                                                    1379949  2026-09-16 10:43  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-493                                                    1382335  2026-09-16 10:45  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-494                                                    1384729  2026-09-16 10:53  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-495                                                    1387432  2026-09-16 11:03  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-496                                                    1390846  2026-09-16 11:07  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-497                                                    1393344  2026-09-16 11:16  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-498                                                    1396682  2026-09-16 11:21  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-501                                                    1341959  2026-09-16 13:57  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-502                                                    1343270  2026-09-16 15:39  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-503                                                    1349162  2026-09-16 18:28  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-504                                                    1350460  2026-09-17 09:42  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-505                                                    1351909  2026-09-17 10:33  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-507                                                    1355488  2026-09-17 17:28  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-508                                                    1359284  2026-09-18 13:08  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-509                                                    1361415  2026-09-18 15:03  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-519                                                    1384657  2026-09-19 14:56  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-520                                                    1386536  2026-09-19 15:02  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-521                                                    1388194  2026-09-19 15:54  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-522                                                    1390092  2026-09-19 16:24  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-523                                                    1391840  2026-09-19 16:33  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-524                                                    1393553  2026-09-20 10:24  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-525                                                    1395092  2026-09-20 11:45  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-527                                                    1398802  2026-09-20 11:51  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-528                                                    1400194  2026-09-20 16:16  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-530                                                    1406582  2026-09-20 16:36  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-531                                                    1407707  2026-09-22 11:55  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-532                                                    1408972  2026-09-22 12:04  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-533                                                    1410331  2026-09-22 12:06  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-534                                                    1411691  2026-09-22 12:12  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-535                                                    1413317  2026-09-22 13:55  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-537                                                    1417366  2026-09-22 14:08  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-548                                                    1439928  2026-11-13 15:25  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-563                                                    1507605  2026-11-14 11:23  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-564                                                    1512040  2026-11-14 11:32  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-565                                                    1516827  2026-11-14 11:37  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-566                                                    1521427  2026-11-14 11:54  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-567                                                    1525447  2026-11-14 12:19  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-568                                                    1531026  2026-11-14 12:25  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-569                                                    1537399  2026-11-14 13:03  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-570                                                    1544470  2026-11-14 13:53  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-571                                                    1550818  2026-11-14 14:54  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-572                                                    1557896  2026-11-14 15:17  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-573                                                    1563142  2026-11-14 16:02  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-574                                                    1567715  2026-11-14 18:47  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-575                                                    1575620  2026-11-14 19:52  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-285                                          1123140  2026-09-09 08:52  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-291                                          1151568  2026-09-09 12:00  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-298                                          1180137  2026-09-09 15:19  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-299                                          1184264  2026-09-09 15:34  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-300                                          1189150  2026-09-09 15:51  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-312                                          1231896  2026-09-10 09:06  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-313                                          1236261  2026-09-10 09:59  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-314                                          1241100  2026-09-10 11:39  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-315                                          1247488  2026-09-10 13:31  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-348                                          1361094  2026-09-12 14:35  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-353                                          1375374  2026-09-12 16:02  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-354                                          1378211  2026-09-12 16:29  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-355                                          1381053  2026-09-12 16:42  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-356                                          1384119  2026-09-12 16:54  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-headline-split                                         1558918  2026-09-14 09:46  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-rows-473-475                                           1319980  2026-09-15 10:31  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-07-25_CONSOLE_DESIGN.md.bak-before-section16-heads                                        1389588  2026-09-12 17:25  2026-07-25_CONSOLE_DESIGN.md                         True   True    False  DELETE (tracked and clean)
2026-08-18_BOUNDARY_two_products.md.bak-before-473                                               16183  2026-09-15 10:31  2026-08-18_BOUNDARY_two_products.md                  True   True    False  DELETE (tracked and clean)
2026-08-18_BOUNDARY_two_products.md.bak-before-480                                               17162  2026-09-15 11:12  2026-08-18_BOUNDARY_two_products.md                  True   True    False  DELETE (tracked and clean)
2026-08-18_BOUNDARY_two_products.md.bak-before-481                                               21194  2026-09-15 11:14  2026-08-18_BOUNDARY_two_products.md                  True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-145-close                         151092  2026-09-13 10:01  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-177-178                           138827  2026-09-10 11:16  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item145-reframe                   149557  2026-09-13 09:41  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item168-move                      146473  2026-09-12 20:24  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item35                            143711  2026-09-12 17:53  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item37                            142416  2026-09-12 17:47  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item38-move                       144955  2026-09-12 18:01  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item50                            146281  2026-09-12 20:16  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-item87                            144794  2026-09-12 14:30  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-items-66-161-179                  142772  2026-09-12 14:25  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-sec10-four                        148873  2026-09-12 22:16  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-sec3-moves                        147489  2026-09-12 20:36  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-section11-move                    145629  2026-09-12 14:36  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_outstanding_items_and_decisions.md.bak-before-section9                          147163  2026-09-12 20:29  2026-08-20_LIST_outstanding_items_and_decisions.md   False  False   False  KEEP (live file does not exist)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-10q-C21-C22                               46137  2026-09-12 16:29  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-356                                       49510  2026-09-12 16:54  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-357                                       49694  2026-09-12 17:07  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-F16-F17-move                              44848  2026-09-12 16:15  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-F19                                       48638  2026-09-12 16:42  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-receipt-publishing-rename                 50376  2026-09-12 20:21  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_LIST_settings_firm_and_client.md.bak-before-sector-sweep                              51162  2026-11-17 11:25  2026-08-20_LIST_settings_firm_and_client.md          True   True    False  DELETE (tracked and clean)
2026-08-20_NOTE_demo_version.md.bak-before-root-rename-correction                                 8727  2026-09-12 17:58  2026-08-20_NOTE_demo_version.md                      True   True    False  DELETE (tracked and clean)
2026-09-01_DESIGN_cloud_multi_firm.md.bak-before-sector-sweep                                    10228  2026-11-17 11:25  2026-09-01_DESIGN_cloud_multi_firm.md                True   True    False  DELETE (tracked and clean)
2026-09-05_DESIGN_receipt_accounts.md.bak-before-2026-11-16                                      15869  2026-11-16 18:34  2026-09-05_DESIGN_receipt_accounts.md                True   True    False  DELETE (tracked and clean)
2026-09-05_DESIGN_receipt_accounts.md.bak-before-sector-sweep                                    17335  2026-11-17 11:25  2026-09-05_DESIGN_receipt_accounts.md                True   True    False  DELETE (tracked and clean)
2026-09-08_PLAN_publish_step.md.bak-before-amendment-285                                          9424  2026-09-08 15:46  2026-09-08_PLAN_publish_step.md                      True   True    False  DELETE (tracked and clean)
2026-09-19_HANDOVER_consultant_session.md.bak-before-527                                         11670  2026-09-20 11:51  2026-09-19_HANDOVER_consultant_session.md            False  False   False  KEEP (live file does not exist)
2026-11-14_HANDOVER_consultant_session_2.md.bak-before-571-correction                             9817  2026-11-14 15:10  2026-11-14_HANDOVER_consultant_session_2.md          True   True    False  DELETE (tracked and clean)
2026-11-14_HANDOVER_consultant_session_2.md.bak-before-items-37-39                               11334  2026-11-14 18:39  2026-11-14_HANDOVER_consultant_session_2.md          True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-2026-11-17                                              25163  2026-11-17 10:07  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-before-2026-11-16-restructure                           15583  2026-11-16 12:24  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-before-closing-the-fourteen                             41868  2026-11-19 20:52  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-before-f7-f8-close                                       9619  2026-11-14 19:36  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-before-group-6                                          37817  2026-11-19 19:05  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
2026-11-14_LIST_outstanding_items.md.bak-before-item-61-close                                    35314  2026-11-19 20:57  2026-11-14_LIST_outstanding_items.md                 True   True    False  DELETE (tracked and clean)
AGENTS.md.bak-before-sector-sweep                                                                95066  2026-11-17 11:24  AGENTS.md                                            True   False   False  KEEP (live file untracked)
CATEGORISATION.md.bak-before-f12                                                                 13643  2026-11-14 14:08  CATEGORISATION.md                                    True   True    False  DELETE (tracked and clean)
CATEGORISATION.md.bak-before-f12b                                                                14317  2026-11-14 14:51  CATEGORISATION.md                                    True   True    False  DELETE (tracked and clean)
CATEGORISATION.md.bak-before-f12c                                                                14505  2026-11-14 14:53  CATEGORISATION.md                                    True   True    False  DELETE (tracked and clean)
CATEGORISATION.md.bak-before-sector-sweep                                                        15931  2026-11-17 11:24  CATEGORISATION.md                                    True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-agents-note                                                                 95582  2026-11-14 19:36  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-events-note                                                                 96041  2026-11-14 22:50  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-f12                                                                         95155  2026-11-14 14:06  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-gmtdt-trap                                                                  92833  2026-09-18 08:34  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-reupload-note                                                               97298  2026-11-15 09:00  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-sector-sweep                                                                99083  2026-11-17 11:24  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
CLAUDE.md.bak-before-supervision-rule                                                            92049  2026-09-16 13:51  CLAUDE.md                                            True   True    False  DELETE (tracked and clean)
EMAIL_PROCESSING_MICROSTEPS.md.bak-before-sector-sweep                                           25170  2026-11-17 11:24  EMAIL_PROCESSING_MICROSTEPS.md                       True   True    False  DELETE (tracked and clean)
PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md.bak-before-k1                           8458  2026-11-14 19:45  PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md True   True    False  DELETE (tracked and clean)
PROMPT_claude_code_2026-11-14_three_one_line_fixes.md.bak-before-guard                            5570  2026-11-14 21:26  PROMPT_claude_code_2026-11-14_three_one_line_fixes.md True   True    False  DELETE (tracked and clean)
PROMPT_claude_code_2026-11-14_vat_summary.md.bak-before-41-42                                     4841  2026-11-15 08:32  PROMPT_claude_code_2026-11-14_vat_summary.md         True   True    False  DELETE (tracked and clean)
RECEIPT_CAPTURE_GUIDE.md.bak-before-f12                                                          45169  2026-11-14 14:06  RECEIPT_CAPTURE_GUIDE.md                             True   True    False  DELETE (tracked and clean)
RECEIPT_CAPTURE_GUIDE.md.bak-before-sector-sweep                                                 45161  2026-11-17 11:24  RECEIPT_CAPTURE_GUIDE.md                             True   True    False  DELETE (tracked and clean)
check_build_status.py.bak-before-10bp-false-positive                                              2741  2026-11-14 11:43  check_build_status.py                                True   True    False  DELETE (tracked and clean)
config.py.bak-before-473                                                                         53478  2026-09-15 10:31  config.py                                            True   True    False  DELETE (tracked and clean)

total 203: delete 187 (152551940 bytes), keep 16 (2146768 bytes)
live files:
  .gitignore: exists=True tracked=True uncommitted=False baks=1
  2026-07-25_BUILD_STATUS.md: exists=True tracked=True uncommitted=False baks=46
  2026-07-25_CONSOLE_DESIGN.md: exists=True tracked=True uncommitted=False baks=98
  2026-08-18_BOUNDARY_two_products.md: exists=True tracked=True uncommitted=False baks=3
  2026-08-20_LIST_outstanding_items_and_decisions.md: exists=False tracked=False uncommitted=False baks=14
  2026-08-20_LIST_settings_firm_and_client.md: exists=True tracked=True uncommitted=False baks=7
  2026-08-20_NOTE_demo_version.md: exists=True tracked=True uncommitted=False baks=1
  2026-09-01_DESIGN_cloud_multi_firm.md: exists=True tracked=True uncommitted=False baks=1
  2026-09-05_DESIGN_receipt_accounts.md: exists=True tracked=True uncommitted=False baks=2
  2026-09-08_PLAN_publish_step.md: exists=True tracked=True uncommitted=False baks=1
  2026-09-19_HANDOVER_consultant_session.md: exists=False tracked=False uncommitted=False baks=1
  2026-11-14_HANDOVER_consultant_session_2.md: exists=True tracked=True uncommitted=False baks=2
  2026-11-14_LIST_outstanding_items.md: exists=True tracked=True uncommitted=False baks=6
  AGENTS.md: exists=True tracked=False uncommitted=False baks=1
  CATEGORISATION.md: exists=True tracked=True uncommitted=False baks=4
  CLAUDE.md: exists=True tracked=True uncommitted=False baks=7
  EMAIL_PROCESSING_MICROSTEPS.md: exists=True tracked=True uncommitted=False baks=1
  PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md: exists=True tracked=True uncommitted=False baks=1
  PROMPT_claude_code_2026-11-14_three_one_line_fixes.md: exists=True tracked=True uncommitted=False baks=1
  PROMPT_claude_code_2026-11-14_vat_summary.md: exists=True tracked=True uncommitted=False baks=1
  RECEIPT_CAPTURE_GUIDE.md: exists=True tracked=True uncommitted=False baks=2
  check_build_status.py: exists=True tracked=True uncommitted=False baks=1
  config.py: exists=True tracked=True uncommitted=False baks=1
```

## Appendix B. The 187 candidates checked against git history, before deletion

```
HELD            936  .gitignore.bak-before-agents-md
HELD         325550  2026-07-25_BUILD_STATUS.md.bak-before-10ai-10an
HELD         303249  2026-07-25_BUILD_STATUS.md.bak-before-10aj-built
HELD         296274  2026-07-25_BUILD_STATUS.md.bak-before-10aj-producer
HELD         357808  2026-07-25_BUILD_STATUS.md.bak-before-10al-built
NOT HELD     371470  2026-07-25_BUILD_STATUS.md.bak-before-10am-10bl-built
HELD         348723  2026-07-25_BUILD_STATUS.md.bak-before-10ao1
HELD         365991  2026-07-25_BUILD_STATUS.md.bak-before-10ao2
HELD         298668  2026-07-25_BUILD_STATUS.md.bak-before-10at-built
HELD         319253  2026-07-25_BUILD_STATUS.md.bak-before-10aw-built
NOT HELD     292174  2026-07-25_BUILD_STATUS.md.bak-before-10ba
HELD         295181  2026-07-25_BUILD_STATUS.md.bak-before-10ba-built
HELD         312314  2026-07-25_BUILD_STATUS.md.bak-before-10ba15-built
HELD         305086  2026-07-25_BUILD_STATUS.md.bak-before-10bb
HELD         354033  2026-07-25_BUILD_STATUS.md.bak-before-10bk-built
HELD         368696  2026-07-25_BUILD_STATUS.md.bak-before-10bl
NOT HELD     412550  2026-07-25_BUILD_STATUS.md.bak-before-10bs
HELD         429494  2026-07-25_BUILD_STATUS.md.bak-before-10bu-f2
HELD         322811  2026-07-25_BUILD_STATUS.md.bak-before-10v-built
HELD         362543  2026-07-25_BUILD_STATUS.md.bak-before-10x-built
HELD         284504  2026-07-25_BUILD_STATUS.md.bak-before-459
HELD         285147  2026-07-25_BUILD_STATUS.md.bak-before-463
NOT HELD     285435  2026-07-25_BUILD_STATUS.md.bak-before-464
HELD         286516  2026-07-25_BUILD_STATUS.md.bak-before-469
HELD         287901  2026-07-25_BUILD_STATUS.md.bak-before-470
NOT HELD     289054  2026-07-25_BUILD_STATUS.md.bak-before-471
HELD         289677  2026-07-25_BUILD_STATUS.md.bak-before-472
NOT HELD     296738  2026-07-25_BUILD_STATUS.md.bak-before-501-cancel-10w
HELD         356520  2026-07-25_BUILD_STATUS.md.bak-before-520
HELD         377917  2026-07-25_BUILD_STATUS.md.bak-before-527
HELD         378674  2026-07-25_BUILD_STATUS.md.bak-before-528
HELD         375721  2026-07-25_BUILD_STATUS.md.bak-before-530
HELD         376173  2026-07-25_BUILD_STATUS.md.bak-before-531
HELD         376372  2026-07-25_BUILD_STATUS.md.bak-before-532
HELD         376916  2026-07-25_BUILD_STATUS.md.bak-before-533
HELD         377135  2026-07-25_BUILD_STATUS.md.bak-before-534
NOT HELD     377433  2026-07-25_BUILD_STATUS.md.bak-before-535
HELD         379520  2026-07-25_BUILD_STATUS.md.bak-before-537
HELD         427019  2026-07-25_BUILD_STATUS.md.bak-before-565
HELD         427648  2026-07-25_BUILD_STATUS.md.bak-before-567
HELD         428127  2026-07-25_BUILD_STATUS.md.bak-before-568
NOT HELD     428823  2026-07-25_BUILD_STATUS.md.bak-before-570
NOT HELD     430306  2026-07-25_BUILD_STATUS.md.bak-before-598
HELD         300443  2026-07-25_BUILD_STATUS.md.bak-before-change-A-built
HELD         307570  2026-07-25_BUILD_STATUS.md.bak-before-change-B-built
HELD         291149  2026-07-25_BUILD_STATUS.md.bak-before-s20-corrections
NOT HELD     433653  2026-07-25_BUILD_STATUS.md.bak-before-sector-sweep
HELD        1381232  2026-07-25_CONSOLE_DESIGN.md.bak-before-10ao1
NOT HELD    1386490  2026-07-25_CONSOLE_DESIGN.md.bak-before-357
HELD        1394627  2026-07-25_CONSOLE_DESIGN.md.bak-before-359
HELD        1399885  2026-07-25_CONSOLE_DESIGN.md.bak-before-360
HELD        1405262  2026-07-25_CONSOLE_DESIGN.md.bak-before-361
NOT HELD    1407729  2026-07-25_CONSOLE_DESIGN.md.bak-before-362
HELD        1412862  2026-07-25_CONSOLE_DESIGN.md.bak-before-365
NOT HELD    1415736  2026-07-25_CONSOLE_DESIGN.md.bak-before-366
NOT HELD    1417534  2026-07-25_CONSOLE_DESIGN.md.bak-before-367
HELD        1419837  2026-07-25_CONSOLE_DESIGN.md.bak-before-368
NOT HELD    1422041  2026-07-25_CONSOLE_DESIGN.md.bak-before-369
NOT HELD    1555555  2026-07-25_CONSOLE_DESIGN.md.bak-before-457
HELD        1276429  2026-07-25_CONSOLE_DESIGN.md.bak-before-458
NOT HELD    1279353  2026-07-25_CONSOLE_DESIGN.md.bak-before-459
NOT HELD    1282355  2026-07-25_CONSOLE_DESIGN.md.bak-before-460
NOT HELD    1285799  2026-07-25_CONSOLE_DESIGN.md.bak-before-461
NOT HELD    1288916  2026-07-25_CONSOLE_DESIGN.md.bak-before-462
HELD        1291218  2026-07-25_CONSOLE_DESIGN.md.bak-before-463
NOT HELD    1294489  2026-07-25_CONSOLE_DESIGN.md.bak-before-464
HELD        1296718  2026-07-25_CONSOLE_DESIGN.md.bak-before-465
NOT HELD    1299680  2026-07-25_CONSOLE_DESIGN.md.bak-before-465-correction
HELD        1300405  2026-07-25_CONSOLE_DESIGN.md.bak-before-466
HELD        1319618  2026-07-25_CONSOLE_DESIGN.md.bak-before-473
HELD        1323655  2026-07-25_CONSOLE_DESIGN.md.bak-before-476
HELD        1326362  2026-07-25_CONSOLE_DESIGN.md.bak-before-477
HELD        1329627  2026-07-25_CONSOLE_DESIGN.md.bak-before-478
NOT HELD    1334691  2026-07-25_CONSOLE_DESIGN.md.bak-before-478b
HELD        1332947  2026-07-25_CONSOLE_DESIGN.md.bak-before-479
HELD        1335014  2026-07-25_CONSOLE_DESIGN.md.bak-before-480
HELD        1337829  2026-07-25_CONSOLE_DESIGN.md.bak-before-481
HELD        1339193  2026-07-25_CONSOLE_DESIGN.md.bak-before-482
HELD        1341662  2026-07-25_CONSOLE_DESIGN.md.bak-before-483
HELD        1355643  2026-07-25_CONSOLE_DESIGN.md.bak-before-484
NOT HELD    1360986  2026-07-25_CONSOLE_DESIGN.md.bak-before-486
HELD        1372748  2026-07-25_CONSOLE_DESIGN.md.bak-before-490
NOT HELD    1375000  2026-07-25_CONSOLE_DESIGN.md.bak-before-490-491
NOT HELD    1379949  2026-07-25_CONSOLE_DESIGN.md.bak-before-492
NOT HELD    1382335  2026-07-25_CONSOLE_DESIGN.md.bak-before-493
NOT HELD    1384729  2026-07-25_CONSOLE_DESIGN.md.bak-before-494
NOT HELD    1387432  2026-07-25_CONSOLE_DESIGN.md.bak-before-495
NOT HELD    1390846  2026-07-25_CONSOLE_DESIGN.md.bak-before-496
NOT HELD    1393344  2026-07-25_CONSOLE_DESIGN.md.bak-before-497
NOT HELD    1396682  2026-07-25_CONSOLE_DESIGN.md.bak-before-498
HELD        1341959  2026-07-25_CONSOLE_DESIGN.md.bak-before-501
HELD        1343270  2026-07-25_CONSOLE_DESIGN.md.bak-before-502
HELD        1349162  2026-07-25_CONSOLE_DESIGN.md.bak-before-503
HELD        1350460  2026-07-25_CONSOLE_DESIGN.md.bak-before-504
HELD        1351909  2026-07-25_CONSOLE_DESIGN.md.bak-before-505
HELD        1355488  2026-07-25_CONSOLE_DESIGN.md.bak-before-507
HELD        1359284  2026-07-25_CONSOLE_DESIGN.md.bak-before-508
HELD        1361415  2026-07-25_CONSOLE_DESIGN.md.bak-before-509
HELD        1384657  2026-07-25_CONSOLE_DESIGN.md.bak-before-519
HELD        1386536  2026-07-25_CONSOLE_DESIGN.md.bak-before-520
HELD        1388194  2026-07-25_CONSOLE_DESIGN.md.bak-before-521
HELD        1390092  2026-07-25_CONSOLE_DESIGN.md.bak-before-522
HELD        1391840  2026-07-25_CONSOLE_DESIGN.md.bak-before-523
HELD        1393553  2026-07-25_CONSOLE_DESIGN.md.bak-before-524
NOT HELD    1395092  2026-07-25_CONSOLE_DESIGN.md.bak-before-525
HELD        1398802  2026-07-25_CONSOLE_DESIGN.md.bak-before-527
HELD        1400194  2026-07-25_CONSOLE_DESIGN.md.bak-before-528
HELD        1406582  2026-07-25_CONSOLE_DESIGN.md.bak-before-530
HELD        1407707  2026-07-25_CONSOLE_DESIGN.md.bak-before-531
HELD        1408972  2026-07-25_CONSOLE_DESIGN.md.bak-before-532
HELD        1410331  2026-07-25_CONSOLE_DESIGN.md.bak-before-533
HELD        1411691  2026-07-25_CONSOLE_DESIGN.md.bak-before-534
NOT HELD    1413317  2026-07-25_CONSOLE_DESIGN.md.bak-before-535
HELD        1417366  2026-07-25_CONSOLE_DESIGN.md.bak-before-537
HELD        1439928  2026-07-25_CONSOLE_DESIGN.md.bak-before-548
HELD        1507605  2026-07-25_CONSOLE_DESIGN.md.bak-before-563
HELD        1512040  2026-07-25_CONSOLE_DESIGN.md.bak-before-564
NOT HELD    1516827  2026-07-25_CONSOLE_DESIGN.md.bak-before-565
HELD        1521427  2026-07-25_CONSOLE_DESIGN.md.bak-before-566
HELD        1525447  2026-07-25_CONSOLE_DESIGN.md.bak-before-567
HELD        1531026  2026-07-25_CONSOLE_DESIGN.md.bak-before-568
NOT HELD    1537399  2026-07-25_CONSOLE_DESIGN.md.bak-before-569
NOT HELD    1544470  2026-07-25_CONSOLE_DESIGN.md.bak-before-570
HELD        1550818  2026-07-25_CONSOLE_DESIGN.md.bak-before-571
NOT HELD    1557896  2026-07-25_CONSOLE_DESIGN.md.bak-before-572
NOT HELD    1563142  2026-07-25_CONSOLE_DESIGN.md.bak-before-573
NOT HELD    1567715  2026-07-25_CONSOLE_DESIGN.md.bak-before-574
NOT HELD    1575620  2026-07-25_CONSOLE_DESIGN.md.bak-before-575
HELD        1123140  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-285
HELD        1151568  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-291
NOT HELD    1180137  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-298
HELD        1184264  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-299
HELD        1189150  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-300
NOT HELD    1231896  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-312
NOT HELD    1236261  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-313
NOT HELD    1241100  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-314
NOT HELD    1247488  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-315
HELD        1361094  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-348
NOT HELD    1375374  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-353
NOT HELD    1378211  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-354
NOT HELD    1381053  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-355
NOT HELD    1384119  2026-07-25_CONSOLE_DESIGN.md.bak-before-amendment-356
HELD        1558918  2026-07-25_CONSOLE_DESIGN.md.bak-before-headline-split
NOT HELD    1319980  2026-07-25_CONSOLE_DESIGN.md.bak-before-rows-473-475
NOT HELD    1389588  2026-07-25_CONSOLE_DESIGN.md.bak-before-section16-heads
HELD          16183  2026-08-18_BOUNDARY_two_products.md.bak-before-473
HELD          17162  2026-08-18_BOUNDARY_two_products.md.bak-before-480
HELD          21194  2026-08-18_BOUNDARY_two_products.md.bak-before-481
NOT HELD      46137  2026-08-20_LIST_settings_firm_and_client.md.bak-before-10q-C21-C22
NOT HELD      49510  2026-08-20_LIST_settings_firm_and_client.md.bak-before-356
NOT HELD      49694  2026-08-20_LIST_settings_firm_and_client.md.bak-before-357
NOT HELD      44848  2026-08-20_LIST_settings_firm_and_client.md.bak-before-F16-F17-move
NOT HELD      48638  2026-08-20_LIST_settings_firm_and_client.md.bak-before-F19
NOT HELD      50376  2026-08-20_LIST_settings_firm_and_client.md.bak-before-receipt-publishing-rename
HELD          51162  2026-08-20_LIST_settings_firm_and_client.md.bak-before-sector-sweep
HELD           8727  2026-08-20_NOTE_demo_version.md.bak-before-root-rename-correction
HELD          10228  2026-09-01_DESIGN_cloud_multi_firm.md.bak-before-sector-sweep
HELD          15869  2026-09-05_DESIGN_receipt_accounts.md.bak-before-2026-11-16
NOT HELD      17335  2026-09-05_DESIGN_receipt_accounts.md.bak-before-sector-sweep
HELD           9424  2026-09-08_PLAN_publish_step.md.bak-before-amendment-285
NOT HELD       9817  2026-11-14_HANDOVER_consultant_session_2.md.bak-before-571-correction
NOT HELD      11334  2026-11-14_HANDOVER_consultant_session_2.md.bak-before-items-37-39
NOT HELD      25163  2026-11-14_LIST_outstanding_items.md.bak-2026-11-17
NOT HELD      15583  2026-11-14_LIST_outstanding_items.md.bak-before-2026-11-16-restructure
NOT HELD      41868  2026-11-14_LIST_outstanding_items.md.bak-before-closing-the-fourteen
NOT HELD       9619  2026-11-14_LIST_outstanding_items.md.bak-before-f7-f8-close
NOT HELD      37817  2026-11-14_LIST_outstanding_items.md.bak-before-group-6
NOT HELD      35314  2026-11-14_LIST_outstanding_items.md.bak-before-item-61-close
HELD          13643  CATEGORISATION.md.bak-before-f12
NOT HELD      14317  CATEGORISATION.md.bak-before-f12b
NOT HELD      14505  CATEGORISATION.md.bak-before-f12c
NOT HELD      15931  CATEGORISATION.md.bak-before-sector-sweep
NOT HELD      95582  CLAUDE.md.bak-before-agents-note
NOT HELD      96041  CLAUDE.md.bak-before-events-note
HELD          95155  CLAUDE.md.bak-before-f12
HELD          92833  CLAUDE.md.bak-before-gmtdt-trap
NOT HELD      97298  CLAUDE.md.bak-before-reupload-note
NOT HELD      99083  CLAUDE.md.bak-before-sector-sweep
HELD          92049  CLAUDE.md.bak-before-supervision-rule
HELD          25170  EMAIL_PROCESSING_MICROSTEPS.md.bak-before-sector-sweep
NOT HELD       8458  PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md.bak-before-k1
NOT HELD       5570  PROMPT_claude_code_2026-11-14_three_one_line_fixes.md.bak-before-guard
NOT HELD       4841  PROMPT_claude_code_2026-11-14_vat_summary.md.bak-before-41-42
HELD          45169  RECEIPT_CAPTURE_GUIDE.md.bak-before-f12
NOT HELD      45161  RECEIPT_CAPTURE_GUIDE.md.bak-before-sector-sweep
HELD           2741  check_build_status.py.bak-before-10bp-false-positive
HELD          53478  config.py.bak-before-473

candidates 187: held 109 (89786108 bytes), not held 78 (62765832 bytes)
commits searched per live file: {'.gitignore': 8, '2026-07-25_BUILD_STATUS.md': 55, '2026-07-25_CONSOLE_DESIGN.md': 209, '2026-08-18_BOUNDARY_two_products.md': 7, '2026-08-20_LIST_settings_firm_and_client.md': 9, '2026-08-20_NOTE_demo_version.md': 2, '2026-09-01_DESIGN_cloud_multi_firm.md': 6, '2026-09-05_DESIGN_receipt_accounts.md': 4, '2026-09-08_PLAN_publish_step.md': 5, '2026-11-14_HANDOVER_consultant_session_2.md': 1, '2026-11-14_LIST_outstanding_items.md': 1, 'CATEGORISATION.md': 6, 'CLAUDE.md': 58, 'EMAIL_PROCESSING_MICROSTEPS.md': 4, 'PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md': 1, 'PROMPT_claude_code_2026-11-14_three_one_line_fixes.md': 1, 'PROMPT_claude_code_2026-11-14_vat_summary.md': 1, 'RECEIPT_CAPTURE_GUIDE.md': 12, 'check_build_status.py': 2, 'config.py': 46}
```
