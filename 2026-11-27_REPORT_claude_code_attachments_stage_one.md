# Report: step 10br, Attachments stage one, the pipeline half

Claude Code, 2026-11-27. Started 08:38 GMT and this report finished at
10:21 GMT, each read with `date` in this session, which prints `GMTST`:
Windows' "GMT Standard Time" with the spaces stripped, so Europe/London.

Brief: `PROMPT_claude_code_2026-11-27_attachments_stage_one_resumed.md`, with
`archive\PROMPT_claude_code_2026-10-21_attachments_stage_one.md` and step 10br
of `2026-07-25_BUILD_STATUS.md` (line 836, printed whole).

**Built, tested, not committed.** The commit is proposed in section 12 and
waits for Paul's yes. **Two stops are still ahead and are Paul's**: the
`Statements\` rename (section 8) and the retry reclassification (section 9).
**Neither has written anything to the live `receipts.db` or to any folder
outside the repository.**

**Before the pipeline is restarted on this code, two things must be in place,
or intake stops or misroutes.** Section 1.

---

## 1. Read this first: what has to happen before a restart

1. **`ANTHROPIC_API_KEY` must be in `.env`.** It is not there today, checked
   twice without printing any value. Paul's decision of 2026-11-27: with no
   key, every arriving document waits where it is. **So a restart on this code
   with no key stops all intake**, receipts included, until the key is added.
   It shows in `pipeline-status.json`'s `last_error` as "classifier
   unavailable: N document(s) waiting" and in `run.log`.
2. **`INBOX.Attachments` must exist on capture@.** It does not (section 5). A
   move to a missing folder fails and leaves the email in INBOX. **On the next
   poll its documents read as already processed, so it is ranked as a
   duplicate and filed in `INBOX.Duplicates`**, the wrong folder.

## 2. What was built

| Piece | Where |
|---|---|
| The classification call, Claude Haiku 4.5, four outcomes | `worker\classification.py` (new) |
| The Uber week ending, read off the document | `worker\app_statement_period.py` (new) |
| Recording, filing, publishing, `change_kind`, `attachment_deleted`, the retry conversion | `worker\attachments.py` (new) |
| Two tables, `attachments` and `attachment_events` | `worker\database\schema.py` |
| Their SQL | `worker\database\repository.py` |
| The four routes, the notes, the status file | `app.py` |
| Folder names, kinds, note words, the key, `reclassified` | `config.py` |
| `App Statements\`, `Bank Statements\`, `Other Attachments\` destinations | `worker\filing.py` |
| The migration, not run | `migrate_2026_11_27_app_statements_folder.py` (new) |
| The `anthropic` SDK | `requirements.txt` |

**Every route classifies before the receipt extractor**: email attachments,
images embedded in an email body, folder intake, and the automatic retry. A
receipt then takes the existing path unchanged; the other three kinds never
reach the extractor. **An email's documents are all classified before any of
them is written**, so an email that has to wait is left untouched, and is not
half processed and then ranked on its own duplicates next poll.

**A sidecar statement from the capture app is not classified**: the app chose
"statement" on screen, as it always has. What changed for it is Paul's: one
with no resolvable client or no platform or week ending is now an
`attachments` row marked for review and published, **and is no longer copied
only into `Intellibills\Review\`**, which nothing on screen reads. **Nothing in
this step writes to `Review\` at all.**

**Every App Statement in the `statements` table is now published**, including
the ones the capture app filed before this step, which reached no screen. A
recovery sweep on every poll publishes any App Statement or Attachment whose
item has not landed.

## 3. Paul's decisions taken in this session

Asked with the question tool and answered by Paul, 2026-11-27.

| Question | Answer |
|---|---|
| The classifier cannot answer | **Split by cause.** No key, or Anthropic still failing after retries: the email stays in INBOX and the file in the Receipt Inbox, and `last_error` and `run.log` say how many are waiting. TIFF or BMP: converted to PNG and classified. |
| `change_kind` to `receipt` | **Yes.** |
| Week ending of an Uber statement | **The Sunday**, as the capture app's row: period end minus one day. |
| Status of an older failed receipt that is not one | **New status `reclassified`.** |
| Layout of `Bank Statements\` and `Other Attachments\` | **Flat, original filename.** |

Given as additions to the brief while I worked: **Delete on the Documents
tab** (section 6.2), **`change_kind` from the Receipts tab** (section 6.1), and
**a test that an Attachment item never lands at the top of `Incoming\`**
(section 10).

**TIFF and BMP convert with what is installed.** PyMuPDF 1.27.2.3 reads both
and writes PNG; checked on hand-built files with the pixels read back. No new
dependency for it.

### 3.1 Where I read Paul's split rather than being told it

**A request the API refuses for the document's own sake, a 400, 413 or 422,
is an Other Attachment marked for review, and does not wait.** It is neither a
missing key nor Anthropic failing, and waiting would hold that document, and
every other in its email, in INBOX for ever. **A 401, 403 or 404 is the key or
the model and waits.** A reply that is not one of the four kinds is decision
eight's Other Attachment for review. **If Paul reads his rule differently, it
is one line in `worker\classification.py`**, `DOCUMENT_REFUSED_STATUS_CODES`.

## 4. The Uber statement parser: what was taken and what was written

**Taken**, from `C:\LastingImpact\uber-phase1-ingestion-worker\worker\pipelines\uber\parser.py`
at commit `5fef3a4` of 2026-11-22, logic unchanged: `_MONTHS`,
`_normalise_pdf_text_for_dates()`, `_try_extract_period_from_header()`,
`_extract_balance_day_month()` and `_infer_period_year_from_text()`.

**Written here**: `uber_period()`, which tries the headline then the balance
lines, as `parse_uber_statement()` does; `week_ending_for()`, the Sunday; and
`uber_week_ending()`, which returns the reason for the review flag where it
cannot read one. **Text comes from PyMuPDF**, which this repository has, not
`pdfplumber`, which it does not. That repository is not imported.

**Tried read-only on 15 real Uber PDFs** on Paul's machine: the archived copy
of the one live `statements` row and Shaun's 14 in
`Clients\Shaun Brzyski\IntelliBooks\Receipts\2026-27\`. All 15 read; the live
row's week came out `2026-04-12`, which is what the capture app stored.

**The flag carried from 2026-10-21 is gone.** `parse_uber_statement()` now
assigns `normalized_dates` on its first line, line 1171, and that repository's
working tree matches its last commit for that file. It no longer raises.

**Only Uber is read**, Paul's answer of 2026-11-26. A Bolt or FreeNow
statement records the platform the classifier saw and is marked for review for
its week ending. **A photo of an Uber statement is marked for review too**:
there is no text to read.

## 5. `INBOX.Attachments` on capture@

**It does not exist.** Read 2026-11-27 with an IMAP folder listing, read only,
from a scratch script that read `.env` directly and printed folder names only.
Fourteen folders. **Not created by me.**

**What is needed**: one folder named exactly `INBOX.Attachments` under INBOX
on capture@lastingimpact.co.uk, made in the mail provider's webmail or any
mail program connected to that mailbox, the way the other routing folders
were made. I have not seen how those were made, so that step is unchecked.

**Two other things the listing showed.** Not fixed; Paul's to decide.

- **`INBOX.Possible Duplicate` does not exist either**, and `app.py`'s
  `EMAIL_OUTCOME_FOLDERS` has routed to it since sub-step 10f.33. An email
  whose worst outcome is `possible_duplicate` fails to move today and, on the
  next poll, files into `INBOX.Duplicates` for the reason given in section 1.
  **The fix is to create the folder**, the same step as above.
- **`INBOX.Processed Attachments` exists and no code names it.** It may have
  been made ahead of this step under another name. If so, renaming it to
  `INBOX.Attachments` would do.

## 6. The resolution note contracts, field by field

Both arrive in `Intellibills\Resolutions\` like every other note, are moved to
`processed\` or to `failed\` with a `.error.txt`, and are never deleted. Name
them `{document_id}_{unix_ms}.json`, as the receipt notes are named, so two
notes for one document apply in time order.

### 6.1 `change_kind`

```json
{
  "schema": 1,
  "action": "change_kind",
  "document_id": "<the receipt, statement or attachment id>",
  "kind": "receipt | app_statement | bank_statement | other_attachment",
  "platform": "uber | bolt | freenow",
  "week_ending": "YYYY-MM-DD",
  "resolved_at": "<ISO 8601 timestamp, as toISOString() writes it>"
}
```

| Field | Rule |
|---|---|
| `schema` | `1`. Anything else is refused. |
| `action` | `change_kind`. |
| `document_id` | Required. The id on the Documents row, or a receipt's `receipt_id` from the Receipts tab. |
| `kind` | Required, one of the four. |
| `platform` | Required when `kind` is `app_statement`, one of the three, lower case. Ignored otherwise. |
| `week_ending` | Required when `kind` is `app_statement`, `YYYY-MM-DD` and a real date. Ignored otherwise. Not checked against a weekday, because a client's week can end on any day. |
| `resolved_at` | Required. A note older than one already applied to the same document is refused as stale; the same note delivered twice is reported applied and changes nothing. |

What the pipeline does, by where the document is now:

| From | To | What happens |
|---|---|---|
| An Attachment | another Attachment kind | Row updated, client folder copy moved into the new folder, review flag cleared unless there is still no client. |
| An Attachment | `app_statement` | Moved to the `statements` table, copy moved to `App Statements\{tax year}\{platform}\{platform}_{week}.pdf`. **This is how Paul supplies a missing week ending.** With no client it stays in `attachments`, marked. |
| An App Statement | `app_statement` | Platform and week changed on the row, copy moved to match. |
| An App Statement | `bank_statement` or `other_attachment` | Moved to `attachments`, copy moved. |
| An App Statement or Attachment | `receipt` | A `receipts` row under the same id from the archived document, **extracted on that poll, one OpenAI call**, and published to the Receipts tab. The Attachment's client folder copy is deleted, because the receipt gets its own on the firm's trigger. An item is published with `kind` `receipt`. |
| **A receipt** | an Attachment kind | **Paul's addition of 2026-11-27.** The receipt's status becomes `reclassified`, it becomes an Attachment under the same id, its client folder copy **moves** from `Receipts\` to the right folder, `receipts.filed_path` is cleared, and an item is published with `replaces_receipt` true. **Refused for a `discarded` or `pending` receipt**: my choice, section 11. |
| A receipt | `receipt` | Nothing; reported applied. |

**The archive copy never moves**, in any row of that table.

### 6.2 `attachment_deleted`

```json
{
  "schema": 1,
  "action": "attachment_deleted",
  "document_id": "<the statement or attachment id>",
  "resolved_at": "<ISO 8601 timestamp>"
}
```

| Field | Rule |
|---|---|
| `schema` | `1`. |
| `action` | `attachment_deleted`, spelt as Desktop's other two deletions are, `rule_deleted` and `mapping_deleted`. |
| `document_id` | Required. An App Statement or Attachment. **Not a receipt**: a receipt is deleted by the existing `discarded` note. |
| `resolved_at` | Required. The same note delivered twice is reported applied. |

**What it does, Paul's decision of 2026-11-27**: the row goes from whichever
table holds it, the client folder copy is deleted, and **the archive copy
stays**. An `attachment_events` row of act `deleted` keeps the row as it was
and the path of the copy removed. **A resend of the same bytes is then let
in**, as a resend of a discarded receipt is. **No item is published**: Desktop
started the delete and already knows.

### 6.3 The published item, for the Documents tab

One file per document, `Intellibills\Incoming\Attachments\{document_id}.json`,
ASCII JSON, written atomically by `publish_receipt()`. **Republished whenever
the document changes, so Desktop upserts by `document_id`.**

| Key | Value |
|---|---|
| `schema` | `1` |
| `document_id` | The id. |
| `kind` | `app_statement`, `bank_statement`, `other_attachment`, or **`receipt`, meaning it has become a receipt and should leave the Documents tab**. |
| `client_id`, `firm_id` | `UNKNOWN` and `UNATTRIBUTED` where no client could be resolved. |
| `source` | `email`, `phone`, `desktop` or `other`. |
| `original_filename` | As it arrived. |
| `received_at` | The email's received time, or the inbox file's time, ISO UTC. |
| `platform`, `week_ending` | On an App Statement where known, else `null`. |
| `needs_review` | `true` or `false`. |
| `review_reasons` | A list of sentences for the person, empty when not marked. |
| `client_copy` | The copy's place inside the client's `IntelliBooks\` folder, backslashed, e.g. `Bank Statements\barclays.pdf`, or `null`. Relative, because `Clients\` need not sit under the practice root. |
| `email_from`, `email_subject` | Or `null`. |
| `replaces_receipt` | `true` where this document was a receipt. **Desktop should drop the receipt with the same id** from the Receipts tab. |
| `published_at` | When this version was written. |
| `archive_path` | The archive copy, relative to the practice root, backslashed, as a receipt item's. |
| `image_media_type` | As a receipt item's. |

## 7. The cost per classification

**Not measured.** `ANTHROPIC_API_KEY` is not in `.env`, checked at 08:38 and
again later without printing any value, so none of the five approved calls
was made. **Every classification records its token counts** in an
`attachment_events` row of act `classified`, and the run summary in
`runs.ndjson` carries `classifier_calls`, `classifier_input_tokens` and
`classifier_output_tokens`, so the figure comes off the first live poll.

**What was done to keep it down**, my choices: a PDF is cut to its first page
before it is sent, and `max_tokens` is 60. **A duplicate is never
classified**: the hash checks run first. Stage two will want more than page
one and is a separate call.

## 8. The `Statements\` rename: built, tested on copies, and NOT run

**Where `Statements` is written**, enumerated with `git grep` over every
tracked file that is not a document, then read: `config.py`
(`CLIENT_STATEMENTS_FOLDER_NAME`, now `CLIENT_APP_STATEMENTS_FOLDER_NAME`, and
the comment above `CLIENT_INTELLIBOOKS_FOLDER_NAME`, corrected),
`worker\filing.py` (the one place it is joined into a path), `capture_report.py`
(prose only, left), and three test files. **In
`IntelliBooks-Desktop-v3.html`**, read only, `grep` finds `Statements\\` in the
handover pack readme text and the handover message, lines 5326 and 5328. Not
touched; the consultant session's.

**The migration**, `migrate_2026_11_27_app_statements_folder.py`, renames each
`Clients\{name}\IntelliBooks\Statements\` to `App Statements\` and repoints
`statements.filed_path`, after taking its own copy of the database. Dry run by
default; `--write` to change anything. Tested against temporary copies only.

**Dry run against a copy of the live database and the real client folders,
2026-11-27: nothing to rename, and it refuses.**

- **No `IntelliBooks\Statements\` exists in any client folder.**
- **The one live row's `filed_path` names a file that is not there**:
  `Clients\Test Sole Trader\IntelliBooks\Statements\2026-27\uber\uber_2026-04-12.pdf`.
  The file is at `Clients\Test Sole Trader\Statements\2026-27\uber\`, one
  level up, beside `IntelliBooks\`, in a folder dated 2026-10-19.
- **`Clients\Shaun Brzyski\Statements\2026-27\uber\` holds 14 Uber PDFs**,
  named by the Monday, with no database rows, dated 2026-11-10 and one
  2026-11-13. Nothing in this repository writes there.

**So the stop in brief section 5 is reached before Paul is asked to stop the
pipeline.** The decision is Paul's: whether those two `Statements\` folders
outside `IntelliBooks\` are where statements belong, or are to be moved into
`IntelliBooks\App Statements\`, and what the live row should then say.
**Recommendation**: move both into `IntelliBooks\App Statements\`, which is
where every App Statement now files, and repoint the row; the script would
need one more step for that, which I have not written because the decision is
not made.

**New App Statements already file into `App Statements\`** from this commit,
whatever is decided about the old ones.

## 9. Older failed receipts that are not receipts

Enumerated from the live `receipts.db` opened `mode=ro`, 2026-11-27.

| Status | Count |
|---|---|
| `ok` | 72 |
| `discarded` | 33 |
| `bank_attachment` | 15 |
| `failed` | 3 |
| `needs_review` | 0 |

The three failed rows:

| receipt_id | Client | File | What the retry does |
|---|---|---|---|
| `0e8fdbdc-1acb-4800-a469-c11734552e15` | Client_007 | `2026-10-20 HMRC Self Assessment account summary - screenshot (undated, date sent).jpeg` | Skipped: the stored reply is not usable, so it waits for review (flag H4) |
| `c1060e30-ef5b-4f93-a1ec-c111065fcad4` | Client_004 | `2026-08-31 Fuel and car wash receipts - photo of 4 receipts, 4 to 31 Aug 2026.jpeg` | Skipped, the same |
| `c81b87c0-c974-434e-ba89-db7b6ef5bf0d` | Client_004 | the same file again | Skipped, the same |

**So the retry reclassification changes 0 rows today.** The first is
probably a non-receipt by its name; it is not retried, so it is not
classified. **It can now be moved with a `change_kind` note** from the
Receipts tab.

**The classifier runs after the two retry skips, not before them**, and that
is my reading of "first". A declined row is selected on every poll and writes
nothing, so classifying ahead of the skip would be a paid call every five
minutes for each such row.

**A finding bigger than these three: Shaun's 14 Uber weekly statements are
`ok` receipts**, in `Clients\Shaun Brzyski\IntelliBooks\Receipts\2026-27\`.
The retry never looks at `ok` rows. **They can be moved one at a time with
`change_kind` from the Receipts tab** once Desktop has the button. Not counted
or listed further here, because the brief asked about failed rows.

## 10. Tests

**Red before green was broken, and this is the disclosure.** I wrote the
production code first and the tests after. **Discrimination is shown by
mutation instead**, as `CLAUDE.md` allows when a test cannot come first.

### 10.1 Suite totals

| When | Result |
|---|---|
| Before, `3fcc425`, 08:38 | 2125 passed, 2 skipped, 1717 subtests |
| After the code, before fixing existing tests | 32 failed, 2093 passed |
| After, 10:20, nothing committed | **2196 passed, 2 skipped, 1736 subtests** |

**Run it again after the commit.** `CLAUDE.md` records that two source guards
sweep the git-tracked set, so five new production files are invisible to them
until committed, and the run after the commit is the one that counts.

### 10.2 The new tests

`tests\test_attachments_stage_one.py`, 65 tests, every one a real poll through
`Routes` or a direct call, and **no real model call**: the classifier is a
fake, `tests\live_paths.py` sets the key empty for the whole suite, and
`tests\classifier_default.py` gives every other test a classifier that says
"receipt", which is the world those tests were written in.

- Each of the four outcomes over each of the three arrival routes, 12 tests.
- An App Statement whose week ending cannot be read is still an App Statement,
  marked. Bolt and FreeNow are marked.
- An unplaceable reply, four shapes, and one through a poll.
- The mail folder: receipt plus Bank Statement goes to `INBOX.Attachments`; an
  Attachment marked for review outranks a good receipt.
- A Bank Statement emailed twice is one row, and **the second is not
  classified**. The same for an Uber statement.
- The classifier unavailable: the email stays in INBOX with nothing written,
  the inbox file stays, the status file says "2 document(s) waiting", and an
  email with one waiting document is not half processed.
- TIFF and BMP become PNG; a PDF is cut to its first page.
- The call: no key, a refused key, a refused document, a failing service
  retried, a blip that clears, and one failure per poll.
- `change_kind` in every direction in section 6.1, re-delivery, staleness, and
  a missing week ending refused.
- Delete: row and copy gone, archive kept, applied once, resend let in.
- **Paul's instruction: an Attachment item lands in `Incoming\Attachments\`
  and never at the top level**, for every kind, and from the folder route; and
  a receipt still lands at the top, so the test cannot pass by publishing
  nothing there.
- The retry: a non-receipt is `reclassified` and not extracted; a receipt is
  retried as before; with no classifier it writes nothing.
- **A source guard**: in `app.py`, every function that extracts on arrival or
  retry classifies before it extracts, and `process_once()` classifies on
  three routes.

`tests\test_app_statements_migration.py`, 6 tests, against temporary copies
only: the folder and the row move together, a database copy is taken first, a
dry run changes nothing, a dangling `filed_path` refuses everything (today's
live state), an existing `App Statements\` refuses, and a `Statements\`
outside `IntelliBooks\` is reported and left.

### 10.3 Existing tests changed, each for a stated reason

| File | Why |
|---|---|
| `tests\test_capture_report.py` | A word for `reclassified`, required by its own guard; the folder name. |
| `tests\test_corrected_note.py`, `tests\test_post_time_client_copy.py` | `change_kind` and `attachment_deleted` join the applied outcomes. |
| `tests\test_embedded_shared_pipeline.py` | Five extracting paths, not four: `_change_to_receipt()`, wrapped. |
| `tests\test_one_ranking_both_paths.py` | `INBOX.Attachments` in the ranking. |
| `tests\test_note_fields.py` | `worker\attachments.py` reads note fields through the shared readers. |
| `tests\test_publish_trigger.py` | A fourth caller of `publish_receipt()`, `worker\attachments.py::_publish`. |
| `tests\test_stage4_client_copy.py` | The routes into `Clients\` changed; a fourth `find_blocker_by_hash()` call site. |
| `tests\test_step10f_duplicates.py` | The same fourth call site, in the guarded shape. |
| `tests\test_statement_client_copy.py`, `tests\test_statement_end_to_end.py` | `Statements` to `App Statements`. |
| `tests\test_statement_inbox_pair.py`, `tests\test_step10d_routing.py` | **Behaviour changed by Paul's answers**: an incomplete or unresolved App Statement is an `attachments` row marked for review, not a copy in `Review\`. The old assertions are struck through in place. |

**Guards that changed the code rather than the test**, because they were
right: `tests\test_fallback_accounts.py` caught my `Recorded.needs_review`,
one word for two things, and it is now `marked_for_review`;
`tests\test_publish_trigger.py` caught me calling `build_item()` and
`write_item()` directly, and Attachments now go through `publish_receipt()`;
`tests\test_schema_drift.py` caught two column orders in the new table that
matched an older table's anchor.

### 10.4 Discrimination: each old behaviour put back

Fourteen mutations through `tests\mutation_harness.py`, each against the whole
suite, each asserted to change one place, each restored byte for byte.

Run 09:23 to 10:08 GMT. **All fourteen caught, every one changed one place,
every one restored byte for byte.** Output kept at
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\4df3f92f-3aa5-4042-a00b-f922e3513ce1\scratchpad\mutations_10br.out`.

