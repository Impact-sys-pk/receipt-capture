# Report: the two duplicate defences, a private name, the test firm id, and the firm pool's audit rows

Written 2026-11-14 at 21:03 GMT by Claude Code, working
`PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md`. The clock on this
machine reads `GMTST`, which is Windows' "GMT Standard Time", so Europe/London
needs no conversion in November.

**Nothing in `2026-07-25_BUILD_STATUS.md` or `2026-11-14_LIST_outstanding_items.md`
was touched.** Nothing was pushed. This report is uncommitted.

## Commits

| Part | Item | Commit | Suite after the commit |
|---|---|---|---|
| 1 | F13, `unique_path()` public | `6080a8c` | 1878 passed, 2 skipped |
| 2 | Item 34, the file-hash block | `731b56a` | 1888 passed, 2 skipped, run again after the commit because it added a file |
| 3 | Item 35, the reference-number veto | `659b699` | 1895 passed, 2 skipped, run again after the commit |
| 4 | F6, the test firm id | `da6effd` | 1898 passed, 2 skipped, run again after the commit |
| 5 | K1, the firm pool's audit rows | `c96b795` | 1904 passed, 2 skipped, 1541 subtests, on the final tree |

All five commits name their files by path. The other session's staged rename of
`2026-11-14_HANDOVER_consultant_session.md` was left staged and is in none of them.

## The first thing to read: one regression, and it needs your decision

**A resend of a document already attached to a bank line is no longer refused.**
Before item 34, the hash block asked `filed_path`, and an attached document
(`bank_attachment`) gets one at Post. So after Post its bytes arriving again were
refused. Paul's rule is "refused where the existing receipt's status is `ok`,
allowed in every other case", and the brief said not to widen it, so I built it
as written and `bank_attachment` is now allowed.

**What it costs**: the resend is extracted (one OpenAI call), validated and, if
it reads `ok`, published as a new receipt beside a document already in the books
as an attachment. The semantic check (item 35) may then flag it, but a
`bank_attachment` row has no extraction, so `find_by_transaction_loose()`'s join
cannot find it, and **nothing would flag it**.

**Recommended fix, one line**: `r.status IN ('ok', 'bank_attachment')` in
`Repository.find_ok_by_hash()`, reading `config.BANK_ATTACHMENT_STATUS`. It is
small, but it widens a rule Paul worded himself, so it is his call. I will make
it on a yes. The case is recorded in the selector sweep in
`tests/test_attached_document.py`, which demanded it be considered.

Confidence: high that the behaviour changed, because the old guard and the new
query are both read off the code and the sweep test says so. Medium that it
matters in practice, because it needs a byte-identical resend of an attached
document, and I have not counted how often that happens.

---

## Part 1. F13, `_unique_path()` made public. Commit `6080a8c`

**The set, from the syntax tree** (`.history`, `archive`, `.venv` excluded),
before the change. Five references, so four code places plus the definition:

```
worker/client_copy.py | 104 | import | _unique_path | worker.filing
worker/client_copy.py | 531 | call   | _unique_path | write_client_copy
worker/filing.py      |  40 | def    | _unique_path
worker/filing.py      | 139 | call   | _unique_path | file_statement
worker/filing.py      | 157 | call   | _unique_path | file_review
```

Renamed to `unique_path()` at all four, with a docstring in F10's shape. Prose
mentions in comments and docstrings followed, in `app.py`, `capture_report.py`
and six test files, so no live comment names a function that no longer exists.

**No behaviour change, proved rather than asserted.** For each of the nine
changed `.py` files, HEAD's source with the name replaced was compared with the
working tree as `ast.dump`, docstrings stripped. All nine came back `SAME`. No
log message or path changed.

**Test**: `TheCollisionHelperIsPublicTest` in `tests/test_client_copy_collision.py`.
**Red first**: both tests failed, one with `False is not true`, the other listing
`['worker/client_copy.py:104']`.

| Mutation | Caught by |
|---|---|
| `_unique_path = unique_path` alias put back in `worker/filing.py` | `test_unique_path_is_public_and_the_private_name_is_gone`, alone |

---

## Part 2. Item 34, the file-hash block. Commit `731b56a`

