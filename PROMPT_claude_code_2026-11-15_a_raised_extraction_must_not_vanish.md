# Brief: a raised extraction must not vanish, and a photo of four receipts must not crash

Written 2026-11-15 by the consultant session, from a live test Paul ran on
`Client_004` at 10:19 GMT. **Four parts, one commit each for parts 1 to 3.
Part 4 is a report and changes nothing.**

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## What happened, read from the live database and `run.log` by the consultant session

Paul dropped a photo holding four receipts into Add Receipts, on the test
client, deliberately, to find out what the system does with one.

- **The model returned a JSON list**, one entry per receipt. `parsed.get("net_amount")`
  in `worker\extraction\openai_vision.py` raised
  `'list' object has no attribute 'get'`.
- **`extract_with_transient_retry()` retried twice more**, so three OpenAI calls
  and 22.8 seconds for one deterministic failure.
- **The extraction row stores the error message as its `raw_response`, 36
  characters.** What the model actually read is gone.
- **Nothing was published.** Receipt `c1060e30-ef5b-4f93-a1ec-c111065fcad4` is
  `failed` with one extraction row and no categorisation, and there is no item
  in `Intellibills\Incoming\`. The ordinary failed path does publish, which is
  why `0e8fdbdc` sits in Paul's review list.
- **The original was moved to `Receipt Inbox\Test Sole Trader\Processed\`**, so
  the inbox will not offer it again.

**A document entered, cost three calls, and left no trace on any screen.** That
is the fault this brief exists for. **Check every sentence above yourself**; it
was read from a read-only query and the log, and the code paths behind it were
not traced.

---

## Part 1. A raised extraction must still reach the operator

**This is first because it applies to every raise for any reason, not only to
this one.**

Establish where the capture route catches the exception and why the publish is
skipped, then make a receipt whose extraction raised appear to the operator the
way any other failed receipt does.

**What must be true when you are done.** A receipt whose extraction raised is
visible in IntelliBooks Desktop's review list with a note saying what happened.
**Paul must not have to read `run.log` to find out that a document he was sent
has gone nowhere.**

**Enumerate the routes.** There are four arrival routes and this brief names
none of them as the only one affected. Say which ones skip the publish on a
raise and which do not, from the syntax tree, and print the set.

**Keep what the model said.** The extraction row's `raw_response` holds the
error message rather than the reply. Where a reply was received and the failure
came afterwards, **store the reply**: it is the only evidence of what the model
read, and this test destroyed it.

---

## Part 2. A deterministic failure must not be retried

`extract_with_transient_retry()` catches `Exception` and retries up to three
times with backoff. **A wrong-shape reply cannot succeed on a second attempt**,
and this test paid for three.

**Decide and state the rule**, rather than taking one from this brief: which
failures are worth retrying and which are not. **Enumerate what the extractor
can raise**, from the syntax tree and from the libraries it calls, and classify
them. Its docstring already says it is for exceptions and not for bad data, so
say whether that sentence is still true after your change.

**A failure that is not retried must still be recorded the way a retried one
is**, or part 1 is undone here.

---

## Part 3. A reply that is a list must not crash

**The small version only. Do not build multi-receipt support.**

Where the parsed reply is a list rather than an object, the receipt fails
cleanly with a note saying the image appears to hold more than one receipt.

**The operator must be able to tell this from an unreadable image**, because
the two need different actions from him. Say in the report what the note says
and where he sees it.

**Do not guess at the count from the list's length in the note** unless you have
established that each entry is one receipt. Say what you established.

**The file is on disk and is a ready-made case**: receipt
`c1060e30-ef5b-4f93-a1ec-c111065fcad4`, `Client_004`, under
`Intellibills\Documents\Client_004\2026\11\`. **No live model call is needed or
wanted**: a stored list reply is enough to drive this.

---

## Part 4. What assumes one receipt per file. Report only, no commit

**Paul asked how much work full multi-receipt support would be and the
consultant session declined to guess, because nobody has counted this.**

From the syntax tree, enumerate every place that assumes a file yields exactly
one receipt, or that a receipt has exactly one file. Include at least anything
keyed on `receipts.file_hash` or `receipts.file_path`, the duplicate block, the
client folder copy's naming, the archive write, and the published item.

**For each, say what would break or become ambiguous if one file produced four
receipts.** Do not design the fix and do not estimate the work in hours. The
list is the deliverable.

---

# Evidence expected

- Red before green, with the failing output quoted.
- Mutations anchored to match exactly once, each printing its own diff, with
  which test caught each one.
- The whole suite after each commit, and run again after a commit that adds a
  file.
- Any claim about a set enumerated and printed whole, not estimated.
- Flag, do not fix. If it is small and obviously right, say so and offer it.
- Disclose your own mistakes, including ones you caught and corrected.
- Say what each confidence level rests on, and what it is about.

# Reporting

One report covering all four parts, to
`2026-11-15_REPORT_claude_code_raised_extraction.md` in the repository root,
uncommitted. Say which commit each of parts 1 to 3 is in, and say in terms that
part 4 produced no commit.

**Say in the report that Paul must restart the pipeline to get any of this**,
since it runs the code it started with.

Commit on `feat/console-phase0`.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
