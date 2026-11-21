# Report: the generated ledger tells Fava which way up the signs go

Written 2026-11-21 at 10:58 GMT by Claude Code, clock read in the session writing it. Git Bash
printed `GMTST`, which is GMT Standard Time, so the shell's local time is Europe/London.

Brief: `PROMPT_claude_code_2026-11-21_the_ledger_tells_fava_the_signs.md`.

~~**Not committed and not pushed.** The brief does not say `AUTOMATIC task`.~~ **Committed on
Paul's approval at 11:04 GMT on 2026-11-21, in the commit that adds this report. Not pushed.**
**The change was live before that**, because Paul's pipeline runs from this working tree: see
section 4. Nothing in
`2026-07-25_BUILD_STATUS.md` was touched.

---

## 1. The answer to the brief's question: does `C:\IntelliBooks\ledger\` need regenerating?

**No. It has already happened, and every file there carries the directive today.** At 10:52:42
GMT Paul restarted the pipeline with Ledger check On: `ledger_check` is `true` in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json` and
`INTELLIBILLS_LEDGER_DIR=C:\IntelliBooks\ledger` is now in `C:\LastingImpact\receipt_capture\.env`,
both read 10:55. The first run of a pipeline start checks every client, so that run wrote all six
ledgers, using the generator as it stood on disk, which already held this change.

Read on 2026-11-21 at 10:55:

- `C:\IntelliBooks\ledger\` holds six files, `Client_001` to `Client_007` less `002`, all
  written between 10:52:42.89 and 10:52:43.06. **Not one file, as the brief says.**
- Each holds the directive once, counted with `grep -c`.
- Each is byte-identical, by md5, to the file the final code writes into my scratch folder.
- `OneDrive...\Intellibills\ledger-check.json`, written 10:52:43, records all six `passed`.
- `C:\Intellibills\logs\run.log`: `receipt capture started` at 10:52:42,005, the uncommitted-changes
  warning at 10:52:42,154 naming `pipeline_version=9426d43`, and `run complete` at 10:52:43,077.

**What regenerates a ledger in general.** Three things, and nothing else:

1. A pipeline start, which checks every client on its first run.
2. A save of a client's books, which the next five-minute run picks up for that client.
3. `Ledger.bat`, which regenerates the open client each time it is pressed.

**A ledger written before this change would keep showing the old signs until one of the three
reached it.** None is left on Paul's machine.

## 2. What was built

| File | Change |
|---|---|
| `generate_beancount.py` | Every generated file carries `custom "fava-option" "invert-income-liabilities-equity" "true"`. Two module constants, `FAVA_INVERT_OPTION` and `EMPTY_LEDGER_OPTION_DATE`, and a paragraph in the docstring under Signs. No posting changes. |
| `tests\test_beancount_generator.py` | Three tests: the option is there once with string values, it is dated with the opens and adds no year, and an empty client carries it and still loads. |
| `tests\test_ledger_check.py` | One test, two subtests: `check_one()` passes, with no reason, a ledger with income and one with expenses only, and each written file holds the line. |

## 3. The date, and why

**The directive is dated the same day as the `open` entries, the day before the earliest
transaction.** For a client with no transactions there are no opens, and it is dated
`1970-01-01`.

**Why not any fixed date.** Fava reads every `fava-option` entry whatever its date. Fava 1.31's
`load_file()` passes `all_entries_by_type.Custom` to `parse_options()`, before any time filter, in
`C:\IntelliBooks\Fava\fava-venv\Lib\site-packages\fava\core\__init__.py`. So any valid date works
for the option itself. **But Fava's year menu is built from every entry, custom ones included**:
`get_active_years(all_entries, ...)` in `fava\core\attributes.py`. Measured: the control ledger with
the directive dated 1970-01-01 rendered correctly and reported `"years":["2026","1970"]`. Dated with
the opens it reported `["2026"]`. The opens are already in the file, so that date adds no year.

**Why not today's date for an empty client.** It would make the file depend on when it was
generated rather than on the books alone. An empty ledger shows nothing in Fava either way, and its
first transaction moves the directive onto the opens date. The cost is that Fava's year menu lists
1970 for a client with no transactions. Say if you would rather the directive were left off an
empty ledger.

**It changes nothing the ledger means.** A `custom` entry is not a transaction and carries no
postings, so no balance moves. The existing sign tests, such as
`test_money_in_is_a_debit_to_the_bank_and_a_credit_to_income`, pass unchanged.

## 4. The change reached Paul's pipeline before it was committed, and that was my doing

**I edited `generate_beancount.py` in the working tree the live pipeline runs from**, and Paul's
restart at 10:52:42 loaded it. It was the finished version: the six live files match the final code
byte for byte. My mutation harness only started writing mutated copies after 10:52:43, which is
after that import, and Python imports a module once per process.

**What is wrong as a result.** `run.log` and every result from that start carry
`pipeline_version=9426d43`, which does not describe the code that ran. `CLAUDE.md` says to commit
before a run whose version matters. **The fix is to commit this change now.** The version will
describe the code from the next pipeline start onwards; the 10:52 start cannot be relabelled.

## 5. Evidence

**Red.** Before the change, 5 failed:

```
AssertionError: []                     (no fava-option entry)
assert set() == {datetime.date(2026, 4, 30)}
AttributeError: module 'generate_beancount' has no attribute 'EMPTY_LEDGER_OPTION_DATE'
AssertionError: 'custom "fava-option" "invert-income-liabilities-equity" "true"' not found in ...  (twice, both check_one() subtests)
```

**Mutations**, each anchored once, diff printed, pristine bytes restored and compared. Harness:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2fb0a8a1-4a00-407d-9438-b324fbece5c1\scratchpad\mutate_fava.py`.

