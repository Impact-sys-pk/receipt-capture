# Handover, consultant session, 2026-11-21

Written 2026-11-21 at 11:00 GMT, Cowork consultant session, for the session that takes over.
Clock read in the reply that states the time.

`2026-11-20_HANDOVER_consultant_session.md` is spent and belongs in `archive\`.
`2026-11-19_NOTE_ledger_decisions.md` is spent too: everything in it is now amendments 627 to 634.

## 0. FIRST TASK, PAUL'S INSTRUCTION OF 2026-11-21

**He is opening the next chat on moving data from the Uber statement parser into IntelliBooks.**
Nothing has been designed, briefed or built for it. This section is what is known, not a plan.

**The parser is `C:\LastingImpact\uber-phase1-ingestion-worker`, a separate repository with its
own `CLAUDE.md` and its own Claude project.** This project's own instructions say it is worked
there and not here. **A session in this project does not edit it.** Its root holds `worker\`,
`helpers\`, `tools\`, `ui\`, `tests\`, `Fixtures\`, `runtimes\`, `out\` and `archive\`,
which is a folder listing and nothing more: **this session has not read one file in it**, and that
folder is not connected to Cowork, so access has to be asked for.

**Settle the boundary before anything else.** Point 5 of `2026-08-18_BOUNDARY_two_products.md`
says IntelliBooks may depend on Intellibills and Intellibills may not depend on IntelliBooks.
A third product moving data into the books does not obviously sit on either side of that, and
**that question is the design, not a detail of it.** F21 is the precedent worth reading first:
the books granted the pipeline permission to read them, by a firm setting, with the pipeline
returning before it composes a path when the setting is off. Amendments 627, 628, 631 and 633.

**What exists already that such a transfer would have to respect**, each read this session: a
books file is the store of record and is rewritten whole on save; the ledger check regenerates and
checks every changed client at the end of every pipeline run; and the SA103F export now refuses
while any of the seven suspense accounts carries a balance, so anything arriving uncategorised
stops a return until it is cleared.

**Ask Paul what he wants to move before reading code.** He is the operator and usually holds the
answer directly: which figures, at what frequency, for which clients, and whether they arrive as
transactions or as a statement to reconcile against.

## 1. Read these first, in this order

1. `CLAUDE.md`, the section "How this project is worked". The traps live there and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`. The running list. No handover carries it.
3. `2026-07-25_CONSOLE_DESIGN.md`, **amendments 627 to 634**, which are 2026-11-20 and 2026-11-21.
   The record runs 1 to 634 with no gaps, checked programmatically on 2026-11-21.
4. `2026-11-21_REPORT_claude_code_the_on_demand_ledger_check.md`, which is `check_ledger.py`'s
   exit codes and its exact on-screen text. `Ledger.bat` depends on both.

## 2. What this session is

Unchanged. The consultant session owns verification, the design document, the build status, the
outstanding items list, the `PROMPT_*.md` briefs and `IntelliBooks-Desktop-v3.html`. Claude Code
owns the Python. Paul is the only channel.

**No shell on Paul's machine.** Every read is `device_stage_files`, every write
`device_commit_files`, read back and md5 compared. It cannot delete or rename a file there, and
**it cannot write a `.env` at all**: the bridge refuses, so a `.env` change is Paul's to run.

## 3. What was built on 2026-11-21, and it is finished

**Item 70, the IntelliBooks half of the ledger check.** Four pieces, all on Paul's machine and all
proved there rather than only in assertions.

