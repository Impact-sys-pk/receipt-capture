r"""Move the money side of every transaction into `lines`. Stage D, 2026-11-19.

`archive\PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md`, from Paul's decisions
in `archive\2026-11-19_NOTE_ledger_decisions.md`. IntelliBooks becomes a double entry
ledger: every transaction's lines sum to nil, and the bank side is one of them.

## What it does, one transaction at a time

With `A` the header `amount`:

- `cats` is the existing lines that carry a `category`; or, where there are no
  lines, one line built from the header `category` and `A`, carrying the
  header's `vat` and `vatRate`; or nothing where there is no category either.
- `rest = A - sum(cats)`. Where `rest` is not nil it becomes a line with an
  empty `category`, so an uncategorised transaction carries an explicit
  Uncategorised line rather than an implicit one.
- The money line is `{accountId: <header accountId>, amount: -A}`.
- The whole set is asserted to sum to nil, and `amount`, `accountId` and
  `category` leave the header.

The generated lines carry `vat: null` and `vatRate: "Auto"`, which is what the
app's own writer, `rebuildTxLines()` in `IntelliBooks-Desktop-v3.html`, puts on
them. **An existing category line is not rewritten at all**, so its `vat` and
`vatRate` are exactly what they were.

**Left alone:** a transaction already carrying a money line, so a second run
changes nothing. **Reported and not converted:** an opening balance
transaction in the old one-line-per-posting shape, because an opening position
is one transaction carrying every line and that is a different conversion.
**Refused, the whole file:** any transaction whose set does not sum to nil, and
any shape the brief does not describe (no account, or a line that is neither a
category nor money).

Every other key in the file, and every other key on a transaction, is left as
it was. `savedAt` included.

## Running it

    cd C:\LastingImpact\receipt_capture
    .\.venv\Scripts\python.exe migrate_2026_11_19_books_to_lines.py BOOKS_DIR --client Client_004 --client Client_007
    .\.venv\Scripts\python.exe migrate_2026_11_19_books_to_lines.py BOOKS_DIR --client Client_004 --client Client_007 --write

**A dry run is the default and `--write` is required to change anything.**
**Name the clients**, because Paul's decision is to migrate Client_004 and
Client_007 only; `--all` takes every `Client_NNN-books.json` in the folder and
exists for rehearsing on copies. **Close IntelliBooks Desktop first**: its
`saveOne()` refuses to write over a file that moved underneath it, so an open
session would refuse its next save rather than overwrite, but it would be
showing the old shape until reopened.

Before writing a file it copies it to `<file>.bak-before-lines-migration`,
reads the copy back and compares it byte for byte with the original. It refuses
a file whose backup already exists, so the first original is never lost.
"""

import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path

BACKUP_SUFFIX = ".bak-before-lines-migration"
BOOKS_NAME = re.compile(r"^Client_\d+-books\.json$")
OLD_OPENING = "opening balance in the old shape"


class Refused(Exception):
    """A file or a selection this script will not touch. Nothing is written."""


class Unbalanced(Refused):
    """A transaction whose lines do not sum to nil. Nothing is written."""


def r2(x):
    """Two decimal places, written as JSON.stringify would write it: a whole
    number as an integer and never -0."""
    v = round(float(x or 0) + 0.0, 2)
    if v == 0:
        return 0
    return int(v) if v == int(v) else v


def is_money(line):
    return bool(line and line.get("accountId") and not line.get("category"))


def assert_balanced(t):
    total = round(sum(float((l or {}).get("amount") or 0) for l in t.get("lines") or []), 2)
    if total != 0:
        raise Unbalanced(f"transaction {t.get('id')} on {t.get('date')} "
                         f"\"{t.get('desc', '')}\" has lines summing to {total:.2f}, not nil")


def convert_transaction(t):
    """Return (transaction, status). Status is "converted", "already" or
    "skipped:<reason>". Raises Refused for a shape the brief does not describe
    and Unbalanced for a set that does not sum to nil."""
    lines = t.get("lines") or []
    if any(is_money(l) for l in lines):
        return t, "already"
    if t.get("openingBalance"):
        return t, "skipped:" + OLD_OPENING
    if not t.get("accountId"):
        raise Refused(f"transaction {t.get('id')} on {t.get('date')} has no account, "
                      "so it cannot be given a money line")
    if any(not (l and l.get("category")) for l in lines):
        raise Refused(f"transaction {t.get('id')} on {t.get('date')} carries a line that is "
                      "neither a category nor money")

    a = r2(t.get("amount"))
    if lines:
        cats = list(lines)
    elif t.get("category"):
        cats = [{"category": t["category"], "amount": a, "vat": t.get("vat"),
                 "vatRate": t.get("vatRate") or "Auto"}]
    else:
        cats = []
    s = r2(sum(float(l.get("amount") or 0) for l in cats))
    rest = r2(a - s)
    new = list(cats)
    if rest != 0:
        new.append({"category": "", "amount": rest, "vat": None, "vatRate": "Auto"})
    new.append({"accountId": t["accountId"], "amount": r2(-a), "vat": None, "vatRate": "Auto"})

    out = {}
    for k, v in t.items():
        if k in ("amount", "accountId", "category"):
            continue
        out[k] = new if k == "lines" else v
    if "lines" not in out:
        out["lines"] = new
    assert_balanced(out)
    return out, "converted"


