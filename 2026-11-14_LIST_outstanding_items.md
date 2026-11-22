# Outstanding items and open flags

**This file is the home of the running list.** Started 2026-11-14 on Paul's
instruction, because the list had no file.

`2026-08-20_LIST_outstanding_items_and_decisions.md` was moved to `archive\` on
2026-09-12 and holds the history to that date, including every closed item and
the reasoning. **It is history. This file is the list.**

Between 2026-09-12 and 2026-11-14 the running list lived only in whichever
handover was written last. A handover is written once and then goes stale, so
anything agreed between handovers had nowhere to land unless the next handover's
author happened to carry it. Items 37, 38 and 39 were all found that way, each
agreed or open and tracked nowhere.

## How this file is kept

- **The consultant session writes it**, the same rule as
  `2026-07-25_BUILD_STATUS.md`. Claude Code reports; it does not mark its own
  work closed here.
- **Written when an item is added or closed, not at the end of a session.**
  That is the whole point of it existing.
- **Numbering is Paul's running list and is never renumbered.** A closed item
  keeps its number and moves to the closed section with what closed it.
- **Nothing is closed without naming the amendment, commit or decision that
  closed it.**
- **A handover points at this file rather than carrying the list.**

- **NOTHING IS RECORDED AS A FLAG WITHOUT PAUL'S PERMISSION. His instruction,
  2026-11-17, after seven were filed here in one morning without being put to
  him.** Something found wrong is put to him in the reply that found it, in one
  line, and he says whether it becomes a flag. **Writing it here instead is
  leaving it quietly on a list, and it is not a substitute for asking.** A
  question for him is not a flag. Work the consultant session owns is not a
  flag; it is done or it is put to him. **One at a time, in an order he agreed
  first.**
- **The format below is Paul's and is fixed. Do not restructure it.** Four
  sections in this order: open items, open flags, parked with a stated
  condition, closed. The items table is `# | What | Who` and the flags table is
  `Flag | What | State | Who`. **Who is whose move it is next**, not who will do
  every part of it. When the list is shown to him in a reply, it is shown in
  these same sections with these same headings and the same columns. His
  instruction, 2026-11-14: when the same material is shown again, keep the
  structure and headings it had the first time.

---

## 1. Open items

**Who** is whose move it is next, not who will do every part of it.

| # | What | Who |
|---|---|---|
| 59 | **Paul's decision 2026-11-17 on Claude Code's flag N1: leave it and decide after seeing it work.** Only the AI layer asks whether a purchase looks capital, so a receipt matched by a rule or a taught supplier mapping is never asked, whatever it sells. ~~**Measured 2026-11-16: of 130 categorisations, 58 came from a taught mapping and 44 from the AI layer**~~ **RE-COUNTED 2026-11-17 against `receipts.db`: 131 categorisations, client 58, ai 44, unmatched 26, fuzzy_client 3.** Claude Code counted the same and the consultant session's earlier 130 was stale, so about a third are asked at all. A taught mapping is Paul having already ruled on that supplier, and changing that needs his judgement on a real case. **ASKED AGAIN 2026-11-21 and his answer was "leave it for now".** He was offered three courses: leave it; ask the capital question on every receipt over F19's threshold whatever placed it; or ask it only where the mapping's code can hold a capital item. **The session recommended none of them and said so**, because it has not seen a real case go wrong and the row already says a rule invented here is not what this needs. **What would settle it, and it is the thing to ask Paul next time:** has a capital item come through a taught supplier and been posted as an expense? If it has, that case decides it. If it has not, leaving it is the honest answer | Open, Paul |
| 75 | **Uber statements into IntelliBooks. Designed by Paul's decisions of 2026-11-21, amendment 638. ~~NOT BUILT, NOT BRIEFED.~~ BUILT 2026-11-21 by the consultant session from `PROMPT_consultant_2026-11-21_uber_weeks_into_intellibooks.md`, and Client_007's 14 weeks imported by Paul at 16:53:55.** **What is on his machine**, in `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`: F23 Platform statements folder on Firm Settings, saved by Paul 16:23:38 as `platform_folder` = `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Platform Income\intellitax`; C23 Uber id in the statement parser on Client Settings, saved by Paul 16:27:59 as `platform_ids` = `{"uber": "shaun_brzyski"}` on Client_007; the account type, labelled **Platform clearing account** on Paul's decision of 2026-11-22 (stored value `platform`; not a control account, which sums a subsidiary ledger), and Client_007's account `Uber` created by Paul 16:33:00; Import Uber Weeks and the Uber weeks waiting counter on the Bank Transactions tab, shown only while Uber is ticked, Paul's finding; and **Undo import** per week, Paul's decision 16:52, a small red arrow-in-circle on his instruction. F23 and C23 are rows in `2026-08-20_LIST_settings_firm_and_client.md`. **What is proved**, read back from `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\Client_007-books.json` after his import: 4010 7,637.70; 4011 134.87; 4900 159.00; 7941 -33.81; 3221 0.00; payouts -7,897.76, all to Personal (notional) as 50 linked pairs; Uber balance 0.00; 114 new transactions, all `new`; 14 entries in `platformStatements`; every transaction's lines sum to nil. Each refusal and Undo case was driven over his real weeks on a copy first. `node --check` with a negative control and `guards.mjs` passed after every change. **Item 73's check:** `generate_beancount.py` and bean-check (Beancount 3.2.3, in the Cowork VM) passed all six live clients from read-only copies on 2026-11-21; `Ledger.bat` has not been run on it. **Also fixed on the way, Paul's finding:** the Split window showed the money line as a blank Money Out line on every split since stage D; it now reads `txLines()`, and a Money Out figure shows its minus sign, Paul's instruction. **Still owed:** Claude Code runs the full suite; ~~the consultant session records the build in amendments 638 to 640 and the design document with the name Platform clearing account;~~ **recorded 2026-11-22 as amendment 641, with 638 to 640 marked built; and the pipeline's ledger check read all six live clients at 2026-11-22 08:56:17 UTC, every one `passed`, Client_007 saved at 08:55:39, after the import;** Claude Code's brief is `PROMPT_claude_code_2026-11-22_item_75_suite_and_commit.md`; Paul posts the weeks with Post Selected once checked. **Still owed on the parser side, unchanged by the build:** `shaun_brzyski`'s year end `04-05` to `03-31` in `worker\config.py` of `C:\LastingImpact\uber-phase1-ingestion-worker`, in that repository's project, so the year-end warning shows for Client_007 until it is made; and the formula workbook brief for Claude Code in that repository, not yet run. ~~A Platform account type; each weekly Uber statement imported into it from the parser's CSV under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Platform Income\`; payouts as linked transfers to bank, cash or Personal (notional); categories 4010, 4011, 4900, 7941, 3221 and 9995; an `Import Uber Weeks` button and an `Uber weeks waiting` counter on the Bank Transactions tab. **Done today:** 3221 Worker pension contributions in the master chart, published 15:06, and in Client_007's books at 15:07:36. **The three unchecked points were read the same afternoon, amendment 639:** a `platform_ids` field on the client record and a firm setting for the parser's output folder; a year-end mismatch warning. **Next:** the consultant session writes the brief. **Also owed, parser side:** `shaun_brzyski`'s year end `04-05` to `03-31`, in that repository's project. **Separately**, the parser's formula workbook is briefed for Claude Code in `C:\LastingImpact\uber-phase1-ingestion-worker` and has not been run.~~ | ~~Consultant session to brief, Claude Code to build, Paul to decide~~ Claude Code to run the suite, then Consultant |

