r"""The pipeline checks the ledger. Item 69, amendments 627 and 628, 2026-11-20.

`PROMPT_claude_code_2026-11-20_the_pipeline_checks_the_ledger.md`.

IntelliBooks has been a double entry ledger since 2026-11-19, and
`generate_beancount.py` turns a client's books into a Beancount file so that
somebody else's software can say whether it balances. **Nothing ran it until
this.** At the end of every run, where the firm has turned F21 `ledger_check` on,
this writes each changed client's ledger and checks it with Beancount's own
loader, which runs the same checks as `bean-check`, in this process.

## Which clients

~~Those whose books' `savedAt` has moved since this process last checked them,~~
**Those whose books file has changed since this process last checked them**,
by its modification time or the SHA-256 of its bytes, from 2026-12-27,
`PROMPT_claude_code_2026-12-27_the_recheck.md`. A hand edit leaves `savedAt`
alone, so keyed on that it reached the Dashboard only at the next restart.
**Every client when anything in the charts folder changes**, from later the
same day, `PROMPT_claude_code_2026-12-27_the_chart_in_the_key.md`: a ledger is
generated from the books and the chart they name, and a republished chart
moved nothing until a restart. And **every client on the first run of the
process**. The setting is read at
start, so the first run after it is turned on is a first run of the process;
so is the first run after any restart, which costs well under a second.

## What it writes

The ledger, `<client_id>.beancount`, into the ledger folder, and one result per
client into the result file IntelliBooks reads. **A result is kept until that
client is checked again**, so an unchanged client keeps the result of the last
time it was looked at; a client whose books file has gone drops out.

    {"clients": {"Client_004": {
        "client_id": "Client_004",
        "outcome": "passed" | "refused" | "skipped" | "differs",
        "reason": null | "why, in words",
        "checked_at": "2026-11-20T22:00:00+00:00",
        "ledger_generated_at": null | "2026-11-20T22:00:00+00:00",
        "books_saved_at": null | "2026-11-20T14:18:35.865Z",
        "ledger_file": "C:\\IntelliBooks\\ledger\\Client_004.beancount",
        "displayed_totals": null | "agreed" | "differs" | "absent",
        "displayed_saved_at": null | "2026-11-20T14:18:35.865Z",
        "differences": [{"account": "Income:4000-Sales",
                         "intellibooks": "-400.00", "ledger": "-420.00"}],
        "displayed_fingerprint": null | "matches" | "differs" | "absent"}}}

`differs` and the three fields before the last are from 2026-12-26, and
`displayed_fingerprint` from 2026-12-27; see the last two sections.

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

## It compares what IntelliBooks shows. 2026-12-26

`PROMPT_claude_code_2026-12-26_the_check_compares_the_screen.md`, Paul's
decision of the same day. Beancount proves the books are valid double entry. It
never saw what IntelliBooks displays, and until 2026-12-26 IntelliBooks left
transfers out of its category totals while the generator posted them.

IntelliBooks Desktop writes the Trial Balance's own figures into the books file
when it saves, as a top-level `displayedTotals`:

    {"savedAt": "...", "accounts": {"<account id>": "548.53"},
     "categories": {"<code>": "0.00", "": "-623.53"}}

debit positive, credit negative. Where Beancount passes the ledger,
`compare_displayed()` sums its postings per account from the loaded entries and
matches them: **a money account on its id**, through the generator's own
`money_account()`, because its code can equal a category's; **a category on the
code at the head of the ledger account's last component**, so a generator that
named the wrong account is caught rather than trusted. `""`, Awaiting a
category, and `"9995"` are added together, because both post to 9995.

Three more fields ride on every result: `displayed_totals`, which is `agreed`,
`differs`, `absent` or null where nothing was loaded to compare;
`displayed_saved_at`; and `differences`, one row per account with both figures.

**A difference is the fourth outcome, `differs`, not `refused`.** The ledger was
written and Beancount passed it. The usual cause is a books file edited outside
IntelliBooks after the figures were written, when nothing is wrong with the
books, and the reason says so first and says a save in IntelliBooks clears it.
A refusal says the books or the ledger are not fit to read, which is a
different statement. It is logged as a refusal is.

## The fingerprint says which cause it is. 2026-12-27

`PROMPT_claude_code_2026-12-27_the_fingerprint.md`, amendment 671. A hand edit
and a fault both leave `savedAt` alone, so the wording above had to name both.
IntelliBooks now writes `displayedTotals.fingerprint`, SHA-256 over the lines
the figures were totalled from, and `fingerprint()` here recomputes it from the
lines in the file now. `fingerprint_source()` says what the rows are.

    figures  fingerprint  the reason
    agree    any          none
    differ   matches      IntelliBooks reads a line differently. Certain.
    differ   differs      the books were edited since. Certain; the ledger is
                          right; Save books now on the Dashboard clears it
    differ   absent       the wording of 2026-12-26, an older save

The answer rides on the result as `displayed_fingerprint`, so the Dashboard can
tell the cases apart without reading words. **Figures that agree with a
fingerprint that differs say nothing**: the block is stale and still right,
which is what a migration that changes no total looks like.

**The certain fault stays `differs` and does not become `refused`.** The ledger
was written and Beancount passed it, and in this case it is the correct view:
`Ledger.bat` opens Fava on exit 7 and refuses to on exit 2, which is the wrong
way round for a fault in IntelliBooks' reading. A fingerprint that is not a
string, or is empty, will not read and is refused, as a figure that will not
read is. No key, or null, is an older save.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

import generate_beancount

logger = logging.getLogger(__name__)

#: The suffix of a live books file. Backups beside it end `.bak-...` or
#: `.superseded-...` and do not match.
BOOKS_SUFFIX = "-books.json"

PASSED = "passed"
REFUSED = "refused"
SKIPPED = "skipped"
#: The outcome where Beancount passed and IntelliBooks' figures disagree with
#: the ledger. Also a value of `displayed_totals`.
DIFFERS = "differs"

#: The values of `displayed_totals` beside DIFFERS.
AGREED = "agreed"
ABSENT = "absent"

#: The key IntelliBooks writes its Trial Balance figures under.
TOTALS_KEY = "displayedTotals"

#: The key inside TOTALS_KEY that IntelliBooks writes the fingerprint under,
#: from 2026-12-27.
FINGERPRINT_KEY = "fingerprint"
#: A value of `displayed_fingerprint` beside DIFFERS and ABSENT.
MATCHES = "matches"

#: How many of Beancount's errors to name in a reason before counting the rest.
_REASON_ERRORS = 3
#: How many differences to name in a reason before counting the rest. Every one
#: is in `differences` whatever this says.
_REASON_DIFFERENCES = 3

_CENT = Decimal("0.01")
_ZERO = Decimal("0.00")
#: The code at the head of a ledger account's last component, `4000-Sales`.
_LEADING_CODE = re.compile(r"^(\d+)-")


class DisplayedTotalsUnreadable(ValueError):
    """IntelliBooks' `displayedTotals` is present and will not read."""


