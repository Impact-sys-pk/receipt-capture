# Report: a raised extraction must not vanish

Written 2026-11-15, 10:31 to 11:46 GMT by the clock (Europe/London; the
Windows shell prints `GMTST`, GMT Standard Time). By Claude Code, for the
consultant session. Brief:
`PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md`.

**This report is uncommitted.**

| Part | What | Commit |
|---|---|---|
| 1 | A raised extraction is published as `failed`, with the model's reply kept | **`3fe5540`** |
| 2 | A failure a second attempt would meet again is not retried | **`51f0d5f`** |
| 3 | A reply that is a list of several entries fails with its own note | **`a3e4b5d`** |
| 4 | What assumes one receipt per file | **No commit. A report only; nothing was changed** |

**Paul must restart the pipeline to get any of this.** It runs the code it
started with. Until then, a photo of several receipts behaves exactly as it
did at 10:19.

**What each claim rests on.** Parts 1 to 3 rest on the suite: red before green,
then mutations through `tests\mutation_harness.py`, each anchored once and each
caught by the test written for it. The suite was run after each commit, and
each commit adds a file. **Where Paul sees the note in Desktop rests on reading
the HTML. Nobody has seen it on screen** (section 3.2). Part 4 is a subagent's
enumeration, and I checked three of its claims against the code (section 4).

Suite: **1910 passed this morning; 1918 after part 1, 1925 after part 2, 1931
after part 3**, each with 2 skipped.

---

## 0. The brief's account, checked

I read all of it myself, read-only.

- **Receipt `c1060e30-ef5b-4f93-a1ec-c111065fcad4`**: `Client_004`, `source`
  `desktop`, `status` `failed`, `filed_path` NULL. One extraction row,
  `openai_vision`, `raw_response` `'list' object has no attribute 'get'`, 36
  characters. Its `validation_notes` are `extraction error: 'list' object has no
  attribute 'get'`. **No categorisation, no `publish_events` row, no
  `resolution_events` row.**
- **`C:\Intellibills\logs\run.log`, lines 47956 to 47980**, printed whole.
  There were three `HTTP/1.1 200 OK` posts to OpenAI, at 10:19:49, 10:19:55 and
  10:20:05. There are two `extraction attempt N failed, retrying` lines, then
  `extraction failed after 3 attempts`, then a traceback ending at
  `openai_vision.py` line 182, `net = parsed.get("net_amount")`. Then
  `inbox original moved out of the inbox: ...\Receipt Inbox\Test Sole
  Trader\Processed\...`, and `run complete (22.8s)`.
- **Three things the brief did not say.** All three OpenAI calls returned 200,
  so the provider answered every time and was charged for every time. The same
  run also logged `retrying 1 receipt(s) with older pipeline_version`. And the
  file was a desktop import, so the route was the capture inbox.

**Every sentence of the brief's account is true.**

---

## Part 1. `3fe5540`

### 1.1 Where the exception was caught, and why nothing was published