## 2. Open flags

**These flags carry their date because the letters repeat. Section 5 holds a closed `F1` to `F13` from 2026-11-14 and 2026-11-15 which are different flags entirely. A flag named without its date is ambiguous; name the date every time.**

| Flag | What | State | Who |
|---|---|---|---|

## 3. Parked with a stated condition

Not open, not closed, and recorded here so neither is assumed.

- **Item 29, the client sector control.** Every row carries sector
  `UNSPECIFIED`, there is no control for setting a client's sector, and that
  blocks sector rules. **Paul's instruction of 2026-11-14: parked** pending a
  think-through of how firm, sector and client rules work together. **Why it is
  not just a missing control**: the firm's shared pool is keyed on sector and
  every row in it carries `UNSPECIFIED`, which is why the pool answers for every
  client. Give one client a real sector and that client stops matching the pool.
  **Moved here from section 1 on 2026-11-14 on Paul's instruction**, its number
  kept.

- **The capital threshold is compared against the gross.** Claude Code's flag N3,
  2026-11-16. For a VAT registered client the asset cost is normally the net.
  **Paul's decision of 2026-11-17: leave it, and it is recorded here so it
  surfaces if VAT is ever revisited.**

- **Item 43, computing VAT where a document prints none.** **Paul's decision of
  2026-11-15: "Yes but ideally the Vat amount should display as a different colour
  to indicate calculation. For a supplier who is not VAT registered the right
  answer is nothing."** Amendment 581. **And its blocker is answered**, amendment
  582: "if a supplier is vat registered a vat reg no should appear on invoice", so
  the test is a registration number printed on the document and no supplier
  registry is built. **Parked 2026-11-15 on Paul's instruction**, with no
  condition stated by him. **Three things are open inside it and none has been
  decided**: how a mixed-rate receipt is treated, whether a computed figure
  should reach a VAT return at all, and whether a registration number can be
  read reliably off the images this system actually receives. **The last of
  those is the consultant session's observation rather than Paul's**: the
  2026-07-08 Shell image is 320 pixels wide and its printed VAT table reads
  correctly in 1 to 3 runs out of 14, so a number in the same small print is at
  least as hard, and the open investigation into what produced that image bears
  on this item before any of it is built.

- **Item 36, where the extractor reads net and VAT.** Built and withdrawn on
  2026-11-15: the new wording did worse than the old one on the receipt that
  prompted it, 1 of 10 against 2 of 10, with 6 of 10 settling on one wrong pair.
  The prompt was restored and nothing was committed. **Parked 2026-11-15 with
  item 43, on Paul's instruction**, in his words: "We need to park VAT. We are a
  long way from perfecting this. And it is more than likely that I would not use
  this system for a vat registered client." **What was learned is written up in
  `2026-11-15_NOTE_vat_reading_what_was_learned.md`**, so a session revisiting
  VAT does not repeat the measurements. **The three things that would have to be
  settled first are in its section 9.**

- **Item 66, VAT is not posted to a control account.** Nothing in IntelliBooks or in the Beancount file puts VAT into the double entry: an expense is posted gross and the input VAT sits inside the expense account. Enumerated 2026-11-19: the master holds `1153`, `2200`, `2201`, `2202` and `2331`, none of them appears on any line in any of the six books files, `postTxn()` writes no second line, and `generate_beancount.py` writes no VAT posting. **Paul's requirement of 2026-11-19: this must be built before IntelliBooks is used for a VAT registered client.** That is the stated condition. It is a gap and not a defect, because nothing claimed to do it.

- **Item 23, the vendor key rule.** `extract_vendor_key()` in
  `worker\categorisation\normalise.py` keeps only the first word of a name of
  three or more words, so three Shell suppliers land on one key, while a
  two-word name keeps both words. **Paul's decision of 2026-11-14: leave it
  demoted.** Layer 0 rules answer the case that hurt, and changing the rule
  moves every stored key, so every taught mapping and every firm pool row would
  stop matching. Revisit only if rules turn out not to cope.
- **Section 18's twelve subsections with no home**, nine of them carrying live
  design. `2026-09-18_NOTE_section_18_map.md` records where each went.
  Reinstating them is parked until the console is scheduled.

## 4. Built, not yet seen on screen

**ALL FIFTEEN WERE TESTED ON SCREEN BY PAUL ON 2026-11-18, working Client_007 one test at a time.
Fourteen passed and are closed in section 5, each with what the test showed. Item 61 part passed
and is the only row left here.** Recorded 2026-11-19 by the consultant session, from
`2026-11-18_HANDOVER_consultant_session.md`, which carries the result of each one. Nothing had been
written to this list at the time, which is why they sat here a day after they were cleared.

~~Built and recorded, and **neither Paul nor the consultant session has seen any of
them work**.~~ The consultant session cannot drive IntelliBooks Desktop, so nothing
here is verified until Paul loads it. They are not closed and not open: they are
waiting on one screen test each.

**HOW THEY GET CLEARED. Paul's instruction of 2026-11-16, in his words:** "When I choose to I will
be processing or reprocessing Shauns accounts. After I have done that you will check which items
have then been seen on screen and which have not. We will each list any issues we come across."

**THE ORDER, AND IT IS NOW SETTLED. Paul's instruction of 2026-11-17, in his words:** "once cc has
finished item 40, We'll get on with Sean's work, which has become urgent now. Doing so will deal
with some of the items in Group 4. We will then deal with the other items in Group 4 and anything
that arises out of Sean's work. I will deal with 59 at the end."

**So, in order: item 40 finishes with Claude Code; Shaun's work, which clears some of this section;
then the rest of this section and whatever Shaun's work throws up; item 59 last.**

**ONE PRECONDITION, AND IT APPLIES ONLY TO ITEM 55.** It shows nothing unless the pipeline is
running `aa211c7` or later. The other thirteen are IntelliBooks Desktop alone and need no restart.

**So: he works through Client_007, then the consultant session checks what the data shows was
exercised, and both sides list what went wrong.** Some of these leave evidence in the books, the
receipt store or the database and can be checked without asking him. Others leave none and only he
can say. **The consultant session says which is which rather than guessing, and asks a short named
list for the ones that leave no trace.**

**Item 56 is already cleared by this route**: Shaun's chart went from 81 accounts to 87 on
2026-11-16, which only the Compare with sector chart screen does.

| # | What | The test |
| --- | --- | --- |

