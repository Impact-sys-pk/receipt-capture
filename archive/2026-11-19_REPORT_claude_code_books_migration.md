# Report: the books migration to the lines shape, stage D

Written 2026-11-19 at 18:20 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md`, after reading
`2026-11-19_NOTE_ledger_decisions.md`. The clock was read in Git Bash, which prints `GMTST`, Windows'
"GMT Standard Time" with the spaces stripped, so it is Europe/London and needs no conversion.

**Nothing under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\` was written.** The six live
books files have the same md5 at the end as at the start, and no `.bak-before-lines-migration` exists
in `IntelliBooks\Books\`. Everything was proved on copies in the session scratchpad.

**The suite is red by one test, and the cause is my new file.** See flag 1. It needs a one-line
decision from Paul or the consultant session.

---

## 1. What was written

| File | What |
|---|---|
| `migrate_2026_11_19_books_to_lines.py` | The migration. Repository root, beside the other `migrate_*` scripts |
| `tests/test_books_lines_migration.py` | 21 tests |

**How Paul runs it, once the report is verified.** Close IntelliBooks Desktop first. Then from the
repository root:

```
.\.venv\Scripts\python.exe migrate_2026_11_19_books_to_lines.py "C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books" --client Client_004 --client Client_007
```

That is a dry run and prints what it would do. Add `--write` to the end to write.

**Choices the brief did not make, so they can be checked rather than found:**

- **A dry run is the default and `--write` is required**, the same as `migrate_2026_11_17_sector.py`.
- **The clients must be named with `--client`, or `--all` given.** Decision 3 is Client_004 and
  Client_007 only, and a folder argument alone would have converted Client_001 as well. `--all` exists
  for rehearsing on copies.
- **A file whose `.bak-before-lines-migration` already exists is refused**, so a second run on a
  half-changed file can never overwrite the first original.
- **A shape the brief does not describe refuses the whole file**: a transaction with no `accountId`,
  or a line that is neither a category nor money. No live file holds either.
- **The generated lines carry `vat: null` and `vatRate: "Auto"`**, which is what the app's own writer,
  `rebuildTxLines()` in `IntelliBooks-Desktop-v3.html`, writes. The brief's worked example shows
  `vat: null` and no `vatRate`. A line built from a header category carries the header's `vat` and
  `vatRate`, as `setTxMoney()` does.
- **The file is written to a temporary name beside it and swapped in with `os.replace()`**, then read
  back, compared with what was meant to be written, and migrated again in memory to prove nothing is
  left in the old shape.
- **Output is `JSON.stringify` shape**: no spacing, UTF-8 as is, whole pounds as integers, never `-0`.
  Every one of the six live files round-trips through the script's serialiser byte for byte, checked
  before any conversion, so nothing outside the converted transactions can change on a write.

## 2. The counts, enumerated, beside the brief's

Read from the live files, read-only, with a script that classifies each transaction.

| Client | Transactions | With lines | Header category | Neither | Brief said |
|---|---|---|---|---|---|
| Client_001 | 1 | 0 | 1 | 0 | agrees |
| Client_003 | 0 | 0 | 0 | 0 | agrees |
| Client_004 | 32 | 2 | 6 | 24 | agrees |
| Client_005 | 0 | 0 | 0 | 0 | agrees |
| Client_006 | **2** | 0 | **1** | **1** | **disagrees: brief says 0, 0, 0, 0** |
| Client_007 | 2 | 2 | 0 | 0 | agrees |

**Client_006 disagrees.** It holds two transactions, both flagged `openingBalance`, both in the old
one-posting-per-transaction shape. The file was last written at 17:14 on 2026-11-19, which may be
after the consultant session's count. The script skips both and reports them; see flag 2.

No file holds a transfer, a transaction already carrying a money line, or a transaction with lines
and a header category at once.

## 3. The tests, red before green

**Red**, before the script existed:

```
E   FileNotFoundError: [Errno 2] No such file or directory: 'C:\\LastingImpact\\receipt_capture\\migrate_2026_11_19_books_to_lines.py'
21 errors in 0.43s
```

**That red proves only that the script was absent**, which is the weak kind. The mutations in section
4 are what show the tests discriminate.

**Green:**

```
21 passed in 0.27s
```

The 21 cover: the brief's worked example line for line; the money line's sign both ways; a header
category becoming a line with its `vat` and `vatRate`; the explicit uncategorised line; a partial
split's remainder; every converted transaction summing to nil; the three header fields gone; other
header keys surviving; an already converted transaction left exactly; openings in both shapes; the
balance assertion; number format; and at file level, backup byte-identical, other top-level keys
untouched, second run changes nothing, dry run writes nothing, an unbalanced transaction refuses the
whole file and writes nothing, an existing backup never overwritten, an unknown shape refused, an
empty file not rewritten, and client selection.

## 4. The mutations

Run with `tests/mutation_harness.py` against the whole suite, each from a pristine copy, each printing
its diff and restoring byte for byte. **The script has its own sum assertion**, which catches
mutations 1 and 2 by itself. So 1 and 2 were also run with that assertion disabled, as 1b and 2b, to
show the tests catch them without it.

| Mutation | Diff | Caught by, in `tests/test_books_lines_migration.py` |
|---|---|---|
| 1, no remainder line | `new.append({"category": "", ...})` to `pass` | 8: file converted, second run, amounts format, old opening, every sums to nil, header fields removed, partial split, uncategorised line |
| 1b, as 1 and no assertion | the same, and `if total != 0:` to `if False:` | 7: file converted, amounts format, unbalanced refuses file, every sums to nil, partial split, balance assertion, uncategorised line |
| 2, money line same sign | `r2(-a)` to `r2(a)` | 14: every test that converts a transaction |
| 2b, as 2 and no assertion | the same, and the assertion off | 9: file converted, amounts format, unbalanced refuses file, every sums to nil, opposite sign, partial split, balance assertion, worked example, uncategorised line |
| 3, header fields left | the two lines skipping `amount`, `accountId`, `category` removed | 2: file converted, header fields removed |

Each mutation changed one place (two for 1b and 2b, by design), and the diffs printed confirm it.

**One test outside my file failed under every mutation**:
`tests/test_statement_client_copy.py::NothingWritesAJsonBesideAFileUnderClientsTest::test_the_set_of_json_sidecar_compositions_is_the_allowed_set`.
It fails identically on the unmutated tree, so it is not caught by any mutation; it is flag 1. **No
other test anywhere in the suite moved under any mutation.** Full lines from the harness: 9 failed
(mutation 1), 8 (1b), 15 (2), 10 (2b), 3 (3), each count including that one guard.

## 5. The arithmetic harness, whole

Run from `IntelliBooks\App\` with `BOOKS_DIR` pointed at the scratch copies. `reports.mjs` was run,
not changed.

**Before conversion**, as a baseline:

```
IntelliBooks-Desktop-v3.html: 4 failure(s) across 6 client books file(s):
  Client_004-books.json: saving twice for one account and period left 3 records
  Client_004-books.json: the saved record kept 4758 as the statement balance
  Client_006-books.json: trial balance debits 109.98 credits 54.99, difference 54.99
  Client_006-books.json: balance sheet out by 54.99
