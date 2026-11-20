# Report: flag F2, a taught mapping gains a code change and a delete

Written 2026-11-14 at 14:14 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-14_mapping_edit_and_delete.md`. This report is
uncommitted. Step 10bu is not marked built.

**One commit: `d2175504f4a36c9535745068313df85658fe2664`**, "feat(categorisation):
a taught mapping's code can be changed or the row deleted", parent `18fc7b8`,
nine files, not pushed. The full suite after the commit, which is the run that
counts because the commit added two files: **1811 passed, 2 skipped, 1418
subtests**. Before the commit: 1811 passed, 1417 subtests.

## 1. What I established before building

### 1.1 Every production writer and reader of `categorisations_client_vendors`

Two enumerations, both from the syntax tree, over the 64 production `.py` files,
excluding `tests\`, `.history\`, `archive\` and `.venv\`.

**String constants naming the table**, docstrings excluded. Every SQL statement
on it is in `worker\database\repository.py`:

```
repository.py:445  SELECT ... (list_gl_code_options_from_vendors)
repository.py:680  SELECT ... (get_client_vendor)
repository.py:697  SELECT ... (get_most_seen_client_vendor)
repository.py:711  SELECT mapping_id ... (upsert_client_vendor)
repository.py:718  UPDATE ...           (upsert_client_vendor)
repository.py:726  INSERT INTO ...      (upsert_client_vendor)
repository.py:741  SELECT ... (list_client_vendor_mappings)
repository.py:753  SELECT DISTINCT vendor_key ... (list_client_vendors)
```

The table's name also appears in `import_vendor_csv.py:104` (a usage string),
`migrate_2026_09_06_vendor_key_naming.py:26` (a one-off migration's table list)
and `schema_info.py:31` (its description list). None of the three is a read or
a write of rows in normal running.

**Callers of those six methods:**

```
upsert_client_vendor: 4      WRITER
   import_vendor_csv.py:70 in import_csv()
   seed_client_vendors.py:125 in seed_database()
   worker\resolution\service.py:1657 in resolve_receipt()
   worker\resolution\service.py:2465 in _apply_filed_note()
