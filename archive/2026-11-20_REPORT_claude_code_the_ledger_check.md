# Report: the pipeline checks the ledger

Written 2026-11-20 at 22:32 GMT by Claude Code, clock read in the session writing it. Git Bash
printed `GMTST`, which is GMT Standard Time, so the shell's local time is Europe/London.

Brief: `PROMPT_claude_code_2026-11-20_the_pipeline_checks_the_ledger.md`. Item 69 of
`2026-11-14_LIST_outstanding_items.md`, amendments 627 and 628 of `2026-07-25_CONSOLE_DESIGN.md`.

**Commit `c02456e`** on `feat/console-phase0`. Not pushed. Nothing in
`2026-07-25_BUILD_STATUS.md` was touched.

---

## 1. For the IntelliBooks half: the result file

**Where:** `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\ledger-check.json`,
beside `pipeline-status.json` in the same folder. Composed in `app._check_ledgers()` as
`config.INTELLIBILLS_ROOT / config.LEDGER_CHECK_FILENAME`.

**When it is written:** only while `ledger_check` is on. Replaced whole in one step (`.tmp` then
`os.replace`), so a reader never sees half a file. Written on the first run of each pipeline
start, and after that only on a run that checked a client or found a books file gone.

**Shape**, one object keyed by client id, the id taken from the books file name
(`Client_004-books.json` gives `Client_004`):

```json
{
  "clients": {
    "Client_004": {
      "client_id": "Client_004",
      "outcome": "passed",
      "reason": null,
      "checked_at": "2026-11-20T22:00:00.123456+00:00",
      "ledger_generated_at": "2026-11-20T22:00:00.120000+00:00",
      "books_saved_at": "2026-11-20T12:27:05.890Z",
      "ledger_file": "C:\\IntelliBooks\\ledger\\Client_004.beancount"
    }
  }
}
```

| Field | Meaning |
|---|---|
| `outcome` | Exactly one of `passed`, `refused`, `skipped`. |
| `reason` | `null` on a pass. Words on a refusal or a skip, written to be shown as they stand. |
| `checked_at` | When this check ran. UTC, Python's `isoformat()`, so `+00:00` and microseconds. |
| `ledger_generated_at` | When this check wrote the `.beancount` file. **`null` when it wrote none**, which is a refusal by the generator or a books file that would not read. Same format as above. |
| `books_saved_at` | The books' own `savedAt`, copied as it stands, so `Z` form with milliseconds. `null` if the books carry none. |
| `ledger_file` | The full path of the ledger. `null` only if the books file would not read at all. |

**What each outcome means.**