## 5. Closed


| # or flag | What closed it |
| --- | --- |
| 69 | **THE PIPELINE CHECKS THE LEDGER. BUILT 2026-11-20.** At the end of `process_once()` in `app.py`, after `pipeline-status.json` is written and before the `run complete` line, guarded so a failure cannot cost a receipt. Only clients whose `savedAt` has moved, and every client once on the first run after F21 is turned on. It writes the client's `.beancount` file into `C:\IntelliBooks\ledger\`, then runs Beancount's own checking code in process. Beancount is optional: absent, it writes the file, reports the check skipped and carries on. Charts read from `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Charts\`. One result line per client for the Dashboard, carrying the outcome, the time of the check and the time the ledger was generated. `run.log` gets a line only on a refusal. Gated by **F21 Ledger check**, off by default. Amendments 627 and 628. No change to `generate_beancount.py`. **CLOSED 2026-11-20 22:32 GMT, commit `c02456e`**, reported in `archive\2026-11-20_REPORT_claude_code_the_ledger_check.md`, suite `2087 passed, 2 skipped`. Amendment 631 carries the result file's shape and Paul's four decisions. **One thing to do before F21 is ever turned on:** add `INTELLIBILLS_LEDGER_DIR=C:\IntelliBooks\ledger` to `C:\LastingImpact\receipt_capture\.env`. Off, nothing is needed; on without it the pipeline refuses to start **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| 70 | **CLOSED 2026-11-22 on its own row's statement that nothing in it is unproved:** `Ledger.bat` passed Client_007 at 10:40 GMT and the Dashboard line drew at 10:52 on 2026-11-21. **THE INTELLIBOOKS HALF OF THE LEDGER CHECK. BUILT 2026-11-21 and proved on Paul's machine.** All four pieces are on his machine and `Ledger.bat` passed `Client_007` at 10:40 GMT with Fava opening on `C:\IntelliBooks\ledger\Client_007.beancount`. **What is proved:** F21 saves `true` as a JSON boolean, read back from `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json`; `selectClient()` writes `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\open-client.json`, read back naming `Client_007`; `Ledger.bat` on the Off path and on the pass path, both pasted by Paul from his own window; the generated ledger, read and its figures tied to the screen. **The Dashboard line is proved too, 2026-11-21 at 10:52.** Paul restarted the pipeline with F21 On. It checked all six live clients in 0.18 of a second, every one `passed`, and wrote them to `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\ledger-check.json`, which the consultant session read. The Dashboard then drew, for Shaun Brzyski, `Client_007`: **Ledger check: passed. Checked 21 Nov 2026, 10:52, ledger generated 21 Nov 2026, 10:52. Books last saved 20 Nov 2026, 13:33.** Both times bold, UTC in the file and local on screen. **Nothing in item 70 is now unproved.** The red paths, a refusal and the case five alarm, are covered by assertions and have not occurred on his machine, which is the right state for them to be in. **Two things that followed:** `INTELLIBILLS_LEDGER_DIR=C:\IntelliBooks\ledger` is in `C:\LastingImpact\receipt_capture\.env`, added by Paul because the bridge refuses to write a `.env`, verified line by line against the 24 lines before it; and amendment 634, Fava showing a loss as a profit, briefed to Claude Code. ~~Not built.~~ Four pieces, all the consultant session's. **One**, F21 Ledger check on the Firm Settings tab, IntelliBooks Settings card, under F19, a dropdown reading Off (default) / On, stored as `ledger_check` on the firm record. **Two**, the result line on the **Dashboard** tab for the open client, REFUSED in red, carrying the time of the check and the time the ledger was generated. **Three**, `saveAll()` writes the open client's id to a file so a launcher can know which client is open. **Four**, `Ledger.bat` in `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\`: regenerate the open client, check it, open Fava in the default browser. It refuses to open Fava after a failed check, because the previous ledger would look current. If Fava already answers it opens the browser rather than starting a second. It prints when the books were last saved and says that closing its window stops Fava. Fava lives in `C:\IntelliBooks\Fava\fava-venv\` and is not yet installed, which is two commands and Paul's to run. Amendment 627. **BRIEFED 2026-11-20 as `PROMPT_consultant_2026-11-20_the_intellibooks_half_of_the_ledger_check.md`.** **Piece 2, the Dashboard line, waits on Claude Code's report naming the result file and its shape. The other three pieces do not** **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| 71 | **Claude Code's two flags from its report of 2026-11-20 on the treatment list, both answered yes by the consultant session on the day and neither briefed.** One, the comment in `config.py` beginning "VAT_RATES and VAT_RATES_IMPLIABLE were here until 2026-09-05" says in the present tense that the rates are published as `vat_rates.csv`, which stopped being true at 13:29 that day. A one-line correction. Two, tracing where the `gross_not_established` note from `establish_gross_from_vat()` is stored. It appears in neither `extractions.details` nor `extractions.validation_notes` anywhere in the database, so the query written to measure an outage by that note cannot fail, and whether the next outage can be measured by query at all turns on the answer. Read-only work. **CLOSED 2026-11-20 21:02 GMT.** Part 1 is commit `0da6524`, the comment now saying what the publish does today, with the old wording struck in place and the suite `2042 passed` before and after. Part 2: **the note is stored in `extractions.details` and the query was right.** The path was walked from the code, the six `save_extraction()` writers enumerated from the syntax tree, and 28 rows carry the sibling date notes written to the same string, so the chain works end to end. The count is nought because the case has never happened, confirmed independently by nought rows carrying a net and a VAT figure and no gross. **So the next outage of this kind can be measured by query.** Reported in `archive\2026-11-20_REPORT_claude_code_the_config_comment_and_the_note.md`. Its two flags are item 74 **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| 72 | **CLOSED 2026-11-22.** Done 2026-11-21 on Paul's option A, which he ran himself, and `CLAUDE.md` carries the Backups rule. **SORT OUT `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\`. DONE 2026-11-21, Paul chose option A and ran it.** Every file whose name carried `.bak` or `NOT-APPROVED` was moved into `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Backups\`. **Nothing was deleted.** The consultant session cannot move or delete a file on Paul's machine, so he ran the PowerShell himself and pasted the result, and the session then listed both folders to check it. **What is left in `App\`:** `IntelliBooks-Desktop-v3.html`, `IntelliBooks.bat`, `IntelliBooks.bat - Shortcut.lnk`, `Ledger.bat`, `guards.mjs`, `reports.mjs`, `drive_seam.mjs`, `package.json`, `package-lock.json`, and the folders `Backups\`, `Docs\` and `node_modules\`. Nine files and three folders, enumerated from the folder itself. **`CLAUDE.md` now says a `.bak-before-<change>` copy goes into `Backups\`**, because a backup written beside the file would put the folder straight back where it was. **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| 73 | **WHETHER A SESSION THAT CHANGES INTELLIBOOKS' ARITHMETIC MUST REGENERATE AND CHECK THE SIX CLIENTS BEFORE IT REPORTS DONE. ANSWERED 2026-11-21: yes, and it is in `CLAUDE.md`.** Offered 2026-11-20 at 19:44 and unanswered until today. **Paul was offered a narrower version, binding Claude Code in full and binding the consultant session only to name which clients needed opening and saving, and he refused it in those words: "a AS I CHOSE".** **The cost he accepted:** the consultant session has no shell, and a change to `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html` alters no books file until he opens that client and saves it, so the rule puts a step on him on every arithmetic change to IntelliBooks. **That cost was named before he confirmed, and it was named late**: he had already chosen A once before the consultant session worked out that the check cannot reach a change in the app until the books are written again. **The rule also says** that a session which cannot run the check says so rather than reporting the change as done **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| 74 | **The gross case goes to Review, and a stale count. Paul's decision of 2026-11-20 at 21:08, amendment 629.** A receipt whose gross cannot be established from the VAT goes to `needs_review` rather than `failed`, and the note goes into `validation_notes`, which reaches the books. `treated_amount_as_gross` is not covered and every other route to `failed` is unchanged. **And the stale count** in a comment in `worker\database\repository.py` that says nine call sites where the syntax tree finds six: the number comes out rather than being corrected, on this project's own precedent for refreshed numbers. Both are Claude Code's own flags from `archive\2026-11-20_REPORT_claude_code_the_config_comment_and_the_note.md`. **CLOSED 2026-11-20 21:46 GMT.** Commits `5534a7c` and `c7eecf7`, both by pathspec, suite `2059 passed, 2 skipped`, reported in `archive\2026-11-20_REPORT_claude_code_the_gross_case.md`. Six mutations, each caught only by its own tests; the sixth spreads across 13 files and is the existing suite holding every other route to `failed`. **Amendment 629 was corrected on the day it was written.** Its premise, that the receipt did not reach Review, was wrong: `validationPill()` shows `failed` and `needs_review` alike as Needs Review. The defect was the note alone, and the status change was separable from it. Paul kept the status change at 21:59 for a different reason, that `failed` means "Could not be read" and that is false of this receipt. Amendment 629 carries both readings. **Claude Code's flag 1, `CLAUDE.md`'s Validation Logic, is done by the consultant session**, rewritten from `worker\validation\rules.py` itself, which also found the stale ±£0.02 tolerance that is one penny. **Its flag 2, `treated_amount_as_gross`, is amendment 630: left as it is, on Paul's decision.** **Two of its flags are not closed by this and are not raised as items on Paul's instruction that flags need his permission**: the longer note's `", "` joining, which is not new in kind, and that the published item was tested at the `extra_for()` seam rather than end to end **Moved here from section 1 on 2026-11-22 by the consultant session; it had been closed in place there.** |
| L5 | **CLOSED 2026-11-20.** The Beancount generator and its three flags, built and reported by Claude Code. Commits `70ff789`, `2e1f58f` and `c76a316` on `feat/console-phase0`, reported in `archive\2026-11-19_REPORT_claude_code_beancount_generator.md` and `archive\2026-11-19_REPORT_claude_code_the_three_flags.md`. Amendment 622. **Its last piece landed the same day**: an opening position with no bank line is accepted where its lines sum to nil, commit `355d4c2`, amendment 620, reported in `archive\2026-11-20_REPORT_claude_code_the_backups.md`, where 29 tests pass and three mutations are each caught. Nothing is pushed |
| L6 | **CLOSED 2026-11-20.** Commit `a9f3b70`, the stage D migration of the books to the lines shape, which carried the allowed-set line in `tests\test_statement_client_copy.py` that had been left uncommitted and was holding the suite red. Reported in `archive\2026-11-20_REPORT_claude_code_the_root.md`: `2033 passed, 2 skipped` before the commit and `2033 passed, 2 skipped, 1670 subtests` after it. Green again at `2042 passed` after `fe33b66` on 2026-11-20 |
| L10 | **MEASURED 2026-11-20 AND IT IS NOT A DEFECT.** Client_005's copy holds 116 and its chart 115. Enumerated account by account: the copy holds `3201 Capital introduced - Partner 2` and `3211 Drawings - Partner 2`, which `applyPartnerBlocks()` writes on import for a partnership, and lacks `9995 Uncategorised`, which is item L11. 115 + 2 - 1 = 116. **AND THE 3211 COLLISION RECORDED IN THE 2026-11-19 HANDOVER NO LONGER EXISTS**: read in `Master_COA.csv` on 2026-11-20, the master holds 3200, 3210, 3230, 3231, 3232 and 3240 in that range and no 3211 at all. `Taxation paid from capital` is 3240, so the reserved drawings block 3210 to 3219 overlaps nothing. `chartDuplicateCodes()` stays as a guard |
| 62 | **BUILT AND PUBLISHED 2026-11-20. Amendment 619.** `publish_master.py` generates `Chart Library\vat_treatments.csv`, one row per permitted `vat_default` value plus the dated specials, a blank rate meaning a treatment that carries no rate. Paul ran the publish at 13:29 and the file is in both bundles, 9 rows, identical to the Chart Library copy; all nine charts and `fallback_accounts.csv` came out byte-identical, so nothing else moved. `IntelliBooks-Desktop-v3.html` reads it and `resolveTreatment()` no longer holds its own copy of Exempt, Outside scope and Not set. **Paul's test is met**: a new rate is one row in `vat_rates.csv` and a new no-rate treatment is one `vat_no_rate` row on the Rules sheet, neither needing a line of code, driven on the published file. **ONE THING IS NOT FINISHED AND IT IS ITEM 68**: the pipeline still reads `vat_rates.csv`, so the file is back in both bundles as a stop-gap |
| 64 | **Seen on screen by Paul 2026-11-20, passed, and proved in the file.** A bank line split across 7301 and 7391 was linked as a transfer from the Edit Transaction window and then unlinked. Read in `Client_007-books.json` at 13:09:55 and again at 13:10:27: each leg carries one empty category line and its money line, sums to nil, and holds no header `category` key, linked and unlinked alike. Before the fix the split leg kept 7301 -150.00 and 7391 -100.00. **The screen test also found the possible-transfer banner reading `?` and `£NaN`**, because it still read the header `accountId` and `amount` that stage D moved into `lines`; it reads them through `txAccountId()` and `txAmount()` now, seen working on screen the same hour. The test transactions were deleted afterwards and the file is back to the two Shell receipts and the opening position |
| 65 | **Proved in the files 2026-11-20, no screen test needed.** `saveAll()` stamps `vatRegistered` on the books file from the client record. Read after an ordinary save: `Client_004-books.json` carries `"vatRegistered": false` at 12:06:47 and `Client_007-books.json` at 13:11:03. The other four carry none until they are next saved, and absent is read as unknown by `generate_beancount.py`, so nothing changes for them |
| 63 | **Seen on screen by Paul 2026-11-20, both halves passed.** Edit Receipt refuses to save with the Gross box empty, with the message worded like the date refusal, and **Save and Split** refuses the same way and does not open the split. It closes the last silent ignore on that card and is what item 61 was waiting on |
| 67 | **Seen on screen by Paul 2026-11-20, passed.** The `1900 Suspense account - balance sheet` row is red on the as-at Trial Balance. The red had been written into the Opening balances view alone, so an automatic balancing entry showed in black on the view that is read |
| L1 | **Seen on screen by Paul 2026-11-20, passed.** An opening balance typed against Bank current with no counterpart raised "The opening position was out by 1000.00, posted to 1900 Suspense account - balance sheet", and the Trial Balance balanced at 1,100.68 against 1,100.68 with 1900 carrying the 1,000.00 credit. **THREE DEFECTS WERE FOUND BY RUNNING IT AND ALL THREE ARE FIXED.** One, an opening balance could not be entered on the Client Data tab at all: a date typed with no amount against it stored nothing, because `obWrite()` writes a transaction only where there is a line, so the amount box then refused with "Set the date this opening balance is as at first". The date is now held for the session and the message says so. Two, the date box emptied itself on every redraw, because `renderAccounts()` filled it from the stored line and there was none; it now shows the held date. Three, the 1900 row was red on the opening view of the Trial Balance and black on the as-at view, which is the one that is read; it is red on both. **The third is built and not yet seen, and is item 67** |
| L2 | **Seen on screen by Paul 2026-11-20, passed.** Messages at the top, centred, each with its own timer, the Close all button while there is more than one, and the cross closing one early |
| L3 | **Seen on screen by Paul 2026-11-20, passed**, on the Messages window in his own screenshots: every message since the page was opened, newest first, with the time, and the list starting again after a reload |
| L4 | **Seen on screen by Paul 2026-11-20, passed.** The opening balance is off the Bank Transactions grid, which showed his two Shell rows only, and it is read on the Trial Balance's Opening balances view and in the Edit Opening Balances window, which showed 01/04/2026, Bank current 1,000.00 debit, Suspense account 1,000.00 credit, difference 0.00 |
| 61 | **Seen on screen by Paul 2026-11-18, part passed, and the remaining half FIXED 2026-11-19.** Amendment 613. Save and Split saves then opens the split, and Cancel leaves the receipt alone. **The gross refusal did not refuse**: `saveReceiptEdit()` read `r.gross=isNaN(gross)?rGross(r):Math.abs(gross)`, so clearing the Gross box kept the old figure silently and `saveAndSplitReceipt()` then opened the split on it. The refusal is now in place above the write and is item 63, waiting on one screen test |
| 55 | **Seen on screen by Paul 2026-11-18, passed.** Apple Retail UK Limited £129.00 referred against the £50 threshold and not posted. Pipeline on `aa211c7`. Amendments 605 to 608 |
| 44 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 585. The Add Receipts card counts up, the dropzone and Close out of the document while it runs |
| 45 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 585. A split receipt posted to the cashbook gave one transaction, three lines, and `3210 Drawings` kept its own line |
| 46 | **Seen on screen by Paul 2026-11-18, passed, both halves.** Amendment 590. The File row names the file, and an older record reads "not recorded on this receipt" |
| 47 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 591. `correctedGross` true and `correctedDate` false, persisted to the file. Nothing reads them yet, so there is still no accuracy measure |
| 48 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 592. All fourteen receipts saved through Edit Receipt carry `net` and `vat` null |
| 49 | **Seen on screen by Paul 2026-11-18, passed on screen.** Amendment 594. No VAT box, no Net row, no rate row. **The write half fails and that is recorded in `2026-11-18_HANDOVER_consultant_session.md` as its request 2** |
| 50 | **Seen on screen by Paul 2026-11-18, the card passed.** Amendment 595. The four alerts settled by reading `cashbookCheck()`, which ends `alerts: vatClient?alerts:[]` |
| 51 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 597. The two lists sort separately, so Needs Review stays pinned as a block and blanks go last inside it |
| 37 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 599. Grouped by key, the key renders once per group in the Matches column, and the `codes differ` pill shows on `shell` |
| 54 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 600. Refused, and `Resolutions\` stayed empty, so the supplier change did not sneak through |
| 56 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 602. Compare with sector chart picked PHV_DRIVER and Shaun's chart reads 87 |
| 58 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 606. Mappings stayed at 15 with no `apple retail` key and no code below 5000, and the receipt still filed |
| 60 | **Seen on screen by Paul 2026-11-18, passed.** Amendment 607. The Capital item pill shows with the gross and the threshold on its tooltip |
| F2 2026-11-17 | **The Tank Garage receipt's line items look misread**: "PreM Motlec EWNL2401", "Front", "Fiatlet". Raised by Claude Code while choosing probe cases. Extraction quality, not categorisation. The classifier answered sensibly anyway **CLOSED 2026-11-17. Paul's decision: the receipt is there for his review and he will deal with it.** Receipt `d68e87c9`, Tank Garage Group, gross 80.10. |
| F8 2026-11-17 | **13 lines in `2026-07-25_CONSOLE_DESIGN.md`'s body still say `business_type`, `industry` or `trade`**: 1731, 1821, 2074, 2120, 2151, 2407, 2574, 2584, 2587, 2593, 2601, 2603, 2605. They describe the console, which is not built, and the `coa_accounts` table, whose build step is cancelled. **Renaming them changes no behaviour and blocks nobody**, so they were left alone pending Paul's word **CLOSED 2026-11-17. Paul's decision, in his words: "Leave them."** They describe the console, which is not built, and `coa_accounts`, whose build step is cancelled. |
| F7 2026-11-17 | **`CATEGORISATION.md` line 323 names a function that does not exist.** "`get_coa_for_business_type()` is the only way to add a code to what the engine can suggest". No function of that name is in production Python, searched 2026-11-17. **Found during the F5 sweep and deliberately not renamed, because renaming it would have hidden the defect.** The sentence is wrong about more than its name **CORRECTED 2026-11-17 on Paul's instruction.** The old sentence is struck in place. Layer 5 chooses from `worker\categorisation\receipt_accounts.csv`, read by `load_receipt_accounts()`; adding a code the classifier may suggest means adding a row to that file. The part about there being no live import path from the master still holds. |
| F6 2026-11-17 | **`AGENTS.md` is a separate, older copy of `CLAUDE.md`, not a link.** 95,066 bytes against 99,083, 2026-11-14 against 2026-11-15. Both were swept identically on 2026-11-17, but they differ elsewhere. **This project's own rule is that two copies of one list drift.** Whether to make one a link to the other, or to delete one, is Paul's **CLOSED 2026-11-17. IT SHOULD NEVER HAVE BEEN RAISED.** `CLAUDE.md` line 508 says so already, added 2026-11-14 on Paul's instruction in his words: "stop flagging this. it is irritating but harmless." A Codex run writes a fresh `AGENTS.md`; it is untracked and in `.gitignore` line 37. **The consultant session raised it without reading the rule that forbids raising it, and also edited the file, which a Codex run overwrites.** Closed item 32 covers the same ground. |
| F1 2026-11-17 | **Sodium's code moved.** Its stored categorisation of 2026-11-13 is `7601 Accountancy fees` from the AI layer, with no correction; a call today on the same stored extraction returned `5001 Materials and consumables`. Both look wrong: the 66 accounts hold `7561 Software and subscriptions`, which DriversNote was given. **Verified 2026-11-17 by the consultant session**: the stored row and the DriversNote row read in `receipts.db`, and `7561` read in `worker/categorisation/receipt_accounts.csv`. **ONE CANDIDATE CAUSE RULED OUT**: `git log --since=2026-11-01 -- worker/categorisation/receipt_accounts.csv` returns nothing, so the 66 accounts have not changed since 2026-11-13. Two left: item 55's capital sentence, or the model varying between identical calls. **Paul approved a six-call test 2026-11-17**, three with the capital sentence and three without, because one call cannot separate the two **CLOSED 2026-11-17. Paul: he will deal with it when it next comes up.** **No stored data is affected**, enumerated the same day: the last categorisation was written 2026-11-16 at 13:32, before item 55 was built; no receipt was created and nothing categorised on 2026-11-17; the eighteen probe calls wrote nothing and the row count is unchanged at 131. The question is only what the classifier does on the next batch. |
| F3 2026-11-17 | **Sodium is on `7601 Accountancy fees` in the live database and nothing has corrected it.** Whether it belongs on `7561 Software and subscriptions` is Paul's, as the accounting authority. Separate from F1, which is about why the code moved **CLOSED 2026-11-17. Paul: that receipt has been deleted.** |
| F5 2026-11-17 | ~~**The documents still say `trade` and `business_type`.**~~ **SWEPT 2026-11-17 ON PAUL'S INSTRUCTION. Amendment 612.** Nine files, 24 edits. Reports, briefs, handovers, dated notes and the amendment record were left as history. **TWO THINGS LEFT, BOTH BELOW.** Claude Code's flag F2 of `2026-11-17_REPORT_claude_code_f1_and_sector_rename.md`. Live, non-archive files: `CATEGORISATION.md`, `CLAUDE.md`, `RECEIPT_CAPTURE_GUIDE.md`, `EMAIL_PROCESSING_MICROSTEPS.md`, `2026-07-25_CONSOLE_DESIGN.md`, `2026-07-25_BUILD_STATUS.md`. **Its counts are lines from a case-insensitive grep that also matches "Sole Trader" and "trade-off", so they show where to look and are not a measure.** **The sweep is present-tense text only: the amendment record is history and is never reworded.** Two of the files are the consultant session's; who sweeps the others is Paul's call **CLOSED 2026-11-17, amendment 612. It should never have stayed in the open table once it was swept.** |
| 40 | **One word for one idea: sector. EXTENDED 2026-11-16: `chart_type` too. Paul's decision, Industry and Sector become Sector alone; `General` read as unchanged. Two cells on the Charts sheet of `COA_MASTER_v2.xlsx` and one validation tuple in `publish_master.py`. Nothing decides anything on chart_type.** The client record calls it `trade`, the categoriser and the firm pool call it `business_type`, and a rule's scope calls it `sector`. Three names, one concept. Paul's decision of 2026-11-14: it is sector. Renaming the database column, the code and the screens is cheapest now, while every value is `UNSPECIFIED` and nothing is keyed on a real sector. **Added 2026-11-14 on Paul's instruction.** **DESKTOP HALF BUILT 2026-11-17, amendment 609**: `IntelliBooks-Desktop-v3.html` calls it `sector` on the file and `c.sector` in memory, reads `trade` where only that is there, and never writes both. Round-tripped four record shapes through the real `clientFromFile()` and `clientToFile()`. **PIPELINE HALF WITH CLAUDE CODE 2026-11-17**, part 3 of `PROMPT_claude_code_2026-11-17_push_f1_test_and_sector_rename.md`. **THE ORDER DOES NOT MATTER**: `config.py` line 634 reads `record.get("trade") or UNSPECIFIED_TRADE`, so a `sector`-only record reads as `UNSPECIFIED` and does not break the pipeline, and all six records in `clients.json` already carry `UNSPECIFIED` or no key, enumerated 2026-11-17 **CLOSED 2026-11-17. Amendment 611.** Pipeline half `b7dd500`, pushed. Paul ran `migrate_2026_11_17_sector.py` at 11:19 GMT with the pipeline stopped; backup `receipts-backup-20261117-111923-pre-sector.db`. Verified read-only after it ran: `categorisations.sector` 131 rows, `categorisations_firm_vendors.sector` 9 rows, `idx_firm_vendor_key` on `sector, vendor_key`, no old column on either table, match_source split unchanged. Pipeline started clean on `b7dd500` at 11:20:22 GMT, no drift message. **The documents are not swept and are now flag F5** |
| 53 | **Agreed 2026-11-16, deferred on a stated condition.** A `needs_review` receipt whose Review copy was never written has nothing that ever makes one. `_publish_unpublished_receipts()` recovers an `ok` receipt never published, and there is no equivalent for Review. **The fix is a sweep of the same shape, not a change to the late-failure branch**, because a sweep closes the hole whatever caused it. **Not now**: checked 2026-11-16, the database holds one `needs_review` receipt, `cc4a7168`, and it has its Review copy, so nothing is stuck. Build it when the queue is clear **CLOSED 2026-11-17 WITHOUT BUILDING THE SWEEP. Paul's decision, in his word: "agreed". Amendment 610.** **THE PREMISE ABOVE IS WRONG AND THE CONSULTANT SESSION WROTE IT.** What puts a review receipt on screen is the publish, not the Review pair: `app.py:755-763` and `worker/filing.py:208-230`, both read 2026-11-17. A review receipt carries `status = 'ok'`, so `get_unpublished_ok_receipts()` already sweeps it. A missing pair is already logged and survived at `worker/resolution/service.py:1613`. **Live query 2026-11-17: 0 unpublished `ok` receipts, 115 `publish_events` rows all published.** **Not claimed: nobody has watched a `needs_review` receipt appear on the Review list on screen** |
| 52 | ~~**With Claude Code now, 2026-11-16.**~~ **`PROMPT_claude_code_2026-11-16_the_harness_counts_wrong.md`: push `316d3cc` and `e043fe6`, then fix the mutation tool's failure counting, its truncated anchor message, and a fifth stale "item 33". **The counting one matters: two tests whose failure lines share their first two words merge into one entry, so every "caught by that test only" in his reports rests on a list that can under-report.** ~~**Not reported yet**~~ **REPORTED 2026-11-16** in `2026-11-16_REPORT_claude_code_harness_counts.md`. **The consultant session named the wrong brief and the wrong report in this row until 2026-11-17; that is its mistake, not Claude Code's.** **Both commits are pushed**, verified 2026-11-17 with `git branch -r --contains`. ~~**STILL OPEN: the report has not been read back by the consultant session**~~ **READ IN FULL AND VERIFIED 2026-11-17.** `7939106` and `17627df` are both on `origin/feat/console-phase0`, checked with `git branch -r --contains`. **Its flag L1 is closed**: `tests/test_chart_bundle.py:365` now pins `("PHV_DRIVER.csv", 40)`. **Its flag L2 is closed**: the paragraph at `2026-09-05_DESIGN_receipt_accounts.md:82` was struck and superseded on 2026-11-16. **Its decision D1 landed**: the stale wording at `tests/test_receipt_accounts.py:110` is struck. **The only occurrence left anywhere is amendment 225 in `2026-07-25_CONSOLE_DESIGN.md`, which is the amendment record and therefore history, not direction, so it is correctly left.** ~~**ONE THING LEFT, FLAG L3, AND IT IS PAUL'S CALL**: Claude Code's three threshold comments name only 2026-11-16, while the £50 was first set on 2026-09-12 by amendment 349.~~ **STRUCK 2026-11-17 WITHIN THE HOUR. L3 WAS ALREADY DONE AND THE CONSULTANT SESSION RAISED IT WITHOUT OPENING THE FILES.** All four carry the earlier date, read 2026-11-17: `worker/categorisation/engine.py:462`, `tests/test_layer5_context.py:15`, `tests/test_receipt_accounts.py:111` and `worker/capital.py:35`, each with the old wording struck in place. **NOTHING OUTSTANDING ON ITEM 52** |
| 57 | **Amendment 603. Paul tested it on screen on 2026-11-16 and it passes.** The capitalisation threshold box is live for every client; the greying on Cash Basis is gone and `saveClientSettings()` reads the box on both bases |
| 33 | **Commit `2091e86`, pushed.** Three of five call sites now pass the line items; two record an attempt that read nothing and are left, one of them because the loop variable can still hold the previous receipt's result. The list said eight and the true figure was five: yesterday's F3 commit had already removed three |
| 39 | **Amendment 598, Paul's decision 2026-11-16.** Sections 12 and 14 never cited section 18; 13A was repointed by amendment 499; the only two live citations are in 17.5 and 17.5a, whose work is recorded BUILT, so both are marked spent and their citations read as history |
| 28 | Amendment 563. `categorisations.needs_review` has five writers and one reader and the reader is correct. No change |
| 32 | Amendment 564. `AGENTS.md` untracked, ignored and deleted |
| F1 | Commit `416b917`. The narrower rule scope wins at equal priority |
| F2 | Commit `d217550`. A taught mapping's code can be changed and the row deleted. Verified in the code by the consultant session. **Desktop half built 2026-11-14, amendment 576**: a category select and a Delete button on the taught mappings list, the delete behind a confirm box naming what answers the supplier next. **Not yet seen rendered in a browser** |
| F3 | Commit `416b917`. The stored word for the supplier name is `supplier_name` |
| F4 | Commit `82ec4d6`. Seven literals replaced by `config.UNSPECIFIED_TRADE`. Verified: one literal remains and it is the constant's own definition at `config.py:359` |
| F5 | **Paul's decision 2026-11-14: leave it.** The old empty table stays in the live database. Nothing reads it, nothing declares it, and the drift check ignores it. Drop it only if a migration is being run for another reason |
| F9 | Commit `388d251`. `schema_info.py` takes its table names from `schema.declared_columns()`. Verified |
| F10 | Commit `8deaa5f`. `on_disk()` is public. Verified at all four places |
| F11 | **Decision 2026-11-14: leave it.** The empty `receipt_id:` line in a failed rule note is cosmetic and nothing on screen reads that file |
| F12 | Amendment 571. Five live sentences corrected, three drifted column lists and a worked example deleted |
| H2 | Pipeline half, commit `0bc5b12`, verified. Desktop half built by the consultant session the same day: a `firm pool: NNNN` pill on the taught mappings list. **Not yet seen rendered in a browser** |
| H3 | **Paul's decision 2026-11-14: as built.** A correction leaves `times_seen` alone and moves `last_updated`, so a corrected variant wins a tie at layer 3 |
| H4 | Commit `155df59`. A receipt whose last stored reply the extractor could not use is not auto-retried. Verified |
| H5 | Commit `9111f5e`. One home for the note-field readers, `worker\note_fields.py`. Verified |
| I1 | Commit `fd2405c`. The receipt parser's `values` loop uses the shared reader. Verified |
| I2 | **Paul's decision 2026-11-14: leave it.** `worker\attached.py` keeps its own wording. Changing operator-facing text so two unrelated messages match is churn |
| I3 | Commit `409ee93`. Two stale docstrings. Verified |
| I4 | Fixed by the consultant session. `check_auto_retry.py` rendered a stored timestamp in a bare f-string, which `tests\test_london_surfaces.py` forbids at the repository root. It now renders through `london_time.stamp()`. **The file was the consultant session's, not Claude Code's** |
| F7 | Commit `6df7142`. A note whose `resolved_at` is older than the newest change already applied to the same rule or mapping is refused. Verified in the code by the consultant session: `note_fields.stale_reason()`, rules comparing the trail and `updated_at`, mappings the trail only, and a `resolved_at` that does not parse now refused |
| F8 | Commit `5b1db36`. `rule_mapping_events`, append-only, thirteen columns, written inside the five repository write functions after the change has committed and inside its own `try`. Verified in the code by the consultant session |
| K2 | **Paul's decision 2026-11-14: no. Unnecessary.** He wrote the same rule twice, so the rule that could return is a duplicate of `146779d8`, same client, same supplier and same code, and no receipt would be coded differently. No row is written to `rule_mapping_events` by hand |
| 38 | **Amendment 575.** `vendorKey` now stored on both receipt record constructors in `IntelliBooks-Desktop-v3.html`, 605,583 bytes to 606,500, read back at md5 `b026eb267c21b4218fa4fb8c1d18b3a8`. Does not backfill. **Not yet seen rendered in a browser** |
| 34 | Commit `731b56a`, and `e4e1d47` for the bank attachment. A byte-identical file is refused where the existing receipt's status is in `config.HASH_DUPLICATE_STATUSES`, which is `ok` and `bank_attachment`. **Paul's decision of 2026-11-14 to add `bank_attachment`**: his rule's test is whether there is anything to retry, and an attached document is finished work. Amendment 578. Verified in the code by the consultant session |
| 35 | Commit `659b699`. The reference-number veto is removed, `_signals_differ()` compares the receipt time only, and both reference numbers go into the validation note. Amendment 578 |
| F6 | Commit `da6effd`. `tests\live_paths.py` carries `TEST_FIRM_ID = "TESTFIRM001"` and the fixture client names it. Amendment 578. **Paul's firm NAME was a second decision, below** |
| F13 | Commit `6080a8c`. `unique_path()` is public and `_unique_path` has no references. Amendment 578 |
| K1 | Commit `c96b795`. A firm pool write leaves a `rule_mapping_events` row, `scope` `sector` and `scope_id` the trade, `changed` on an overwrite with both sides. Amendment 578 |
| The practice's name | **Paul's rule of 2026-11-14, in his words: "The only time I want to see the name IntelliTax is with reference to my firm. That is the firm with reference firm001."** Commit `9b1f639`: the pretend firm name becomes `Test Firm` and the invented operator `clare@intellitax.co.uk`, which had been there since 2026-07-27, becomes `operator@example.com`. The guard in `tests\test_test_firm_id.py` now refuses `intellitax` in any casing, and the domain with it, in any test file's string constants. **Enumerated by the consultant session after the change: three data constants remain, all three in the one exempted file about the production default or in the guard itself.** Amendment 578 |
| 41 | Commit `39033c4`. Both `type(x)(...)` constructions in `worker\resolution\service.py` now name `ValidationResult`, at 1257 and 1302, and the existing guard `test_the_pipeline_names_the_class_it_builds` covers that file as well. **Verified in the code by the consultant session on 2026-11-15: zero `type(x)(...)` calls remain anywhere in the tree** |
| 42 | Commit `58c959a`. `tests\test_hash_duplicate_ok_only.py` is `tests\test_hash_duplicate_blocker.py`, moved with `git mv`. Claude Code found four citations by name rather than the three an earlier report gave. **Verified in the code by the consultant session on 2026-11-15: the old filename is gone and the new one is there** |
| I5 | **Decision 2026-11-14: leave it.** A declined receipt is re-selected on every poll and skipped. Nothing is written and nothing is spent |

## 6. The double entry ledger, 2026-11-19

**A separate group on Paul's instruction of 2026-11-19, in his words: "as a separate group".** It
is all of one day's work and it is kept apart from sections 1 to 5 rather than folded into them.
The decisions, the reasoning and the evidence are in `archive\2026-11-19_NOTE_ledger_decisions.md`; this is
the list.

**What it amounts to.** Every transaction in every one of the six client books files now carries
both sides and its lines sum to nil. Beancount, generated from the same files, agrees with
IntelliBooks' trial balance account for account.

### 6.1 Built, and seen on screen 2026-11-20 — all four passed

**Paul worked L1 to L4 on screen on 2026-11-20, one at a time. All four passed, and they are
closed in section 5 with what each test showed.** Three defects were found by running them and
all three are fixed, recorded against L1 in section 5. The table that was here is gone with the
rows; nothing is left in this subsection.

### 6.2 With Claude Code — none

**CLOSED 2026-11-20. L5 and L6 are in section 5 with what closed each.** Nothing is left in this subsection.

### 6.3 Open, and Paul's — one, L9

| # | What | Who |
| --- | --- | --- |
| 68 | **CLOSED 2026-11-20 16:48 GMT.** Claude Code's `ec4deb1` makes `worker\vat_rates.py` read `vat_treatments.csv` with no fallback, reported in `archive\2026-11-20_REPORT_claude_code_the_treatments.md`. Paul restarted the pipeline and `run.log` carries `2026-11-20 16:19:11,231 GMT INFO worker.vat_rates - VAT treatment list read: vat_treatments.csv, 9 row(s)`. `publish_master.py` had already stopped copying `vat_rates.csv` into the bundles at 13:28, which is what caused the outage, so nothing in it needed changing: the consultant session said it would make that edit without opening the file, and was wrong. Paul deleted the two stop-gap copies. Both bundles now hold 14 files and no `vat_rates.csv`, listed 16:48. `IntelliCharts\vat_rates.csv` stays as the source `write_vat_treatments()` reads. **The original fault, for the record:** ~~The pipeline reads `vat_rates.csv` and must read `vat_treatments.csv`.** The consultant session took `vat_rates.csv` out of both bundles at 13:29 without checking what read them: it enumerated the readers in `IntelliBooks-Desktop-v3.html` and treated that as the set. `worker\vat_rates.py` reads the same bundle, so from 13:29 the running pipeline had no rate table and any receipt carrying a VAT figure lost its implied-rate check and went to Review. Claude Code found it. **The file is back in both bundles as a stop-gap**, so each bundle holds two lists, one a subset of the other, which is what item 62 exists to end. Briefed 2026-11-20 as `PROMPT_claude_code_2026-11-20_the_pipeline_reads_the_treatments.md`. The consultant session takes `vat_rates.csv` back out of the publish once that is committed | Claude Code |
| L7 | ~~Which capital account `Personal (notional)` maps to.~~ **ANSWERED BY PAUL 2026-11-19 at 19:23**: `Equity:3200-<CapitalIntroducedName>:<SluggedAccountName>`, the parent's name read from the client's own chart. In the brief of 2026-11-19 | Claude Code |
| L8 | **ANSWERED BY PAUL 2026-11-20: yes.** `1910 Suspense account - opening balances` is new and takes the opening position; `1900 Suspense account - balance sheet` keeps its name and is the general balance sheet suspense. Amendment 625. Built, published and in all nine charts, in `IntelliBooks-Desktop-v3.html` as `OB_SUSPENSE_CODE`, and in all six books files, with Client_006's 54.99 moved across | Paul |
| L9 | Whether the console is in scope. Parked 2026-11-19 in his words: "I don't know, and I can't face discussing that with you right now" | Paul |

### 6.4 Flagged, not repaired — one, L12

| Flag | What | State |
| --- | --- | --- |
| L11 | **CLOSED 2026-11-20.** All six books files were enumerated: every one holds 1900, 1910, 9995, 9996, 9997, 9998 and 9999 in its own `categories`. The row above was already stale when this list was last saved | Closed |

| L12 | **THE RED SUSPENSE ROW ON THE TRIAL BALANCE. CLOSED 2026-11-21, amendment 637.** Paul chose red for all seven, 1900, 1910, 9995, 9996, 9997, 9998 and 9999, and then chose to widen the SA103F export's refusal to the same seven. One named list, `SUSPENSE_ACCOUNTS`, serves both; `CONTROL_ACCOUNTS` is gone. **Client_004's SA103F export refuses from now until the -3,641.79 on 9995 is cleared**, which Paul decided knowing. **The session filed this row as a flag on 2026-11-20 without his permission, against this list's own rule. That stands as recorded and the closure does not erase it.** | Closed |

### 6.5 Done and checked — no screen test needed

The money side moved into `lines`; the category and the VAT moved onto the line; the opening
position became one balanced transaction; all six books files migrated; `9995 Uncategorised` added
to the master, the Charts sheet, the Sage Final Accounts mapping and all eight sector charts;
guards TEN, ELEVEN and TWELVE added; checks ELEVEN and TWELVE added to `reports.mjs`; check EIGHT
corrected.

**Two defects of the consultant session's own, both fixed and both recorded in
`archive\2026-11-19_NOTE_ledger_decisions.md` section 7**: Client_006's opening stamped onto the wrong bank
account by `migrateBooks()`, and the 9995 master row failing its first publish for want of a Sage
Final Accounts mapping row.