| Mutation | What it puts back or breaks | Tests that went red |
|---|---|---|
| email-route-ignores-the-classifier | A bank statement by email extracted as a receipt | 25 |
| embedded-route-ignores-the-classifier | The same, embedded image | 3 |
| folder-route-ignores-the-classifier | The same, Receipt Inbox | 3 |
| retry-ignores-the-classifier | An older failed non-receipt re-extracted | **1** |
| attachment-item-published-at-the-top-level | **Paul's instruction**: the item lands where Desktop takes it as a receipt | 13, both `TheExchangeFolderTest` tests among them |
| no-hash-check-on-the-new-tables | A Bank Statement sent twice is two rows | 4 |
| no-attachments-mail-folder | No `INBOX.Attachments` in the ranking | 3 |
| classifier-failure-defaults-to-receipt | The router's behaviour: no answer means receipt | 7 |
| week-ending-is-the-monday | The Monday instead of the Sunday | 5 |
| kind-change-copies-instead-of-moving | A kind change leaves the old copy behind | 3 |
| delete-keeps-the-client-copy | Delete leaves the client folder copy | 2 |
| receipt-to-attachment-keeps-its-status | The receipt is not marked `reclassified` | **1** |
| a-refused-document-waits | A 400 holds the email for ever | **1** |
| tiff-and-bmp-not-converted | TIFF and BMP sent as they are | 2 |