get_client_vendor: 1         worker\categorisation\engine.py:301 in categorise()    layer 1
get_most_seen_client_vendor: 1  engine.py:339 in categorise()                      layer 3
list_client_vendors: 1       engine.py:331 in categorise()                         layer 3 candidates
list_client_vendor_mappings: 1  worker\supplier_mappings.py:83 in payload_for()     the publish
list_gl_code_options_from_vendors: 1  worker\resolution\service.py:763 in get_resolution_view()
```

**So, before this commit: one writer function with four callers, and nothing
that changed a row's code or deleted a row.** `upsert_client_vendor()`'s
`UPDATE` rewrites the code too, but only by teaching the same name again, which
also adds one to `times_seen`. My F2 text was right.

### 1.2 What identifies a row to the screen

**I chose `mapping_id`, and added it to the published mappings file** as
`config.MAPPING_ID_FIELD`. Why I did not use the natural key `(client_id,
vendor_key, vendor_name)`:

- **`vendor_name` is nullable, and SQLite's `UNIQUE` lets NULLs repeat.** The
  natural key cannot name exactly one row in every case. The live table has no
  missing names today (read-only: 16 rows, 0 null or empty names, no duplicate
  keys), but the schema allows them.
- **`mapping_id` does not move.** The name and the key cannot be edited, so a
  row keeps its id until it is deleted. A fresh teach after a delete gets a new
  id, so a stale note cannot reach the new row.
- **The note also carries `client_id`**, and a row belonging to another client
  is refused. A note written on one client's screen cannot change another
  client's mapping, even with the right id.

`SUPPLIER_MAPPINGS_SCHEMA` stays 1, because the change only adds a key.

### 1.3 `times_seen` and `last_updated` on a correction

**What I built: `times_seen` unchanged, `last_updated` moves to the time of the
change.**

Who reads them, from 1.1:

- **Layer 1**, `get_client_vendor()`, orders `times_seen DESC, last_updated
  DESC`. That order decides which row's id and name are recorded when the key
  answers, but **never which code**: where the names disagree on the code, the
  key does not answer at all. So layer 1's code is the same under every option.
- **Layer 3**, `get_most_seen_client_vendor()`, returns the single top row on a
  fuzzily matched key, by the same order. **This is the one that changes.**
- **Layer 4 reads only the firm pool**, which a correction never touches, so it
  behaves the same under every option.

The three options, and what layer 3 does under each:

| Option | Layer 3 |
| --- | --- |
| Count the correction as a sighting (what teaching the name again does) | the corrected variant can overtake one genuinely seen more often |
| Leave both alone | unchanged, but the published file's `last_updated` then says the row last changed when it did not |
| **Leave `times_seen`, move `last_updated` (built)** | changes only where two variants on one key are tied on `times_seen`. Then the corrected one wins the tie |

**My recommendation is the built option**: a correction is not a sighting, and
a row that changed should say when it changed.

**But the tie case is live, not hypothetical, and Paul should see it.** Client
`Client_007` has three Shell names on the key `shell`:

| Name | Code | `times_seen` |
| --- | --- | --- |
| Shell U.K. Oil Products Limited on behalf of Shell UK Limited | 7302 | 3 |
| Shell Co-op Harborne | 7301 | 3 |
| Shell U.K. Oil Products Limited | 7302 | 2 |

The names disagree on the code, so layer 1 does not answer for an untaught Shell
name. Layer 3 does, and today it picks between the two rows at 3 by
`last_updated`. **Under the built option, correcting either of those two rows
makes it the one layer 3 answers with**, for every untaught Shell name for that
client, at medium or low confidence and held for review. If that is unwanted,
the "leave both alone" option is one line: drop `last_updated = ?` from
`change_client_mapping_code()`.

### 1.4 The firm pool when a client mapping's code is corrected

**What happens today: nothing.** The only firm-pool writer is
`upsert_firm_vendor()`, reached only through `_learn_firm_mapping_if_confirmed()`.
That runs only on a ticked correction of a receipt whose layer 5 suggestion the
operator confirmed. This commit does not touch the firm pool, and
`test_the_firm_pool_is_not_touched` pins that, so any change is deliberate.

**Why it matters on the live data, read-only today:**

- **All nine firm-pool rows mirror a `Client_007` client row**, with the same
  key, name and code.
- **Every firm row is keyed on trade `UNSPECIFIED`, and so is every client.** In
  practice the "firm" pool answers at layer 2 for every client of every firm.
- So if Paul corrects, say, `INSHUR UK LTD` from 7105 for `Client_007`, that
  client's layer 1 answers the new code, but **layer 2 keeps answering 7105 for
  every other client** whose receipt names INSHUR exactly. Layer 4 does the same
  for near matches.
- A delete does the same: the client row goes and the firm row stays, so
  `Client_007` itself then gets the firm pool's old code at layer 2.

**Recommendation, not built:** on a code change or a delete, where the firm pool
holds a row with the same key and name and the old code, **log it at WARNING
naming the firm row, and change nothing**. Then a disagreement is visible rather
than silent. Whether the firm row should follow is a separate decision for Paul.
Following the change automatically would be a firm-wide write driven by one
client's correction, which amendment 231's reasoning warns against. The firm
pool is not published, Paul's decision of 2026-11-13, so the operator cannot see
the disagreement from Desktop at all.

## 2. What I built

### 2.1 Repository, `worker\database\repository.py`

- `get_client_vendor_mapping(mapping_id)`: one row or None.
- `change_client_mapping_code(mapping_id, nominal_code, account_name,
  changed_at)`: sets the code, the name and `last_updated`, and nothing else.
- `delete_client_vendor_mapping(mapping_id)`: returns whether a row went.
- `list_client_vendor_mappings()` now selects `mapping_id`.

**A naming mistake of mine, caught by an existing guard.** I first called the
second method `change_client_vendor_code`. `tests\test_vendor_key_naming.py`
went red, because `vendor_code` is the name retired on 2026-09-06 for meaning
the wrong thing, and it must appear nowhere in `worker\` except listed
comments. Renamed to `change_client_mapping_code`.

### 2.2 The note route, `worker\mapping_notes.py`

Two words, `mapping_code_changed` and `mapping_deleted`, on `Resolutions\`:
same folder, writer, mover, `processed\` and `failed\` as the rule words.
`apply_resolution_note()` hands them over before the receipt parser. Both are in
`NOTE_APPLIED_OUTCOMES`, and `NOTE_ACTIONS` is unchanged. **The note shapes are
written out in the module docstring**, which the Desktop half is to be written
against. Pass the `mapping_id` as `writeResolutionNote()`'s `fileKey`, so a
change and a later delete of one row are applied in order.

**A new module rather than more code in `worker\supplier_mappings.py`**, so the
publisher's own docstring stays true: it teaches nothing and changes nothing.

### 2.3 Where I departed from the brief, and why

1. **The account name comes from the client's chart, not from the note.** The
   brief lists "an empty account name" as a refusal, which assumes the note
   carries the name. The Desktop teaching route does the opposite:
   `_resolve_category()` stores "the name ... from the chart rather than from
   the note, so the stored pair cannot disagree". An edit storing the note's
   name would let the code and name disagree, which teaching cannot do. So the
   note needs no `account_name`, one sent is ignored, and the empty-name refusal
   does not exist. `test_the_name_comes_from_the_chart_not_the_note` holds it.
2. **Two refusals the brief did not list, both from the teaching sites' own
   rule.** A code the client's chart does not hold is refused, because both
   teaching sites refuse to learn one: the chart check would strip it from every
   later receipt. A chart that cannot be read is refused, on the same rule.
3. **A note carrying `vendor_name` or `vendor_key` is refused rather than
   ignored.** Other notes ignore extra keys. These two would be an attempt to do
   what Paul's decision rules out, and a Desktop that thinks it can rename should
   find out on the first note.

### 2.4 Every refusal, each a subtest asserting the reason

Code change, 14 cases: schema not 1; no `resolved_at`; no `client_id`;
`client_id` not text; unregistered client; no `mapping_id`; row not there;
another client's row; no code; code not text; three-digit code; code not in the
chart; carries `vendor_name`; carries `vendor_key`. Plus
`TheUnreadableChartTest` for an unreadable chart.

Delete, 5 cases: no `resolved_at`; no `client_id`; unregistered client; no
`mapping_id`; another client's row. **A missing row on a delete is applied, not
refused**, as the brief asked.

**Every case asserts the reason as well as the outcome.** I added that after
the first green run, because of what section 3 shows. An outcome check alone
passed before anything was built.

### 2.5 Existing tests I changed

| File | Change | Why |
| --- | --- | --- |
| `tests\test_supplier_mappings.py` | `MAPPING_ID_FIELD` in the pinned vocabulary; the file content test expects `mapping_id` | the file gains the key |
| `tests\test_corrected_note.py`, `tests\test_post_time_client_copy.py` | the pinned `NOTE_APPLIED_OUTCOMES` gains the two words | both pin the tuple so a new word is considered; these are not receipt actions and write no client folder copy |

## 3. Tests: `tests\test_mapping_notes.py`, 17 tests

**Red first**, with `config.py`'s names in place: **13 failed, 4 passed**. The
four that passed:

- `test_the_words_and_the_key` pins constants I had just added.
- `test_the_firm_pool_is_not_touched` pins behaviour that was already true.
- **The two refusal tests passed vacuously**, because every mapping note was
  then refused as an unknown action word. That is why the reasons are now
  asserted, and why the refusals each needed a mutation (section 4).

`TheUnreadableChartTest` first asserted only that the message mentioned
"chart". That also matches the "not in the chart" refusal, so I narrowed it to
"could not be read". Without that, mutation N10 would have survived.

## 4. Mutations

16 mutations, each anchored to match exactly once, applied from a pristine
copy with the diff printed, then restored. Run against seven files:
`test_mapping_notes`, `test_supplier_mappings`, `test_receipt_rules`,
`test_corrected_note`, `test_post_time_client_copy`, `test_vendor_lookup_by_name`
and `test_firm_vendor_writer`. **Not the full suite.** Output:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\9ee8db8d-892f-421d-bd3f-6f3dcedba8af\scratchpad\mutations_map.txt`.

