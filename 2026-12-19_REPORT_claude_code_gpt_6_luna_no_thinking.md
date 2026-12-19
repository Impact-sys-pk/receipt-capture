# Report: gpt-6-luna with no thinking, and item 92

Written 2026-12-19 18:02 GMT by Claude Code, from `PROMPT_claude_code_2026-12-19_gpt_6_luna_no_thinking.md`, plus a message Paul typed into Claude Code during the work. For the consultant session and Paul.

## In short

- **The model change is built and tested.** Both OpenAI calls now use `gpt-6-luna` with no thinking. The receipt reader sends `max_completion_tokens=25000` and has amendment 660's sentence at the end of its prompt. No live OpenAI call was made.
- **Item 92 is designed but not built.** Paul's message changed the brief from "design only" to "build it". It also said: "Read section 20 first; if it blocks several records from one image, stop and report." Section 20 blocks it as written, set out in section 2 below. The design is in section 3, and section 4 lists what Paul needs to decide.
- **Suite: 2,438 passed, 2 skipped, 1,910 subtests, 1 failed.** The failure is in an untracked probe file and was there before this change. See flag F3.

## 1. Enumeration (step 1)

Calls were found by walking the syntax tree of every `.py` file at the root, under `worker\` and under `tests\`. I looked for any call ending in `OpenAI` or `Anthropic`, or containing `completions`. Names were found with `git grep` and `grep`, leaving out `.history\`, `.venv\` and `.git\`.

### Calls to OpenAI in production code: two, and amendment 659 named both correctly

| File:line | What | Model from |
|---|---|---|
| `worker\extraction\openai_vision.py:156`, call at `:171` | Receipt reader, `chat.completions.create` | `config.OPENAI_MODEL` at `:157` |
| `worker\categorisation\engine.py:564`, call at `:565` | Layer 5 classifier, `beta.chat.completions.parse` | `config.OPENAI_MODEL` at `:566` |

**`worker\classification.py:283` is not OpenAI.** It is the Anthropic document classifier (Haiku, `config.CLASSIFIER_MODEL`), so it is out of scope and unchanged. It is easy to mistake for an OpenAI call because both are called "the classifier". The comment at `:282-296` of that file already says so.

### Where the model name is set or stated

| Place | Before | After |
|---|---|---|
| `config.py:487` (`OPENAI_MODEL` default) | `gpt-4o` | `gpt-6-luna` |
| `.env:15` (live, gitignored; **overrides the default**) | `OPENAI_MODEL=gpt-4o` | `OPENAI_MODEL=gpt-6-luna` |
| `.env.example:43` | `gpt-4o` | `gpt-6-luna` |
| `RECEIPT_CAPTURE_GUIDE.md:507` | `gpt-4o` | `gpt-6-luna` |
| `CLAUDE.md:963` | `default: gpt-4o` | **Not changed.** See flag F4 |
| `2026-08-20_LIST_settings_firm_and_client.md:253` (S2) | `Default gpt-4o` | **Not changed.** Consultant's document |
| `2026-07-25_BUILD_STATUS.md:365` | names `gpt-4o` as a value kept off a page | Not a setting, so it stays |
| `probe_extract.py:100` | prints `config.OPENAI_MODEL` | follows the setting |
| `probe_*.py` (eight files) | literal model names | out of scope, left alone |
| `Claude outputs\probe_receipt_positions.py:87` | `OPENAI_MODEL` env default `gpt-4o` | out of scope, left alone |
| Dated reports and handovers in the root (four files), and 19 in `archive\` | history | left alone |

**`.env` mattered.** It set `OPENAI_MODEL=gpt-4o`, so changing only the code default would have changed nothing on Paul's machine. I changed only that one line, with `sed`, and read back only that line. Nothing else in `.env` was printed.

### Where the old parameters were asserted in tests

- `tests\test_layer5_context.py:83`: the stub's `parse()` named every parameter.
- `tests\test_layer5_context.py:292`: `max_tokens=1500` in the source.
- `tests\test_classifier_inputs_and_switch.py:351`: the exact parameter set of the classifier call.

## 2. Section 20 and item 92: why the build stopped

Section 20 is the principal source. Where it does not answer a question, the question goes to Paul. Two of its statements conflict with several records from one image:

- **20.1, the database table:** "The record table | One row per | **Document**".
- **20.2, step 3:** "The worker inserts **one row** in the records table, holding the archive address of the document".
- **20.1, the archive:** "One file per document", named `{receipt_id}_{filename}`, so one file is named by one receipt.

Several records from one image needs one of two things, and section 20 allows neither:

- **(a) Several `receipts` rows for one document**, all with the same `file_path`. This breaks "one row per document".
- **(b) One archive copy per record**, each named by its own `receipt_id`. This breaks "one file per document", because one document is then stored several times.

The code does not block either. Nothing makes `receipts.file_path` or `file_hash` unique (`worker\database\schema.py`, read 2026-12-19). The block is in the design document only, which is the case the brief's own stop rule covers.

## 3. Item 92 design (stage 1), from the code as it stands

### What I recommend

Take option (a): one archive file and N `receipts` rows, all with the same `file_path` and `file_hash`. Amend section 20.1 to say that the record table holds one row per receipt read from a document, and that one document may carry several.

**Why (a) and not (b).** Option (b) writes the same bytes N times. N archive files would each claim to be the document, and a fourth copy of a fact goes stale. With (a) the archive keeps its rule exactly, nothing that reads the archive has to change, and every reader already takes the path from the row (`save_file()` docstring, `worker\storage\store.py:39-44`).

### The questions in the brief

**How each record gets its own identity while all of them point at the one image.**
Each record gets its own `receipt_id` (`uuid4`). Its `receipts` row carries the first record's `file_path`, the same `file_hash`, `message_id`, `filename` and `source`, and its own `extractions` row. The first record is the row the intake route already wrote before extraction. Records 2 to N are new rows written by `save_receipt()` (`worker\database\repository.py:623`), which needs no change because every caller already states every value. A link back to the first record is needed so the set can be found again. I recommend a nullable column on `receipts`, `split_from TEXT`, holding the first record's id on records 2 to N, plus a position (`split_index`, 1 to N). That is a schema change, and cloud migration has to be considered (`CLAUDE.md`, "Do not change local schema without considering cloud migration"). I am unsure whether Paul wants a column or would prefer the link carried in the notes only. A note cannot be queried, so I recommend the column.

**What the duplicate checks do with records from one image, and with the same photo sent a second time.**
- *Within one image:* the semantic check, `find_by_transaction_loose()` in `worker\extraction_pipeline.py`, compares only against receipts that are published and not discarded. If records are processed and published in order, two identical receipts on one photo would flag the second as `possible_duplicate` against the first. That is the same trade item 87 accepted. Different receipts on one photo (the Shell photo of four has four dates and four amounts) do not match each other.
- *The same photo sent again:* `find_blocker_by_hash()` blocks if **any** record with that hash is `ok` or `bank_attachment` (`config.HASH_DUPLICATE_STATUSES`). So once one of the four is `ok`, a resend is refused as a whole, as a single receipt is today. If all four are `failed` or `needs_review`, the resend goes through and is read again, producing N more records. That is today's rule applied per record, and I would leave it.
- *`processed_attachments`:* `mark_processed()` records one `receipt_id` per attachment. It should record the first record's id. Nothing else reads it per receipt, but I have not enumerated every reader of `get_processed_document_id()`, so this is unchecked.

**What reaches IntelliBooks Desktop for each record, and what the note says and where Paul sees it.**
`publish_receipt()` writes one `{receipt_id}.json` per record into `Intellibills\Incoming\`. Each carries its own figures and **the same archive address**, so View on any of them opens the whole photo. That is right, because the photo is the evidence for all of them.

**Where a note can be seen decides the design, and this needs Paul.** Desktop reads `validation_notes` in `parseItem()` (`IntelliBooks-Desktop-v3.html:9545`), and its comment says the notes are "The reason a receipt is not ok, for the Review queue". An `ok` item is drained to the Receipts tab and its notes are not shown there; I read the reader, not the Receipts tab rendering, so that part is medium confidence. So:
- **Option R (recommended): every record from a multi-receipt image goes to Review as `needs_review`**, with a note such as `receipt 2 of 4 read from one image; check it against the photo`. Paul sees each one in the Review queue with the photo. This also answers amendment 589, where gpt-4o read the photo of four worse than the same receipt on its own, and amendment 660 recorded no accuracy judgement from Paul on gpt-6-luna's reading of it.
- **Option S:** records that validate stay `ok` and drain silently. The note is then only in `run.log`, the event log and the capture report. That meets "probably with a note or alert", but Paul would not see it on screen.

The note would state the count. `tests\test_list_reply.py` (`test_the_note_states_no_count`) holds today that the multiple-receipts note states no count, "nothing establishes that one entry is one receipt". Under item 92 the count becomes the thing being claimed, so that test changes with it, and Paul should know that.

**What happens when one object passes validation and another fails.**
Each object goes through `process_extraction_result()` separately: its own `validate()`, its own status and its own published item. So one can be `ok` (or `needs_review` under option R) and another `failed`, each with its own reason. An object that cannot be parsed at all, for example one that is not a dict, becomes a `failed` record with the generic note rather than dropping the others.

**What happens to a photo of several receipts already sitting failed with the multiple-receipts note.**
Nothing, and that is enforced by the code as it stands, not only by being left alone. Paul's instruction is that existing receipts are not reprocessed. The automatic retry, `_retry_failed_receipts()` in `app.py:1718`, skips a receipt whose last reply is not "usable". `reply_is_usable()` in `worker\extraction\stored_reply.py:33` returns `False` for a list. The age window, `AUTO_RETRY_MAX_AGE_DAYS = 7` (`app.py:86`), retires the rest. The live database, read read-only at 17:57 GMT on 2026-12-19, holds 2 receipts in `failed` or `needs_review`, 1 with the multiple-receipts note, and none created in the last seven days. The build must keep `reply_is_usable()` false for a list, or the sweep would split old photos on the next version change. A test should hold that.

**Which tests prove it.** New file `tests\test_multi_receipt_split.py`, through a real `process_once()` on the inbox route and the email route with a fake extractor (as `tests\test_list_reply.py` does):
1. A reply of 4 objects makes 4 `receipts` rows with one shared `file_path` and `file_hash` and 4 distinct ids, 4 `extractions` rows and 4 published items with one archive address. The same for 2, 3 and 8 (Paul's words).
2. One archive file on disk, not N.
3. One object passes and another fails: independent statuses.
4. Option R or S, whichever Paul picks: the status and note on each item.
5. A resend of the same bytes is blocked once any record is `ok`, and allowed when none is.
6. A stored list reply is still not usable, so the sweep never splits an old receipt.
7. A source guard: every caller of `extract_with_transient_retry()` goes through the split, counted. There are **five** call sites in `app.py`, at `:636`, `:1829`, `:2252`, `:2665` and `:2923`. The `CLAUDE.md` rule of 2026-09-08 on call-site sets applies: a per-path test proves a path works, and only a guard over the set proves the set is complete.

### What would change, file by file

- `worker\extraction\base.py`: `extract()` returns a list of `ExtractionResult`, or a new `ExtractionResults` holding several. The base interface changes, so any second provider inherits it (`CLAUDE.md`: "Do not hardcode OpenAI").
- `worker\extraction\openai_vision.py:219`: in place of raising `MULTIPLE_RECEIPTS_NOTE` for a list of 2 or more, build one result per object through the same post-processing.
- `worker\extraction\retry_helper.py`: `extract_with_transient_retry()` passes the list through.
- `worker\extraction_pipeline.py`: one new function that takes the intake's first row plus N results, writes rows 2 to N with `save_receipt()`, and calls `process_extraction_result()` once per record in order. `process_extraction_result()` itself is unchanged apart from the option R note.
- `app.py`: the five call sites call the new function in place of `process_extraction_result()` directly. Each route's after-processing step (moving the email, moving the inbox pair to `Processed\`) must run once per image, not once per record. That is the part most likely to go wrong, because the email loops route by the outcome status, and with N statuses the route needs a rule. I recommend: the email goes to Needs Review if any record is not `ok`.
- `worker\database\schema.py`, plus a migration: `split_from` and `split_index` on `receipts`, if Paul agrees.
- `worker\extraction\base.py`: `MULTIPLE_RECEIPTS_NOTE` is retired or reworded.
- `capture_report.py`: a line per split image.
- **`IntelliBooks-Desktop-v3.html`: possibly nothing.** Each record is an ordinary item. Two Review rows showing the same photo is expected. Unchecked: whether `discardReviewReceipt()` or the delete dialogue's "Also delete the copy in the client folder" behave well when siblings share an archive address. The archive is never deleted, so I expect yes.
- `2026-07-25_CONSOLE_DESIGN.md` section 20.1 and 20.2 step 3: consultant session.

### What I am unsure of

- Whether the client folder copy (`copy_for_published_receipt()`, `worker\client_copy.py`) writing the same photo N times under N names is what Paul wants. Each copy is named by its own record's document date. I have not read that function for this question.
- The email routing rule above. It is a recommendation, not something read from a decision.
- That a page of several charges (amendment 661, decision 1, parked) would go through the same path once its instruction is written. The design does not depend on it.

## 4. Decisions for Paul before item 92 is built

1. **Section 20: one row per receipt read from a document (option a), or one archive copy per record (option b)?** I recommend (a).
2. **Where the alert is seen: every split record to Review (R), or `ok` records drain and the note goes to logs and the capture report only (S)?** I recommend R.
3. **A `split_from` / `split_index` column on `receipts`?** I recommend yes.

## 5. Changes made, file and line

| File | Line(s) | Change |
|---|---|---|
| `worker\extraction\openai_vision.py` | 36-41 | New `MULTIPLE_RECEIPTS_INSTRUCTION`, amendment 660's sentence copied exactly |
| same | 43 | `_SYSTEM_PROMPT` gets the sentence on a new line at the end |
| same | 45-47 | New `EXTRACTION_REASONING_EFFORT = "none"` |
| same | 49-65 | New `EXTRACTION_MAX_COMPLETION_TOKENS = 25000`, with the comment rewritten to say why 25,000: the cap covers hidden reasoning, an unused ceiling is not billed, amendment 659's measurement at 1,500. The old 1,500 reasoning is kept, struck through |
| same | 185-188 | The call sends `reasoning_effort` and `max_completion_tokens`; `max_tokens=1500` is gone |
| `worker\categorisation\engine.py` | 159-166 | New `CLASSIFIER_REASONING_EFFORT = "none"`, its own constant |
| same | 607 | The classifier call sends it. `temperature` and `seed` are unchanged |
| `config.py` | 481-487 | `OPENAI_MODEL` default `gpt-6-luna`, with a comment that both calls share the name only |
| `.env.example` | 43 | `OPENAI_MODEL=gpt-6-luna` (my hunk only; see section 8) |
| `.env` | 15 | `OPENAI_MODEL=gpt-6-luna`. Gitignored, not committed |
| `RECEIPT_CAPTURE_GUIDE.md` | 507 | `gpt-6-luna` |
| `tests\test_gpt_6_luna_parameters.py` | new | 15 tests, below |
| `tests\test_layer5_context.py` | 83-89, 290-299 | Stub takes and records `reasoning_effort`; the ceiling test asserts `max_completion_tokens` |
| `tests\test_classifier_inputs_and_switch.py` | 351-353 | Classifier parameter set includes `reasoning_effort` |

### Step 4: one model setting, shared

**What I chose: both calls read the one `config.OPENAI_MODEL`.** Each call sets its own reasoning in code: `EXTRACTION_REASONING_EFFORT` in the reader and `CLASSIFIER_REASONING_EFFORT` in the engine.

**Why.** The two calls must move together at the next retirement, as they did at this one, so one name means one place to change. The brief's constraint is that the classifier stays at no thinking whatever the extractor does. That constraint is about reasoning, not the model, so the effort is split and the model is not. A test (`test_no_thinking_whatever_the_extractor_does`) holds that the classifier's effort is its own constant. The risk this leaves is that a model set in `.env` must accept `reasoning_effort`. Setting `gpt-4o` back would now fail every call. That fails loudly rather than reading wrongly, and the `config.py` comment says so.

## 6. Tests

**Red first.** `tests\test_gpt_6_luna_parameters.py` was written before any production change. It failed at collection with `ImportError: cannot import name 'EXTRACTION_MAX_COMPLETION_TOKENS'`. That is red but coarse, so a mutation pass follows.

**What it asserts.**
- *Reader, through `extract()` with a fake client:* model is `config.OPENAI_MODEL`; `reasoning_effort == "none"`; `max_completion_tokens == 25000`; `max_tokens` not sent; nothing else sent; the sentence reaches the system message; the sentence is the last line of `_SYSTEM_PROMPT`, compared against a copy of the brief's wording, not against the constant; the rest of the prompt, supplier name included, is unchanged.
- *Classifier, from the syntax tree of the one `completions.parse` call:* effort is `CLASSIFIER_REASONING_EFFORT`, which equals `"none"`; model is `config.OPENAI_MODEL`; temperature and seed are still the named constants; and every keyword is one the installed SDK's `parse()` takes.
- *Setting:* the `config.py` default is `gpt-6-luna`, read from the file because `.env` would decide the imported value; `.env.example` names `gpt-6-luna` and no `gpt-4o`.

**The fake client is held to the installed `openai`'s real signature.** It raises `TypeError` on any keyword the real method does not take, which is the lesson of the Haiku `temperature` incident. About forty test files put a fake `openai` module into `sys.modules`, so in a full run the real package cannot be imported in-process. The signature is read in a child process. My first version imported it directly, passed on its own, and failed collection in the full suite. That was caught by the full run and fixed.

**Installed SDK, checked directly:** `openai` 2.34.0. `chat.completions.create` and `beta.chat.completions.parse` both take `reasoning_effort` and `max_completion_tokens`. `ReasoningEffort` is `Literal['none', 'minimal', 'low', 'medium', 'high', 'xhigh']`.

**Mutation pass.** Ten mutations. Each anchor was asserted to match exactly once, each printed its own diff, and the file was restored byte-for-byte after each; the `git diff --stat` afterwards was identical to before. Run over the new file, `test_layer5_context.py`, `test_classifier_inputs_and_switch.py` and `test_list_reply.py`:

| Mutation | Caught by |
|---|---|
| M1 reader effort `none` to `low` | `test_no_thinking` |
| M2 reader cap 25000 to 1500 | `test_the_cap_is_max_completion_tokens_at_25000` |
| M3 reader back to `max_tokens=1500` | 4 tests, incl. `test_max_tokens_is_not_sent` and the layer 5 ceiling test |
| M4 reader stops sending `reasoning_effort` | `test_no_thinking`, `test_the_call_sends_nothing_else` |
| M5 sentence not appended | 3 prompt tests |
| M6 "every" reworded to "each" | the same 3 |
| M7 classifier stops sending `reasoning_effort` | 10 tests: the new one, the parameter-set test, and 8 layer 5 tests whose stub requires it |
| M8 classifier effort `none` to `low` | `test_no_thinking_whatever_the_extractor_does` |
| M9 config default back to `gpt-4o` | `test_the_default_in_config_is_gpt_6_luna` |
| M10 reader model hardcoded | `test_both_calls_read_the_one_setting` |

M10 was not caught by `test_the_model_is_the_configured_one`, because under test the setting and the hardcoded value are both `gpt-6-luna`. Another test caught it.

**Full suite, `.\.venv\Scripts\python.exe -m pytest -q`, 2026-12-19:** 1 failed, 2,438 passed, 2 skipped, 1,910 subtests passed. The one failure is flag F3, which was there before this change.

## 7. OpenAI documentation checked for the classifier (step 3)

Fetched 2026-12-19 through a fetch agent, which returned verbatim quotes. I did not open the pages in a browser myself.

- **https://developers.openai.com/api/docs/models/gpt-6-luna.md**: "`reasoning.effort` supports `none`, `low`, `medium` (default), `high`, `xhigh`, and `max`." Chat Completions supported; `structured_outputs` supported. **No mention of `temperature`, `seed`, `max_tokens` or `max_completion_tokens`.**
- **https://developers.openai.com/api/docs/guides/deployment-checklist**, under "Choose a model for the workload": "When reasoning effort is not `none`, remove `temperature`, `top_p`, and `top_logprobs`". **This is the only text on sampling, and it implies, without saying, that `temperature` is kept at `none`.**
- **https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create**: `max_tokens` "is now deprecated in favor of `max_completion_tokens`, and is not compatible with o-series models". It names o-series, not GPT-6. Amendment 659's evidence that gpt-6-luna rejects it is Paul's own probe runs. `max_completion_tokens` is "including visible output tokens and reasoning tokens". `seed`: "This feature is in Beta. If specified, our system will make a best effort to sample deterministically ... Determinism is not guaranteed." No text excludes `seed` for any model.
- **https://developers.openai.com/api/docs/guides/reasoning**: no section on unsupported parameters. It does not mention `seed`, `max_tokens` or `max_completion_tokens`.
- **https://help.openai.com/en/articles/20001600-migrating-from-gpt-4x-to-gpt-6-luna**: "Start with reasoning effort set to `none`." Nothing on sampling parameters.

**What this settles.** The documentation does not say outright that gpt-6-luna accepts `temperature=0` and `seed` at `reasoning_effort="none"`. It says to remove `temperature` only when effort is not `none`, and it never excludes `seed`. Amendment 659 says the two "survive only there", from Paul's probe runs. So I kept both and added `reasoning_effort="none"`. **Confidence: medium that the call as written is accepted by the live API.** That rests on the checklist's implication and the probes, not on a documented statement and not on a call of mine. Paul's live check is what settles it. If the API refuses, the classifier logs `AI categorisation failed` and returns None, so the receipt reaches Review unmatched; nothing is posted wrongly.

## 8. Flags

**F1. A reply that is a list of one fails the receipt today (the brief's flag).** `openai_vision.py:219` sends the multiple-receipts note only when `len(parsed) > 1`. A list of one falls through to `parsed.get(...)`, which raises `AttributeError`. That becomes a generic `ExtractionReplyError`, which `is_permanent()` does not retry. The receipt is `failed`, the reply is stored in full, the note is `validate()`'s generic `missing supplier_name` and the rest, and the sweep never retries it, because `reply_is_usable()` is false for a list. `tests\test_list_reply.py`'s `test_an_empty_list_or_a_list_of_one_is_not_called_several` holds that it raises. **This is more likely now**, because the new sentence talks about arrays. **The fix is one line:** unwrap a list holding exactly one dict before `.get()`, plus one test. Not done, because the brief says flag it. It belongs naturally inside item 92's build. If Paul wants it before item 92, it is a five-minute change.

**F2. Item 92 is blocked by section 20.** See sections 2 and 4.

**F3. The one failing test is caused by an untracked probe, and was there before this change.** `tests\test_latest_attempt_tiebreak.py::TheWholeSetTest::test_every_pick_orders_by_extracted_at_then_rowid` sweeps the root `.py` files. It fails on `probe_image_quality.py:165` (`ORDER BY extracted_at DESC` with no `, rowid DESC`). `git ls-files` does not know that file, so a clean checkout passes. The brief says leave probe files alone, so I have. **Obvious fix:** archive or delete the probes once amendment 659 to 661's work is done, or add `, rowid DESC` to that one query. That is Paul's or the consultant's call, since the probe is theirs.

**F4. `CLAUDE.md:963` still says `OPENAI_MODEL (default: gpt-4o)`.** It is a one-word fix. Not made, because `CLAUDE.md` has another session's uncommitted edits in the working tree, and committing it would commit theirs. Recommended: the consultant changes `gpt-4o` to `gpt-6-luna` on that line. `2026-08-20_LIST_settings_firm_and_client.md:253` (S2) is the same and is also the consultant's.

**F5. `.env.example` also has another session's uncommitted edit** (an `ANTHROPIC_API_KEY` block, dated 2026-11-30 in its own comment). I staged only my one-line hunk with `git apply --cached`, so their block is still uncommitted in the working tree.

**F6. The classifier call sends no output cap.** At no thinking that is what it did before, and the reply is a small structured object. If anyone ever moves it off `none`, it would need `max_completion_tokens`. Recorded, not changed.

**F7. No automatic re-reads on the first start of this commit.** This is a finding, not a defect. The commit changes `pipeline_version`, which is what makes `_retry_failed_receipts()` re-extract older `failed` and `needs_review` receipts, and each re-extraction is a paid call. The live database (read-only, 17:57 GMT) holds none of those inside the seven-day window, so the first start should make no retry calls.

## 9. Own mistakes, disclosed

- The first version of the new test imported `openai.resources...` at module level. It passed alone and broke collection in the full suite, because other tests fake the `openai` module. Fixed by reading the signature in a child process.
- My first draft of the cap comment said "25,000 is OpenAI's own suggested starting reserve". I have not seen that on an OpenAI page; it is amendment 659's statement. Reworded to cite amendment 659 before committing.
- My first draft of this report said the reader's call was at line 183 and that the new file held 17 tests. Read back against the files, it is line 171 and 15 tests. Corrected before committing.

## Confidence

- **High** that the two calls send what section 5 says. Asserted by tests through the real `extract()` and on the syntax tree, with ten mutations each caught.
- **High** that no other OpenAI call exists in production code. Enumerated from the syntax tree, not by grep.
- **Medium** that the live API accepts the classifier call as written. See section 7.
- **Medium** on the item 92 design's Desktop half. I read `parseItem()`, not the Receipts tab's rendering of notes.