### The incident, read off the live database read-only

`C:\Intellibills\db\receipts.db`, opened `mode=ro`. Client `Client_007`, one file
hash `6d2eae1f…`, all three from `source` `desktop`, all `filed_path` NULL:

| Receipt | Created (UTC) | Reference read | Status now | What happened |
|---|---|---|---|---|
| `87c1ecec` | 2026-11-13 12:29 | `000013` | `discarded` 2026-11-14 12:01 | the original |
| `cf74484c` | 2026-11-14 12:34:09 | `16871102102` | `discarded` 13:24 | its only hash match was discarded, so allowing it was right under Paul's rule |
| `12495a90` | 2026-11-14 12:34:13 | `000013` | `ok` | **the one that got through**: `cf74484c` was `ok` and published 22 ms earlier |

All three readings: `Shell Co-op Harborne`, `2026-07-08`, `51.11`, `06:23`.

**This changed the design.** `find_by_hash()` is `LIMIT 1` with no `ORDER BY`.
For `12495a90` it would hand back the discarded `87c1ecec`, so a status test on
the row it returned would have let the arrival through under the new rule as
well. **The status test therefore sits inside the query**: the lesson
`find_by_transaction_loose()`'s docstring already records for the semantic
check. `test_a_discarded_row_ahead_of_the_ok_one_does_not_hide_it` asserts both
halves: the old lookup returns the discarded row, and the new one returns the
`ok` one.

### What was built

`Repository.find_ok_by_hash(file_hash, client_id)`: this client's receipt with
these bytes and `status = 'ok'`, from the same two sources `find_by_hash()` uses
(`receipts.file_hash`, and `processed_attachments` joined for the client).
`client_id` is required. It replaced `find_by_hash()` plus
`is_recorded_and_filed()` at all three call sites.

**The call sites, enumerated from the syntax tree, three, all in
`process_once()`:** `app.py` 1689 (embedded image), 2012 (capture inbox), 2236
(email attachment). Amendment 571 gave 1659, 1981 and 2197; the code has moved
since.

### The log line

The capture route had two lines and both named things the code did not test:

| Before | After |
|---|---|
| `capture duplicate by hash of filed receipt, moving inbox pair to Processed: {name}` | `capture duplicate by hash of ok receipt {id}, moving inbox pair to Processed: {name}` |
| `capture duplicate by hash of failed receipt, allowing reprocessing {name}` | `capture hash matches {id} but no ok receipt, allowing reprocessing {name}` |

The second line still uses `find_by_hash()`, now only to name the earlier receipt.
That is its one production caller.

### Does a refusal leave a record on all three routes? No