def migrate_books(data):
    """Convert every transaction. Returns (new data, summary). Raises before
    returning if any transaction is refused, so a caller never holds half a
    file."""
    summary = {"read": 0, "converted": 0, "already": 0, "skipped": {}}
    txns = []
    for t in data.get("transactions") or []:
        summary["read"] += 1
        out, status = convert_transaction(t)
        if status == "converted":
            summary["converted"] += 1
        elif status == "already":
            summary["already"] += 1
        else:
            summary["skipped"].setdefault(status.split(":", 1)[1], []).append(t.get("id"))
        txns.append(out)
    for t in txns:
        if any(is_money(l) for l in t.get("lines") or []):
            assert_balanced(t)
    new = dict(data)
    if "transactions" in data:
        new["transactions"] = txns
    return new, summary


def dumps(data):
    """The app writes JSON.stringify(books): no spacing, UTF-8 as it is."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)


def migrate_file(path, write=False):
    path = Path(path)
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"))
    new, summary = migrate_books(data)
    summary["file"] = path.name
    summary["written"] = False
    if not summary["converted"] or not write:
        return summary

    bak = path.with_name(path.name + BACKUP_SUFFIX)
    if bak.exists():
        raise Refused(f"{bak.name} already exists. It may be the only copy of the original, "
                      "so this file is left alone")
    shutil.copy2(path, bak)
    if bak.read_bytes() != raw:
        raise Refused(f"{bak.name} does not read back identical to {path.name}; nothing written")

    tmp = path.with_name(path.name + ".tmp-lines-migration")
    tmp.write_bytes(dumps(new).encode("utf-8"))
    os.replace(tmp, path)

    back = json.loads(path.read_bytes().decode("utf-8"))
    if back != new:
        raise Refused(f"{path.name} does not read back as written. The original is in {bak.name}")
    _, again = migrate_books(back)
    if again["converted"]:
        raise Refused(f"{path.name} read back with {again['converted']} transaction(s) still "
                      f"in the old shape. The original is in {bak.name}")
    summary["written"] = True
    summary["backup"] = bak.name
    return summary


def select_files(folder, clients, every):
    folder = Path(folder)
    if not folder.is_dir():
        raise Refused(f"{folder} is not a folder")
    found = sorted(p for p in folder.iterdir() if BOOKS_NAME.match(p.name))
    if every:
        return found
    if not clients:
        raise Refused("name the clients with --client, or pass --all")
    picked = []
    for c in clients:
        p = folder / f"{c}-books.json"
        if p not in found:
            raise Refused(f"{p.name} is not in {folder}")
        picked.append(p)
    return picked


def build_parser():
    ap = argparse.ArgumentParser(
        description="Move the money side of each transaction into lines. Stage D.")
    ap.add_argument("books_dir", help="the folder holding Client_NNN-books.json")
    ap.add_argument("--client", action="append", default=[], metavar="Client_NNN",
                    help="a client to migrate. Repeat for each one.")
    ap.add_argument("--all", action="store_true",
                    help="every Client_NNN-books.json in the folder, for rehearsing on copies")
    ap.add_argument("--write", action="store_true",
                    help="actually write. Without it this is a dry run.")
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        files = select_files(args.books_dir, args.client, args.all)
    except Refused as e:
        print(f"Refused: {e}")
        return 1
    print("WRITING" if args.write else "DRY RUN, nothing is written. Pass --write to write.")
    bad = 0
    for p in files:
        try:
            s = migrate_file(p, write=args.write)
        except Refused as e:
            print(f"{p.name}: REFUSED, nothing written. {e}")
            bad += 1
            continue
        skipped = "; ".join(f"{len(ids)} {why} (ids {', '.join(map(str, ids))})"
                            for why, ids in s["skipped"].items()) or "none"
        done = (f"written, original in {s['backup']}" if s["written"]
                else "not written" if s["converted"] else "nothing to convert, not written")
        print(f"{p.name}: read {s['read']}, converted {s['converted']}, "
              f"already converted {s['already']}, skipped {skipped}. {done}.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
