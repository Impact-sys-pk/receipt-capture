r"""Write a Beancount file from an IntelliBooks books file. Stage E, 2026-11-19.

`archive\PROMPT_claude_code_2026-11-19_beancount_generator.md`, from Paul's decisions in
`archive\2026-11-19_NOTE_ledger_decisions.md`. IntelliBooks is the store of record.
Beancount is a second engine, written by somebody else, that reads the same
figures and says whether they balance. **This script only reads the books.**

## The shape it reads

Every transaction in the lines shape of stage D: its `lines` sum to nil, a
category line carries `category`, and the money line carries `accountId` and no
category. `category: ""` is the explicit uncategorised line and posts to
`9995`, Paul's decisions 13 and 14 of 2026-11-19. **One exception to the money
line**: a transaction carrying `openingBalance` may be category lines only, such
as an accrued expense, provided they sum to nil. Paul's decision of 2026-11-20.

## Accounts

`<Root>:<code>-<Name>`, the root from the account's `type` in the client's own
`categories`, the name stripped to letters and digits and title-cased. ~~`either`
goes under `Assets`, decision 12~~: deleted on Paul's decision of 2026-11-19
evening, because no books file can hold `either`, so it is refused. A money
account from `accounts` goes under `Assets`, with its code where it has one and
its name alone where it has not, **except a `personal` one, the Personal
(notional) account**, which is owner funding and goes under the client's
capital introduced account, `Equity:3200-<Name>:<AccountName>`, the parent read
from the client's own `categories` (decision of 2026-11-19 at 19:23).

`vat_treatment` is left off every `open` where the books say `vatRegistered`
false. Absent is unknown and writes it, as true does.

**A code the client's `categories` does not hold is read from the published
chart named by the books' `chartSource`**, in the folder given as `--charts`.
That exists because 9995 was added to the charts on 2026-11-19 and the books
carry the copy of the chart they were made from. Without `--charts` such a code
is refused.

## Signs

**Every line is negated, the money line included.** The books carry money out
of a bank as a negative line; Beancount carries an expense as a positive
posting. The lines already sum to nil, so negating all of them keeps that true.

**Fava is told which way up to show them.** Every file carries
`custom "fava-option" "invert-income-liabilities-equity" "true"`, so Fava shows
income, liabilities, equity and net profit as an accountant reads them. It
changes no posting. Dated with the opens, or `1970-01-01` for a client with no
transactions. 2026-11-21.

## What rides on each entry

An `open` for every account a posting uses, dated the day before the earliest
transaction in the file, carrying `sa103f_box`, `mtd_category` and
`vat_treatment` from the chart where it has them. Each transaction carries
`books_id` and, where there is one, `receipt_id`. A posted transaction is `*`
and any other is `!`.

## Refused, the whole file

A transaction not in the lines shape; lines that do not sum to nil; a transfer
leg carrying other than one category line, or carrying a code other than
`1260` ~~a coded category line, or other than one uncategorised line, because
IntelliBooks leaves transfers out of its category totals~~ (corrected
2026-12-26, amendments 667 and 669: a leg's line is blank, which posts to
`9995`, or coded `1260` Bank transfers in progress; either way the two legs'
postings cancel, and `rsCatTotals()` counts a transfer rather than skipping it,
so the two trial balances agree); a
code in neither the books nor the chart; an account the books do not hold; two
accounts that would share one Beancount name; a Personal (notional) account
posted to where the client's categories hold no capital introduced account, or
more than one, as a partnership's do.

## Running it

    cd C:\LastingImpact\receipt_capture
    .\.venv\Scripts\python.exe generate_beancount.py BOOKS_FILE [BOOKS_FILE ...] --out DIR --charts CHARTS_DIR

`--out` defaults to the current folder. **It refuses an output folder inside the
folder two above the books file**, which for the live books is the practice
root, so a generated file can never land beside the books.
"""

import argparse
import csv
import json
import re
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

