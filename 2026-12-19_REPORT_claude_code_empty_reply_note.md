# Report: the empty reply note, and figures sent with a split photograph

Written 2026-12-19 by Claude Code, from `PROMPT_claude_code_2026-12-19_empty_reply_note.md`.
The brief names no report file, so I chose this name.
Branch `feat/console-phase0`, after `906dd9e`.

**Both parts built. Full suite: 2,478 passed, 2 skipped, 1,963 subtests,** run at about 20:25 GMT before the commit.
No live OpenAI call was made. The database was not read or written. The Receipt Inbox sidecars were read only.

**Confidence: high that both parts do what the brief asks.** This rests on tests that were red first and on eleven mutations, every one of them caught.
**High that no sidecar on disk states a figure today.** I counted all 105.
**Unchecked:** what the phone app writes when it is not in quick mode. See flag F1.

---

## Part 1: an empty list says the reader returned no receipt

### What was built

| File | Line | What |
|---|---|---|
| `worker/extraction/base.py` | 65-71 | `EMPTY_REPLY_NOTE = "the reader returned no receipt for this image"`, with the reason it covers the empty list only. |
| `worker/extraction/openai_vision.py` | 13 | Imports it. |
| `worker/extraction/openai_vision.py` | 224-231 | `if parsed == []:` raise `ExtractionReplyError("the reply is an empty list", raw_response=raw, note=EMPTY_REPLY_NOTE)`. This sits after the one-object unwrap and before the two-or-more path. |

`raised_extraction()` in `worker/extraction_pipeline.py` already uses an exception's own `note` where it has one, so nothing downstream changed.
- The status is still `failed`.
- The stored reply is still exactly what the model sent: asserted for `[]`, a fenced `[]` and `[ ]`.
- `ExtractionReplyError` is still permanent, so the read is not retried. Asserted: one call.

The brief's wording is used unchanged. Nothing in the code suggested a better one.

### The existing test

`test_an_empty_list_is_not_called_several` (`tests/test_list_reply.py:96`) asserts that an empty list's note is not `MULTIPLE_RECEIPTS_NOTE`. **The assertion is unchanged and still passes.** Its docstring said the empty list gets "the generic note", which is no longer true. That phrase is struck through and the new note is named.

### Tests

- `test_an_empty_list_says_the_reader_returned_no_receipt` (`tests/test_list_reply.py:105`). **Red before:** `AssertionError: None != 'the reader returned no receipt for this image'` on all three subtests. Green after.
- `test_an_empty_list_fails_with_a_note_paul_can_act_on` (`:282`), through the real Receipt Inbox route. **Red before:** `'the reader returned no receipt for this image' not found in ["extraction error: 'list' object has no attribute 'get'"]`, which is the live wording the brief quotes. Green after. It also asserts `failed`, one call, the reply stored as `[]`, and neither the attribute-error text nor the several-receipts note.
- `test_any_other_unusable_list_keeps_the_exception_s_own_text` (`:116`) holds the narrow scope. `["Shell"]`, `[42]`, `[[]]` and `[null]` carry no note, so they still get `extraction error: <message>`. **It passed before the change, as a scope guard should.** Mutation P1c shows it discriminates.

**The one-object unwrap and the two-or-more path are unchanged.** `AListOfOneIsItsObjectTest`, the 29 item 92 tests and the photo-of-four test all pass unedited.

---

## Part 2: figures sent with a split photograph become a note

### What was built

| File | Line | What |
|---|---|---|
| `worker/extraction_pipeline.py` | 842-850 | `_STATED_FIGURES`: supplier, date, net, VAT, gross. `client_id` is deliberately absent. |
| `worker/extraction_pipeline.py` | 853-886 | `stated_for_whole_image(asserted_values)`. It returns, for example, "the sender stated supplier Tesco, date 2026-08-01, gross 42.50 for the whole image, not for this receipt". Amounts are shown to two places. It returns None when no figure was stated. |
| `worker/extraction_pipeline.py` | 931-932 | In `process_several_receipts()`: the note is composed once per image, then `asserted_values` is set to None for **every record, record 1 included**. |
| `worker/extraction_pipeline.py` | 972, 977, 986 | All three calls to `process_extraction_result()` pass `stated_note=stated`, including both failed-record paths. |
| `worker/extraction_pipeline.py` | 357, 390-392, 493-497 | The new parameter `stated_note`, its docstring, and the line that adds it **after** the split note, inside the split block. It cannot appear on a photo that did not split. |

**A photograph that does not split is untouched.** `app.py` is not changed, and the single-receipt path never reaches `process_several_receipts()`. `test_a_photo_that_is_not_split_is_unchanged` asserts that the item's `asserted` is still the full dict, `client_id` included, with no stated note.

**What I did with the client id, and why.** It is not recited in the note, and it stays on every record as the record's own client.
- It is about the image, and that is exactly why it is right on each receipt: every split record already carries the photograph's client, copied off record 1.
- Reciting it would state, as a doubt, a fact each record already holds correctly.
- It is also why a split with no figures gets no note. The Receipt Inbox route puts `client_id` into `asserted_values` whenever the sidecar has one, which every sidecar on disk does, so the dict is almost never empty.

