# Report: item 92, several receipts on one image

Written 2026-12-19 by Claude Code, from `PROMPT_claude_code_2026-12-19_item_92_several_receipts_one_image.md`.
The brief names no report file, so I chose this name.
Branch `feat/console-phase0`. The single-object-list brief ran first and is commit `a07822c`.

**Built. Full suite: 2,470 passed, 2 skipped, 1,956 subtests, finished by 19:43 GMT on 2026-12-19.**
No live OpenAI call was made. The database was read and not written.

**Confidence: high that the nine requirements hold in the pipeline.** This rests on 24 new tests, the full suite and eleven mutations.
**Medium on what IntelliBooks Desktop shows.** I read its code but did not run it.
**Unchecked:** what gpt-6-luna actually returns for a real photo of several receipts, or for a parking page.

---

## 1. What was built, file and line

| File | Lines | What |
|---|---|---|
| `worker/extraction/base.py` | 55-58 | `MULTIPLE_RECEIPTS_NOTE` comment: it is now the fallback for a caller that does not split. |
| `worker/extraction/base.py` | 85-113 | `SeveralReceipts(ExtractionReplyError)`: it carries `readings`, one per object. Each reading is an `ExtractionResult` or, for an object that could not be read, an `ExtractionReplyError`. It is still permanent and still carries `MULTIPLE_RECEIPTS_NOTE`. |
| `worker/extraction/base.py` | 115-118 | `split_note(position, count)`: "receipt 2 of 4 read off one image: check it against the photograph before it is posted". |
| `worker/extraction/openai_vision.py` | 14 | Imports `SeveralReceipts`. |
| `worker/extraction/openai_vision.py` | 39-43 | The instruction's comment now says item 92 is built. |
| `worker/extraction/openai_vision.py` | 224-246 | A list of two or more: each entry is read by `_result_from()`. An entry that is not an object, or fails to read, becomes an `ExtractionReplyError` holding the whole reply. Then `raise SeveralReceipts`. A list of one, and the empty list, are unchanged from `a07822c`. |
| `worker/extraction/openai_vision.py` | 253-294 | `_result_from(parsed, raw)`: the existing post-processing, moved unchanged into a method so it runs once per object. |
| `worker/extraction/retry_helper.py` | 11, 77-84 | `except SeveralReceipts`: it logs at INFO and re-raises. It is not retried, and it is not logged as the ERROR a fault gets. |
| `worker/extraction_pipeline.py` | 356, 382-388 | `process_extraction_result(..., split_note=None)` and its docstring. |
| `worker/extraction_pipeline.py` | 483-492 | With `split_note`, an `ok` validation becomes `needs_review` (option R) and the note is appended. Other statuses keep their own status. |
| `worker/extraction_pipeline.py` | 836-929 | `process_several_receipts()`. Record 1 is the existing row. Records 2 to N are new rows: `save_receipt()` with record 1's message, filename, `file_path`, `file_hash`, firm, client and source, each counted in `receipts_created` and logged `created`. Each record goes through `process_extraction_result()` with its own note. An unreadable object goes in as a failed record. A raise on one record is caught and that record is made `failed` if it has no extraction yet. Returns the statuses. |
| `app.py` | 30, 34-36 | Imports. |
| `app.py` | 641-653 | Route 1, change of kind (`_change_to_receipt`). |
| `app.py` | 2311-2325 | Route 2, embedded images in an email. The statuses join `email_outcomes`. |
| `app.py` | 2718-2731 | Route 3, the Receipt Inbox. The existing `finally` moves the pair once. |
| `app.py` | 2994-3008 | Route 4, email attachments. The statuses join `email_outcomes`. |

Each handler sits immediately before that route's `except Exception`, inside the innermost `try` around the extraction call.

**Not changed, on purpose:** `_retry_failed_receipts()`, the automatic sweep, at `app.py:1845`. See requirement 9.

## 2. The nine requirements

