# Report: the on-demand ledger check, for one client

Written 2026-11-21 at 09:44 GMT by Claude Code, clock read in the session writing it. Git Bash
printed `GMTST`, which is GMT Standard Time, so the shell's local time is Europe/London.

Brief: `PROMPT_claude_code_2026-11-21_the_on_demand_ledger_check.md`. Part of item 70 of
`2026-11-14_LIST_outstanding_items.md`, amendments 627, 628 and 631 of
`2026-07-25_CONSOLE_DESIGN.md`.

~~**Not committed and not pushed.** The brief does not say `AUTOMATIC task`, so under `CLAUDE.md`
the commit waits for Paul. A proposed commit is in section 7.~~ **Committed as `5fb02cd` on
`feat/console-phase0` on Paul's approval, 2026-11-21 at 09:54 GMT. Not pushed.** Nothing in
`2026-07-25_BUILD_STATUS.md` was touched.

---

## 1. For `Ledger.bat`: how to call it

**Script:** `C:\LastingImpact\receipt_capture\check_ledger.py`. One argument, the client id, exactly
as it appears in the books file name (`Client_004` for `Client_004-books.json`). Run from the
repository root with the repository's own Python:

```
cd /d C:\LastingImpact\receipt_capture
.venv\Scripts\python.exe check_ledger.py Client_004
```

**Exit codes.** Each outcome has its own, so the batch file can test `%ERRORLEVEL%` for equality
and never parse words.

| Code | Meaning | Open Fava? |
|---|---|---|
| 0 | `passed`. Ledger written and Beancount found no errors. | Yes |
| 2 | `refused`. The generator refused the books, Beancount rejected the ledger, or the books file would not read. | No |
| 3 | `skipped`. Beancount is not installed; the ledger was written and not checked. | Your call; I would say no, because nothing was checked |
| 4 | No books file for that client id. Nothing was read beyond the folder listing. | No |
| 5 | **F21 Ledger check is Off.** Nothing under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\` was read. | No |
| 6 | Could not start: wrong number of arguments, or the pipeline's own settings refused at load (for example F21 On and `INTELLIBILLS_LEDGER_DIR` missing from `C:\LastingImpact\receipt_capture\.env`). | No |
| 1 | **Deliberately unused.** It is what Python exits with on an uncaught exception, so 1 means something none of the above describes. | No |

Use `if "%ERRORLEVEL%"=="0"`, not `if errorlevel 0`: the second form is true for every code.

**Shape of the output.** Every line is `Key: value`, split on the first `: `. The first line is
always `Ledger check for <id>: <word>`, where the word is `passed`, `refused`, `skipped`,
`no books file`, `off` or `could not start`. Times are UK time with the zone abbreviation, GMT or
BST, and say "(UK time)". The ledger path in `Ledger file:` itself contains a colon after the drive
letter, so take everything after the first `: `.

## 2. The exact text

All three below are copied from real runs, not written from the code.

**On a pass** (live books, `Client_004`, run B in section 4; the ledger folder was my scratchpad, so
on Paul's machine the path will be `C:\IntelliBooks\ledger\Client_004.beancount`):

```
Ledger check for Client_004: passed
Reason: none
Ledger file: C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2fb0a8a1-4a00-407d-9438-b324fbece5c1\scratchpad\live-ledger\Client_004.beancount
Ledger written: yes, by this check
Books last saved: 2026-11-21 09:07:48 GMT (UK time)
Checked at: 2026-11-21 09:38:43 GMT (UK time)
```

**On a refusal**, exit 2 (scratch books with lines summing to 20.00):

```
Ledger check for Client_004: refused
Reason: The books were refused, so no ledger was written. transaction 1 on 2026-04-10 has lines summing to 20.00, not nil
Ledger file: C:\Users\PDK7\AppData\Local\Temp\tmpzrcyobm_\ledger\Client_004.beancount
Ledger written: no, so any ledger file already there is from an earlier check
Books last saved: 2026-11-21 09:07:48 GMT (UK time)
Checked at: 2026-11-21 09:43:48 GMT (UK time)
```

A Beancount rejection reads `Reason: Beancount rejected the ledger. line N: ...` with
`Ledger written: yes, by this check`, because the file was written and then failed. A books file
with no `savedAt` prints `Books last saved: not recorded in the books`.

**On no such client**, exit 4 (live books folder):

```
Ledger check for Client_002: no books file
There is no books file for Client_002 in C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books, so nothing was checked.
Books files there: Client_001, Client_003, Client_004, Client_005, Client_006, Client_007
```

`Books files there: none` when the folder is empty or absent.

**On F21 Off**, exit 5 (the real command line against Paul's live settings, which is Off today):

```
Ledger check for Client_004: off
Ledger check is Off for this firm in C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json, so Intellibills reads nothing under C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks and nothing was checked.
To turn it on: IntelliBooks Desktop, the Firm Settings tab, the IntelliBooks Settings card, Ledger check, set to On, then Save.
```

The three screen names were checked against
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`
by reading it: the tab button `data-tab="firm"` says **Firm Settings** (line 171), the card heading
is **IntelliBooks Settings**, and the control's label is **Ledger check** (line 633). The card's own
text says the one Save is in the Firm Settings card above it.

