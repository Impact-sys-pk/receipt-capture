# Handover, consultant session, 2026-11-18

Written 2026-11-18 at 10:10 GMT, Cowork consultant session, at Paul's
instruction, for the session that takes over.

`2026-11-17_HANDOVER_consultant_session.md` is spent. It and
`2026-11-14_HANDOVER_consultant_session_2.md` and
`2026-11-14_HANDOVER_consultant_session_3.md` all belong in `archive\`, which
needs a `git mv` on Paul's machine. Read them only for reasoning behind
something named here.

## Read these first, in this order

1. `CLAUDE.md`, the section "How this project is worked". The traps live there
   and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`. **This is the running list**, and no
   handover carries the list.
3. `2026-07-25_BUILD_STATUS.md`, sections 16 and 17.
4. `2026-07-25_CONSOLE_DESIGN.md` when you need to know why something is as it
   is. Its amendment record is history, not direction.

## What this session is

The consultant session owns verification, `2026-07-25_CONSOLE_DESIGN.md`,
`2026-07-25_BUILD_STATUS.md`, `2026-11-14_LIST_outstanding_items.md`, the
`PROMPT_*.md` briefs, and `IntelliBooks-Desktop-v3.html`. Claude Code owns the
Python. Paul is the only channel between them and the accounting authority.

## PAUL'S LIST FORMAT. USE IT EVERY TIME

**His instruction of 2026-11-17, repeated 2026-11-18.** This is the shape the
list is shown in, whole or in part, every time. Do not reshape it, do not turn
section 4 into a queue of jobs, and do not add anything to it without his
permission. Adding a column counts as reshaping: group under headings instead.

```
## 1. Open items — one

| # | What | Who |
|---|---|---|
| 59 | ... | Paul |

## 2. Open flags — none

## 3. Parked with a stated condition — unchanged

## 4. Built, not yet seen on screen — fifteen

| # | The test |
|---|---|
| 45 | ... |

## 5. Closed — forty-five rows in the file
```

**Four sections, in that order, with the count in the heading.** The items table
is `# | What | Who`. The flags table is `Flag | What | State | Who`. Section 4 is
`# | The test`, one short line per row, and **item 45 is first**. A section with
nothing in it reads "none"; one that has not changed reads "unchanged".

## Where the build is, 2026-11-18 morning

- `feat/console-phase0` is at `b7dd500`. **No commit since 2026-11-17 13:22**,
  read from `.git\logs\HEAD`. Origin not checked from here.
- The pipeline is up on `b7dd500`, last run 2026-11-18 10:04:57 UTC, read in
  `Intellibills\pipeline-status.json`. It polls every 300 seconds.
- `IntelliBooks-Desktop-v3.html` is 674,962 bytes, written 2026-11-17 13:43.
  Its backup `.bak-before-split-buttons` is the 672,445-byte version.
- Nothing is with Claude Code. No brief is outstanding.

## What happened today: all fifteen of section 4 were tested on screen

Paul worked Client_007, Shaun Brzyski, one test at a time. **Fourteen passed.
One part passed.** Nothing has been written to the list yet; closing them is the
next session's first job, and Paul has not been asked for permission to do it.