1. **N objects give N records, for any N.** This is tested at 2, 3 and 8, on all three arrival routes, and on the change of kind with 2. The reader is tested at 2, 3, 4 and 8.
2. **One archive file.** The tests count files under `FILES_DIR` after each split: always one. Records 2 to N copy record 1's `file_path` and save no file.
3. **N rows with their own ids, one path, one hash.** This is asserted on each route. Mutation M4, which gives records 2 to N another path, is caught by six tests.
4. **Each record is read and validated on its own.** One record passes validation while its neighbour fails, each with its own reason. An unreadable object is its own failed record. A pipeline raise on record 2 leaves records 1 and 3 complete.
5. **Every record reaches Review with "receipt k of N read off one image".** A complete, valid record is `needs_review`, never `ok`. Published items carry the note in `NOTES_KEY`.
6. **No new columns.** `schema.py` is untouched.
7. **Each record publishes its own item, with the one archive address.** Asserted on `ARCHIVE_PATH_KEY` for every item.
8. **Work for the image happens once.** See section 3.
9. **The sweep never splits.** A failed photo whose stored reply is a list is not read again. An existing receipt that the sweep reads again, and that now comes back as several, is not split. It stays `needs_review`, gains one failed extraction row, gets no new receipt rows, carries no split note and publishes nothing.

**The live database, read-only at 17:57 GMT:** 2 receipts are `failed` or `needs_review`. One carries the multiple-receipts note. Neither is inside the sweep's 7-day window, so neither will be read again.

## 3. The set of routes into extraction, enumerated

Every call to `extract_with_transient_retry` in `app.py`, from the syntax tree, with its enclosing function. There are 5:

| Line | Function | Splits |
|---|---|---|
| 639 | `_change_to_receipt` (change of kind) | yes |
| 1845 | `_retry_failed_receipts` (the sweep) | **no, deliberately** |
| 2268 | `process_once`, embedded images | yes |
| 2696 | `process_once`, Receipt Inbox | yes |
| 2968 | `process_once`, email attachments | yes |

Outside `app.py` the only other caller is `probe_extract.py`, a probe that writes nothing. The existing guards (`test_embedded_shared_pipeline`, `test_attachments_stage_one`) already held the count at 5 and the owners, and still pass.

**The new guard** `EveryArrivalRouteSplitsGuard.test_the_set` finds the innermost `try` around each of the five calls. It asserts:
- exactly four have an `except SeveralReceipts`;
- the one without it is `_retry_failed_receipts`;
- the total is 5.

A sixth route added without a handler turns it red. A second test asserts the handler comes before the catch-all.

**Work done once per image**, and where:
- **Email move:** after each message, by `_worst_outcome_folder(email_outcomes)`, once per message. The split statuses join that list as one image's outcomes.
- **Inbox pair move:** the inbox loop's existing `finally`, once per pair.
- **Attachment marked processed:** passed on record 1 only (`attachment_id=None, file_hash=None` for records 2 to N). `mark_processed()` is `INSERT OR IGNORE` on `(message_id, attachment_id)`, so this is belt and braces. See M3 in section 5.

## 4. The questions the design left open

**The existing no-count test.** `test_the_note_states_no_count` (`tests/test_list_reply.py:113`) asserts that `MULTIPLE_RECEIPTS_NOTE` holds no digit. **Kept.** That note is now only the fallback, for a caller that does not split, and that caller still has no count it can stand behind. The count is now claimed by `split_note()`, held by a new test beside it, `test_the_split_note_states_which_of_how_many`.

`test_a_photo_of_four_is_one_call_failed_and_says_so` asserted the old behaviour, one failed record. It is rewritten as `test_a_photo_of_four_is_one_call_and_four_records_for_review`.

**The client folder copy.** `copy_for_published_receipt()` copies only an `ok` or `bank_attachment` receipt, so nothing is copied at intake. Asserted by `test_no_client_folder_copy_is_written`. **After Review**, each record Paul approves is copied under its own composed name. **A photo of four approved four times becomes four copies of the same photograph in the client folder.** The code allows that. Whether he wants it is his call, and I have not changed it: see flag F1.

**The duplicate checks.**
- *Within one image:* two identical receipts on one photo. The second is `possible_duplicate` of the first, through the existing transaction check (`find_by_transaction_loose`, which has no status filter).
- *The same photo again, while no record is `ok`:* `find_blocker_by_hash` blocks only on `ok` and `bank_attachment`, so it is read again. That gives N more records, each `possible_duplicate` of its twin.
- *The same photo again once any record is `ok`:* refused by the hash check, as any resend is.

All three are tested.

