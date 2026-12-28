# Report: the three loose ends of today's key changes

Written 2026-12-27 at 13:38 GMT by Claude Code, from
`C:\LastingImpact\receipt_capture\PROMPT_claude_code_2026-12-27_the_three_loose_ends.md`. Clock read
with `date` in this session: `Sun Dec 27 13:38:54 GMTST 2026`, which is GMT.

Commit `5800e7a` on `feat/console-phase0`. Nothing pushed. Nothing marked in
`C:\LastingImpact\receipt_capture\2026-07-25_BUILD_STATUS.md`.

## 1. The comment in app.py

The consultant session's reading is right. The `#:` comment above `_LEDGER_STATE` in
`C:\LastingImpact\receipt_capture\app.py` ran over two lines and the wrong words were on the second:
"so a client is checked again only when its books are saved."

It now reads:

```
#: What the ledger check has seen in this process. Item 69. One for the life of
#: the process, so a client is checked again only when its books file changes,
#: by time or bytes, or anything in the charts folder changes.
```

No test, as the brief says. `py_compile` passed on `app.py`.

## 2. The result file, if it is deleted

**Built.** One condition in `run()` in `C:\LastingImpact\receipt_capture\worker\ledger_check.py`:

```
if checked or gone or first or not Path(result_path).exists():
    _write_results(Path(result_path), state.results)
```

It writes what the process already holds in `state.results`. It does not recheck any client.

### What the Dashboard showed in the gap

This was visible to Paul, and the screen said something that was not true.

I read `renderLedgerLine()` and `readJSON()` in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`.
I read only; I did not write.

- `readJSON()` returns null with no message when the file is missing. It treats `NotFoundError` as "not
  there" and reports only other errors.
- `renderLedgerLine()` turns that null into a grey line:

  "Ledger check is on and the pipeline has not written ledger-check.json yet. It writes it at the end
  of a run."

- That shows on the Dashboard whenever F21 Ledger check is On and a client is open. Before this
  change, the line's second sentence was wrong: runs went on ending and the file did not come back
  until a client's books file or the charts folder changed, or the pipeline restarted.
- It was grey, not red, so it did not look like a fault.

After this change the file comes back at the next poll, which is within five minutes.

### One consequence to know about

If the folder that holds the result file,
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\`, is itself missing, the write
raises on every poll now, not only on a poll that checked someone. `app.py` catches it around
`_check_ledgers()` and logs `ledger check failed` at ERROR in `C:\Intellibills\logs\run.log`, so a
run is not lost. Without that folder the pipeline has no `clients.json` either, so I judged this not
worth guarding. I have not built a guard.

### Tests and mutations

Two tests added to `C:\LastingImpact\receipt_capture\tests\test_ledger_recheck.py`, class
`TheResultFileTest`:

- `test_a_deleted_result_file_is_written_again_at_the_next_poll`. It also checks that no client was
  rechecked and that the contents match what was there before.
- `test_a_result_file_that_is_there_is_not_rewritten_when_nothing_changed`.

Red, before the change:

```
>       self.assertTrue(self.f.result_path.exists(), "the result file was not written again")
E       AssertionError: False is not true : the result file was not written again
FAILED tests/test_ledger_recheck.py::TheResultFileTest::test_a_deleted_result_file_is_written_again_at_the_next_poll
1 failed, 10 passed in 0.76s
```

The second test passed before the change. That is right, because it guards against writing on every
poll, which the old code did not do.

Mutations, from
`C:\Users\PDK7\AppData\Local\Temp\claude\s\831740360379\scratchpad\mutate_result_file.py`.
The script asserts each anchor matches exactly once, runs the six ledger test files, and restores the
file byte-exact, checked by SHA-256:

```
=== L1 a missing result file is not written: the new condition removed
@@ -628 +628 @@
-    if checked or gone or first or not Path(result_path).exists():
+    if checked or gone or first:
--- 1 failed, 101 passed, 44 subtests passed in 4.90s
   caught by TheResultFileTest::test_a_deleted_result_file_is_written_again_at_the_next_poll