**Three are caught by one test each**, in bold. They are caught, and the cover
is thin; each is a single condition, so I did not add more.

**Two more on the migration**, 10:13 to 10:20: a dangling `filed_path` not
refused, and no database copy before writing. Both caught by their own test,
both one place, both restored. **Both also tripped
`tests\test_stage4_client_copy.py`'s client-folder guard, which showed it was
failing without any mutation**: the migration reads `config.CLIENTS_ROOT`, a
new route into `Clients\` the guard had rightly noticed. It is now in the
allowed set with its reason, and that change is in the suite total above.

## 11. Choices I made that are not settled anywhere

Each is small and stated so Paul can overturn it.

1. **`reclassified` counts as processed** in `PROCESSED_STATUSES`, by
   `discarded`'s own reasoning: the document was read when it arrived. Its
   words in the capture report are "Not a receipt".
2. **A `discarded` or `pending` receipt is refused** by `change_kind` to an
   Attachment. `ok` and `bank_attachment` are let through.
3. **A PDF is classified on its first page.**
4. **The picture limits, 5 MB and 8,000 pixels a side, are from memory and
   unchecked** against Anthropic's documentation. A larger picture is shrunk to
   a JPEG before it is sent.
5. **A 400, 413 or 422 is the document, not the service**, section 3.1.
6. **`processed_attachments.receipt_id` holds an Attachment's id** for an
   emailed Attachment, so the message-level duplicate check still works. The
   column name says receipt.
7. **`pipeline-status.json`'s `review_count` does not count Attachments
   marked for review.** It counts receipts, as before.
8. **No `Intellibills\Review\` copy is made for any Attachment.**

## 12. Flags, not fixed

1. **A restart without the key stops intake**, section 1.
2. **`INBOX.Attachments` and `INBOX.Possible Duplicate` are missing**, section 5.
3. **The `Statements\` folders outside `IntelliBooks\`**, section 8.
4. **Shaun's 14 Uber statements are `ok` receipts**, section 9.
5. **Republishing an Attachment logs a WARNING worded for receipts**,
   "receipt X is already published", from `_warn_if_already_published()` in
   `worker\publish.py`, which every `change_kind` now triggers. Harmless,
   misleading. **The fix is one line**: say "item" rather than "receipt".
6. **An Attachment under `UNKNOWN` cannot be given a client.** Neither note
   carries one. Delete it and resend, or a `client_id` field on `change_kind`.
7. **I did not re-read `inboxItems()` in `IntelliBooks-Desktop-v3.html`
   today.** The brief says it takes only top-level `.json` files, read
   2026-11-26; the subfolder rests on that.
8. **`pip install anthropic` upgraded `idna` from 3.13 to 3.20** as a
   dependency.
9. **`2026-07-25_BUILD_STATUS.md` and `2026-07-25_CONSOLE_DESIGN.md` were
   modified on disk during this session by another session.** Not mine, and
   not in the proposed commit.

## 13. The proposed commit

**Not made.** Waiting for Paul's yes.

```
feat(attachments): step 10br, Attachments stage one, the pipeline half

