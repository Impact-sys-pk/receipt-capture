"""The Beancount generator. Stage E, 2026-11-19.

`archive/PROMPT_claude_code_2026-11-19_beancount_generator.md`, from Paul's decisions in
`archive/2026-11-19_NOTE_ledger_decisions.md`. Beancount is a second engine reading the
same figures as IntelliBooks. It never writes to the books.

**The risk is the signs.** The books carry money out of a bank as a negative
line and Beancount carries an expense as a positive posting, so every line is
negated. The consultant session negated the category lines and not the money
line on its first attempt, and every transaction failed to balance. The first
tests below are written to catch exactly that.

Every generated file here is also loaded through Beancount's own loader, which
runs the same checks as `bean-check`, so a file that is wrong in a way the
assertions do not name still fails.
"""

import importlib.util
import json
from decimal import Decimal
from pathlib import Path

import pytest
from beancount import loader
from beancount.core import data as bdata

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "generate_beancount.py"


def load():
    spec = importlib.util.spec_from_file_location("generate_beancount", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def g():
    return load()


def cat(code, name, type_, box="", mtd="", vat="Not set"):
    return {"code": code, "name": name, "type": type_, "status": "active", "appliesTo": "all",
            "vat": vat, "vatRecovery": "", "sa103fBox": box, "vatVariable": "No",
            "vatExplanation": "", "mtdCategory": mtd, "notes": ""}


CATEGORIES = [
    cat("7301", "Fuel and oil", "expenses", "20", "travelCosts", "Standard"),
    cat("7391", "Car wash", "expenses", "20", "travelCosts", "Standard"),
    cat("3200", "Capital introduced", "equity", "97"),
    cat("3210", "Drawings", "equity"),
    cat("4000", "Sales", "income", "15", "turnover", "Standard"),
    # `assets`, as the books hold it: parseChartCsv() converts the chart's `either`
    # on import. Brief of 2026-11-19 evening, part 2.
    cat("1900", "Suspense account - balance sheet", "assets"),
    cat("9995", "Uncategorised", "expenses"),
    cat("2109", "Accruals", "liabilities"),
]
PERSONAL = "Equity:3200-CapitalIntroduced:PersonalNotional"

# Paul's example of 2026-11-20: an accrued expense at the opening date is a
# debit to the expense and a credit to accruals, and touches no bank.
ACCRUAL = {"id": 31, "date": "2026-04-06", "desc": "Opening balances", "status": "new",
           "openingBalance": True, "receiptId": None, "transferId": None,
           "lines": [{"category": "7301", "amount": -120, "vat": None, "vatRate": "Auto"},
                     {"category": "2109", "amount": 120, "vat": None, "vatRate": "Auto"}]}

# Shaun's 2026-09-21 Shell transaction in the lines shape, section 3 of the note.
SHELL = {"id": 1, "date": "2026-09-21", "desc": "Shell Co-op Harborne", "status": "new",
         "receiptId": "r-abc", "transferId": None,
         "lines": [{"category": "7301", "amount": -64.88, "vat": 5.95, "vatRate": "Auto"},
                   {"category": "7391", "amount": -3.6, "vat": None, "vatRate": "Auto"},
                   {"category": "3210", "amount": -3.2, "vat": None, "vatRate": "Auto"},
                   {"accountId": "amwlw80f0", "amount": 71.68, "vat": None, "vatRate": "Auto"}]}

UNCAT = {"id": 6, "date": "2026-05-01", "desc": "AMAZON EU SARL UK BRANCH", "status": "posted",
         "receiptId": None, "transferId": None,
         "lines": [{"category": "", "amount": -8.25, "vat": None, "vatRate": "Auto"},
                   {"accountId": "a1", "amount": 8.25, "vat": None, "vatRate": "Auto"}]}

SALE = {"id": 2, "date": "2026-04-10", "desc": "J HARPER \"& SONS\" INVOICE", "status": "posted",
        "receiptId": None, "transferId": None,
        "lines": [{"category": "4000", "amount": 420, "vat": 70, "vatRate": "20%"},
                  {"accountId": "a1", "amount": -420, "vat": None, "vatRate": "Auto"}]}

SUSPENSE = {"id": 9, "date": "2026-04-06", "desc": "Opening balances", "status": "new",
            "openingBalance": True, "receiptId": None, "transferId": None,
            "lines": [{"accountId": "a1", "amount": -54.99, "vat": None, "vatRate": "Auto"},
                      {"category": "1900", "amount": 54.99, "vat": None, "vatRate": "Auto"}]}


def books(*txns, categories=CATEGORIES, **extra):
    b = {"client_id": "Client_999", "currency": "GBP", "chartSource": "PHV_DRIVER.csv",
         "accounts": [{"id": "a1", "name": "Bank current", "type": "bank", "code": "1200"},
                      {"id": "amwlw80f0", "name": "Personal (notional)", "type": "personal"}],
         "categories": json.loads(json.dumps(categories)),
         "transactions": json.loads(json.dumps(list(txns)))}
    b.update(extra)
    return b


# A transfer of 100.00 from the bank to the personal account, as two legs. Each
# leg carries one empty-category line for its whole amount and a money line.
LEG_OUT = {"id": 21, "date": "2026-06-01", "desc": "TRANSFER TO PERSONAL ACCOUNT", "status": "new",
           "receiptId": None, "transferId": "tr1",
           "lines": [{"category": "", "amount": -100, "vat": None, "vatRate": "Auto"},
                     {"accountId": "a1", "amount": 100, "vat": None, "vatRate": "Auto"}]}
LEG_IN = {"id": 22, "date": "2026-06-01", "desc": "TRANSFER FROM BANK", "status": "new",
          "receiptId": None, "transferId": "tr1",
          "lines": [{"category": "", "amount": 100, "vat": None, "vatRate": "Auto"},
                    {"accountId": "amwlw80f0", "amount": -100, "vat": None, "vatRate": "Auto"}]}


def postings_of(text):
    entries, errors, _ = loader.load_string(text)
    assert not errors, [e.message for e in errors]
    out = {}
    for e in entries:
        if isinstance(e, bdata.Transaction):
            for p in e.postings:
                out[(e.meta["books_id"], p.account)] = p.units.number
    return entries, out


# ---- names -----------------------------------------------------------------

def test_names_are_title_cased_letters_and_digits(g):
    assert g.component("Fuel and oil") == "FuelAndOil"
    assert g.component("Personal (notional)") == "PersonalNotional"
    assert g.component("Postage & Courier Services") == "PostageCourierServices"
    assert g.component("Suspense account - balance sheet") == "SuspenseAccountBalanceSheet"
    assert g.component("VAT on imports") == "VATOnImports"


def test_roots_follow_the_type(g):
    by = {c["code"]: c for c in CATEGORIES}
    assert g.category_account(by["7301"]) == "Expenses:7301-FuelAndOil"
    assert g.category_account(by["3210"]) == "Equity:3210-Drawings"
    assert g.category_account(by["4000"]) == "Income:4000-Sales"
    assert g.category_account(by["1900"]) == "Assets:1900-SuspenseAccountBalanceSheet"
    # Not "Trade creditors": tests/test_sector_name.py bans the old word in any
    # git-tracked test string, and that name trips it.
    assert g.category_account(cat("2109", "Accruals", "liabilities")) == \
        "Liabilities:2109-Accruals"
    assert g.category_account(cat("1001", "Debtors", "assets")) == "Assets:1001-Debtors"


def test_an_either_type_is_refused(g):
    """Replaces test_an_either_account_is_under_assets. Paul's decision of
    2026-11-19 evening: no books file can hold `either`, so the rule mapping it
    to Assets is deleted and the type is refused like any other unknown one."""
    with pytest.raises(g.Refused, match="either"):
        g.category_account(cat("1900", "Suspense account - balance sheet", "either"))
    either = [c if c["code"] != "1900" else cat("1900", "Suspense account - balance sheet", "either")
              for c in CATEGORIES]
    with pytest.raises(g.Refused, match="either"):
        g.generate(books(SUSPENSE, categories=either))


def test_money_accounts_with_and_without_a_code(g):
    b = books()
    assert g.money_account(b["accounts"][0]) == "Assets:1200-BankCurrent"
    assert g.money_account(dict(b["accounts"][0], code=None)) == "Assets:BankCurrent"


# ---- the personal (notional) account -----------------------------------------

def test_the_personal_account_sits_under_capital_introduced(g):
    """Part 3. Paul's decision of 2026-11-19 at 19:23."""
    _, post = postings_of(g.generate(books(SHELL)))
    assert post[("1", PERSONAL)] == Decimal("-71.68")
    assert not any(a.startswith("Assets:PersonalNotional") for _, a in post)


def test_the_parent_is_named_from_the_clients_own_chart(g):
    renamed = [c if c["code"] != "3200" else cat("3200", "Owner capital in", "equity")
               for c in CATEGORIES]
    _, post = postings_of(g.generate(books(SHELL, categories=renamed)))
    assert ("1", "Equity:3200-OwnerCapitalIn:PersonalNotional") in post


def test_a_personal_account_with_no_capital_introduced_account_is_refused(g):
    without = [c for c in CATEGORIES if c["code"] != "3200"]
    with pytest.raises(g.Refused, match=r"Client_999.*no capital introduced"):
        g.generate(books(SHELL, categories=without))


def test_a_personal_account_with_two_capital_introduced_accounts_is_refused(g):
    """A partnership's chart carries one per partner, 3200 to 3209, from
    applyPartnerBlocks() in IntelliBooks-Desktop-v3.html. Refused, not guessed."""
    two = [c for c in CATEGORIES if c["code"] != "3200"] + [
        cat("3200", "Capital introduced - Partner 1", "equity"),
        cat("3201", "Capital introduced - Partner 2", "equity")]
    with pytest.raises(g.Refused, match=r"Client_999.*more than one.*3200.*3201"):
        g.generate(books(SHELL, categories=two))


def test_no_capital_account_is_needed_where_the_personal_account_is_not_posted_to(g):
    without = [c for c in CATEGORIES if c["code"] != "3200"]
    _, post = postings_of(g.generate(books(SALE, categories=without)))
    assert ("2", "Assets:1200-BankCurrent") in post


# ---- an opening position with no bank line -------------------------------------

def test_an_opening_position_with_no_bank_line_is_accepted(g):
    """Paul's decision of 2026-11-20, as the accounting authority."""
    _, post = postings_of(g.generate(books(ACCRUAL)))
    assert post == {("31", "Expenses:7301-FuelAndOil"): Decimal("120.00"),
                    ("31", "Liabilities:2109-Accruals"): Decimal("-120.00")}


def test_an_opening_position_with_no_bank_line_that_does_not_balance_is_refused(g):
    lopsided = dict(ACCRUAL, lines=[ACCRUAL["lines"][0], dict(ACCRUAL["lines"][1], amount=100)])
    with pytest.raises(g.Refused, match="not nil"):
        g.generate(books(lopsided))


def test_any_other_transaction_with_no_bank_line_is_still_refused(g):
    """A bank line is what an imported or posted transaction is made of."""
    with pytest.raises(g.Refused, match="lines shape"):
        g.generate(books(dict(ACCRUAL, openingBalance=False)))
    with pytest.raises(g.Refused, match="lines shape"):
        g.generate(books({k: v for k, v in ACCRUAL.items() if k != "openingBalance"}))


def test_an_opening_position_with_no_lines_at_all_is_refused(g):
    with pytest.raises(g.Refused, match="lines shape"):
        g.generate(books(dict(ACCRUAL, lines=[])))


# ---- transfers ---------------------------------------------------------------

def test_a_transfer_with_one_uncategorised_line_is_generated_and_nets_to_nil(g):
    """Part 1. rsCatTotals() skips a transferId transaction, so IntelliBooks
    shows nothing on Uncategorised; the two legs' 9995 postings cancel."""
    entries, post = postings_of(g.generate(books(LEG_OUT, LEG_IN)))
    assert post == {("21", "Expenses:9995-Uncategorised"): Decimal("100.00"),
                    ("21", "Assets:1200-BankCurrent"): Decimal("-100.00"),
                    ("22", "Expenses:9995-Uncategorised"): Decimal("-100.00"),
                    ("22", PERSONAL): Decimal("100.00")}
    assert sum(v for (_, a), v in post.items() if a.startswith("Expenses:9995")) == 0


def test_a_transfer_carrying_a_coded_category_line_is_refused_naming_the_codes(g):
    """Part 1. A split transaction made a transfer keeps its split lines, and
    bean-check passes it, so this refusal is the only thing that catches it."""
    with pytest.raises(g.Refused, match=r"transaction 1 .*transfer.*3210, 7301, 7391"):
        g.generate(books(dict(SHELL, transferId="tr9")))


# ---- signs -----------------------------------------------------------------

def test_every_line_is_negated_the_money_line_included(g):
    """Mutation 1. The consultant session's first attempt negated the category
    lines and not the money line."""
    _, post = postings_of(g.generate(books(SHELL)))
    assert post == {
        ("1", "Expenses:7301-FuelAndOil"): Decimal("64.88"),
        ("1", "Expenses:7391-CarWash"): Decimal("3.60"),
        ("1", "Equity:3210-Drawings"): Decimal("3.20"),
        ("1", PERSONAL): Decimal("-71.68"),
    }


def test_money_in_is_a_debit_to_the_bank_and_a_credit_to_income(g):
    _, post = postings_of(g.generate(books(SALE)))
    assert post == {("2", "Income:4000-Sales"): Decimal("-420.00"),
                    ("2", "Assets:1200-BankCurrent"): Decimal("420.00")}


def test_every_transaction_and_the_file_total_nil(g):
    entries, post = postings_of(g.generate(books(SHELL, UNCAT, SALE, SUSPENSE)))
    assert sum(post.values()) == 0
    for e in entries:
        if isinstance(e, bdata.Transaction):
            assert sum(p.units.number for p in e.postings) == 0, e.meta["books_id"]


# ---- uncategorised ---------------------------------------------------------

def test_an_empty_category_maps_to_9995_named_from_the_chart(g):
    """Mutation 3. Paul's decisions 13 and 14. Drop it and the transaction no
    longer balances."""
    _, post = postings_of(g.generate(books(UNCAT)))
    assert post == {("6", "Expenses:9995-Uncategorised"): Decimal("8.25"),
                    ("6", "Assets:1200-BankCurrent"): Decimal("-8.25")}


def test_9995_is_named_from_the_chart_not_hardcoded(g):
    renamed = [c if c["code"] != "9995" else cat("9995", "Not yet analysed", "expenses")
               for c in CATEGORIES]
    _, post = postings_of(g.generate(books(UNCAT, categories=renamed)))
    assert ("6", "Expenses:9995-NotYetAnalysed") in post


def test_9995_missing_from_the_books_is_read_from_the_published_chart(g):
    without = [c for c in CATEGORIES if c["code"] != "9995"]
    chart = {"9995": {"code": "9995", "name": "Uncategorised", "type": "expenses",
                      "sa103fBox": "", "mtdCategory": "", "vat": "Not set"}}
    _, post = postings_of(g.generate(books(UNCAT, categories=without), chart=chart))
    assert ("6", "Expenses:9995-Uncategorised") in post
    with pytest.raises(g.Refused):
        g.generate(books(UNCAT, categories=without))


# ---- what rides on each entry ----------------------------------------------

def test_open_carries_the_chart_fields_only_where_present(g):
    entries, _ = postings_of(g.generate(books(SHELL, SUSPENSE)))
    opens = {e.account: e for e in entries if isinstance(e, bdata.Open)}
    fuel = opens["Expenses:7301-FuelAndOil"].meta
    assert (fuel["sa103f_box"], fuel["mtd_category"], fuel["vat_treatment"]) == \
        ("20", "travelCosts", "Standard")
    drawings = opens["Equity:3210-Drawings"].meta
    assert "sa103f_box" not in drawings and "mtd_category" not in drawings
    assert drawings["vat_treatment"] == "Not set"
    assert "sa103f_box" not in opens[PERSONAL].meta


def test_vat_treatment_is_left_off_for_a_client_not_vat_registered(g):
    """Part 4. sa103f_box and mtd_category stay."""
    entries, _ = postings_of(g.generate(books(SHELL, vatRegistered=False)))
    opens = {e.account: e.meta for e in entries if isinstance(e, bdata.Open)}
    assert (opens["Expenses:7301-FuelAndOil"]["sa103f_box"],
            opens["Expenses:7301-FuelAndOil"]["mtd_category"]) == ("20", "travelCosts")
    assert not any("vat_treatment" in m for m in opens.values())


def test_vat_treatment_is_written_when_registered_and_when_the_flag_is_absent(g):
    """Part 4. Absent means unknown, not false: no books file saved before
    2026-11-19 evening carries the flag."""
    for extra in ({"vatRegistered": True}, {}):
        entries, _ = postings_of(g.generate(books(SHELL, **extra)))
        opens = {e.account: e.meta for e in entries if isinstance(e, bdata.Open)}
        assert opens["Expenses:7301-FuelAndOil"]["vat_treatment"] == "Standard", extra


def test_opens_are_dated_the_day_before_the_earliest_transaction(g):
    entries, _ = postings_of(g.generate(books(SHELL, UNCAT)))
    dates = {str(e.date) for e in entries if isinstance(e, bdata.Open)}
    assert dates == {"2026-04-30"}


def test_transaction_carries_ids_and_the_posted_flag(g):
    entries, _ = postings_of(g.generate(books(SHELL, SALE)))
    tx = {e.meta["books_id"]: e for e in entries if isinstance(e, bdata.Transaction)}
    assert tx["1"].flag == "!" and tx["1"].meta["receipt_id"] == "r-abc"
    assert tx["2"].flag == "*" and "receipt_id" not in tx["2"].meta
    assert tx["2"].narration == 'J HARPER "& SONS" INVOICE'


def test_an_empty_client_is_a_valid_file(g):
    entries, post = postings_of(g.generate(books()))
    assert post == {}


# ---- Fava's signs ----------------------------------------------------------
# PROMPT_claude_code_2026-11-21_the_ledger_tells_fava_the_signs.md. Fava 1.31
# shows income, and so net profit, with Beancount's sign unless the ledger
# carries this option: a loss of 97.48 was shown to Paul as Net Profit 97.48.

def fava_options(entries):
    return [e for e in entries if isinstance(e, bdata.Custom) and e.type == "fava-option"]


def test_the_ledger_tells_fava_to_show_income_liabilities_and_equity_inverted(g):
    entries, _ = postings_of(g.generate(books(SHELL, SALE)))
    opts = fava_options(entries)
    assert len(opts) == 1, opts
    # Fava's parse_option_custom_entry() refuses a value that is not a string,
    # and reads a boolean option as value.lower() == "true".
    values = [v.value for v in opts[0].values]
    assert values == ["invert-income-liabilities-equity", "true"], values
    assert all(isinstance(v, str) for v in values)


def test_the_option_is_dated_with_the_opens_so_it_adds_no_year(g):
    """Fava lists a year for every entry, custom ones included, so a directive
    dated outside the ledger's own years puts a year in Fava's menu."""
    entries, _ = postings_of(g.generate(books(SHELL, UNCAT)))
    opens = {e.date for e in entries if isinstance(e, bdata.Open)}
    assert {o.date for o in fava_options(entries)} == opens
    years = {e.date.year for e in entries if not isinstance(e, bdata.Custom)}
    assert {e.date.year for e in entries} == years


def test_an_empty_client_carries_the_option_and_still_loads(g):
    entries, post = postings_of(g.generate(books()))
    assert post == {}
    opts = fava_options(entries)
    assert [str(o.date) for o in opts] == [g.EMPTY_LEDGER_OPTION_DATE]


# ---- refusals --------------------------------------------------------------

def test_refusals(g):
    with pytest.raises(g.Refused):        # a line that does not sum to nil
        g.generate(books(dict(UNCAT, lines=UNCAT["lines"][:1])))
    with pytest.raises(g.Refused):        # still in the old shape
        g.generate(books({"id": 3, "date": "2026-01-01", "amount": -5, "accountId": "a1",
                          "category": "7301", "status": "new", "lines": []}))
    with pytest.raises(g.Refused):        # a code the chart does not hold
        g.generate(books(dict(SALE, lines=[dict(SALE["lines"][0], category="4999"),
                                           SALE["lines"][1]])))
    with pytest.raises(g.Refused):        # an account the books do not hold
        g.generate(books(dict(UNCAT, lines=[UNCAT["lines"][0],
                                            dict(UNCAT["lines"][1], accountId="zz")])))


# ---- files -----------------------------------------------------------------

def test_writes_one_file_per_client_and_never_beside_the_books(g, tmp_path):
    bdir = tmp_path / "practice" / "IntelliBooks" / "Books"
    bdir.mkdir(parents=True)
    src = bdir / "Client_999-books.json"
    src.write_text(json.dumps(books(SHELL)), encoding="utf-8")
    before = src.read_bytes()
    out = tmp_path / "out"
    out.mkdir()
    written = g.main([str(src), "--out", str(out)])
    assert written == 0
    assert (out / "Client_999.beancount").exists()
    assert src.read_bytes() == before
    assert sorted(p.name for p in bdir.iterdir()) == ["Client_999-books.json"]
    for inside in (bdir, tmp_path / "practice"):
        assert g.main([str(src), "--out", str(inside)]) == 1
        assert not (inside / "Client_999.beancount").exists()