=== L2 the result file is written every poll
@@ -628 +628 @@
-    if checked or gone or first or not Path(result_path).exists():
+    if True:
--- 1 failed, 101 passed, 44 subtests passed in 4.01s
   caught by TheResultFileTest::test_a_result_file_that_is_there_is_not_rewritten_when_nothing_changed

restored: True
```

Each mutation is caught by one test and no others.

## 3. The ledger file, if it is hand-edited or deleted

**Not worth building. I built nothing.**

What I checked:

- **The routes that open Fava.**
  - I searched `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\` for `fava`
    in `.bat`, `.cmd`, `.ps1`, `.lnk` and `.url` files. It is in `Ledger.bat` alone.
  - In this repository, it is in `.py` files only: `worker\ledger_check.py`, `check_ledger.py`,
    `generate_beancount.py` and two test files. None of them starts Fava.
  - `C:\IntelliBooks\` holds `Fava\` and `ledger\` and nothing else.
- **`Ledger.bat` regenerates before it opens.** It runs `check_ledger.py`, which regenerates the
  ledger, and opens Fava only on exit 0 or 7.
- **The hand edit needs a route that does not exist.** `Ledger.bat` line 152 starts Fava with
  `--read-only`, Paul's decision of 2026-11-21, so Fava's own editor cannot change the file on the
  one route that opens it. A hand edit would need a text editor on
  `C:\IntelliBooks\ledger\<client>.beancount`.
- **Nothing else reads the ledger file.** The pipeline writes it and does not read it back between
  polls. The Dashboard shows `ledger_generated_at` from the result file and does not open the
  ledger. So a stale or deleted ledger changes nothing on any screen.
- **Nothing is lost by it going stale.** The file is regenerated from the books file and the chart,
  and both are already in the key.

So the only case that would show wrong figures is Fava started by hand, outside `Ledger.bat`, on a
ledger somebody has also edited or deleted by hand. That changes no behaviour Paul relies on and
blocks nobody.

**What building it would cost.** Folding each ledger file into its client's key means a stat and a
SHA-256 of six more files every poll. The largest, `Client_007.beancount`, is 61,473 bytes, so I
expect it to be a few milliseconds. **I did not measure it.** It would also bring a design question:
the check rewrites the file it would then be keyed on, so the key has to be taken after the write,
or every check triggers the next one.

## 4. Suite runs

| When | Result |
|---|---|
| Baseline, before any change | 2529 passed, 2 skipped, 1986 subtests passed in 316.10s |
| After the change, before commit `5800e7a` | 2531 passed, 2 skipped, 1986 subtests passed in 383.58s |

The commit adds no file. It changes three tracked files, `app.py`, `worker\ledger_check.py` and
`tests\test_ledger_recheck.py`, so the two source guards that sweep the git-tracked set saw the same
set before and after. **I did not run the suite again after the commit.** The brief asks for that
only after a commit that adds a file.

This report is untracked and not committed, like the three reports before it today.

## 5. Checked against the brief

- **The comment.** The brief said it runs over two lines and the wrong words are on the second. I
  found the same.
- **The result-file condition.** The brief said `run()` wrote only on checked, gone or first. I
  found the same, in the condition above.
- **The ledger-file claim.** The brief said `Ledger.bat` is unaffected because `check_ledger.py`
  regenerates the ledger first. That is right. I add one point: `--read-only` also closes Fava's
  editor as a route to a hand edit.

## 6. Still Paul's

**Restart the pipeline to pick up today's four commits:** `d16733d`, `393e824`, `8ee6e12` and
`5800e7a`.

The ledger files in `C:\IntelliBooks\ledger\` all carry a modification time of 13:30 today. That
suggests a run took every client at 13:30, for example the first run after a restart. **I have not
checked which commit that process was started on.**

## Confidence

- **High that a deleted result file comes back at the next poll and that nothing else changes.** The
  test deletes the file and checks it is back with the same contents and no recheck. Both mutations
  are caught.
- **High that the Dashboard showed the "not written yet" line in the gap.** I read `readJSON()` and
  `renderLedgerLine()` through.
- **Medium-high that `Ledger.bat` is the only route to Fava.** The search covered the App folder's
  script and shortcut files, the repository's scripts and `C:\IntelliBooks\`. It did not cover the
  Start menu, the desktop or a command typed by hand.
