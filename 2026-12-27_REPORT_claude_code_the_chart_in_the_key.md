# Report: a republished chart is rechecked too

Written 2026-12-27 at 11:14 GMT by Claude Code, from
`C:\LastingImpact\receipt_capture\PROMPT_claude_code_2026-12-27_the_chart_in_the_key.md`. Clock read
in this session: `Sun Dec 27 11:14:02 GMTST 2026`, which is GMT.

**Commit `8ee6e12`** on `feat/console-phase0`. Not pushed. Nothing in
`C:\LastingImpact\receipt_capture\2026-07-25_BUILD_STATUS.md` marked. This report is not committed.

---

## 1. What the brief says the code does: checked

- **`check_one()` finds the chart as `charts_dir / books["chartSource"]`: confirmed.** It loads it
  only if the file exists, and otherwise passes `{}` to the generator.
- **`run()` does not parse the books file since `393e824`: confirmed.** It hashes the bytes in
  `_file_key()`.
- **A chart named and not on disk is not an error: confirmed, with a qualification.** `check_one()`
  falls back to an empty chart. The generator then refuses only if the books use a code that is in
  neither their own categories nor the chart. So a missing chart is harmless for books that carry
  every code they use, and a refusal for books that do not.

## 2. The enumeration

Read-only, from `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\` and
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Charts\`.

**What each books file names:**

| Books file | `chartSource` | On disk |
|---|---|---|
| Client_001-books.json | SALE_OF_SERVICES.csv | yes |
| Client_003-books.json | SALE_OF_SERVICES_LTD.csv | yes |
| Client_004-books.json | PHV_DRIVER.csv | yes |
| Client_005-books.json | SALE_OF_SERVICES_PARTNERSHIP.csv | yes |
| Client_006-books.json | PHV_DRIVER.csv | yes |
| Client_007-books.json | PHV_DRIVER.csv | yes |

**Four distinct charts.** PHV_DRIVER.csv is named by Client_004, 006 and 007, and each of the other
three by one client. **No client names none**, and every chart named is on disk.

**What the Charts folder holds: 14 files and no subfolders.**

- **The four charts named above**
- **Five charts no live client names:** FIN_ADVISER.csv, Master_COA.csv, SALE_OF_GOODS.csv,
  SALE_OF_GOODS_LTD.csv and SALE_OF_GOODS_PARTNERSHIP.csv
- **Five supporting files:** chart_library.csv, coa_alt_names.csv, fallback_accounts.csv,
  vat_treatments.csv and PUBLISHED.txt

That is 4 named, 5 charts not named, and 5 supporting files: 14.

## 3. The choice: the folder as a whole

`_charts_key()` in `C:\LastingImpact\receipt_capture\worker\ledger_check.py` takes every file under
the charts folder, sorted. For each one it records the path, the modification time and the SHA-256
of its bytes, through the same `_file_key()` the books use. `run()` computes it once per poll, and
each client's key is now `(books key, charts key)`. **Any change in the folder rechecks every
client.**

**Why the folder and not the chart each client names:**

- **No parse.** Keying on the named chart would put back the `json.loads` that `393e824` removed,
  for every client on every poll.
- **It catches a named chart arriving.** A chart that is named and missing gets written, the folder
  key moves, and the client is rechecked. Keying on the named chart has to handle the absent case
  specially, or it either misses the arrival or rechecks every poll.
- **The cost of over-checking is small and rare.** Any republish rewrites several files anyway. A
  change to a chart nobody names, for example SALE_OF_GOODS.csv, rechecks all six: measured below at
  85 ms, once.
- **The hash is in each file's key for the same reason as the books**: a restore that keeps the
  time. Mutation C4 showed this needed its own test, in section 5.

**A named chart that is absent is a steady state.** The folder key is the same from poll to poll,
so the client is not rechecked. With no charts folder at all, the key is the empty tuple, which is
also steady.

**The cost, on the live folder**, measured through `run()` itself:

- The charts key alone, 14 files: median **4.5 ms**, max 8.1 ms
- A poll with nothing changed: median **7.2 ms**, max 11.6 ms. It was 1.9 ms this morning with
  the books key alone.
- A poll after a republish, rechecking all six: median **85 ms**, max 94 ms

## 4. Tests

`C:\LastingImpact\receipt_capture\tests\test_ledger_chart_key.py`, 7 tests.

**Baseline before any change**, `.\.venv\Scripts\python.exe -m pytest -q`: **2522 passed, 2 skipped,
1986 subtests.**

**Red first, with 6 tests: 3 failed**, each with an `AssertionError` that the poll checked nobody:

- `test_a_chart_changed_with_the_books_untouched_is_rechecked`:
  `Lists differ: [] != ['Client_001']`
- `test_a_named_chart_arriving_is_rechecked`: `Lists differ: [] != ['Client_001']`
- `test_any_change_in_the_charts_folder_rechecks_every_client`:
  `Lists differ: [] != ['Client_001', 'Client_002']`

**3 passed on red, as they should.** They cover behaviour that already existed: an untouched chart
is skipped, a named and absent chart is not rechecked, and no folder is steady. The mutations show
each can fail.

**The seventh test was added after the code.** It is
`test_a_chart_with_other_bytes_under_the_same_time_is_rechecked`, and its red is mutation C4: with
the hash dropped from each chart file's key, it fails, as below. I wrote it because C4 survived the
first six tests. That was a gap in my tests, found by the mutation.

**No existing test was edited.**

**Mutations.** Each anchor was asserted to match once. Each printed its unified diff. The suite was
the six ledger test files. The file was restored byte-exact afterwards each time: `restored: True`.
C1 to C3 are from the first run, before the seventh test existed. C4 is from the second run.

| Mutation | Diff | Caught by |
|---|---|---|
| C1 a changed chart is not rechecked | `file_key = (books_key, charts)` to `(books_key, ())` | 3: `test_a_chart_changed_with_the_books_untouched_is_rechecked`, `test_a_named_chart_arriving_is_rechecked`, `test_any_change_in_the_charts_folder_rechecks_every_client` |
| C2 an untouched chart is rechecked anyway | `charts = _charts_key(charts_dir)` to `(_charts_key(charts_dir), object())` | 10, including `test_a_chart_untouched_is_still_skipped` and `test_a_chart_named_and_absent_is_not_rechecked_on_every_poll` |
| C3 a named and absent chart is rechecked every poll | the key gains a fresh `object()` where the named chart is not a file | 9, including `test_a_chart_named_and_absent_is_not_rechecked_on_every_poll`. **Disclosed:** most fixtures name a TEST_CHART.csv that is not there, so tests elsewhere catch it too, and it also raises on a file that will not parse |
| C4 a chart's bytes left out | `file_key` to `file_key[0]` in `_charts_key()` | **first run: 0, survived.** Second run, with the seventh test: 1, `test_a_chart_with_other_bytes_under_the_same_time_is_rechecked` |

**Suite:**

- Baseline, before any change: **2522 passed, 2 skipped, 1986 subtests**
- Before the commit: **2529 passed, 2 skipped, 1986 subtests**
- After the commit, which added a file: **2529 passed, 2 skipped, 1986 subtests**

The difference is the 7 new tests.

## 5. Anything else a ledger depends on

**The inputs to a result**, read from `check_one()` and `generate_beancount.py`:

1. **The books file.** In the key since `393e824`.
2. **The chart.** In the key from this commit.
3. **Nothing else is read.** `generate_beancount.py` imports `argparse`, `csv`, `json`, `re`, `sys`,
   `datetime`, `decimal` and `pathlib`. Its `generate()` reads no clock, no environment and no file.
   `date` is used only to work out the day before the first transaction. The ledger it writes has
   only `option` and `open` lines and transactions, with no `include` and no `plugin`, so Beancount's
   loader reads nothing beyond it.
4. **The code, the Beancount version, F21 and the three folders.** All are fixed for the life of the
   process: F21 and the paths are read at start, and new code needs a restart. `State` lives for one
   process, so a restart already takes every client. **No key is needed.**

**Two outputs that are not covered, and these are the candidates for a third change:**

- **The ledger file in `C:\IntelliBooks\ledger\`.** It is written only when a client is checked. If
  it is deleted or edited by hand, for example in Fava's own editor, it stays that way until the
  client's books or a chart next change. **`Ledger.bat` is not affected**, because
  `check_ledger.py` regenerates the file before Fava opens it. What goes stale is a Fava session
  opened some other way, and the file on disk.
- **The result file, `OneDrive...\Intellibills\ledger-check.json`.** `run()` writes it only when it
  checked someone, something has gone, or it is the first run. **If it is deleted, the Dashboard has
  no result until something changes or the pipeline restarts.** The fix is one condition: also
  write it when it is missing.

Neither is a wrong answer. Both are a missing or stale file, and nothing on screen says so. I have
not built either.

## 6. Flags

1. **The comment on `_LEDGER_STATE` in `C:\LastingImpact\receipt_capture\app.py`, line 460, says a
   client "is checked again only when its books are saved".** It has been wrong since `393e824` and
   is more wrong now. **Fix:** "a client is checked again only when its books file or the charts
   folder changes". One line, in a file this brief did not ask me to touch. I have not changed it.
   I can do it in the next commit.
2. **The poll with nothing changed went from about 2 ms to about 7 ms.** That is the 14 chart files
   read and hashed. It is small, but it is not nothing every five minutes. Keying on each chart file's
   time and size, without the hash, would roughly halve it and lose the restore case C4 covers. I
   would keep the hash.
3. **The running pipeline has none of `d16733d`, `393e824` or `8ee6e12` until it is restarted.** That
   is Paul's to do.

## 7. Confidence

- **High that a republished chart now reaches the Dashboard at the next poll.** The test changes
  only the chart and asserts both the recheck and the new account name in the ledger. Each behaviour
  has a mutation its own test catches.
- **High that no other input is missed.** I read the generator's imports and `generate()` in full
  and found no other read. The two outputs in section 5 are not inputs and are named there.
- **Medium on the cost figures as a forecast.** They were measured on this machine on one morning,
  and the Charts folder will grow as charts are added.
