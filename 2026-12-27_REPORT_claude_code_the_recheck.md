# Report: a hand edit reaches the Dashboard at the next poll

Written 2026-12-27 by Claude Code, from
`C:\LastingImpact\receipt_capture\PROMPT_claude_code_2026-12-27_the_recheck.md`. Clock read at the
start of the work: `Sun Dec 27 09:58:17 GMTST 2026`, which is GMT.

**Commit `393e824`** on `feat/console-phase0`. Not pushed. Nothing in
`C:\LastingImpact\receipt_capture\2026-07-25_BUILD_STATUS.md` marked. This report is not committed.

---

## 1. What the brief says the code did: checked

- **`run()` skipped a client whose `savedAt` had not moved: confirmed.** It read
  `json.loads(books_file.read_text(...)).get("savedAt")` and compared it with `State.seen`.
- **The unreadable branch keyed on `st_mtime_ns`: confirmed.** As
  `("unreadable", books_file.stat().st_mtime_ns)`.
- **`State`'s docstring named `savedAt`: confirmed.** Rewritten, with the old wording struck.
- **Nothing else reads `State.seen`.** A grep for `.seen` and `_LEDGER_STATE` over every `.py` file
  finds `app.py` lines 462 and 480, which create the state and pass it in; three lines in
  `tests\test_ledger_check.py`, which swap it; and `run()` itself. Only `run()` reads it.

## 2. The key: modification time AND a hash of the bytes

`_file_key()` in `C:\LastingImpact\receipt_capture\worker\ledger_check.py` returns
`(st_mtime_ns, sha256 of the file's bytes)`. A client is rechecked when either moves.

**Why not the modification time alone.** It misses other bytes under the same time. Your point about
restores is the case that matters. A restore made by a tool that keeps the backup's time is caught by
the time alone, because that time differs from the one last checked. **But any writer that sets the
time to the value last seen gets past it**, and a hand restore cannot be ruled out on a folder full
of backups. `test_other_bytes_under_the_same_time_are_rechecked` builds exactly that case, and
mutation R6, which drops the hash, is caught by that test alone. Unchecked: I have not seen on screen
whether Explorer or `Copy-Item` keeps a copied file's time. The hash makes the answer irrelevant.

**Why the hash costs almost nothing.** `run()` already read every books file on every poll, to get
`savedAt`. Now it hashes the same bytes instead of parsing them, which was faster in the measurement
below.

**Why keep the time at all, when the hash alone catches every content change.** It is Paul's
decision, and it costs at most one extra check per OneDrive touch, measured in section 3. **Honestly
put, the time adds no correctness.** A new time on the same bytes cannot change the result. If
OneDrive touches turn out to be frequent, dropping the time is a one-line change in `_file_key()`, and
mutation R5 shows one test would then need to change.

**Two edge cases the key also handles:**

- **A file that will not parse** is keyed the same way, so it is reported once and again only when
  it changes. That is what the old unreadable branch did, now without its own branch.
- **A file that cannot be read at all**, for example locked, keys on its time with no hash. When it
  next reads, the hash appears and it is rechecked.

**The first run still takes every client.** `State.seen` is None until then, unchanged.

**One behaviour change the brief did not ask for, which I had to choose.** Rewriting the loop meant
deciding what happens to a file that is listed and then gone before it is read. **Before, `run()`
raised**: the old unreadable branch called `stat()` on the missing file. That stopped the check for
every client on that poll, and the guard in `app.py` caught it. **Now the client is skipped for that
poll**, and the next poll no longer lists it, so it drops out as any deleted file does.
`test_a_file_gone_between_listing_and_reading_does_not_stop_the_run` holds this, and failed on the
old code with `FileNotFoundError`.

## 3. The cost