# No `either`. Paul's decision of 2026-11-19 evening: parseChartCsv() in
# IntelliBooks-Desktop-v3.html converts it to `assets` on import, so no books
# file holds it, and a type that reaches here unconverted is refused.
ROOTS = {"assets": "Assets", "liabilities": "Liabilities", "equity": "Equity",
         "income": "Income", "expenses": "Expenses"}
UNCATEGORISED_CODE = "9995"
# 1260 Bank transfers in progress, the contra both legs of a transfer carry from
# 2026-12-25, Paul's decision, amendment 667. Before that a leg carried a line
# with no category, which posts to 9995; the four clients not yet migrated still
# do, and both shapes are read here.
TRANSFER_CODE = "1260"
# The capital introduced block, 3200 to 3209: one account for a sole trader and
# one per partner for a partnership, from applyPartnerBlocks() in
# IntelliBooks-Desktop-v3.html.
CAPITAL_INTRODUCED = {str(n) for n in range(3200, 3210)}
CENT = Decimal("0.01")

# Fava shows income, and so net profit, with Beancount's sign unless the ledger
# says otherwise: a loss of 97.48 was shown to Paul as Net Profit 97.48 on
# 2026-11-21. PROMPT_claude_code_2026-11-21_the_ledger_tells_fava_the_signs.md.
# The value is a string, because Fava 1.31's parse_option_custom_entry()
# refuses any other type and reads a boolean option as value.lower() == "true".
FAVA_INVERT_OPTION = 'custom "fava-option" "invert-income-liabilities-equity" "true"'
# Fava reads every fava-option whatever its date, but lists a year in its menu
# for every entry, custom ones included, so the option is dated with the opens
# and adds no year. A client with no transactions has no opens; its option takes
# this fixed date so the file stays a function of the books alone.
EMPTY_LEDGER_OPTION_DATE = "1970-01-01"


class Refused(Exception):
    """A books file this script will not turn into a Beancount file."""


def component(name):
    """Letters and digits only, each word starting with a capital."""
    words = re.findall(r"[A-Za-z0-9]+", str(name or ""))
    return "".join(w[:1].upper() + w[1:] for w in words)


def category_account(c):
    root = ROOTS.get(str(c.get("type") or "").lower())
    if not root:
        raise Refused(f"category {c.get('code')} has type {c.get('type')!r}, which maps to no root")
    return f"{root}:{c['code']}-{component(c.get('name'))}"


def capital_introduced(client_id, cats):
    """The client's one capital introduced account, or Refused naming the case."""
    found = sorted(c for c in cats if c in CAPITAL_INTRODUCED)
    if not found:
        raise Refused(f"{client_id} has a Personal (notional) account and its categories hold "
                      "no capital introduced account, 3200 to 3209, to put it under")
    if len(found) > 1:
        raise Refused(f"{client_id} has a Personal (notional) account and its categories hold "
                      f"more than one capital introduced account, {', '.join(found)}, as a "
                      "partnership's do. Not guessed")
    return cats[found[0]]


def money_account(a, parent=None):
    """A money account. A `personal` one, the Personal (notional) account, is
    owner funding and sits under the capital introduced account `parent`, Paul's
    decision of 2026-11-19 at 19:23. Any other goes under Assets."""
    name = component(a.get("name"))
    if not name:
        raise Refused(f"account {a.get('id')} has no usable name")
    if a.get("type") == "personal":
        if not parent:
            raise Refused(f"account {a.get('id')} is a Personal (notional) account and no "
                          "capital introduced account was given to put it under")
        return f"Equity:{parent['code']}-{component(parent.get('name'))}:{name}"
    return "Assets:" + (f"{a['code']}-{name}" if a.get("code") else name)