| # | Result |
|---|---|
| 45 | Passed. One transaction, three lines, `3210 Drawings` kept its own line |
| 61 | **Part passed.** Save and Split saves then opens the split; Cancel leaves the receipt alone. **The gross refusal does not refuse.** See below |
| 55 | Passed. Apple Retail UK Limited £129.00 referred against the £50 threshold, not posted |
| 44 | Passed |
| 46 | Passed both halves, including "not recorded on this receipt" on an older record |
| 47 | Passed. `correctedGross` true and `correctedDate` false, persisted to file |
| 48 | Passed. All fourteen receipts saved through Edit Receipt carry `net` and `vat` null |
| 49 | Passed on screen: no VAT box, no Net row, no rate row. **The write half fails**, see request 2 |
| 50 | Card passed on screen. The four alerts settled by reading `cashbookCheck()`, which ends `alerts: vatClient?alerts:[]` |
| 51 | Passed. The two lists sort separately so Needs Review stays pinned as a block, blanks last inside it |
| 37 | Passed. Grouped by key, the key renders once per group in the Matches column, and the `codes differ` pill shows on `shell` |
| 54 | Passed. Refused, and `Resolutions\` stayed empty, so the supplier change did not sneak through |
| 56 | Passed. Chart reads 87 |
| 58 | Passed. Mappings stayed at 15 with no `apple retail` key and no code below 5000, and the receipt still filed |
| 60 | Passed. Capital item pill with the gross and the threshold on its tooltip |

**Where Shaun stands now**, read 2026-11-18 10:06: 49 receipts in
`Intellibills\Receipts\Client_007-receipts.json`, 2 transactions and 87
categories in `IntelliBooks\Books\Client_007-books.json`, 15 taught mappings, 1
rule, and no Needs Review rows of his own left.

## Paul's requests, collected while testing

**His own list, in his order. It is not section 4 and must not be merged into it
without his word.**

1. **Ability to reverse a Post to Cashbook.**
2. **Post to Cashbook must write no VAT for a client who is not VAT registered.**
   Paul: "it becomes a fix". The £71.68 Shell transaction carries `vat: 5.95` in
   Shaun's books. It is not the box on the window, which is correctly hidden: the
   post carries `r.vat` through to the transaction and its lines without testing
   `c.vat`. **22 of Shaun's receipts still carry a VAT figure**, so every one of
   them does this when posted. The fix is the test item 48 already uses, applied
   at the write.
3. **The Edit Receipt card should show the split.**

## Two things with Paul, neither decided

- **The gross is silently ignored.** `saveReceiptEdit()` in
  `IntelliBooks-Desktop-v3.html` reads
  `r.gross = isNaN(gross) ? rGross(r) : Math.abs(gross);`, so clearing the Gross
  box keeps the figure that was already there and the save succeeds.
  `saveAndSplitReceipt()` only stops on `false`, so the split then opens on the
  old amount, which is item 61's step 5. **This is the same fault item 54 was
  written to close, left on the field next door**, and the comment five lines
  above says so about the date. Obvious fix: refuse on an empty Gross, worded
  like the date refusal, placed with it above the write. Put to Paul 2026-11-18
  at 09:14 and again at 10:06. Not answered.
- **The Apple receipt is filed on 2025-01-06**, in the year ended 31 March 2025,
  two years back from the rest of Shaun's records. Nobody has opened
  `AM71962121.pdf` to see whether that is what it says.

## Method, and what this session got wrong today

The rules are in `CLAUDE.md`. These are the ones this session broke.

1. **A behaviour was asserted from a field name without reading the code.** All
   48 receipts read `source: desktop`, so the session told Paul that item 55
   needed a document through the capture route because Add Receipts does not
   reach the pipeline. **Paul corrected it.** Add Receipts copies the file and a
   sidecar into the pipeline's arrival folder, `worker\intake\folder_reader.py`
   reads it, and line 246 of `IntelliBooks-Desktop-v3.html` says so on screen:
   "Add Receipts sends anything else to the pipeline for processing." `source`
   records the door in, not who processed it.
2. **A folder was listed from the session's own staged copy rather than from the
   device**, and a deleted item appeared in it. Caught inside the turn. It is the
   filter-is-not-a-reader trap wearing a different coat: a staged directory is a
   snapshot and goes stale the moment anything changes.
3. **Paul's one-thing-at-a-time rule was broken twice**, once with a table and a
   question in the same reply, and once with an A-or-B question about how he
   would process Shaun's records, which was not the session's to ask.
4. **A test was written that could not be run.** Item 50's second half asks for a
   receipt whose category has no VAT treatment, and none of Shaun's 87 accounts
   lacks one. Caught by enumerating the chart before writing the step, which is
   the rule working rather than failing.

## Waiting on Paul

- The two undecided things above.
- Whether to close the fourteen in `2026-11-14_LIST_outstanding_items.md` and
  what to record against item 61.
- Whether his three requests become list items, and where.
