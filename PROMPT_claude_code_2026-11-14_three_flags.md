# Brief: three flags from the mapping edit and delete report

Written 2026-11-14 by the consultant session, from flags H4, H2 and H5 in
`2026-11-14_REPORT_claude_code_mapping_edit_and_delete.md`.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session. The standard of evidence there applies to all three parts.

**`PROMPT_claude_code_2026-11-14_declined_receipt_no_retry.md` is superseded by
this file.** Its content is part 1 below, unchanged in substance. Do not work
from it.

## Three commits, in this order

1. **H4**, the declined receipt that is auto-retried.
2. **H2**, the firm pool disagreeing after a client mapping is corrected.
3. **H5**, the duplicated note helpers.

**One commit each.** They are independent, and a failure in one must not hold
up the others. H5 goes last because it is the only one that touches the receipt
parser, so the behaviour changes are not sitting underneath a refactor.

**H3, the Shell tie, needs no change.** Paul's decision of 2026-11-14 is to
keep the behaviour your commit `d217550` already builds: a correction leaves
`times_seen` alone and moves `last_updated`, so a corrected variant wins a tie
at layer 3. Do not alter it. It is here so you do not reopen it.

---

# Part 1. H4, a receipt the extractor declined is not auto-retried

## Paul's decision

The question put to him was whether a receipt the extractor declined should
ever be auto-retried. **His answer, in the words he used: "Not until it is
reviewed."**

He then chose, from two options put to him, the one that adds no column:
**at the moment the pipeline is about to re-send a receipt, read what the
extractor stored last time and skip the receipt if that reply is not usable.**

The rejected option was recording the refusal on the extraction row when it
happens. It was rejected as more work for the same outcome, not as wrong.

## What must be true when you are done

1. A receipt whose latest extraction stored a reply that will not parse is not
   re-sent to the extractor by the auto-retry, however many times the pipeline
   is restarted on a new commit.
2. Its status is unchanged. It stays where it is and waits for the operator,
   who resolves it with **File Receipt** or **Delete** in the **Complete Review
   Receipt** window of IntelliBooks Desktop. Nothing on that window asks for
   another extraction, and nothing is being added to it.
