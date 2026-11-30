# A change of kind says why it republished

Claude Code, 2026-11-30, from Paul's decision on flag F3 of
`2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`, recorded as the extension of
D26 in `2026-11-29_NOTE_client_folder_structure.md`.

**Committed as `43a6c86` on `feat/console-phase0`**, on Paul's yes of 2026-11-30.
**Nothing was written to `C:\Intellibills\db\receipts.db` or into `Clients\`.**
**`worker\resolution\service.py` is not in the diff.** `git diff --stat` lists `app.py`,
`worker\attachments.py`, `worker\extraction_pipeline.py`, `worker\publish.py` and
`tests\test_attach_pointer_and_replace.py`, and no other code.

## What I read

- D26 and its extension in `2026-11-29_NOTE_client_folder_structure.md`.
- `worker\attachments.py`: `record_attachment()`, `_apply()`, `_receipt_to_attachment()`,
  `reclassify_failed_receipt()`, `publish_receipt_moved()`.
- `app.py`: `_change_to_receipt()`.
- `worker\extraction_pipeline.py`: `process_extraction_result()`'s signature and its
  `publish_receipt()` call.
- `worker\database\repository.py`: `list_publish_events()`.

## Every publish a change of kind makes

**Five, not one.** F3 named only the end of `_apply()`. Reading the routes found four more.
`list_publish_events()` reads every destination, so an id that landed as a receipt and
is then published as a document is a republish, and the WARNING fired there too.

| # | Where | Route |
|---|---|---|
| 1 | end of `_apply()` | a document changed to another document kind, or an App Statement moved to a week not yet filed |
| 2 | `record_attachment()`, called by `_receipt_to_attachment()` | a receipt changed into a document by a `change_kind` note |
| 3 | `record_attachment()`, called by `reclassify_failed_receipt()` | the retry finds a failed receipt is a document |
| 4 | `publish_receipt_moved()` | a document made a receipt: the `kind` `receipt` item for the Documents tab |
| 5 | `process_extraction_result()`, called by `_change_to_receipt()` | a document made a receipt: the receipt's own item |

**3 is the retry rather than a note.** I counted it a change of kind because D28 already does:
that route turns a receipt into a document. **Confirmed by Paul, 2026-11-30, and recorded in the
D26 extension**: the WARNING's stated cause is an auto-retry turning a failed receipt into an ok
one, and this route turns a failed receipt into a document, so that cause is false there too.

## What I built

- `REPUBLISH_KIND_CHANGED = "the kind was changed"` in `worker\publish.py`, beside D26's
  `REPUBLISH_FILE_REPLACED`.
- 1 and 4 pass it directly.
- 2 and 3: `record_attachment()` takes `republish_reason`, default None, and passes it to its
  two publishes. Only the two conversions set it. The four arrival routes pass nothing; theirs
  are first publishes, so no line is logged either way.
- 5: `process_extraction_result()` takes `republish_reason`, default None, and passes it to
  `publish_receipt()`. **Only `_change_to_receipt()` in `app.py` sets it.** That function is
  the shared receipt pipeline with 9 calls in `app.py`, counted from the syntax tree, two of them
  in `_change_to_receipt()`. So this was the one change outside `worker\attachments.py`. The
  other 7 calls leave it None and keep the WARNING.
- A change of kind that **replaces** a week still says "the file was replaced", from D26. Where
  both are true the replacement is the one logged.

**What Paul will see in `run.log`** in place of the WARNING:
`receipt {id} republished: the kind was changed. To {destination}, where {n} item(s) landed before, the last at {time} as {path}`.
The same line D26 gives, with the other reason.

## Tested

In `tests\test_attach_pointer_and_replace.py`:

- **`AChangeOfKindLogsTheChangeOfKindTest`**, 7 tests: one per route above (route 2 has two, a
  document kind and an App Statement), and a first publish that must log nothing.
  - Six of the seven were written before the code. Run against the unchanged code: 5 failed, each
    on the auto-retry WARNING, and the first-publish test passed.
  - **The seventh, `test_a_receipt_changed_into_an_app_statement_for_a_new_week`, was added
    afterwards**, because mutation K2 survived without it. So its evidence is the mutation, not a
    red run.
- **`TheResolutionServiceCallIsUntouchedTest::test_who_passes_a_reason`** lists, from the syntax
  tree, every call to `publish_receipt()`, `publish_document()` and `_publish()` that passes a
  reason. It now expects seven, and still holds that the call in `worker\resolution\service.py`
  passes none.
- **A new guard, `test_only_the_change_to_receipt_route_gives_the_receipt_pipeline_a_reason`.**
  The reason reaches `process_extraction_result()` through an `arguments` dict in `app.py`,
  which the test above cannot see. So it lists every `republish_reason` keyword in `app.py` with
  its function: one, in `_change_to_receipt()`.
- **The no-reason WARNING** is still held word for word by
  `TheRepublishLineTest::test_with_no_reason_the_warning_is_word_for_word_as_before`, unchanged
  and passing.

**Suite:** 2358 passed, 2 skipped, 1865 subtests, 2026-11-30. Before: 2350.

### Mutations

8, one per place the reason is passed, each anchor asserted to match once, diff printed, files
restored byte for byte. Run against six files: the five from the last report plus
`tests\test_publish_trigger.py`. Harness:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2add91fa-12a1-4ac9-865b-9d453d061e9c\scratchpad\mutate_f3.py`.