Every route wrapped `extract_with_transient_retry()` **and**
`process_extraction_result()` in one `try`. A raise from the extraction went to
the route's own `except`. That branch wrote a `failed` extraction row with
`raw_response=str(exc)`. The capture route also copied the file into
`Intellibills\Review\`. **None of them called `publish_receipt()`.** The only
publish for a receipt that did not reach `ok` is inside
`process_extraction_result()`, and a raised extraction never got there.

`_publish_unpublished_receipts()` cannot rescue such a receipt either. It
selects through `get_unpublished_ok_receipts()`, which takes `ok` receipts only.

### 1.2 The set of routes, from the syntax tree

I walked every `Try` in `app.py` whose body calls
`extract_with_transient_retry`, and every handler of each. Printed whole after
the change:

~~~~text
extract at 2134 in process_once: except at 2465; publishes via raised_note=False; ...
extract at 1415 in _retry_failed_receipts: except at 1447; publishes via raised_note=False; ...; save_extraction=True
extract at 2134 in process_once: except at 2156; publishes via raised_note=True; ...; save_extraction=True
extract at 2371 in process_once: except at 2397; publishes via raised_note=True; ...; save_extraction=True
extract at 1748 in process_once: except at 1791; publishes via raised_note=True; ...; save_extraction=True
~~~~

**There are four extracting calls.** The first line printed is not a fifth: it
is `process_once()`'s whole-run handler at 2465, which logs and re-raises. My
query matched it because its `try` wraps everything.

| Route | `except` | Before | After |
|---|---|---|---|
| Capture inbox (phone, desktop, other: all four `source` words except `email` arrive here) | 2156 | wrote a row, filed into `Review\`, **published nothing** | publishes `failed` |
| Email attachment | 2397 | wrote a row, **published nothing** | publishes `failed` |
| Email embedded image | 1791 | wrote a row, **published nothing** | publishes `failed` |
| Auto-retry, `_retry_failed_receipts()` | 1447 | writes a row, `update_status=False` | unchanged, except it keeps the reply (1.4) |

**All three arrival routes skipped the publish.** The brief's "four arrival
routes" are four `source` words, and three code paths serve them. The
auto-retry route is not an arrival. Its receipt was published when it arrived,
and a non-`ok` item stays in `Intellibills\Incoming\` until it is dealt with,
so it is already visible.

### 1.3 What changed

- **`process_extraction_result()` takes `raised_note`.** When it is set, the
  receipt is `failed` with that one note, `validate()` is not asked, and the
  event log writes `extraction_failed`, the word that file has always used for
  a raise. Everything else is the ordinary non-`ok` path, including
  `file_review()`, `update_receipt_status`, and **the publish**.
- **`raised_extraction(exc, engine)`** builds the all-null `ExtractionResult`
  and the note. The note is `extraction error: <message>`, the existing
  wording, unless the exception carries a better one (part 3).
- **Each arrival route's `except` routes a raise through it**, but only when no
  extraction row exists yet for the receipt. That is the test for "the
  extraction raised before anything was written". A raise from inside
  `process_extraction_result()`, which has already written and published,
  **keeps the old handling verbatim**, so a late raise cannot publish a
  `failed` item over an `ok` one.
- **The capture route's `continue` is safe.** Its `try` is the last of the
  loop's 15 statements and the `finally` still moves the inbox pair. The
  embedded route's `continue` skips only `mark_processed()`, which it calls
  first. Both checked from the syntax tree.

**Where Paul sees it.** In IntelliBooks Desktop, on the Receipts tab for that
client. The row shows supplier **Unknown**, a pill for the failed status, and
the note in small grey text under the supplier name. This is read from
`IntelliBooks-Desktop-v3.html`, `scanReview()` and the row markup near line
5187, and **not seen on screen**.

### 1.4 Keeping what the model said

`extract()` now wraps everything after `raw = response.choices[0].message.content`.
Any failure there is raised as **`ExtractionReplyError`** (new, in
`worker\extraction\base.py`), carrying `raw_response`, the reply exactly as
received. `raised_extraction()` stores that reply, and so does the auto-retry
route. The message is stored only when there was no reply.

**This does not reopen auto-retry for a declined document.**
`reply_is_usable()` judges the stored reply: a list, a string or anything that
is not a JSON object still reads as not usable, so the receipt waits for review
as it did. A reply that is an object, where the failure came later in our own
code, is retried on the next version, which is right because the fault was
ours.

### 1.5 Evidence

**Red before green, quoted:**

~~~~text
E   + ['published'] : a raised extraction published nothing, so it reached no screen   (x3, one per route)
E       ImportError: cannot import name 'ExtractionReplyError' from 'worker.extraction.base'
E               AssertionError: 'could not use the reply' != '[{"supplier_name": "Shell"}]'   (auto-retry)
~~~~

**Two tests passed before the change, deliberately, as guards on it**: the
event word, and "a late raise does not republish".

**Nine mutations, all caught, one hunk each:**

| Mutation | Caught by |
|---|---|
| capture route does not publish | `test_the_inbox_route`, `test_the_stored_raw_response_is_the_reply_not_the_message` |
| embedded route does not publish | `test_the_embedded_image_route` |
| attachment route does not publish | `test_the_email_attachment_route`, `test_publish_trigger`'s inverted test |
| late raise republishes (guard made `True`) | `test_an_ok_item_is_not_overwritten_by_a_failed_one` |
| `raised_note` dropped from the notes | the three route tests |
| event word becomes `extracted` | `test_the_event_log_still_says_extraction_failed` |
| reply not kept on arrival | `test_the_stored_raw_response_is_the_reply_not_the_message` |
| extractor does not attach the reply | `test_a_failure_after_the_reply_carries_it` |
| reply not kept on auto-retry | `test_the_auto_retry_row_stores_the_reply` |

### 1.6 An existing test inverted, and why that is mine to flag

`tests\test_publish_trigger.py` had `test_an_extraction_that_raised_publishes_nothing`.
Its class docstring said this was "not an oversight", but the reason it gave
was the mechanism: "no `receipts` row reaches `process_extraction_result()` on
that path". **I searched `2026-07-25_CONSOLE_DESIGN.md` for any ruling on
raised extractions and publishing, and found none.** So this is a test pinning
behaviour the brief reverses, not the brief disagreeing with the design. I
inverted it and struck the old wording. **The consultant session should
confirm that reading.**

---

## Part 2. `51f0d5f`

### 2.1 What the extractor can raise

I enumerated this from `OpenAIVisionExtractor.extract()`'s syntax tree and from
the libraries it calls. The `openai` classes were listed from the installed
package, version 2.34.0.

| Where | Raises | Classification |
|---|---|---|
| `_image_to_base64()`, `path.read_bytes()` | `OSError` | **retried** (unclassified; costs no call, it fails before one) |
| `_pdf_first_page_to_base64()`, `fitz.open`, `doc[0]` | PyMuPDF errors, `IndexError` on an empty PDF | **retried** (unclassified; no call made) |
| `client.chat.completions.create` | `BadRequestError` 400, `AuthenticationError` 401 (and `OAuthError`), `PermissionDeniedError` 403, `NotFoundError` 404, `UnprocessableEntityError` 422 | **not retried** |
| the same | `RateLimitError` 429, `InternalServerError` 5xx, `ConflictError` 409, `APITimeoutError`, `APIConnectionError` | **retried** |
| the same | `APIResponseValidationError` | **retried** (unclassified) |
| `response.choices[0].message.content` | `IndexError`, `AttributeError` | **retried** (unclassified; it sits before the reply is in hand) |
| everything after the reply | `ExtractionReplyError` | **not retried** |

### 2.2 The rule, and why

**`retry_helper.is_permanent()`: a failure is not retried when a second
identical attempt would meet the same answer.** That covers a reply that came
back unusable, and a request the provider refused outright, by HTTP status
400, 401, 403, 404 or 422. **Everything else is retried as before.** The cost
of retrying something permanent is two calls. The cost of not retrying
something transient is a lost receipt.

**Not retrying a reply is a judgement about a non-deterministic reader, not a
certainty.** A second call might read differently. This morning's VAT work
showed one image read nine ways. The brief asked for the rule to be decided,
and that judgement is the decision.

**Checked in the installed SDK, not from memory**: `openai/_base_client.py`
`_should_retry()` retries 408, 409, 429 and every 5xx, and the request loop
retries timeouts and connection errors, `openai.DEFAULT_MAX_RETRIES` (2) times.
**So a transient failure today can be up to nine HTTP requests**: the helper's
three attempts times the SDK's three. That is flag F2, and nothing about it was
changed.

**The docstring's "Only used if extraction raises an exception (not if it
produces bad data)" was no longer true**, because bad data now raises. It is
struck and replaced with the rule.

**A failure that is not retried is still raised**, exactly as an exhausted one
is, so part 1 publishes it. `ANonRetriedFailureStillPublishesTest` holds that:
one call, `failed`, published.

### 2.3 Evidence, and my mistake in getting there

**My first version broke 38 test files at collection.** I put the `openai`
classes on the extractor as a class attribute. About forty test files replace
`openai` in `sys.modules` with a stub holding only `OpenAI`, and the stub stays
for the whole session, so `openai.BadRequestError` raised `AttributeError` at
import. **I removed the cause rather than working round it.** The rule now
classifies by `status_code`, which is provider-neutral and needs no `openai`
import. The real classes are checked in a subprocess, which the stub cannot
reach.

**Red, first version, quoted:** `AssertionError: 3 != 1` for an unusable reply
and for each of 400, 401, 403, 404 and 422, while the transient test passed
(429, 500, timeout, connection: 3 calls). **The final tests were written after
the final code**, so their proof of discrimination comes from the mutations:

| Mutation | Caught by |
|---|---|
| helper ignores the rule | `test_an_unusable_reply_is_tried_once`, `test_one_call_and_a_published_failed_item`, plus the refused-status subtests |
| `is_permanent()` returns `False` | the same |
| `ExtractionReplyError` dropped from the rule | `test_an_unusable_reply_is_tried_once`, `test_one_call_and_a_published_failed_item` |
| 400 dropped from the set | `test_the_sdk_classes_against_the_rule`, plus a subtest |
| 429 added to the set | `test_the_sdk_classes_against_the_rule`, plus a subtest |

---

## Part 3. `a3e4b5d`

### 3.1 What it does

In `extract()`, straight after the reply is parsed: **a list of two or more
entries raises `ExtractionReplyError` with `MULTIPLE_RECEIPTS_NOTE`**. Under
parts 1 and 2 that means one call, `failed`, published, and the reply stored.

**The note, exactly as stored:**

> this image appears to hold more than one receipt: the reader returned several
> entries where it reads one receipt. Send each receipt as its own image

**An unreadable image gets something different**: `validate()`'s
`missing supplier_name`, `missing invoice_date` and `missing gross_amount`.
`TheOperatorCanTellTheTwoApartTest` drives both through a real `process_once()`
and asserts the notes differ.

**An empty list or a list of one is not called several.** Neither is evidence
of more than one receipt, so both fall through to the generic note.

### 3.2 Where Paul sees it

In IntelliBooks Desktop, on the Receipts tab for the client: a row with
supplier **Unknown**, the failed pill, and the note in small text under the
supplier. Also in the receipt's own viewer window, after the figures line. This
is **read from the HTML** (`parseItem()` joins `validation_notes` at line 6333,
and the row draws `r.notes` at 5187). **I have not seen it on screen. It needs
Paul's restart and a real file to confirm.**

### 3.3 The count, and what I could not establish

**The note states no count, and a test holds that.** Nothing has established
that one entry is one receipt. **The brief says "a stored list reply is enough
to drive this", but no list reply is stored.** The only extraction row for
`c1060e30` holds the 36-character exception message, which is the fault part 1
fixes. So there was no reply to read and nothing to establish the count from.
The tests use a constructed four-entry reply. The count goes in the
exception's message and `run.log`, as a fact about the reply, and not in the
note, where it would be a claim about the paper.

### 3.4 Evidence

**Red, quoted:** `AssertionError: None != 'this image appears to hold more
than one...'`, and the item's notes were `["extraction error: 'list' object has
no attribute 'get'"]`. The three controls passed before the change: an empty
list, a list of one, and an unreadable image.

