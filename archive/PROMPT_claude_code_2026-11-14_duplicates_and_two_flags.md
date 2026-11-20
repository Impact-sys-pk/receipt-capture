# Brief: the two duplicate defences, a private name, the test firm id, and the firm pool's audit rows

Written 2026-11-14 by the consultant session. Items 34 and 35 are Paul's
numbered list; F13 and F6 are your own flags.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

**Five parts, one commit each, in this order.** F13 first because it is
independent of everything else. F6 last for a reason given in its own part.
**Part 5, K1, was added after this brief was first written**, on Paul's decision
of 2026-11-14 on your own flag.

**Items 34 and 35 are two separate commits and one piece of work.** They are
the two defences against the same event, and amendment 571 says to schedule
them together because either one alone would have caught the receipt that got
through on 2026-11-14.

---

## Part 1. F13, a private name used across modules

`worker\client_copy.py` imports `_unique_path` from `worker\filing.py`. The
leading underscore says nothing outside that file uses it, and something does.

**Paul's decision of 2026-11-14: do it.** Make it public in
`worker\filing.py` and update every caller. This is the same fix you made under
F10 for `_on_disk()`, so follow that commit's shape.

Enumerate the callers from the syntax tree and print the set, rather than
grepping, and say how many there were.

**No behaviour changes.** If any message or path changes by a character, stop
and say so.

---

## Part 2. Item 34, the file-hash duplicate block

### What is wrong

`is_recorded_and_filed()` is the file-hash duplicate block. It reads
`filed_path`, which is written only when the client folder copy is made, and
`client_copy_trigger` of `post` defers that until IntelliBooks Desktop says the
receipt has been attached to a transaction. **So from arrival until the
operator posts it, no receipt is filed and the block cannot refuse anything.**

Its callers are all in `app.py` inside `process_once()`, one per intake route:
an image embedded in an email body, the capture inbox, and an email attachment.
**Enumerate them yourself from the syntax tree and say how many there are.**

### Paul's decision, 2026-11-14, amendment 571

**A byte-identical file is refused where the existing receipt's status is `ok`
and it is not discarded. It is allowed in every other case.**

The reasoning, so you do not widen it: a `needs_review`, `failed`,
`retry_exhausted` or `possible_duplicate` receipt means the operator is giving
the document another go, and amendment 303 records why a `needs_review` receipt
must not count as filed. A discarded receipt no longer blocks a resend, which
is Paul's decision of 2026-09-10, because the operator may have deleted it and
changed their mind. **A blanket refusal would break both.** An `ok` receipt
worked the first time, so a second copy of the same bytes is a duplicate and
nothing more.

### Two more things in this part

1. **The log line is wrong and goes with the change.** It reads "capture
   duplicate by hash of failed receipt, allowing reprocessing". The receipt it
   matched on 2026-11-14 was `ok`, then discarded. **The sentence names a status
   the code never tests**, which is `filed_path`. Correct it to say what is
   actually being tested.
2. **Only one of the three routes writes an audit row naming the duplicate.**
   On the other two a duplicate that gets through leaves no record. Say in the
   report whether a refusal now leaves a record on all three, and if it does
   not, flag it rather than building it.

---

## Part 3. Item 35, the reference-number veto

### What is wrong

`find_by_transaction_loose()` matched on supplier, invoice date and gross,
`is_published()` and `is_discarded()` both passed, and `_signals_differ()` then
vetoed the `possible_duplicate` flag. **It returns true as soon as both
reference numbers are present and differ, and it returns before it reaches the
receipt-time comparison.**

The two reads of one image gave `16871102102` and `000013`. Both are real
fields on that receipt, the footer line and `Receipt no.`, so `gpt-4o` chose
different fields rather than disagreeing about one. The receipt prints ten
digits where the stored value holds eleven.

**This is the second time this comparison has let a duplicate through.**
Sub-step 10f.30's check 5 found a RingGo receipt that got past it on one
character of case. That fix made the comparison case-insensitive and nobody
asked whether the field should veto at all.

### Paul's decision, 2026-11-14

**Remove the reference-number veto. Keep the receipt-time comparison. Carry
both differing reference numbers into the validation note**, so a flagged row
says why it was flagged.

He accepted the trade: `possible_duplicate` routes to review rather than
refusing, so a false positive costs one row to dismiss and a false negative is
a double-counted expense in a client's books.

