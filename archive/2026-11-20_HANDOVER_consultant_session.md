# Handover, consultant session, 2026-11-20

Written 2026-11-20 at 14:40 GMT, Cowork consultant session, at Paul's instruction, for the session
that takes over. **Paul's instruction: the first task is section 3, the suspense accounts in the
chart. He stopped the previous conversation mid-sentence on it.**

`2026-11-19_HANDOVER_consultant_session.md` is spent and belongs in `archive\`.

## 1. Read these first, in this order

1. `CLAUDE.md`, the section "How this project is worked". The traps live there and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`. The running list. No handover carries it.
3. `2026-07-25_CONSOLE_DESIGN.md`, **amendments 614 to 622**, which are 2026-11-19 and 2026-11-20.
   The record runs 1 to 622 with no gaps, checked programmatically on 2026-11-20.
4. `2026-07-25_BUILD_STATUS.md`, sections 16 and 17.

## 2. What this session is

Unchanged, and `CLAUDE.md` has it. The consultant session owns verification, the design document,
the build status, the outstanding items list, the `PROMPT_*.md` briefs and
`IntelliBooks-Desktop-v3.html`. Claude Code owns the Python. Paul is the only channel.

**This session had no shell on Paul's machine.** Every read was `device_stage_files` and every write
was `device_commit_files`, read back and md5 compared. **It cannot delete or rename a file on his
machine**, so a move has to go to Claude Code or to Paul. Say which you have before promising one.

## 3. FIRST TASK. The suspense accounts in the chart

**Paul's position, in his words, 2026-11-20: "All suspense accounts are balance sheet accounts",
"1900 is exclusively for opening balances", "9998 is reclassifications", and of 9996, 9997 and
9998, "strictly speaking, they are balance sheet accounts. 9999 should really be an asset."**

**He also said the name `Suspense account - balance sheet` was this project's invention rather than
his, and that the main benefit of renaming 1900 is to stop a session being confused by it.** That
claim has not been checked against `master_change_detail.csv`, and checking it is cheap.

**Read in `Chart Library\Master_COA.csv` on 2026-11-20, and these six rows are the whole of it:**

| Code | Name | type | Note it carries |
|---|---|---|---|
| 1900 | Suspense account - balance sheet | `either` | "Must be nil at each period end. 9998 is the profit and loss suspense and is a different account." |
| 9995 | Uncategorised | `expenses` | Where a transaction with no category is posted in the ledger |
| 9996 | Ask the Accountant | `expenses` | For the client's bookkeeper where the treatment is the accountant's. "As 9998." |
| 9997 | Ask the Client | `expenses` | For the accountant where information only the client has is needed. "As 9998." |
| 9998 | Reclassifications | `expenses` | "As 9999." |
| 9999 | Suspense account | `expenses` | Must be nil at each period end and at the year end |

**What follows from his position, and none of it is settled:**

- 1900's note is wrong twice: 9998 is reclassifications, not a profit and loss suspense, and the
  note does not say 1900 is opening balances only.
- 9996, 9997, 9998 and 9999 are all `expenses`, so a balance on any of them sits in the profit and
  loss. 9995 is `expenses` too and Client_004 is carrying **-3,641.79** on it today.
- **`either` is the type for an account whose side depends on the balance, and the master has
  exactly three: 1201, 1240 and 1900**, enumerated. A suspense balance can be a debit or a credit,
  so `either` rather than `assets` may be the answer to "9999 should really be an asset". **That is
  this session's suggestion and Paul has not ruled on it.**
- `parseChartCsv()` in `IntelliBooks-Desktop-v3.html` converts `either` to `assets` on import,
  Paul's ruling of 2026-09-01, so a retyped 9999 would show as an asset in IntelliBooks either way.

**The downside of renaming 1900, which Paul asked for and did not get an answer to:**

- `importChartToClient()` never updates an account already in a client's books, so all six clients
  would keep the old name indefinitely. Correcting them is a data edit across six books files, the
  same shape as the 141 VAT values corrected on 2026-11-19.
- `generate_beancount.py` builds the Beancount account name from the account's name, so a rename
  changes `Assets:1900-SuspenseAccountBalanceSheet` to something else and a ledger compared across
  the rename shows two accounts. Client_006 holds a balance on 1900.
- `mapping_coa_sage_final_accounts.csv` carries `master_code` and `master_name`, so a rename makes
  the name column stale until the next publish regenerates it. **Unchecked: whether that file is
  generated or maintained by hand.**

**Nothing has been changed in the chart.** Proposed wording for 1900's and 9998's notes was put to
Paul and he asked for the suspense question to be settled first.

## 4. What was done, 2026-11-19 evening and 2026-11-20