def load_chart(path):
    """A published chart CSV, read into the books' own key names."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            out[row["code"]] = {"code": row["code"], "name": row["name"], "type": row["type"],
                                "sa103fBox": row.get("sa103f_box", ""),
                                "mtdCategory": row.get("mtd_itsa_category", ""),
                                "vat": row.get("vat_default", "")}
    return out


def money(x):
    return Decimal(str(x if x is not None else 0)).quantize(CENT)


def quote(s):
    return '"' + str(s or "").replace("\\", "\\\\").replace('"', '\\"') + '"'


def open_meta(c, vat=True):
    """`vat` False leaves `vat_treatment` off: a client not VAT registered has
    no VAT in its ledger. Paul's decision of 2026-11-19 evening."""
    meta = []
    for key, src in (("sa103f_box", "sa103fBox"), ("mtd_category", "mtdCategory"),
                     ("vat_treatment", "vat")):
        if key == "vat_treatment" and not vat:
            continue
        v = str(c.get(src) or "").strip()
        if v:
            meta.append(f"  {key}: {quote(v)}")
    return meta


def generate(books, chart=None):
    """The Beancount text for one books file. Raises Refused rather than return
    a file that is wrong."""
    chart = chart or {}
    currency = books.get("currency") or "GBP"
    cats = {c["code"]: c for c in books.get("categories") or [] if c.get("code")}
    accts = {a["id"]: a for a in books.get("accounts") or [] if a.get("id")}
    # Absent is unknown, not false: every books file saved before saveAll()
    # began stamping the flag carries none.
    vat = books.get("vatRegistered") is not False
    from_chart = set()

    def category(code):
        code = code or UNCATEGORISED_CODE
        if code in cats:
            return cats[code]
        if code in chart:
            from_chart.add(code)
            return chart[code]
        raise Refused(f"category {code} is in neither the client's categories nor the "
                      "published chart" + ("" if chart else ", and no --charts was given"))

    used = {}          # beancount account -> (source key, open metadata)
    entries = []
    for t in sorted(books.get("transactions") or [], key=lambda t: (t.get("date") or "", str(t.get("id")))):
        tid = t.get("id")
        lines = t.get("lines") or []
        # An opening position need not touch a bank: an accrued expense is a
        # debit to the expense and a credit to accruals. Paul's decision of
        # 2026-11-20. It still has to have lines, and the nil check below
        # still applies. Any other transaction is made of a bank line.
        opening_without_bank = bool(t.get("openingBalance")) and bool(lines) and all(
            l and not l.get("accountId") for l in lines)
        if not opening_without_bank and not any(
                l and l.get("accountId") and not l.get("category") for l in lines):
            raise Refused(f"transaction {tid} on {t.get('date')} is not in the lines shape")
        if t.get("transferId"):
            # A leg is one category line and a money line. The line is either
            # blank, which posts to 9995, or coded 1260. ~~A coded line on a leg
            # is a split made a transfer: IntelliBooks leaves it out and this
            # would post it.~~ CORRECTED 2026-12-26, amendments 667 and 669:
            # rsCatTotals() stopped skipping transfers the same day, so a leg's
            # 1260 line is counted there exactly as it is posted here and the two
            # trial balances agree. Either way the two legs' postings cancel on
            # whichever account they use. Any OTHER code is still refused: it is
            # a split made a transfer, which no writer produces, and `9995` is
            # written as a blank line rather than as that code.
            side = [l for l in lines if not l.get("accountId")]
            coded = sorted({str(l.get("category")) for l in side if l.get("category")})
            wrong = [c for c in coded if c != TRANSFER_CODE]
            if wrong:
                raise Refused(f"transaction {tid} on {t.get('date')} is a transfer leg carrying "
                              f"category line(s) coded {', '.join(wrong)}. A leg carries one line, "
                              f"blank or coded {TRANSFER_CODE}, and nothing else")
            if len(side) != 1:
                raise Refused(f"transaction {tid} on {t.get('date')} is a transfer leg with "
                              f"{len(side)} category lines, not one")
        if (t.get("currency") or currency) != currency:
            raise Refused(f"transaction {tid} is in {t.get('currency')}, the books in {currency}")
        postings = []
        for l in lines:
            if l.get("accountId") and l.get("category"):
                raise Refused(f"transaction {tid} has a line carrying both a category and an account")
            if l.get("accountId"):
                a = accts.get(l["accountId"])
                if not a:
                    raise Refused(f"transaction {tid} names account {l['accountId']}, "
                                  "which the books do not hold")
                parent = (capital_introduced(books.get("client_id"), cats)
                          if a.get("type") == "personal" else None)
                name, key, meta = money_account(a, parent), "acct:" + a["id"], []
            else:
                c = category(l.get("category"))
                name, key, meta = category_account(c), "cat:" + c["code"], open_meta(c, vat)
            if used.setdefault(name, (key, meta))[0] != key:
                raise Refused(f"{used[name][0]} and {key} would both be {name}")
            postings.append((name, -money(l.get("amount"))))
        total = sum(p[1] for p in postings)
        if total != 0:
            raise Refused(f"transaction {tid} on {t.get('date')} has lines summing to {-total}, not nil")
        head = f"{t['date']} {'*' if t.get('status') == 'posted' else '!'} {quote(t.get('desc'))}"
        body = [f"  books_id: {quote(tid)}"]
        if t.get("receiptId"):
            body.append(f"  receipt_id: {quote(t['receiptId'])}")
        body += [f"  {name}  {amt} {currency}" for name, amt in postings]
        entries.append("\n".join([head] + body))

    out = [f"; Generated from {books.get('client_id')}'s books file by generate_beancount.py.",
           "; IntelliBooks is the store of record. Do not edit this file; regenerate it.",
           f"option \"title\" {quote(books.get('client_id'))}",
           f"option \"operating_currency\" {quote(currency)}", ""]
    if from_chart:
        out.insert(2, "; Read from the published chart, not the books: " + ", ".join(sorted(from_chart)))
    if not entries:
        out.append(f"{EMPTY_LEDGER_OPTION_DATE} {FAVA_INVERT_OPTION}")
    if entries:
        first = min(t["date"] for t in books["transactions"])
        opened = (date.fromisoformat(first) - timedelta(days=1)).isoformat()
        out.append(f"{opened} {FAVA_INVERT_OPTION}")
        for name in sorted(used):
            out.append("\n".join([f"{opened} open {name} {currency}"] + used[name][1]))
        out.append("")
        out.extend(e + "\n" for e in entries)
    return "\n".join(out).rstrip("\n") + "\n"