**On could not start**, exit 6. With no argument: `Usage: check_ledger.py CLIENT_ID, for example:
check_ledger.py Client_004`. With a settings refusal:

```
Ledger check for Client_004: could not start
The pipeline's settings refused, so nothing was checked. <config's own message>
```

## 3. What was built

| File | Change |
|---|---|
| `check_ledger.py` | New. `main()` reads the arguments, loads `config`, **checks F21 before composing any path under IntelliBooks**, then takes the books folder, the charts folder and the ledger folder from the same `config` names `app._check_ledgers()` uses. `check()` finds the books file and runs the shared check. |
| `worker\ledger_check.py` | `_check_one()` is now public as `check_one()`, unchanged inside. New `books_files()`, the one enumeration of `*-books.json`, which `run()` now calls instead of its own loop. **The docstring and the `skipped` reason no longer say Beancount is in `requirements-dev.txt`**; the old sentence is struck, not deleted. |
| `tests\test_check_ledger.py` | New. 20 tests, 8 subtests. |

**Where the shared code lives.** Both routes call `ledger_check.books_files()` and
`ledger_check.check_one()`, and the guard against a ledger folder beside the books exists only
inside `check_one()`. A source guard holds this on the syntax tree: `check_ledger.py` calls each
of the two exactly once and never names `generate_beancount` or `guarded_root`, and `run()` calls
the same two and no `_check_one`.

**Client lookup is by enumeration, not by composing a path from the argument.** The id is looked up
in the dictionary `books_files()` returns, so `..\Intellibills\x` or `Client_001-books.json` as an
argument finds nothing and gives exit 4. Both are tested.

## 4. Evidence

**Red.** Before the script existed the new file failed at collection:

```
E   ModuleNotFoundError: No module named 'check_ledger'
1 error in 0.30s
```

That is too general to discriminate, so each behaviour was then proved by mutation.

