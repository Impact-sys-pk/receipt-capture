# IntelliBooks Desktop is told when a document has gone

Claude Code, 2026-11-30, from `PROMPT_claude_code_2026-11-30_deleted_document_item.md`.

**Committed on `feat/console-phase0`**, on Paul's yes of 2026-11-30, with his two answers below
built first. See "After Paul's answers" at the end.
**Nothing was written to `C:\Intellibills\db\receipts.db` or into `Clients\`.**
**`IntelliBooks-Desktop-v3.html` was read and not changed.** Its md5 is
`8b284c02ed68944ae4aacf0abde1c407`, the one the brief gives.

## What I read

- The brief, whole.
- `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`:
  `parseAttachmentItem()`, `attachmentItemRemoves()` and `drainAttachments()`.
- `worker\attachments.py`: `ITEM_KEYS`, `item_for()`, `_publish()`, `publish_receipt_moved()`,
  `apply_delete_note()`, `_change_into_a_week_already_filed()`.
- `worker\publish.py`: `build_item()`, `write_item()`.
- `worker\resolution\service.py`: `_discarded_note_for_a_document()`.
- `app.py`: `_change_to_receipt()`.
- `tests\test_attachments_stage_one.py`: `DeleteTest` and the helpers it uses.

## Where a document row is removed

The brief names Delete. I enumerated the rest from the syntax tree: every call of
`remove_document_row()` across `app.py`, `worker\` and the root scripts. **Four.**

| Caller | Did it tell Desktop? |
|---|---|
| `apply_delete_note()`, Delete on the Documents tab | **No.** The brief's case. |
| `_change_to_receipt()` in `app.py`, a document made a receipt | Yes, `kind` `receipt` through `publish_receipt_moved()`. Left as it is, per the brief. |
| `_change_into_a_week_already_filed()`, D28, built by me today | **No.** The converted id's row went and Desktop holds a row under it. |
| `_discarded_note_for_a_document()`, D29, built by me today | **No.** Undo import or Detach on a document left its row on the tab. |

The other two `DELETE FROM` statements in `worker\database\repository.py` belong to
`move_attachment_to_statement()` and `move_statement_to_attachment()`. The id survives those and
the document is republished under it, so Desktop updates the row.

**The two I built today had the brief's fault and I fixed them with it.** Same cause, same fix,
and they are my own gaps from this afternoon. Say if you wanted them left.

## What I built

**`publish_removed(repo, record)`** in `worker\attachments.py`, called after the row is removed
in the three "No" places above. It publishes the document's item once more, with `removed` true.

**Through `item_for()`, not beside it.** So a removal has the same shape as every other item,
and Desktop's `parseAttachmentItem()` reads it with no special case. The record passed is the
row as it was, read before it was removed. That is the only place its values still exist.

**`removed` is on every item now**: false on every ordinary one, true on a removal. One shape,
and Desktop reads `o.removed===true`, so false changes nothing there. It is in `ITEM_KEYS`.

**What the item carries honestly, and what it cannot:**

- `document_id`: true, and what Desktop finds the row by.
- `client_id`: true, and what Desktop checks the client with.
- `kind`, `platform`, `week_ending`, `original_filename`, `source`, `received_at`,
  `needs_review`, `review_reasons`: true of the row when it was removed.
- `client_copy`: **null**. That copy has been deleted, or under D28 it is no longer this
  document's. `filed_path` is cleared before the item is built, as `publish_receipt_moved()`
  already does.
- `archive_path`: true. The archive copy is never deleted.
- **It cannot carry a current state.** There is no row any more. After the item is published,
  the only record of the removal is the `deleted` or `kind_changed` event.

**Under D29, the item goes under the document's own id, not the note's.** A `discarded` note
on a pointed id removes the document it points at, and that document's id is the one Desktop
holds the row by.

**It logs why**: `receipt {id} republished: the document was removed. ...` at INFO, D26's line
with a third reason, `REPUBLISH_REMOVED` in `worker\publish.py`. Without a reason every Delete
would have logged the auto-retry WARNING, whose stated cause it is not. I added this reason
without asking because it is D26's rule applied to a third case. Say if you want it otherwise.

**It goes through `publish_receipt()`**, the one item writer, so the attempt is in
`publish_events` like every other.

**A failure is recorded and not retried.** If the archive copy were missing, `build_item()`
refuses and a `failed` row says why. `publish_missing()` sweeps only rows that exist, so
nothing tries again. The row would stay on the tab, marked "delete sent". That needs a missing
archive copy, which the pipeline never deletes.

## Tested

Written before the code. Run against the unchanged code, 7 failed and 1 passed. Each failure was
a `KeyError: 'removed'`, a publish count of 1 where 2 was expected, or no INFO line. The one
that passed is the boundary: a delete note for an id nobody holds publishes nothing.

In `tests\test_attachments_stage_one.py`, `DeleteTest`, 6 new:

- the item says `removed`, names the id and the client, keeps the kind, has no `client_copy`,
  and the same `archive_path` as before;
- the removal is a second `published` row in `publish_events`;
- it logs the INFO line and no WARNING;
- the same delete twice publishes once;
- a delete not applied publishes nothing;
- a document made a receipt still says `kind` `receipt`, with `removed` false.

In `tests\test_attach_pointer_and_replace.py`, 2 new: the D29 discard tells Desktop under the
document's own id, and the D28 conversion tells it about the converted id while the kept id's
item says `removed` false. The caller-set test gains `publish_removed()` as a caller passing a
reason.

**Suite:** 2366 passed, 2 skipped, 1865 subtests, 2026-11-30. Before: 2358.

### Mutations

8, each anchor asserted to match once, diff printed, files restored byte for byte, run against
six files. Harness:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2add91fa-12a1-4ac9-865b-9d453d061e9c\scratchpad\mutate_removed.py`.
**All caught.**