### One screen requirement, and it is not yours to build

**Paul's requirement, given for item 34 and repeated for this one: a flagged
duplicate sits in its normal position in the list beside its twin, and is not
lifted to the top.** The ordering is IntelliBooks Desktop's and the consultant
session's to honour. **What this part must not do is publish anything that asks
the screen to lift a row**, such as a priority or an alert field. Say in the
report that you added none.

---

## Part 4. F6, the test firm id

### Paul's decision, 2026-11-14, option B of two

Your recommendation was to point the pretend client at `FIRM001`, the id the
pretend firm record already uses. **He chose the other way.** `FIRM001` is his
real firm's id: read today from
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\Intellibills\firms.json`,
one record, `firm_id` `FIRM001`, name `Intellitax Accounting Limited`. It is
also `config.DEFAULT_FIRM_ID`.

**So the test world gets its own id**, such as `TESTFIRM001`, on the pretend
firm record and the pretend client alike. `FIRM001` stays only where a test is
specifically about the production default.

**His reason, and it is the one to build to**: the only thing keeping a test
out of his real folders is the root redirect working every time. A write that
escaped under `FIRM001` would land under his firm's own name in files such as
`receipt_events_FIRM001.ndjson` and look like real data. With a plainly fake
id, the same accident is obvious on sight.

### Where it is, read today by the consultant session

- `tests\live_paths.py`, `write_firm_record()`, writes `firm_id` `FIRM001`.
- `tests\resolution_fixtures.py`, `TempEnvironment`, gives the test client
  `CLIENT001` the firm `INTELLITAX` at line 268 and stamps receipts
  `firm_id="INTELLITAX"` at line 293. **Neither matches the firm record the
  fixture itself registers**, which is the original fault.

### Why this part is last, and the instruction that goes with it

**Count again. Do not use the figures from
`2026-11-14_REPORT_claude_code_five_small_flags.md`.** That count was
`INTELLITAX` in 33 test files, 77 lines, and `FIRM001` in 21 files. **You have
written new tests since, and parts 1 to 3 of this brief add more**, so any new
test naming either string is in scope and the old number is already wrong.

Read the lines rather than replacing them. **Some tests use a firm id that is
not registered on purpose**, to check behaviour when a firm is missing, and
those must keep doing that. Say how many you found of each kind.

---

---

## Part 5. K1, the firm pool leaves no audit row

### Paul's decision, 2026-11-14: do it

You flagged this at the end of `2026-11-14_REPORT_claude_code_rule_audit.md`
and offered the change. It was put to him on its own and he said yes.

**His "Both" of earlier that day was about rules and taught client mappings, so
you were right to leave the pool alone and flag it rather than fix it.** This
is the decision that extends it.

### What to build

`upsert_firm_vendor()` writes `categorisations_firm_vendors` and makes no audit
call, while the five client-side writers all call `_audit` after their commit.
**Give it the same treatment**, in the same shape as the five: the row written
after the change has committed, inside `_audit`, so a failing audit row cannot
fail the write.

**Decide and state what goes in each column**, rather than copying the mapping
rows without saying why. The pool is keyed on sector and a firm, not on a
client, so `scope` and `scope_id` are the question this part turns on. Say what
you chose and what it makes `WHERE scope = ... ` return.

**Say what `act` is on an overwrite.** A re-confirmation that changes a pool
row's code is the same loss as a re-teach on a client mapping, which you
recorded as `changed` with both sides.

### Its caller

Enumerate its callers from the syntax tree and print the set. **Do not take the
number from this brief**, and do not take it from your own earlier report: new
tests have been written since, and parts 1 to 4 add more.

### What must not change

- No behaviour the operator sees. The pool is written when the classifier's
  suggestion is confirmed, and that does not change.
- The trail stays append-only, and the existing guard must still hold with the
  new writer in place.
- `categorisations_firm_vendors` keeps its columns.

### No backfill

The 9 rows the pool holds today were written before the trail existed and get
no rows. Say so in the report rather than leaving it to be inferred.

# Evidence expected

- Red before green, with the failing output quoted.
- **For items 34 and 35, show the receipt that got through on 2026-11-14 being
  caught by each defence independently**, so neither is resting on the other.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. Anything wrong that this brief did not ask about gets
  reported. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering all five parts, to
`2026-11-14_REPORT_claude_code_duplicates_and_two_flags.md` in the repository
root, uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
