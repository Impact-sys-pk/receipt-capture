"""The books files move to the lines shape. Stage D, 2026-11-19.

`archive/PROMPT_claude_code_2026-11-19_migrate_books_to_lines.md`, from Paul's decisions
recorded in `archive/2026-11-19_NOTE_ledger_decisions.md`. The money side of a
transaction leaves the header and becomes a line carrying `accountId` and no
`category`, and the lines of every transaction then sum to nil.

**Three of these tests exist because the wrong answer loads and looks right.**
The brief names them: a missing uncategorised remainder line, a money line with
the header's sign rather than the opposite, and the header `amount` and
`accountId` left beside the new lines. Each produces a books file the app opens
without complaint.

No test here touches the live books. Every file is written under `tmp_path`.
"""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "migrate_2026_11_19_books_to_lines.py"


def load():
    spec = importlib.util.spec_from_file_location("books_lines_migration", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def m():
    return load()


def dumps(data):
    """The app writes JSON.stringify(books) with no spacing."""
    return json.dumps(data, separators=(",", ":"), ensure_ascii=False)


def sum_lines(t):
    return round(sum(float(l.get("amount") or 0) for l in t["lines"]), 2)


# Shaun's 2026-09-21 Shell transaction, as it stands in the live
# Client_007-books.json, with the keys the brief does not mention kept so the
# test proves they survive.
SHELL = {
    "id": 1, "key": "amwlw80f0|2026-09-21|-71.68|SHELL", "date": "2026-09-21",
    "desc": "Shell Co-op Harborne", "ref": "", "amount": -71.68,
    "currency": "GBP", "accountId": "amwlw80f0", "category": "", "vat": 5.95,
    "status": "new", "receiptId": None, "transferId": None, "ignored": [],
    "match": None,
    "lines": [
        {"category": "7301", "amount": -64.88, "vat": 5.95, "vatRate": "Auto"},
        {"category": "7391", "amount": -3.6, "vat": None, "vatRate": "Auto"},
        {"category": "3210", "amount": -3.2, "vat": None, "vatRate": "Auto"},
    ],
}

HEADER_CAT = {
    "id": 3, "date": "2026-09-05", "desc": "test transaction", "amount": -60,
    "currency": "GBP", "accountId": "a1", "category": "7560", "vat": 10,
    "vatRate": "Not set", "vatRateSet": True, "status": "new",
    "transferId": None,
}

UNCATEGORISED = {
    "id": 6, "date": "2026-05-01", "desc": "AMAZON EU SARL UK BRANCH",
    "amount": -8.25, "currency": "GBP", "accountId": "a1", "category": "",
    "vat": None, "status": "new", "transferId": None,
}

OLD_OPENING = {
    "id": 3, "date": "2026-04-01", "desc": "Opening balance", "amount": 54.99,
    "accountId": "amwnsfydj", "category": None, "vat": None, "vatRate": "Auto",
    "transferId": None, "openingBalance": True, "status": "new",
}

NEW_OPENING = {
    "id": 9, "key": "opening|2026-04-06", "date": "2026-04-06",
    "desc": "Opening balances", "category": "", "openingBalance": True,
    "lines": [
        {"accountId": "a1", "amount": -100, "vat": None, "vatRate": "Auto"},
        {"category": "3000", "amount": 100, "vat": None, "vatRate": "Auto", "info": ""},
    ],
}


def books_with(*txns):
    return {
        "version": 3, "client_id": "Client_999", "savedAt": "2026-11-19T16:46:03.017Z",
        "instance": "abc", "seq": 10, "currency": "GBP",
        "accounts": [{"id": "a1", "name": "Bank current", "type": "bank"}],
        "transactions": [json.loads(json.dumps(t)) for t in txns],
        "bankRecs": [{"accountId": "a1", "from": "2026-04-06", "to": "2027-04-05",
                      "statementBalance": 12.5, "savedAt": "x"}],
        "balances": {"a1": 0}, "rules": [{"pattern": "SHELL", "category": "7301"}],
        "mappings": {"shell": "7301"}, "categories": [{"code": "7301", "name": "Fuel"}],
        "chartSource": "PHV_DRIVER.csv", "chartPublished": "2026-09-05 15:09 BST",
    }


# ---- one transaction -------------------------------------------------------

def test_the_brief_worked_example(m):
    """Section 3 of the brief, line for line."""
    out, status = m.convert_transaction(json.loads(json.dumps(SHELL)))
    assert status == "converted"
    assert out["lines"] == [
        {"category": "7301", "amount": -64.88, "vat": 5.95, "vatRate": "Auto"},
        {"category": "7391", "amount": -3.6, "vat": None, "vatRate": "Auto"},
        {"category": "3210", "amount": -3.2, "vat": None, "vatRate": "Auto"},
        {"accountId": "amwlw80f0", "amount": 71.68, "vat": None, "vatRate": "Auto"},
    ]


def test_money_line_has_the_opposite_sign_to_the_header(m):
    """Mutation 2. A money-out header of -60 is a money line of +60, and money
    in the other way round. Same sign would double the bank movement."""
    out, _ = m.convert_transaction(json.loads(json.dumps(HEADER_CAT)))
    money = [l for l in out["lines"] if l.get("accountId")]
    assert money == [{"accountId": "a1", "amount": 60, "vat": None, "vatRate": "Auto"}]
    income = dict(UNCATEGORISED, amount=420.0, category="4000")
    out, _ = m.convert_transaction(income)
    assert [l["amount"] for l in out["lines"] if l.get("accountId")] == [-420]


def test_header_category_becomes_a_line_carrying_its_vat(m):
    out, status = m.convert_transaction(json.loads(json.dumps(HEADER_CAT)))
    assert status == "converted"
    assert out["lines"][0] == {"category": "7560", "amount": -60, "vat": 10,
                               "vatRate": "Not set"}
    assert len(out["lines"]) == 2


def test_uncategorised_carries_an_explicit_uncategorised_line(m):
    """Mutation 1. With no header amount there is nothing for the money line
    to balance against unless the remainder is a line."""
    out, status = m.convert_transaction(json.loads(json.dumps(UNCATEGORISED)))
    assert status == "converted"
    assert out["lines"] == [
        {"category": "", "amount": -8.25, "vat": None, "vatRate": "Auto"},
        {"accountId": "a1", "amount": 8.25, "vat": None, "vatRate": "Auto"},
    ]


def test_partial_split_gets_the_remainder_as_a_line(m):
    t = json.loads(json.dumps(SHELL))
    t["lines"] = t["lines"][:2]          # -68.48 of -71.68 accounted for
    out, _ = m.convert_transaction(t)
    assert out["lines"][2] == {"category": "", "amount": -3.2, "vat": None, "vatRate": "Auto"}
    assert sum_lines(out) == 0


def test_every_converted_transaction_sums_to_nil(m):
    for t in (SHELL, HEADER_CAT, UNCATEGORISED):
        out, _ = m.convert_transaction(json.loads(json.dumps(t)))
        assert sum_lines(out) == 0, out


def test_header_money_fields_are_removed(m):
    """Mutation 3. `amount` and `accountId` left on the header would be the
    same fact in two places, and readers that prefer the header would win."""
    for t in (SHELL, HEADER_CAT, UNCATEGORISED):
        out, _ = m.convert_transaction(json.loads(json.dumps(t)))
        for k in ("amount", "accountId", "category"):
            assert k not in out, (k, out)


def test_other_header_keys_survive(m):
    out, _ = m.convert_transaction(json.loads(json.dumps(HEADER_CAT)))
    for k in ("id", "date", "desc", "currency", "vat", "vatRate", "vatRateSet",
              "status", "transferId"):
        assert out[k] == HEADER_CAT[k]


def test_an_already_converted_transaction_is_left_exactly(m):
    once, _ = m.convert_transaction(json.loads(json.dumps(SHELL)))
    snapshot = json.loads(json.dumps(once))
    twice, status = m.convert_transaction(once)
    assert status == "already"
    assert twice == snapshot


def test_new_shape_opening_is_left_and_old_shape_opening_is_skipped(m):
    out, status = m.convert_transaction(json.loads(json.dumps(NEW_OPENING)))
    assert status == "already" and out == NEW_OPENING
    out, status = m.convert_transaction(json.loads(json.dumps(OLD_OPENING)))
    assert status == "skipped:opening balance in the old shape"
    assert out == OLD_OPENING


def test_the_balance_assertion_refuses_an_unbalanced_set(m):
    with pytest.raises(m.Unbalanced):
        m.assert_balanced({"id": 1, "lines": [{"category": "x", "amount": -8.25},
                                              {"accountId": "a1", "amount": 8.24}]})
    m.assert_balanced({"id": 1, "lines": [{"category": "x", "amount": -8.25},
                                          {"accountId": "a1", "amount": 8.25}]})


def test_amounts_are_written_as_the_app_would_write_them(m):
    """Whole pounds as integers, no float residue, and never -0."""
    t = dict(UNCATEGORISED, amount=-0.1 - 0.2)          # 0.30000000000000004
    out, _ = m.convert_transaction(t)
    assert dumps(out["lines"]) == ('[{"category":"","amount":-0.3,"vat":null,"vatRate":"Auto"},'
                                   '{"accountId":"a1","amount":0.3,"vat":null,"vatRate":"Auto"}]')
    t = dict(SHELL, amount=-3.2, lines=[{"category": "3210", "amount": -3.2}])
    out, _ = m.convert_transaction(t)
    assert "-0" not in dumps(out["lines"])


# ---- one file --------------------------------------------------------------

def write_books(folder, name, data):
    p = Path(folder) / name
    p.write_text(dumps(data), encoding="utf-8")
    return p


def test_a_file_is_converted_backed_up_and_untouched_elsewhere(m, tmp_path):
    data = books_with(SHELL, HEADER_CAT, UNCATEGORISED, NEW_OPENING)
    p = write_books(tmp_path, "Client_999-books.json", data)
    original = p.read_bytes()
    summary = m.migrate_file(p, write=True)
    assert summary["read"] == 4 and summary["converted"] == 3 and summary["already"] == 1
    assert summary["skipped"] == {} and summary["written"] is True
    bak = tmp_path / "Client_999-books.json.bak-before-lines-migration"
    assert bak.read_bytes() == original
    after = json.loads(p.read_text(encoding="utf-8"))
    for k in data:
        if k != "transactions":
            assert after[k] == data[k], k
    assert list(after) == list(data)
    for t in after["transactions"]:
        assert sum_lines(t) == 0
        assert "amount" not in t and "accountId" not in t
    assert after["transactions"][0]["lines"][:3] == SHELL["lines"]


def test_a_second_run_changes_nothing(m, tmp_path):
    p = write_books(tmp_path, "Client_999-books.json", books_with(SHELL, UNCATEGORISED))
    m.migrate_file(p, write=True)
    once = p.read_bytes()
    (tmp_path / "Client_999-books.json.bak-before-lines-migration").unlink()
    summary = m.migrate_file(p, write=True)
    assert summary["converted"] == 0 and summary["written"] is False
    assert p.read_bytes() == once
    assert not (tmp_path / "Client_999-books.json.bak-before-lines-migration").exists()


def test_a_dry_run_writes_nothing(m, tmp_path):
    p = write_books(tmp_path, "Client_999-books.json", books_with(SHELL))
    original = p.read_bytes()
    summary = m.migrate_file(p, write=False)
    assert summary["converted"] == 1 and summary["written"] is False
    assert p.read_bytes() == original
    assert list(tmp_path.iterdir()) == [p]


def test_an_unbalanced_transaction_refuses_the_whole_file(m, tmp_path, monkeypatch):
    p = write_books(tmp_path, "Client_999-books.json", books_with(HEADER_CAT, UNCATEGORISED))
    original = p.read_bytes()
    real = m.convert_transaction

    def broken(t):
        out, status = real(t)
        if out.get("id") == 6:
            out["lines"] = [l for l in out["lines"] if l.get("category") != ""]
        return out, status

    monkeypatch.setattr(m, "convert_transaction", broken)
    with pytest.raises(m.Unbalanced):
        m.migrate_file(p, write=True)
    assert p.read_bytes() == original
    assert list(tmp_path.iterdir()) == [p]


def test_an_existing_backup_is_never_overwritten(m, tmp_path):
    p = write_books(tmp_path, "Client_999-books.json", books_with(SHELL))
    bak = tmp_path / "Client_999-books.json.bak-before-lines-migration"
    bak.write_bytes(b"an earlier original")
    original = p.read_bytes()
    with pytest.raises(m.Refused):
        m.migrate_file(p, write=True)
    assert bak.read_bytes() == b"an earlier original"
    assert p.read_bytes() == original


def test_an_old_shape_opening_is_reported_and_the_rest_converted(m, tmp_path):
    p = write_books(tmp_path, "Client_999-books.json", books_with(OLD_OPENING, UNCATEGORISED))
    summary = m.migrate_file(p, write=True)
    assert summary["converted"] == 1
    assert summary["skipped"] == {"opening balance in the old shape": [3]}
    after = json.loads(p.read_text(encoding="utf-8"))
    assert after["transactions"][0] == OLD_OPENING


def test_a_shape_the_brief_does_not_describe_refuses_the_file(m, tmp_path):
    """A transaction with no account cannot have a money line, and a line that
    is neither a category nor money is not a shape this script knows."""
    for odd in (dict(UNCATEGORISED, accountId=None),
                dict(SHELL, lines=[{"category": "", "amount": -71.68}])):
        p = write_books(tmp_path, "Client_999-books.json", books_with(odd))
        original = p.read_bytes()
        with pytest.raises(m.Refused):
            m.migrate_file(p, write=True)
        assert p.read_bytes() == original


def test_a_file_with_nothing_to_convert_is_not_rewritten(m, tmp_path):
    p = write_books(tmp_path, "Client_999-books.json", books_with())
    summary = m.migrate_file(p, write=True)
    assert summary["read"] == 0 and summary["written"] is False
    assert list(tmp_path.iterdir()) == [p]


# ---- which files -----------------------------------------------------------

def test_only_named_clients_are_selected(m, tmp_path):
    for n in ("Client_004", "Client_006", "Client_007"):
        write_books(tmp_path, n + "-books.json", books_with())
    (tmp_path / "Client_004-books.json.bak-after-10x-test").write_text("{}")
    picked = m.select_files(tmp_path, ["Client_004", "Client_007"], every=False)
    assert [p.name for p in picked] == ["Client_004-books.json", "Client_007-books.json"]
    picked = m.select_files(tmp_path, [], every=True)
    assert [p.name for p in picked] == ["Client_004-books.json", "Client_006-books.json",
                                       "Client_007-books.json"]
    with pytest.raises(m.Refused):
        m.select_files(tmp_path, [], every=False)
    with pytest.raises(m.Refused):
        m.select_files(tmp_path, ["Client_005"], every=False)
