# The Beancount generator, stage E

Written 2026-11-19 at 18:52 GMT by the consultant session, from Paul's decisions of the same day.

**Read `2026-11-19_NOTE_ledger_decisions.md` in the repository root first.** It carries the
decisions and the transaction shape. This brief does not repeat them.

**Do the one-line fix in section 7 first**, because the suite is red without it.

---

## 1. What this is for

Paul keeps the books in IntelliBooks. Beancount is a second engine that reads the same figures and
says whether they balance. It is not the store of record and never writes to the books.

The value is that it was written by somebody else. A sign error inside IntelliBooks produces a tidy
trial balance that is inside out, which is the whole reason `reports.mjs` exists. Two engines
agreeing is a stronger claim than one engine agreeing with itself.

## 2. What the script does

Reads one or more `Client_*-books.json` files and writes one `.beancount` file each.

It never writes into `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`. **Where the output
goes is an open question, so take it as an argument and default to the current folder.** Do not
invent a home for it under the practice root.

## 3. The account name

```
<Root>:<code>-<NameWithoutPunctuation>
```

The root comes from the account's `type` in the client's own `categories` array:

| type in the books | Beancount root |
|---|---|
| assets | `Assets` |
| liabilities | `Liabilities` |
| equity | `Equity` |
| income | `Income` |
| expenses | `Expenses` |
| **either** | **`Assets`**, Paul's decision 12 of 2026-11-19 |

A money account comes from the `accounts` array and goes under `Assets`, with its `code` where it
has one and its name alone where it has not.

**A Beancount account component takes letters and digits only and must start with a capital letter
or a digit.** So strip spaces and punctuation from the name and title-case it: `Fuel and oil`
becomes `FuelAndOil`, `Personal (notional)` becomes `PersonalNotional`.

**`category: ""` maps to `9995 Uncategorised`**, Paul's decisions 13 and 14 of 2026-11-19. That
account is in the master and in all eight sector charts as of today, so read its name from the
client's chart like any other rather than hardcoding the word.

## 4. The posting signs

**The books and Beancount use opposite conventions, and this is where the risk is.** In the books,
money out of a bank account is negative on its line. In Beancount an expense is positive.

**Negate every line amount.** The lines already sum to nil, so negating all of them keeps that true.
A money line of `+71.68` becomes a posting of `-71.68`, and a category line of `-64.88` becomes
`+64.88`.

**I got this wrong on my first attempt** and `bean-check` caught it: I negated the category lines
and not the money line, and every transaction failed to balance. Write the test that catches it
before you write the code.

## 5. What rides on each entry

On the `open` directive for a category account, from that account's row in the client's chart:
`sa103f_box`, `mtd_category` and `vat_treatment`, each only where the chart has one.

On the transaction: the books transaction id, and the receipt id where there is one.

Date each `open` before the earliest transaction in the file. **The books carry no opening date for
an account, so this is yours to choose; say in the report what you chose and why.**

A posted transaction takes the `*` flag and an unposted one takes `!`.

## 6. How to prove it

**Enumerate the set yourself. Take no count from this brief.** As read on 2026-11-19: the master
holds 241 accounts, of which 101 expenses, 75 assets, 30 liabilities, 21 income, 11 equity and 3
either. The six books files hold 36 transactions between them and every one is in the lines shape.

Red before green, then mutations. At least these three, because each produces a file that loads and
is wrong, or fails in a way a weaker test would miss:

1. The money line is not negated.
2. An `either` account is given a root other than `Assets`.
3. `category: ""` is dropped rather than mapped to 9995, so the transaction no longer balances.

Then, over every one of the six live books files, read-only:

- `bean-check` on each generated file: no errors.
- **The Beancount trial balance equals IntelliBooks' own, account for account.** That is the check
  that matters. `reports.mjs` in `IntelliBooks\App\` renders IntelliBooks' trial balance from the
  app's own reports block; take the figures from there rather than recomputing them yourself.
- Every file's postings total nil.

**A negative control on that comparison**: flip one sign in a generated file and show the comparison
reports a difference.

**Install Beancount into `.venv` and say which version you used.** `bean-check` is its command-line
checker.

## 7. The one-line fix, first

`tests/test_statement_client_copy.py` fails on the unmutated tree because
`migrate_2026_11_19_books_to_lines.py` matched a source guard on the word `SUFFIX`. **Paul's answer
is yes: add `"migrate_2026_11_19_books_to_lines.py::migrate_file"` to that test's allowed set, with
a comment saying it writes the migration's backup beside a books file.** Run that test alone to
check, then the whole suite.

## 8. What to report, and where

Write to `2026-11-19_REPORT_claude_code_beancount_generator.md` in the repository root.

Carry in it: the counts you enumerated beside the ones in section 6 and where they disagree; the
tests, red before green, with the failing output quoted; each mutation and which test caught it; the
trial balance comparison for all six clients, whole; the opening date you chose and why; anything
you found that this brief did not ask about, reported and not repaired; and any mistake you made,
including one you caught yourself.

## 9. What not to do

- Do not write anything under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`.
- Do not change `IntelliBooks-Desktop-v3.html`, `reports.mjs` or `guards.mjs`. Those are the
  consultant session's.
- Do not mark anything built in `2026-07-25_BUILD_STATUS.md`.
- Do not make the generator write back into the books, in any form.