Every file below was written through `device_commit_files`, staged back and md5 compared, with a
`.bak-before-<change>` copy written first and proved byte-identical.

### `IntelliBooks-Desktop-v3.html`, now md5 `fc5d52c4250a1429cd15413b2031a296`

Eight changes, in order: `vatRegistered` stamped in `saveAll()`; `linkTransfer()` and
`unlinkTransfer()` clearing a leg through `setTxLines(x,[])`; the Gross refusal in
`saveReceiptEdit()`; the held opening date; the date box keeping it; no opening transaction where
every line is nil; the suspense row red on the as-at Trial Balance; the possible-transfer banner
reading `txAccountId()` and `txAmount()`; and `vat_treatments.csv` with the hardcoded treatment set
removed from `resolveTreatment()` and `autoLabel()`.

**Every one was proved the same way**: `node --check` on the whole script block with a negative
control that fails, the changed function driven directly over its cases, and `guards.mjs` twelve
passing. `reports.mjs` reports two pre-existing Client_004 bank reconciliation failures on every
run, before and after every change. **They are not from this work and `2026-11-19_HANDOVER` records
them as already inflated once.**

### The chart

- `publish_master.py`, md5 `90ae23afefb7572079e206d5f8239ee4`: generates
  `Chart Library\vat_treatments.csv` and copies it into both bundles in place of `vat_rates.csv`.
- Paul published at 13:29. `vat_treatments.csv` is 9 rows, md5 `3cfd271892d630a4fb597e7c16bb6fdf`,
  identical in all three places. All nine charts and `fallback_accounts.csv` came out
  byte-identical, so nothing else moved.

### The books files

- The 141 stale VAT values corrected in four clients on 2026-11-19.
- All six clients now carry `9995 Uncategorised`, finished by Paul on screen on 2026-11-20.
- Client_004's Personal (notional) account no longer carries the bank's code.

## 5. Open

| What | Who |
|---|---|
| The suspense accounts, section 3 | Paul |
| Item 59, the capital question, decided after seeing it work | Paul |
| Item 68, the pipeline reading `vat_treatments.csv`. Briefed as `PROMPT_claude_code_2026-11-20_the_pipeline_reads_the_treatments.md` | Claude Code |
| L9, whether the console is in scope. Parked | Paul |
| Item 66, VAT to a control account, parked with its condition | Paul |

**Item 68 is this session's own defect and it is live.** It took `vat_rates.csv` out of both bundles
at 13:29 without checking what read them: it enumerated the readers in
`IntelliBooks-Desktop-v3.html` and treated that as the set. `worker\vat_rates.py` reads the same
bundle. **Claude Code found it. The file is back in both bundles as a stop-gap**, so each bundle
holds two lists, one a subset of the other. **When Claude Code's change is committed, take
`vat_rates.csv` back out of `publish_master.py`'s bundle list and delete the two copies.** The brief
asks Claude Code to say when the pipeline is safe for that.

## 6. Mistakes this session made, disclosed

- **Removed `vat_rates.csv` from the bundles without enumerating its readers.** Section 5.
- **Told Paul to use 06/04/2026 for Shaun's opening balance without reading his year end.** It is
  31/03, so the year starts 01/04 and his own date was right.
- **Wrote a screen step that could not be followed**: typing letters into a number input, which the
  browser refuses, so nothing fired.
- **Keyed a comparison on a column named `vat_recovery`**, which does not exist. It is
  `vat_recoverability`. Wrong figures were produced and caught before they were acted on.
- **Said "97 values... total 136" without counting.** The figure is 141.
- **Called a 141-value edit to four client ledgers "correcting the words".** Paul pulled it up.
- **Put the rename of 1900 both ways in one reply.** Paul pulled it up.
- **Explained what a balance sheet suspense account is, to the accountant, from a name this project
  invented.** Paul pulled it up.
- **Said `generate_beancount.py.pristine` was left behind.** It was the mutation harness's copy seen
  mid-run in a directory listing, and the harness deletes it.
- **Asked Paul whether to close the fourteen section 4 items he had already tested.** His answer: it
  was mine to do, not to ask.

## 7. Things not to raise

- A leftover `C:\Intellibills\pipeline.lock`. Normal.
- `AGENTS.md` at the repository root. Untracked and gitignored.
- `receipt_events_INTELLITAX.ndjson` in `Intellibills\Backups\`. Paul's own history.
- The Windows scheduled task at logon. Deliberately not set.
- The two Client_004 bank reconciliation failures in `reports.mjs`. Known, pre-existing, and
  already inflated once.
- The 3211 collision. **It no longer exists**: the master holds 3200, 3210, 3230, 3231, 3232 and
  3240 in that range and no 3211, read 2026-11-20.