| Mutation | Caught by |
| --- | --- |
| N1 a correction counts as a sighting | `test_a_correction_is_not_a_sighting`, `test_the_code_and_the_charts_name_change_and_nothing_else` |
| N2 `last_updated` does not move | `test_a_correction_is_not_a_sighting` only |
| N3 the name comes from the note | `test_the_name_comes_from_the_chart_not_the_note` only |
| N4 deleting a missing row refused | `test_deleting_a_row_that_is_not_there_is_applied` only |
| N5 no ownership check | subtest "another client's row", in both refusal tests |
| N6 the name and key are editable | subtests "renames the supplier" and "changes the key" |
| N7 a missing row on a change is not checked | subtest "a row that does not exist" only |
| N8 any code shape accepted | subtest "three digit code" only |
| N9 chart membership not checked | subtest "code not in the chart" only |
| N10 an unreadable chart not refused | `test_a_code_change_is_refused_when_the_chart_cannot_be_read` only |
| N11 an unregistered client accepted | subtest "unregistered client", in both refusal tests |
| N12 mapping notes not dispatched | 12 tests and most refusal subtests |
| N13 `mapping_id` not published | `test_the_published_file_names_each_row_by_mapping_id`, `test_one_file_per_registered_client_with_every_field` |
| N14 a delete reaches every row | `test_the_row_goes_and_no_other` only |
| N15 the same code rewrites the row | `test_the_same_code_again_is_applied_and_changes_nothing` only |
| N16 `mapping_code_changed` not an applied outcome | 4, including both pre-existing tuple pins |

