# Report: client folders become a firm setting, and the migration

Written 2026-11-29, 20:05 GMT (Europe/London, read off the Git Bash clock,
which printed `GMTST`), by Claude Code, from
`PROMPT_claude_code_2026-11-29_client_folders_and_migration.md` and decisions
D2, D3, D5, D6, D7, D11, D13 and D14 of
`2026-11-29_NOTE_client_folder_structure.md`.

## 0. What was and was not done

- **Both halves are built and tested. Nothing is committed.** This was not an
  AUTOMATIC task. The working tree already held the uncommitted step 10br work
  (attachments stage one) when I started, and these changes sit on top of it,
  in some of the same files.
- **`--write` was not run.** The dry run was run once against the live
  database, opened read-only, and the live client folders. It **refused**, on
  24 rows, and changed nothing. Section 5.
- **`IntelliBooks-Desktop-v3.html` was not changed.** I read it once, for
  `ATTACHMENT_PLATFORM_LABEL`.
- **The live `firms.json` was not changed.** It has no `client_folders` block
  today. The dry run used a copy in my scratchpad with the block added:
  `C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\41825c2d-bfdb-4900-89a7-24de954b4789\scratchpad\firms_with_client_folders.json`.
- **Suite: 2238 passed, 2 skipped, 1766 subtests**, at 20:03 GMT. I could not
  take a clean "before" figure for my change alone, because it is mixed with
  the uncommitted step 10br work.

## 1. What changed, file by file

| File | Change |
|---|---|
| `worker\client_folder_template.py` (new) | The seven keys, three tokens, token rules per key, the platform display map, the parser for one value and for the block, and `render()`. **Imports nothing from the repository**, so the migration can read a `firms.json` that `import config` would refuse. |
| `config.py` | Six folder-name constants **deleted**: `CLIENT_INTELLIBOOKS_FOLDER_NAME`, `CLIENT_RECEIPTS_FOLDER_NAME`, `CLIENT_APP_STATEMENTS_FOLDER_NAME`, `CLIENT_STATEMENTS_FOLDER_NAME_BEFORE_10BR`, `CLIENT_BANK_STATEMENTS_FOLDER_NAME`, `CLIENT_OTHER_ATTACHMENTS_FOLDER_NAME`. New `CLIENT_FOLDERS_FIELD`, `_client_folders()` and `CLIENT_FOLDERS = _client_folders(FIRMS)`, beside `CLIENT_COPY_TRIGGER`. `ATTACHMENT_CLIENT_FOLDERS` now maps a kind to a setting key. Refuses, never defaults. |
| `worker\filing.py` | `get_client_directory()` returns `Clients\{name}` with **no `IntelliBooks` level**. New `client_subfolder(name, key, tax_year=, platform=)`. `statement_destination()` and `attachment_destination()` compose through it; the statement filename takes `platform_label()`. |
| `worker\client_copy.py` | `write_client_copy()` composes through `client_subfolder()`. **The delivery log base was `get_client_directory(...).parent`**, "one level above the IntelliBooks folder". With that level gone, `.parent` would be the client **top** folder and every `document_path` would start with the client's name. Now `get_client_directory(...)`. Mutation M12 shows `tests\test_delivery_log.py` catches the old form. |
| `worker\attachments.py` | Docstrings only. `_client_copy()` is unchanged in code but its value changes: section 6, item 4. |
| `capture_report.py` | `CLIENT_REPORTS_FOLDER_NAME = "Reports"` deleted. `output_dir_for()` returns `client_subfolder(name, "capture_reports")`. |
| `worker\client_folders_guard.py` (new) | The start guard. Section 3. |
| `app.py` | `main()` calls `client_folders_guard.check()` after the schema drift check and before `acquire_lock()`, and returns on a refusal, the drift check's own shape. |
| `migrate_2026_11_29_client_folders.py` (new) | Half two. Section 4. |
| `tests\test_client_folders.py` (new) | 42 tests: the reader, the composition, the guard, the migration. |
| `tests\live_paths.py` | The fixture firm record carries a `client_folders` block whose every value differs from the live one and from the old layout, so a test passing proves the setting is read. |
| 16 other test files | Old `IntelliBooks\Receipts` and lowercase `uber` expectations rewritten as the fixture's literal values, not through `client_subfolder()`, so they check the composition rather than repeat it. Four tests that build their own firm record got the block, as each earlier required field did. `tests\test_stage4_client_copy.py`: see section 7, item 2. |

## 2. The setting's contract, for the Firm Settings card

