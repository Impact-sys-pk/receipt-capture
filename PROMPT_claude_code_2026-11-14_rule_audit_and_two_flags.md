# Brief: an audit trail for rule and mapping writes, plus one flag

Written 2026-11-14 by the consultant session, from flags F8 and F7 in
`2026-11-14_REPORT_claude_code_receipt_rules_pipeline.md`.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

**Two parts, one commit each, in this order.** Part 1 comes first because it
gives part 2 the record it was missing.

**Flag F6 was part 3 of this brief and has been cut.** You counted it already in
`2026-11-14_REPORT_claude_code_five_small_flags.md`: `INTELLITAX` in 33 test files
and `FIRM001` in 21, with your recommendation to move the fixtures to `FIRM001`
line by line. That is on Paul's list as an open flag awaiting his decision. **Do
not touch it in this work.**

**Part 1 changes `worker\database\schema.py`. The pipeline must not be started
until that commit exists**, which is your own lesson from step 10bu, where a
start mid-step created a new table empty in the live database. Say in your
report when you last saw it running.

---

## Part 1. F8, an audit trail for rule and mapping writes

### Paul's decision

F8 was put to him as a question: does a rule change need to be auditable after
the fact. **His answer, 2026-11-14: "Well we need one."**

He was then asked whether it should cover taught mappings as well as rules,
because a mapping correction has the same gap. **His answer: "Both."**

So: **one table covering rule writes and mapping writes.** Not two tables, and
not `resolution_events`.

### Why not `resolution_events`

`resolution_events.receipt_id` is `TEXT NOT NULL`, read today in
`worker\database\schema.py`. A rule write is not about a receipt. SQLite cannot
relax a `NOT NULL` in place, so using that table would mean rebuilding the one
table that is the receipt audit trail. That was put to Paul and rejected on
that ground.

### What the table has to be able to answer

The design is yours. These are the questions it must answer, and the report
should show it answering each:

1. **Which rule or mapping**, by its id, and which it was, a rule or a mapping.
2. **What act**: saved, changed, deleted.
3. **When it was asked for and when it was applied.** The note carries
   `resolved_at`; the poll applies it later.
4. **What it was before and what it became.** An edit today overwrites the row,
   so the previous values survive nowhere in the database. That is the gap this
   closes, and a row that records only the new values does not close it.
5. **Whether it was applied or refused, and why on a refusal.** A note that
   lands in `failed\` leaves a row too, as the receipt trail does. A trail that
   records only successes cannot answer "did that change ever take effect".
6. **Which client or firm it affected**, so a question about one client's
   figures can be asked of this table directly.

### Constraints

- **Append-only.** Nothing updates or deletes a row, ever. Guard it the way the
  project guards its other append-only tables.
- **A write to this table must not be able to fail a rule or mapping note that
  would otherwise have applied.** Say what happens if the audit write raises.
- **Nothing existing changes shape.** `resolution_events`,
  `categorisation_rules` and `categorisations_client_vendors` keep their
  columns.
- **`schema_info.py` must list the new table.** If part 3 of
  `PROMPT_claude_code_2026-11-14_five_small_flags.md` has already rebuilt that
  list from `declared_columns()`, this comes for free; say which it was.

### Two things to settle, each in the report

1. **Whether the existing notes in `Intellibills\Resolutions\processed\` are
   backfilled into the table.** My view is no: a backfill would state an
   applied time it cannot know. Say what you chose and why.
2. **Whether a rule or mapping write that comes from anywhere other than a note
   also writes a row.** Enumerate the writers before answering. If any writer
   can reach the tables without going through the note route, a trail that only
   covers notes has a hole, and the report should say so plainly.

---

## Part 2. F7, a re-delivered rule note can undo a newer one

Your flag: an old `rule_saved` copied back into `Intellibills\Resolutions\`
after a newer one reverts the rule, and after a delete it brings the rule back.
Receipt notes guard this on `resolved_at` through `resolution_events`; rule
notes have no equivalent.

**This is worth building because the folder is in OneDrive**, so a sync can put
a file back without anybody meaning to.

**Your recommendation, and it stands: refuse a `rule_saved` whose `resolved_at`
is older than the stored `updated_at`.** `categorisation_rules` carries
`updated_at`, read today in `worker\database\schema.py`.

**The case after a delete was the half you would have left**, because it needed
a record of the delete. Part 1 creates that record. **So say whether part 1
closes it**, and if it does, close it in this commit. If it does not, say why
and leave it flagged.

**Mapping notes have the same shape.** `categorisations_client_vendors` carries
`last_updated`. Say whether the same guard applies there, and build it if it
does.

---

---

# Evidence expected

- Red before green, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. Anything wrong that this brief did not ask about gets
  reported. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering both parts, to
`2026-11-14_REPORT_claude_code_rule_audit.md` in the repository root,
uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`.**
