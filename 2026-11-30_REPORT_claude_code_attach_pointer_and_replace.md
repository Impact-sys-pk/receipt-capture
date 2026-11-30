# The attach pointer, the replace on a change of kind, and the republish log line

Claude Code, 2026-11-30, from `PROMPT_claude_code_2026-11-30_attach_pointer_and_replace.md`
and D25, D26, D28 and D29 of `2026-11-29_NOTE_client_folder_structure.md`.

**Not committed.** The brief does not say AUTOMATIC, so the commit is proposed at the end.
**Nothing was written to `C:\Intellibills\db\receipts.db` or into `Clients\`.** The live
database was only read, read-only: 15 `bank_attachment` receipts, none sharing bytes with
another for the same client, 1 `statements` row, no week with two rows, no `pointed` events.
So nothing already recorded is touched by any of this.

`2026-07-25_BUILD_STATUS.md` is the consultant session's to mark, so it was not touched.

## What I read

- `PROMPT_claude_code_2026-11-30_attach_pointer_and_replace.md`, whole.
- `2026-11-29_NOTE_client_folder_structure.md`: D21 to D30.
- `2026-11-30_REPORT_claude_code_platform_statement_duplicates.md`, my last report, whole.
- `worker\attached.py` and `worker\attachments.py`, whole.
- `worker\publish.py`: `_warn_if_already_published()` and `publish_receipt()`.
- `worker\resolution\service.py`: `discard_receipt()`, `_receipt_for_note()`,
  `_apply_attached_note()`, `_attached_note_for_a_document()`, `apply_resolution_note()`.
- `worker\database\repository.py`: `find_blocker_by_hash()`, `remove_document_row()`.
- `worker\filing.py`: `statement_destination()`, `attachment_destination()`.
- `app.py`: `_consume_resolution_notes()`.
- `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
  read only: `uberUndoWeek()`, `uberUndo()`, `uberAttachStatement()`, every `discarded` note
  writer (four), the D25 block around `recordAttachedDocument()`, the Detach handler, and
  `drainAttachments()`.

## What I built

### D26. The republish line, `worker\publish.py`

- `publish_receipt()` and `_warn_if_already_published()` take `republish_reason`, default None.
- **With none, the WARNING is word for word as before.** A test holds it to the exact string.
- **With one, a single INFO line**: `receipt {id} republished: the file was replaced. To {destination}, where {n} item(s) landed before, the last at {time} as {path}`.
- `REPUBLISH_FILE_REPLACED` is the one reason today. `publish_document()` and `_publish()` in
  `worker\attachments.py` pass it through. **`_replace_statement()` is the only caller that sets
  it.**
