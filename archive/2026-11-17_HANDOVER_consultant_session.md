# Handover, consultant session, 2026-11-17

Written 2026-11-17 at 12:50 GMT, Cowork consultant session, at Paul's
instruction, for the session that takes over.

`2026-11-14_HANDOVER_consultant_session_3.md` is spent. It carries nothing
later than 2026-11-14 and is now history rather than direction. It and
`2026-11-14_HANDOVER_consultant_session_2.md` both belong in `archive\`, which
needs a `git mv` on Paul's machine. Read either only for reasoning behind
something named here.

## Read these first, in this order

1. `CLAUDE.md`, the section "How this project is worked". The traps live there
   and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`. **This is the running list**, and no
   handover carries the list. Open items, open flags, parked, built but not seen
   on screen, closed.
3. `2026-07-25_BUILD_STATUS.md`, sections 16 and 17.
4. `2026-07-25_CONSOLE_DESIGN.md` when you need to know why something is as it
   is. Its amendment record is history, not direction. **Amendments 609 to 612
   are today's.**

## What this session is

The consultant session owns verification, `2026-07-25_CONSOLE_DESIGN.md`,
`2026-07-25_BUILD_STATUS.md`, `2026-11-14_LIST_outstanding_items.md`, the
`PROMPT_*.md` briefs, and `IntelliBooks-Desktop-v3.html`. Claude Code owns the
Python. Paul is the only channel between them and the accounting authority.

## Where the build is, 2026-11-17 midday

- `feat/console-phase0` is at `b7dd500`, local and origin the same. **Nothing is
  unpushed.**
- **Thirteen commits since 2026-11-14**, ending `b7dd500`.
- The working tree holds modified documents and 52 untracked files, reports and
  briefs among them. **No tracked Python is modified.**
- The pipeline started clean on `b7dd500` at 11:20:22 GMT, no drift message,
  read in `C:\Intellibills\logs\run.log`. It polls every 300 seconds.
- `IntelliBooks-Desktop-v3.html` is 672,445 bytes, written 2026-11-17 09:46.
  **Every edit to it is proved with `node --check` on the extracted script.**
- Nothing is with Claude Code. No brief is outstanding.

## What happened today

- **Item 40 closed.** The client's sector is called `sector` in IntelliBooks
  Desktop, the pipeline, the database and the tests. Desktop half amendment 609,
  pipeline half `b7dd500`, amendment 611. Paul ran
  `migrate_2026_11_17_sector.py` at 11:19 GMT with the pipeline stopped; backup
  `receipts-backup-20261117-111923-pre-sector.db`. Verified read-only after it
  ran: `categorisations.sector` 131 rows, `categorisations_firm_vendors.sector`
  9 rows, `idx_firm_vendor_key` on `sector, vendor_key`, no old column on either
  table.
- **Item 52 closed.** Its report was read back and verified. The consultant
  session had named the wrong brief and the wrong report in the list, and had
  raised its flag L3 without opening the files.
- **Item 53 closed without building the sweep**, Paul's decision, amendment 610.
  Its premise did not hold: what puts a review receipt on screen is the publish,
  not the Review pair, so the existing `get_unpublished_ok_receipts()` already
  covers it.
- **Item 55 moved into "Built, not yet seen on screen".**
- **Flag F5 swept**, amendment 612: the documents' present-tense text says
  `sector`. Nine files, 24 edits. Reports, briefs, handovers, dated notes and the
  amendment record were left as history.

## Open items, in Paul's order

**The order is his, 2026-11-17, and is recorded in section 4 of the list in his
own words.** Item 40 first, which is done; then Shaun's work, which is urgent;
then the rest of section 4 and whatever Shaun's work throws up; **item 59 last**.

- **Item 59**, with Paul. Only the AI layer asks whether a purchase looks
  capital, so a receipt matched by a rule or a taught mapping is never asked. Of
  131 categorisations: client 58, ai 44, unmatched 26, fuzzy_client 3. His
  decision is to leave it and decide after seeing it work.

## Built, not yet seen on screen: fifteen

**NONE OF THESE NEEDS A DECISION FROM PAUL AND NONE IS TO BE RAISED WITH HIM. He processes or reprocesses Shaun's records when he chooses, and only then does this session check which were seen on screen and which were not. Until he says he has done that, say nothing about them.**

Items 44, 45, 46, 47, 48, 49, 50, 51, 37, 54, 55, 56, 58, 60 and 61.

**How they get cleared is Paul's instruction of 2026-11-16, quoted in the list.**
He processes or reprocesses Shaun's records, then this session checks which were
seen on screen and which were not, and both sides list any issues.

**Item 55 is unlike the other thirteen in two ways**, both in its row: it shows
only if the pipeline is running `aa211c7` or later, which it now is; and it may
have nothing to show, because Claude Code's probe of 2026-11-17 found no
purchase in the live database it would call capital.

## Open flags: none

**All seven raised on 2026-11-17 were closed the same day, one at a time, on Paul's instruction. NOTHING IS RECORDED AS A FLAG WITHOUT HIS PERMISSION**, his instruction of 2026-11-17 after seven were filed to the list in one morning without being put to him. Something found wrong is put to him in the reply that found it, in one line, and he says whether it becomes a flag. A question for him is not a flag, and work this session owns is not a flag: it is done, or it is put to him.

**How the seven were settled, 2026-11-17, each put to Paul one at a time:**

- **F1**, Sodium's code moving from `7601` to `5001`. Closed. **No stored data is affected**: the last categorisation was written 2026-11-16 at 13:32, before item 55 was built, and nothing has been categorised since. Paul will deal with it when it next comes up.
- **F2**, the Tank Garage line items, receipt `d68e87c9`, gross 80.10. Closed. It is in his Review for him to deal with.
- **F3**, Sodium's account. Closed: that receipt has been deleted.
- **F6**, `AGENTS.md`. Closed, and **it must never be raised again**. `CLAUDE.md` line 508 already forbids it, on Paul's instruction of 2026-11-14 in his words: "stop flagging this. it is irritating but harmless."
- **F7**, `CATEGORISATION.md` line 323. Corrected on his instruction.
- **F8**, thirteen lines in this document's body. Closed, in his words: "Leave them."
- **F5**, the document sweep. Done, amendment 612.

## Method, and what this session got wrong today

The rules are in `CLAUDE.md`. These are the ones this session broke today, so
the next session can avoid them.

1. **A figure was handed to Claude Code in a brief.** The brief said 130
   categorisations. The live count was 131. Claude Code checked and differed,
   which is the system working, but the figure should not have been there. **Do
   not give another session a fact it will repeat back.**
2. **A report sat unread for a day.** `2026-11-16_REPORT_claude_code_harness_counts.md`
   was never read, and the list row for item 52 said "not reported yet" and named
   the wrong brief. **Read the report in full, first.**
3. **A flag was raised without opening the files it named.** L3 was already done
   in all four places. **Do not state what a document contains unless you have
   opened it.**
4. **Item 53's premise was written without reading the code that decides it.**
   Three days passed with a build scheduled against a hole that was already
   covered.

## Waiting on Paul

**Shaun's work, which he said has become urgent. Nothing is in his way and nothing needs his answer before he starts.**

Item 59 is his and he will deal with it at the end. Nothing else is open.