```

**After conversion** of Client_001, Client_004 and Client_007, with `--all --write`:

```
IntelliBooks-Desktop-v3.html: 4 failure(s) across 6 client books file(s):
  Client_004-books.json: saving twice for one account and period left 3 records
  Client_004-books.json: the saved record kept 4758 as the statement balance
  Client_006-books.json: trial balance debits 109.98 credits 54.99, difference 54.99
  Client_006-books.json: balance sheet out by 54.99
```

**The same four, and none new.** The two Client_004 failures are the two bank reconciliation records
from 2026-09-22 that section 6 of the note already explains. The two Client_006 failures are flag 2.
**Checks eleven and twelve pass on every file**, so "both must pass on every file" holds; the harness
as a whole does not exit clean, and it did not before either.

**Check eleven tells you nothing after the conversion, so I did not rely on it.** It converts only
transactions still carrying a header `accountId`, so on a migrated file it compares the file with
itself. So I compared each original against its migrated file directly, with the app's reports block
and `reports.mjs`'s own PRELUDE, through a script in the scratchpad: the Trial Balance, Balance Sheet
and Profit and Loss as rendered text, every account balance, and the category totals.

```
Client_001 tb, bs, pl, bal:a1, cats: identical
Client_004 tb, bs, pl, bal:a1, bal:amttzfqds, cats: identical
Client_007 tb, bs, pl, bal:a1, bal:amwlw80f0, cats: identical
```

**A negative control on that comparison**: flip the sign of one money line in a throwaway copy of the
migrated Client_007, and five of the six comparisons report DIFFERS. `reports.mjs` over the same copy
fails on check twelve:

```
Client_007-books.json: transaction 2 on 2026-07-11 "Shell Co-op Harborne" has lines summing to -58.00, not nil
```

**A second run of the script over the converted copies converted nothing and wrote nothing.** Every
backup reads byte-identical to the live original. On every converted file the other top-level keys
are equal and in the same order, every existing category line is unchanged, `amount`, `accountId` and
`category` are gone from every header and every other header key is unchanged. The migrated Client_007
transaction 1 reads exactly as section 3 of the brief, plus `vatRate: "Auto"` on the money line.

## 6. Flags. Reported, not repaired

**1. The suite is red by one test, because of my new file.** Unmutated run: `1 failed, 2007 passed, 2
skipped, 1668 subtests passed`. The failure is the source guard
`test_the_set_of_json_sidecar_compositions_is_the_allowed_set`, which walks the syntax tree of every
root script for a `with_name` or `with_suffix` call whose text holds `.json`, `SUFFIX` or `SIDECAR`.
My `path.with_name(path.name + BACKUP_SUFFIX)` matched on `SUFFIX`. It writes a `.bak` copy beside a
books file under `IntelliBooks\Books\`, not a `.json`, and nothing under `Clients\`, so it is not what
the guard is there to stop, and its own message says one outside `Clients\` "is worth a look".
**Recommendation: add `"migrate_2026_11_19_books_to_lines.py::migrate_file"` to the allowed set in
that test, with a comment saying it writes the migration's backup beside a books file.** One line,
checked by running that test. I have not done it, because it edits an existing test the brief did not
name. **I did not rename the constant to get past the guard**, which would have been hiding the thing
the guard asked to be looked at.

**2. Client_006's opening position is out by 54.99, in the old shape, before and after.** Transaction
3, "Opening balance", +54.99 on `bank 1` with no category. Transaction 4, "Automatic balancing entry",
+54.99 on `Starling` **and** category `1900`. So the balancing entry moved a bank account the same way
as the opening balance rather than balancing it. The script leaves both alone, as the brief says.
Client_006 is not in Paul's migration set. **Recommendation: re-save Client_006's opening position in
Desktop**, because `obWrite()` removes every opening transaction and writes one new one in the new
shape (read at its `books.transactions=...filter(t=>!obIsOpening(t))` line). **Unchecked**: I have
not seen that screen, so which screen and which button is for the consultant session to say.

**3. The header `vat` stays beside the lines.** The brief removes `amount`, `accountId` and
`category` and says nothing of `vat`, `vatRate` or `vatRateSet`, so they stay, and the app's
`rebuildTxLines()` leaves them too. After migration a header-category transaction carries its VAT on
the header **and** on the line, and a split carries the total on the header and the parts on the
lines. That is the same fact in two places, which is what moving `category` was meant to end. It is
read: the transactions CSV export reads `t.vat` directly. **Recommendation: a decision on whether
`vat` leaves the header, with its readers moved to the lines first.** Needs the consultant session,
because the readers are in the app.

**4. `savedAt` is not moved by the migration**, because the brief says to leave every other key
untouched. Section 6 of the note says a generator reads `savedAt` to know whether a client's books
have moved. **A generator that ran before the migration would not see these files as changed.**
Nothing is built yet, so nothing is wrong today. **Recommendation: either the migration stamps
`savedAt`, or the generator does not rely on it alone.** Decision for the consultant session.

**5. `Personal (notional)` is a money line in both clients.** Client_004's carries code `1200`, so the
Trial Balance prints `1200-2 Personal (notional)` beside `1200-1 Bank current`; Client_007's carries
no code. The migration keeps each `accountId` as it is, so it pre-empts nothing in decision 4, which
is still open.

**6. Check eleven's own converter differs from the script in two small ways.** It sets the header
`category` to `""` rather than removing it, and its built line takes `vatRate` from the header without
defaulting to `"Auto"`. Neither changes any figure, and the comparison in section 5 does not use it.
Noted so that nobody reads check eleven as a specification of the migrated shape.

**7. Transfers.** No live file holds one. On a transfer leg the script writes an empty-category line
for the whole amount, which is what the app's `setTxMoney()` writes too, and `rsCatTotals()` skips any
transaction with a `transferId`, so it does not reach the Uncategorised row. Not tested against a real
transfer, because there is none to test.

## 7. My mistakes

- **The red run proved only that the script was absent.** Said in section 3; the mutations carry the
  weight.
- **The first version of the report comparison script failed to run**, because a doubled backslash in
  a regular expression was collapsed to one on the way into the file. Replaced with `indexOf`. It
  failed loudly, so no result came from the broken version.
- **I nearly took check eleven's pass after conversion as evidence.** It cannot fail on a migrated
  file, as section 5 explains, which is why the direct comparison and its negative control were added.

## 8. Not done, as the brief says

The live books were not touched. `IntelliBooks-Desktop-v3.html`, `reports.mjs` and `guards.mjs` were
not changed. `2026-07-25_BUILD_STATUS.md` was not touched. No opening balance transaction was
converted. Nothing was committed.

## 9. Suggested commit, for after flag 1 is settled

```
feat(books): migrate the money side of each transaction into lines

Stage D. The header amount and accountId become a money line, an uncategorised
remainder becomes an explicit line, and every transaction's lines sum to nil.
Dry run by default; refuses a file rather than half-writing it.
Files: migrate_2026_11_19_books_to_lines.py, tests/test_books_lines_migration.py,
2026-11-19_REPORT_claude_code_books_migration.md
Suggested branch: feat/console-phase0 (current)
```

**Confidence: high that the script converts Client_004 and Client_007 correctly**, because the
converted copies render identical reports to the originals, sum to nil on every transaction, and a
deliberate fault in the output is caught by both the comparison and `reports.mjs`. **Medium that it
is right for shapes not in today's files**, transfers in particular, because those rest on the unit
tests and on reading `setTxMoney()`, not on real data.