### Tests

`FiguresSentWithThePhotoTest`, 5 tests in `tests/test_several_receipts_one_image.py:373`. The tests write a real sidecar beside the image and drive the real inbox route.

| Test | Before | After |
|---|---|---|
| `..._as_a_note_on_every_record_and_as_data_on_none` | **red**: record 1 carried `{'supplier_name': 'Tesco', ...}` as `asserted` | green |
| `test_an_unreadable_record_off_the_photo_gets_it_too` | **red**: the stated note was missing on the failed record | green |
| `test_with_no_figures_sent_there_is_no_note` | **red**: `asserted` was `{'client_id': 'CLIENT001'}` | green |
| `test_the_client_is_kept_on_the_record_and_not_recited` | passed; it can only fail once a note exists | green; P2d proves it |
| `test_a_photo_that_is_not_split_is_unchanged` | passed; it holds existing behaviour | green |

### How often figures arrive

**Never, on the evidence on disk.** I read every sidecar under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\Receipt Inbox\`, both waiting and in `Processed\`. There are 105. I printed counts of keys only, not values.
- **None holds any of the five figure keys at the top level**, which is where `app.py:2689` reads them.
- Four hold a nested `asserted` key. All four are null, all four come from the phone app ("IntelliBooks Receipts v6", mode `quick`), and all four are in `Processed\`.

So Part 2 has no live input today. It covers a sidecar that does state figures at the top level.

---

## Mutation pass

Eleven mutations. Each was anchored on one unique match, its diff printed, and the file restored byte for byte. Each was run against `tests/test_list_reply.py` and `tests/test_several_receipts_one_image.py`.

| # | Mutation | Caught by |
|---|---|---|
| P1a | Empty-list check removed | `test_an_empty_list_says...`, `test_an_empty_list_fails_with_a_note...` |
| P1b | Raised with no note | the same two |
| P1c | Every list shorter than two gets the note | `test_any_other_unusable_list_keeps_the_exception_s_own_text` |
| P1d | The note stored in place of the reply | `test_an_empty_list_says...`, `test_an_empty_list_fails_with_a_note...` |
| P2a | Figures still passed as data | `..._as_data_on_none`, `test_with_no_figures_sent_there_is_no_note` |
| P2b | No stated note | `..._as_data_on_none`, `test_an_unreadable_record...` |
| P2c | Split note dropped, stated note kept | 8, among them every item 92 route test and `..._as_data_on_none` |
| P2d | Client id recited | 4, among them `test_the_client_is_kept_on_the_record_and_not_recited` |
| P2e | Failed records miss the stated note | `test_an_unreadable_record_off_the_photo_gets_it_too` |
| P2f | A note even when nothing was stated | `test_with_no_figures_sent_there_is_no_note` |
| P2g | Amounts not formatted | `..._as_data_on_none`, `test_an_unreadable_record...` |

None survived.

---

## What I could not check

- **What the phone app writes when it does state figures.** Every sidecar on disk is quick mode with `asserted: null`. I have not read the phone app.
- **What IntelliBooks Desktop does with an item's `asserted`.** Split records now publish `asserted: null`, which is what every route other than the Receipt Inbox has always published, so it is a shape Desktop already meets.

## Flags, not fixed

- **F1. The phone app and the pipeline may disagree on where the figures go.** The phone app writes a nested `asserted` key. `app.py:2689` reads `supplier_name`, `invoice_date` and the amounts at the **top level** of the sidecar. If the app ever fills `asserted`, the pipeline will not see a figure of it, and neither will Part 2. Today it is always null, so nothing is lost yet. Recommendation: read the phone app's non-quick sidecar, then make `app.py:2689` read the shape the app actually writes. That needs the phone app's code or a sample sidecar, and it is Paul's call whether to pursue it.
- **F2. `app.py:2691` carries an untrue comment.** "Will be used in shared function to detect mismatches." Nothing in `process_extraction_result()` compares a record against `asserted_values`. They are only written into the published item, through `make_enriched_sidecar()` (`worker/filing.py:652`). Recommendation: replace the comment with what the values do. It is a one-line comment change.
- **F3. The automatic retry's own wording.** `_retry_failed_receipts()` writes `auto-retry extraction error: {exc}` (`app.py:1934`) and does not read an exception's `note`. For an empty list that will now read "auto-retry extraction error: the reply is an empty list", where it read the attribute error before. That is readable. The status is not changed by the retry, as before. No action recommended.

## My own mistakes

- **None in the code that I know of.** Both parts were written red first.
- Two of Part 2's five tests passed before the change. One is the unsplit test, which holds existing behaviour. The other, the client test, can only fail once a note exists. I said so above rather than counting them as red, and mutations P2d and P2c show both discriminate.
- **The tool told me `openai_vision.py` had changed on disk since I last read it.** I checked `git diff` before going on: the only change was my own hunk. The earlier difference was the line endings my last commit normalised.