**The brief fixed no key names, and two sessions are building the two halves
in parallel.** I chose them. The card must write exactly these, or the
pipeline will not start. Values use `\` or `/`.

```json
"client_folders": {
  "receipts":          "Source Docs\\{tax_year}\\Receipts",
  "app_statements":    "Source Docs\\{tax_year}\\Platform statements\\{platform}",
  "bank_statements":   "Source Docs\\Bank Statements",
  "other_attachments": "Source Docs\\Other Attachments",
  "capture_reports":   "Capture Reports",
  "hmrc_summaries":    "Workings\\{tax_year}\\HMRC Summaries",
  "handover_pack":     "Handover Pack\\{pack_date}"
}
```

What the reader refuses, each with a test:

- the block missing, a key missing, or **a key it does not know**;
- a value with a drive or leading separator, an empty, `.`, `..`, padded or
  dot-ended segment, or a character Windows refuses;
- `receipts` or `hmrc_summaries` without `{tax_year}`; `app_statements`
  without both `{tax_year}` and `{platform}`; `handover_pack` without
  `{pack_date}`;
- any token on `bank_statements`, `other_attachments` or `capture_reports`,
  per D3 as amended and D7;
- a token that is not one of the three.

**Where `{tax_year}` sits is not checked**, per D6. A test drives four positions.

**Two choices of mine that Paul or the consultant may want to reverse:**

- **`{pack_date}` is a third token.** The brief names two, `{tax_year}` and
  `{platform}`. D5's own table writes `Handover Pack\{pack date}\`, so I
  accepted it on `handover_pack` only and made it required there. The pipeline
  never fills it.
- **An unknown key refuses.** A typo such as `reciepts` would also leave
  `receipts` missing and refuse anyway; the extra refusal stops a key that
  silently does nothing.

## 3. The guard, and its two classes

**Pipeline-owned, refuses the start**: `receipts`, `app_statements`,
`bank_statements`, `other_attachments`. **Never refuses**: `hmrc_summaries`,
`handover_pack` and `capture_reports`.

The record is `C:\Intellibills\db\client_folders_filed_under.json`, beside the
database, composed from `config.DB_PATH` at call time. It holds the four
pipeline-owned templates only. Written by two things: the migration on
`--write`, after reading everything back, and the pipeline at start **only**
when there is no record and no stored `filed_path` in any of the three tables.
**No record and any stored path refuses**, naming the migration, so the first
start after this change refuses until the migration has run. An unreadable
record refuses and is not overwritten.

**Capture Reports, which the brief asked me to find out.** `capture_report.py`
stores its output path nowhere. `main()` opens the database through
`open_read_only()`, and its only outputs are `written.write_text(...)` and the
screen. So it belongs with the non-refusing class: a changed template strands
old reports in the old folder and breaks nothing.

**What Desktop needs to read to raise its Settings page warning.** I recommend
it reads **nothing new**. The Firm Settings card is the only writer of the
block, so it can compare `hmrc_summaries` and `handover_pack` against the value
it loaded and warn at Save. The same comparison on the four pipeline-owned keys
can say that the pipeline will refuse to start until the migration runs.
Reading my record file would need Desktop to reach `C:\Intellibills\db\`, which
I have not checked it can do.

## 4. The migration

Shape of `migrate_2026_11_27_app_statements_folder.py`: dry run by default,
`--write` required, a database copy taken first, refuse rather than guess, read
back after. `--db`, `--clients-root` and `--firms` together make it import
nothing from `config`. Without them it imports `config`, which refuses until
the block is in `firms.json`, and that is the right order.

- **Where it moves from**: the guard's record if one exists, else the layout
  before 2026-11-29. In the old layout it moves every child of
  `IntelliBooks\`: Receipts, App Statements, **and `Statements`, the name
  before step 10br**, Bank Statements, Other Attachments, Reports, HMRC
  Summaries and Handover Pack. Then it removes the emptied `IntelliBooks\`.
- **Folders move whole**, by rename. App Statement files are renamed
  `uber_` to `Uber_` inside, per D14.
- **HMRC Summaries were flat**, with no year folder. Each file goes to
  `Workings\{tax_year}\HMRC Summaries\`, the year read off the date range in
  its name. A name with no range, or a range across two tax years, refuses.
- **Refusals**: a destination that already exists; a stored path naming no
  file; anything under a client's `IntelliBooks\` it does not account for, an
  empty unknown folder included; a year folder that is not `NNNN-NN`.
- **The stale exception** is narrow on purpose: `receipts` rows with status
  `bank_attachment`, file missing, **and** the file was in
  `Clients\Shaun Brzyski\IntelliBooks\Receipts\2026-27\`. Cleared to NULL,
  `clear_receipt_filed_path()`'s treatment. `filed_at` is left alone, as that
  function leaves it. A missing `bank_attachment` anywhere else still refuses,
  with a test.
- **Clearing those 14 queues nothing.**
  `get_published_receipts_without_client_copy()` selects `status = 'ok'` only.

## 5. The enumeration and the dry run

Counted read-only from `C:\Intellibills\db\receipts.db` at about 19:05 GMT and
again by the dry run at 20:01. Both agree.

| Table | Rows | With `filed_path` | File on disk | Missing | Clients |
|---|---|---|---|---|---|
| `receipts` | 123 | 84 | 47 | 37 | Client_001, 002, 004, 005, 007 |
| `statements` | 1 | 1 | 0 | 1 | Client_004 |
| `attachments` | 0 | 0 | 0 | 0 | none |

All 47 on disk are Client_007, Shaun Brzyski, status `ok`: 1 in
`IntelliBooks\Receipts\2025-26\` and 46 in `2026-27\`.

The 37 missing `receipts` paths are:

- **14 Client_007 `bank_attachment`**, the Uber statement PDFs. Their files are
  not deleted: all 14 sit in `Clients\Shaun Brzyski\_deleted_2026-11-29\`.
- **23 others**, every one under a test client's `IntelliBooks\Receipts\` that
  no longer exists on disk: Client_001 Vat Sole Trader 10, Client_002 Test 2 1,
  Client_004 Test Sole Trader 11 (9 `ok`, 1 `discarded`, 1 `bank_attachment`),
  Client_005 Test Partnership 1.

**The dry run's result.** Output saved at
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\41825c2d-bfdb-4900-89a7-24de954b4789\scratchpad\dryrun.txt`.

- 3 folder moves: Shaun's two receipt years into `Source Docs\{year}\Receipts\`,
  and Test Sole Trader's `Handover Pack\2026-09-18\` to the client root.
- 10 single-file moves: HMRC summaries for Test Company 1, Test Sole Trader 8
  (4 to 2025-26, 4 to 2026-27), Vat Sole Trader 1.