| Mutation | Caught by |
|---|---|
| the list is not checked | `test_a_list_of_four_names_more_than_one_receipt`, `test_a_fenced_list_is_the_same`, `test_a_photo_of_four_is_one_call_failed_and_says_so` |
| a list of one is called several (`> 0`) | the list-of-one subtest |
| the note is not attached | the three above |
| the note states a count | `test_the_note_states_no_count` |

---

## Part 4. What assumes one receipt per file. **No commit**

**A subagent produced this enumeration and I did not repeat it.** It read the
production Python from the syntax tree and the Desktop HTML by text search
only. **I checked three of its claims against the code myself**:

- `processed_attachments` has `PRIMARY KEY (message_id, attachment_id)`, read
  in `worker\database\schema.py`.
- The archive name is `{receipt_id}_{filename}`, written before extraction.
- `write_client_copy()` writes nothing and returns the existing path when
  identical bytes are already there.

All three hold. **Its line numbers were read while my part 1 mutations were
running, and parts 2 and 3 have since moved lines in `openai_vision.py` and
`retry_helper.py`.** Read them as approximate and find each place by function
name.

**74 places, as it grouped them**, across schema, repository SQL, the
duplicate block, archive write, client folder copy, published item, inbox and
email moves, extraction, the shared pipeline, sweeps and auto-retry, resolution
and discard, attached documents, root scripts, and Desktop. **The ones most
likely to lose or mix up data, rather than merely look odd:**

