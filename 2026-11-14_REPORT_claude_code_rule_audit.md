# Report: rule and mapping audit trail (F8), stale notes (F7), fixture firm (F6)

Written 2026-11-14 at 19:19 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-14_rule_audit_and_two_flags.md`. This report is
uncommitted. Nothing is marked built in `2026-07-25_BUILD_STATUS.md`. Nothing
is pushed.

| Part | Flag | Commit | Full suite after the commit |
| --- | --- | --- | --- |
| 1 | F8, audit trail | `5b1db36ba6931f18d1a440d0b43b77b36fc7b69b`, 18:57:37 GMT | 1863 passed, 2 skipped |
| 2 | F7, stale notes | `6df714254141d4d3e07f881e9cfe78a6a93e2c86` | 1876 passed, 2 skipped |
| 3 | F6, count only | **no commit** | (no change) |

## When the pipeline was running

- **When I started, at 18:49 GMT, it was running**: pid 56400, started
  18:35:36 on `fd2405c`, with 14 uncommitted files at start-up (the consultant
  session's documents and my then-uncommitted Part 5 of the previous brief).
  I told you then not to restart it until Part 1 was committed.
- **It was not restarted during this work.** Its start line is still 18:35:36,
  and it last logged at 19:15:44. Since a running process does not reload
  `schema.py`, nothing of Part 1 reached the live database before the commit.
- **It is still running now, on code that has neither change.** So rule and
  mapping notes it applies today leave no trail row and are not checked for
  staleness. **Recommendation: restart it now.** Both parts are committed, and
  the restart also makes the recorded version current. On start, `init_db()`
  creates `rule_mapping_events`, empty.

---

## Part 1. F8, an audit trail for rule and mapping writes

### The table: `rule_mapping_events`, append-only

| Column | Holds |
| --- | --- |
| `event_id` | key |
| `subject` | `rule` or `mapping` |
| `subject_id` | the `rule_id` or `mapping_id`; null only on a refused note that named none |
| `act` | `saved` (a new row), `changed`, `deleted`; on a refusal, the act asked for |
| `outcome` | `applied`, `no_change` or `refused` |
| `reason` | why, on a refusal |
| `scope`, `scope_id` | a rule's own scope and id; `client` and the client id for a mapping |
| `before_json`, `after_json` | the row either side of the write, null where there was none |
| `source` | where the write came from, see below |
| `requested_at` | the note's `resolved_at`; null for a write from no note |
| `recorded_at` | when the row was written |

The vocabulary is in `config.py` as `AUDIT_SUBJECT_*`, `AUDIT_ACT_*`,
`AUDIT_OUTCOME_*` and `AUDIT_SOURCE_DESKTOP_NOTE`.

### The six questions, each answered by a test in `tests\test_rule_mapping_events.py`

1. **Which rule or mapping, and which kind**: `subject` and `subject_id`.
2. **What act**: `act`. A rule saved, changed and deleted reads `saved`,
   `changed`, `deleted`; so does a mapping taught, corrected and deleted.
3. **When asked and when applied**: `requested_at` and `recorded_at`. A write
   that came from no note, such as `import_vendor_csv.py`, has no asked time.
4. **Before and after**: the row either side, as JSON. A changed rule's row
   holds both the old and the new code, which is the gap this closes. **Teaching
   the same name again is recorded as `changed`, with both sides**, because
   `upsert_client_vendor()`'s update can overwrite a code, which is the same
   loss.
5. **Applied or refused, and why**: a refused rule note and a refused mapping
   note each leave a row with the reason. A delete of nothing and a code change
   to the same code leave `no_change`.
6. **Which client or firm**: `scope` and `scope_id`. "Everything that touched
   `Client_007`" is `WHERE scope = 'client' AND scope_id = 'Client_007'`. **A
   firm rule is recorded under its firm, not under each client of that firm.**
   So to see every rule that applies to one client you also have to query its
   firm.

### Every writer is covered, so the trail has no hole of the kind the brief asked about

**Enumerated from the syntax tree before building.** All SQL writes to both
tables are in `worker\database\repository.py`. Their callers:

| Writer | Callers | Through a note? |
| --- | --- | --- |
| `save_rule()`, `delete_rule()` | `worker\receipt_rules.py` | yes |
| `change_client_mapping_code()`, `delete_client_vendor_mapping()` | `worker\mapping_notes.py` | yes |
| `upsert_client_vendor()` | `resolve_receipt()` and `_apply_filed_note()` in `worker\resolution\service.py` (the Remember tick), `import_vendor_csv.py`, `seed_client_vendors.py` | **two of four are not** |

**So a trail written only from the notes would have missed every taught
mapping**, including a re-teach that overwrites a code. **The trail is
therefore written inside the five repository write functions themselves**, so
every caller is covered. Refusals are written by the two note modules, because
a refused note never reaches the repository.

**Every production caller of `upsert_client_vendor()` now states its source**:
`remember:<tool>` from `resolve_receipt()`, `remember:desktop` from a Desktop
note, `import_vendor_csv` and `seed_client_vendors`. A guard on the syntax tree
fails if a fifth caller omits it. Tests may omit it, and then `source` is null.

**Not covered: the firm pool.** `upsert_firm_vendor()`, reached only through
`_learn_firm_mapping_if_confirmed()`, writes `categorisations_firm_vendors` and
leaves no row here. See flag K1.

### An audit failure cannot fail the change

The audit row is written **after the change has committed**, in its own `try`.
If it raises, the change stands, the note is still applied, and the whole event
is logged at ERROR so it can be recovered from `run.log`. **What that gives
up**: the change is then in the database without its row. Writing both in one
transaction would avoid that, but a failing audit row would then undo the
change, which the brief forbids.

### Append-only, held on the syntax tree

No string in production may `UPDATE`, `DELETE FROM` or `REPLACE INTO` the
table, and `INSERT INTO` it appears only in `record_rule_mapping_event()`. Same
shape as `tests\test_layer_two_row.py`'s writer-set guard.

### Nothing existing changed shape

`resolution_events`, `categorisation_rules` and
`categorisations_client_vendors` keep their columns, asserted by
`test_nothing_existing_changes_shape`.

### `schema_info.py`

**The table's name came for free**, because part 3 of the previous brief, commit
`388d251`, made the script read names from `declared_columns()`. **Its
description did not**: that commit's guard makes the suite fail until one is
added, which is the point of it. I added one line to `DESCRIPTIONS`.

### Settled 1: no backfill from `Resolutions\processed\`

**Not backfilled**, as you suggested. There are 3 rule notes in `processed\`,
read-only, all applied before the trail existed:

| Note | Act | Applied, from `run.log` |
| --- | --- | --- |
| rule `146779d8` saved | Hertz (U.K.), `Client_007`, 7380 | 13:40 to 13:41 |
| rule `e734f05f` saved | the same rule a second time | around 13:41 |
| rule `e734f05f` deleted | | 13:46:33 |

A backfilled row would have to state when it was recorded, which is unknown,
and a `before_json` that nothing captured. **The consequence for Part 2**: the
deleted `e734f05f` has no delete in the trail, so the trail alone cannot stop a
re-delivered copy of its old save note from bringing it back. See flag K2.

### Tests and mutations

`tests\test_rule_mapping_events.py`, 15 tests. **Red first: 14 failed**; the
one that passed pins the existing tables' shape, already true.

| Mutation | Caught by |
| --- | --- |
| A1 an audit failure escapes | both `TheAuditCannotFailTheNoteTest` tests |
| A2 a rule's previous values not captured | `test_a_rule_saved_then_changed_then_deleted` |
| A3 a refused rule note leaves no row | `test_a_refused_rule_note_leaves_a_row_with_the_reason` |
| A4 a rule delete of nothing reads as applied | `test_a_delete_of_nothing_and_the_same_code_again_are_no_change` |
| A5 the note time not passed for a rule save | `test_both_times` |
| A6 a teach records no client | `test_scope_is_on_every_row` |
| A7 a production teach without a source | `test_every_production_teach_states_its_source` |
| A8 an `UPDATE` on the trail | `test_append_only_and_one_writer` |
| A9 a refused mapping note leaves no row | `test_a_refused_mapping_note_leaves_a_row` |

All nine caught, file hashes identical before and after.

---

## Part 2. F7, a re-delivered older note cannot undo a newer one

### The rule

A rule or mapping note whose `resolved_at` is **earlier** than the newest note
time already applied to the same rule or mapping is refused as stale.

- **"Already applied" comes from the trail**: outcomes `applied` and
  `no_change` with a note time. A refusal changed nothing, so it does not
  count.
- **An equal time is applied**, because that is the same note delivered twice,
  which is harmless.

The refusal goes to `failed\` and leaves a trail row whose reason begins
"stale:".

### Does Part 1 close the case after a delete? Yes, for deletes from now on

The delete is in the trail with its note time, so an older save of that rule is
refused. That case is built and tested. **It does not cover the one delete
applied before the trail existed**, rule `e734f05f`. See flag K2.

**I closed the reverse case as well**: an older delete re-delivered after a
newer save would remove a rule written after it. It is the same harm, so the
same rule refuses it.

### Rules also compare `updated_at`, as you recommended

`updated_at` holds the note time the rule was last saved with, so it is
comparable. It also protects rules saved before the trail existed, such as the
live Hertz rule `146779d8`, whose `updated_at` is `2026-11-14T13:40:16.341Z`.

### Mappings: the same guard, but against the trail only

**`last_updated` is the pipeline's apply time, not a note time.** Comparing a
note's `resolved_at` with it would refuse a second note made a minute after the
first and applied in the same poll, because the first would have stamped a
later apply time. `test_two_notes_applied_in_one_poll_are_not_compared_with_the_apply_time`
holds that, and mutation S5 shows it would go wrong.

**What that gives up**: a mapping changed before the trail existed has no note
time to compare against, so the first stale note about it would apply. All 16
live mappings are in that position until each is next written.

**A mapping cannot be brought back by an old note in any case.** A code change
needs the row to exist, and a fresh teach after a delete gets a new id.

### A new refusal: `resolved_at` must be a timestamp

A rule or mapping note whose `resolved_at` does not parse as ISO 8601 is now
refused with "'resolved_at' must be a timestamp". Before, any non-empty text
was accepted. Desktop writes `toISOString()`, so a real note always parses. **No
existing test used a non-timestamp there**: the suite stayed green.

### Tests and mutations

`tests\test_stale_notes.py`, 13 tests. **Red first: 7 failed.** The 4 that
passed are the controls against refusing too much: newer notes in order, the
same note twice, two notes in one poll, and a mapping that cannot come back
anyway.

| Mutation | Caught by |
| --- | --- |
| S1 nothing is ever stale | 6 tests |
| S2 an equal time is stale too | 3, including two existing mapping tests |
| S3 rules ignore the trail | `test_an_older_save_after_a_delete_does_not_bring_it_back` |
| S4 rules ignore `updated_at` | `test_a_rule_saved_before_the_trail_is_held_by_its_updated_at` |
| S5 mappings compare with `last_updated` | 3 |
| **S6 refusals count, `no_change` does not** | **survived the first run**; caught after I added two tests (below) |
| S7 any text passes as a time | `test_a_time_that_is_not_a_timestamp_is_refused` |

**On S6.** No test checked that a refused newer note does not block an older
valid one, or that a `no_change` delete still counts. I added two:
`test_a_refused_newer_note_does_not_block_an_older_valid_one`, and
`test_a_delete_that_arrived_first_still_stops_the_older_save`. The second is
the case where OneDrive delivers a delete before the save it undoes: the delete
finds nothing and records `no_change`, and the save that arrives afterwards
must still be refused. Both now catch S6. Hashes were identical before and
after.

---

## Part 3. F6, the fixture's firm. Counted, not changed

### 1. The two ids, enumerated

- **`FIRM001`: 21 files, 64 lines** under `tests\`.
- **`INTELLITAX`: 34 files, 80 lines.** Three of those lines are in
  `tests\test_rule_mapping_events.py`, which I wrote in Part 1 of this brief.
  My count in `2026-11-14_REPORT_claude_code_five_small_flags.md` was 33 files
  and 77 lines, before that file existed.
- **Two files name both**: `test_default_firm_id.py` and
  `test_stage4_client_copy.py`.

The full per-file lists, with line numbers, are in the command output of this
session. Most `FIRM001` uses build their own firm record or pass the id as a
literal, so they do not depend on the shared record.

### 2. Which uses would change meaning: measured, not judged

I copied the working files into the scratchpad, ran the full suite there
unchanged, then with each option applied to a fresh copy, and compared which
tests failed. **Nothing in the repository changed.**

| | Result | Tests failing that did not fail in the baseline |
| --- | --- | --- |
| Baseline copy | 7 failed, 1869 passed | (the 7 are guards that need git, which the copy lacks) |
| **A: re-key `tests\live_paths.py`'s firm record to `INTELLITAX`** | 7 failed | **0** |
| **B: `tests\resolution_fixtures.py` uses `FIRM001`** | 15 failed | **8** |

Option B's 8, in 4 files, each a file that hard-codes `INTELLITAX` as the
expected firm: `test_attached_document.py` 1, `test_receipt_rules.py` 2,
`test_statement_end_to_end.py` 1, `test_validation_reason_logged.py` 4.

### 3. Which is smaller

**By count, A**: one line, and no test changes meaning.

### 4. Recommendation: B, not A, despite the count, and no commit made

**The live system uses `FIRM001` everywhere**, read today, read-only:

- `Intellibills\firms.json` holds one firm, `FIRM001`;
- every client in `Intellibills\clients.json` carries `FIRM001`;
- 69 receipts carry `FIRM001` and 2 carry `UNATTRIBUTED`;
- `config.DEFAULT_FIRM_ID` is `FIRM001`.

Option A would key the test firm registry on an id production has never used,
and leave `DEFAULT_FIRM_ID` outside the test registry, a state production cannot
be in. It passes because nothing currently tests that mismatch, not because it
is right.

**Option B makes the fixture's client and receipts carry the firm that is
actually registered**, as production's do. **The cost is the 8 tests**, each
expecting `INTELLITAX`, in 5 lines across 4 files; each would expect `FIRM001`
instead. It is mechanical, but it changes test expectations, so I have not made
it under a brief that says count, do not change. **I offer it as its own small
brief.**

The scratch copies are still in the scratchpad, because removing them was not
permitted: `f6_base`, `f6_option_a` and `f6_option_b` under
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\9ee8db8d-892f-421d-bd3f-6f3dcedba8af\scratchpad\`.
The measuring script is `f6_measure.py` in the same folder, and its output is
`f6_result.txt`.

---

## Flags

**K1. Firm-pool writes leave no trail row.** `upsert_firm_vendor()` writes the
shared pool when the operator confirms the classifier, and that pool answers
for every client. Paul's "Both" was about rules and taught mappings, so I left
it. **Recommendation**: give `upsert_firm_vendor()` the same audit call. It is
the one writer, so this is a small change. Offered.

**K2. Rule `e734f05f`, deleted at 13:46 before the trail existed, could be
brought back** by a re-delivered copy of its save note, which is in
`processed\` and is the kind of file OneDrive can put back. Nothing in the
database remembers the delete. **Recommendation, the smallest fix**: one
hand-written trail row for that delete, with its `requested_at`
`2026-11-14T13:41:49.612Z` from the note, and `recorded_at` plainly the time it
is written. I have not done it: it is an `INSERT` into the live database, which
is yours to approve.

**K3. The running pipeline has neither change.** See the top of this report.
Restart it.

## My own mistakes

- **My first read of the `processed\` notes used a shell loop that split the
  OneDrive path on its spaces.** It printed nonsense, including a "19:00" file
  time that I briefly took as real and wrote in a status line ("moved to
  processed at 19:00"). The real times, read properly afterwards, are 13:40 to
  13:46.
- **The S6 gap** (Part 2) was a test I had not thought to write until the
  mutation survived.
- My earlier F6 count was taken before this brief added a test file naming
  `INTELLITAX`. It is not wrong, but it is now out of date (Part 3).

## Confidence

- **Part 1, high** that every write to a rule or a taught client mapping, from
  any of the five production writers, leaves a row with before and after, that
  every refused note leaves one, that a failing audit cannot fail the write,
  and that the table is append-only. It rests on the writer enumeration, 15
  tests run red first and nine mutations each caught. **This is about the
  code. The live pipeline is not running it yet.**
- **Part 2, high** that a strictly older note is refused for rules and
  mappings, including after a delete recorded in the trail, and that equal
  times, refusals and same-poll pairs do not block. It rests on 13 tests, seven
  mutations each caught in the end, and the full suite. **The one pre-trail
  delete (K2) is not covered.**
- **Part 3, high** on the counts and on the measured failures, which come from
  running the suite against each option rather than from reading lines.
  **Medium** that option B's 8 failures are all expectations rather than
  behaviour. I read the 4 files' `INTELLITAX` lines, not every assertion around
  them.