| | Mutation | Caught by |
|---|---|---|
| K1 | end of `_apply()` passes no reason | the two `_apply()` route tests, and the caller-set test |
| K2 | `record_attachment()`'s `statements` publish drops it | **nothing, first run.** After the test above was added: that test only |
| K3 | `record_attachment()`'s `attachments` publish drops it | the receipt and retry route tests |
| K4 | the retry conversion passes none | the retry test only |
| K5 | the receipt change of kind passes none | the receipt route test only |
| K6 | `publish_receipt_moved()` passes none | the document-made-a-receipt test |
| K7 | `process_extraction_result()` passes None | the document-made-a-receipt test |
| K8 | `app.py` passes None | the document-made-a-receipt test, and the `app.py` guard |

## Mistakes, mine

- **K2 survived on the first run.** No test reached `record_attachment()`'s `statements`
  branch from a conversion. Added the test, ran K2 again, caught.
- I first generated the mutation harness from a script, and it wrote broken strings, so it did
  not run. I wrote it out directly instead. That one also reads and writes bytes, so line
  endings are untouched this time: all five changed files are `w/lf`, checked with
  `git ls-files --eol`.
- My first draft of the `app.py` guard test left a dead loop in it. Removed before the runs above.
- My first draft of this report said `process_extraction_result()` had 11 call sites in
  `app.py`, taken from a grep that counted comments. The syntax tree gives 9: lines 465, 477,
  1660, 2083, 2115, 2480, 2512, 2740 and 2770.

## Proposed commit

```
feat(publish): a change of kind republishes saying the kind was changed, D26 extended

Five publishes a change of kind makes now pass "the kind was changed" in place of
the auto-retry WARNING: the end of _apply(), the two receipt conversions through
record_attachment(), publish_receipt_moved(), and the receipt item when a document
is made a receipt, through process_extraction_result(). With no reason the WARNING
is unchanged, and worker/resolution/service.py is untouched.

Files: worker/publish.py, worker/attachments.py, worker/extraction_pipeline.py,
app.py, tests/test_attach_pointer_and_replace.py
```

Then this report on its own. Branch `feat/console-phase0`.

**Confidence: high** that each of the five now logs the INFO line and that nothing else changed
its line: each has a test that went red on its mutation, and the caller-set guards fix who may
pass a reason. Route 3 counting as a change of kind is Paul's decision, above.
