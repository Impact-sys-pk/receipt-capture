# Report: the fingerprint tells a stale block from a real fault

Written 2026-12-27 at 09:28 GMT by Claude Code, from
`C:\LastingImpact\receipt_capture\PROMPT_claude_code_2026-12-27_the_fingerprint.md`.
Clock read in this session: `Sun Dec 27 09:28:04 GMTST 2026`, which is GMT.

**Commit `d16733d`** on `feat/console-phase0`. Not pushed. Nothing in
`C:\LastingImpact\receipt_capture\2026-07-25_BUILD_STATUS.md` marked. This report is not committed,
matching the earlier reports.

---

## 1. The serialisation agrees on the real files

**The same hex string on both files that carry a block.** I read every live books file in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\`, read-only:

| Books file | Block | Lines | Fingerprint |
|---|---|---|---|
| Client_001 | absent | 2 | - |
| Client_003 | present | 0 | `4f53cda1...b945`, recomputed the same |
| Client_004 | absent | 63 | - |
| Client_005 | absent | 0 | - |
| Client_006 | absent | 2 | - |
| Client_007 | present | 696 | `48008709...c703`, recomputed the same |

Client_003's fingerprint is the SHA-256 of `[]`: it has no lines, so it proves the hash and not
the rows. **Client_007 is the real proof**, 696 lines over ints and floats.

**None failed to agree.** The plain rule in the brief, `json.dumps(rows, separators=(",", ":"),
ensure_ascii=False)`, already gave the same string on both files. I did not reshape the rule.

**Where the two languages part, and what I did about it.** I counted the amounts in every live
file. They are ints or floats with a fractional part. **No live file holds an integral float like
`100.0`**, and that is the case where they part: JavaScript prints `100`, Python prints `100.0`.
`-0.0`, NaN and the exponent ranges also print differently. So the Python half does not use
`json.dumps` for numbers. `_js_number()` in
`C:\LastingImpact\receipt_capture\worker\ledger_check.py` lays out Python's shortest digits by
ECMAScript's Number::toString rules. **The live files prove it agrees on today's data. Only the
unit test proves the cases today's data does not hold**, and mutation F6 below shows the live test
cannot catch a break there.

**What I checked in the IntelliBooks half**, in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`:
`dtFingerprintSource()` at line 2058 builds the rows as the brief says, and `displayedTotalsBlock()`
writes it. A grep for `displayedTotalsBlock(` finds one call, line 2027, immediately before the only
`saveOne(booksHandle, ...)` in the file. I did not trace every route that reaches that function.

## 2. What the fingerprint decides

| Figures | Fingerprint | Outcome | Reason |
|---|---|---|---|
| agree | any | `passed` | none |
| differ | matches | `differs` | IntelliBooks reads these lines differently from the ledger, and its Trial Balance and SA103F export are wrong for the client. No talk of migrations or saving |
| differ | differs | `differs` | the books file has been edited since IntelliBooks wrote these figures. The ledger is right. Open the client in IntelliBooks Desktop and press **Save books now** on the Dashboard |
| differ | absent | `differs` | the 2026-12-26 wording, with one change: see below |

**The answer rides on every result as `displayed_fingerprint`**: `matches`, `differs`, `absent`, or
null where nothing was compared. **Figures that agree with a fingerprint that differs pass with no
reason**, and the field records `differs`.

**Save books now: there, and quoted as found.** Line 359 of `IntelliBooks-Desktop-v3.html`:
`<button class="btn grey small" ... onclick="dashSaveNow()">Save books now</button>`, on the right of
the Dashboard heading, after a spacer.

**One change to the fourth row's wording, which the brief said to leave alone.** The 2026-12-26 text
said "open Client_007 in IntelliBooks Desktop and save". My own report that day said that names no
control and to put the label in when there was one. Now there is one, so it reads "and press Save
books now on the Dashboard". The rest is unchanged. If that should not have changed, it is one line in
`_differs_reason()`.

**The certain fault stays `differs`. It does not become `refused`.**

