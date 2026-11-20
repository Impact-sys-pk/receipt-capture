# Handover, consultant session, 2026-11-14, third of the day

Written 2026-11-14 at 19:25 GMT, Cowork consultant session, at Paul's
instruction, for the session that takes over.

`2026-11-14_HANDOVER_consultant_session_2.md` is the second of the day and is
now history rather than direction. **It is spent and belongs in `archive\`**,
which needs a `git mv` on Paul's machine. Read it only for reasoning behind
something in this one.

## The biggest change today: the list has its own file again

**`2026-11-14_LIST_outstanding_items.md` is the running list.** Open items,
open flags, things parked with a stated condition, and what closed today.

**This handover does not carry the list and no handover should again.**
`2026-08-20_LIST_outstanding_items_and_decisions.md` went to `archive\` on
2026-09-12, and for two months the list lived only in whichever handover was
written last. A handover is written once and then goes stale, so anything
agreed between handovers had nowhere to land. **Three items were found parked
with no number on 2026-11-14 and are now 37, 38 and 39.** Item 40 was added the
same evening.

The file carries its own rules: the consultant session writes it, it is written
when an item is added or closed rather than at the end of a session, and
nothing is closed without naming the commit, amendment or decision that closed
it.

**Its format is Paul's and is fixed, and the rule is in that file rather than
here so there is one copy of it.** Four sections in order, the items table
`# | What | Who`, the flags table `Flag | What | State | Who`. **Show it to him
in a reply in those same sections with the same headings and columns.** His
instruction of 2026-11-14: when the same material is shown again, keep the
structure and headings it had the first time.

## Read these first, in this order

1. `CLAUDE.md`, the "How this project is worked" section, and the traps. The
   traps live there and nowhere else.
2. `2026-11-14_LIST_outstanding_items.md`, whole. It is short.
3. `2026-07-25_BUILD_STATUS.md`, section 16's head line and the step bodies for
   10bt and 10bu.
4. `2026-07-25_CONSOLE_DESIGN.md`, amendments 559 to 574 at the end of the
   amendment record. All sixteen are 2026-11-14's.
5. This file.

Everything agreed in chat on 2026-11-14 is in those files. Nothing material is
held only in a chat.

## What this session is

The consultant session owns verification, the design document, the prompts,
`2026-07-25_BUILD_STATUS.md`, the new list file, and since 2026-09-06 it also
writes `IntelliBooks-Desktop-v3.html`. Claude Code owns the Python pipeline.
Paul is the only channel between the two. He is the operator, the tester and
the accounting authority.

## Where the build is, 2026-11-14 evening

`2026-07-25_BUILD_STATUS.md`: **77 built, 17 outstanding, 6 cancelled, 1 moved
out of this order, 101 steps.** Unchanged by the evening's work, which was all
flags rather than steps.

| Step | State |
|---|---|
| 10bt, the Receipts tab line items count | **BUILT and proved on screen 2026-11-14** |
| 10bu, receipt rules, layer 0 | **OUTSTANDING on two things.** Piece 3 asks for taught mappings to be editable and deletable: the pipeline half is built as flag F2, commit `d217550`, and **the Desktop half is the consultant session's and is not started**. And Paul has not written a rule on the Rules tab, so the route from the screen to the database is unproved end to end |

## Eleven commits on 2026-11-14, all verified in the code

Branch `feat/console-phase0`, none pushed. Each parented on the last.

| Commit | What |
|---|---|
| `07f4e5b` | Step 10bu's pipeline half |
| `416b917` | Flags F1 and F3 |
| `d217550` | Flag F2, a taught mapping's code can be changed and the row deleted |
| `155df59` | Flag H4, a declined receipt is not auto-retried |
| `0bc5b12` | Flag H2's pipeline half, the firm pool disagreement is published |
| `9111f5e` | Flag H5, one home for the note-field readers |
| `82ec4d6` | Flag F4, the `"UNSPECIFIED"` literals |
| `8deaa5f` | Flag F10, `on_disk()` is public |
| `388d251` | Flag F9, `schema_info.py` reads the schema |
| `fd2405c` | Flag I1, the receipt parser uses the shared reader |
| `409ee93` | Flag I3, two stale docstrings |

**What the consultant session verified itself, in the code rather than in the
reports**, is listed in amendments 572 and 574. **What it did not**: every
suite result, every mutation count, and every live-database reading in Claude
Code's reports. Those are recorded as its figures.

## What is with Claude Code right now

`PROMPT_claude_code_2026-11-14_rule_audit_and_two_flags.md`, two parts.