- `passed`: the generator accepted the books and Beancount's loader returned no errors.
- `refused`: one of three, and `reason` says which. The generator refused the books ("The books
  were refused, so no ledger was written. ..."); Beancount rejected the written file ("Beancount
  rejected the ledger. line N: ...", the first three errors and a count of the rest); or the books
  file would not read, given as the Python error.
- `skipped`: Beancount is not installed. The file is written and not checked.

**All times are UTC; convert at the point of display**, as `CLAUDE.md` says. `books_saved_at` is
the gap Paul asked for: it is what the books said when they were checked, to be compared against
the books' current `savedAt` on screen.

## 2. What was built

| File | Change |
|---|---|
| `config.py` | `LEDGER_CHECK_FIELD = "ledger_check"`, `_ledger_check()` following `_classifier_enabled()` line for line, `LEDGER_CHECK` read at import. `_ledger_dir()` and `LEDGER_DIR`, see section 4 flag 1. Three folder-name strings: `LEDGER_BOOKS_FOLDER_NAME`, `LEDGER_CHARTS_FOLDER_NAME`, `LEDGER_CHECK_FILENAME`. The `CHARTS_DIR` comment, which said nothing here may read `IntelliBooks\Charts\`, now says so except under F21, superseded wording struck rather than deleted. |
| `worker\ledger_check.py` | New. `State` and `run()`. Uses `generate_beancount.generate()`, `load_chart()` and `guarded_root()` unchanged. Imports Beancount inside the check, never at module level. |
| `app.py` | `_LEDGER_STATE`, `_check_ledgers()`, and one guarded call in `process_once()`'s `finally:` after `_write_pipeline_status()` and before `run complete`. |
| `.env.example` | A commented line for `INTELLIBILLS_LEDGER_DIR`. |
| `tests\test_ledger_check.py` | New. 28 tests. |

**Why folder-name strings and not Path constants.** `tests\test_path_layout.py` allows no Path
constant inside IntelliBooks' folder except `INTELLIBOOKS_ROOT`, and `config.py` already composes
`DELIVERY_FOLDER_NAME` at call time for this reason. A composed name inherits every fixture's
redirect of the root.

**Off.** `_check_ledgers()` returns on its first line when `config.LEDGER_CHECK` is false, before
composing any path. Nothing is read, nothing is written, no folder is made.

**On, per run.** Every `*-books.json` in `OneDrive...\IntelliBooks\Books\` is listed, which leaves
out the `.bak-...` and `.superseded-...` files beside them. A client is checked when this process
has not checked it yet or its `savedAt` has moved. The chart is read from
`OneDrive...\IntelliBooks\Charts\<chartSource>`. The generator's own guard is applied: a ledger
folder inside the folder two above the books file is refused. A failure in one client is that
client's `refused` result and never stops the others. A refusal is checked once per save, so a
refused client is not logged again every five minutes.

## 3. Evidence

**Red.** Before any production code, the new file failed at collection:

```
E   ImportError: cannot import name 'ledger_check' from 'worker' (c:\LastingImpact\receipt_capture\worker\__init__.py)
1 error in 0.63s
```

That is red for a reason too general to discriminate, so each behaviour was then proved by
mutation.

**Mutations**, each anchored on a string matching exactly once, its own diff printed, run against
`tests\test_ledger_check.py`, the pristine bytes restored and compared afterwards. Harness at
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\998cab4f-faf2-4293-939a-3bde6e4e13b9\scratchpad\mutate.py`.

| Mutation | Change | Caught by |
|---|---|---|
| M1 off reads nothing | delete `if not config.LEDGER_CHECK: return` in `app._check_ledgers()` | `OffReadsNothingTest::test_with_the_setting_off_nothing_under_intellibooks_is_opened` |
| M2 only a changed client | `continue` to `pass` on the unchanged branch | `test_an_unchanged_client_keeps_its_earlier_result`, `test_only_a_changed_client_is_checked_after_that` |
| M3 first run takes every client | seed the state from a result file on disk | `test_a_result_file_from_an_earlier_process_does_not_stand_in_for_a_check` |
| M4a a refusal is logged | `logger.warning` to `logger.debug` | `TheLogTest::test_a_refusal_is_logged` |
| M4b a pass is not logged | `if result["outcome"] == REFUSED:` to `if True:` | `TheLogTest::test_a_pass_is_not_logged`, and `test_a_missing_beancount_writes_the_file_and_skips_the_check`, which asserts no log line |
| M5 missing Beancount skips | `SKIPPED` to `REFUSED` on `ImportError` | `WithoutBeancountTest::test_a_missing_beancount_writes_the_file_and_skips_the_check` |

Every mutation was caught, and no test outside the behaviour's own class failed except M4b's
second, which asserts the same thing.

**The test that matters most** runs a whole `process_once()` with a books file on disk under the
fixture's `IntelliBooks\Books\`, and records through `sys.addaudithook` every `open`,
`os.listdir` and `os.scandir` under the fixture's whole `IntelliBooks\` folder, whoever makes it.
With the setting off it records none and no result file appears. **Its positive control** runs the
same with the setting on and asserts the hook saw the books file opened, so the off test cannot pass
by the hook seeing nothing. **Limit:** the audit events cover opening and listing; Python raises no
audit event for `os.stat`, so a bare `exists()` would not be seen. M1 shows the off path is the
early return, which composes no path at all.

**Suite**, `.\.venv\Scripts\python.exe -m pytest -q`:

| When | Result |
|---|---|
| Before any change | 2059 passed, 2 skipped, 1672 subtests |
| Before the commit, first attempt | 10 failed, 2087 passed, 2 skipped, 1683 subtests. See section 5 mistake 1. |
| Before the commit, fixed | 2087 passed, 2 skipped, 1693 subtests |
| After commit `c02456e` | 2087 passed, 2 skipped, 1694 subtests |

The extra subtest after the commit is a git-tracked sweep picking up the new production file.

**On the live books, read only.** `worker.ledger_check.run()` driven directly against
`OneDrive...\IntelliBooks\Books\` and `OneDrive...\IntelliBooks\Charts\`, writing the ledgers and
the result into the scratchpad folder
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\998cab4f-faf2-4293-939a-3bde6e4e13b9\scratchpad\live-dry-run\`.
Nothing was written in OneDrive or under `C:\IntelliBooks\`, and `config` was not imported.

```
checked: ['Client_001', 'Client_003', 'Client_004', 'Client_005', 'Client_006', 'Client_007']
second run checked: []
Client_001 passed 2026-11-20T14:18:35.865Z None
Client_003 passed 2026-11-20T14:19:07.821Z None
Client_004 passed 2026-11-20T12:27:05.890Z None
Client_005 passed 2026-11-20T14:21:32.032Z None
Client_006 passed 2026-11-20T14:51:40.213Z None
Client_007 passed 2026-11-20T13:33:47.836Z None
```

Six books files on disk, enumerated by the same glob the check uses; six checked; six passed.

## 4. Decisions for Paul, and flags

**1. Decision: how the ledger folder is configured. I chose, and it is yours to overrule.** The brief
names `C:\IntelliBooks\ledger\` and not how the pipeline learns it. A hard-coded path would be a
config Path constant under neither root, which `tests\test_conftest_redirect.py` exists to refuse,
because it is what keeps the suite off live folders. So it is an environment variable,
`INTELLIBILLS_LEDGER_DIR`, **read only when `ledger_check` is on**, then required and absolute with
no default. **Off, nothing new is needed in `.env`. On without it, the pipeline refuses to start**
with a message naming the variable. **So before turning F21 on, add this line to
`C:\LastingImpact\receipt_capture\.env`:** `INTELLIBILLS_LEDGER_DIR=C:\IntelliBooks\ledger`.
The alternative is to make it a firm setting beside F21; I recommend `.env`, because the folder is
a fact about this machine and not about the firm.

**2. The setting takes effect at the next pipeline start.** `firms.json` is read at import and not
re-read on a poll, unlike `clients.json`. That is how `classifier_enabled` already behaves. The
help text in piece 1 of the IntelliBooks half should say so.

**3. Every pipeline start checks every client**, not only the first start after the setting is
turned on. The setting is read at start, so turning it on can only be seen as a start; the check
keeps no memory between processes, which is what M3 tests. Six clients took well under a second
on the live books.

**4. Decision: a refused ledger leaves the previous file in place.** When the generator refuses the
books, no `.beancount` file is written, so any earlier one stays in `C:\IntelliBooks\ledger\`
looking current. The result says `refused` with `ledger_generated_at` null. `Ledger.bat` already
refuses to open Fava after a failed check, but a Fava already running would go on showing the old
file. My recommendation is to leave it: the Dashboard line is red, and deleting a file on a
refusal is a deletion the brief did not ask for. Say if you want it removed instead.

**5. Turning the setting off leaves the result file on disk, stale.** Off writes nothing, by the
boundary rule, so it cannot clear the file either. The Dashboard should show the line only when
`ledger_check` is true on the firm record, which the page already reads.

**6. `C:\IntelliBooks\` does not exist on this machine today**, checked by listing it: `ls` said no such file or directory. The check
makes the ledger folder on its first run with the setting on.

## 5. My mistakes, including the ones I caught

1. **I used the narrower test fixture.** `tests\test_ledger_check.py` first imported
   `TempEnvironment` from `tests\test_status_counts_from_db.py`. `tests\test_logs_isolation.py`
   requires a module driving `process_once()` to redirect ten named constants or use
   `tests\resolution_fixtures.py`, and went red on all ten in the first full run. Switched to the
   shared fixture; the mutations were re-run against it with the same results.
2. **My positive control polluted the off test.** It left `ledger-check.json` in the session's
   shared temp `Intellibills\` folder and the off test then read it as written with the setting off.
   The helper now clears the file before and after each run.
3. **Two faults in my first draft of `worker\ledger_check.py`, fixed before it first ran.** An
   unreadable books file got a fresh sentinel on every run, so it would have been refused and logged
   every five minutes; it is now keyed on the file's modification time. And the result file was keyed
   on the `client_id` inside the books while the state was keyed on the file name, which would
   disagree for a books file whose inside and name differ; both now use the file name.
4. **A test I had not written.** With "never seen, so check it", the first-run behaviour was
   indistinguishable from the changed-client one inside one process, so a mutation of it would have
   been caught by nothing. Found before running the mutations; the earlier-process test was added.
5. **I filtered my own mutation output and lost the test names.** A `grep -v` meant to drop the diff
   lines also dropped the indented test names. Run again printed whole, and the table above is from
   that run.

## 6. Not touched

`generate_beancount.py`, `2026-07-25_BUILD_STATUS.md`, any file under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`, and the consultant session's staged
rename of `2026-11-14_HANDOVER_consultant_session.md`, which was in the index before this work and
was left out of the commit by committing by path.

**Confidence: high that the check does what sections 1 to 3 describe**, because each behaviour has a
test that a mutation of it turns red, the suite was run after the commit, and the six live clients
were checked read-only. **Medium that section 1 is the shape the IntelliBooks half wants**, because
that half is not written yet and I have not seen the Dashboard code it will sit in.
