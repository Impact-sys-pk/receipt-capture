# Platform statement duplicates, and the backfill's effect on the 14 receipts

Claude Code, 2026-11-30, from `PROMPT_claude_code_2026-11-30_platform_statement_duplicates.md`
and D21 of `2026-11-29_NOTE_client_folder_structure.md`. Run as an AUTOMATIC task.

**Commits on `feat/console-phase0`:** `88245ba` (D21b) and `2042650` (D21a and D21c).
**Suite, run again after the second commit:** 2320 passed, 2 skipped, 1849 subtests.
**Nothing was written to `C:\Intellibills\db\receipts.db` or into `Clients\`.** I checked
that afterwards read-only. `statements` holds 1 row, `bank_attachment` receipts number 15, and
there are no `pointed` or `replaced` events.

`2026-07-25_BUILD_STATUS.md` is the consultant session's to mark, so it was not touched.

## 1. D21a: a second file for a week already filed replaces it

### What I established first, and what I chose

- **The row keeps its id.** The `statements` row found for the client, platform and week
  keeps `statement_id`, `client_id`, `platform`, `week_ending`, `status` and `created_at`.
  Only `source`, `file_hash`, `file_path` and `filed_path` are updated, by
  `Repository.replace_statement_file()`. The same transaction writes a `replaced` event
  holding the row as it was. A bank line whose `docId` names the kept id still finds it.
- **The arriving id is pointed at the kept row.** On the attach route, IntelliBooks
  Desktop has already put the new id on its bank line. A `pointed` event under that id
  names the kept row. `resolve_document()` in `worker\attachments.py` follows it, one step
  only.
- **What removes the earlier client folder copy.** Nothing existing fitted exactly.
  `remove_attachment_client_copy()` deletes one copy, but it takes a whole record, and the
  replacement needs the order below, so I wrote it as a short step in
  `_replace_statement()`. The order:
  1. Copy the new file in under a free name.
  2. Delete the old copy.
  3. Rename the new copy to the plain `Uber_{week}.pdf` if that name is now free.
  4. Update the row.
  5. Write the pointer.
  6. Republish the kept row.

  A failure at step 1 leaves the old copy in place. **The archive keeps both files.** The
  old archive copy is never touched and the `replaced` event names it.
- **Which routes.** Paul's decision says both, and the case is the same on every arrival
  route. So it is on all four places that record a new arrival: the attach route, the
  email route, and the inbox route twice (the capture app's statement sidecar, and a
  document the classifier calls an App Statement). **It is not on the two routes that turn
  an existing receipt into a document**, `reclassify_failed_receipt()` and
  `_receipt_to_attachment()`. Desktop holds that receipt under its own id, and an item
  republished under the kept id would not tell it to drop the receipt. Those two still
  file beside the first as `-2`, as today. A syntax-tree test holds that set of six
  callers.
- **What the operator sees.**
  - On the attach route, the message and the document move to
    `Intellibills\Attached\processed\` as for any other attach. Nothing goes to `failed\`.
  - `run.log` gets one INFO line, "App Statement replaced: ...", naming both ids, the
    removed copy and the kept archive copy.
  - The kept row's item is republished to `Intellibills\Incoming\Attachments\`, so the
    Documents tab shows the newer file under the same document.
  - The `attached` note at Post is answered for both bank lines, the first id and the new
    one.
  - **One thing reads worse than it should**: see flag F1.

### What follows from the design

- **The old bytes sent again replace back.** After a replacement the old hash is on no
  row, so the earlier file is a different file for that week. This fits D21a: one file
  per week, always the newest.
- **If a week already has two rows, the oldest is replaced** and a WARNING names them all.
  The live database has no such week (read-only query, 2026-11-30), and the 14 backfill
  rows are 14 distinct weeks.

## 2. D21b: the backfill sets the 14 to `reclassified`

`--write` now also runs `UPDATE receipts SET status = 'reclassified'` for each matched
receipt. The write only applies where the status is still `bank_attachment`, and it is in
the same transaction as the inserts. If one receipt changed after the plan was read,
nothing is written. The read-back checks the status. Each planned row in the dry run now
prints `receipts.status bank_attachment -> reclassified`.

### What else this changes

- **It is a write to `receipts`.** The database copy taken first covers it.
- **The tests counting `receipts.status` writers had to be told.** `tests\test_capture_report.py`
  required exactly three writers, all in `worker\database\repository.py`. The backfill is a
  fourth and cannot use the repository without importing `config`. It is named and counted
  as the one exception, and the value it writes is held equal to `config.RECLASSIFIED_STATUS`.
  `tests\test_attached_document.py`'s list of every selector of `receipts` gains the
  backfill's `apply()`, for its read-back. Both tests failed first, which is them working.

### Every reader of `bank_attachment`, checked against `reclassified`

Found with `git grep` over production Python, tests and archive excluded. The non-Python
search found no file. IntelliBooks Desktop mentions the word twice, both in comments, and
never reads the database.

| Reader | Effect on these 14 |
|---|---|
| `capture_report.py` `OUTCOMES`, and the `bank_attachment` branch of `why_for()` | The sentence becomes "Not a receipt: ...", which is the purpose. |
| `config.HASH_DUPLICATE_STATUSES`, through `find_blocker_by_hash()` | Those bytes stop blocking as a receipt. They are blocked instead by `find_document_by_hash()`, which finds the new `statements` row. That holds on every route. On the attach route it is D21c, so the id is pointed, not refused. |
| `_apply_attached_note()` in `worker\resolution\service.py` | Not reached: `_attached_note_for_a_document()` answers first, because the `statements` row shares the id. If it were reached, `reclassified` fails the copy gate in `worker\client_copy.py`, so it would copy less, not more. |
| `worker\client_copy.py`, the status gate | Lets `ok` and `bank_attachment` through. `reclassified` is refused. Not reached, as above. |
| `PROCESSED_STATUSES` and `count_processed_today()` | Counts by `created_at` today. These rows were created on 2026-11-22, so no count moves. |
| `find_by_transaction_loose()` | Joins `extractions`. These rows have none, under either status. |
| `migrate_2026_11_29_client_folders.py` `STALE_STATUS` | Acts only on rows with a `filed_path`. These 14 have none. |
| `worker\attached.py` writer | Writes the status; does not read it. |

## 3. D21c: a byte-identical re-attach is logged and answered

### What "points the id at the document already filed" means in the tables

There is no new row and no new column. It is one `attachment_events` row:

- `document_id` = the id Desktop minted
- `act` = `pointed`
- `detail_json.document_id` = the document already filed
- `reason` = `same_bytes`

`resolve_document()` follows it. Two places use it: the attach route's re-delivery check,
so a resent message writes no second pointer, and `_attached_note_for_a_document()`, so
the note at Post is answered and its INFO line names both ids. `find_document()` itself
does not follow pointers, so a Delete or a change of kind can only reach a document by its
own id.

### Where the duplicate's file and message go

To `Intellibills\Attached\processed\`, both of them, because the outcome is recorded. The
bytes are not archived a second time, because the archive already holds them. The log line
is a WARNING naming both ids and the filed copy. It is not quiet.

### What is still loud, and why

If the same bytes are already a **receipt** (`ok` or `bank_attachment`), the message is
still refused into `failed\`. D21c is about the document already filed, and pointing a
document id at a receipt would put a receipt where a document is expected. **Until the
backfill's `--write` runs, Shaun Brzyski's 14 are such receipts.** After it they are not.
See flag F2.

## Evidence

- **Tests:**
  - 20 new tests and 6 changed, counted by hand from the diff:
    - `tests\test_attached_app_statement.py`: 16 new, 1 changed, 1 replaced.
    - `tests\test_backfill_app_statements.py`: 2 new, 3 changed.
    - `tests\test_attachments_stage_one.py`: 2 new.
    - The two guards, `tests\test_capture_report.py` and `tests\test_attached_document.py`:
      1 changed each.
  - The one test that asserted the old refusal,
    `test_bytes_already_an_app_statement_are_refused`, failed against the new code. That
    is the decision changing. It was replaced by `TheSameBytesArePointedTest`, and the
    reason is kept in that class's docstring.
- **Mutations:**
  - 16 mutations, each anchored to a single place, with its diff printed. Every one was
    caught.
  - The harness is
    `C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\5c61674f-5f4d-47df-b68c-246337e49167\scratchpad\mutate_d21.py`.
  - The tests were written after the code, so this is the substitute for red-first.
  - At first, two arrival routes (email, and the inbox route via the classifier) had no
    test. Switching their `replace_same_week` off would have gone unnoticed, so I added
    `test_two_downloads_of_one_uber_week_by_email_are_one_row` and `..._by_the_folder_...`.
    Mutations M15 and M16 now fail them.
- **Live dry run**, read-only: 14 files, 14 rows to write, 14 status changes, 0 refusals.
  The 14 receipts match exactly those 14 files.

## Mistakes, mine

- **The last report put `bank_attachment` receipts at 14. The live total is 15.** The
  fifteenth is a Client_004 bank-line attachment created 2026-09-11, a receipt image and
  not a statement. The backfill does not touch it. 14 is the Client_007 count, and I wrote
  it without that scope.
- One test used the literal production firm id. `tests\test_test_firm_id.py` caught it and
  it now reads the id off the fixture's client.
- I wrote the code before its tests, so the evidence is the mutation table and not
  red-first output.

## Flags

**F1. A replacement logs a WARNING from `worker\publish.py` worded for an auto-retry.**
Republishing the kept row trips `_warn_if_already_published()`: "already published ...
Publishing again overwrites it, which is deliberate: an auto-retry that turns a failed
receipt into an ok one ...". Every republish of a document does this today, a change of
kind included, so it is not new. But the replacement now does it every time, and the
wording is wrong for it. **Recommendation:** let `publish_document()` pass a reason, so
that line reads "republished: the file was replaced" at INFO. That warning was a stage 4
deliverable, so changing it is your call and I have not.

**F2. A byte-identical attach whose bytes are a receipt still fails twice.** The message
goes to `Attached\failed\`, and the `attached` note at Post then goes to
`Resolutions\failed\`. This is D21c's fault shape, left for receipts. After the backfill,
only an `ok` receipt can cause it: a statement first emailed and read as a receipt, then
attached. **Recommendation:** leave it loud. That case means the receipt is wrong, and
`failed\` is where you would want to see it. It needs your word.

**F3. The attach route with no `kind` checks no hash at all.** This is the
`bank_attachment` route. The same document attached to two bank lines writes two receipts
and, at Post, two client folder copies. It predates this work and the brief does not
cover it. **Recommendation:** give it D21c's treatment, pointing the second id at the
first receipt. That is new design for receipts, so I have not built it.

**F4. A change of kind into an App Statement for a week already filed still files
beside, as `-2`.** `apply_change_kind_note()` and the two receipt-conversion routes do not
replace. **Recommendation:** decide whether D21a covers a change of kind. If it does,
which row survives needs your word, because both already have ids that Desktop shows.

**F5. Unchecked: whether IntelliBooks Desktop needs anything for a pointed id.** View
finds the file by name, which the brief records as checked. I have not read whether
anything else in `IntelliBooks-Desktop-v3.html` expects a bank line's `docId` to match an
item in `Intellibills\Incoming\Attachments\`. A pointed id never gets an item of its own.
That file is the consultant session's to read.