| | Mutation | Caught by |
|---|---|---|
| R1 | Delete publishes nothing | 4 `DeleteTest` tests |
| R2 | the D28 converted id publishes nothing | the D28 test only |
| R3 | the D29 discard publishes nothing | the D29 test only |
| R4 | the item does not say `removed` | the delete, D28 and D29 tests |
| R5 | the deleted copy still named in `client_copy` | the delete and D29 tests |
| R6 | no reason, so the WARNING | the log test and the caller-set test |
| R7 | `item_for()` always says false | the delete, D28 and D29 tests |
| R8 | the key not on the item at all | those three, and the receipt test |

**Anchor care.** The two `publish_removed(repo, record)` calls in `worker\attachments.py`
differ only in indentation, so the shorter is a substring of the longer. Each anchor carries the
line before it.

## Should the two cases look the same on the wire?

**Yes, I think so, and nearly they do now.** Both items carry `removed`. A document made a
receipt says `kind` `receipt` and `removed` false. It means the row leaves the tab all the same,
so Desktop has to know two signals: `attachmentItemRemoves()` checks both.

**Recommendation:** `publish_receipt_moved()` also sets `removed` true, and keeps `kind`
`receipt` as the record of what it became. Then `removed` is the one signal, and `kind` only
ever names a kind. One argument in `worker\attachments.py` and one test. Desktop accepts it
today, so nothing changes there. **Not done, because the brief said leave that route.** Say yes
and it is done.

## Anything in the brief that is wrong

Nothing wrong. One thing short: it names the Delete, and the same fault was in the two removal
paths I built earlier today, D28 and D29. Both are covered.

## Flags

