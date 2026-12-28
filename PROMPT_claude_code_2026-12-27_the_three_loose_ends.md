# Brief: the three loose ends of today's key changes

Written 2026-12-27 at 13:24 GMT by the Cowork consultant session. Clock read in the reply that
states the time.

**Report to `C:\LastingImpact\receipt_capture\2026-12-27_REPORT_claude_code_the_three_loose_ends.md`.**

**Do not mark anything in `2026-07-25_BUILD_STATUS.md`.** The consultant session verifies and marks.

**Flag, do not fix.** Anything wrong you meet that this brief does not ask about is reported, not
repaired.

**Figures.** Enumerate each set yourself and print the enumeration whole. Where this brief states
what the consultant session read, check it against the code and say in your report what you found.
Do not repeat a figure back from here.

**Nothing is pushed in this brief.**

**Full paths, every time.** Never write either product name bare. `CLAUDE.md` carries the rule.

---

## Why this exists

Today's three commits, `d16733d`, `393e824` and `8ee6e12`, left three things named in reports and
not built. Paul's instruction is to build them rather than go on recording them. Two are yours to
judge and one is a plain correction.

## Part 1. The comment that is now wrong

`C:\LastingImpact\receipt_capture\app.py`, the `#:` comment above `_LEDGER_STATE`. The consultant
session read it: it runs over two lines and the wrong words are on the second, not the first.

It says a client is checked again only when its books are saved. Since `393e824` and `8ee6e12` a
client is checked again when its books file changes at all, hand edits included, or when anything in
the charts folder changes.

**Correct it to say what the code now does.** Your own wording.

## Part 2. The result file, if it is deleted

Section 5 of `C:\LastingImpact\receipt_capture\2026-12-27_REPORT_claude_code_the_chart_in_the_key.md`
says `run()` writes the result file only when it checked someone, something has gone, or it is the
first run, so deleting it leaves the Dashboard with no result until something changes or the
pipeline restarts. It calls the fix one condition.

**Build it.** Say in your report what the Dashboard shows in the gap today, because that decides
whether this was ever visible to Paul or only to a reader of the folder.

## Part 3. The ledger file, if it is hand-edited or deleted

The same section says a ledger file edited in Fava's own editor or deleted stays that way until that
client's books or a chart change, and that `Ledger.bat` is unaffected because `check_ledger.py`
regenerates it first.

**Judge whether this is worth building at all, and say why either way.** Two things bear on it. The
file is an output, regenerated from inputs that are both keyed, so nothing is lost by it going
stale, and the one route Paul actually uses already regenerates it. Against that, a Fava session
opened another way shows figures that are not the books'. **If your answer is that it is not worth
building, say so plainly and build nothing**: a step that changes no behaviour and blocks nobody is
not worth the work, and this project has cancelled two before.

If you do build it, do not make it cost a read of every ledger file on every poll without saying
what that costs.

## Part 4. Tests and commit

Red before green for anything you build, with the failing output quoted, and a mutation per
behaviour anchored once and printing its own diff. A comment correction needs no test.

Run a baseline before you change anything. `git add` for every new file, and run the whole suite
again after any commit that adds one, because two source guards sweep the git-tracked set rather
than the working tree. Say what each run returned.

---

## What is not yours

Anything under
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliBooks\` or
`C:\Users\PDK7\OneDrive - Intellitax Accounting Limited\IntelliCharts\`.