class State:
    """What this process has checked, by client, as the file it checked.

    `seen` holds, per client, `_file_key()` of its books file, the modification
    time and the SHA-256 of its bytes, beside `_charts_key()` of the charts
    folder, from 2026-12-27. ~~the `savedAt` it checked~~ until 2026-12-27. `seen` is None until the first run, which is what makes the
    first run take every client, whatever its file holds.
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


def _amount(value, where: str) -> Decimal:
    """A figure IntelliBooks wrote, exactly, to the penny. Never a float sum."""
    if isinstance(value, bool) or value is None:
        raise DisplayedTotalsUnreadable(
            f"{TOTALS_KEY} carries {value!r} for {where}, which is not an amount")
    try:
        return Decimal(str(value).strip()).quantize(_CENT)
    except (InvalidOperation, ValueError):
        raise DisplayedTotalsUnreadable(
            f"{TOTALS_KEY} carries {value!r} for {where}, which is not an amount") from None


def _show(amount: Decimal) -> str:
    return "0.00" if amount == 0 else str(amount.quantize(_CENT))


def _js_number(x: float) -> str:
    """A number as JavaScript's JSON.stringify prints it.

    JSON.parse gives JavaScript one number type, so `100.0` in a file is `100`
    to it, while json.load gives Python a float that prints `100.0`. Python's
    repr and JavaScript both print the shortest digits that read back exactly,
    so only the layout differs: where the point goes, when an exponent is used,
    and how it is written. This lays the digits out by ECMAScript's
    Number::toString. NaN and the infinities print `null`, as JSON.stringify
    prints them; JSON.parse never produces them, but json.load does.
    """
    if x != x or x in (float("inf"), float("-inf")):
        return "null"
    if x == 0:
        return "0"  # and -0, which JavaScript prints as 0
    sign = "-" if x < 0 else ""
    _, digit_tuple, exponent = Decimal(repr(abs(x))).normalize().as_tuple()
    digits = "".join(map(str, digit_tuple))
    k = len(digits)
    n = exponent + k  # where the point sits, counted from the first digit
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * -n + digits
    e = n - 1
    return (sign + digits[0] + ("." + digits[1:] if k > 1 else "")
            + "e" + ("+" if e > 0 else "-") + str(abs(e)))


def _js_json(value) -> str:
    """Compact JSON as JavaScript's JSON.stringify writes it.

    Text is `json.dumps(..., ensure_ascii=False)`, which escapes the same
    characters JSON.stringify does. Numbers go through `_js_number`, and an int
    is laid out as the double JavaScript would have read it as.
    """
    if value is None or isinstance(value, (bool, str)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (int, float)):
        return _js_number(float(value))
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(_js_json(v) for v in value) + "]"
    if isinstance(value, dict):
        # Insertion order. JavaScript puts integer-like keys first; no field
        # this serialises is an object in a books file IntelliBooks wrote.
        return "{" + ",".join(json.dumps(str(k), ensure_ascii=False) + ":" + _js_json(v)
                              for k, v in value.items()) + "}"
    raise TypeError(f"{type(value).__name__} is not JSON")


def fingerprint_source(books: dict) -> str:
    """What the fingerprint is taken over: the contract with IntelliBooks.

    One row per line of every transaction, in the file's own order,
    transactions outer and lines inner: `[transaction id, line accountId or
    null, line category or null, line amount]`, serialised as JSON.stringify
    serialises it. `dtFingerprintSource()` in IntelliBooks-Desktop-v3.html is
    the other half. A missing value is null, as JSON.stringify writes an
    undefined array element.
    """
    rows = []
    for t in books.get("transactions") or []:
        for line in (t or {}).get("lines") or []:
            rows.append([t.get("id"), line.get("accountId"), line.get("category"),
                         line.get("amount")])
    return _js_json(rows)


def fingerprint(books: dict) -> str:
    """SHA-256 over the UTF-8 bytes of `fingerprint_source()`, lower case hex."""
    return hashlib.sha256(fingerprint_source(books).encode("utf-8")).hexdigest()


def _fingerprint_answer(books: dict, block: dict) -> str:
    """MATCHES, DIFFERS or ABSENT. Raises where the fingerprint will not read.

    No key, or null, is ABSENT: an older save, as a null block is no block.
    """
    theirs = block.get(FINGERPRINT_KEY)
    if theirs is None:
        return ABSENT
    if not isinstance(theirs, str) or not theirs.strip():
        raise DisplayedTotalsUnreadable(
            f"{TOTALS_KEY}.{FINGERPRINT_KEY} is {theirs!r}, which is not a fingerprint")
    return MATCHES if theirs == fingerprint(books) else DIFFERS


def compare_displayed(books: dict, entries) -> dict:
    """IntelliBooks' Trial Balance figures against the ledger's own sums.

    `entries` are what Beancount's loader returned for the ledger written from
    these `books`. Returns the three result fields `displayed_totals`,
    `displayed_saved_at` and `differences`. Raises DisplayedTotalsUnreadable
    where the block is present and will not read.
    """
    block = books.get(TOTALS_KEY)
    if block is None:
        return {"displayed_totals": ABSENT, "displayed_saved_at": None, "differences": [],
                "displayed_fingerprint": ABSENT}
    if not isinstance(block, dict):
        raise DisplayedTotalsUnreadable(f"{TOTALS_KEY} is not an object")
    fingerprinted = _fingerprint_answer(books, block)
    shown_accounts = block.get("accounts") or {}
    shown_categories = block.get("categories") or {}
    for part, value in (("accounts", shown_accounts), ("categories", shown_categories)):
        if not isinstance(value, dict):
            raise DisplayedTotalsUnreadable(f"{TOTALS_KEY}.{part} is not an object")

    # The ledger, summed per account from Beancount's entries. Only a
    # Transaction carries postings.
    sums: dict[str, Decimal] = {}
    for entry in entries:
        for posting in getattr(entry, "postings", None) or ():
            sums[posting.account] = sums.get(posting.account, Decimal(0)) + posting.units.number

    # A money account's ledger name, from the generator's own function, so it
    # is matched on its id. Its code can equal a category's.
    cats = {c["code"]: c for c in books.get("categories") or [] if c.get("code")}
    money_names: dict[str, str] = {}
    for a in books.get("accounts") or []:
        if not a.get("id"):
            continue
        try:
            parent = (generate_beancount.capital_introduced(books.get("client_id"), cats)
                      if a.get("type") == "personal" else None)
            money_names[generate_beancount.money_account(a, parent)] = str(a["id"])
        except generate_beancount.Refused:
            continue  # the generator refuses it too if anything posts to it

    ledger: dict[tuple, Decimal] = {}
    names: dict[tuple, str] = {}
    for name, total in sums.items():
        if name in money_names:
            key = ("account", money_names[name])
        else:
            m = _LEADING_CODE.match(name.rsplit(":", 1)[-1])
            key = ("category", m.group(1)) if m else ("unmatched", name)
        ledger[key] = ledger.get(key, Decimal(0)) + total
        names[key] = name if key not in names else names[key] + " and " + name

    shown: dict[tuple, Decimal] = {}
    for account_id, value in shown_accounts.items():
        shown[("account", str(account_id))] = _amount(value, f"account {account_id}")
    for code, value in shown_categories.items():
        # "" is Awaiting a category. It and 9995 both post to 9995.
        key = ("category", str(code).strip() or generate_beancount.UNCATEGORISED_CODE)
        shown[key] = shown.get(key, _ZERO) + _amount(value, f"category {code!r}")

    by_id = {v: k for k, v in money_names.items()}

    def label(key):
        if key in names:
            return names[key]
        kind, ident = key
        if kind == "account":
            return by_id.get(ident) or f"account {ident}, which the books do not hold"
        if ident in cats:
            try:
                return generate_beancount.category_account(cats[ident])
            except generate_beancount.Refused:
                pass
        return f"category {ident}, which the ledger does not hold"

    differences = []
    for key in set(ledger) | set(shown):
        theirs = shown.get(key, _ZERO)
        ours = ledger.get(key, Decimal(0)).quantize(_CENT)
        if theirs != ours:
            differences.append({"account": label(key), "intellibooks": _show(theirs),
                                "ledger": _show(ours)})
    differences.sort(key=lambda d: d["account"])
    return {"displayed_totals": DIFFERS if differences else AGREED,
            "displayed_saved_at": block.get("savedAt"), "differences": differences,
            "displayed_fingerprint": fingerprinted}


def _differs_reason(client_id, books_saved_at, compared) -> str:
    """Paul's decision of 2026-12-26: the usual cause first, and how to clear it.

    From 2026-12-27 the fingerprint says which cause it is where IntelliBooks
    wrote one, and only a block with none keeps the wording of 2026-12-26.
    """
    diffs = compared["differences"]
    n = len(diffs)
    named = "; ".join(f"{d['account']}: IntelliBooks {d['intellibooks']}, ledger {d['ledger']}"
                      for d in diffs[:_REASON_DIFFERENCES])
    more = n - min(n, _REASON_DIFFERENCES)
    text = (f"IntelliBooks' Trial Balance figures differ from the ledger on {n} "
            f"account{'' if n == 1 else 's'}. {named}" + (f"; and {more} more" if more else "") + ". ")
    shown_at = compared["displayed_saved_at"]
    if shown_at != books_saved_at:
        text += (f"IntelliBooks wrote these figures at {shown_at} and the books record a save "
                 f"at {books_saved_at}, so they were not written together. ")
    fingerprinted = compared.get("displayed_fingerprint")
    if fingerprinted == MATCHES:
        return text + (
            "The lines IntelliBooks totalled are the lines in the books file now, so nothing has "
            "changed them since it wrote these figures. IntelliBooks is reading these lines "
            f"differently from the ledger, and its Trial Balance and SA103F export are wrong "
            f"for {client_id}.")
    if fingerprinted == DIFFERS:
        return text + (
            "The books file has been edited since IntelliBooks wrote these figures: the lines "
            "they were totalled from are not the lines in the file now. The ledger is right and "
            f"nothing is wrong with the books. Open {client_id} in IntelliBooks Desktop and "
            "press Save books now on the Dashboard, which writes fresh figures, and this clears "
            "at the next check.")
    return text + (
        "The usual cause is that the books file was edited outside IntelliBooks after the "
        "figures were written, for example by a migration. Then the ledger is right and nothing "
        f"is wrong with the books: open {client_id} in IntelliBooks Desktop and press Save books "
        "now on the Dashboard, which writes fresh figures, and this clears at the next check. "
        "If it is still here after a save, IntelliBooks is reading these lines differently from "
        "the ledger, and its Trial Balance and SA103F export are wrong.")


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
              "books_saved_at": None, "ledger_file": None,
              "displayed_totals": None, "displayed_saved_at": None, "differences": [],
              "displayed_fingerprint": None}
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
            entries, errors, _ = loader.load_file(str(target))
            if errors:
                result["reason"] = _beancount_reason(errors)
            else:
                compared = compare_displayed(books, entries)
                result.update(compared)
                if compared["displayed_totals"] == DIFFERS:
                    result["outcome"] = DIFFERS
                    result["reason"] = _differs_reason(client_id, result["books_saved_at"],
                                                       compared)
                else:
                    result["outcome"] = PASSED
    except generate_beancount.Refused as exc:
        result["reason"] = f"The books were refused, so no ledger was written. {exc}"
    except DisplayedTotalsUnreadable as exc:
        result["reason"] = (f"Beancount passed the ledger, and IntelliBooks' own figures in the "
                            f"books file would not read, so nothing was compared. {exc}")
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


def _file_key(books_file: Path):
    """What `run()` compares to decide whether a client has changed.

    The file's modification time and the SHA-256 of its bytes, so a client is
    rechecked when either moves. Never a value inside the file: a hand edit
    leaves `savedAt` alone. The hash is there because the time alone misses
    other bytes under the same time, which a restore from a backup can give.
    A file that will not parse is keyed the same way, so it is reported once
    and again only when it changes. A file that cannot be read keys on its time
    alone. None where the file has gone.
    """
    try:
        mtime = books_file.stat().st_mtime_ns
    except OSError:
        return None
    try:
        digest = hashlib.sha256(books_file.read_bytes()).hexdigest()
    except OSError:
        digest = None
    return (mtime, digest)


def _charts_key(charts_dir: Path) -> tuple:
    """The state of the charts folder as a whole, for every client's key.

    Each file's path under the folder, modification time and the SHA-256 of its
    bytes, sorted. 2026-12-27, `PROMPT_claude_code_2026-12-27_the_chart_in_the_key.md`.
    **The folder and not the chart each client names**, because the name lives
    inside the books file and `run()` does not parse it to decide. Any change
    rechecks every client: charts are republished rarely and a full sweep is a
    fraction of a second. A chart the books name and the folder lacks leaves
    this the same from poll to poll, so it is not rechecked every poll, and its
    arrival moves it. No folder is the empty tuple.
    """
    root = Path(charts_dir)
    try:
        files = sorted(p for p in root.rglob("*") if p.is_file())
    except OSError:
        return ()
    key = []
    for p in files:
        file_key = _file_key(p)
        if file_key is not None:
            key.append((p.relative_to(root).as_posix(), file_key))
    return tuple(key)


def run(state: State, *, books_dir: Path, charts_dir: Path, ledger_dir: Path,
        result_path: Path, now=_utc_now) -> list[str]:
    """Check every client whose books changed. Returns the clients checked.

    Only called when F21 is on: the caller decides that, so that off never
    reaches a line that composes a path under IntelliBooks.
    """
    first = state.seen is None
    seen = {} if first else state.seen
    present = books_files(books_dir)
    charts = _charts_key(charts_dir)

    checked = []
    for key, books_file in present.items():
        books_key = _file_key(books_file)
        if books_key is None:
            continue  # gone since it was listed; the next poll does not list it
        file_key = (books_key, charts)
        if not first and key in seen and seen[key] == file_key:
            continue
        result = check_one(books_file, Path(charts_dir), Path(ledger_dir), now)
        seen[key] = file_key
        state.results[key] = result
        checked.append(key)
        if result["outcome"] in (REFUSED, DIFFERS):
            logger.warning(f"ledger check {result['outcome']} {result['client_id']}: "
                           f"{result['reason']}")

    gone = [k for k in state.results if k not in present]
    for k in gone:
        del state.results[k]
        seen.pop(k, None)
    state.seen = seen

    # A result file that is not there is written too, 2026-12-27,
    # `PROMPT_claude_code_2026-12-27_the_three_loose_ends.md`: deleted with
    # nothing changed, it stayed gone until a restart.
    if checked or gone or first or not Path(result_path).exists():
        _write_results(Path(result_path), state.results)
    return checked
