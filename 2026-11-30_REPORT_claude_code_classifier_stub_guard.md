# The classifier test stub is held to the real signature

Claude Code, 2026-11-30, from `PROMPT_claude_code_2026-11-30_classifier_stub_signature_guard.md`.

**One file changed:** `tests\test_attachments_stage_one.py`. No production code. Its own commit
on `feat/console-phase0`, hash below. `2026-07-25_BUILD_STATUS.md` was not touched.
`.env.example` shows as modified in the working tree; I did not change it and it is not in this
commit.

## What I read

- The brief, whole.
- `worker\classification.py`: `HaikuClassifier.__init__()`, `_get_client()` and `classify()`,
  including how it handles an exception from the call.
- `tests\test_attachments_stage_one.py`: `FakeMessages`, `haiku()` and `TheCallTest`.
- `tests\classifier_default.py`: `AlwaysReceipt` and the autouse fixture.
- Every OpenAI client stand-in in `tests\`, listed in section 4.
- The installed SDKs, by `inspect.signature` only: `anthropic` 2.14.0 and `openai` 2.34.0.

## 1. Where the stub is

I looked for every test stand-in that reaches the Anthropic SDK: every `HaikuClassifier(` with a
`client`, every `messages=` client and every `def create(` in `tests\`. **There is one**:
`FakeMessages` in `tests\test_attachments_stage_one.py`, handed to `HaikuClassifier` by `haiku()`
and used by `TheCallTest`.

`AlwaysReceipt` in `tests\classifier_default.py` replaces the whole classifier for every other test
and never reaches a client, so it needs nothing. The `create()` in `tests\test_list_reply.py`
stands in for OpenAI, section 4.

## 2. What I built

`FakeMessages.create()` now binds its keywords to `inspect.signature` of
`anthropic.resources.messages.Messages.create` before it does anything else, held as
`FakeMessages.REAL_CREATE`.

- A keyword the real method does not have raises `TypeError` there, as the real SDK does. A
  required keyword missing also raises.
- **`anthropic` is imported for the signature only.** Nothing in it is instantiated or called.
- **It is the installed version, not a list.** `requirements.txt` asks only `anthropic>=2.14.0`,
  so the check follows whatever runs live.
- **It is in the stub**, so every test that drives `classify()` through `haiku()` checks it.
- Not checked, as the brief accepts: the shape inside `messages`.

## 3. Evidence

### Red before green

Three new tests in `TheStubIsHeldToTheRealSignatureTest`, written before the stub changed:

- `test_a_keyword_the_real_sdk_refuses_is_refused`: `temperature=0` raises `TypeError` naming it.
- `test_a_keyword_the_real_sdk_takes_is_taken`: `system=` is accepted. This guards the other way,
  a check that refuses too much.
- `test_it_is_the_installed_signature_and_not_a_list`: `REAL_CREATE` equals the installed
  signature.

Against the loose stub, 2 failed and 1 passed:

```
E       AssertionError: TypeError not raised
E       AttributeError: type object 'FakeMessages' has no attribute 'REAL_CREATE'
```

The one that passed was `test_a_keyword_the_real_sdk_takes_is_taken`, which a stub that accepts
everything passes by design. After the change: `tests\test_attachments_stage_one.py`, 76 passed.

### The mutation

`temperature=0` put back into `worker\classification.py`, the anchor asserted to match once, the
whole suite run, the file restored byte for byte. Harness:
`C:\Users\PDK7\AppData\Local\Temp\claude\43687783b5645321\2add91fa-12a1-4ac9-865b-9d453d061e9c\scratchpad\mutate_temperature.py`.

```
md5 before a6af37ad54ac7e8cc6041e922e3cdf6a
anchor matches 1
--- worker\classification.py
+++ worker\classification.py (mutated)
@@ -310,2 +310,3 @@
                     max_tokens=MAX_TOKENS,
+                    temperature=0,
                     messages=[{"role": "user", "content": [
ERROR    worker.classification:classification.py:367 classifier unavailable, documents will wait: the classifier failed after 3 attempts: got an unexpected keyword argument 'temperature'
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_a_blip_that_clears_is_answered
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_a_failing_service_is_retried_then_unavailable
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_a_refused_document_is_an_other_attachment_for_review
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_a_refused_key_is_unavailable_at_once
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_an_answer_carries_its_token_counts
FAILED tests/test_attachments_stage_one.py::TheCallTest::test_the_poll_classifier_stops_asking_after_one_failure
6 failed, 2363 passed, 2 skipped, 1865 subtests passed in 223.63s (0:03:43)
md5 after  a6af37ad54ac7e8cc6041e922e3cdf6a IDENTICAL
```

**The ERROR line is the live fault reproduced**: the same "documents will wait" the pipeline
logged for eleven weeks. **Six tests catch it, all in `TheCallTest`, and nothing else does**,
which is right: they are the only tests that drive the real `classify()` through a client.

### The suite

Before the commit: 2369 passed, 2 skipped, 1865 subtests. After it: in section 6.

## 4. Flag, not fixed: the OpenAI stubs are as loose

**Two kinds of OpenAI stand-in, enumerated** by searching `tests\` for `completions`,
`._client =` and a `SimpleNamespace` client.

**Loose, the same fault as `FakeMessages` had.** Each is `create=lambda **kwargs: ...` or
`def create(**kwargs)`, accepting any keyword, all standing in for the receipt extractor's
`self._client.chat.completions.create` in `worker\extraction\openai_vision.py`:

| File | Stand-ins |
|---|---|
| `tests\test_date_disambiguation.py` | 2 |
| `tests\test_vat_swap.py` | 2 |
| `tests\test_declined_receipt_no_retry.py` | 1 |
| `tests\test_raised_extraction.py` | 1 |
| `tests\test_list_reply.py` | 1, in `_FakeVision` |

**Tighter, but held to a copy.** `_PromptRecorder.parse()` in `tests\test_layer5_context.py`, for
the layer 5 call, has an explicit keyword-only signature: `model`, `messages`,
`response_format`, `temperature`, `seed`. An unknown keyword fails there. But it is a hand-written
copy, so if the SDK dropped one of those five, the stub would still take it.

**Today neither live call is affected.** Read from the installed `openai` 2.34.0 with
`inspect.signature`, nothing called:

- the extractor passes `model`, `messages`, `max_tokens`, all accepted by
  `chat.completions.create`;
- the layer 5 call passes the five above to `client.beta.chat.completions.parse`. In 2.34.0,
  `beta.chat` returns the same `Chat` class as `client.chat`, so that call reaches
  `Completions.parse`, which takes all five.

**Recommendation:** the same change in each. Seven extractor stand-ins in five files would share
one helper built on `openai.resources.chat.completions.Completions.create`'s signature.
`_PromptRecorder.parse()` would bind to `Completions.parse` instead of its own list. Paul
decides. Nothing changed.

## 5. Mistakes, mine

- **I briefly thought the layer 5 call could not work at all.** My first check looked for an
  `openai.resources.beta.chat.completions` module, found none in 2.34.0, and counted the five
  keywords as unknown. That was the wrong test. Following `Beta.chat` in the SDK's own source
  showed it returns the same `Chat` class as `client.chat`. Nothing was reported or changed on
  the strength of the first reading.

## 6. Commit

**`413fb0d`** on `feat/console-phase0`: `test(classification): the Anthropic stub refuses what
the real SDK refuses`. One file, `tests\test_attachments_stage_one.py`.

**Suite after the commit:** 2369 passed, 2 skipped, 1865 subtests, the same as before it. No file
was added, so the two guards that read the committed file set saw nothing new.

This report is committed after it, on its own. **Not pushed**: the brief does not ask for a push.

**Confidence: high** that a keyword the installed `anthropic` refuses now fails the tests, because
the mutation that put back the exact keyword that broke production turned six tests red and the
file came back byte-identical.