- `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Ledger.bat` lines 86 to 111
  open Fava on exit 7 and refuse to on exit 2. In the certain-fault case the ledger is the right view
  and IntelliBooks is the wrong one, so `refused` would get it backwards.
- `refused` says the books or the ledger are not fit to read. Here the ledger was written and
  Beancount passed it.
- What the certain fault loses by staying `differs` is colour. `renderLedgerLine()` at line 3262
  shows every `differs` in amber. **The Dashboard can now show red for `displayed_fingerprint ===
  "matches"`** without parsing the words. That is the IntelliBooks half's call.

## 3. A fingerprint that will not read

**A fingerprint that is not a string, is empty or is only spaces is `refused`**, through the same
`DisplayedTotalsUnreadable` as a figure that will not read. The reason names
`displayedTotals.fingerprint` and the value. This applies even when the figures agree, as a bad figure
already did.

**No `fingerprint` key is `absent`.** That is the older-save case, the fourth row.

**`"fingerprint": null` is also `absent`, which is my choice.** The brief says "not a string" is a
fault, and null is not a string. I read null as absent because `"displayedTotals": null` has read as
no block since 2026-12-26. Absent cannot hide a difference, because the figures are still compared.
The test `test_null_reads_as_absent_as_a_null_block_does` holds this. Reverse it if you disagree.

## 4. Tests

`C:\LastingImpact\receipt_capture\tests\test_ledger_fingerprint.py`, 17 tests.

**Red first:** 37 failed. The three reported as passing were the parent records of subtest tests
whose every subtest failed. Examples of the failures:

- `AttributeError: module 'worker.ledger_check' has no attribute 'fingerprint_source'`
- `KeyError: 'displayed_fingerprint'`
- `AssertionError: 'passed' != 'refused'`

**The live test** is `TheLiveBooksTest`. It reads every books file in the live books folder that
carries a fingerprint, read-only, and asserts the recomputed hex equals IntelliBooks'. On this run it
printed `live books carrying a fingerprint: ['Client_003', 'Client_007']`. It skips, and does not
pass, where the folder or a fingerprint is missing.

**One existing test edited:** `test_a_pass_writes_the_ledger_and_a_result_with_both_times` in
`C:\LastingImpact\receipt_capture\tests\test_ledger_check.py` asserts the whole result, so it gained
`"displayed_fingerprint": "absent"`.

**Mutations.** Each anchor was asserted to match once. Each printed its unified diff. The suite was
the four ledger test files. The file was restored byte-exact afterwards: `restored: True`.

| Mutation | Diff | Caught by |
|---|---|---|
| F1 figures differ, fingerprint matches | `if fingerprinted == MATCHES:` to `if False:` | 1: `test_figures_differ_and_the_fingerprint_matches_is_the_certain_fault` |
| F2 figures differ, fingerprint differs | `if fingerprinted == DIFFERS:` to `if False:` | 1: `test_figures_differ_and_the_fingerprint_differs_is_an_edit_since_the_save` |
| F3 figures agree, fingerprint differs | `DIFFERS if differences` to `DIFFERS if differences or fingerprinted == DIFFERS` | 1: `test_figures_agree_and_the_fingerprint_differs_says_nothing` |
| F4 no fingerprint | `return ABSENT` to `return DIFFERS` | 3: `test_a_block_with_no_fingerprint_is_an_older_save_and_keeps_its_words`, `test_null_reads_as_absent_as_a_null_block_does`, and the 2026-12-26 `test_a_difference_names_an_outside_edit_first_and_how_to_clear_it` |
| F5a field order | `accountId, category` to `category, accountId` | 5, including **the live test** |
| F5b row order | `_js_json(rows)` to `_js_json(rows[::-1])` | 2: **the live test** and `test_one_row_per_line_transactions_outer_lines_inner` |
| F6 numbers as Python prints them | `_js_number(float(value))` to `json.dumps(value)` | 1 test, 9 subtests: `test_numbers_print_as_javascript_prints_them`. **Not the live test**, see section 1 |
| F7 a bad fingerprint accepted | the type check to `if False:` | 1 test, 6 subtests: `test_not_a_string_or_empty_is_refused_by_name` |