| Piece | Where | Proved by |
|---|---|---|
| F21 Ledger check | Firm Settings tab, IntelliBooks Settings card | Paul set it On; `firms.json` read back carrying `ledger_check: true` as a JSON boolean |
| The Dashboard line | Dashboard tab, the open client | Drew at 10:52 for `Client_007`, both times bold, against a real `ledger-check.json` the consultant session then read |
| `open-client.json` | `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\` | Written by `selectClient()`, read back naming `Client_007` |
| `Ledger.bat` | `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\` | Paul ran it on the Off path and the pass path and pasted both windows. Fava opened |

**Also done:** the Save button moved to the Firm Settings card at the top, where it belongs now that
two cards hold writable settings; F22, the ledger folder, added to the settings list and to the
pipeline-configuration card; Beancount moved from `requirements-dev.txt` to `requirements.txt`,
commit `d5b255b`; Fava 1.31 installed by Paul at `C:\IntelliBooks\Fava\fava-venv\`.

**The red paths have never run on his machine**, a refusal and the case five alarm, and that is the
right state for them. They are covered by assertions only.

## 3a. What was built after this handover was first written, 11:00 to 12:30

| What | Where |
|---|---|
| Fava started with `--read-only` | `Ledger.bat`, amendment 636 |
| Item 72, the App folder sorted | Every `.bak` and `NOT-APPROVED` file moved to `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Backups\`, nothing deleted, Paul ran it |
| Item 73 answered, yes | The rule is in `CLAUDE.md`. **It puts a step on Paul for every arithmetic change to IntelliBooks**, which he accepted after being offered a narrower version and refusing it |
| L12, the red on the Trial Balance | All seven suspense accounts, and the SA103F export widened to the same seven. One list, `SUSPENSE_ACCOUNTS`. Amendment 637 |
| Item 59 | Asked again, Paul's answer was "leave it for now". Still open |

**Two things that follow from L12 and will meet you quickly.** Client_004's SA103F export refuses
until the -3,641.79 on 9995 Uncategorised is cleared, which Paul decided knowing. And a backup
written beside the file rather than into `Backups\` puts that folder straight back where it was,
which is why `CLAUDE.md` now names the destination.

## 3b. The last hour, 12:30 to 12:50

- **Claude Code committed the sign fix as `a63e7e8`** and the move of two spent files as
  `b3fd3df`. Neither is pushed. The consultant session verified the first by reading the report's
  own header and its modification time, 11:04:39; it cannot read git.
- **`archive\2026-11-19_NOTE_ledger_decisions.md` and
  `archive\2026-11-20_HANDOVER_consultant_session.md`** are where those two now live. The 20
  November handover was never tracked, so it shows as a new file rather than a rename, and Claude
  Code said so rather than hiding it.
- **Three citations of the moved note in the consultant session's own documents were repointed**
  to `archive\`: one in `2026-07-25_CONSOLE_DESIGN.md` and two in
  `2026-11-14_LIST_outstanding_items.md`.
- **Four more decisions of Paul's, all 2026-11-21 at 12:50**, given to Claude Code to carry out:
  repoint the four code docstrings that still name the moved note at the old root path; archive
  `2026-11-19_HANDOVER_consultant_session.md` as well, since two later handovers exist; ask Paul
  about `check_auto_retry.py`, untracked in the root since 14 November and made by neither
  session today; and **commit the consultant session's own documents, which have never been in
  git.**

**If that last one has not happened when you read this, it is the first thing to settle after
section 0.** Every change this session made is on disk with a `.bak` beside it and none of it is
in git.

## 4. Open, in the order they came up

1. **Claude Code's sign fix is BUILT**, amendments 634 and 635, reported in
   `2026-11-21_REPORT_claude_code_the_ledger_tells_fava_the_signs.md`. **Not committed when this
   was written**, and it had already reached the live pipeline: see section 7.
2. ~~Item 72~~ **closed, see 3a.**
3. ~~Item 73~~ **answered, see 3a.**
4. **Item 59**, the capital question. **Paul said "leave it for now" on 2026-11-21.** Still his.
   The thing to ask him next time is whether a capital item has come through a taught supplier and
   been posted as an expense, because that case decides it and nothing else will.
5. ~~L12~~ **closed, amendment 637. The flag was filed without his permission and the row keeps
   that record.**
6. **L9**, whether the console is in scope. Parked.
7. **113 ambiguous folder references** in `IntelliBooks-Desktop-v3.html`, naming `IntelliBooks\` or
   `Intellibills\` with no path, from before there were two of each. Counted by enumerating every
   match and excluding the ten already qualified. **Paul said "later".** None of them is a defect;
   all of them are on screen or in comments.

## 5. Standing instructions Paul gave, and they still apply

- **"DO NOT FLAG - FIX"** where the fix is clear and checkable. Report it in the same reply.
- **Narrowed by him the same evening:** anything in territory new to him, tooling, where files live,
  dependencies, ways of working, is explained with options and a recommendation and then **waits for
  his word**.
- **Full paths every time.** Four folders across two product names: `C:\Intellibills\`,
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\`, `C:\IntelliBooks\` and
  `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\`. **This session broke that
  rule in the very sentence reporting it broken.**
- One thing at a time. Do not give three steps in a row. Do not change the subject while a topic is
  open.
- "I'm running this, not you." He withholds decisions deliberately to stop a session running ahead.

## 6. Mistakes this session made, so the next one does not repeat them

1. **The bridge trap again, for the third time on this project.** A second
   `device_commit_files` from a staged path already written once sends the EARLIER bytes. It hit
   `PROMPT_claude_code_2026-11-21_the_on_demand_ledger_check.md`, which reached Paul's machine
   without the F21 rule in it. **The md5 comparison caught it.** One staged filename per commit.
2. **A `for /f` in `Ledger.bat` whose first word was a quoted path to `python.exe`.** Cmd re-parses
   that command line and ate the quotes, so it set nothing, and the message then blamed Paul's file
   for naming no client. Fixed by a plain redirect into a temp file.
3. **Amendment 631 was written without four facts from Claude Code's own report**, one of which was
   direction for the Dashboard. Added the next morning.
4. **The counts table in `2026-08-20_LIST_settings_firm_and_client.md` was not moved when F21 was
   added to it.** Found and corrected by enumerating the rows rather than adjusting the figure.
5. **Item 69's row was left opening "Not built, not briefed" after being closed.** One marker was
   replaced and the other was not.
6. **"Piece 4 cannot finish today" was said of work that took forty minutes.** Problem inflation,
   which Paul's own instructions ban.
7. **An offer to edit `.env` that the bridge then refused.** Check what the tools can do before
   offering.

## 7. The uncommitted change that reached the live pipeline

Claude Code edited `generate_beancount.py` in the working tree Paul's pipeline runs from, and
Paul's restart at 10:52:42 loaded it. He disclosed it himself. The six ledgers that run wrote are
byte-identical to what the final code writes and all six passed, **but `run.log` and every result
from that start carry `pipeline_version=9426d43`, which does not describe the code that ran.** The
pipeline's own uncommitted-changes warning fired at 10:52:42,154. The 10:52 start cannot be
relabelled. If the commit has not happened when you read this, that is the first thing to settle.

## 8. One thing to check before trusting anything in section 3

`2026-11-21_REPORT_claude_code_the_on_demand_ledger_check.md` section 8 says `C:\IntelliBooks\` is
"still absent". **It is not.** Paul created it at 09:18 installing Fava, and the report was written
at 09:44. The report is sound otherwise, checked against `check_ledger.py` and
`worker\ledger_check.py` by reading them.
