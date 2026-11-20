# Report: the three flags on `generate_beancount.py`, the capital account, and the commit

Written 2026-11-19 at 21:05 GMT by Claude Code, from
`PROMPT_claude_code_2026-11-19_the_three_flags_and_the_commit.md`. Clock read with `date` in the
shell, which prints `GMTST`, so Europe/London. Nothing is marked in `2026-07-25_BUILD_STATUS.md`.
Nothing was written under `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\`.

## 0. My mistake that this brief corrects

**My flag 3 of today was wrong.** I said a transfer would make the two trial balances disagree on
Uncategorised by the size of every transfer. I reasoned about one leg and not the pair. The two legs'
empty-category lines are equal and opposite, so their `9995` postings cancel, as the consultant
session found. The test `test_a_transfer_with_one_uncategorised_line_is_generated_and_nets_to_nil`
now proves it on a two-leg transfer.

## 1. The enumeration, from the six live books files, read-only

Read by `scratchpad\enum3.py`, printed whole:

```
files: 6

== Client_001-books.json client_id=Client_001 chartSource='SALE_OF_SERVICES.csv' vatRegistered='<absent>' transactions=1
  accounts:
    id='a1' name='Bank current' type='bank' code=None
  categories with 'capital' in name, or code 3xxx:
    3150 'Capital account brought forward' type='equity' status='active'
    3200 'Capital introduced' type='equity' status='active'
    3210 'Drawings' type='equity' status='active'
    3240 'Taxation paid from capital' type='equity' status='active'
  transferId transactions: 0

== Client_003-books.json client_id=Client_003 chartSource='SALE_OF_SERVICES_LTD.csv' vatRegistered='<absent>' transactions=0
  accounts:
    id='a1' name='Bank current' type='bank' code=None
  categories with 'capital' in name, or code 3xxx:
    1109 'Called up share capital not paid' type='assets' status='active'
    3000 'Ordinary share capital' type='equity' status='active'
    3100 'Profit and loss account' type='equity' status='active'
    3110 'Dividends paid' type='equity' status='active'
  transferId transactions: 0

== Client_004-books.json client_id=Client_004 chartSource='PHV_DRIVER.csv' vatRegistered='<absent>' transactions=32
  accounts:
    id='a1' name='Bank current' type='bank' code='1200'
    id='amttzfqds' name='Personal (notional)' type='personal' code='1200'
  categories with 'capital' in name, or code 3xxx:
    3150 'Capital account brought forward' type='equity' status='active'
    3200 'Capital introduced' type='equity' status='active'
    3210 'Drawings' type='equity' status='active'
    3240 'Taxation paid from capital' type='equity' status='active'
  transferId transactions: 0

== Client_005-books.json client_id=Client_005 chartSource='SALE_OF_SERVICES_PARTNERSHIP.csv' vatRegistered='<absent>' transactions=0
  accounts:
    id='a1' name='Bank current' type='bank' code=None
  categories with 'capital' in name, or code 3xxx:
    3150 'Capital account brought forward' type='equity' status='active'
    3200 'Capital introduced - Partner 1' type='equity' status='active'
    3201 'Capital introduced - Partner 2' type='equity' status='active'
    3210 'Drawings - Partner 1' type='equity' status='active'
    3211 'Drawings - Partner 2' type='equity' status='active'
    3230 'Current accounts brought forward' type='equity' status='active'
    3231 'Transfer to or from current accounts' type='equity' status='active'
    3232 'Transfer to or from capital accounts' type='equity' status='active'
    3240 'Taxation paid from capital' type='equity' status='active'
  transferId transactions: 0

== Client_006-books.json client_id=Client_006 chartSource='PHV_DRIVER.csv' vatRegistered='<absent>' transactions=1
  accounts:
    id='amucxdclb' name='Starling' type='bank' code='1200'
  categories with 'capital' in name, or code 3xxx:
    3150 'Capital account brought forward' type='equity' status='active'
    3200 'Capital introduced' type='equity' status='active'
    3210 'Drawings' type='equity' status='active'
    3240 'Taxation paid from capital' type='equity' status='active'
  transferId transactions: 0

== Client_007-books.json client_id=Client_007 chartSource='PHV_DRIVER.csv' vatRegistered='<absent>' transactions=2
  accounts:
    id='a1' name='Bank current' type='bank' code=None
    id='amwlw80f0' name='Personal (notional)' type='personal' code=None
  categories with 'capital' in name, or code 3xxx:
    3150 'Capital account brought forward' type='equity' status='active'
    3200 'Capital introduced' type='equity' status='active'
    3210 'Drawings' type='equity' status='active'
    3240 'Taxation paid from capital' type='equity' status='active'
  transferId transactions: 0
