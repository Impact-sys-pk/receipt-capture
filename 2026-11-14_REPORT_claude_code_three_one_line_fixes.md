# Report: three one-line fixes

Written 2026-11-14 by Claude Code, working
`PROMPT_claude_code_2026-11-14_three_one_line_fixes.md`. Times are Europe/London,
GMT in November, read from this machine's clock (`GMTST`).

**Nothing in `2026-07-25_BUILD_STATUS.md` or `2026-11-14_LIST_outstanding_items.md`
was touched.** Nothing was pushed. This report is uncommitted.

| Part | Commit | Suite after the commit |
|---|---|---|
| 1. `bank_attachment` refuses a resend | `e4e1d47` | 1907 passed, 2 skipped |
| 2. The dead branch in `process_extraction_result()` | `be2e534` | 1908 passed, 2 skipped |
| 3. The practice's name out of the test world | `9b1f639` | 1908 passed, 2 skipped, run again after the commit |

None of the three commits added a file.

---

## Part 1. The bank attachment. Commit `e4e1d47`

**Both of the consultant session's claims, checked against the code**:

- `config.BANK_ATTACHMENT_STATUS` is `"bank_attachment"`, its own status, so
  `status = 'ok'` could not match it.
- `worker/client_copy.py` lets it past the copy gate:
  `if validation_status not in (OK_STATUS, config.BANK_ATTACHMENT_STATUS):
  return None`. That copy is what writes `filed_path`, and `filed_path` is what
  the old `is_recorded_and_filed()` asked.

Both true.

**Built from `config`, not a literal.** `config.HASH_DUPLICATE_STATUSES =
("ok", BANK_ATTACHMENT_STATUS)` sits beside `BANK_ATTACHMENT_STATUS`, with Paul's
reason (nothing to retry). `find_ok_by_hash()` reads it into an `IN (?, ?)`. No
`ok` constant existed in `config` to reuse; the only one is `OK_STATUS` in
`worker/client_copy.py`, which the repository must not import.

**Red first**: 6 failed. `None != 'r-att'`, `module 'config' has no attribute
'HASH_DUPLICATE_STATUSES'`, and all four routes with
`the {route} route let the resend in`. The matrix in
`tests/test_hash_duplicate_ok_only.py` now splits the eight statuses into
`REFUSED_STATUSES` (two) and `ALLOWED_STATUSES` (six), and asserts they total
eight.

**What a refusal looks like for a `bank_attachment` match, route by route**:

| Route | What is written | Is it accurate? |
|---|---|---|
| Email attachment | WARNING `hash duplicate of {id}, skipping {name}`, a `duplicate_skipped` event with `duplicate_reason=file_hash_match`, and a `processed_attachments` row | yes, no status named |
| Embedded image | INFO `hash duplicate of {id}, skipping embedded image {name}`, and a `processed_attachments` row | yes, no status named |
| Capture inbox | INFO **`capture duplicate by hash of ok receipt {id}, ...`**, and the pair moves to `Processed\` | **no: it says `ok` for a `bank_attachment`** |

**Flag, not fixed: the capture line now repeats the fault item 34 corrected**, a
log line naming a status the code did not find. The allow line,
`capture hash matches {id} but no ok receipt`, is wrong in the same way.
**Recommended fix**: say "finished receipt" in place of "ok receipt" in both.
That is two strings and one test assertion
(`test_a_refusal_names_the_ok_receipt` asserts the current wording). It is a
change to a message, so I have left it for a yes.

**Comments corrected**: five comments at the three call sites said "an `ok`
receipt" and now name both. `app.py`'s syntax tree compared equal to HEAD's, so
nothing but comments changed there.

**The function's name still says `ok`.** It now finds a `bank_attachment` too.
Flag: rename it `find_finished_by_hash()`. That touches three call sites, two
source guards and the new test file, and needs no decision beyond the name.
Offered.

| Mutation | Caught by |
|---|---|
| `bank_attachment` dropped from `HASH_DUPLICATE_STATUSES` | 6, including `test_the_refused_set_is_read_from_config` |
| the query put back to `status = 'ok'` | 5: the lookup test and the four routes |

---

## Part 2. The dead branch. Commit `be2e534`

**What `validation` can be at that point, from the syntax tree** (a script over
`worker/extraction_pipeline.py` and `worker/validation/rules.py`):

```
process_extraction_result: bindings of `validation`
  line 303: validate(extraction)
  line 418: type(validation)(status='needs_review', notes=...)   (after the branch)
  line 355: the expression being replaced
  is `validation` a parameter? False
ValidationResult decorators: ['dataclass']
ValidationResult methods: []
validate(): return statements
  line 177: ValidationResult(status=status, notes=notes)
