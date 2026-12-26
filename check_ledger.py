r"""Check one client's ledger now. Item 70, amendments 627, 628 and 631.

`PROMPT_claude_code_2026-11-21_the_on_demand_ledger_check.md`. This is what
`Ledger.bat` runs before it opens Fava:

    .venv\Scripts\python.exe check_ledger.py Client_004

**It is the automatic route's check, not a second copy of it.** The client's
books file is found by `worker.ledger_check.books_files()` and checked by
`worker.ledger_check.check_one()`, which the pipeline's end-of-run check calls
too. That function carries the guard refusing a ledger folder beside the books.

## F21 governs this route as well

Paul's decision of 2026-11-21. F21's help text in IntelliBooks Desktop says Off
means Intellibills reads nothing under the practice root's IntelliBooks folder,
and that has to stay true. **The setting is checked before any path under that
folder is composed.** It is read from the firm record in
`OneDrive...\Intellibills\firms.json` at this script's own start, through
`config`, so a change on screen takes effect the next time this runs. The
pipeline sees it at its next start.

## What it prints

One line per fact, each `Key: value`, so a batch file can split on the first
`: ` and a person can read it as it stands. Times are shown in UK time and say
whether that is GMT or BST.

## Exit codes

    0  passed
    2  refused: by the generator, by Beancount, or the books would not read
    3  skipped: Beancount is not installed, the ledger was written unchecked
    4  no books file for that client id
    5  F21 Ledger check is Off, nothing was read
    6  could not start: wrong arguments, or the pipeline's settings refused
    7  differs: Beancount passed the ledger and IntelliBooks' own Trial Balance
       figures, written into the books when it saved, disagree with it.
       2026-12-26, `PROMPT_claude_code_2026-12-26_the_check_compares_the_screen.md`

1 is deliberately unused. It is what Python exits with on an uncaught
exception, so a batch file seeing it knows something went wrong that none of
the above describes.

## What it does not do

It does not write `ledger-check.json`. That file is the pipeline's, written by
the automatic route, and the Dashboard reads it. A check from here prints its
result and exits.
"""

from __future__ import annotations

import sys
from pathlib import Path

from worker import ledger_check, london_time

EXIT_PASSED = 0
EXIT_REFUSED = 2
EXIT_SKIPPED = 3
EXIT_NO_SUCH_CLIENT = 4
EXIT_LEDGER_CHECK_OFF = 5
EXIT_CANNOT_START = 6
EXIT_DIFFERS = 7

_BY_OUTCOME = {
    ledger_check.PASSED: EXIT_PASSED,
    ledger_check.REFUSED: EXIT_REFUSED,
    ledger_check.SKIPPED: EXIT_SKIPPED,
    ledger_check.DIFFERS: EXIT_DIFFERS,
}

#: The `IntelliBooks figures` line, by the result's `displayed_totals`.
_FIGURES = {
    ledger_check.AGREED: "agreed with the ledger",
    ledger_check.DIFFERS: "differ from the ledger",
    ledger_check.ABSENT: (f"not compared, because the books file carries no "
                          f"{ledger_check.TOTALS_KEY}. IntelliBooks writes them when the client "
                          "is next opened and saved in IntelliBooks Desktop"),
    None: "not compared, because the ledger was not checked",
}

#: Seconds, because a person comparing this against the time they pressed Save
#: wants them.
_TIME_FORMAT = "%Y-%m-%d %H:%M:%S %Z"

_USAGE = "Usage: check_ledger.py CLIENT_ID, for example: check_ledger.py Client_004"


def _uk(value) -> str:
    moment = london_time.to_london(value)
    if moment is None:
        return str(value)
    return moment.strftime(_TIME_FORMAT) + " (UK time)"


def _load_config():
    """The pipeline's own settings. Imported here so a refusal is printed."""
    import config
    return config


def check(client_id: str, *, books_dir: Path, charts_dir: Path, ledger_dir: Path,
          now=None, out=None) -> int:
    """Find one client's books, check them, print the result, return the code.

    Only reached once F21 has been read as On.
    """
    out = out or sys.stdout
    now = now or ledger_check._utc_now
    present = ledger_check.books_files(books_dir)
    if client_id not in present:
        print(f"Ledger check for {client_id}: no books file", file=out)
        print(f"There is no books file for {client_id} in {books_dir}, "
              f"so nothing was checked.", file=out)
        print(f"Books files there: {', '.join(present) or 'none'}", file=out)
        return EXIT_NO_SUCH_CLIENT

    result = ledger_check.check_one(present[client_id], Path(charts_dir), Path(ledger_dir), now)
    outcome = result["outcome"]
    saved = result["books_saved_at"]
    print(f"Ledger check for {client_id}: {outcome}", file=out)
    print(f"Reason: {result['reason'] or 'none'}", file=out)
    print(f"Ledger file: {result['ledger_file'] or 'none'}", file=out)
    if result["ledger_generated_at"]:
        print("Ledger written: yes, by this check", file=out)
    else:
        print("Ledger written: no, so any ledger file already there is from an "
              "earlier check", file=out)
    print(f"Books last saved: {_uk(saved) if saved else 'not recorded in the books'}", file=out)
    print(f"IntelliBooks figures: {_FIGURES[result['displayed_totals']]}", file=out)
    for d in result["differences"]:
        print(f"Difference: {d['account']}, IntelliBooks {d['intellibooks']}, "
              f"ledger {d['ledger']}", file=out)
    print(f"Checked at: {_uk(result['checked_at'])}", file=out)
    return _BY_OUTCOME[outcome]


def main(argv=None, *, now=None, out=None) -> int:
    out = out or sys.stdout
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1 or not argv[0].strip():
        print(_USAGE, file=out)
        return EXIT_CANNOT_START
    client_id = argv[0].strip()

    try:
        config = _load_config()
    except Exception as exc:  # a settings refusal is words, not a traceback
        print(f"Ledger check for {client_id}: could not start", file=out)
        print(f"The pipeline's settings refused, so nothing was checked. {exc}", file=out)
        return EXIT_CANNOT_START

    # F21 first. Nothing under IntelliBooks is composed before this line.
    if not config.LEDGER_CHECK:
        print(f"Ledger check for {client_id}: off", file=out)
        print(f"Ledger check is Off for this firm in {config.FIRMS_JSON}, so Intellibills "
              f"reads nothing under {config.INTELLIBOOKS_ROOT} and nothing was checked.",
              file=out)
        print("To turn it on: IntelliBooks Desktop, the Firm Settings tab, the IntelliBooks "
              "Settings card, Ledger check, set to On, then Save.", file=out)
        return EXIT_LEDGER_CHECK_OFF

    return check(
        client_id,
        books_dir=config.INTELLIBOOKS_ROOT / config.LEDGER_BOOKS_FOLDER_NAME,
        charts_dir=config.INTELLIBOOKS_ROOT / config.LEDGER_CHARTS_FOLDER_NAME,
        ledger_dir=config.LEDGER_DIR,
        now=now,
        out=out,
    )


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    sys.exit(main())