- **`mark_processed()`**: one row per attachment, `INSERT OR IGNORE`, so three
  of four siblings would be silently unrecorded.
- **The hash duplicate block** decides per file while statuses are per
  receipt. One `ok` sibling refuses a resend of all four, and no `ok` sibling
  lets a resend create four more.
- **Auto-retry** re-extracts the whole photo for each failed sibling, with
  nothing to say which receipt on the photo belongs to which id.
- **The client folder copy** could give two siblings one `filed_path`, so
  discarding one deletes the file the other names.

Its full output follows unedited. The counting caveats and the list of places
it looked and found nothing are at the end of it.

### One stored file, one receipt: every place that relies on it

2026-11-15 10:47 GMT. Read-only research. Nothing in the repository, the database or OneDrive was changed. No test was run and `config` was not imported.

Line numbers are as read on 2026-11-15 between 10:44 and 10:47 GMT. Another process was mutating three files at the time. One mutated line was seen: `app.py:2165` read `if False:` where the brief says it normally reads `repo.get_extraction_for_receipt(receipt_id) is None`. It was ignored.

#### How the set was enumerated

1. `git ls-files "*.py"`, filtered to exclude `tests/` and `archive/`: 79 production files.
2. `ast.parse()` on each, with a map from every node to its enclosing class and function. Four queries, script at `C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\8df03e8f-847d-401e-a83b-c07469906d4d\scratchpad\enum1.py`:
   - **str**: every `ast.Constant` string (docstrings excluded) matching `file_hash|file_path|filed_path|processed_attachments|attachment_id`. 63 hits.
   - **str**: every string matching `FROM receipts` or `JOIN receipts`. 33 hits.
   - **attr**: every `Name`, `Attribute` or `keyword` named `file_hash|filed_path|archive_path|stored_path|saved_path`. 107 hits.
   - **calls**: every `ast.Call` whose function name is one of 52 targets (the duplicate block, store writers, client copy, publish, inbox move, email move, extract, process_extraction_result, review pair, attached, retry, sweeps, resolution lookups). 124 call sites.
3. Each hit was then read in its file. The descriptions below come from reading the code around each hit.

The Desktop front end was **text-searched only, not parsed** (section L).

#### Count by area

| Area | Places |
|---|---|
| A. Schema and the `receipts` row | 3 |
| B. Repository SQL reading or writing `file_hash` / `file_path` / `filed_path` | 9 |
| C. The duplicate block (hash, attachment, semantic) | 9 |
| D. Archive write (`worker/storage/store.py`) | 3 |
| E. Client folder copy (`worker/client_copy.py`) | 4 |
| F. Published item (`worker/publish.py`) | 4 |
| G. Inbox move and email move (`app.py`) | 5 |
| H. Extraction returning one result | 7 |
| I. `process_extraction_result()` and Review filing | 5 |
| J. Sweeps and auto-retry reading `receipts.file_path` | 3 |
| K. Resolution and discard (`worker/resolution/service.py`) | 7 |
| L. Attached documents (`worker/attached.py`, plus its consumer in `app.py`) | 4 |
| M. Root diagnostic scripts | 5 |
| N. IntelliBooks Desktop (text search, not parsed) | 6 |
| **Total** | **74** |

---

#### A. Schema and the `receipts` row

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| A1 | `worker/database/schema.py:179-194` | `CREATE TABLE receipts` | One row carries `filename`, `file_path`, `file_hash` (all NOT NULL) and `filed_path`. There is no column for a parent document, a sibling group, or a region or position on the page. | Four rows would each carry the same `file_hash` and either the same `file_path` or four copies. Nothing on the row says they are siblings from one photo, or which part of the photo each one is. |
| A2 | `worker/database/schema.py:275-283` | `CREATE TABLE processed_attachments` | `PRIMARY KEY (message_id, attachment_id)` with one `receipt_id` column. | One attachment can name only one receipt. See C4. |
| A3 | `worker/database/repository.py:604-627` | `Repository.save_receipt` | The only `INSERT INTO receipts`. Writes `file_path`, `file_hash`, `filename`, `message_id` for one receipt. | Would be called four times with the same hash and filename. Works mechanically. Siblings are indistinguishable from four independent arrivals of one document. |