- 47 paths to repoint. 14 stale paths to clear.
- 1 noted and left alone: `Clients\Test Sole Trader\Statements\`, at the
  client root.
- **24 refusals, so nothing changed**: the 23 test-client receipts and the one
  `statements` row, whose path names
  `Test Sole Trader\IntelliBooks\Statements\2026-27\uber\uber_2026-04-12.pdf`
  while the file sits at `Test Sole Trader\Statements\2026-27\uber\`.

Afterwards `receipts.db` had the same modification time and size, the WAL was
still 0 bytes, and no record or backup file existed.

**Decision for Paul, needed before `--write` can run.** My recommendation:
**clear all 24 stored paths**, the 23 receipts and the one statement, the same
treatment the brief gives the 14. They are test clients and the files they name
are gone. That is a one-line widening of the stale exception plus its test. The
alternative is to restore the files, which I cannot see a source for. I have
not made the change because the brief says to refuse on these.

## 6. Where the brief does not survive contact with the code

1. **It gives the 14 stale rows as the only missing paths. There are 38**
   (37 receipts and 1 statement). The 24 extra rows are what blocks the run.
2. **Shaun's statements, D14, are already done by hand.**
   `Clients\Shaun Brzyski\Source Docs\2026-27\Platform statements\Uber\`
   holds the 14 `Uber_*.pdf` files, and `Statements\` is gone from his folder.
   **No `statements` row points at any of them**, so the pipeline does not
   know they exist. D10 will need that when the attach route starts writing
   App Statements, or a second copy will land as `Uber_...-2.pdf`.
3. **A fourth store of client folder paths.** The brief names three tables.
   `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Delivery\Client_007.log`
   holds 61 lines whose `document_path` reads `IntelliBooks/Receipts/2025-26/...`
   (1) and `IntelliBooks/Receipts/2026-27/...` (60). It is append-only by rule
   1, and the migration does not rewrite it. After `--write` those 61 lines
   will name paths that no longer exist, so the step 10au reconciliation would
   report every delivery missing. **Recommendation**: leave the old lines,
   since they were true on their date, and have the migration append one
   line per moved document recording its new path. That needs Paul's yes,
   because it changes the log's contract. Not built.
4. **The published Attachment item changes.** `client_copy` in
   `Intellibills\Incoming\Attachments\{id}.json` was relative to the client's
   `IntelliBooks\` folder (`Bank Statements\x.pdf`) and is now relative to the
   client folder (`Source Docs\Bank Statements\x.pdf`). **Anything in Desktop
   that joins it onto `Clients\{name}\IntelliBooks\` must join it onto
   `Clients\{name}\`.** I have not read Desktop for that.
5. **Order matters, and the brief does not say it.** Once this code is live:
   (a) the block has to be in `firms.json`, by the card or by hand, or the
   pipeline will not start; (b) the migration has to run `--write`, or the
   guard refuses on the 84 stored paths; (c) **Desktop must stop writing
   `IntelliBooks\HMRC Summaries\` before `--write`**, or the next export
   recreates the folder the migration just removed.
6. **The note's D6 names two tables for the pipeline-owned paths**,
   `receipts` and `statements`. The brief names three, correctly: `schema.py`
   puts `filed_path` on `receipts`, `statements` and `attachments` and no
   other table.
7. **`migrate_2026_11_27_app_statements_folder.py` is superseded.** No
   `IntelliBooks\Statements\` exists on any client today, and this script reads
   that name as App Statements anyway. It should move to `archive\` with
   `git mv` once this lands. I have not moved it.
8. **A cleared `bank_attachment` path could be refilled.** If an `attached`
   note for one of the 14 ever arrived again, `copy_for_published_receipt()` at
   Post would find `filed_path` empty and write a new copy into
   `Source Docs\2026-27\Receipts\`. Notes are applied once, so this needs a
   resend. D10 removes the route entirely.

## 7. Mutations, and my own mistakes

The tests were written after the code, so I proved they discriminate. Twelve
single-point mutations, each anchored to a string asserted to occur once, the
whole suite run against each, the file restored and md5 checked.

| # | Mutation | Caught by |
|---|---|---|
| M1 | `IntelliBooks` level put back in `get_client_directory()` | at least 34 tests |
| M2 | raw platform in the statement filename | at least 9 |
| M3 | display map removed | at least 10 |
| M4 | guard never compares | `test_each_pipeline_owned_change_refuses`, all 4 subtests |
| M5 | guard compares Desktop keys too | `test_a_desktop_owned_or_capture_reports_change_never_refuses`, all 3 subtests, and `test_the_record_it_writes_is_the_one_the_guard_accepts` |
| M6 | required token not checked | 2 reader tests |
| M7 | disallowed token not checked | 2 reader tests |
| M8 | stale clearing not limited to Shaun's folder | `test_a_missing_bank_attachment_elsewhere_still_refuses` |
| M9 | App Statement files not renamed | `test_write_moves_everything_and_repoints_every_stored_path` |
| M10 | existing destination not refused | `test_a_destination_that_already_exists_refuses` |
| M11 | guard not called in `main()` | `test_app_main_runs_the_guard_before_the_lock` |
| M12 | delivery log base back to `.parent` | `test_the_document_path_is_relative_to_the_clients_own_folder` |

**"At least" because my harness counted `FAILED` lines, and pytest reports a
failed subtest as `SUBFAILED` instead**, so a test whose failures were all in
subtests went uncounted. That is how M4 and M5 first showed as caught by none
or by one. Both were rerun with `-rA`, which lists subtests, and the table
gives those results. The counts for M1 to M3 were not rerun.

**A wrong claim of mine, corrected before this report went out**: an earlier
draft said M5 was caught only indirectly and that the direct test passed it.
That was an explanation invented to fit the undercount. The `-rA` rerun shows
the direct test fails on all three keys.

**Mistakes, all caught and corrected:**

1. **I first wrote the setting's parser inside `config.py`.** Then I saw the
   migration has to run while `firms.json` lacks the block, when
   `import config` refuses. I moved it into `worker\client_folder_template.py`.
2. **The first mutation run never started pytest**: a relative interpreter
   path on Windows. Its `finally` restored the file, and I checked that before
   rerunning.
3. **M9 and M10 did not apply on the second run** ("anchor matches 0 times"),
   because the migration file has CRLF line endings and the anchors spanned
   lines. Rerun with single-line anchors; both caught. **M4 was first reported
   "caught by 0"**, because my harness looked for `FAILED` lines that pytest
   does not print for failed subtests. A targeted run named the test.
4. **Git Bash collapses `\\` to `\` inside a quoted heredoc** on this machine.
   One scripted edit's anchor therefore did not match, and the count assertion
   stopped it before it wrote anything. I redid it with `chr(92)`.
5. **The migration crashed on a client top folder that does not exist.** A
   test found it. It now prints "no client top folder there" and exits 1.
6. **`tests\test_stage4_client_copy.py`'s route guard found a gap I made.**
   `capture_report.output_dir_for` dropped out of the set it sees, because it
   now composes through `client_subfolder()`, which the guard did not key on.
   I added `client_subfolder` to its names and the new function and the new
   migration to its allowed set.

**One check still to run.** Two source guards sweep the git-tracked set via
`git ls-files`. Three new production files are untracked:
`worker\client_folder_template.py`, `worker\client_folders_guard.py` and
`migrate_2026_11_29_client_folders.py`. Those guards cannot see them until they
are committed. **Run the suite again after the commit; that run is the one
that counts.**

## 8. Suggested commit, not made

```
feat(filing): client folders become the client_folders firm setting, with a start guard and a migration