```

- **Transactions carrying a `transferId`: 0** across the six files (part 1's figure).
- **Money accounts: 8.** Six `bank`, two `personal`. The two `personal` ones are Client_004
  `amttzfqds` and Client_007 `amwlw80f0`, both named `Personal (notional)` (part 3's figure).
- **`vatRegistered`: absent on all six.** None has been saved since `saveAll()` started stamping it,
  so today every file still carries `vat_treatment`.

## 2. What changed in `generate_beancount.py`

**Part 1, transfers.** A transaction carrying a `transferId` is now generated when its category side
is one line whose `category` is `""`. It is refused, naming the transaction and the codes, when a
category line on it carries a code. It is also refused when it has other than one uncategorised line,
because the brief's acceptance names "a single line". That second refusal is my reading; no live
transaction reaches it.

**Part 2, `either`.** The mapping is deleted from `ROOTS`. A `type` of `either` now meets the
existing refusal for any type that maps to no root. **The test that asserted the old rule was
`test_an_either_account_is_under_assets`.** It is replaced by `test_an_either_type_is_refused`. The
`1900` in the test chart is now `assets`, the type the books actually hold, and
`test_roots_follow_the_type` asserts that.

**Part 3, the personal account.** A money account whose `type` is `personal` is written as
`Equity:<code>-<Name>:<AccountName>` under the client's capital introduced account. Both names are
slugged by `component()`. Live result for Client_004 and Client_007:
`Equity:3200-CapitalIntroduced:PersonalNotional`.

- **How the capital introduced account is found.** By code, in the block 3200 to 3209. I did not
  match on the name. The block is the one `applyPartnerBlocks()` in
  `IntelliBooks-Desktop-v3.html` reserves: 3200 for a sole trader, 3200+n per partner. Read from that
  function's code and comment.
- **How a personal account is recognised.** By `type === "personal"`, which is what
  `getNotionalAccount()` in the same file looks for.
- **Refusals.** None in the block: "`<client>` has a Personal (notional) account and its categories
  hold no capital introduced account". More than one: "... more than one capital introduced account,
  3200, 3201, as a partnership's do. Not guessed".
- **A choice I made, flagged for you to confirm.** The refusal fires only when a personal account is
  **posted to**. A file with no personal account is generated whatever its capital accounts. So
  Client_003 (none in the block) and Client_005 (3200 and 3201) both generate today, because neither
  has a personal account. The generator already opens only the accounts a posting uses, and nothing
  needs a parent until a personal account is used. If you meant the refusal to fire on the chart
  alone, it is a one-line change.

**Part 4, VAT.** `vatRegistered` false leaves `vat_treatment` off every `open`. True writes it, and so
does absent: the code tests `is not False`. `sa103f_box` and `mtd_category` are written in every case.

The module docstring is updated to match. The `either` sentence is struck rather than deleted.

## 3. Part 5, the dependencies

Added to `requirements-dev.txt`:

```
beancount==3.2.3
click==8.5.1
python-dateutil==4.0.0
regex==2026.11.19
```

`pip show` says the only package requiring each of `click`, `python-dateutil` and `regex` is
`beancount`, so these are the three it brought in. `python-dateutil` requires `tzdata`, which
`requirements.txt` already carries.

## 4. Red before green

I first ran the edited `tests\test_beancount_generator.py` against the unchanged generator:
**10 failed, 15 passed**. Each failure was for the reason expected:

- `either` not refused ("DID NOT RAISE");
- the personal account still at `Assets:PersonalNotional` (`KeyError`, three tests);
- no refusal for none or two capital accounts;
- a transfer leg refused with the old message;
- the coded-transfer message not naming the codes;
- `vat_treatment` still present with `vatRegistered` false.

**Two new tests pass against the old code, and that is correct.** They protect behaviour that must
not change:

- `test_no_capital_account_is_needed_where_the_personal_account_is_not_posted_to`;
- `test_vat_treatment_is_written_when_registered_and_when_the_flag_is_absent`.

The mutations below show they discriminate.

After the change: **25 passed**.

## 5. Mutations

Each one ran through `tests\mutation_harness.py` against the whole suite. Each was anchored once,
printed its own diff, and was restored byte for byte. Script: `scratchpad\mutate_flags.py`. Every
failure came from `tests\test_beancount_generator.py` and no other file.

| Mutation | Tests that caught it |
|---|---|
| P1a, transfers refused again | `..._transfer_with_one_uncategorised_line_...`, `..._transfer_carrying_a_coded_category_line_...` (2) |
| P1b, coded-line refusal removed | `..._transfer_carrying_a_coded_category_line_...` (1) |
| P2, `either` restored to Assets | `test_an_either_type_is_refused` (1) |
| P3a, personal account left under Assets | `..._transfer_with_one_uncategorised_line_...`, `test_every_line_is_negated_...`, `test_open_carries_...`, `test_the_parent_is_named_...`, `test_the_personal_account_sits_...` (5) |
| P3b, two capital accounts not refused | `..._with_two_capital_introduced_accounts_is_refused` (1) |
| P3c, no capital account answered with a made-up 3200 | `..._with_no_capital_introduced_account_is_refused` (1) |
| P4a, `vatRegistered` false ignored | `test_vat_treatment_is_left_off_...` (1) |
| P4b, absent read as false | `test_open_carries_...`, `test_vat_treatment_is_written_when_registered_and_when_the_flag_is_absent` (2) |

**P1a was caught by the coded-line test as well**, and only because its replacement message
`"transfer"` does not name the codes. The test that proves an uncategorised leg is accepted is the
other one.

## 6. On the six live books, read-only

I ran on a fresh copy taken at about 20:50. Afterwards the live files' sha256 equalled the copy's on
all six, so nothing changed under the run. The generator wrote six files.

- **`bean-check.exe`:** exit 0 on each of the six.
- **Postings total:** nil in every file.
- **Trial balance against IntelliBooks'.** IntelliBooks' figures were taken through `reports.mjs`'s
  PRELUDE and the app's reports block. The comparison maps each row independently of the generator.
  I changed it in one way only: an account row of type `personal` is looked for under `Equity:` by its
  last component. Result: **every account agrees**. The two rows that moved:

```
Client_004  1200-2 Personal (notional)   -75.00   Equity:3200-CapitalIntroduced:PersonalNotional   -75.00  same
Client_007  Personal (notional)         -100.68   Equity:3200-CapitalIntroduced:PersonalNotional  -100.68  same
```

- **`vat_treatment`:** present in Client_004's file 10 times and Client_007's 3 times, as expected
  while the flag is absent.

## 7. Flags

1. **Client_004's Personal (notional) account carries `code: '1200'`, the bank's code.** IntelliBooks
   labels it `1200-2` in the trial balance, and before part 3 the generator would have named it
   `Assets:1200-PersonalNotional`. The generator now ignores a personal account's code, so the output
   is right. The books record is still odd. **Recommendation: remove `code` from that account in
   Client_004's books.** It is books data and Desktop's to change. The code that set it is unchecked.
2. **The refusal scope in part 3** (section 2) is my choice. Please confirm it.
3. **The spent briefs of today stay in the root, untracked**: the migration brief, the generator brief
   and this one. Per the "spent files leave the root" rule they belong in `archive\`. They are
   untracked, so this is a plain move, not `git mv`. I can do it if you say so.
4. **The stage D migration is still uncommitted**: `migrate_2026_11_19_books_to_lines.py`,
   `tests\test_books_lines_migration.py`, its report, and the allowed-set line in
   `tests\test_statement_client_copy.py`. This brief asks me to commit parts 1 to 5, so they are not
   in this commit. **Recommendation: commit them as a second commit straight after this one.** You
   have already run the migration on the live books, so the script is history worth keeping. I can do
   it on your yes.

## 8. My mistakes this time

- **Flag 3 of the earlier report was wrong** (section 0).
- **I passed `tb_from_app.mjs` an argument it does not take, twice.** First the same stray
  `--out-file-ignored` I recorded this afternoon, then `-o`. Both failed loudly, on a missing file, and
  wrote nothing. The third run redirected stdout.

## 9. Suite and commit

- **Before the commit:** `2033 passed, 2 skipped, 1668 subtests passed in 149.74s`.
- **After the commit `70ff789`: 1 failed, 2032 passed, 2 skipped, 1669 subtests.** This is the
  case the brief predicts. `tests\test_sector_name.py::TheSourceTest::test_tests_never_say_the_old_names`
  sweeps git-tracked test files for the old word `trade`. It found
  `(135, 'Trade creditors')` in `tests\test_beancount_generator.py`: a liabilities account name in
  one of my fixtures.
  - **The fault is mine, from stage E this afternoon.** The line was in the test file from the
    start. The file was untracked, so the guard could not see it until it was committed, and both
    my earlier green runs were the weaker claim.
  - **The fix is to my fixture only:** `2109 Accruals` replaces `2100 Trade creditors`. The
    assertion still checks the Liabilities root.
  - **The guard is right to be strict, but its word list catches a real chart name.** `Trade
    creditors` is an ordinary account name and would trip it anywhere in a tracked test. I have not
    changed the guard, which is not mine to change. I mention it in case a later test needs that
    name.
  - **The fixture fix is committed separately,** with this addendum.
- **After the second commit `2e1f58f`: `2033 passed, 2 skipped, 1669 subtests passed in 125.80s`.**
  This is the run that counts. The change to this line adds no file, so no further run is needed.

The commit is made with explicit paths, because the index already holds a staged rename,
`2026-11-14_HANDOVER_consultant_session.md -> archive/...`, that is not mine. Committing by path
leaves it staged and out of this commit.

## Confidence

**High that the generated files match IntelliBooks' trial balance today.** I compared every account
against the app's own report, and `bean-check` passed every file.

**High that each of the four changes is pinned by a test.** Each has a mutation that fails only the
tests named for it.

**Medium on the transfer path in live use.** No live book has a transfer, so it is proved only on
the made-up two-leg pair in the tests.
