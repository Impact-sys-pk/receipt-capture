# Report: a reply that is a list holding one receipt

Written 2026-12-19 by Claude Code, from `PROMPT_claude_code_2026-12-19_single_object_list.md`, which carries out amendment 662 and flag F1 of `2026-12-19_REPORT_claude_code_gpt_6_luna_no_thinking.md`. For the consultant session and Paul.

The brief did not name a file for this report. I have written it here, beside the previous one.

## In short

A JSON array holding exactly one object is now read as that object. The receipt then goes on exactly as it would if the model had returned the object on its own. That was checked field by field against the bare object, and through a real `process_once()` on the inbox route. The stored reply is still the list, so the retry sweep still treats it as not usable. Nothing else changed.

## The change

| File | Lines | What |
|---|---|---|
| `worker\extraction\openai_vision.py` | 212-221 | New: `if isinstance(parsed, list) and len(parsed) == 1 and isinstance(parsed[0], dict): parsed = parsed[0]`, with a comment. It sits after the JSON is parsed and before the two-or-more guard. `raw` is not touched |
| `tests\test_list_reply.py` | 96-109 | The existing list test is split in two, see below |
| same | 117-188 | New `ONE`, `BARE`, `LIST_OF_ONE` and class `AListOfOneIsItsObjectTest`, four tests |
| same | 220-232 | New `test_a_list_of_one_goes_on_as_the_bare_object_does`, through `process_once()` |

The scope was kept as the brief set it:
- **`MULTIPLE_RECEIPTS_INSTRUCTION`** was not touched.
- **The two-or-more path** was not touched. The `len(parsed) > 1` guard is unchanged, and `test_two_or_more_still_get_the_several_receipts_note` holds it.

## The empty array

**Today, and still:** `[]` is a list of length 0. It misses both the new line and the two-or-more guard, reaches `parsed.get(...)`, and raises `AttributeError`. That becomes a generic `ExtractionReplyError`, which is not retried. The receipt is `failed` with `validate()`'s notes, not the several-receipts note. **I did not change it.** `test_an_empty_list_is_not_called_several` holds that it still raises.

The notes it gets are untrue in the same way the list-of-one notes were: "missing supplier_name" for a reply that read nothing. I have flagged it below rather than deciding it.

## The two things the brief required to stay true

**1. A stored list reply still reads as not usable to the retry sweep.** `reply_is_usable()` in `worker\extraction\stored_reply.py:33` is unchanged and returns `False` for any list. The change leaves `raw` alone, so `extractions.raw_response` still holds the list as the model sent it. `test_the_reply_stored_is_the_reply_the_model_sent` holds that. `test_a_stored_list_is_still_not_usable_to_the_retry_sweep` asserts `False` for a list of one and for the list of four, and `True` for the bare object. **Checked:** both pass, and the second also passed before the change.

**2. The existing test.** It was `TheExtractorTest.test_an_empty_list_or_a_list_of_one_is_not_called_several`. It asserted that `"[]"` and `'[{"supplier_name": "Shell"}]'` each **raise**, with a note other than `MULTIPLE_RECEIPTS_NOTE`. After this change a list of one does not raise, so the test could not stand as written. **What I did:** split it.
- `test_an_empty_list_is_not_called_several` keeps the `"[]"` half exactly as it was. Its docstring strikes through the old name and says why the list of one left.
- The list-of-one half moved to `AListOfOneIsItsObjectTest`, and now asserts the opposite: it is read.
- A new `test_a_list_of_one_thing_that_is_not_an_object_is_not_unwrapped` holds that `["Shell"]`, `[42]`, `[[]]`, `[null]` and `[[{}, {}]]` still raise without the several-receipts note.

## Red before green

Run before the production change, `tests\test_list_reply.py`: 4 failed, 10 passed.

| Test | Before | After |
|---|---|---|
| `AListOfOneIsItsObjectTest::test_every_field_is_what_the_bare_object_gives`, both subtests (plain and fenced) | fail: `ExtractionReplyError: 'list' object has no attribute 'get'` | pass |
| `AListOfOneIsItsObjectTest::test_the_reply_stored_is_the_reply_the_model_sent` | fail, same | pass |
| `TheOperatorCanTellTheTwoApartTest::test_a_list_of_one_goes_on_as_the_bare_object_does` | fail: `'failed' != 'ok'`. The bare object reaches `ok`; the list of one was `failed` | pass |

These passed both before and after, on purpose, as guards on what must not change:
- `test_a_stored_list_is_still_not_usable_to_the_retry_sweep`
- `test_two_or_more_still_get_the_several_receipts_note`
- `test_an_empty_list_is_not_called_several`
- `test_a_list_of_one_thing_that_is_not_an_object_is_not_unwrapped`

## Breaking it on purpose

Each mutation's anchor was checked to match once, its diff was printed, and the file was restored byte-for-byte afterwards; the `git diff --stat` afterwards showed only the ten added lines. Run over `tests\test_list_reply.py` and `tests\test_gpt_6_luna_parameters.py`.

| Mutation | Result | Caught by |
|---|---|---|
| M1 the new line removed | 4 failed | the three red tests above, the field test in both subtests |
| M2 `and isinstance(parsed[0], dict)` dropped | 1 failed | `test_a_list_of_one_thing_that_is_not_an_object_is_not_unwrapped`, subtest `[[{}, {}]]` |
| M3 `== 1` made `>= 1` | 4 failed | `test_two_or_more_still_get_the_several_receipts_note`, `test_a_list_of_four_names_more_than_one_receipt`, `test_a_fenced_list_is_the_same`, `test_a_photo_of_four_is_one_call_failed_and_says_so` |
| M4 `parsed[0]` made `parsed[-1]` | **survived** | none, and none can: with exactly one item, `[-1]` and `[0]` are the same item, so this mutation changes no behaviour |

**M2 first survived in my own draft, disclosed.** Before running any mutation I saw that the dict check made no difference for the four non-object cases I had written: each raises either way, because `.get` fails on a string, a number, an empty list or None. A list holding a list of two is the case that tells, because unwrapping it would make a list of two and call it several receipts. I added `[[{}, {}]]` before the mutation run. Without it the dict check would have been untested.

## Full suite

`.\.venv\Scripts\python.exe -m pytest -q`, 2026-12-19, before the commit: **1 failed, 2,444 passed, 2 skipped, 1,937 subtests passed.** The one failure is `tests\test_latest_attempt_tiebreak.py::TheWholeSetTest::test_every_pick_orders_by_extracted_at_then_rowid`. It was there before this change, caused by the untracked `probe_image_quality.py:165`, which is flag F3 of the previous report. The count is up from 2,438 by six tests.

## Flags

**F1. An empty list still fails with untrue notes.** `[]` ends `failed` with `validate()`'s "missing supplier_name" and the rest, when the model read nothing at all. The brief leaves this undecided. A note saying the reader returned no receipt would be honest. That needs a decision on its wording and status, so I have not made it.

**F2. A new receipt whose reply is a list of one, and which ends `needs_review`, will not be retried automatically on a later version change.** This is the other side of the brief's own requirement. The stored reply is the list, so `reply_is_usable()` says not usable, and the sweep skips it. A bare-object reply in the same state would be retried. The receipt still reaches Review, so nothing is lost; it just waits for Paul rather than being re-read. Making the sweep accept a list of one would mean changing `reply_is_usable()`. That would also make any existing receipt with such a stored reply eligible for re-reading, which the brief rules out. Recorded so the difference is known, not fixed.

**F3.** Unchanged from the previous report: the tiebreak test fails on an untracked probe file.