def guarded_root(books_file):
    """The folder two above the books file: the practice root for the live books."""
    return Path(books_file).resolve().parent.parent.parent


def main(argv=None):
    ap = argparse.ArgumentParser(description="Write a Beancount file from a books file. Stage E.")
    ap.add_argument("books", nargs="+", help="one or more Client_NNN-books.json")
    ap.add_argument("--out", default=".", help="where to write. Default: the current folder.")
    ap.add_argument("--charts", default=None,
                    help="the published charts folder, for a code the books' categories lack")
    args = ap.parse_args(argv)
    out = Path(args.out).resolve()
    bad = 0
    for f in args.books:
        p = Path(f)
        root = guarded_root(p)
        if out == root or root in out.parents:
            print(f"{p.name}: REFUSED. {out} is inside {root}, beside the books. Nothing written.")
            bad += 1
            continue
        try:
            books = json.loads(p.read_text(encoding="utf-8"))
            chart = {}
            if args.charts and books.get("chartSource"):
                cp = Path(args.charts) / books["chartSource"]
                if cp.exists():
                    chart = load_chart(cp)
            text = generate(books, chart)
        except Refused as e:
            print(f"{p.name}: REFUSED, nothing written. {e}")
            bad += 1
            continue
        target = out / f"{books.get('client_id') or p.stem}.beancount"
        target.write_text(text, encoding="utf-8", newline="\n")
        n = len(books.get("transactions") or [])
        print(f"{p.name}: {n} transaction(s) written to {target}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
