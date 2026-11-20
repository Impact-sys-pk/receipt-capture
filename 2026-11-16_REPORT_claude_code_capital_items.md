# Report: capital items, item 55, the pipeline half

Written 2026-11-16, 18:57 to 19:50 GMT, by the clock (Europe/London; the Windows
shell prints `GMTST`). By Claude Code, for the consultant session. Brief:
`PROMPT_claude_code_2026-11-16_capital_items.md`.

**This report is uncommitted.**

| What | Outcome |
|---|---|
| Push `3cb9aea` and `e984433` | **2 commits**, `17627df..e984433`, fast-forward, no `--force` |
| Item 55 | Built, in **`aa211c7`**, not pushed |
| OpenAI calls made | **None.** Every test fakes the classifier |
| Suite after the commit | **1968 passed, 2 skipped, 1663 subtests** |

**Restart the pipeline to get `aa211c7`.**

---

## 0. The push

1. After `git fetch`, I listed what local had and origin lacked: **two
   commits**, `3cb9aea` and `e984433`.
2. I listed the other direction: nothing.
3. A dry run, then the push: `17627df..e984433`. A fast-forward, with no
   `--force`.
4. `git rev-parse` gives `e984433d...` for both local and origin.

---

## 1. What I checked before building

Everything here was read read-only.

- **Layer 5 runs live.** `config.CLASSIFIER_ENABLED` is read from the firm
  record, and `Intellibills\firms.json` has `"classifier_enabled": true` for
  `FIRM001`. **So this change affects real receipts as soon as the pipeline
  restarts.**
- **0061 is on every library chart.** `0061 Office equipment - additions` is
  `active` and `classifier_eligible` `Yes` in all eight industry and general
  charts and in the master. **This agrees with the brief.**
- **Where the threshold lives.**
  - **On the firm record**: `capitalisation_threshold` 50, in `firms.json`.
  - **On a client record**, under the same key: present as `null` on two
    clients and absent on four, as found before.
  - `config.load_clients()` and `config.load_firms()` pass every key through, so
    no loader change was needed. **Before this commit nothing in the pipeline
    read the key.**
- **The rule Desktop uses.** `clientThresholdDisplayValue()` in
  `IntelliBooks-Desktop-v3.html` reads the client's value if it is not null,
  otherwise the firm's. A comment beside it says `null` is written on purpose,
  to mean "use the firm default". **The pipeline follows the same rule.**
- **Who runs layer 5.** I enumerated every `categorise()` call from the syntax
  tree and found five:

  | Caller | Layer 5? | Publishes? |
  |---|---|---|
  | `process_extraction_result()`, the poll | yes, live | yes |
  | `_publish_unpublished_receipts()` in `app.py`, the recovery sweep | **yes**, it is passed the live engine | **yes** |
  | `retroactive_categorise.py` | no, `enable_ai_fallback=False` | no |
  | `probe_extract.py` and `probe_layer5.py` | probes | no |

  **The brief named no callers. The sweep also runs layer 5 and also
  publishes, so without the rule there a capital item the poll refers could be
  posted from the sweep.** Both callers refer.

---

## 2. What was built

### The three questions, in Paul's order

1. **Does it look capital?**
   - `AiAccountSuggestion`, layer 5's reply class, gains a required boolean,
     `looks_capital`, with a description that defines a capital item as
     "equipment or tools bought to be kept and used in the business for more
     than a year, rather than a running cost or something used up".
   - The prompt asks the same question in a short added paragraph and says to
     choose the GL code from the list either way.
   - `CategorisationResult` carries `looks_capital`, which is **False on every
     layer but 5**.
   - **The 66 are unchanged and no capital account is offered**:
     `receipt_accounts.csv` is untouched, and a test asserts the five capital
     additions are absent from both the pool and the prompt.
2. **If so, is the gross at or above the threshold?**
   - In the new `worker\capital.py`, `threshold_for()` returns the client's
     figure if it has one, otherwise the firm's.
   - `referral_for()` returns `{"gross", "threshold"}` or None.
3. **Only if it is under the threshold is the expense account used.**
   - Under the threshold, the receipt is categorised as today, with the code
     layer 5 chose from the 66.
   - At or above it, that code is not checked against the chart, not saved and
     not published.

### What a referral does

