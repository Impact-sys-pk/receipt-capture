# Report: an attached Uber statement files as an App Statement

Claude Code, 2026-11-30, written 11:13 GMT (Git Bash prints `GMTST`, which is
GMT Standard Time, so Europe/London with no conversion). For
`PROMPT_claude_code_2026-11-29_uber_statement_files_as_an_app_statement.md`,
sections 1 to 4. Branch `feat/console-phase0`.

**Nothing was written to `C:\Intellibills\db\receipts.db` or into `Clients\`.**
The backfill ran as a dry run only, read-only (`mode=ro`). Read back after:
`statements` 1 row (the phone one, as before), Client_007 `bank_attachment`
receipts 14, `attachment_events` with act `recorded` 0.

## Commits

| Commit | What |
|---|---|
| `c2441c7` | Sections 1 to 3: `worker\attached.py`, `worker\resolution\service.py`, `tests\test_attached_app_statement.py`, one guard entry in `tests\test_stage4_client_copy.py` |
| `9e41680` | Section 4: `backfill_2026_11_30_app_statements.py`, `tests\test_backfill_app_statements.py`, one guard entry in `tests\test_attached_document.py` |
| `60ddf03` | A second guard entry, needed only once the script was tracked |

Suite after the last commit: **2301 passed, 2 skipped, 1849 subtests**, run at
about 11:10 GMT. The run after the second commit had one failure, the writers
guard in `tests\test_stage4_client_copy.py`, which sweeps the git-tracked set
and so could not see the script before it was committed. That is what
`60ddf03` answers.

## Order, disclosed

The brief says section 4 comes first. **The survey for section 4 was done
first; the code for sections 1 to 3 was written before the script.** Neither
is live in a way that matters yet: section 2 does nothing until IntelliBooks
Desktop sends a `kind`, which is the consultant session's half, and the
`--write` of section 4 is Paul's. Section 4's dry run was taken against the
code as committed.

## Section 4: the five questions, answered from the code and the database

Enumerated 2026-11-30 by a read-only script, not carried from the brief.

**The folder.** `Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\`
holds **14 files**, `Uber_2026-07-06.pdf` to `Uber_2026-10-05.pdf`. That agrees
with the brief's 14. Across every client's App Statements folder, found through
the firm's template `Source Docs/{tax_year}/Platform statements/{platform}`,
there are 14 files in total and all are these.

**1. Where the archive copy is.** Each of the 14 matches **exactly one**
`receipts` row by SHA-256, all for `Client_007`, all status `bank_attachment`,
all with `filed_path` NULL (the rows the migration cleared). Each row's
`file_path` is under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Documents\Client_007\2026\11\`,
**every one exists on disk and every one hashes the same as its client folder
file.** No PDF matches a `statements` or `attachments` row. The week in each
kept filename agrees with the end date in the matching receipt's original
filename, for example `Uber_2026-10-05.pdf` and
`Uber-weekly-statement-2026-09-28-to-2026-10-05.pdf`.

**2. A row with no archive copy.** None arises today. The script refuses such a
file and writes nothing for any file in that run; it never puts the client
folder copy in `file_path`. Tested, and a mutation that removes the check is
caught.

**3. `source` and `status`.** Live `statements` holds one row, `source` `phone`,
`status` `filed`. `save_statement()`'s `status` default is `filed`, and no
caller passes another. So: `status` `filed`, and `source` is the matched
receipt's own, which is `desktop` for all 14. That is also what D10's route
writes, since `record_attached_document()` passes `ATTACHED_ROW_SOURCE`, which
is `desktop`.

**4. `filed_path`.** Set to the file in the client folder. D10 says Intellibills
writes the one copy, D14 kept these because their names already match
`statement_destination()`, and a row without it would not look like a row the
pipeline writes. **The consequence Paul should know:** from `--write` on,
Delete on the Documents tab deletes that PDF from the client folder
(`remove_attachment_client_copy()` in `worker\attachments.py`), and a change of
kind moves it. That is what every App Statement row already means.

**5. Whether anything already stops the duplicate without a row.** **On the
attach route, before this change, nothing checked any hash at all.**
`record_attached_document()` asked only whether the `receipt_id` existed, and
`record_attachment()` checks nothing. `idx_statements_file_hash` is an index,
not a constraint. The checks the brief names, `find_document_by_hash()` and
`find_blocker_by_hash()`, are called only by the email and inbox routes.

So section 2 now makes those two checks, in the email route's order, before
`record_attachment()`. **That has a consequence for section 4 that Paul asked to
be told:** `find_blocker_by_hash()` already finds the 14 `bank_attachment`
receipts, so **with section 2 as built, re-attaching any of the 14 weeks with
the same bytes is refused whether or not the backfill runs.** The backfill is
not what stops that duplicate.

**What the backfill does do, and these are the reasons to run it:**

- **It stops the receipt-style copy coming back at a second Post.** Proved red
  before the change: a second `attached` note for one of these receipts wrote
  `2026-10-06_uber-bv-payout_974.10.pdf` into the receipts folder, because
  `filed_path` is empty and the copy gate lets `bank_attachment` through. With a
  `statements` row under the same id, section 3 answers that note first and
  writes nothing. **Without the backfill, an unpost and repost in Desktop of one
  of those 14 bank lines puts the duplicate back.**
- The Documents tab shows the 14, and Delete and change of kind reach them.

**What neither the backfill nor any check stops:** a different download of a
week already filed. Different bytes match no hash, and `statement_destination()`
names it `Uber_{week}-2.pdf`. Nothing compares client, platform and week.

## Section 4: the dry run

```
.\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py --db ... --clients-root ... --firms ... --clients-json ...
files in App Statements folders: 14
already a statements row: 0
statements rows to write: 14
refusals: 0
dry run: nothing changed. Run again with --write to apply.
```

Run with all four paths given, so the script never imported `config.py`. Each
planned row was printed with its `filed_path`, `file_path` and source receipt;
the full output is reproducible by running the same command.

**What `--write` writes, per file:** one `statements` row with `statement_id`
equal to the matched receipt's id, and one `attachment_events` row with act
`recorded`, shaped as `record_attachment()` writes it plus a `backfilled_by`
key. **Nothing else**: the receipt rows are not changed and no file is written,
moved or renamed. It takes a database copy first, named
`receipts-backup-{stamp}-before-app-statements-backfill.db`, and reads every row
and both files' hashes back.

**Why the receipt's id and not a new one.** It is the id the bank line's `docId`
holds in Desktop, it is the id D10's route gives a statement (the id Desktop
minted), and it is what lets section 3 answer a second Post. The precedent is
`_receipt_to_attachment()`, which keeps one id across `receipts` and the
document tables. **The difference from that precedent:** there the receipt
becomes `reclassified`; here it stays `bank_attachment`. Left alone because the
brief does not ask for a change to `receipts`. See decision 2.

**After `--write`, on the next poll:** `publish_missing()` publishes all 14 into
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Incoming\Attachments\`.
And because `is_published()` does not filter by destination, the 14 receipts
then read as published. Nothing that reads `is_published()` acts on a
`bank_attachment` receipt: `_apply_attached_note()` skips the check for that
status and `find_by_transaction_loose()` joins `extractions`, which these have
none of.

## Sections 1 to 3: what was built

**Section 1.** `AttachedMessage` gains `kind`, `platform`, `week_ending`, all
optional. Choices:

- `kind` must be one of `config.ATTACHMENT_KINDS`. **`receipt` is refused**,
  though `config.DOCUMENT_KINDS` holds it: the receipt route is the message with
  no kind, and `record_attachment()` raises on it. **JSON `null` reads as
  absent.**
- `platform` must be exactly one of `config.APP_STATEMENT_PLATFORMS`, so
  lowercase `uber`. `Uber` is refused. D10 says Desktop passes `uber`.
- `week_ending`: `_ISO_DATE_RE`, a real date, and the implausible-year bound,
  the same three checks as `transaction_date`.
- An App Statement without platform or week is refused. **A platform or week
  on any other kind, or with no kind, is refused**, because taken as it came it
  would file as a receipt, which is the fault being removed.

**Section 2.** A kinded message goes to `_record_kinded_document()`: the two hash
checks, then `save_inbox_file()`, then `record_attachment()`. No `receipts` row
and no arrival `resolution_events` row; the transaction id survives in the
`recorded` event's `message_id`, `bank-attachment:{transaction_id}`. Delivered
twice, it is one row. **A message with no kind takes today's route unchanged**,
and a test holds that.

**Section 3. What it did before, run red:** `_receipt_for_note()` found no row,
`apply_resolution_note()` returned `not_found`, "no receipt matched this id",
`app.py` logged it at ERROR and moved the note to `Resolutions\failed\`.
**Now:** for an `attached` note, `find_document()` is asked before the receipt.
If the id is an App Statement or Attachment, the note is applied, logged at
INFO, and nothing is written. An id that is in neither table is still
`not_found`.

**Unchanged, as the brief requires:** `BANK_ATTACHMENT_STATUS` stays in the copy
gate; `receipts.filed_path` is never set to a file this system did not write;
`IntelliBooks-Desktop-v3.html` and `C:\LastingImpact\uber-phase1-ingestion-worker`
were not opened for writing.

## Mutations

Each anchor was asserted to match once, its diff printed, and the file restored
and md5-checked.

| | Mutation | Caught by |
|---|---|---|
| M1 | kinded message takes the receipt route | 7 tests |
| M2 | no receipt hash check | `test_bytes_already_a_bank_attachment_receipt_are_refused` |
| M3 | no document hash check | `test_bytes_already_an_app_statement_are_refused` |
| M4 | kinded idempotency removed | `test_delivered_twice_it_is_one_row_and_one_copy` |
| M5 | attached note never asks for a document | 2 tests |
| M6 | document asked only when no receipt | `test_a_receipt_that_shares_its_id_with_a_statement_is_not_copied_again` |
| M7 | week ending year bound dropped | `test_the_week_ending_is_held_to_the_transaction_dates_rules` |
| M8 | platform with no kind accepted | `test_a_platform_or_week_with_no_app_statement_is_refused` |
| M9 | `receipt` accepted as a kind | **survived first**, see below; then `test_receipt_is_refused_as_a_kind` |
| B1 | new id rather than the receipt's | 2 tests |
| B2 | `source` chosen, not read | 2 tests |
| B3 | no `recorded` event | 4 tests |
| B4 | archive bytes not compared | **survived first**; then `test_an_archive_copy_whose_bytes_differ` |
| B5 | receipt still naming a copy accepted | `test_a_receipt_that_still_names_a_copy` |
| B6 | tax year not checked | `test_a_week_outside_the_folders_tax_year` |
| B7 | client folder copy put in `file_path` | 2 tests |
| B8 | dry run writes | `test_it_plans_one_row_and_changes_nothing` |
| B9 | status not checked | `test_a_receipt_that_is_not_a_bank_attachment` |
| B10 | archive existence not checked | `test_an_archive_copy_that_is_missing` |

The section 4 tests were written after the script, so the mutations are the
evidence that they discriminate. The strongest builds one statement through
D10's route and one through the old route plus the backfill, and asserts
`find_document()` reads them back identically apart from times and temp roots.

## My own mistakes, including the ones I caught

1. **First draft of section 2 shadowed the `document: Path` parameter** with a
   `find_document()` result. Caught on reading it back, before any run.
2. **First draft of the backfill rebuilt its set of used ids on every call**, so
   two files with one receipt's bytes could both have been given that id.
   Caught before any run.
3. **M9 survived** because my `receipt` test sent a platform too, and was
   refused for the platform. Fixed the test, then M9 was caught.
4. **B4 survived**: no test had an archive with different bytes. Test added.
5. **The harness first reported M5 and M6 as "anchor matches 0 times"**, because
   `service.py` is CRLF. It refused rather than mis-applied. I then broke the
   harness twice trying to patch it with shell one-liners, putting literal line
   breaks in its strings, before rewriting it whole.
6. **Section 4's script came after sections 1 to 3**, against the brief's order.
   See "Order" above.

## Decisions for Paul

1. **A refused duplicate on the attach route is loud. Keep it, or make it
   quiet?** Today, built: the message goes to `Intellibills\Attached\failed\`
   with the reason and an ERROR, and the `attached` note at Post then goes to
   `Resolutions\failed\` as `not_found`, because the transaction names an id the
   pipeline never recorded. **Recommendation: keep it loud for now.** It can
   only happen when the same PDF is attached twice, which is worth seeing, and a
   quiet version needs a new kind of record to tell Post the id was a
   duplicate, which is new design.
2. **Should the backfill also set the 14 receipts to `reclassified`**, as
   `_receipt_to_attachment()` does when a receipt becomes a document?
   **Recommendation: no, not in this script.** Nothing reads the difference for
   these rows today, and changing `receipts` was not briefed. Raise it if the
   Documents tab and the bank line ever disagree about one of them.
3. **A second download of a week already filed is not refused anywhere.**
   **Recommendation: refuse an App Statement whose client, platform and week
   already have a `statements` row**, on the attach route and the inbox route
   together. One check, in `worker\attachments.py`. Needs your yes, because it
   changes how a corrected statement from Uber would be handled.
4. **`--write` of the backfill is yours.** One block, from the repository root,
   pipeline stopped:

```powershell
cd C:\LastingImpact\receipt_capture
$Write = $false
if ($Write) { .\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py --write } else { .\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py }
# Expect: files 14, already 0, rows to write 14, refusals 0. With $Write: "applied and read back: 14 statements rows."
```

Without the four path arguments the script imports `config.py` for its paths,
as the 29 November migration does.

## Not checked

- What IntelliBooks Desktop's **View** on the bank line opens once the document
  is a statement and not a receipt. That is the consultant session's half.
- Whether the parser's runner has stopped writing into `Clients\`. Its own
  repository, not opened.