**IntelliBooks Desktop with two Review rows from one photograph.** I read `IntelliBooks-Desktop-v3.html` and did not run it.
- Review rows are keyed by receipt id, so each record is its own row.
- `parseItem()` shows the notes in the Review queue, so the "k of N" note is visible there.
- `discardReviewReceipt` writes a resolution note by receipt id and removes only that record's item.
- The archive file is used only for View, and the pipeline never deletes it (`discard_receipt()` says so on every path). Discarding one record leaves the photograph for the others.
- "Also delete the copy in the client folder" acts on that receipt's own `filed_path`. That is empty for a record that never went `ok`.

**The rule for a route whose records end with different statuses.** The code settles this, so I have not put it to Paul.
- *Email:* the email goes to the folder of the worst outcome, through the existing `EMAIL_OUTCOME_FOLDERS` ranking. That is the same rule an email with several attachments already follows. Under option R no record is `ok`, so a split email lands in Failed Processing if any record failed, otherwise Needs Review (or Possible Duplicate where that is the worst).
- *Receipt Inbox:* the pair always goes to `Processed\`, whatever the statuses.
- *Change of kind:* one message, "Changed to a receipt and read as N receipts off one image, each for Review."

**A page listing several separate charges.** This would split only if the model returns a list for it. Amendment 660 measured both parking pages coming back as one object with every figure null, so as measured it does not split. **Unchecked live:** the instruction now in the prompt asks for an array when the image shows "more than one separate receipt", and whether the model treats a page of charges as that is a property of the model. If it does, the page becomes N records, all in Review, which delivers amendment 661 decision 1 by accident. Measurable only with a live call, which this brief did not allow.

**Section 20.** I read 20.1 and 20.2 before building. Nothing contradicts the work. One observation, not a contradiction: the single archive file is named `{receipt_id}_{filename}` after **record 1's** id, so records 2 to N point at a file named after another record. Section 20.1 says one file per document and that still holds.

## 5. Tests

**New: `tests/test_several_receipts_one_image.py`, 24 tests.**
- `TheReaderTest` (5):
  - one reading per object for N in 2, 3, 4 and 8;
  - still a reply error with the old note;
  - an unreadable object is kept;
  - post-processing runs per object;
  - the retry helper logs INFO, not ERROR, and calls once. This last test was added after M7 survived.
- `EveryRouteSplitsTest` (5): inbox, attachment, embedded, the 2, 3 and 8 cases, and no client folder copy.
- `PerImageWorkOnceTest` (3): email moved once on the worst outcome, attachment marked once against record 1, inbox pair moved once.
- `OnePassesAnotherFailsTest` (3): own status and reason, every record stores the whole reply, a raise on one record does not take down the others.
- `DuplicatesTest` (3): as in section 4.
- `TheChangeOfKindRouteSplitsTest` (1).
- `TheSweepNeverSplitsTest` (2).
- `EveryArrivalRouteSplitsGuard` (2).

**Changed:**
- `tests/test_list_reply.py`: the photo-of-four test rewritten, the no-count test kept with a docstring, the split-note test added.
- `tests/test_vat_rates.py`, `CallSiteTest`: reads `OpenAIVisionExtractor._result_from`, where the post-processing now lives.
- `tests/test_validation_reason_logged.py`, `test_the_event_log_call_passes_a_review_reason`: narrowed to the `_log_receipt` call inside `process_extraction_result`. `process_several_receipts` adds a second `_log_receipt` call, for `created`, which carries no review reason.

**Mutation pass.** Eleven mutations, each anchored on one unique match, diff printed, file restored byte for byte, run against the two item 92 test files.

| # | Mutation | Caught by |
|---|---|---|
| M1 | Option R off: a complete split record stays `ok` | 12 tests, among them every route test, both within-image duplicate tests, the change of kind |
| M2 | Split note not added | 9, among them every route test and the rewritten photo-of-four test |
| M3 | Records 2 to N keep `attachment_id` and `file_hash` | **none: equivalent.** `mark_processed()` is `INSERT OR IGNORE` on `(message_id, attachment_id)`, so the later inserts are ignored. Different only if record 1 raised before marking, which leaves the attachment marked against record 2 instead. Same effect on deduplication. |
| M4 | Records 2 to N point at another path | 8, among them every route test |
| M5 | Unreadable object dropped instead of kept | `test_an_unreadable_object_is_kept...`, `test_each_record_has_its_own_status_and_reason` |
| M6 | Inbox route has no split handler | 12, among them `test_the_set` and `test_inbox` |
| M7 | Retry helper logs a split as ERROR | **survived first time.** Added `test_the_retry_helper_logs_a_split_as_information_not_an_error`, which then caught it |
| M8 | A stored list reads as usable | `test_a_stored_list_is_still_not_usable_to_the_retry_sweep`, `test_an_existing_receipt_read_again_as_several_is_not_split` |
| M9 | Record 1 gets a fresh id too | 16 |
| M10 | A record that raises is skipped instead of failed | `test_a_record_that_raises_in_the_pipeline_does_not_take_the_others_down` |
| M11 | Every entry read from the first object | 16, among them all three reader tests that look at values |

**Full suite:** 2,470 passed, 2 skipped, 1,956 subtests, about four minutes. **I will rerun it after the commit**, because this change adds a file and two source guards sweep the tracked set.

The tiebreak failure in `probe_image_quality.py` that my last two reports carried has gone. Someone else has changed line 167 to `ORDER BY extracted_at DESC, rowid DESC`. I did not touch that file.

## 6. What I could not check

- **What gpt-6-luna returns** for a real photograph of several receipts, for the Bearwood Tyre Centre pair, and for a page of parking charges. No live calls.
- **IntelliBooks Desktop on screen.** Read, not run.
- **A real IMAP move.** Tested with the existing stub, which models the copy, delete and expunge.

## 7. Flags, not fixed

- **F1. Client folder copies.** A photo of N receipts approved N times becomes N copies of one photograph under `Clients\`. Paul's decision: leave it, or copy the photograph once for the set.
- **F2. The inbox sidecar's `asserted_values` go to every record.** The sidecar describes the image as one receipt. `process_extraction_result()` passes them to `make_enriched_sidecar()`, which writes them into each published item as `asserted` (`worker/filing.py:652`). Nothing in the pipeline checks a record against them. **What Desktop does with `asserted` I have not read.** If it displays or compares them, N-1 of the records will show a figure that belongs to another receipt. Recommendation: pass no assertions to a split record. This is a one-line change, but it alters behaviour the brief did not ask about, so it needs Paul's yes.
- **F3. The sweep's note wording changes.** For a list reply, the sweep's failed-row note was "the reply is a list of N entries, not one receipt's fields". It is now "the reply is a list of N receipts off one image", because the sweep now meets `SeveralReceipts`. The status and the behaviour are unchanged.
- **F4. The archive file is named after record 1's id.** See section 4. No action recommended. The address is the link, and renaming would break section 20.1's rule.
- **F5. A resend before any record is `ok` doubles the set.** It gives N more records, each flagged `possible_duplicate`. This is the existing hash rule applied, not new, but it multiplies with N.

## 8. My own mistakes

- **Red before green was broken for the reader.** I wrote the `SeveralReceipts` change in `openai_vision.py` before its tests. I proved it afterwards by mutation instead (M5, M11 and M7).
- **Some tests passed before the routes were wired.** The first red run was 15 failed, 11 passed. These passed before wiring and so proved nothing at that point: the three `PerImageWorkOnce` tests, the stored-reply test, the handler-order guard and the stored-list sweep test. The mutation pass is what shows they discriminate now (M6, M8, M9).
- **My first guard was wrong.** It counted the outer `try` blocks and put `process_once` among the non-splitting routes. Rewritten to use the innermost `try` around each call, with the count of 5 asserted.
- **My first sweep test expected the wrong thing:** `failed` plus `MULTIPLE_RECEIPTS_NOTE`. The sweep actually writes a failed extraction row with `update_status=False` and its own note. I corrected the test to the code, after reading `_retry_failed_receipts()`.
- **The sweep test's fixture wrote a dummy `.pdf`,** which the PDF reader could not open, so the test failed for a reason unrelated to the behaviour. Repointed to a `.jpg`.
- **An assertion used `split_note(1, n)[:9]`,** which is "receipt 1" and matched nothing useful. Replaced with "read off one image".
- **M7 survived:** the log level had no test. Added.
- **F2 was first drafted wrongly** in this report, saying each split record is "checked against" the asserted values. I had not read what they do. On reading `make_enriched_sidecar()` they are only written into the item. Corrected before commit.
- **The full suite first ran with two guards red,** `test_vat_rates` and `test_validation_reason_logged`. Both were reading code I had moved. Both were adjusted to read the new place, and I did not weaken them.