- **The call in `worker\resolution\service.py` is untouched.** A syntax-tree test lists every
  caller of `publish_receipt()`, `publish_document()` and `_publish()` across `app.py` and
  `worker\`, and holds that the service's call passes no reason and that exactly three calls,
  all in `worker\attachments.py`, do.

### D25. The same document on several bank lines, `worker\attached.py`

On the attach route with no `kind`:

1. The hash is checked with `find_blocker_by_hash()`, scoped to the client.
2. **If those bytes are already a `bank_attachment` receipt for the client**, nothing is
   archived and no row is written. A `pointed` event under the new id names the first
   receipt, reason `same_bytes`, the D21c event. One INFO line names both ids.
3. Message and document go to `Attached\processed\`.
4. A message delivered again finds the pointer and writes nothing.

At Post, in `apply_resolution_note()`: an `attached` note whose id has no row follows the
pointer through `receipt_pointed_at()`, one step, and `_apply_attached_note()` runs on the first
receipt. **One client folder copy**, whichever line is posted first, because the existing
"already copied" check on `filed_path` stops a second. An INFO line names both ids.

**Only to a record still `bank_attachment`.** If the first line was detached and its receipt
discarded, the pointer is not followed and the note fails into `Resolutions\failed\`, rather than
writing a copy of a document somebody removed.

**A `discarded` note never follows this pointer.** D25 says the document stays because the
other lines rely on it.

### D28. A change of kind into a week already filed, `worker\attachments.py`

I made the list again from the syntax tree: every call to `record_attachment()`,
`statement_destination()`, `save_statement()`, `update_statement_period()`,
`move_attachment_to_statement()`, `move_statement_to_attachment()` and
`replace_statement_file()` in `app.py`, `worker\` and the root scripts. `file_statement()` in
`worker\filing.py` is imported by `app.py` and called nowhere. **Four places filed an App
Statement beside a week already filed:**

| Place | Route | Now |
|---|---|---|
| `reclassify_failed_receipt()` | the retry finds a failed receipt is an App Statement | `replace_same_week=True` |
| `_receipt_to_attachment()` | `change_kind` note on a receipt | `replace_same_week=True`. The receipt's own `Receipts\` copy moves to become the week's file |
| `_apply()`, a `statements` row | `change_kind` note moving a statement to another week | `_change_into_a_week_already_filed()` |
| `_apply()`, an `attachments` row | `change_kind` note making a document an App Statement | `_change_into_a_week_already_filed()` |

`_change_into_a_week_already_filed()` reuses `_replace_statement()`, so it is D21a unchanged:
the kept row keeps its id and takes the converted file, the earlier copy goes, the new copy
takes the plain name, the archive keeps both, the converted id is pointed at the kept row, and
the kept row republishes with D26's reason. **Then the converted document's own row is
removed**, with a `kind_changed` event carrying the note's `resolved_at`.

**The already-applied check in `_apply()` now runs first**, before the id is looked up. A
converted id has no row afterwards, so a note delivered again would otherwise fail.

**A statement is never replaced by itself**: the week's rows are taken without the converted
id.

### D29. The discard path follows a pointer, `worker\resolution\service.py`

`_discarded_note_for_a_document()`, asked before the receipt, as the `attached` note is. It uses
`resolve_document()`, the same lookup, so a document's own id and a pointed id are both answered.

What it does is what Delete on the Documents tab does: the row goes, with a `deleted` event
holding it as it was, plus the note's id and reason. **The archive copy stays.** **The client
folder copy goes only when the note says `delete_client_copy`**, because that is the operator's
answer and `discard_receipt()` honours it the same way. A note delivered again is answered
"Already applied" from the `deleted` event.

## Tested

`tests\test_attach_pointer_and_replace.py`, new: 30 tests, 6 subtests. **Written before the
code.** Run against the unchanged code: 24 failed, 9 passed. I read each failure's first error
line, and each failed for the reason it was written for. The 9 that passed were the boundaries
that should not move: a different document, another client, a first record discarded, the
WARNING with no reason, a receipt discarded as a receipt, and a different week.

Changed: `tests\test_attached_app_statement.py`, the caller-set test now expects
`replace_same_week=True` from all six callers, old values kept in a comment, and the `-2` test
renamed to say it holds `record_attachment()`'s default. `tests\test_stage4_client_copy.py`,
`find_blocker_by_hash()` gains a sixth caller, `record_attached_document()`. Both went red first.

### Mutations

20 mutations, each anchored to one place, the anchor asserted to match once, the diff printed,
and run against five files: `tests\test_attach_pointer_and_replace.py`,
`tests\test_attached_app_statement.py`, `tests\test_attached_document.py`,
`tests\test_stage4_client_copy.py` and `tests\test_attachments_stage_one.py`. **Every one was
caught.** The harness and its full output:

- `C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2add91fa-12a1-4ac9-865b-9d453d061e9c\scratchpad\mutate_d25.py`
- `C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2add91fa-12a1-4ac9-865b-9d453d061e9c\scratchpad\mutations.txt`

| | Mutation | Caught by |
|---|---|---|
| M1 | with a reason, the WARNING still follows the INFO | the reason test, the D21a replacement test, the receipt change of kind test |
| M2 | the reason ignored | the same three |
| M3 | `_replace_statement()` passes no reason | the D21a replacement test, the caller-set test, the receipt change of kind test |
| M4 | D25 never points | 8 D25 tests |
| M5 | D25 writes no pointer | 5 D25 tests |
| M6 | D25 delivered again writes a second pointer | `test_delivered_again_it_writes_no_second_pointer` only |
| M7 | the pointer followed to a discarded record | `test_a_pointer_to_a_discarded_record_is_not_followed` only |
| M8 | the `attached` note does not follow the pointer | the two Post tests |
| M9 | D29 not asked | 6 D29 tests |
| M10 | D29 deletes the copy whatever the note says | the `delete_client_copy=False` subtest only |
| M11 | D29 delivered again not answered | `test_the_same_note_delivered_again_is_applied_once` only |
| M12 | D29 looks up by own id only, no pointer | the 4 pointed-id D29 tests, and not the own-id one |
| M13 | the retry route does not replace | its own test and the caller-set test |
| M14 | the receipt change of kind does not replace | its own test and the caller-set test |
| M15 | a document change of kind does not replace | the statement, attachment and delivered-again tests |
| M16 | a statement can replace itself | `test_a_statement_kept_in_its_own_week_is_not_replaced_by_itself` only |
| M17 | the change of kind already-applied check gone | mine, and `ChangeKindTest::test_the_same_note_twice_changes_nothing_the_second_time` in `test_attachments_stage_one.py` |
| M18 | the own-week move goes to `-2` again | the own-week test only |
| M19 | the converted row not removed | the statement, attachment and delivered-again tests |
| M20 | a `discarded` note follows a receipt pointer | `test_a_discarded_note_on_a_pointed_line_leaves_the_record` only |

**M12 was wrong the first time and I ran it again.** As first written it called a name that did
not exist, so every poll crashed and 14 tests failed for that reason, not for the mutation.
Rewritten to call `find_document()`, it fails exactly the four pointed-id tests and passes the
own-id one, which is the property it is meant to show.

## Anything in the brief that is wrong

- **D29 is wider than it says.** The brief and D29 put the failure on a pointed id after a
  D21a replacement. **A document's own id failed the same way.** Every App Statement attached
  with a kind since D10 has no `receipts` row, so `uberUndo()` or Detach on its line sent a
  `discarded` note that landed in `Resolutions\failed\`. `test_a_documents_own_id_is_discarded_too`
  was red before the change. One fix covers both.
- **D21a's "so the Documents tab shows the newer file" is not true today**, and D28 inherits
  it. `drainAttachments()` in `IntelliBooks-Desktop-v3.html` skips an item whose `document_id`
  is already on the tab (`already++`) and removes the tray file. It never updates the row. It
  also reads neither `replaces_receipt` nor a `kind` of `receipt`. So a republished item changes
  nothing on screen.
- **`uberUndo()` sends `delete_client_copy:false` on a premise D10 made false.** Its comment
  says "No client folder copy exists, because Undo refuses a posted week". Since D10 an App
  Statement's copy is written on arrival. With D29 honouring the flag, Undo now removes the row
  and leaves the copy in the client folder with nothing recording it.

## What I need from the IntelliBooks Desktop side

All in `IntelliBooks-Desktop-v3.html`, the consultant session's file.

1. **`uberUndo()`: send `delete_client_copy:true`.** Otherwise each undone week leaves an
   untracked `Uber_{week}.pdf`, and re-attaching that week files `Uber_{week}-2.pdf` beside it,
   the D10 duplicate again.
2. **`drainAttachments()`: update a row whose id is already on the tab**, not skip it. Without
   that, D21a and D28's republish reach the tray and stop there.
3. **D25's two sides decide "pointed" differently, and one case disagrees.** Desktop marks a
   line pointed when another transaction in the books has the same `docHash`. The pipeline
   points when the client already has a `bank_attachment` receipt with those bytes. **A
   document attached before Desktop recorded `docHash`** has none, so attaching the same bytes
   again: the pipeline points, Desktop says not pointed. Detach on that new line then sends a
   `discarded` note, which by design does not follow a receipt pointer and lands in
   `Resolutions\failed\`. Loud, not lossy. Up to you whether to close it.
4. Already done by the consultant session, read and not changed: Detach on a pointed line sends
   no note. And the comment above `transactionsRelyingOnDocument()` records that detaching the
   holder line leaves the pointed lines showing a document whose record was discarded. With
   this change, their Post then fails into `Resolutions\failed\`, by the rule above.

## Flags

**F1. Bytes already an `ok` receipt, on the attach route with no kind, are filed again as
before.** D25 points only at a `bank_attachment` record. An `ok` receipt is one emailed in and
published. Pointing at it would make the attach behave like Attach on the Receipts tab, which
is a decision, not a fix. Today's behaviour is kept: a second `bank_attachment` row and, at
Post, a second copy. The same is true of bytes already an App Statement or Attachment on this
route. **Recommendation:** leave it until a real case appears. It needs your word.

**F2. The copy for a shared document is named from the first transaction**, whichever line is
posted first, because the record and its arrival values are the first line's. With twelve
direct debits the name carries January's date and amount. **Recommendation:** accept it. One
document, one copy, one name.

**F3. A change of kind republishes with the auto-retry WARNING**, where it does not replace.
D26 asked for the replacement only, so the plain change of kind is unchanged.
**Recommendation:** pass a reason there too, "the kind was changed". Two lines in
`worker\attachments.py`, one test. Say yes and it is done.

**F4. The undo of a shared App Statement.** Two bank lines can hold ids for one App Statement:
the same bytes attached twice under D21c. `uberUndo()` writes a note for its own line's id
whether pointed or not, and D29 now discards the document the other line relies on. Not a
realistic Uber case, because two weeks never share bytes.

## Mistakes, mine

- **The mutation harness rewrote each file it mutated with Windows line endings** in the
  working copy, because it restored with `Path.write_text()`. The repository's
  `.gitattributes` stores LF (`text=auto eol=lf`), so nothing committed changes. I converted the
  four files it touched back to LF and checked with `git ls-files --eol`: all four `w/lf`.
  `worker\attached.py` and `worker\attachments.py` were `w/lf` before. `worker\publish.py` and
  `worker\resolution\service.py` were already `w/crlf` when I first looked, which was during the
  run, so I cannot say which they were before it. Both are `w/lf` now. The harness now reads
  and writes bytes.
- `TheRepublishLineTest` first published a stand-in document outside the practice root, so the
  item build failed and logged an unrelated ERROR. The assertions were about the line before
  it, so they held, but the noise was mine. The build and write are now stood in for.
- One test of mine was wrong at first: `test_a_statement_moved_to_a_week_already_filed` looked
  at the later week's folder for the moved file, and both weeks are in the 2026-27 folder, so
  it was looking at the kept file. Corrected to assert the one row and the one file.
- My first fix for the own-week move added `_plain_statement_path()`, a new caller of
  `client_subfolder()`. `tests\test_stage4_client_copy.py`'s set of routes into `Clients\`
  caught it. It composed a path and wrote nothing, but I replaced it with
  `_already_at_the_plain_name()`, which asks `statement_destination()`, already on that list,
  rather than widening the list.
- **One thing I changed that the brief did not name**: a change of kind that keeps a statement
  in its own week moved its copy to `Uber_{week}-2.pdf` beside where it was, leaving the plain
  name empty. Found by `test_a_statement_kept_in_its_own_week_is_not_replaced_by_itself`, red
  before the change. It is the D28 duplicate by a third door, so I fixed it: a copy already at
  the plain name stays.

## Proposed commit

**Suite, run after every change above:** 2350 passed, 2 skipped, 1865 subtests, 2026-11-30.
Before this work it was 2320 passed, 2 skipped, 1849 subtests, my last report.

```
feat(attachments): D25 pointer for a shared document, D26 republish line, D28 replace on a change of kind, D29 discard follows a pointer

The no-kind attach points bytes already a bank_attachment at that record, and its
note at Post is answered through the pointer. A replacement republishes with an
INFO line. Every change of kind into a filed week replaces it. A discarded note
for a document, own id or pointed, removes it.

Files: worker/attached.py, worker/attachments.py, worker/publish.py,
worker/resolution/service.py, tests/test_attach_pointer_and_replace.py,
tests/test_attached_app_statement.py, tests/test_stage4_client_copy.py
```

Then the report on its own: `docs(report): attach pointer and replace, D25 D26 D28 D29`.

**Branch:** `feat/console-phase0`, as the last two. **Push:** not proposed until you have read
this.

**Confidence: high** that the four changes do what D25, D26, D28 and D29 say, because each was
red before the code and each line of new behaviour has a mutation that a named test catches.
**Medium** on how it looks in IntelliBooks Desktop, because I read that file and did not run it,
and two of the items above say the screen will not yet show what the pipeline now does.