D5, D6, D7, D13 and D14 of 2026-11-29_NOTE_client_folder_structure.md. Removes
the client IntelliBooks\ level, capitalises the platform, adds the guard and
migrate_2026_11_29_client_folders.py. Dry run only; --write not run.
Files: config.py, app.py, capture_report.py, worker/filing.py,
worker/client_copy.py, worker/attachments.py, worker/client_folder_template.py,
worker/client_folders_guard.py, migrate_2026_11_29_client_folders.py,
tests/test_client_folders.py, tests/live_paths.py and 16 other test files
Suggested branch: feat/client-folders-setting
```

It would sit on top of the uncommitted step 10br work. That should be committed
first, as its own commit, so the two can be told apart.

**`2026-07-25_BUILD_STATUS.md` is not touched**, as the brief requires. The
consultant session marks the step.

## Confidence

- **High** that the pipeline half composes every client-folder path through
  the setting. The call sites were enumerated from the syntax tree over 81
  production files, and the route guard agrees.
- **High** that the dry run's counts are right. Two independent reads
  agreed, and the run was read-only.
- **Medium** that `--write` works on the live folders once the refusals are
  resolved. Each move and the read-back are tested in temp, but OneDrive may
  lock a file mid-sync, and a rename across a synced tree has not been tried
  here.

---

## Addendum, 2026-11-29 20:30 GMT: Paul's three decisions applied

Paul's instructions after the report above: clear all 24 rows; append to the
delivery log (D16 in the note); the key names in section 2 are accepted as
they stand. **`--write` is still not run**, on his instruction: it waits for
the block to be in `firms.json` and for Desktop to stop writing
`IntelliBooks\HMRC Summaries\`.

### A1. The 24 rows are cleared, named one by one

`CLEARED_BY_DECISION` in `migrate_2026_11_29_client_folders.py` lists the 23
`receipts` ids and the one `statements` id, each with its client in a comment,
read off the live database read-only at 20:10. They get the same treatment as
the 14: `filed_path` set to NULL.

**Named by id rather than by widening the rule to "any missing file", on
purpose.** A wider rule would remove the brief's refusal for a path that goes
missing later. The list covers these rows only while their file is missing; if
one of the files reappears, that row moves like any other. Three tests cover
it, written first and run red twice: first on the missing constant, then with
the constant and no behaviour. They check that one row from each table is
cleared, that the list holds exactly 23 + 1, and that a listed row whose file
exists is moved rather than cleared.

`statements.filed_path` is nullable, read off `schema.py` before relying on it.

### A2. The delivery log (D16)

**What the reader does decided the shape, so I read the writer and the
reader.**

- Writer: `_record_delivery()` in `worker\client_copy.py`. Five keys:
  `client_id`, `receipt_id`, `document_path` (relative to the client folder,
  `/` between segments), `timestamp` and `pipeline_version`. The live
  `Client_007.log` has 61 lines of that shape.
- Reader: `checkDeliveredDocuments()`, `deliveryCheckReport()`,
  `walkClientDocuments()` and `readDeliveryLog()` in
  `IntelliBooks-Desktop-v3.html`, read, not changed. **It keys only on
  `document_path` and counts every line as a delivery.**

**The shape chosen: a delivery line with the same five keys, plus two.**

```json
{"client_id": "Client_007", "receipt_id": "...",
 "document_path": "Source Docs/2026-27/Receipts/2026-10-17_shell..._18.68.jpeg",
 "timestamp": "2026-11-29T...+00:00", "pipeline_version": "3fcc425",
 "moved_from": "IntelliBooks/Receipts/2026-27/2026-10-17_shell..._18.68.jpeg",
 "moved_by": "migrate_2026_11_29_client_folders.py"}
```

Why this shape:

- **The same five keys**, so today's reader counts the new path as delivered
  with no change, and the line means what every other line means: this
  document is at this path.
- **`moved_from`**, the old line's `document_path` exactly as written, so a
  reader can retire the superseded line instead of reporting it as a missing
  document. **`moved_by`**, so the line says what wrote it, the way
  `pipeline_version` says which code did.
- **`timestamp` is when the move happened**, not the original delivery time.
  One spelling for one fact, as the writer's docstring requires.
- **`pipeline_version` is HEAD's short hash**, read with
  `git rev-parse --short HEAD`, which is what `config.get_pipeline_version()`
  returns. The script does not import `config` in rehearsal mode.

**Which documents get a line: only those that already have one.** A repointed
`receipts` row gets a line when its client's log holds a line for that
`receipt_id` at the old path. The writer's own docstring says the set of lines
and the set of files answer the same question, so a document delivered before
the log existed does not become a delivery by being moved. HMRC summaries and
the handover pack were never in the log and get no lines.

**Written last**: after the moves, the database update and the read-back, so
no line names a path that is not there. Append only, then read back. A dry run
appends nothing. If the delivery folder is not there, it appends nothing and
creates nothing.

**What Desktop's check will say after `--write`. The consultant session needs
this before Paul presses the button:**

1. **`walkClientDocuments()` hard-codes
   `[clientFolder(c),"IntelliBooks","Receipts"]`.** After the migration that
   folder does not exist, so the check finds no documents, and every line, new
   ones included, shows as "in the log with no document at that path". This
   needs changing whatever line shape I had chosen. It is one of D6's eight
   literals.
2. **The 47 old lines for moved documents will show as missing** until
   `deliveryCheckReport()` drops any line whose path appears as a later line's
   `moved_from`. Without that, they are noise. With it, the check is exact.
3. **The 14 old Uber lines will show as missing, correctly.** Those files were
   removed on 2026-11-29 and their rows are cleared, so nothing moved and no
   new line is written. The check is telling the truth there.

**The guard found the second writer.**
`tests\test_delivery_log.py::OneWriterTest` failed on the first full run,
naming the migration as a second writer of the log. D16 makes it one by
decision, so the migration is now in that test's expected set, with the
reason beside it.

Five new tests, written first and run red (the unknown `--delivery-dir` broke
all 17 migration tests, and the new ones also failed on behaviour): the exact
line shape, the old line left byte for byte, a document with no earlier line
getting none, a dry run appending nothing and printing the count, and no
folder meaning no write and no folder created. Two mutations, both caught:
removing the "already has a line" condition (2 tests) and removing the append
(1 test).

### A3. The new dry run

Run at 20:16 GMT against the live database (read-only), the live client
folders, the live `IntelliBooks\Delivery\` and the scratchpad `firms.json`.
**Exit 0, 0 refusals.** Output:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\41825c2d-bfdb-4900-89a7-24de954b4789\scratchpad\dryrun3.txt`.