**F1. `ITEM_KEYS` is read by nothing.** No production code or test reads it, checked by grep
over `worker\`, `app.py` and `tests\`. It is a second copy of `item_for()`'s keys, kept by hand.
I added `removed` to it, which is exactly the kind of upkeep a copy needs. **Recommendation:
delete it**, and point the module docstring's "Keys are in `ITEM_KEYS`" at `item_for()`. The
alternative, a test that holds the two equal, adds something to protect a thing that need not
exist. It needs your word, because the docstring calls it "the item contract, in one place".

## Mistakes, mine

None I found in this piece.

## After Paul's answers, 2026-11-30

**1. `publish_receipt_moved()` now sets `removed` true and keeps `kind` `receipt`.** One signal
that a row leaves the tab, and `kind` only ever names a kind. The test that held `removed` false
on that item is now `test_a_document_made_a_receipt_says_removed_and_keeps_kind_receipt`. Run
before the code: `AssertionError: False is not True`. After: green.

**2. `ITEM_KEYS` is deleted.** Before deleting, `git grep` over every tracked file outside
`archive\` found it in three places, all in `worker\attachments.py`: the definition and two
sentences of prose. Nothing read it. The module docstring now says the keys are `item_for()`'s
plus the two `publish.build_item()` adds, with the old wording struck through. The two mentions
left are the struck records of the deletion.

**3. `worker\classification.py`: included, as a commit of its own**, so the log shows it as the
consultant session's fix and not part of the removed item. Before committing I checked its
comment against the installed SDK, reading `inspect.signature` of
`anthropic.resources.messages.Messages.create` and calling nothing: version 2.14.0, 24
parameters, no `temperature`, no `top_p`. **One sentence in the comment goes further than that
check**: "the real SDK has never accepted it". I verified 2.14.0 only. `requirements.txt` asks for
`anthropic>=2.14.0`, so 2.14.0 is the oldest this project accepts, and the claim holds for every
version it can install today. I left the wording as the consultant session wrote it.

**The suite was green with it**: 2366 passed, 2 skipped, 1865 subtests, after both answers above
were built.

**4. Your question 5, the guard on the keywords sent to the SDK.** Worth having, and I would
put it in the stub rather than beside it.

- **The fault is the stub, not a missing check.** `FakeMessages.create(self, **kwargs)` in
  `tests\test_attachments_stage_one.py` accepts anything, so it modelled a call that records
  rather than a call that can refuse. That is this file's own rule from 2026-09-08: a stub must
  model what the real function does. A separate guard comparing keywords adds something to
  protect a stub that should not be that loose.
- **The fix:** `FakeMessages.create()` binds its keywords to
  `inspect.signature(anthropic.resources.messages.Messages.create)` before it does anything
  else. An unknown keyword then raises `TypeError` exactly as the real SDK does, and every test
  that drives `classify()` checks it. `anthropic` is imported for the signature only, never
  instantiated, never called.
- **Why that beats a source guard.** It checks the call as made, every keyword on every path the
  tests drive, not a reading of the source that has to know which call to look at. And
  `requirements.txt` has `anthropic>=2.14.0` unpinned above, so it checks against whatever
  version is installed, which is the one that runs live.
- **What it does not catch**: the shape inside `messages`, and anything a test never drives.
  The same looseness may exist in the stubs for the OpenAI extractor and the layer 5 call. **I
  have not checked those.**
- About ten lines and a mutation that puts `temperature=0` back. Say yes and it goes in its own
  commit.

## Proposed commit

```
feat(attachments): a removed document publishes an item saying so

Delete on the Documents tab, a discarded note for a document (D29) and the
converted id of a change of kind into a filed week (D28) now publish the
document's item once more with removed true, so IntelliBooks Desktop takes its
row off the tab. Every item carries removed, false unless the document has gone.
The republish logs "the document was removed" in place of the auto-retry WARNING.
A document made a receipt now says removed true as well, keeping kind receipt.
ITEM_KEYS, a hand-kept copy of item_for()'s keys that nothing read, is deleted.

Files: worker/attachments.py, worker/publish.py, worker/resolution/service.py,
tests/test_attachments_stage_one.py, tests/test_attach_pointer_and_replace.py
```

And separately, the consultant session's change:

```
fix(classification): the Haiku call no longer passes temperature, which anthropic 2.14.0 refuses

Files: worker/classification.py
```

Then this report on its own. Branch `feat/console-phase0`.

**Confidence: high** that each of the three removal paths now publishes `removed` true under
the id Desktop holds, because each has a test that was red first and a mutation it catches.
**Medium** that the row then leaves the tab on screen, because I read `drainAttachments()` and
did not run it.