**Mutations**, each anchored on a string matching exactly once, its diff printed, run against
`tests\test_check_ledger.py` and `tests\test_ledger_check.py`, pristine bytes restored and compared
after each. Harness:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2fb0a8a1-4a00-407d-9438-b324fbece5c1\scratchpad\mutate.py`.

| # | Brief item | Mutation | Caught by |
|---|---|---|---|
| N1 | 5, F21 | `if not config.LEDGER_CHECK:` to `if False:` | `OffReadsNothingTest::test_with_the_setting_off_nothing_under_intellibooks_is_opened`, `::test_the_refusal_names_the_switch_as_it_appears_on_screen` |
| N2 | 2, no books file | `if client_id not in present:` to `if False:` | `OutcomesTest::test_no_books_file_says_so_and_stops`, `::test_an_empty_books_folder_says_none` |
| N3 | 6, exit codes | skipped mapped to 0 | `OutcomesTest::test_beancount_missing_is_skipped` |
| N4 | 4, local time | `to_london()` replaced by `None` | `OutcomesTest::test_a_pass`, `::test_times_are_shown_in_uk_time_and_say_so_in_summer` |
| N5 | 2 and 6, no traceback | `except Exception` to `except ZeroDivisionError` around the settings load | `CannotStartTest::test_a_settings_refusal_is_printed_rather_than_raised` |
| N6 | 1, one argument | `len(argv) != 1 or not argv[0].strip()` to `not argv` | `CannotStartTest::test_one_client_id_and_only_one` |
| N7 | 7, charts | IntelliBooks' charts swapped for `config.CHARTS_DIR` | `WhereItReadsTest::test_the_chart_comes_from_intellibooks_charts` |
| N8 | 7, ledger folder | `config.LEDGER_DIR` swapped for another folder | `WhereItReadsTest::test_the_ledger_goes_to_the_pipelines_ledger_folder` |
| N9 | 3, the guard | the beside-the-books test in `check_one()` to `if False:` | `OutcomesTest::test_a_ledger_folder_beside_the_books_is_refused_by_the_shared_guard`, and item 69's `WhatItWritesTest::test_a_ledger_folder_beside_the_books_is_refused` |
| N10 | 3, one check | the script reaches `generate_beancount` itself | `OneCheckNotTwoTest::test_the_script_calls_the_shared_check_and_never_the_generator` |
| N11 | 3, one enumeration | `run()` given back its own glob | `OneCheckNotTwoTest::test_the_automatic_route_calls_the_same_two` |
| N12 | the docstring fix | `skipped` reason put back to `requirements-dev.txt` | `OutcomesTest::test_beancount_missing_is_skipped` |
| N13 | section 6 decision | the script writes `ledger-check.json` | `WhereItReadsTest::test_nothing_is_written_in_intellibills_including_the_result_file` |

All thirteen caught, and no test outside the behaviour's own failed.

**F21 Off reads nothing, proved as item 69 proves it.** `OffReadsNothingTest` runs `main()` with a
books file on disk under a temp `IntelliBooks\Books\`, inside the same audit hook
`tests\test_ledger_check.py` installs, recording every `open`, `os.listdir` and `os.scandir` under
the whole `IntelliBooks\` folder. Off: none, exit 5, no ledger folder made. The positive control
runs the same with the setting On and asserts the hook saw the books file opened. **Same limit as
item 69:** Python raises no audit event for `os.stat`, so a bare `exists()` would not be seen; N1
shows the Off path is a return before any path under IntelliBooks is composed.

**And against the live settings**, which the test cannot reach: run A drove the real `main()` with
the hook installed **before `config` was imported**, so the real import of the real
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json` was watched too.
`ledger_check` is absent from the live firm record, so Off. Result: exit 5, **0 opens or listings
under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\`**. Before running it I
listed the six folders `config`'s import-time block makes and all six already existed, so the import
created nothing.

**Six live books, run B.** `check_ledger.check()` called directly on each client
`books_files()` lists in `OneDrive...\IntelliBooks\Books\`, with
`OneDrive...\IntelliBooks\Charts\` and the ledger folder
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2fb0a8a1-4a00-407d-9438-b324fbece5c1\scratchpad\live-ledger\`.
`config` was not imported for this run. Six listed (`Client_001`, `003`, `004`, `005`, `006`,
`007`), the 32 backups and superseded files beside them left out (38 files in the folder, counted
with `ls`), **six passed, exit 0 each**, and `Client_002` gave exit 4. **A hash and modification
time of all 52 files under `OneDrive...\IntelliBooks\Books\` (38) and
`OneDrive...\IntelliBooks\Charts\` (14), plus whether `OneDrive...\Intellibills\ledger-check.json`
exists, 53 entries in all, were identical before and after both runs.**

**The automatic route.** `tests\test_ledger_check.py`'s 28 tests all pass, including
`OffReadsNothingTest::test_with_the_setting_off_nothing_under_intellibooks_is_opened`, which
watches a whole `process_once()` with the setting off. N9 and N11 also show item 69's tests and the
new guard both see a change to the shared code.

**Suite**, `.\.venv\Scripts\python.exe -m pytest -q`:

| When | Result |
|---|---|
| Before any change | 2087 passed, 2 skipped, 1694 subtests. See section 5, mistake 1. |
| After, working tree | **2107 passed, 2 skipped, 1702 subtests.** The 20 and the 8 are exactly the new file's. |
| After commit `5fb02cd` | **2107 passed, 2 skipped, 1703 subtests**, as predicted below. |

**After a commit, expect 1703 subtests.** Five tests sweep the git-tracked set and cannot see an
untracked file. I ran those five against a **copy** of `.git\index` in my scratchpad with the two
new files registered `--info-only`, so the real index and the object store were not touched: 132
passed, 238 subtests, against 237 on the real index. The extra one is the sweep seeing
`check_ledger.py`, and it passes. **The suite should still be run once more after the commit**,
because that is the run `CLAUDE.md` says counts.

## 5. My mistakes, including the ones I caught

1. **The baseline was not a clean before-run.** I started it in the background and edited
   `worker\ledger_check.py` and wrote the new test file while it ran. Its result, 2087, 2 and 1694,
   is exactly item 69's post-commit figure, so neither change was collected, but strictly it is a
   run that overlapped my edits rather than one taken before them.
2. **My first harness missed subtest failures.** It read only lines starting `FAILED`, so N6 printed
   "CAUGHT BY NOTHING" beside "3 failed". The regex now takes any summary line naming a test file,
   and every mutation was run again.
3. **My first test for N13 could not fail.** It compared the session's shared `Intellibills\` result
   file before and after, and earlier tests in the same class had already left one there, so the
   mutation wrote `{}` over `{}`. The class now gives each test its own empty `Intellibills\` and
   asserts it stays empty. N13 is caught by that version.
4. **I filtered my own mutation output and lost the test names**, with a `grep -v` meant to drop
   the diff lines that also dropped the indented test names. **Item 69's report records the same
   mistake as its number 5, and I repeated it.** Run again printed whole; the table above is from
   that run.
5. **I wrote two counts in this report from memory before counting them**: "33 backups" and "53
   files". The folder holds 32 backups and the snapshot covered 52 files plus one existence check.
   Caught by counting with `ls` before handing over, and corrected above.
6. **My first live driver could not import the script**, because the driver's own folder is first
   on `sys.path`. It failed before doing anything, and the snapshot it had taken was read-only.

## 6. Decisions and flags

**1. Decision: the on-demand route does not write `ledger-check.json`. I chose it; overrule if you
want otherwise.** The brief does not say. The file is the pipeline's, and `run()` rewrites it whole
from the pipeline's in-memory results, so a second writer would be overwritten at the next run that
checks anything and the two would disagree in the meantime. The cost: right after `Ledger.bat`, the
Dashboard can show an older result than the console window did, until the pipeline's next run picks
up the save. N13 holds the decision.

**2. Timing differs between the two routes, and F21's help text should say so.** `check_ledger.py`
reads `firms.json` at its own start, so turning F21 On or Off takes effect at the next press of
`Ledger.bat`. The pipeline still needs a restart. The help text beside **Ledger check** in
`IntelliBooks-Desktop-v3.html` describes only the automatic route ("On: at the end of every pipeline
run ...") and says a change "takes effect at the next pipeline start". Its Off sentence stays true
for both routes. The fix is one added sentence in that paragraph. That file is the consultant
session's, so I have not touched it.

**3. Exit 6 is a sixth code the brief did not list.** It covers wrong arguments and the pipeline's
settings refusing at load. **The case Paul is most likely to meet:** F21 turned On before
`INTELLIBILLS_LEDGER_DIR=C:\IntelliBooks\ledger` is added to `C:\LastingImpact\receipt_capture\.env`.
`.env` does not carry that line today, checked by searching it. `Ledger.bat` will then print
`config`'s own message, which names the variable and the file.

**4. The script imports `config`, as every root script does.** That runs the import-time `mkdir` on
six folders. On Paul's machine all six exist, so nothing is created. On a fresh machine it would
make them, the same as `query_receipts.py`.

**5. The client id match is exact, including case.** Windows file names are not case-sensitive, so
`client_004` gives exit 4 and lists `Client_004` as present. `Ledger.bat` takes the id from the file
`saveAll()` writes, so it will be exact. Say if you want a case-insensitive match.

**6. The brief named no file for this report.** `CLAUDE.md` asks that a brief asking for a report
names its path. I followed the existing pattern.

**7. Amendment 632's row is stale.** It says "NOT COMMITTED TO GIT", and `git log` shows commit
`d5b255b`, "Beancount moves to requirements.txt", which the brief itself cites. The fix is to strike
that phrase and name the commit. That file is the consultant session's too.

## 7. Proposed commit, for Paul's approval

```
feat(ledger): check one client's ledger on demand, sharing the pipeline's check