3. No further copies of such a receipt are written to `Intellibills\Incoming\`.
4. Everything else the auto-retry does is unchanged.

## Where this lives, and these are read rather than guessed at

- `_retry_failed_receipts()` at `app.py:1325`, called from `process_once()` at
  `app.py:1573`.
- `Repository.find_failed_by_version()` in `worker\database\repository.py`,
  which selects on status and on the latest extraction's `pipeline_version`.
- `OpenAIVisionExtractor.extract()` in `worker\extraction\openai_vision.py`.
  On a `json.JSONDecodeError` it logs a warning, sets `parsed = {}` and returns
  a result whose every field is null, with the refusal text in `raw_response`.
  **Nothing records that the document was declined**, which is why this check
  has to read the stored reply.

Whether the skip belongs in the query or in the loop is yours to decide. Say
which you chose and why.

## Four things to settle while building, each in the report

1. **What counts as not usable.** It must be decided by the same parsing
   `extract()` does, including its markdown fence stripping, so the two cannot
   disagree about one reply. A null or empty `raw_response` counts as not
   usable. Say how you kept the two in step.
2. **A declined document and a reply cut short look the same from the stored
   text.** Paul accepted that when he chose this option. Say in the report
   whether anything in the stored data separates them, and do not build a
   separation on a guess.
3. **A receipt with no row in `extractions` at all** is already outside the
   auto-retry set, because the query inner joins that table. Do not change
   that here. Say whether such receipts exist.
4. **Whether skipping the re-extraction is enough to stop the copies.** Your
   flag says the receipt is republished to `Intellibills\Incoming\` on each
   retry. Establish whether that republish is reached only through the retry,
   or whether `_publish_unpublished_receipts()` or another path would keep
   writing it. **If a second path exists, flag it and do not fix it.**

## What not to do, in part 1

- **The skip is decided by the stored reply, not by the status.** A receipt
  whose latest reply will not parse is skipped whatever its status, `failed`
  and `needs_review` alike. Do not add a status condition of your own.
- What is **not** wanted is a different change that was considered and dropped:
  stopping the auto-retry of every `needs_review` receipt whether or not its
  reply parsed. For scope, Paul's own read-only run at 15:52 GMT on 2026-11-14
  reported 71 receipts: 52 `ok`, 17 `discarded`, 1 `failed`, 1
  `bank_attachment`, and no `needs_review` at all. **Enumerate that again
  yourself rather than repeating it from here.**
- **Do not reason about what the operator sees from the database status.**
  `validationPill()` in `IntelliBooks-Desktop-v3.html` reads `failed`, an empty
  status and `needs_review` all as **Needs Review** on screen.
- Do not use the `retry_exhausted` status for this unless you can say why it is
  right. It means the seven day window at `AUTO_RETRY_MAX_AGE_DAYS` has passed,
  which is a different thing. If you think it is the better home, raise it as a
  flag and leave it.
- Do not change `_SYSTEM_PROMPT` or anything else in
  `worker\extraction\openai_vision.py`. A separate brief,
  `PROMPT_claude_code_2026-11-14_vat_summary.md`, covers that file.

---

# Part 2. H2, the firm pool disagreement reaches the screen

## Paul's decision

Three ways were put to him: leave the firm pool alone and write a log line;
leave it alone and tell him on screen; or make the firm pool follow the change
automatically. **Paul chose telling him on screen, 2026-11-14.**

So: **the firm pool is not written to, and it is not published.** What changes
is that the operator can see, on the screen where the taught mappings are
listed, that the shared firm pool answers differently for the same supplier.

The automatic-follow option was refused because one client's correction would
change categorisation for every other client without the operator asking.

## Why it matters, from your own section 1.4

All nine firm-pool rows mirror a `Client_007` client row, and every client and
every firm row carries trade `UNSPECIFIED`, so layer 2 answers for every
client. Correcting a client mapping leaves every other client on the old code.
Deleting one leaves that client itself back on the old code.

**Enumerate that again yourself. Do not repeat these figures from this brief.**

## What must be true when you are done

1. The per-client taught mappings that the pipeline publishes carry, on each
   mapping, whether the firm pool holds a row with the same vendor key and the
   same supplier name but a different nominal code, and what that code is.
2. Nothing writes to the firm pool. Your `test_the_firm_pool_is_not_touched`
   still holds.
3. The firm pool itself is still not published, which is Paul's decision of
   2026-11-13 and is recorded in `worker\supplier_mappings.py`'s own docstring.
4. The published file's vocabulary gains whatever constant this needs, in the
   same way `config.MAPPING_ID_FIELD` was added for the id. **Name that
   constant and the published key in your report**, because the screen that
   reads them is the consultant session's to write and it cannot guess them.

## Two things to settle, each in the report

1. **The delete case has nowhere obvious to show itself.** When a client
   mapping is deleted, the row leaves the published file, so there is no row
   left to carry a flag, and the client silently falls back to the firm pool's
   old code. Establish whether that case can be surfaced through the same
   route. **If it cannot, flag it, say so plainly, and do not invent a second
   mechanism for it.**
2. **Whether the comparison should be on the vendor key alone or on the key and
   the supplier name together.** Say which you chose and what it misses.

## What not to do, in part 2

- Do not publish the firm pool, in whole or in part, beyond the per-mapping
  fact described above.
- Do not write a WARNING log line instead of this. That was the option Paul did
  not take. A log line in addition is fine if you think it earns its place.
- Do not build anything in `IntelliBooks-Desktop-v3.html`. The screen is the
  consultant session's.

---

# Part 3. H5, one shared module for note-field readers

Your flag: `worker\mapping_notes.py` and `worker\receipt_rules.py` each have
their own required-text reader and their own four-digit pattern, and
`worker\resolution\service.py` has a third pattern.

**Build the shared module you recommended.** One home for the note-field
readers, so the three cannot drift.

## What must be true when you are done

1. One module holds the required-text reader and the account-code pattern.
2. The three places above use it and hold no private copy of either.
3. No behaviour changes. Every refusal still carries the same reason text, and
   the tests that assert those reasons still pass unchanged.
4. A guard on the source that no second copy can reappear, in the shape the
   project already uses for this: assert there is no unwrapped definition left
   and that the count of users is what you expect.

## What to watch, and say it in the report

This part touches the receipt parser, which is why it is last and on its own
commit. **If moving the pattern changes any refusal message by a single
character, say so and show the before and after**, because the reason strings
are asserted by tests and read by the operator.

---

# Evidence expected, all three parts

- Red before green, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit, and say so where the change adds a file.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. Anything wrong that this brief did not ask about gets
  reported. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

Write one report covering all three parts to
`2026-11-14_REPORT_claude_code_three_flags.md` in the repository root. Leave it
uncommitted. Say clearly which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`.** The
consultant session verifies the work against the code and writes that file.