#### B. Repository SQL on `file_hash`, `file_path`, `filed_path`

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| B1 | `repository.py:141-186` | `find_by_hash` | Returns one receipt with this hash for this client, `LIMIT 1`, no order. Called once, `app.py:2091`, to write a log line. | Returns an arbitrary one of the four. Only a log line depends on it. |
| B2 | `repository.py:188-260` | `find_blocker_by_hash` | Returns the earliest receipt with this hash whose status is in `config.HASH_DUPLICATE_STATUSES` (`ok`, `bank_attachment`). | See C1. |
| B3 | `repository.py:327-351` | `find_statement_by_hash` | Same on `statements`. | Statements only. Not affected unless statements also split. |
| B4 | `repository.py:387-427` | `get_unpublished_ok_receipts` | Selects `file_path` per `ok` receipt never published. | Works per receipt. Each sibling is offered with the shared `file_path`. See J2. |
| B5 | `repository.py:429-475` | `get_published_receipts_without_client_copy` | Selects `file_path`, `filed_path IS NULL` per receipt. | Works per receipt. See J3 and E3. |
| B6 | `repository.py:477-490` | `get_filed_path` | One receipt's client folder copy path. | Per receipt. Ambiguous only if siblings share one copy (E3). |
| B7 | `repository.py:552-565` | `mark_receipt_filed` | Only writer of a value into `filed_path`. | Per receipt. Two siblings can be given the same path by E3. |
| B8 | `repository.py:567-602` | `clear_receipt_filed_path` | Clears one receipt's `filed_path` on discard. | Per receipt. Does not clear a sibling that names the same file. |
| B9 | `repository.py:1391-1425` | `find_failed_by_version` | Selects `file_path` for each `failed` or `needs_review` receipt whose latest extraction is on an old version. | Selects each failed sibling separately, each with the whole photo's path. See J1. |

#### C. The duplicate block

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| C1 | `app.py:1697` (embedded image), `app.py:2059` (capture inbox), `app.py:2332` (email attachment) | `process_once`, calling `find_blocker_by_hash` | Refuses the whole file before any receipt is created if this client has an `ok` or `bank_attachment` receipt with the same bytes. | The decision is per file, the statuses are per receipt. If one sibling is `ok` and three are `needs_review`, a resend is refused as a whole, so the three cannot be given "another go" by resending, which is the reason every non-`ok` status is allowed through today. If no sibling is `ok`, a resend creates four more receipts. |
| C2 | `app.py:2087-2097` | `process_once` (capture inbox) | Logs "hash matches X but nothing that blocks", via `find_by_hash`. | Names one sibling at random. Log only. |
| C3 | `app.py:2314` | `process_once`, `repo.is_duplicate(message_id, att_id)` | Skips an attachment already in `processed_attachments`. | Works: the attachment is skipped as a whole on a re-poll. It cannot tell "all four done" from "first one done, crashed before the rest". |
| C4 | `repository.py:676-696` | `mark_processed` | `INSERT OR IGNORE` of one `(message_id, attachment_id, file_hash, receipt_id)`. | The primary key is the attachment, so the first sibling's row is kept and the next three are **silently ignored**. `processed_attachments` would name one receipt per attachment. |
| C5 | `app.py:1712, 1819, 1851` (embedded), `app.py:2343, 2427, 2454` (attachment), `worker/extraction_pipeline.py:689-690` | callers of `mark_processed` | Record each attachment once per outcome. | Each is written once per receipt. With four receipts only the first lands (C4). The duplicate branch at `:1712` and `:2343` records `existing`, one receipt id. |
| C6 | `repository.py:246-258` | `find_blocker_by_hash`, subquery on `processed_attachments` | Second source for the hash match. | Sees only the first sibling, because of C4. The first source, `receipts.file_hash`, still sees all four. |
| C7 | `worker/extraction_pipeline.py:354-411` | `process_extraction_result`, semantic duplicate check | `find_by_transaction_loose` then `is_published`, `is_discarded`, `_signals_differ`. | Siblings are processed one after another and each is published before the next is checked. Two genuinely different receipts on one photo with the same supplier, date and amount (two parking tickets) would make the second `possible_duplicate` of the first, unless their receipt times differ. Nothing marks them as siblings. |
| C8 | `repository.py:1485-1553` | `find_by_transaction_loose` | Client's published receipt matching supplier, date, amount, `LIMIT 1`. | As C7. Per extraction, not per file, so it works mechanically. |
| C9 | `repository.py:1555-1561` | `set_duplicate_of` | One `duplicate_of` per receipt. | Holds one id. A sibling relationship has nowhere to go and would be confused with a duplicate if this column were reused. |

#### D. Archive write

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| D1 | `worker/storage/store.py:21-54` | `save_file` | Writes the email attachment as `FILES_DIR/{client_id}/{year}/{month}/{receipt_id}_{filename}`. Called `app.py:1722`, `app.py:2351`. | Called once, before extraction, with one fresh `receipt_id`. The number of receipts is not known until after extraction. Either the one file is named after one sibling and the other three rows point at it, or four copies are written. |
| D2 | `worker/storage/store.py:57-78` | `save_inbox_file` | Same for an inbox file. Called `app.py:2104` (receipt), `app.py:2011` (statement), `worker/attached.py:349`. | As D1. |
| D3 | `worker/storage/store.py:49-51`, `:74-76` | both | If the destination exists, logs and returns it without writing. | Keyed on `receipt_id`, so it cannot catch four copies under four ids. |

#### E. Client folder copy

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| E1 | `worker/client_copy.py:489-534` | `write_client_copy` | Copies the whole source document to `Clients\...\{tax_year}\{invoice_date}_{supplier}_{gross}{ext}`. | Each sibling would get its own name, and each copy is the **whole photo with all four receipts on it**. Four copies of one image in the client folder. |
| E2 | `worker/client_copy.py:526-530` | `write_client_copy`, identical-bytes skip | Compares the source with every file already under the composed name. | Only catches siblings whose composed name coincides (same date, supplier and gross). Then two receipts are given the same file (E3). |
| E3 | `worker/client_copy.py:537-780` | `copy_for_published_receipt` | Gates, writes, records `filed_path` and a delivery log line. Records `filed_path` on the identical-bytes skip too (`:752-753`). Callers: `extraction_pipeline.py:666`, `app.py:903`, `app.py:995`, `service.py:1540`, `service.py:2701`. | Where E2 skips, two siblings get the same `filed_path`. The delivery log (`_record_delivery`, `:412-486`) writes one line per file written, so it would show one receipt for a file that serves two. |
| E4 | `worker/client_copy.py:239-348` | `remove_client_copy` | Deletes exactly the file at `filed_path`. Called via `service.py:1811`. | If two siblings share a `filed_path` (E3), discarding one deletes the file the other still names. |