| # | Mutation | Caught by |
|---|---|---|
| F1 | the line not written when there are transactions | `test_the_ledger_tells_fava_...`, `test_the_option_is_dated_with_the_opens_...`, and both `check_one()` subtests |
| F2 | value `TRUE`, a Beancount boolean, not the string `"true"` | `test_the_ledger_tells_fava_...`, and both subtests |
| F3 | option name `invert-income` | `test_the_ledger_tells_fava_...`, and both subtests |
| F4 | dated 1970-01-01 whatever the transactions | `test_the_option_is_dated_with_the_opens_so_it_adds_no_year` |
| F5 | an empty client gets no line | `test_an_empty_client_carries_the_option_and_still_loads` |

F2 matters most. Beancount loads `TRUE` without complaint, so `bean-check` would pass it, but
Fava's `parse_option_custom_entry()` refuses any value that is not a string. Only the test catches
it.

**`check_one()`.** Passes, reason `None`, for a ledger with income and for one with expenses only
(97.48 to 9995), `TheFavaOptionPassesTheCheckTest`. On the live books, the six were checked into my
scratch folder through `check_ledger.check()`, and all six passed.

**`bean-check`**, `.venv\Scripts\bean-check.exe` from Beancount 3.2.3, the version in Fava's
virtual environment too, run on each of the six generated files: exit 0 each, no output.

**Fava itself.** Fava 1.31 from `C:\IntelliBooks\Fava\fava-venv\Scripts\fava.exe`, served on
127.0.0.1:5099, a port Paul's Fava does not use. The Income Statement was rendered in headless Edge
with a throwaway profile in my scratchpad, and the rendered page text was read. **These are what
the page shows, not what the API returns**: the API returns income un-inverted, and the page's own
script flips Income, Liabilities, Equity and Net Profit when the option is on, which I read in
`fava\static\app.js` (`invert_account`). Driver: `...\scratchpad\fava_render.py`.

| Ledger | Income | Net Profit | Expenses | Option read by Fava |
|---|---|---|---|---|
| Control, income 300 and expenses 100, no directive | −300.00 | −200.00 | 100.00 | false |
| The same with the directive | 300.00 | 200.00 | 100.00 | true |
| Generated `Client_007`, directive line removed | (none) | **97.48** | 97.48 | false |
| **Generated `Client_007`, as written** | (none) | **−97.48** | 97.48 | true |
| **Generated `Client_004`, as written** | **1320.00** | **1040.06** | 279.94 | true |

The third row reproduces what Paul reported. The last two are the fix: a loss shows as a negative
profit, and `Client_004`'s profit is its income less its expenses, 1320.00 − 279.94 = 1040.06. Every
generated ledger rendered with `"errors":[]` and `"years":["2026"]`.

**OneDrive unchanged.** The 38 files in `OneDrive...\IntelliBooks\Books\`, the 14 in
`OneDrive...\IntelliBooks\Charts\` and the existence of `OneDrive...\Intellibills\ledger-check.json`
were hashed before and after my live run and were identical. **Fava was run against
`C:\IntelliBooks\ledger\Client_007.beancount` once, read only**; its modification time is still
10:52:42.

**Suite**, `.\.venv\Scripts\python.exe -m pytest -q`:

| When | Result |
|---|---|
| Before, generator untouched | 2107 passed, 2 skipped, 1703 subtests |
| After | **2111 passed, 2 skipped, 1705 subtests.** The 4 and the 2 are exactly the new ones. |

No production file was added, so the git-tracked sweeps see the same set before and after a commit.

## 6. My mistakes

1. **I let an uncommitted change reach the live pipeline.** Section 4.
2. **I wrote a test that could not fail.** `test_the_option_changes_no_posting` compared the file
   with and without the directive line. It could fail only if that line held a posting, and a
   wrong fix that flips income postings would have passed it. Removed before the mutations;
   existing sign tests already cover that risk.
3. **My first render of `C:\IntelliBooks\ledger\Client_007.beancount` was meant as the "before"
   picture and was not.** I took the brief's description of that folder as current. The file had
   been regenerated with the new code about a minute earlier, which I found by reading its time and
   contents afterwards. The before picture in the table is a copy with the line removed.
4. **My first Fava driver filtered its output and hid the income figure.** Fava prints minus as
   U+2212, which my pattern did not match. The driver now prints every line.
5. **I prefixed two `md5sum` commands with `cd`**, which `CLAUDE.md` asks me not to do. Both ran
   read-only.

## 7. Flags

1. **The brief named no file for this report.** I followed the pattern.
2. **The brief's picture of `C:\IntelliBooks\ledger\` was out of date by 10:52**, through no fault
   of the brief: Paul restarted the pipeline with Ledger check On after it was written.
3. **Proposed commit**, for Paul's approval:

```
fix(ledger): tell Fava to show income, liabilities and equity the way up an accountant reads them

Fava 1.31 showed a loss of 97.48 as Net Profit 97.48. Every generated ledger now carries
custom "fava-option" "invert-income-liabilities-equity" "true", dated with the opens so it
adds no year to Fava's menu. No posting changes.

Files: generate_beancount.py, tests/test_beancount_generator.py, tests/test_ledger_check.py,
2026-11-21_REPORT_claude_code_the_ledger_tells_fava_the_signs.md
```

**Confidence: high that Fava now shows these ledgers the right way up**, because Fava 1.31 itself
rendered the generated `Client_007` and `Client_004` and I read the figures off the rendered page.
**High that no ledger fails a check because of it**, from `check_one()`, `bean-check` and the
pipeline's own result file. **High that the live folder needs nothing**, because I read the six
files and hashed them against the final code.