- **On the poll.** The categorise call now runs before the status split, so a
  referral can still send the receipt down the existing `needs_review` branch.
  The call itself is unchanged. On that branch:
  - the receipt status is `needs_review`
  - the document is copied to `Intellibills\Review\`
  - `review_flags_issued` goes up by one
  - **no categorisation row is written**
  - the item is published with `validation_status` `needs_review`
  - **nothing is copied into Clients**, because `copy_for_published_receipt()`
    refuses anything not `ok`
- **On the sweep.**
  - The chart check and the categorisation save now run only when there is a
    categorisation left to use.
  - The sidecar's three category fields are null for a referral.
  - The status is set to `needs_review` and the review counter goes up, as for
    a fallback.
- **The accounting method is not read anywhere.** A test runs the referral with
  the client set to cash and to accruals and gets the same outcome.
- **A receipt layer 5 does not call capital follows the ordinary path.** The
  only difference is that its item carries `capital_item: null`.

---

## 3. Section 4 decisions

### A second field, not a second call

| Option | Calls per receipt that reaches layer 5 |
|---|---|
| **A field in the existing call (chosen)** | **1, as today** |
| A second call for the expense account, only when needed | 2 for every receipt not referred, which is nearly all of them |

Paul's order says the expense account is needed only under the threshold. But a
second call would still be needed for **every receipt not called capital**,
because the first call is then asking only the capital question. That is most
receipts. The field answers both questions in the call already made, and the
code is ignored when the receipt is referred. **Paul's order is kept in what the
pipeline does with the answers, rather than in how many times it asks.**

### What the Desktop end can read

**Key `capital_item`**, `publish.CAPITAL_ITEM_KEY`, on **every** item:

~~~~json
"capital_item": {"gross": 120.0, "threshold": 50.0}
~~~~

- On a referred item it is an object: the gross that was compared, and the
  threshold it was compared with. **`threshold` is `null` where neither the
  client nor the firm has a usable figure.**
- On every other item it is `null`, stated rather than left out, following
  `vendor_key`: an absent key means an item written before this commit.
- A referred item is also `validation_status: "needs_review"`, so Desktop
  already holds it.
- Its `validation_notes` include one beginning **`capital item:`**, for
  example: `capital item: the classifier judged this a capital purchase and the
  gross of 120.00 is at or above the threshold of 50.00. Referred, not posted`.
- The constant's comment in `worker\publish.py` states the name and shape once.
- The fixture Desktop's harness reads, `tests\fixtures\published_item_needs_review.json`,
  was regenerated from a real poll with the test file's own
  `REGENERATE_REVIEW_FIXTURE=1` route. **The only change apart from the four
  volatile fields is `"capital_item": null`.** **The session that owns the
  Desktop harness should be told**, as the guard's own failure message asks.

### At or above, not strictly above

**Built: at or above, so £50.00 against a £50 threshold is referred.**

Paul said "over £50". The brief's own requirement 2 says "at or above". I chose
at or above for the direction of the error:

- a referral that was not needed costs Paul one look
- a posting that should have been a referral is the one thing Paul said must
  never happen

**It is a one-character change to `<=`**, and the mutation in section 5 shows
the at-the-threshold test catches it.

**Also decided:**

- **No threshold anywhere, or a client value that cannot be read, refers.** It
  is logged at WARNING or ERROR respectively.
- **A bad client value is not passed over to the firm's.** Somebody wrote a
  figure for that client, and it is not mine to replace.
- **A bool, a negative number and a non-finite number are not thresholds**,
  matching Desktop's own guard, which accepts a number of £0 or more.

---

## 4. Cost

- **Calls: no change.** Still one call per receipt that reaches layer 5, the
  same call as before.
- **Tokens: a small increase on each call**:
  - the prompt gains about 40 words
  - the reply schema gains one field with a one-sentence description
  - the reply gains one boolean

  **Estimate, not measured:** in the order of 100 extra input tokens and under
  10 extra output tokens per call. I have quoted no price, because I did not
  look one up.
- **Receipts answered by layers 0 to 4 make no call, as before.**

---

## 5. Tests and mutations

### Red first

`tests\test_capital_items.py` is new, with 18 tests. It was run against a stub
`worker\capital.py` that decided nothing, before the engine, pipeline, sweep
and publish changes existed:

~~~~text
SUBFAILED(looks_capital=True)  ...TheClassifierIsAskedTest::test_layer_five_passes_the_answer_on
SUBFAILED(looks_capital=False) ...TheClassifierIsAskedTest::test_layer_five_passes_the_answer_on
FAILED ...TheClassifierIsAskedTest::test_no_other_layer_says_capital
FAILED ...TheClassifierIsAskedTest::test_the_prompt_asks_and_no_capital_account_is_offered
FAILED ...TheClassifierIsAskedTest::test_the_reply_carries_a_required_capital_answer
SUBFAILED(case='client override') ...TheThresholdTest::test_where_it_comes_from
SUBFAILED(case='client null uses the firm') ...
SUBFAILED(case='client absent uses the firm') ...
SUBFAILED(case='a zero override is a figure') ...
FAILED ...OnThePollTest::test_exactly_at_the_threshold_is_referred
FAILED ...OnThePollTest::test_no_threshold_anywhere_refers
FAILED ...OnThePollTest::test_not_capital_is_unchanged_whatever_the_amount
FAILED ...OnThePollTest::test_over_the_threshold_is_referred
SUBFAILED(method='cash') ...OnThePollTest::test_the_accounting_method_is_not_consulted
SUBFAILED(method='accruals') ...
FAILED ...OnThePollTest::test_the_client_override_decides
FAILED ...OnThePollTest::test_the_key_is_null_on_every_other_item_and_spelt_null
FAILED ...OnThePollTest::test_under_the_threshold_is_an_ordinary_expense
FAILED ...OnTheSweepTest::test_over_the_threshold_is_referred
FAILED ...OnTheSweepTest::test_under_the_threshold_is_an_ordinary_expense
FAILED ...TheKeyTest::test_extra_for_states_it_on_every_item
FAILED ...TheKeyTest::test_the_name_and_that_it_is_an_item_key
22 failed, 3 passed, 5 subtests passed
~~~~

**What passed against the stub:** the 5 subtest passes are the five threshold
cases that expect None, which the stub returned. **Which 3 whole tests passed I
did not record**: my filter printed failures only. Nothing that passed against a
stub that decides nothing is evidence of the fix.

**The ordinary-path tests** ("under the threshold", "not capital") **were red
only because the key did not yet exist.** The evidence that the ordinary path is
unchanged is the rest of the suite, which still passes.

### Existing tests changed, each with the old wording struck

| Test | Why |
|---|---|
| `tests\test_layer5_context.py`, `_PromptRecorder.parse()` | it built a reply without `looks_capital`, which is now a required field |
| `tests\test_layer5_context.py`, `_prompt()` | it asserted the result was exactly `{"code", "name"}` |
| `tests\test_item_vendor_key.py`, `test_nothing_else_moves` | it pins `extra_for()`'s whole dict; `capital_item: None` added, as `line_item_count` was on 2026-11-14 |
| `tests\fixtures\published_item_needs_review.json` | regenerated, see section 3 |

### Mutations: thirteen, each anchored once, each one hunk, each restored byte for byte

| Mutation | Changed | Caught by, from the full lists |
|---|---|---|
| engine drops the answer | `looks_capital=ai_result.get("looks_capital") is True` to `False` | 7: the poll's referral tests, the sweep's over-threshold test, and `test_layer_five_passes_the_answer_on` (True) |
| field made optional | `Field(description=...)` to `Field(default=False, description=...)` | `test_the_reply_carries_a_required_capital_answer` only |
| prompt silent | the added paragraph removed | `test_the_prompt_asks_and_no_capital_account_is_offered` only |
| boundary strictly above | `gross < threshold` to `gross <= threshold` | `test_exactly_at_the_threshold_is_referred` only |
| no threshold posts | the guard inverted to post on a missing threshold | `test_no_threshold_anywhere_refers` only |
| client override ignored | `if raw is not None:` to `if False:` | 6: the override poll test and five threshold cases |
| bool accepted | the `isinstance(value, bool)` refusal removed | `case='a boolean is not a figure'` only |
| poll ignores the referral | `if capital_item is not None:` to `if False:` | 5: the poll's referral tests |
| poll keeps the expense | `categorisation = None` to `pass` | the same 5 |
| sweep ignores the referral | the same, on the sweep | the sweep's over-threshold test only |
| sweep status not set | `if fallbacks or capital_item is not None:` to `if fallbacks:` | the sweep's over-threshold test only |
| key always null | `CAPITAL_ITEM_KEY: dict(capital_item) if ... else None` to `None` | 7, including `test_extra_for_states_it_on_every_item` |
| engine reads no reply | `parsed.looks_capital is True` to `False` | `test_a_capital_reply_is_read_off_the_parsed_answer` only. **That test was added after the first twelve**; see mistake 2 |

**The full suite was green before the mutations: 1967 passed.** It was 1968
after the thirteenth test was added, and 1968 again after the commit, with one
more subtest because two new files are now tracked. **The commit adds files, so
the run after the commit is the one that counts.**

---

## Anything the brief did not settle

- **D1. A referral publishes no account at all, rather than `0061`.** The brief
  says a capital item "is written to assets" at `0061`. It also says it is
  referred and never posted by the system. I read the second as governing the
  pipeline: **Paul chooses `0061` in Desktop.** The pipeline names no capital
  account. That is also why a referral saves no categorisation, which has a
  safety reason too: see flag N2.
- **D2. The gross is compared with the threshold**, as requirement 2 says. See
  flag N3.
- **D3. No new run-summary key.** A referral counts under `review_flags_issued`,
  like every other review item. A separate key is easy to add if wanted.

## Flags

**N1. Only layer 5 is asked.**

- A receipt answered by a rule, a learned mapping or a fuzzy match (layers 0 to
  4) is never asked the capital question.
- **A dashcam from a supplier with a learned mapping goes straight to that
  supplier's expense account**, whatever it cost.
- This follows from the brief's own design ("the classifier can say") and from
  requirement 6, so it is not mine to change. **It is the largest gap in what
  this commit covers.**

**N2. A learned mapping to `0061` would post capital items with no
threshold.**

- If Paul resolves a referral as `0061` and ticks Remember, the client's mapping
  for that supplier becomes `0061`.
- Layer 1 then answers `0061` for every later receipt from that supplier, as an
  `ok` receipt, **posted, at any amount, without layer 5 or the threshold**.
- **Obvious fix:** refuse to learn a mapping to a capital account. That is a
  decision for Paul and the Desktop side, so it is not offered as mine.

**N3. Gross or net.** Requirement 2 says the gross. For a VAT-registered client
the asset's cost is normally the net. The comparison is one line in
`worker\capital.py`. **It is Paul's call**, and I have no view on which he
intended.

**N4. Desktop still hides the threshold for cash-basis clients.** Its comment
records Paul's 2026-09-12 rule that the threshold "has no effect at all" under
the cash basis, and the box is emptied. **Today's decision makes it apply on
both bases**, so the screen now says the opposite of what the pipeline does.
That is the consultant session's file.

**N5. The question's wording is mine and it is untested on real receipts.** How
well the model answers it decides most of this feature's value. A measurement
needs real OpenAI calls, which I did not make. **Offered:** a run of
`probe_extract.py` on a handful of known receipts, on your go-ahead, at one call
each.

**N6. `probe_extract.py`'s docstring says the live pipeline "still constructs
the engine with `enable_ai_fallback=False`"**. It now reads the firm's switch,
which is on. **Obvious fix:** strike that sentence. Comment only. **Offered.**

## My own mistakes

1. **The sweep edit script failed its own anchor check on the first run.** The
   16-space `confidence=` anchor matched inside the save call's 20-space line,
   which my re-indent had just created: the substring trap `CLAUDE.md`
   describes. **The script writes only at its end, so nothing was written.** I
   anchored on a leading newline and re-ran it, and confirmed `app.py` was
   unchanged in between.
2. **My first twelve mutations left one line untested**: the one that reads
   `looks_capital` off the model's parsed reply. The only recorder answered
   False, so turning that line to `False` would have survived. I found it by
   asking what had not been driven, not by a mutation. I added a test and a
   thirteenth mutation, which that test alone catches.
3. **I left a junk helper in the test file**, `classifier()`, unused, and removed
   it before the first run.
4. **In my first draft of this report I named which three tests passed against
   the stub.** I had not recorded it, because the run printed failures only. I
   caught it on reading the report back and corrected section 5.
5. **The first red run was a collection error**, because `worker\capital.py` did
   not exist. That is one red for everything, which is weak evidence. I added a
   stub module that decides nothing, so each behaviour showed its own failure.

## State at the end

- `feat/console-phase0` is at `aa211c7` locally and `e984433` on origin.
  **`aa211c7` is unpushed.**
- The staged handover rename is still staged.
- The other sessions' `.md` files, including the design note, are untouched.
- `firms.json`, `clients.json`, the chart bundle and the Desktop file were read
  only.
- No database writes and no OpenAI calls.
- This report is untracked.