Measured on the six live books files in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\`, read-only, with ledgers
and the result file written only to my scratchpad. These figures were taken with nothing else
running. A first measurement taken during the baseline suite ran about twice as high.

**One `check_one()`, 10 runs each:**

| Client | Min | Median | Max |
|---|---|---|---|
| Client_001 | 4.7 ms | 6.2 ms | 8.4 ms |
| Client_003 | 4.1 ms | 4.5 ms | 16.0 ms |
| Client_004 | 6.7 ms | 7.7 ms | 29.0 ms |
| Client_005 | 3.7 ms | 5.3 ms | 7.9 ms |
| Client_006 | 4.4 ms | 5.9 ms | 7.5 ms |
| Client_007 | 42.6 ms | 56.2 ms | 75.6 ms |

**Typical is about 6 ms. The worst is Client_007**, the only large file at 187,004 bytes, at about
56 ms and 76 ms at most.

**A poll through `run()` itself:**

- **Nothing changed**, 50 polls: median **1.9 ms**, max 5.4 ms
- **All six touched**, 10 polls: median **90 ms**, max 159 ms

**Not too dear.** A poll every five minutes that OneDrive has touched in full costs under a fifth of a
second. **I built no second mechanism.** The hash in the key is not one: it replaces the parse `run()`
already did, and it sits in the same comparison.

## 4. Tests

`C:\LastingImpact\receipt_capture\tests\test_ledger_recheck.py`, 9 tests.

**Baseline before any change**, `.\.venv\Scripts\python.exe -m pytest -q`: **2513 passed, 2 skipped,
1986 subtests.**

**Red first: 5 failed.**

- `test_content_changed_and_saved_at_not_is_rechecked`, `test_a_new_time_on_the_same_bytes_is_rechecked`
  and `test_other_bytes_under_the_same_time_are_rechecked` each failed with
  `AssertionError: Lists differ: [] != ['Client_001']`
- `test_the_edit_reaches_the_result_file_at_that_poll` failed with
  `AssertionError: no logs of level WARNING or higher triggered on worker.ledger_check`
- `test_a_file_gone_between_listing_and_reading_does_not_stop_the_run` failed with
  `FileNotFoundError: [WinError 2] The system cannot find the file specified`

**4 passed on red, as they should.** They hold behaviour that already existed: an untouched file is
skipped, the first run takes every client, a file that has gone drops out, and an unreadable file is
reported once. The mutations below show each of the four can fail.

**No existing test was edited.**

**Mutations.** Each anchor was asserted to match once. Each printed its unified diff. The suite was
the five ledger test files. The file was restored byte-exact afterwards: `restored: True`.

| Mutation | Diff | Caught by |
|---|---|---|
| R1 keyed on `savedAt` again | `file_key = _file_key(books_file)` to `... and json.loads(...).get("savedAt")` | 8, including the three content-changed tests. **Disclosed:** this mutation also raises on a file that will not parse, so three of the eight are caught by that, not by the key |
| R2 an untouched file is checked anyway | `seen[key] == file_key` to `False` | 6, including `test_a_file_nothing_has_touched_is_skipped` and the existing `test_only_a_changed_client_is_checked_after_that` |
| R3 the first run does not take every client | `first = state.seen is None` to `first = False` | 27, including `test_the_first_run_takes_every_client` |
| R4 a file that has gone stays in the results | `gone = [...]` to `gone = []` | 2: `test_a_file_that_has_gone_drops_out_of_the_results` and the existing `test_a_client_whose_books_file_has_gone_drops_out` |
| R5 the time dropped from the key | `(mtime, digest)` to `(None, digest)` | 1: `test_a_new_time_on_the_same_bytes_is_rechecked` |
| R6 the hash dropped from the key | `(mtime, digest)` to `(mtime, None)` | 1: `test_other_bytes_under_the_same_time_are_rechecked` |
| R7 a file gone after listing is checked | `if file_key is None:` to `if False:` | 1: `test_a_file_gone_between_listing_and_reading_does_not_stop_the_run` |

R5 and R6 share one anchor line, which the harness found once each time. The anchor is the whole
`return (mtime, digest)` statement, which appears once in the file.

**Suite:**

- Baseline, before any change: **2513 passed, 2 skipped, 1986 subtests**
- Before the commit: **2522 passed, 2 skipped, 1986 subtests**
- After the commit, which added a file: **2522 passed, 2 skipped, 1986 subtests**

The difference is the 9 new tests.

## 5. Flags

1. **A change to the chart does not trigger a recheck, and never has.** `check_one()` reads the
   client's chart from the `Charts` folder under
   `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\`, and the ledger depends on
   it. Neither the old key nor the new one looks at it, so a republished chart reaches the Dashboard
   only when that client's books file changes or the pipeline restarts. **Recommendation:** add the
   chart file's modification time and hash to the same key. It is one more `stat` and read per client
   per poll. I have not built it, because it was not asked for.
2. **The file is read twice when a client is checked**, once by `run()` for the key and once by
   `check_one()`. If it is written between the two, the check runs on the newer bytes under the older
   key, and the next poll rechecks it. That is harmless, and cheaper than threading the bytes through.
3. **The running pipeline does not have this change, or `d16733d`, until it is restarted.** That is
   Paul's to do.

## 6. Confidence

- **High that a hand edit is now rechecked at the next poll.** The tests write a file with the same
  `savedAt` and different lines, and each key component has a mutation that only its own test
  catches.
- **High that the cost is affordable.** It was measured on the live files through `run()` itself.
  The figures were taken on this machine on one morning, so treat them as an order of magnitude.