```

So at the branch, `validation` is only ever `validate()`'s single return, a
dataclass with no `_replace`. **No test patches `validate()`**: I searched for a
patch of it and for `_replace` across all `.py` files, and the only `_replace`
hits were this line and two unrelated `os.replace` names in a test.

**Built directly**: `ValidationResult(status="possible_duplicate", notes=notes)`,
with `ValidationResult` imported beside `validate`. The old expression is struck
in a comment with the reason.

**Red first, and it shows the hazard is real.**
`test_the_note_survives_whatever_validate_returns` in
`tests/test_reference_veto_removed.py` patches `validate()` to return a
`NamedTuple`, which has `_replace`. That is the only way into the first arm.
Before the change: `AssertionError: 'reference numbers differ' not found in ''`.
**The note was dropped**, as the brief said it would be.

| Mutation | Caught by |
|---|---|
| the old two-arm expression put back | that test, alone |

**Flag, not fixed**: line 418 builds the needs-review result the same way,
`type(validation)(status=..., notes=...)`. It is not dead: it keeps the notes,
and works for both types. It is the same pattern, and it would be
`ValidationResult(...)` for consistency. Small; offered, not needed.

---

## Part 3. The practice's name out of the test world. Commit `9b1f639`

**Enumerated from the syntax tree, not grep**: every string constant in
`tests/*.py` holding `intellitax` in any casing, split into docstring and data.
Six docstrings, eight data constants. `tests/fixtures/` and `tests/conftest.py`
hold none.

| Data constant | What it is | Done |
|---|---|---|
| `test_step10d_pipeline.py:441, 442, 446` | a pretend firm named `Intellitax`, and its assertion | **`Test Firm`** |
| `test_resolution_service.py:1072, 1075` | the invented operator `clare@intellitax.co.uk` | **`operator@example.com`** (`example.com`, RFC 2606) |
| `test_default_firm_id.py:215` | `assertNotEqual(SENTINEL_FIRM_ID, "INTELLITAX")` | kept, see below |
| `test_default_firm_id.py:359` | an assertion message recording that a deleted function restated the literal `"INTELLITAX"` | kept |
| `test_test_firm_id.py:63` | the guard's own pattern | it is the guard |

The set was the two files the consultant session named. Parts 1 and 2 added no
more.

**The guard is extended, not duplicated.** The existing test in
`tests/test_test_firm_id.py` now matches `"intellitax" in value.lower()` in place
of `"INTELLITAX" in value`. That is one rule for every casing, and the domain
`intellitax.co.uk` contains the name, so the same rule refuses it. Docstrings are
skipped and comments are not on the tree, so prose stays.

**Red before green, rather than mutation alone.** I extended the guard first, and
it failed on exactly the five lines:

```
- ["test_resolution_service.py:1075 'clare@intellitax.co.uk'",
-  "test_resolution_service.py:1072 'clare@intellitax.co.uk'",
-  "test_step10d_pipeline.py:442 'Intellitax'",
-  "test_step10d_pipeline.py:441 'Intellitax'",
-  "test_step10d_pipeline.py:446 'Intellitax'"]
```

**The two mutations the brief asked for**, run after the change:

| Mutation | Caught by |
|---|---|
| firm name back on the record at `test_step10d_pipeline.py:441` | the guard, and `test_one_firm_is_the_answer` |
| actor back at `test_resolution_service.py:1072` | the guard, and `test_the_event_records_the_actor_and_source_the_caller_passed` |

The guard names the line in the form `file:line 'value'`, as the red output
above shows.

**Does `MAY_NAME_FIRM001` need an entry for the name? No.** The only test file
holding the name as data outside a docstring is `test_default_firm_id.py`, and it
is already on the list. Its two constants are about the real firm: the old
hardcoded id its sentinel must differ from, and the history of that literal. That
file's subject is the production default, which is Paul's firm. The reasoning is
written beside the list.

**Outside the brief, reported only**: production code names the practice in
comments and docstrings (`config.py`, `worker/database/repository.py`), in the
engine's title docstring `Intellitax Auto-Categorisation Engine` in
`worker/categorisation/engine.py`, and in a `print()` and docstring in
`docs/specs/categorisation_engine.py`. All refer to the real practice or its
history. None is test data. Nothing changed.

---

## My own mistakes

- **My first draft of the part 3 mutation was the wrong shape.** It put the name
  into an assertion expression, not back onto the firm record. I re-anchored it
  on the record at line 441 before running it, so it is the mutation the brief
  describes.
- **In part 1 I nearly left `tests/test_attached_document.py`'s sweep comment
  saying the lookup "does not find" an attached document**, which became untrue
  with the change. The suite still passed, because the sweep checks names, not
  comments. Corrected in the same commit.

## Confidence

- **High that each of the three changes does what is described.** Each rests on a
  red-first run quoted above, a mutation caught by the tests named, and the
  whole suite after the commit.
- **High that the name set was complete for `tests\*.py` string constants**,
  because it was walked from the tree.
- **Not covered**: a name in a comment, which the guard cannot see by design.