| | Count |
|---|---|
| `receipts` with `filed_path` / on disk / missing | 84 / 47 / 37 (unchanged) |
| `statements` with `filed_path` / missing | 1 / 1 (unchanged) |
| `attachments` with `filed_path` | 0 |
| Folders to move | 3 |
| Single files to move (HMRC summaries) | 10 |
| Stored paths to repoint | 47 |
| **Stored paths to clear** | **38**: 14 Shaun `bank_attachment`, 23 test-client receipts, 1 statement |
| **Delivery log lines to append** | **47**, all to `Client_007.log` |
| Noted, left alone | 1, `Clients\Test Sole Trader\Statements\` |
| **Refusals** | **0** |

`Client_007.log`'s md5 (`dcc6c7ee23762726847ea639ec8bfd9d`), the database's
modification time and size, and the 0-byte WAL were the same before and after.
No record or backup file was written.

**Suite: 2244 passed, 2 skipped, 1766 subtests**, at 20:29 GMT.

### A4. Two things to know

- **The live `firms.json` now has the `client_folders` block**, values
  identical to section 2. It appeared during this work and I did not write it.
  **Corrected 2026-11-29 20:52: the consultant session wrote it, by hand, on
  Paul's instruction, taking the values from
  `worker\client_folder_template.py`.**
  **So `config.py` now loads, and the start guard is what stops the pipeline.**
  If the pipeline is started from this working tree before `--write`, it
  refuses with the guard's message about 84 stored paths and no record, and
  does nothing else. That is intended. Before the block appeared it refused at
  import instead.
- **My own mistakes in this round, all caught:**
  - The Git Bash heredoc backslash collapse struck again and broke three
    string literals in the migration. Compiling caught it and the Edit tool
    fixed it.
  - I misread the migration file's line endings as LF from a `grep -c`. It is
    CRLF, which is why one mutation anchor first matched nothing.
  - A heredoc used to append this addendum failed to parse and wrote nothing,
    so it was added with the Edit tool.

### A5. The Desktop half, checked against the file, 2026-11-29 20:52 GMT

The consultant session reported both Desktop changes done. Checked in
`IntelliBooks-Desktop-v3.html` as it stood at 20:51:31 (785,525 bytes):

- **`walkClientDocuments()` reads the `receipts` template** through
  `clientFolderSegments("receipts")` and `clientFolderYearDirs()`, and emits
  the template with its year filled in. **My point 1 in A2 was already closed
  when I wrote it**, as the consultant session says. I had read an earlier
  version of the file.
- **`deliveryCheckReport()` collects every `moved_from` first and skips any
  line whose path is in that set**, before counting repeats. It keys on the
  path, not on line order.

**Driven, not just read.** I extracted the live `deliveryNormPath()` and
`deliveryCheckReport()` from the HTML and ran them in node 24.12.0. The inputs
were the real 61 lines of `Client_007.log`, plus **the 47 lines the migration's
own planner would append**, read-only from the live database, and the 47
document paths Shaun's folder will hold after the move. Result: **47 documents,
108 lines, 0 with no line, 14 with no document (all 14 the Uber statements),
0 repeated.** The same with the lines reversed. The log's md5 was unchanged
afterwards. That matches the consultant session's figures from its synthetic
lines.

**One mismatch between the two halves. It does not bite today, and it needs
a decision.** `worker\client_folder_template.py` accepts `{tax_year}` inside a
segment with other text, for example `Source Docs\YE {tax_year}\Receipts`;
`TheReaderTest.test_where_the_tax_year_sits_is_the_firms_choice` drives
exactly that. Desktop's `walkClientDocuments()` and `clientFolderYearDirs()`
find the year with `tpl.indexOf("{tax_year}")`, which matches **only a segment
that is the token alone**. With such a template, Desktop would look for a
folder literally named `YE {tax_year}` and find no documents. The live
template uses the token as a whole segment, so nothing is wrong today.

**Recommendation: the pipeline requires each token to be a whole segment.**
That is one condition in `parse_template()` plus a test change, and it still
leaves the position free, which is what D6 left to the user. It narrows the
contract you accepted in section 2, so it needs your yes. The alternative is
teaching Desktop's two functions to match a token inside a segment.

### A6. D17 built, 2026-11-29 21:05 GMT

Read from D17 in `2026-11-29_NOTE_client_folder_structure.md` before building.
**`--write` is still not run.**

**D17a, a placeholder is a whole folder name.** One condition in
`parse_template()` in `worker\client_folder_template.py`: a folder name that
contains a token must be exactly that token, otherwise it refuses with "whole
folder name". It applies to `{tax_year}`, `{platform}` and `{pack_date}`
alike. The message for a `YE` attempt points at `tax_year_format`. In the test
for "the position is the firm's", the `YE {tax_year}` case moved to a new test
that expects it to refuse, alongside four other embedded forms.

**D17b, `tax_year_format`.** In `worker\client_folder_template.py`:

| Value | `format_tax_year("2026-27", ...)` | Read back by |
|---|---|---|
| `short` | `2026-27` | `^(\d{4})-(\d{2})$`, and the two must be consecutive |
| `long` | `2026-2027` | `^(\d{4})-(\d{4})$`, consecutive |
| `ye` | `YE 2027` | `^YE (\d{4})$` |

- **Absent is `short`**, D17b's default. A value present and not one of the
  three, case included, refuses at import, as `client_copy_trigger` does.
  `config.TAX_YEAR_FORMAT` is read beside `config.CLIENT_FOLDERS`.
- **`format_tax_year()` accepts only the canonical form** and raises on
  anything else, so a year cannot be formatted twice and a malformed one
  cannot reach a folder name. The century turn is tested: `2099-00` gives
  `2099-2100` and `YE 2100`.
- **Applied where a year goes into or comes out of a path, and nowhere else.**
  Enumerated from the syntax tree over 82 production files. A year goes into a
  path in one place, `render()`, reached through `client_subfolder()` and the
  migration's `target_for()`. A year comes out of a path in one place, the
  migration's `find_instances()`. Every caller still passes
  `determine_tax_year()`'s canonical value, which is unchanged. The other
  year-shaped patterns in production check the capture report's `--tax-year`
  argument or dates, not paths.

**The guard.** `tax_year_format` is recorded beside the four templates and
compared the same way, so a change refuses the start and names the migration.
A record written before D17b, with no format, reads as `short`.

**The migration.**
- It reads year folders back in the **source** format: the recorded one, or
  `short` for the old layout.
- It writes them in the **target** format from `firms.json`.
- A format change alone moves every year folder, repoints its stored paths and
  delivery lines, and records the new format.
- The plan's first line now reads `tax year format: <from> -> <to>`.
- The old layout can move straight into `long` or `ye`.

**A gap a mutation found, closed.** Mutation F5 made the migration read old
year folders as `short` whatever the recorded format. It survived the first
test set, and it was a real fault, not just a missing test. A ye-to-long change
would have matched no folders, moved nothing, exited 0 and recorded `long`,
leaving every stored path in a layout the record no longer described. **Two
fixes.**
- A test that moves ye to long.
- **A backstop in the migration.** A stored path whose file exists, and that
  is neither moved nor cleared, must already sit in a folder of the target
  layout, or the run refuses with "in no folder of the new layout". That also
  closes, for every cause, the limitation I would otherwise have had to report:
  stored paths in a changed layout that the matcher missed.

**Mutations, each anchored once, file restored and md5 checked, subtests
listed:**

| # | Mutation | Caught by |
|---|---|---|
| F1 | token allowed inside a folder name | `test_a_token_must_be_a_whole_folder_name` |
| F2 | format ignored when rendering | 4 tests |
| F3 | guard does not record the format | 4 tests |
| F4 | migration skips a format-only change | 2 tests |
| F5 | old year folders always read as `short` | `test_a_change_from_a_non_short_format_reads_the_old_folders_back`, after the fix above |
| F6 | backstop removed | `test_a_stored_path_outside_the_new_layout_that_nothing_moves_refuses` |

**The dry run**, 21:02 GMT, this time against the **live** `firms.json`, which
now carries the block and no `tax_year_format`:

- `tax year format: short -> short`;
- 3 folders and 10 single files to move;
- 47 delivery lines to append, 47 stored paths to repoint, 38 to clear;
- 0 refusals.

Unchanged from A3, as it should be with `short`. The live templates pass D17a.
The delivery log's md5, the database's time and size and the 0-byte WAL were
identical before and after, and no record or backup was written.

**Suite: 2261 passed, 2 skipped, 1798 subtests**, at 21:04 GMT.

**What IntelliBooks Desktop needs, for the consultant session.**
- Read `tax_year_format` off the firm record. Absent means `short`, and the
  same three values apply.
- Fill `{tax_year}` with the formatted year when writing a path.
- Read year folders back with D17b's patterns. `clientFolderYearDirs()` is
  where that happens today.
- D17b already notes that `TAX_YEAR_LABEL`, `/^\d{4}-\d{2}$/`, is used for more
  than folder names. Only the folder read path should take the new matcher.
- If the Firm Settings card offers the value, it should say that changing it
  once documents are filed needs the migration, because the pipeline will
  refuse to start until it has run.

**My own mistakes this round, all caught:**
- The Git Bash heredoc again collapsed backslashes, in one regular expression
  and one docstring. The first was harmless and corrected anyway; the second
  was found by compiling with warnings as errors.
- I wrote the first version of the migration change without a test that
  started from a non-`short` format, which is the gap F5 exposed.

### A7. The Desktop half of D17, checked independently, 2026-11-29 21:36 GMT

The consultant session reported D17's Desktop work done: `tax_year_format`
read, rendering and read-back in `clientFolderYearDirs()`, D17a refused in
`clientFolderSegments()`, and a Client folders card built with all eight
controls locked by `CLIENT_FOLDERS_LOCKED = true` until the structure is built.
It also reported comparing its patterns with mine. **I ran my own comparison
rather than rely on that one.**

**Method.** I took the live `taxYearFormat()`, `taxYearFolderLabel()`,
`taxYearFromFolder()` and `clientFolderSegments()` out of
`IntelliBooks-Desktop-v3.html`, ran them in node and compared them case by
case with `format_tax_year()`, `canonical_tax_year()` and the D17a rule in
`worker\client_folder_template.py`:

- 309 render cases: every year from 1999 to 2101, in each of the three
  formats;
- 963 read-back cases: every rendered form in each format, plus 12 that should
  not read back, such as `2026-28`, `YE 27`, `ye 2027`, `YE2027` and padded
  names;
- 8 D17a templates.

**Result: 0 differences.**

**The negative control, and why the first one proved nothing.** I first added
the non-consecutive year `2026-28`, the divergence the consultant session
named, expecting one difference. I got none. The reason was that **the file
was rewritten at 21:35:57, about 20 seconds after I had read it at 21:35:35.**
The new `taxYearFolderLabel()` checks that the halves follow each other, so
that divergence had closed while I was checking it. A control that another
session can change underneath you is not a control. The second control
perturbed my side instead, writing `ye 2027` for `YE 2027`, and produced
exactly the expected 103 differences. The real comparison was then rerun
against the 21:35:57 file: **0 differences.**

**The divergences the consultant session named:**

1. **Consecutive halves**: closed on the Desktop side at 21:35:57, as above.
2. **An invalid `tax_year_format`**: the pipeline refuses to start, while
   Desktop falls back to `short` and turns off Save, naming the bad value
   through `badTaxYearFormat()`. **Neither can file anything wrong into the
   pipeline's folders**, because the pipeline does not run with that value.
   What Desktop can still do is write an HMRC summary or a handover pack into a
   `short` year folder while the record says something else.
   **Recommendation**, for the consultant session to take or leave: refuse to
   write a year folder while the value is invalid, which is the "refuse rather
   than guess" rule the pipeline follows. It is Desktop's own folder, so it is
   not a contract fault.

**Nothing in the pipeline changed this round.**

### A8. `--write`, 2026-11-29 21:46:53 GMT: it failed part way, and I stopped

Paul authorised `--write` with the pipeline stopped and OneDrive sync paused.

**Before running.**
- `C:\Intellibills\pipeline.lock` names pid 34260, started 10:53, which is not
  running, so it is a leftover lock.
- Two `python.exe` processes were running, at 3.6 MB and 14.6 MB. I tried to
  read their command lines and the permission layer refused, so I did not
  pursue it. The lock is the authority: neither process holds it.
- `C:\Intellibills\logs\run.log` shows a start at **21:05:58 that the new start
  guard refused**, counting 85 stored paths with no record. That is the guard
  working live. Nothing has run since.
- A final dry run at 21:46 gave the same plan as A6, with 0 refusals.

**What happened.** The run printed the plan, then raised
`PermissionError: [WinError 5] Access is denied` from `os.rmdir()` on
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Clients\Shaun Brzyski\IntelliBooks\Receipts`.
That is inside the step that removes folders the moves emptied. **The cause:
that folder and its parent `IntelliBooks\` carry the Windows read-only
attribute (`attrib` shows `R`)**, and Windows refuses `rmdir` on a read-only
folder. OneDrive sets that attribute on folders it manages. My tests ran in a
temp folder with no such attributes, so they never met it.

**State afterwards, read off disk and the database read-only at 21:47:**

| Step, in the order `apply()` runs them | Done? | Evidence |
|---|---|---|
| Database copy taken first | **yes** | `C:\Intellibills\db\receipts-backup-20261129T214653Z-before-client-folders.db` |
| 3 folders moved | **yes** | Shaun: `Source Docs\2025-26\Receipts\` 1 file, `Source Docs\2026-27\Receipts\` 46. Test Sole Trader: `Handover Pack\2026-09-18\` 6 |
| 10 HMRC summaries moved | **yes** | Test Sole Trader `Workings\2025-26\` 4 and `2026-27\` 4, Test Company 1, Vat Sole Trader 1 |
| 47 stored paths repointed | **yes**, committed | `receipts`: 47 with `filed_path`, all 47 on disk, 0 naming `IntelliBooks` |
| 38 stored paths cleared | **yes**, committed | 84 − 37 = 47 receipts left; `statements` now holds 0 with a `filed_path` |
| Emptied folders removed | **no, this is where it failed** | Empty `IntelliBooks\` folders remain at Shaun Brzyski (`IntelliBooks\Receipts\`), Test Sole Trader (`HMRC Summaries\`, `Handover Pack\`), Test Company (`HMRC Summaries\`), Vat Sole Trader (`HMRC Summaries\`), Test Partnership. All hold no files |
| Script's own read-back | **not run** | my read-only check above stands in for it, and agrees |
| 47 delivery log lines appended | **no** | `Client_007.log` md5 still `dcc6c7ee...`, 61 lines |
| Guard record written | **no** | `C:\Intellibills\db\client_folders_filed_under.json` does not exist |

So **the files and the database are in the new layout and agree with each
other**. Two things are missing: the 47 delivery lines and the guard's record.
**Until the record exists the pipeline will not start.** The guard sees 47
stored paths and no record.

Also seen, and not this migration's doing: `Clients\Shaun Brzyski\Workings\2026-27\HMRC Summaries\`
holds 2 files. Shaun had no HMRC summaries to move. They are presumably
IntelliBooks Desktop's, written in the new layout.

**Do not simply run the script again. I found this on reading my own code
after the failure.** With no record, it plans in old-layout mode:

- it finds nothing to move and nothing to clear;
- it writes the record;
- **but it appends no delivery lines.** It plans them only from paths it
  repoints in the same run, and it would repoint none.

The 47 lines would then never be written, and the Desktop check would show 47
receipts in the folder with no line and 47 old lines with no document. That is
a non-idempotence in my design: the delivery lines depend on the move happening
in the same run.

**What I recommend, and have not done, because Paul said to stop:**

1. **Make the delivery lines idempotent.** For each receipt whose current
   `filed_path` differs from the newest `document_path` its log holds, append
   one line with that old path as `moved_from`. That covers a resumed run and a
   normal one with one rule, and a test can drive the exact state on disk now.
2. **Make an emptied folder that will not delete a warning, not a failure**,
   and run that cleanup last, after the read-back, the delivery lines and the
   record. An empty folder left behind is harmless, which is why it should not
   be able to stop the record being written.
3. **The read-only folders themselves.** Either clear the attribute and remove
   them, which writes to the client folders and needs Paul's yes, or leave the
   six empty folders for Paul to delete in File Explorer.
4. Then rerun: a dry run first, which should show 0 moves, 0 repoints, 0
   clears and 47 delivery lines; then `--write`.

**Commits not made**, because the instruction was to stop on a part-way
failure. The two commits Paul asked for are still to do, in the order he gave.
The data change does not depend on them.

### A9. Items 1, 2 and 4, and the dry run before `--write`, 2026-11-29 22:10 GMT

**Paul deleted the empty folders himself.** I checked at 22:05: none of the
five clients has an `IntelliBooks\` folder now, and a glob over every client
finds none. **I did not clear the read-only attribute and wrote nothing to a
client folder.**

**A correction to A8: there were ten empty folders, not six.** Five
`IntelliBooks\` parents and five empty children: Shaun's `Receipts\`, Test
Company's `HMRC Summaries\`, Test Sole Trader's `Handover Pack\` and
`HMRC Summaries\`, and Vat Sole Trader's `HMRC Summaries\`. **Where my six came
from: nowhere I can point to.** The state check I ran at 21:47 printed all ten,
as Shaun 2, Test Sole Trader 3, Test Company 2, Vat Sole Trader 2, Test
Partnership 1. I wrote "six" in the prose without counting them. That is the
`CLAUDE.md` rule about a claim over a set, broken in the sentence describing
the set.

**Item 1, how a receipt now gets a delivery line, and how it does not get a
second.** `_plan_deliveries()` decides from the end state, not from what this
run moves. For each `receipts` row whose path survives the run (the new path
if this run repoints it, otherwise the stored one, and not a row this run
clears):

1. **No line for the receipt in its client's log: no line.** A move does not
   make a delivery.
2. **Its current line is found** by dropping any line whose `document_path`
   another line names as `moved_from`. That is the rule Desktop's
   `deliveryCheckReport()` uses, so the two read the log the same way. Paths
   are compared as Desktop compares them: `/` and lower case.
3. **The current line already names the receipt's path now: no line.** That is
   what stops a second line, on a second run or a run after a normal one.
4. **Otherwise, one line** whose `moved_from` is the current line's path.
   **More than one current line refuses**, because which one moved cannot be
   told.

The line's shape is unchanged from A2.

**Item 2, cleanup last, and a warning rather than a failure.** The removal of
emptied folders now runs after the read-back, the delivery lines and the
record. A folder that `rmdir()` refuses is named, as
`WARNING could not remove <path>: <error>` under `folders left behind:`, and
the climb stops there. **Which folders it warned about: none yet.** It runs
only on `--write`, and with nothing to move and every `IntelliBooks\` folder
gone there is nothing to remove, so I expect it to report 0. A test makes
`rmdir()` refuse on `IntelliBooks` and checks the folder is named and that the
record and the delivery lines are still written.

**Tests**, written first and run red where they could be:

- the resume from the exact live state: red, with 0 lines where 1 was owed,
  which is the live defect reproduced;
- no second line on a second run;
- a receipt moved twice, short then ye, gets its line from the latest path;
- the cleanup warning.

**Four mutations, all caught**, each by the test written for it: the "already
right" check removed (R1), superseded lines counted as current (R2), a
refusing folder failing the run (R3), and lines planned only from this run's
repoints, which was the old design (R4).

**R2 survived the first round.** It mattered only for a receipt moved twice,
and no test had one. That case is real: a `tax_year_format` change after this
migration. The moved-twice test was added and catches it.

**Suite: 2265 passed, 2 skipped, 1798 subtests**, at 22:10 GMT.

**The dry run, 22:07 GMT, live, read-only. Output:**
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\41825c2d-bfdb-4900-89a7-24de954b4789\scratchpad\dryrun6.txt`.

