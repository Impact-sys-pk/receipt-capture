# Claude Code brief: the classifier test stub checks its keywords against the real signature

Written by the consultant session, Cowork, 2026-11-30 20:45 GMT, chat "7 Uber statement batch".
Approved by Paul on 2026-11-30, from your own recommendation in your reply of 18:58 GMT.

## 1. What this fixes

`temperature=0` sat on the Haiku classification call from 2026-09-12 to 2026-11-30 and the
real SDK never accepted it. Every real call raised TypeError. 2,358 tests passed throughout,
because the test stub for the Anthropic client accepts any keyword argument and checks none.

The fault is the stub, not the parameter. The parameter is already removed, commit `e183a1e`.

## 2. What to build

The test stub for the Anthropic client checks the keyword arguments it is given against the
real `Messages.create` signature before doing anything, and fails the way the real SDK fails
when a keyword is not in it.

- Import `anthropic` for the signature only. Never call it.
- Check against whatever version is installed, not a hardcoded list. `requirements.txt` reads
  `anthropic>=2.14.0`, so the installed version is what runs live and is what the check must
  follow.
- The check is in the stub, not beside it, so it fires on every path the tests already drive.

## 3. What it does not have to do

- It does not have to validate the shape inside `messages`. Accepted.
- It does not have to cover the OpenAI extractor's stubs. See section 6.

## 4. Where it goes

You find it. The consultant session has not read the stub and is not naming a file or a class
for it. What is established here, read on Paul's machine on 2026-11-30: `HaikuClassifier.__init__`
in `worker\classification.py` takes a `client` argument documented "for tests: never real", and
`classify()` reaches the SDK as `client.messages.create(...)`. The stub is whatever stands in
for that `client`.

## 5. Evidence

- Red before green, with the failing output quoted.
- Then the mutation: put `temperature=0` back into `worker\classification.py`, run the suite,
  show the guard goes red and which tests catch it, and take it out again. Print the diff.
  Confirm the file is byte-identical to its starting state afterwards.
- Run the whole suite after the commit as well as before it, because this change adds a file
  if you put the guard in a new one.

## 6. Flag, do not fix

You wrote that you have not checked whether the OpenAI extractor's test stubs are as loose.
Do not change them in this task. If you look and they are, report it and stop there. Paul
decides.

## 7. Commit and report

- Its own commit on `feat/console-phase0`.
- Report to `C:\LastingImpact\receipt_capture\2026-11-30_REPORT_claude_code_classifier_stub_guard.md`.
- Do not mark any step in `2026-07-25_BUILD_STATUS.md`. The consultant session marks steps.
