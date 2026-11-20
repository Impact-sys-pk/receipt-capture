# Report: five small flags, F4, F10, F9, I1 and I3

Written 2026-11-14 at 18:40 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-14_five_small_flags.md`. This report is
uncommitted. Nothing is marked built in `2026-07-25_BUILD_STATUS.md`. Nothing
is pushed. **None of the five turned out larger than described, so none was
stopped.**

| Part | Flag | Commit | Suite after the commit |
| --- | --- | --- | --- |
| 1 | F4, `"UNSPECIFIED"` literals | `82ec4d6eb562288621651f7b20aab7819f29b1c7` | 1838 passed, 2 skipped |
| 2 | F10, `_on_disk()` made public | `8deaa5f5156aeb9d1262520bde3e31f34bd74889` | 1840 passed, 2 skipped |
| 3 | F9, `schema_info.py` takes its tables from the schema | `388d2518223b1152adb4b0d7cba96218131b83e3` | 1847 passed, 2 skipped |
| 4 | I1, the `values` loop uses the shared reader | `fd2405c9b4a57ede60520024d3ef8ffb98cedf18` | 1848 passed, 2 skipped |
| 5 | I3, two docstrings | `409ee9355ff9d6222fec4998434d5cca71d8ce00` | 1848 passed, 2 skipped, 1480 subtests |

The commits sit in order on `feat/console-phase0`, each the parent of the next,
starting from `9111f5e`. Every run above is the full suite after that commit,
with no failures.

**The `check_auto_retry.py` failure from my last report has gone.** On the
first run of this task, `tests\test_london_surfaces.py` passed. The file is
still untracked at the root, so I take it that its owner changed it. I did not
touch it.

---

## 1. F4, seven literal `"UNSPECIFIED"` strings

**Enumerated from the syntax tree before the change: 8 string constants**, the
7 call sites in the brief's table plus the definition at `config.py:359`. The
brief's table was right, line for line.

Each was replaced by `config.UNSPECIFIED_TRADE`, or by the bare name inside
`config.py`. A script asserted each anchor matched exactly once. Inside
`config.py`, the replaced site sits in `load_clients()`, which runs after the
constant is defined, so the order is safe.

**Guard:** `tests\test_unspecified_trade.py`, from the syntax tree. The literal
may appear only as the value assigned to `UNSPECIFIED_TRADE`, and that
definition must exist once. **Red first**, listing exactly the seven sites:
`app.py:808`, `config.py:619`, `probe_extract.py:125`, `probe_layer5.py:102`,
`retroactive_categorise.py:129`, `worker/extraction_pipeline.py:391`,
`worker/resolution/service.py:709`.

| Mutation | Caught by |
| --- | --- |
| U1 a literal back in `app.py` | `test_the_literal_appears_only_as_the_definition` |
| U2 a literal back in `probe_layer5.py` | the same |
| U3 the constant's value changed | `test_the_value` only |

## 2. F10, `_on_disk()` made public

**Renamed to `on_disk()`, keeping its meaning.** Four places, as the brief
said, enumerated again: the definition and its use in `worker\supplier_mappings.py`,
and the import and its use in `worker\receipt_rules.py`. The docstring now
records the old name.

**Test**, in `tests\test_supplier_mappings.py`: `on_disk` exists, `_on_disk`
does not, and nothing in production imports `_on_disk`. **Red first** on
`worker/receipt_rules.py:47`.

| Mutation | Caught by |
| --- | --- |
| V1 the old name kept as an alias | `test_on_disk_is_public_and_the_private_name_is_gone` |
| V2 an import of `_on_disk` put back | the interpreter: `ImportError` at collection, because the name no longer exists |

V2 shows "NOT CAUGHT" in my runner's output. That label is wrong: the run
errored at collection, which my runner does not parse. The import guard only
matters if V1 also happened, and V1 is caught.

**A second private import exists, outside this brief.** I enumerated every
production import of a private name: `worker\client_copy.py:104` imports
`_unique_path` from `worker\filing.py`. See flag J1. Because of it, the guard
is specific to `_on_disk` rather than a ban on private imports, which would
fail today on that second case.

## 3. F9, `schema_info.py` takes its tables from the schema

**The names now come from `schema.declared_columns()`**, and only
`DESCRIPTIONS`, a dict keyed by table name, is kept by hand.

**The script's work moved into `main()`, behind `if __name__ == "__main__"`.**
That was needed to test it at all: importing the old script ran its body. The
red run showed exactly that: importing it exited with "no database at ...", on
the redirected test path, so the live database was not touched. **`import
config` stays at module scope**, as the brief asked. `python schema_info.py`
behaves as before for the operator, apart from the two changes below.

**The two silent cases, and what I chose:**

1. **A declared table with no description**: it is still listed, with
   `NO DESCRIPTION in schema_info.py: add one to DESCRIPTIONS` as its
   description, and named again at the end.
2. **A described table that is no longer declared**: it is not listed, because
   there is nothing to show, and it is named at the end.

**Either makes `main()` return 1**, so the script exits non-zero. I chose to
list and warn rather than refuse to run, because a diagnostic that shows
nothing when it is out of step is less use than one that shows everything and
says what is wrong. **The suite goes red first in any case:**
`test_every_declared_table_is_described_and_nothing_else` asserts the
description keys equal the declared tables.

**One visible change**: tables now print in alphabetical order, from the
schema, rather than in the old hand order.

**Red first**: the import itself failed, as above. Then 7 tests:

| Mutation | Caught by |
| --- | --- |
| W1 an undescribed table passes silently | 2 tests |
| W2 a stale description passes silently | 2 tests |
| W3 drift exits nought | `test_drift_either_way_is_printed_and_exits_one` only |
| W4 the names taken from the hand list again | 3 tests |
| W5 one description dropped | 3 tests, including the equality test |

I have not run `schema_info.py` against the live database. It opens it with an
ordinary connection, as it always has.

## 4. I1, the `values` loop uses the shared reader

The three branches in `parse_resolution_note()`'s `values` loop (null, text,
otherwise refuse) became one call:
`note_fields.optional_text(raw_values, name, "values.", error=ResolutionNoteError)`.

**No outcome changed.** Before the change I captured **88 outcomes** through
`parse_resolution_note()`: 2 actions (`filed`, `corrected`), the 4 text fields
(`supplier_name`, `invoice_date`, `receipt_ref_number`, `receipt_time`), and 11
inputs each: an int, a float, a bool, a list, a dict, null, empty, spaces,
padded text, plain text and a date. 56 refused, 32 accepted. **After the
change: the same 88, identical to the character, including each accepted
value.** The capture ran as a temporary test in `tests\`, so the roots were
redirected, and I deleted it afterwards.

**The guard's one allowed exception came out**, as the brief asked.
`ALLOWED_ELSEWHERE` is now empty, struck through with the reason. **Red first**:
the guard named `('worker/resolution/service.py', 'parse_resolution_note')`.

**A gap found by mutation, and closed in the same commit.**

| Mutation | Before the new test | After |
| --- | --- | --- |
| X1 the inline copy comes back | caught by the guard | caught by the guard |
| **X2 the `values.` prefix dropped** | **not caught by any test** | caught, 4 subtests |
| **X3 the wrong error class** | **not caught by any test** | caught, 4 subtests |

**No test anywhere checked how this loop refuses a non-text value.** I searched
every test file for the wording, and only my H5 tests use it, on the readers
alone. So the prefix or the exception class could have changed and the suite
would have stayed green. Only the temporary capture would have seen it. I added
`TheValuesLoopTest` to `tests\test_note_fields.py`. It pins the exact message
and the error class for all four fields, and that null, spaces and padded text
come out as before.

## 5. I3, two docstrings

`tests\test_note_requires_receipt_id.py` lines 130 and 148 now say
`note_fields.optional_text()`. Prose only. I enumerated every remaining mention
of `_note_text` in production and tests: three, all deliberate history notes
recording the rename (`tests\test_review_seam.py:176` and `:192`,
`worker\resolution\service.py:179`).

---

## F6, the enumeration the brief asked for before anyone takes it on

Counted on 2026-11-14:

| Firm id | Test files | Test lines | Production string constants |
| --- | --- | --- | --- |
| `INTELLITAX` | 33 | 77 | **0** (prose only: a comment in `config.py`, one in `worker\database\repository.py`, and `docs\specs\categorisation_engine.py`) |
| `FIRM001` | 21 | 64 | **1**, `DEFAULT_FIRM_ID` at `config.py:509` |

**So `INTELLITAX` is a test-only identifier, and `FIRM001` is the production
default, which `tests\live_paths.py`'s firm record also uses.**

**Recommendation**, not built: change the fixture's client and receipts to
`FIRM001` rather than rename the firm record to `INTELLITAX`, because
`FIRM001` is the value production actually uses. Some of the 77 lines
deliberately assert `INTELLITAX`, for example `tests\test_default_firm_id.py`'s
sentinel, which must be neither id, so they need reading one by one, not
replacing in bulk. **That is a session's worth of careful work, not a two-line
change**, which confirms the brief's judgement.

## Flags

**J1. A second private import across modules.** `worker\client_copy.py:104`
imports `_unique_path` from `worker\filing.py`. It is the same shape as F10.
**Recommendation**: make it `unique_path()` in `worker\filing.py`, the same
four-place change, with the same guard. Small; offered.

**J2. The new F10 guard is per name.** A general guard against importing a
private name across modules would catch J1 and any future case, but it fails
today until J1 is done. **Recommendation**: do J1, then widen the guard to every
production module.

## My own mistakes

- **I ran the I1 mutations first against a test set that did not include the
  new test, because the new test did not exist yet.** That is how X2 and X3
  came to show "not caught", and it is the useful part: it exposed the gap. I
  record it so the before and after columns are not read as two runs of one
  test set.
- My runner reports a collection error as "NOT CAUGHT" (V2). I read the
  traceback rather than the label, and say so above.

## Confidence

- **High that all five changes leave behaviour unchanged where the brief said
  they should**, and change `schema_info.py` only as described. That rests on
  red runs first for parts 1 to 4, 16 mutations each caught by the tests named
  (V2 by the interpreter), 88 outcomes identical before and after for I1, and
  the full suite green after every commit. This is about the code here; none of
  it alters what the pipeline does with a receipt.
- **High on the F6 counts**, enumerated today. **Medium** on how much of it is
  bulk replacement and how much needs judgement, because I counted the lines
  and did not read all 141 of them.