| | Count | Expected |
|---|---|---|
| Folders to move | 0 | 0 |
| Single files to move | 0 | 0 |
| Stored paths to repoint | 0 | 0 |
| Stored paths to clear | 0 | 0 |
| **Delivery log lines to append** | **47** | 47 |
| Refusals | 0 | |

- **Stored paths:** `receipts` 47 with a `filed_path`, all 47 on disk, all
  Client_007; `statements` and `attachments` 0.
- **The 47 planned lines:** all to `Client_007.log`. Every `moved_from` is an
  `IntelliBooks/Receipts/...` path and every new path is
  `Source Docs/{year}/Receipts/...`, checked by pattern over all 47. No new
  path appears twice.
- **Nothing changed:** the log's md5 (`dcc6c7ee...`), the database's
  modification time and size, and the 0-byte WAL were the same before and
  after. No record was written.
- **"Noted outside the migration" is now 0**, where earlier runs found 1:
  `Clients\Test Sole Trader\Statements\` is no longer there. I did not remove
  it.

**`--write` not run. Waiting for Paul's go-ahead, as instructed.**

### A10. `--write`, 2026-11-29 22:19:47 GMT: applied and read back

**It ran to the end. Exit 0, "applied and read back".**

- **Database copy taken first:**
  `C:\Intellibills\db\receipts-backup-20261129T221947Z-before-client-folders.db`.
- **Appended: 47 lines to `Client_007.log`**, which now holds 108. The first 61
  hash to `dcc6c7ee23762726847ea639ec8bfd9d`, the file's md5 before the run, so
  no old line was touched. Each new line carries the five delivery keys plus
  `moved_from` and `moved_by`.
- **Record written**, `C:\Intellibills\db\client_folders_filed_under.json`:
  the four pipeline-owned templates, `Source Docs/{tax_year}/Receipts`,
  `Source Docs/{tax_year}/Platform statements/{platform}`,
  `Source Docs/Bank Statements` and `Source Docs/Other Attachments`, plus
  `tax_year_format: short`, `written_at` 22:19:47 UTC.
- **Cleanup warned about: nothing. "folders left behind: 0".** There was
  nothing left to remove.

**Checked independently afterwards**, by a read-only script, not by the
migration's own read-back: every appended `document_path` exists on disk; every
`moved_from` names one of the 61 old lines; each appended line matches its
receipt's stored `filed_path`, 47 of 47; all 47 receipts with a stored path are
covered; and the record's templates equal what the live `firms.json` holds now,
so the start guard will pass.

**Committed with step 10br as one commit, on Paul's decision of 2026-11-30.**
The two could not be separated: 13 files carry both, where my edits overwrote
lines 10br had already changed, and no copy of the 10br state exists to commit
from.