#### F. Published item

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| F1 | `worker/publish.py:256-295` | `archive_address` | Turns the stored path into `Intellibills\Documents\...\{receipt_id}_{filename}`. | If the archive holds one file for four receipts, three items carry an address whose filename starts with a sibling's id. |
| F2 | `worker/publish.py:298-343` | `build_item` | Item is the sidecar plus the document's address and media type. Checks the file exists. | Four items, each pointing at the whole photo. No crop or region key exists, so the viewer cannot show which receipt on the page this row is. |
| F3 | `worker/publish.py:346-390` | `write_item` | Writes `{receipt_id}.json`. | Per receipt. Works. |
| F4 | `worker/publish.py:589-628` | `publish_receipt` | Builds, writes, records `publish_events`. Callers `extraction_pipeline.py:640`, `app.py:878`. | Per receipt. Works mechanically. |

#### G. Inbox move and email move

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| G1 | `app.py:424-476` | `_move_inbox_pair_to_processed` | Moves the inbox file and its sidecar to `Processed\`. | Per file. Correct only if called once, after all four receipts. |
| G2 | `app.py:2132-2231` | `process_once`, capture inbox `try/finally` | One `receipt_id`, one `save_inbox_file`, one extraction, one `process_extraction_result`, then `finally: _move_inbox_pair_to_processed(intake)`. | The whole block is built around one receipt per intake record. The `finally` would need to wrap all four, and the `except` writes one `failed` row and one Review pair for one `receipt_id`. |
| G3 | `app.py:2124-2130` | `process_once`, `asserted_values` | Reads one supplier, date, amounts and client off the inbox sidecar. | One set of asserted values for one file. Which of four receipts it asserts about is undefined. |
| G4 | `app.py:161-176` with calls at `app.py:1866`, `app.py:2461` | `_worst_outcome_folder` | Picks the worst status in the email's `email_outcomes` list. | Takes a list, so four statuses from one attachment rank without change. The one assumption is in C1: `duplicate` is appended once per attachment, never per receipt. |
| G5 | `app.py:1674-1851`, `app.py:2300-2454` | `process_once`, the two email loops | Each attachment or embedded image: one `receipt_id`, one `save_file`, one `save_receipt`, one extract, one `process_extraction_result`, one `mark_processed`. | Same shape as G2, twice. The `except` branches (`:1791-1849`, `:2397-2454`) each assume one `receipt_id` per file. |

#### H. Extraction returning one result

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| H1 | `worker/extraction/base.py:8-46` | `ExtractionResult` | One supplier, date, net, VAT, gross, ref, time, line items. | One receipt's worth of fields. |
| H2 | `worker/extraction/base.py:81-83` | `BaseExtractor.extract` | Abstract, `-> ExtractionResult`. | The interface returns one. |
| H3 | `worker/extraction/openai_vision.py:18-33` | `_SYSTEM_PROMPT` | Asks for one JSON object. | The model has no instruction for a page holding several receipts. |
| H4 | `worker/extraction/openai_vision.py:131-225` | `OpenAIVisionExtractor.extract` | Sends one image (or the first page of a PDF, `:113-119`), parses one object, `parsed.get(...)`. | A reply that is a JSON array makes `parsed.get` raise `AttributeError`, re-raised as `ExtractionReplyError`. `max_tokens=1500` (`:163`) was sized for one receipt with up to 40 lines. A PDF's pages after the first are never sent. |
| H5 | `worker/extraction/retry_helper.py:14-43` | `extract_with_transient_retry` | Returns one result. Callers `app.py:1415, 1748, 2134, 2371`. | One result per call. |
| H6 | `worker/extraction_pipeline.py:260-288` | `raised_extraction` | Builds one failed `ExtractionResult`. | One failed receipt per raise. |
| H7 | `worker/extraction/stored_reply.py:33-47` | `reply_is_usable` | Usable means the reply parses to a JSON object. | A list reply is "not usable", so auto-retry would skip it for ever (J1). |

#### I. `process_extraction_result()` and Review filing

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| I1 | `worker/extraction_pipeline.py:291-726` | `process_extraction_result` | Takes one `receipt_id`, one `extraction`, one `file_path`, one `attachment_id`, one `file_hash`; returns one `(status, path)`. Callers `app.py:1418, 1767, 1799, 2137, 2167, 2374, 2404`. | Would be called four times, once per receipt, each passing the same file and attachment. Works mechanically, with C4 and C7 as side effects. |
| I2 | `worker/extraction_pipeline.py:640-653` | publish inside I1 | Publishes with `file_path` as the document. | Four items, one photo. See F2. |
| I3 | `worker/extraction_pipeline.py:664-677` | client copy inside I1 | `copy_for_published_receipt` with the whole file. | See E1 to E3. |
| I4 | `worker/filing.py:151-181` | `file_review` | Copies the whole source file into `Review\{client_id}\` under `unique_path`, with a sidecar carrying `receipt_id`. Callers `extraction_pipeline.py:601`, `app.py:1991, 1999, 2203`. | Each failing sibling makes its own copy of the whole photo, `-2`, `-3`, `-4`. Sidecars carry the id, so they can be told apart. |
| I5 | `worker/filing.py:250-298` | `_find_review_sidecar` | Finds a sidecar by `receipt_id`, else by `original_filename` when exactly one matches. | Siblings share `original_filename`. The fallback refuses when more than one matches, so it would leave all of them. Only reached for a sidecar with no id. |

#### J. Sweeps and auto-retry reading `receipts.file_path`

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| J1 | `app.py:1328-1513` | `_retry_failed_receipts` | For each failed receipt, `Path(receipt['file_path'])`, re-extracts the whole file, and feeds the one result to `process_extraction_result` for that `receipt_id`. | Each failed sibling would re-send the whole photo separately (up to four calls). Each call returns whatever the extractor reads, with nothing to say which part of the photo belongs to this `receipt_id`. The result could overwrite one sibling's figures with another's. |
| J2 | `app.py:693-933` | `_publish_unpublished_receipts` | Reads `Path(receipt["file_path"])`, publishes, copies to the client folder. | Per receipt. Works mechanically. Same whole-photo issue as F2 and E1. |
| J3 | `app.py:936-1017` | `_copy_missing_client_copies` | Reads `Path(receipt["file_path"])` and retries the client copy. | Per receipt. Same as E1 to E3. |

#### K. Resolution and discard

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| K1 | `worker/resolution/service.py:714-762` | `get_resolution_view` | Returns `file_path=receipt.get("file_path")` for the console and CLIs. | The view shows the whole photo for each sibling. No way to say which receipt on it is meant. |
| K2 | `service.py:1171-1190` | `resolve_receipt`, step 1a | Refuses a receipt that already has `filed_path`. | Per receipt. Works. |
| K3 | `service.py:1538-1550` | `resolve_receipt`, step 11 | `copy_for_published_receipt(source_file=Path(receipt["file_path"]))`. | As E1 to E3. |
| K4 | `service.py:1600`, `:1946`, `:2536` | `resolve_receipt`, `discard_receipt`, `_apply_filed_note`, calling `remove_review_pair` | Removes one receipt's Review pair, found by id. | Works per receipt, because each Review sidecar carries its id. |
| K5 | `service.py:1785-1866`, `:1903-1961` | `_delete_the_client_copy`, `discard_receipt` | Deletes the file at `filed_path` and clears the column for this receipt only. | If two siblings share `filed_path` (E3), the other is left naming a deleted file. A discarded sibling does not stop C1 blocking a resend while any other sibling is `ok`. |
| K6 | `service.py:2290-2329` | `_apply_filed_note` | Compares the note's `filed_path` with the row's; a different one is a conflict. | Per receipt. Works. |
| K7 | `service.py:2586-2770` | `_apply_attached_note` | Copies `Path(receipt["file_path"])` to the client folder at Post. | As E1 to E3. |

#### L. Attached documents

| # | File:line | Function | What it does | If one file gave four receipts |
|---|---|---|---|---|
| L1 | `worker/attached.py:180-278` | `parse_attached_message` | One message: one `receipt_id` (minted by Desktop), one `transaction_id`, one `filename`. | One document, one receipt, one bank line by contract. |
| L2 | `worker/attached.py:297-405` | `record_attached_document` | Archives the document under the message's `receipt_id`, writes one `receipts` row with `bank_attachment`, one audit row. Does not consult the hash. | One photo attached to four bank lines needs four messages and four copies of the file. Desktop's `-2` naming makes that possible (N5). |
| L3 | `app.py:659-690` | `_consume_attached_documents` | After a message is recorded, moves both the message and the named document to `processed\`. | A second message naming the **same** file would find it gone and fail with "the document named by this message is not at ..." (`attached.py:339-342`). |
| L4 | `worker/attached.py:408-439` | `transaction_values` | One arrival row per receipt. | Per receipt. Works. |

#### M. Root diagnostic scripts

| # | File:line | What it does | If one file gave four receipts |
|---|---|---|---|
| M1 | `query_receipts.py:40` | Lists `processed_attachments` joined to `receipts`. | Shows one receipt per attachment (C4). The other three do not appear in that section. |
| M2 | `check_dup_signals.py:54-62` | Lists receipts sharing a `file_hash`. | Siblings would read as hash duplicates. |
| M3 | `probe_extract.py:59`, `:91-99` | Re-extracts the latest receipts from `file_path`. | Re-reads the whole photo per sibling. |
| M4 | `capture_report.py:284`, `:448-450`, `:483` | One line per receipt with `filename` and `filed_path`. | Four lines naming one file, with nothing linking them. |
| M5 | `retroactive_categorise.py:189-204` | Derives a sidecar from `filed_path`. | Per receipt. Same shared-path risk as E3. |

#### N. IntelliBooks Desktop (TEXT SEARCH ONLY, NOT PARSED)

File: `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`. Searched with grep for `archivePath`, `archive_path`, `receipt_id`, `receiptId`, `randomUUID`, `attach_document`, `duplicate_of`, `filed_path`, `original_filename`, `file_hash`. Read around each hit. Nothing was executed.

| # | Line | What the text shows | If one file gave four receipts |
|---|---|---|---|
| N1 | 6318-6329 (`parseItem`) | Each item's `archive_path` is read into `s.archivePath`. | Each of four rows carries the whole photo's address. |
| N2 | 6401-6432 (`archiveFileHandle`, `receiptFileURL`) | Opens the document at `archivePath` and shows it whole. | The viewer would show all four receipts for each row. |
| N3 | 6555-6608 (`drainInbox`) | One books row per item, keyed `receipts.some(r=>r.id===s.id)`. | Four rows, which works. No field links them. |
| N4 | 3649-3700 (`refreshMatches`, `attachReceipt`) | One `t.receiptId` per transaction; `usedR` stops one receipt matching two lines. | Works per receipt. Nothing groups siblings. |
| N5 | 5926-5976 (`writeAttachedDocument`, `attachDocument`) | One `crypto.randomUUID()` per attach, one document per transaction ("A document is already attached to this transaction."), a name probed with `-2`, `-3`. | One photo for four bank lines means four uploads and four copies. |
| N6 | 3990, 4702, 5785-5789 | Post and reporting collect `t.receiptId` and `t.docId` per transaction. | Per receipt. Works. |

No hit found for `file_hash` or `fileHash` in the Desktop file.

---

#### Looked at and found nothing that relies on the assumption

- `worker/email/reader.py`: produces attachments and embedded images with ids. It knows nothing about receipts. Not read whole; only its use in `app.py` was checked.
- `worker/intake/folder_reader.py`: `scan_inbox` makes one `IntakeRecord` per file with one sidecar. That is one file per intake, which is true. The one-receipt assumption begins in `app.py` (G2, G3).
- `worker/validation/rules.py`: validates one `ExtractionResult`. Per receipt, no file identity.
- `worker/categorisation/*`: works on supplier, client and line items. No file identity.
- `repository.py` `count_receipts_by_status`, `count_processed_today`, `is_published`, `is_discarded`, locks: per receipt, no file identity.
- `export_bookkeeping.py`, `view_receipts.py`, `check_ids.py`, `check_client_match.py`, `check_missing_categorisation.py`, `check_test41.py`, `probe_layer5.py`: per-receipt reads. They would show four rows. No file-identity logic.
- `statements` table and the statement branch of `process_once` (`app.py:1931-2047`): statements, outside the question.

#### Points of uncertainty

- **The count of 74 counts places as grouped here.** It does not count lines. Some rows group several call sites (C1 has three, C5 seven). A different grouping gives a different number.
- **Whether the archive holds one file or four is a design choice that changes which rows break.** I described both where it matters (D1, F1, E3). I did not choose.
- **Inside `process_once` the line numbers are mid-mutation-run.** One mutated line was seen (`app.py:2165`). Any line inside a mutated region may shift by a line or two when the file is restored.
- **`worker/email/reader.py` was not read whole.** I am relying on how `app.py` uses its output.
- **Desktop findings are text search only.** Behaviour there is inferred from the code text. None of it was run.

---

## Flags, each with a fix

**F1. Receipt `c1060e30` is still invisible, and this fix will not reach it.**
Auto-retry skips it, because its stored reply is not usable, and nothing
backfills. **Obvious fix: Paul re-drops the same photo after restarting.** A
`failed` receipt does not block a resend by hash, so the new receipt goes
through the fixed path and publishes. That costs one OpenAI call. The old row
stays as it is, as history. **Writing to the database to publish the old one
is not offered**, because it needs your go-ahead and gains nothing over
re-dropping the photo.

**F2. A transient failure can cost up to nine requests**, the helper's three
times the SDK's three. **Recommendation: construct the client with
`max_retries=0`** and let the helper be the one retry policy. Or, the other
way round, drop the helper's retry for the classes the SDK already retries.
This changes retry behaviour on every receipt, so **it is a decision for Paul**,
not a small fix.

**F3. A raise from inside `process_extraction_result()` on an arrival route
still writes a `failed` row on top of the row that function wrote**, and flips
the receipt's status to `failed`. That is the defect sub-step 10ay closed
for auto-retry and nobody closed for the arrival routes. Part 1 kept this
branch verbatim on purpose, and only stopped it publishing over the top.
**Obvious fix, small:** in that branch, write nothing when a row for this
attempt already exists, as `_retry_failed_receipts()` does. One condition and
one test. **Offered.**

**F4. `test_publish_trigger` inverted** (1.6). Please confirm the design
document has no ruling I missed.

---

## My own mistakes

1. **Part 1's commit message says 1917 tests after the change; it was 1918.**
   1917 was my full run before I added `TheExtractorCarriesItsReplyTest`. The
   commit is unpushed, but I have not amended it, and this report is the
   correction.
2. **I first moved the post-reply code into a helper method.**
   `test_vat_rates` reads `extract()`'s own source for the rates call and went
   red. I put the code back inline, re-indented by script, and the diff shows
   the original body plus four spaces.
3. **Part 2's first design broke 38 test files** (2.3). It was caught by the
   full suite before any commit.
4. **I wrote a comment overclaiming that a stored reply always reads as not
   usable.** A JSON object reply is usable. Corrected before the commit.
5. **Part 2's and part 3's final tests were drafted while mutations ran.** I
   copied them into the repository only after each mutation run had restored
   its file. A test file written mid-run would have been collected by the
   harness's own suite runs.

## State at the end

- Commits `3fe5540`, `51f0d5f` and `a3e4b5d` on `feat/console-phase0`. **Not
  pushed.**
- Part 4 produced no commit.
- No OpenAI calls. The database and `run.log` were read read-only.
- The other sessions' modified `.md` files and the staged handover rename are
  untouched and in none of my commits.
- This report is untracked and uncommitted.
- **Restart the pipeline to run any of it.**