**All 16 caught.** File hashes before and after, first 16 hex characters,
identical:

```
03532463ef03c4ab worker/mapping_notes.py
ae56b62c309f166e worker/database/repository.py
fe1ce90fe15dafc2 worker/resolution/service.py
6a9386d41e5ec21d worker/supplier_mappings.py
```

**N7 is caught only because the reason is asserted**, and this is an inference
from reading the code rather than a run. With the check removed, `row` is None,
the next line raises `TypeError`, `apply_mapping_note()`'s `except Exception`
turns that into an `error` outcome, and an outcome-only assertion would pass. I
did not run N7 against the earlier, outcome-only version of the test.

**A fault in my harness, fixed.** Its first output printed fragments of subtest
labels (`row`, `digit`, `not`), as the last two reports' runs did. My first fix
matched nothing and printed "NOT CAUGHT" for four mutations whose own summaries
said `1 failed`. The second fix prints the raw `SUBFAILED(case=...)` lines, and
the table above is from those.

## 5. Flags

**H1. The live pipeline was restarted at 13:55:14 GMT, part-way through this
task.** `run.log` line 46395: "uncommitted changes detected at startup;
pipeline_version=18fc7b8 ... Changed files: 2 file(s)". It ran one poll, with no
error and no publish failure, and has not polled since. The lock names pid
26804, and no such process is running at 14:13, so it has been closed. **So
nothing live holds a half-edited mix, and the next start loads committed code.**
I cannot tell from here which two files were uncommitted at 13:55. **The Desktop
half must not write mapping notes to a pipeline older than `d217550`**: an older
one refuses them as unknown words and they land in `failed\`. **Recommendation:
start the pipeline on a clean tree once the consultant session's own edits are
committed.**

**H2. The firm pool disagreeing after a correction or delete**, section 1.4.
Recommendation there: a WARNING naming the firm row, and a decision for Paul on
whether the firm row should follow.

**H3. The Shell tie in layer 3**, section 1.3. Recommendation: keep the built
behaviour unless Paul objects. The alternative is a one-line change.

**H4. A failed receipt is re-extracted and re-published on every restart.** Not
part of this brief, seen in the log while checking H1. At 13:55:14 the pipeline
auto-retried receipt `0e8fdbdc-1acb-4800-a469-c11734552e15`, an HMRC account
screenshot, because its `pipeline_version` was older. The model refused it again
("I'm unable to help with this document"), and the receipt was published to
`Incoming\` again. The log says "24 items(s) landed before". **Each restart on a
new commit costs one OpenAI call and adds one more copy to `Incoming\`.**
Recommendation: do not auto-retry a receipt whose last failure was the model
declining the document, because a new pipeline version cannot change that
answer. Whether a `failed` receipt should be republished at all is a separate
question. Both are Paul's to decide, and neither is built.

**H5. Duplicated note helpers.** `worker\mapping_notes.py` and
`worker\receipt_rules.py` each have their own required-text reader and their own
four-digit pattern, and `worker\resolution\service.py` has a third pattern.
**Recommendation: one shared module for note-field readers**, so the three
cannot drift. Small, and not done here because it touches the receipt parser.

**Still open from the earlier reports**: F4 (`UNSPECIFIED` literals), F5 (the
empty old rules table), F6 to F12, and G1 now H1.

## 6. My own mistakes

- I named a method with the retired word `vendor_code`. An existing guard caught
  it (2.1).
- My refusal tests first checked only the outcome, so they passed before
  anything was built. Fixed by asserting each reason (3).
- My unreadable-chart test first asserted a fragment the wrong refusal also
  satisfies. Narrowed (3).
- My harness misreported four caught mutations as "NOT CAUGHT" on its first fix,
  and only the `1 failed` summaries beside them showed the error (4).

## 7. Confidence

- **High that the committed code changes a code, deletes a row and refuses
  every case listed, each for its stated reason.** It rests on 17 tests run red
  first, 16 mutations each caught by the expected test, and the full suite green
  after the commit. This confidence is about the Python on this machine.
- **High on the facts in section 1**, which were enumerated from the syntax
  tree or read from the live database in read-only mode today.
- **Medium that the note shape suits the Desktop half**, which is not written.
  The docstring is the contract, and it is my design.
