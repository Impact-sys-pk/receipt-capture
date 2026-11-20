# Brief: three one-line fixes

Written 2026-11-14 by the consultant session, after reading
`2026-11-14_REPORT_claude_code_duplicates_and_two_flags.md` in full and
verifying its claims in the code.

**Three parts, one commit each, in this order.** All three are Paul's decisions
of 2026-11-14, each put to him separately.

Read `CLAUDE.md`'s "How this project is worked" section first if you have not
this session.

---

## Part 1. The bank attachment. Paul's decision: add it

You flagged this at the top of your report and offered the one-line fix. He
said add it.

**His reason, and it is the one to build to**: his rule's test is whether there
is anything to retry. `ok` means the document worked, so a second copy is a
duplicate. `failed`, `needs_review`, `retry_exhausted` and `possible_duplicate`
all mean the operator is giving it another go. **A `bank_attachment` is
finished work as well**: it is filed against a posted transaction, so it
belongs with `ok` rather than with the retry statuses.

**What the consultant session verified before putting it to him**, so you are
not being handed a claim you cannot check: `config.BANK_ATTACHMENT_STATUS` is a
status of its own, so `find_ok_by_hash()` cannot match it; and
`worker\client_copy.py` lets `bank_attachment` past alongside `OK_STATUS` to
the client folder copy, which is what writes `filed_path`, which is what the
old `is_recorded_and_filed()` asked. **Check both yourself rather than
repeating them.**

Build it as you described: the status set read from `config`, not as a literal.

**Say in the report what the refusal looks like on each of the three routes for
a `bank_attachment` match**, because the log lines you rewrote in part 2 of the
last brief name an `ok` receipt in terms.

---

## Part 2. The dead branch in `process_extraction_result()`. Paul's decision: do it

`worker\extraction_pipeline.py` lines 355 to 360, read today by the consultant
session:

    validation = validation._replace(
        status="possible_duplicate"
    ) if hasattr(validation, '_replace') else type(validation)(
        status="possible_duplicate",
        notes=notes
    )

`ValidationResult` in `worker\validation\rules.py` is a dataclass with `status`
and `notes` and no `_replace`, so the first arm never runs.

**AND IT IS WORSE THAN DEAD, WHICH IS THE PART WORTH BUILDING AGAINST.** The
first arm passes no `notes`. If anything ever did reach it, it would throw away
the reference-number note you added in commit `659b699` the same evening. So
this is not only a tidy-up of an unreachable line.

Build the `ValidationResult` directly. **Enumerate what `validation` can be at
that point from the syntax tree rather than assuming one type**, and say what
you found.

---

## Part 3. The practice's real name in the test world. Paul's decision: change it

**HIS RULE, 2026-11-14, IN HIS WORDS, AND IT IS THE WHOLE OF THIS PART: "The
only time I want to see the name IntelliTax is with reference to my firm. That
is the firm with reference firm001."**

**So: `Intellitax`, in any casing, and `intellitax.co.uk` may appear only where
they refer to the real practice. In the test world they may not appear at all
as data.** Prose in a docstring or a comment that is about the real firm, or
about the history of the `INTELLITAX` id, is a reference to his firm and stays
as written. He said so in terms.

**He did not consent to his firm's name being used as test data and it should
never have been there.** `tests\test_resolution_service.py` has carried an
invented operator, `clare@intellitax.co.uk`, since commit `60df040` on
2026-07-27, which the consultant session established from `git log -S`. A
session needed a plausible actor and made one up on his real domain. Do not
replace it with another invented person on any domain of his.

**The replacements, decided so you do not have to choose:**

- the firm name becomes `Test Firm`, which `tests\live_paths.py` already uses;
- the actor becomes `operator@example.com`. `example.com` is reserved by RFC
  2606 and can never be a real address.

**THE SET IS TWO FILES, NOT ONE.** Your report named
`tests\test_step10d_pipeline.py`. The consultant session enumerated
`intellitax`, case-insensitive, across `tests\` excluding `.history\`, and
found a second file holding it as test DATA rather than as prose:

- `tests\test_step10d_pipeline.py` lines 441, 442 and 446: a pretend firm
  record whose `name` is `"Intellitax"`, and an assertion on that name.
- `tests\test_resolution_service.py` lines 1072 and 1075:
  `actor="clare@intellitax.co.uk"`, a pretend actor on the practice's real
  email domain, and the assertion on it.

**Count again yourself and do not use the two files above as the set.** Parts 1
and 2 of this brief may add more, and the consultant session's enumeration is a
`grep` rather than a syntax-tree walk, so it cannot tell a string constant from
a comment the way yours does.

**The rest of the hits are prose** about the `INTELLITAX` id, in docstrings and
comments, including in `config.py`, and they are history that stays as written.
Leave them. Change test DATA only: a firm name, an actor, an address, anything
the test world would write to disk or into an event row.

**The replacement name is `Test Firm`**, which `tests\live_paths.py` already
uses. Pick a plainly fake domain for the actor and say which you chose.

### AND THE GUARD IS EXTENDED, WHICH IS THE HALF THAT STOPS IT COMING BACK

**Paul's instruction, 2026-11-14, on being told the prose mentions stay: "Just
make sure there's no resurrection."**

`tests\test_test_firm_id.py`, which you wrote in part 4 of the last brief,
already refuses `INTELLITAX` and `FIRM001` in a string constant in any test
file outside the two allowed names, docstrings excluded, read off the syntax
tree. **The consultant session read that file today and the guard holds for the
ids.** It does not cover the practice's real NAME or its email domain, so
nothing stops the next sweep putting those back.

**Extend that same guard rather than writing a second one**, which is this
project's rule about two guards over one set. It must also refuse, in a test
file's string constants outside docstrings:

- the practice's real name, matched case-insensitively, so `Intellitax`,
  `INTELLITAX` and `intellitax` are one rule rather than three;
- its real email domain, `intellitax.co.uk`.

**Allow it in a docstring or a comment**, as the existing guard does: the prose
about the old id is history and stays as written, and Paul said so in terms.

**Prove the extension by mutation**, since it is being written after the change
again: put the firm name back in `tests\test_step10d_pipeline.py` and the
actor back in `tests\test_resolution_service.py`, one at a time, and show the
guard failing on each and naming the line.

**Say whether the existing `MAY_NAME_FIRM001` exemption list needs an entry for
the name**, and if it does, say which file and why that file is about the real
practice rather than about a pretend one.

**The reason, and it is the same one as flag F6's.** F6 took the practice's
real firm **id** out of the test world on 2026-11-14, because a test write that
escaped the root redirect would land under his firm's own identifier and look
like real data. **Nobody then asked whether the same argument applied to the
name**, so the fix was scoped to ids because the flag was about ids. It does
apply.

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

One report covering all three parts, to
`2026-11-14_REPORT_claude_code_three_one_line_fixes.md` in the repository root,
uncommitted. Say which commit each part is in.

Commit on `feat/console-phase0`. Do not push.

**You do not mark anything built in `2026-07-25_BUILD_STATUS.md`, and you do
not close anything in `2026-11-14_LIST_outstanding_items.md`.** The consultant
session verifies the work against the code and writes both files.
