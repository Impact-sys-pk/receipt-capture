r"""The pipeline checks the ledger. Item 69, amendments 627 and 628, 2026-11-20.

`PROMPT_claude_code_2026-11-20_the_pipeline_checks_the_ledger.md`.

IntelliBooks has been a double entry ledger since 2026-11-19, and
`generate_beancount.py` turns a client's books into a Beancount file so that
somebody else's software can say whether it balances. **Nothing ran it until
this.** At the end of every run, where the firm has turned F21 `ledger_check` on,
this writes each changed client's ledger and checks it with Beancount's own
loader, which runs the same checks as `bean-check`, in this process.

## Which clients

Those whose books' `savedAt` has moved since this process last checked them,
and **every client on the first run of the process**. The setting is read at
start, so the first run after it is turned on is a first run of the process;
so is the first run after any restart, which costs well under a second.

## What it writes

The ledger, `<client_id>.beancount`, into the ledger folder, and one result per
client into the result file IntelliBooks reads. **A result is kept until that
client is checked again**, so an unchanged client keeps the result of the last
time it was looked at; a client whose books file has gone drops out.

    {"clients": {"Client_004": {
        "client_id": "Client_004",
        "outcome": "passed" | "refused" | "skipped",
        "reason": null | "why, in words",
        "checked_at": "2026-11-20T22:00:00+00:00",
        "ledger_generated_at": null | "2026-11-20T22:00:00+00:00",
        "books_saved_at": null | "2026-11-20T14:18:35.865Z",
        "ledger_file": "C:\\IntelliBooks\\ledger\\Client_004.beancount"}}}

`refused` is the generator refusing the books, Beancount rejecting the file, or
the books file not reading at all. `skipped` is Beancount not being installed:
the file is written and not checked. **`ledger_generated_at` is null when no
file was written by this check**, which is a generator refusal or an unreadable
books file; whatever file is already in the ledger folder is then older than
the result says.

## The log

`run.log` gets a line only on a refusal. A pass every five minutes is a log
nobody reads, which `CLAUDE.md` records as how a check stops being a check.

## Beancount is optional

~~It is pinned in `requirements-dev.txt` and not in `requirements.txt`, so it is
imported inside the check and never at module level.~~ **Corrected 2026-11-21:
it has been in `requirements.txt` since commit `d5b255b`, amendment 632.** It is
still imported inside the check and never at module level, because a machine
without it must still start the pipeline: the ledger is written and the check
is reported `skipped`.

## Two routes, one check

`check_one()` and `books_files()` are public because `check_ledger.py`, the
on-demand route `Ledger.bat` runs, calls them too. Item 70, 2026-11-21. **The
guard against a ledger folder beside the books lives in `check_one()` and
nowhere else**, so neither route can carry a copy of it that drifts.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path

import generate_beancount

logger = logging.getLogger(__name__)

#: The suffix of a live books file. Backups beside it end `.bak-...` or
#: `.superseded-...` and do not match.
BOOKS_SUFFIX = "-books.json"

PASSED = "passed"
REFUSED = "refused"
SKIPPED = "skipped"

#: How many of Beancount's errors to name in a reason before counting the rest.
_REASON_ERRORS = 3


class State:
    """What this process has checked, by client, as the `savedAt` it checked.

    `seen` is None until the first run, which is what makes the first run take
    every client, including one whose books carry no `savedAt` at all.
    """

    def __init__(self):
        self.seen: dict[str, object] | None = None
        self.results: dict[str, dict] = {}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _beancount_reason(errors) -> str:
    named = []
    for e in errors[:_REASON_ERRORS]:
        line = (getattr(e, "source", None) or {}).get("lineno")
        message = str(getattr(e, "message", e)).strip()
        named.append(f"line {line}: {message}" if line else message)
    more = len(errors) - len(named)
    return "Beancount rejected the ledger. " + "; ".join(named) + (
        f"; and {more} more" if more > 0 else "")


def books_files(books_dir: Path) -> dict[str, Path]:
    """Every live books file in `books_dir`, keyed by the client id in its name.

    The one enumeration both routes use. Backups beside the books end
    `.bak-...` or `.superseded-...` and do not match. A folder that does not
    exist gives an empty answer rather than raising.
    """
    return {p.name[: -len(BOOKS_SUFFIX)]: p
            for p in sorted(Path(books_dir).glob("*" + BOOKS_SUFFIX))}


def check_one(books_file: Path, charts_dir: Path, ledger_dir: Path, now=_utc_now) -> dict:
    """Generate and check one client. Returns its result; never raises.

    Called by `run()` here and by `check_ledger.py`. Was `_check_one()` until
    the second caller arrived, 2026-11-21.
    """
    client_id = books_file.name[: -len(BOOKS_SUFFIX)]
    result = {"client_id": client_id, "outcome": REFUSED, "reason": None,
              "checked_at": None, "ledger_generated_at": None,
              "books_saved_at": None, "ledger_file": None}
    try:
        books = json.loads(books_file.read_text(encoding="utf-8"))
        result["books_saved_at"] = books.get("savedAt")
        client_id = books.get("client_id") or client_id
        result["client_id"] = client_id
        target = ledger_dir / f"{client_id}.beancount"
        result["ledger_file"] = str(target)

        # generate_beancount.py's own guard: never write beside the books.
        root = generate_beancount.guarded_root(books_file)
        resolved = ledger_dir.resolve()
        if resolved == root or root in resolved.parents:
            raise generate_beancount.Refused(
                f"the ledger folder {ledger_dir} is inside {root}, beside the books")

        chart = {}
        if books.get("chartSource"):
            chart_file = charts_dir / books["chartSource"]
            if chart_file.exists():
                chart = generate_beancount.load_chart(chart_file)
        text = generate_beancount.generate(books, chart)

        ledger_dir.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
        result["ledger_generated_at"] = now()

        try:
            from beancount import loader
        except ImportError:
            result["outcome"] = SKIPPED
            result["reason"] = ("Beancount is not installed, so the ledger was written "
                                "and not checked. It is in requirements.txt.")
        else:
            _, errors, _ = loader.load_file(str(target))
            if errors:
                result["reason"] = _beancount_reason(errors)
            else:
                result["outcome"] = PASSED
    except generate_beancount.Refused as exc:
        result["reason"] = f"The books were refused, so no ledger was written. {exc}"
    except Exception as exc:  # one client must never stop the others
        result["reason"] = f"{type(exc).__name__}: {exc}"
    result["checked_at"] = now()
    return result


def _write_results(path: Path, results: dict) -> None:
    """Whole file, replaced in one step, so IntelliBooks never reads half of it."""
    payload = {"clients": {k: results[k] for k in sorted(results)}}
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def run(state: State, *, books_dir: Path, charts_dir: Path, ledger_dir: Path,
        result_path: Path, now=_utc_now) -> list[str]:
    """Check every client whose books changed. Returns the clients checked.

    Only called when F21 is on: the caller decides that, so that off never
    reaches a line that composes a path under IntelliBooks.
    """
    first = state.seen is None
    seen = {} if first else state.seen
    present = books_files(books_dir)

    checked = []
    for key, books_file in present.items():
        try:
            saved_at = json.loads(books_file.read_text(encoding="utf-8")).get("savedAt")
        except Exception:
            # Unreadable, so no savedAt. Keyed on the file's own modification
            # time, so it is reported once and again only when the file changes,
            # rather than refused and logged on every run.
            saved_at = ("unreadable", books_file.stat().st_mtime_ns)
        if not first and key in seen and seen[key] == saved_at:
            continue
        result = check_one(books_file, Path(charts_dir), Path(ledger_dir), now)
        seen[key] = saved_at
        state.results[key] = result
        checked.append(key)
        if result["outcome"] == REFUSED:
            logger.warning(f"ledger check refused {result['client_id']}: {result['reason']}")

    gone = [k for k in state.results if k not in present]
    for k in gone:
        del state.results[k]
        seen.pop(k, None)
    state.seen = seen

    if checked or gone or first:
        _write_results(Path(result_path), state.results)
    return checked