- **Flag F8**, one append-only table covering rule writes and mapping writes.
  Paul's decision: "Well we need one", and on whether it covers taught mappings
  too, "Both". The table must record what a row was **before** a change, and
  must record refusals as well as successes.
- **Flag F7**, refuse a `rule_saved` whose `resolved_at` is older than the
  stored `updated_at`. The brief asks whether part 1's table closes the
  after-a-delete half.

**When the report comes back: read it in full, then verify the claims that
matter against the code and the database rather than against the report.**

## Written and not yet sent

`PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md`, four parts: flag
F13, item 34, item 35, flag F6. **Paul holds it until Claude Code reports on
F8 and F7.**

Its part 4 tells Claude Code to **count `INTELLITAX` and `FIRM001` again**
rather than use the 77-line figure from the earlier report, because new tests
have been written since and parts 1 to 3 add more.

`PROMPT_claude_code_2026-11-14_vat_summary.md` is item 36 and is still unsent.

## The Desktop half, for reference

`IntelliBooks-Desktop-v3.html`, 605,583 bytes, md5
`27e2ec4f83edab32ccc7d0cedfb0315d`, read back off Paul's machine and compared.
It is in OneDrive and not in the repository, so it is not committed.

Built this evening, flag H2's Desktop half: `firmPoolPill()` and two constants,
`MAPPING_FIRM_POOL_CODE_FIELD` and `MAPPING_FIRM_POOL_ACCOUNT_NAME_FIELD`. The
taught mappings list shows a `firm pool: NNNN` pill in the Categorises as cell
where the firm's shared pool answers that supplier name with a different code.

**No row carries it today**, because every firm-pool row still agrees with the
client row it mirrors. The pill appears the first time a mapping is corrected
away from the pool.

**Not seen rendered in a browser.** The consultant session cannot drive
Desktop. Everything claimed about it is the file and the functions.

**The delete warning is not built.** Desktop cannot delete a taught mapping
until flag F2's Desktop half exists, so there is no moment at which to warn.

## Waiting on Paul

1. **Send `PROMPT_claude_code_2026-11-14_duplicates_and_two_flags.md`** once
   Claude Code has reported on F8 and F7.
2. **Write a rule on the Rules tab and watch it land**, which is the last thing
   holding step 10bu open besides the Desktop half. The pipeline must be
   restarted first, on a commit at or after `416b917`.
3. **Commit the day's files.** The repository root holds today's reports, four
   briefs, `2026-11-14_LIST_outstanding_items.md`, `check_auto_retry.py` and
   the amendment edits, all uncommitted.
4. **Think through how firm, sector and client rules work together**, which is
   item 29 and is parked behind it.

## Method, and the faults this session actually made

- **Read the report in full, then verify the claims that matter against the
  thing itself.** Verifying does not replace reading.
- **A claim about a set is checked before it is written down**, by enumerating
  the set. This session broke that three times in one evening.
- **`device_commit_files` reported success and left the old bytes on the first
  write, five times on 2026-11-14.** Every one was caught by staging the file
  back and comparing md5, and every one landed on a second write from a
  differently named staged file. **Read every write back. A success from that
  tool is not evidence that anything changed.**
- **The bridge serves the copy it last fetched.** Three times this session
  read a file staged before a commit and nearly reported stale content as a
  finding. Delete the local copy and stage again before reading a file that
  another session has touched.
- **`IntelliBooks-Desktop-v3.html` is LF throughout. `CLAUDE.md` is CRLF.** The
  design document, the build status and the list are LF.

### Faults disclosed by this session, 2026-11-14 evening

- **It told Paul the pipeline was re-extracting other receipts**, from reading
  a status clause in a query. His own read-only run showed the selected set
  empty and no receipt in `needs_review` at all.
- **It then recommended a change that would have altered nothing**, and put the
  recommendation before the measurement.
- **It wrote that "no new mechanism is needed" two replies after establishing
  that nothing records a decline.**
- **It said 24 copies were sitting in `Intellibills\Incoming\`**, having turned
  a publish count in a log into a claim about files on disk. The folder holds
  two files.
- **It used "it" with no antecedent**, which `CLAUDE.md` forbids in terms.
- **`check_auto_retry.py`, which it wrote and put in the repository root, made
  the suite red** by rendering a stored timestamp in a bare f-string. Claude
  Code reported the failure and said the file was not its; it was this
  session's. Fixed.
- **It wrote an amendment before giving Paul a prompt he had asked for first.**
