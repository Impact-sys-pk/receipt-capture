# Brief: the fingerprint tells a stale block from a real fault

Written 2026-12-27 at 09:07 GMT by the Cowork consultant session. Clock read in the reply that
states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-12-27_REPORT_claude_code_the_fingerprint.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired.

**Figures.** Enumerate each set yourself and print the enumeration whole. Where this brief states
what the consultant session read, check it against the code or the file and say in your report what
you found. Do not repeat a figure back from here.

**Nothing is pushed in this brief.**

**Full paths, every time.** Never write either product name bare. `CLAUDE.md` carries the rule.

---

## Why this exists

Section 6 of `C:\LastingImpact\receipt_capture\2026-12-26_REPORT_claude_code_the_check_compares_the_screen.md`
says the comparison you built cannot tell a hand edit from a fault, because both leave `savedAt`
alone, and proposes a fingerprint of the lines the totals were taken from. Paul read it and decided
to have it.

**The IntelliBooks half is built and in use.** It writes the fingerprint on every save. So the
contract is no longer one-sided: there is a real block in a real file for you to check against.

## Part 1. The serialisation, which is the whole contract

IntelliBooks builds one row per line of every transaction, in the file's own order, transactions
outer and lines inner:

    [transaction id, line accountId or null, line category or null, line amount]

It serialises the whole list with `JSON.stringify` and takes SHA-256 over the UTF-8 bytes, lower
case hex. The result is `displayedTotals.fingerprint`.

In Python the same rule is `json.dumps(rows, separators=(",", ":"), ensure_ascii=False)` and
`hashlib.sha256(...).hexdigest()`.

**The risk in this contract is number formatting, not the hash.** JavaScript and Python print some
numbers differently, and the amounts come out of `json.load`, so an amount that parses as an integer
and one that parses as a float do not print the same. Treat that as the thing to prove, not to
assume. **Prove it against a real file**: `displayedTotals.fingerprint` is already in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\Books\Client_007-books.json`,
written by IntelliBooks itself. Recompute it from the same file's transactions and say in your
report whether you got the same hex string. Do the same for every other books file that carries a
block, and say which ones did not.

**If the two cannot be made to agree on a real file, stop and report it.** Do not reshape the rule
to fit; the consultant session changes the IntelliBooks half.

## Part 2. What the fingerprint decides

The comparison itself does not change. The fingerprint decides only which of three things the
result says when the figures differ.

| Figures | Fingerprint | What is true | What the reason must say |
|---|---|---|---|
| agree | either | nothing is wrong | nothing, as now |
| differ | matches | IntelliBooks is reading a line differently from the generator. **Certain.** Its Trial Balance and SA103F export are wrong | that, with no talk of migrations |
| differ | differs | the books were edited after the figures were written. **Certain.** The ledger is right | open the client in IntelliBooks Desktop and press **Save books now** on the Dashboard, which writes fresh figures |
| differ | absent | as it stands today | the wording you already wrote |

**Save books now** is a new grey button on the right of the Dashboard heading in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
built 2026-12-27. It is the control your 2026-12-26 report said you could not name. Check it is
there and quote its label as you find it.

**Carry the fingerprint's answer on the result**, so the Dashboard can show which case it is without
reading the wording.

**Where the figures agree and the fingerprint differs, say nothing to Paul.** The block is stale but
still right, which is what a migration that changes no total looks like. Record it on the result and
leave it out of the reason.

**Judge for yourself whether the certain-fault case should stay `differs` or become `refused`**, and
say in your report which you chose and why. Two things bear on it, and neither settles it: the fault
case is now certain rather than likely, and `C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Ledger.bat`
and the Dashboard both learned exit code 7 and the word `differs` on 2026-12-26. The consultant
session has no view worth repeating here.

## Part 3. A block that will not read

A fingerprint that is not a string, or is empty, is the same class of fault as the ones your
`DisplayedTotalsUnreadable` already names. Treat it the same way and say so.

A block carrying totals and no fingerprint is not a fault: it is an older save, and it takes the
fourth row of the table above.

## Part 4. Tests

Red before green, with the failing output quoted, and a mutation per behaviour anchored once and
printing its own diff. The behaviours worth a mutation each: a fingerprint that matches with figures
that differ; a fingerprint that differs with figures that differ; a fingerprint that differs with
figures that agree; a block with no fingerprint; and the serialisation itself, where the mutation is
a change to the row order or the field order.

**One test must take its input from the real file, not from a fixture written by you.** A fixture
you build cannot prove that IntelliBooks and the pipeline agree, because you wrote both sides of it.

Run the whole suite and say what it returned.

## Part 5. Commit

`git add` for every new file, and run the whole suite again after any commit that adds one, because
two source guards sweep the git-tracked set rather than the working tree. Say what each run
returned.

**Check first whether `C:\LastingImpact\receipt_capture\generate_beancount.py` is still uncommitted.**
Flag 1 of your 2026-12-26 report says it was. Paul was given the command on 2026-12-26 and it is not
known here whether he ran it. Say what you found, and do not stage it either way.

---

## What is not yours

`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\IntelliBooks-Desktop-v3.html`,
which writes the block and shows the Dashboard line, and
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\App\Ledger.bat`. The chart of
accounts and the publish scripts in
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\`.

## One thing to weigh and report on rather than accept

Section 6 of your 2026-12-26 report also says `run()` rechecks a client only when its `savedAt`
moves, so a hand edit does not reach the Dashboard until the pipeline next restarts. The fingerprint
does not change that. **Say whether the fingerprint should also be a reason to recheck**, and what
it would cost to read it on every poll.