check_ledger.py is what Ledger.bat runs. It refuses with F21 Off before composing any
path under IntelliBooks, and calls worker.ledger_check's books_files() and check_one(),
now public, so the guard against a ledger folder beside the books lives in one place.
Corrects the docstring and skipped reason that still named requirements-dev.txt.

Files: check_ledger.py, worker/ledger_check.py, tests/test_check_ledger.py,
2026-11-21_REPORT_claude_code_the_on_demand_ledger_check.md
```

Branch: `feat/console-phase0`, as for `c02456e`. Commit by path, so the consultant session's
modified documents stay out of it. Then run the suite again.

## 8. Not touched

`generate_beancount.py`, `app.py`, `config.py`, `2026-07-25_BUILD_STATUS.md`, every file under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`, `C:\IntelliBooks\` (still absent) and
the real git index.

**Confidence: high that the script does what sections 1 to 3 say**, because every behaviour the
brief lists has a test that a mutation of it turns red, the exit codes and text above come from real
runs, and the six live clients were checked with OneDrive hashed before and after. **High that F21
Off reads nothing under IntelliBooks on Paul's machine**, because the real import of his real
settings ran under the hook and it saw nothing, with the `os.stat` limit stated in section 4.
**Medium that the output shape suits `Ledger.bat`**, because that file is not written yet and I have
not seen how it will parse.