| Route | On refusal |
|---|---|
| Email attachment | `_log_receipt(... "duplicate_skipped", duplicate_of=, duplicate_reason="file_hash_match")`, plus `mark_processed()` and a WARNING |
| Embedded image | `mark_processed()` naming the existing receipt, and an INFO line. **No event-log row** |
| Capture inbox | the inbox pair moves to `Processed\` and an INFO line. **No row anywhere** |

Flagged, not built, as asked. The obvious fix is the attachment route's
`_log_receipt()` call copied to the other two. It is small, but it adds events to
`receipt_events_*.ndjson` that Desktop or the consultant session may read, so I
have left it for a decision.

### Tests

New file `tests/test_hash_duplicate_ok_only.py`:

- the lookup against all eight statuses, `ok` found and the other seven not;
- the discarded-row-first trap;
- another client's receipt not found;
- the `processed_attachments` source;
- `client_id` required;
- the incident on all four arrival routes (email, embedded, phone, Add Receipts);
- every non-`ok` status allowed on every route, 28 subtests;
- the two log lines.

**Red first**: 20 failed. The four route subtests failed with `the {route} route
let the duplicate in`. The log test failed on the old text exactly:
`'INFO:app:capture duplicate by hash of failed receipt, allowing reprocessing shell.jpg'`.

**Item 34 is shown catching the incident on its own.** The route test asserts
that no receipt row is written. Item 35 can only flag a second receipt
`possible_duplicate`, which still writes the row, so only the hash block can
satisfy that assertion. It passed at `731b56a`, while the reference-number veto
was still in place.

**Existing tests changed, because they encoded the old rule.** Each seeded its
"earlier receipt" as `pending` with a `filed_path`, a pair production never
writes. Each now sets status `ok`, which is what it meant by a duplicate:

- `tests/test_capture_inbox_cleanup.py`
- `tests/test_embedded_email_routing.py`
- `tests/test_one_ranking_both_paths.py`
- `tests/test_step10f_duplicates.py`: two seeds, via a new `status` argument on `seed_receipt()`

**Two source guards were repointed rather than duplicated.**
`test_all_three_hash_call_sites_read_the_same_way` now requires each
`find_ok_by_hash()` call to be followed by the `if existing:` that refuses.
`test_the_guard_is_asked_at_the_one_call_site_and_it_is_the_new_one` now asserts
`is_recorded_and_filed()` has no production caller and `find_ok_by_hash()` has
three. **I first wrote a third guard for the same set in the new file and
deleted it**, because two guards over one set drift.

`tests/test_attached_document.py`'s selector sweep gained `find_ok_by_hash`, with
the bank-attachment consequence stated beside it. Its neighbouring docstring, which
said the three callers pair `find_by_hash()` with `is_recorded_and_filed()`, has
that sentence struck.

| Mutation | Caught by |
|---|---|
| `AND r.status = 'ok'` removed | 31 failures: the status matrix and its route subtests, and `test_an_unfiled_hash_match_is_reprocessed_rather_than_skipped` |
| attachment route's lookup replaced with `existing = None` | 10, including `test_the_identical_file_can_be_sent_again` and the 10f.22 route verdicts |
| allow line put back to "of failed receipt" | `test_an_allowance_names_no_status_it_did_not_test`, alone |
| `AND r.status <> 'discarded'` removed | **nothing, as expected** (see below) |

**The fourth mutation is why that clause is not in the commit.** I wrote it first
because Paul's decision names both conditions. `ok` already excludes
`discarded`, so no test can tell it apart, and this project does not keep a
clause no test can distinguish (the `_comparable_ref()` precedent). The
docstring says so.

---

## Part 3. Item 35, the reference-number veto. Commit `659b699`

**Removed.** `_signals_differ()` compares the receipt time only. A new
`_differing_refs()` returns both reference numbers, as read, where both are
present and differ through `_comparable_ref()`. Paul's ruling of 2026-09-10 (case
and surrounding whitespace only) now decides what the note calls different,
rather than the status.

**The note.** A flagged row already carried
`matches {id}... (supplier, date, amount)`. Where the reference numbers differ it
gains a second note:
`reference numbers differ: 000013 on this reading, 16871102102 on {id}...`. Equal
or missing reference numbers add nothing.

**What reaches Desktop.** The notes list is published under the existing
`validation_notes` key, so a flagged row shows a second string in a field that
was already there. **I added no new field, and nothing that asks the screen to
lift a row**: no priority, alert or ordering key. The published item's key set
is unchanged.

**Tests**: new file `tests/test_reference_veto_removed.py`. It uses different
bytes for the two scans, so item 34 cannot answer and the semantic check is the
only defence under test. **Red first**: 3 failed. The incident gave
`'ok' != 'possible_duplicate'`, the note was `None`, and the four-minute time gap
was vetoed before the time was reached. The other four tests already passed,
which is correct: they pin behaviour that does not change.

**Existing tests changed**: `ReferenceNumberCaseTest` in
`tests/test_step10f_duplicates.py`. Three tests asserted the veto (a different
session, internal spacing, a hyphen) and now assert `possible_duplicate` plus the
note. One was renamed to
`test_a_genuinely_different_reference_number_is_flagged_and_named`. The helper
table now drives `_differing_refs()` and asserts `_signals_differ()` is `False`
on every row. The class docstring's "the veto itself stays" is struck, with the
reason.

| Mutation | Caught by |
|---|---|
| the veto put back, four lines | 9: the incident, the note, the time gap, the three rewritten tests and three helper rows |
| note never written | 4 |
| `_differing_refs()` compares raw values, not `_comparable_ref()` | 4: the case test and three helper rows |

**Not checked**: the brief's statement that "the receipt prints ten digits where
the stored value holds eleven". I have not seen the image. Unchecked.

---

## Part 4. F6, the test firm id. Commit `da6effd`

**Counted fresh from the committed tree**: 144 lines in test files named
`INTELLITAX` or `FIRM001`. The earlier report's 77 and 21 files are stale, as the
brief expected: parts 1 to 3 added some.

- **`live_paths.TEST_FIRM_ID = "TESTFIRM001"`** is the firm record's id and the
  fixture client's. Both fixture files read the constant.
- **122 lines changed across 52 files** (73 `INTELLITAX`, 49 `FIRM001`), measured
  from the diff.
- **19 lines kept**: 18 in `tests/test_default_firm_id.py`, which is about the
  production default, and one docstring in
  `tests/test_unknown_sender_above_loop.py` that describes the `DEFAULT_FIRM_ID`
  fallback. Plus `test_client_top_folder.py`'s guard that the literal `FIRM001` is
  absent from config's folder picker, which I restored after the sweep caught it.
- **Two hand registrations deleted**, in `tests/test_receipt_rules.py` and
  `tests/test_rule_mapping_events.py`. Each registered `INTELLITAX` only because
  the fixture's client named an unregistered firm. Each now asserts the firm is
  registered.

**Of each kind, as asked**:

- **Unregistered on purpose among the 144: none.** Every `INTELLITAX` was
  unregistered by accident. The evidence is that the suite stayed green once it
  became registered.
- **Unregistered on purpose elsewhere**: the tests that need a missing or second
  firm use other ids, and none was touched. These are `NOFIRM` in
  `test_receipt_rules.py`, `FIRM_SENTINEL_93_DO_NOT_USE` in
  `test_default_firm_id.py`, and `FIRM002` or `FIRM042` in
  `test_alert_email_wording.py`, `test_client_top_folder.py`,
  `test_publish_destination.py` and `test_step10d_pipeline.py`.

**Guard**: new file `tests/test_test_firm_id.py`. The pretend id is not
`DEFAULT_FIRM_ID`, the fixture client names the registered firm, and no test file
outside the two allowed names either id in a string constant (docstrings
excluded, read off the syntax tree). **Written after the sweep, not before**, so
it is proved by mutation:

| Mutation | Caught by |
|---|---|
| fixture client back to `"INTELLITAX"` | 10 |
| `TEST_FIRM_ID = "FIRM001"` | 12 |
| one seed back to `FIRM001` (`test_capture_report.py`) | the guard alone |

**Production code was not touched.** Its only firm-id literal is
`config.DEFAULT_FIRM_ID`.

---

## Part 5. K1, the firm pool's audit rows. Commit `c96b795`

**Callers of `upsert_firm_vendor()`, from the syntax tree, after parts 1 to 4:**
one production caller, `_learn_firm_mapping_if_confirmed()` in
`worker/resolution/service.py`, and nine test calls in seven files (`test_category_hold.py` 3, and one each in
`test_firm_pool_disagreement.py`, `test_layer_two_row.py`, `test_mapping_notes.py`,
`test_resolution_view.py`, `test_rule_mapping_events.py` and
`test_vendor_lookup_by_name.py`).

**What goes in each column, and why**:

| Column | Value | Why |
|---|---|---|
| `subject` | `mapping` | a pool row is a mapping of the same shape as a client's |
| `subject_id` | the pool row's `mapping_id` | |
| `act` | `saved` on insert, **`changed` on any update, with both sides** | a re-confirmation that moves the code is the same loss as a re-teach; one that keeps the code still moves `times_seen` |
| `outcome` | `applied` | |
| `scope` | **`sector`** | the pool is keyed on the trade and shared by every firm, so a row answers for every client of one trade, which is what the rule scopes call `sector` |
| `scope_id` | `business_type` | |
| `before` / `after` | the whole pool row, `firm_id` included | `firm_id` is provenance written on insert only, so it is not the scope |
| `source` | `classifier_confirmed` from the one production caller | the source guard now covers `upsert_firm_vendor()` as well as `upsert_client_vendor()` |

**What `WHERE scope = 'sector'` returns**: pool writes and sector rule writes,
told apart by `subject` (`mapping` against `rule`). `WHERE subject = 'mapping'
AND scope = 'sector'` returns the pool alone, which
`test_the_sector_query_returns_the_pool_and_no_client_mapping` asserts.

**What must not change**:

- The trigger is unchanged and nothing the operator sees moves.
- `categorisations_firm_vendors` keeps its columns, asserted.
- The append-only guard (`test_append_only_and_one_writer`) still passes with
  the new writer in place.
- The audit call sits inside `_audit()` after the commit, and
  `test_a_failing_audit_row_does_not_fail_the_pool_write` holds it.

**No backfill.** The 9 rows the pool holds today (the figure is amendment 558's;
I did not re-count them) were written before the trail existed, and they get no
rows.

**Red first**: 6 failed. `TypeError: ... unexpected keyword argument 'source'`,
`no logs of level ERROR`, empty event lists, and the source guard listing
`worker/resolution/service.py:971`.

| Mutation | Caught by |
|---|---|
| `scope` recorded as `client` | 4 |
| an update recorded as `saved` | 2 |
| the caller's `source=` removed | the source guard alone |

---

## Flags. Not repaired

1. **Bank attachment**: see the top of this report. One-line fix offered.
2. **A refusal leaves no record on two of three routes**: see part 2. Fix
   offered, needs a decision.
3. **`is_recorded_and_filed()` has no production caller now.** Thirteen test
   calls in four files exercise it directly (`test_discard_client_copy.py` 7,
   `test_step10f_duplicates.py` 3, `test_attached_document.py` 2,
   `test_stage4_client_copy.py` 1, from the syntax tree), and several docstrings describe
   amendment 303 through it. **Recommendation: delete it and the tests that only
   test it**, as `increment_firm_vendor_count()` was deleted at amendment 344.
   Not small enough to do unasked.
4. **A dead branch in `process_extraction_result()`.**
   `validation._replace(...) if hasattr(validation, '_replace') else ...` can
   never take its first arm, because `ValidationResult` in
   `worker/validation/rules.py` is a dataclass and has no `_replace`. Fix: build
   the `ValidationResult` directly. One line, checked by the existing suite.
   Small and obviously right, and I will do it on a yes.
5. **Paul's real firm name is in the test world.** `tests/test_step10d_pipeline.py`
   gives its pretend firm the name `"Intellitax"`. The brief was about ids, so it
   is untouched. Fix: `"Test Firm"`, the name `live_paths.py` already uses. Small,
   and I will do it on a yes.

## My own mistakes, including the ones I caught

- **The first Part 2 commit failed**: the new test file was untracked. Nothing
  was committed. I waited for the running mutations to finish before committing,
  so no mutated file could be captured.
- **My Part 2 log test filtered on "by hash"**, and the new allow line says
  "hash matches". That was a fault in the test, fixed before the suite ran.
- **I wrote a third guard over the call-site set**, then deleted it.
- **I wrote a redundant `status <> 'discarded'` clause**, which a mutation
  exposed. Removed before the commit.
- **One Part 3 test edit left a docstring closed early**, so the added paragraph
  sat outside it. I caught it on reading back, before any run.
- **The Part 4 sweep used `\bFIRM001\b`.** `_` is a word character, so it missed
  `receipt_events_FIRM001.ndjson` in `tests/test_london_surfaces.py`. The suite
  found it. The same sweep also changed `test_client_top_folder.py`'s
  production-default guard, which I restored by hand.
- **I chained two commands with `;`** (`rm ... ; git add ...`), against
  `CLAUDE.md`'s one-command rule. The `rm` named harness backups that were
  already gone, so it did nothing.
- **Part 4's guard was written after the change**, proved by mutation in its
  place, as the brief allows.

## Confidence

- **Parts 1, 3, 4 and 5: high that the code does what is described.** That rests
  on red-first runs, mutations each changing one place and each caught where
  expected, and the whole suite after each commit.
- **Part 2: high that the 2026-11-14 receipt is now refused on every route.** That
  rests on a test built from the live rows' shape and driven through the real
  `process_once()`.
- **Medium on the bank-attachment consequence**, because how often it happens is
  not measured.
- **Unchecked**: the ten-or-eleven digit statement in part 3, and the pool's
  row count of 9, which I did not re-count.