A Haiku classification call before the receipt extractor on every route.
Bank Statements and Other Attachments get their own table, client folders
and published items; App Statements read their Uber week ending; change_kind
and attachment_deleted notes. The Statements\ rename migration, not run.

Files: app.py, config.py, capture_report.py, schema_info.py, requirements.txt,
  migrate_2026_11_27_app_statements_folder.py, worker/attachments.py,
  worker/classification.py, worker/app_statement_period.py, worker/filing.py,
  worker/database/repository.py, worker/database/schema.py,
  worker/resolution/service.py, tests/classifier_default.py, tests/conftest.py,
  tests/live_paths.py, tests/test_attachments_stage_one.py,
  tests/test_app_statements_migration.py, and the eleven test files in 10.3
Suggested branch: feat/console-phase0, the branch already checked out

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
```

This report goes with it, or separately, as Paul prefers.
**`git push` is not proposed**; say if it should be.

## 14. My own mistakes

- **Production code before tests**, section 10.
- **I nested `TempEnvironment` inside subtests**, which the fixture refused;
  rewritten as one generated test per route.
- **A test sent `uber_pdf()` twice expecting a duplicate**, and PyMuPDF stamps
  each PDF it writes, so they were two documents. The test was wrong; fixed by
  building the PDF once.
- **A `sed`-style rewrite turned `\b` in a test string into a backspace.**
  Caught by the test itself.
- **I first named the review field `needs_review`**, the trap `CLAUDE.md`
  names. Caught by a guard.
- **I called `build_item()` and `write_item()` directly** before the guard
  showed `publish_receipt()` already did the job.
- **My first column reorder for the schema anchor made a new match with
  `receipts`.** Caught by the same test on the next run.

## 15. Confidence

**High** that nothing was written to the live database or outside the
repository: the database was opened read-only or copied, the IMAP read was a
folder listing, and the migration ran only as a dry run against a copy.
**High** that a non-receipt cannot reach the extractor by the four routes,
because the source guard, the per-route tests and the mutations agree.
**Medium** on the Uber week ending for statements unlike the 15 read: the
fallback route has been exercised only on hand-written text.
**Not measured**: the cost.