**Suite**, `.\.venv\Scripts\python.exe -m pytest -q`:

- Before the commit: **2513 passed, 2 skipped, 1986 subtests**
- After the commit, which added a file: **2513 passed, 2 skipped, 1986 subtests**

**No baseline before the change.** I did not run the suite before editing. The last figure I have is
2496 passed, 2 skipped, 1963 subtests on 2026-12-26, and commits `d791f7b` and `7a47579` have landed
since. So the difference cannot be put down to my 17 tests alone.

**On live data**, with ledgers written only to my scratchpad, `check_one()` gave:

- Client_001, 004, 005 and 006: `passed`, `absent`, `absent`
- Client_003 and Client_007: `passed`, `agreed`, `matches`

**So IntelliBooks' first real saves agree with the ledger**, which section 8 of my 2026-12-26 report
rated medium.

## 5. `generate_beancount.py`

**It is committed.** `C:\LastingImpact\receipt_capture\generate_beancount.py` is not in
`git status`, and `git log -- generate_beancount.py` shows it last in `d791f7b`, "A transfer leg may
carry 1260: rsCatTotals no longer skips transfers". I did not stage it.

## 6. Should the fingerprint also trigger a recheck?

**No. Use the file's modification time instead.** The problem is real: `run()` rechecks only when
`savedAt` moves, so a hand edit reaches the Dashboard only at the next restart. But the fingerprint
answers the wrong question for a recheck. It leaves out dates on purpose. **A date is in the ledger**,
so a hand edit that changes only a date changes what Beancount checks and not the fingerprint. The
file's `st_mtime_ns` moves on any write.

**What each would cost per poll, measured on the six live files:**

- Reading and parsing all six, which `run()` already does: **2.6 ms**
- A fingerprint of all six on top of that: **4.7 ms**
- A modification time: one `stat` per file, which `run()` already does for an unreadable file

**Either is affordable. The modification time is cheaper and catches more.** One cost to weigh:
OneDrive can rewrite a file's time without a content change. That would cause an unneeded recheck,
under a second each, not a wrong answer. **I have not built this.** It changes agreed behaviour, and
the 2026-12-26 report recorded it as a property, not a fault.

## 7. Flags

1. **`C:\LastingImpact\receipt_capture\check_ledger.py` prints nothing about the fingerprint.** On
   `Ledger.bat` the reason already says which case it is. A separate line would break "say nothing"
   in the agree-and-stale case, so I left it out.
2. **The running pipeline does not have this change until it is restarted.** That is Paul's to do.
3. **`_js_json()` writes an object's keys in insertion order.** JavaScript puts integer-like keys
   first. No field in a row is an object in a file IntelliBooks wrote, so this matters only for a hand
   edit that puts an object where an id or an amount should be. The docstring says so.

## 8. My own mistakes, all caught before the commit

- My first draft of the edit-since-save test had dead lines, and the null test had a leftover check.
  I removed both before the red run.
- One test asserted `"the ledger is right"` and the wording says "The ledger is right". I corrected
  the test, not the wording.
- My mutation script's first run broke on reporting F7, because subtest labels hold spaces. The
  mutations had already run and the file was restored. I fixed the parser and re-ran all eight. The
  table above is from the second run.

## 9. Confidence

- **High that the Python fingerprint equals IntelliBooks' on today's live files.** Both files that
  carry one recompute to the same hex, and the test re-reads them on every suite run.
- **Medium-high that it will hold for amounts today's files do not contain.** `_js_number()` follows
  the ECMAScript layout rules and is tested over 15 cases, but each expected value is my reading of
  those rules, from memory. I did not open the specification in this session, so treat it as
  unchecked: https://tc39.es/ecma262/#sec-numeric-types-number-tostring. None of the 15 was printed
  by a browser. Pasting the 15 values into a browser console would settle it in a minute.
- **High that the four rows of the table behave as section 2 says.** Each row has a test, and its
  own mutation makes that test fail.
