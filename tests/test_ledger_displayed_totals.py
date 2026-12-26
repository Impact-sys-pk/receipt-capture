"""The ledger check compares what IntelliBooks shows. 2026-12-26.

`PROMPT_claude_code_2026-12-26_the_check_compares_the_screen.md`.

IntelliBooks Desktop writes the Trial Balance's own figures into the books file
as `displayedTotals` when it saves. `worker.ledger_check.check_one()` sums the
ledger Beancount loaded, per account, and compares. A difference is the fourth
outcome, `differs`, and its reason names the usual cause first: the books file
was edited outside IntelliBooks, which a save in IntelliBooks clears.

Every test drives temp folders from `test_ledger_check.Folders`. None reaches
the live books or `C:\\IntelliBooks\\ledger\\`.
"""

import io
import json
import tempfile
import unittest
from pathlib import Path

import check_ledger
from worker import ledger_check
from test_ledger_check import Folders, books, LOGGER

SAVED = "2026-11-20T14:00:00.000Z"


def with_totals(b, accounts, categories, saved_at=None):
    b["displayedTotals"] = {"savedAt": saved_at or b.get("savedAt"),
                            "accounts": accounts, "categories": categories}
    return b


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, b):
        path = self.f.books_dir / f"{b['client_id']}-books.json"
        path.write_text(json.dumps(b), encoding="utf-8")
        return path

    def check(self, b):
        return ledger_check.check_one(self.write(b), self.f.charts_dir, self.f.ledger_dir)


# ---------------------------------------------------------------------------
# 1. The four behaviours the brief names.
# ---------------------------------------------------------------------------

class TheComparisonTest(Base):

    def test_figures_that_agree_pass(self):
        """The fixture's sale: 420 into the bank, 420 of Sales. Debit positive,
        so the bank is 420.00 and Sales, a credit, is -420.00."""
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00"}, {"4000": "-420.00"}))
        self.assertEqual((r["outcome"], r["reason"]), ("passed", None), r)
        self.assertEqual(r["displayed_totals"], "agreed")
        self.assertEqual(r["differences"], [])
        self.assertEqual(r["displayed_saved_at"], SAVED)

    def test_one_account_that_differs_is_named_with_both_figures(self):
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00"}, {"4000": "-400.00"}))
        self.assertEqual(r["outcome"], "differs", r)
        self.assertEqual(r["displayed_totals"], "differs")
        self.assertEqual(r["differences"], [
            {"account": "Income:4000-Sales", "intellibooks": "-400.00", "ledger": "-420.00"}])
        self.assertIn("Income:4000-Sales", r["reason"])
        self.assertIsNotNone(r["ledger_generated_at"])

    def test_no_displayed_totals_compares_nothing_and_says_so(self):
        """Said in its own field, not in `reason`: a pass has always carried
        reason None, and the Dashboard and `Ledger.bat` read it that way."""
        r = self.check(books("Client_001", SAVED))
        self.assertEqual((r["outcome"], r["reason"]), ("passed", None), r)
        self.assertEqual(r["displayed_totals"], "absent")
        self.assertEqual(r["differences"], [])
        self.assertIsNone(r["displayed_saved_at"])

    def test_one_penny_is_a_difference(self):
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00"}, {"4000": "-419.99"}))
        self.assertEqual(r["outcome"], "differs", r)
        self.assertEqual(r["differences"], [
            {"account": "Income:4000-Sales", "intellibooks": "-419.99", "ledger": "-420.00"}])

    def test_pennies_that_a_float_sum_would_get_wrong_agree(self):
        """0.10 + 0.20 is 0.30000000000000004 in floating point. Decimal, not
        float, or this reads as a difference."""
        b = books("Client_001", SAVED)
        b["transactions"][0]["lines"] = [{"category": "4000", "amount": 0.1},
                                         {"category": "4000", "amount": 0.2},
                                         {"accountId": "a1", "amount": -0.3}]
        r = self.check(with_totals(b, {"a1": "0.30"}, {"4000": "-0.30"}))
        self.assertEqual(r["outcome"], "passed", r)
        self.assertEqual(r["differences"], [])


# ---------------------------------------------------------------------------
# 2. Matching the two sides.
# ---------------------------------------------------------------------------

class MatchingTest(Base):

    def test_awaiting_a_category_and_9995_are_one_ledger_account(self):
        """A blank line posts to 9995 in the ledger. IntelliBooks keys it `""`,
        Awaiting a category, and keys an explicit 9995 line `"9995"`. The ledger
        holds both in one account, so the two are added before comparing."""
        b = books("Client_001", SAVED)
        b["transactions"].append(
            {"id": 2, "date": "2026-04-11", "desc": "Unknown", "status": "draft",
             "lines": [{"category": "", "amount": -30}, {"accountId": "a1", "amount": 30}]})
        b["transactions"].append(
            {"id": 3, "date": "2026-04-12", "desc": "Chosen", "status": "posted",
             "lines": [{"category": "9995", "amount": -5}, {"accountId": "a1", "amount": 5}]})
        r = self.check(with_totals(b, {"a1": "385.00"},
                                   {"4000": "-420.00", "": "30.00", "9995": "5.00"}))
        self.assertEqual(r["outcome"], "passed", r)
        r = self.check(with_totals(b, {"a1": "385.00"}, {"4000": "-420.00", "": "30.00"}))
        self.assertEqual(r["differences"], [
            {"account": "Expenses:9995-Uncategorised", "intellibooks": "30.00", "ledger": "35.00"}])

    def test_a_bank_account_is_matched_on_its_id_not_its_code(self):
        """The bank carries code 1200. A category coded 1200 must not be read as
        the bank, and the bank must not be read as category 1200."""
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00"}, {"4000": "-420.00", "1200": "0.00"}))
        self.assertEqual(r["outcome"], "passed", r)
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {}, {"4000": "-420.00", "1200": "420.00"}))
        self.assertEqual(r["outcome"], "differs", r)
        accounts = [d["account"] for d in r["differences"]]
        self.assertIn("Assets:1200-BankCurrent", accounts)
        self.assertTrue(any("1200" in a and a != "Assets:1200-BankCurrent" for a in accounts),
                        accounts)

    def test_a_personal_account_is_matched_on_its_id(self):
        b = books("Client_001", SAVED)
        b["categories"].append({"code": "3200", "name": "Capital introduced", "type": "equity"})
        b["accounts"].append({"id": "p1", "name": "Personal", "type": "personal"})
        b["transactions"].append(
            {"id": 2, "date": "2026-04-11", "desc": "Paid personally", "status": "posted",
             "lines": [{"category": "4000", "amount": 12.5}, {"accountId": "p1", "amount": -12.5}]})
        r = self.check(with_totals(b, {"a1": "420.00", "p1": "12.50"}, {"4000": "-432.50"}))
        self.assertEqual(r["outcome"], "passed", r)
        r = self.check(with_totals(b, {"a1": "420.00", "p1": "12.00"}, {"4000": "-432.50"}))
        self.assertEqual(r["differences"], [{"account": "Equity:3200-CapitalIntroduced:Personal",
                                             "intellibooks": "12.00", "ledger": "12.50"}])

    def test_a_figure_on_one_side_only_is_a_difference_against_nil(self):
        """The Trial Balance drops a nil row, so a missing key is nil."""
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00", "zz": "7.00"}, {"4000": "-420.00"}))
        self.assertEqual(r["differences"], [
            {"account": "account zz, which the books do not hold",
             "intellibooks": "7.00", "ledger": "0.00"}])
        r = self.check(with_totals(books("Client_001", SAVED), {"a1": "420.00"}, {}))
        self.assertEqual(r["differences"], [
            {"account": "Income:4000-Sales", "intellibooks": "0.00", "ledger": "-420.00"}])

    def test_figures_written_as_numbers_are_read_exactly(self):
        r = self.check(with_totals(books("Client_001", SAVED), {"a1": 420}, {"4000": -420.0}))
        self.assertEqual(r["outcome"], "passed", r)


# ---------------------------------------------------------------------------
# 3. What the result says. Paul's decision: name the usual cause and the cure.
# ---------------------------------------------------------------------------

class TheWordsTest(Base):

    def test_a_difference_names_an_outside_edit_first_and_how_to_clear_it(self):
        r = self.check(with_totals(books("Client_001", SAVED),
                                   {"a1": "420.00"}, {"4000": "-400.00"}))
        reason = r["reason"]
        outside = reason.find("outside IntelliBooks")
        fault = reason.find("reading")
        self.assertGreaterEqual(outside, 0, reason)
        self.assertGreater(fault, outside, "the fault is named before the usual cause")
        self.assertIn("Client_001", reason)
        self.assertIn("save", reason)

    def test_totals_not_written_with_the_books_say_so(self):
        b = with_totals(books("Client_001", SAVED), {"a1": "420.00"}, {"4000": "-400.00"},
                        saved_at="2026-11-19T09:00:00.000Z")
        r = self.check(b)
        self.assertIn("not written together", r["reason"])
        self.assertEqual(r["displayed_saved_at"], "2026-11-19T09:00:00.000Z")

    def test_a_block_that_will_not_read_is_refused_by_name(self):
        r = self.check(with_totals(books("Client_001", SAVED), {"a1": "four"}, {}))
        self.assertEqual(r["outcome"], "refused", r)
        self.assertIn("displayedTotals", r["reason"])
        r = self.check(dict(books("Client_001", SAVED), displayedTotals=[]))
        self.assertEqual(r["outcome"], "refused", r)
        self.assertIn("displayedTotals", r["reason"])

    def test_a_beancount_refusal_is_not_compared(self):
        """Refused stays refused. A ledger Beancount rejects has no sums worth
        comparing."""
        from unittest.mock import patch
        bad = "2026-01-01 * \"x\"\n  Assets:Nowhere  1.00 GBP\n  Income:Nowhere  -1.00 GBP\n"
        with patch.object(ledger_check.generate_beancount, "generate", return_value=bad):
            r = self.check(with_totals(books("Client_001", SAVED), {"a1": "1.00"}, {}))
        self.assertEqual(r["outcome"], "refused")
        self.assertIsNone(r["displayed_totals"])


# ---------------------------------------------------------------------------
# 4. Both routes carry it.
# ---------------------------------------------------------------------------

class TheRoutesTest(Base):

    def test_the_automatic_route_logs_a_difference_and_writes_it(self):
        self.write(with_totals(books("Client_001", SAVED), {"a1": "420.00"}, {"4000": "-400.00"}))
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            self.f.run(ledger_check.State())
        self.assertEqual(len(logs.records), 1)
        self.assertIn("Client_001", logs.output[0])
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["outcome"], "differs")
        self.assertEqual(len(r["differences"]), 1)

    def test_the_on_demand_route_has_its_own_exit_code_and_prints_each_difference(self):
        self.write(with_totals(books("Client_001", SAVED), {"a1": "420.00"}, {"4000": "-400.00"}))
        out = io.StringIO()
        code = check_ledger.check("Client_001", books_dir=self.f.books_dir,
                                  charts_dir=self.f.charts_dir, ledger_dir=self.f.ledger_dir,
                                  now=lambda: "2026-11-21T09:00:00+00:00", out=out)
        text = out.getvalue()
        self.assertEqual(code, check_ledger.EXIT_DIFFERS, text)
        self.assertIn("Ledger check for Client_001: differs", text)
        self.assertIn("Difference: Income:4000-Sales, IntelliBooks -400.00, ledger -420.00", text)

    def test_the_on_demand_route_says_when_nothing_was_compared(self):
        self.write(books("Client_001", SAVED))
        out = io.StringIO()
        code = check_ledger.check("Client_001", books_dir=self.f.books_dir,
                                  charts_dir=self.f.charts_dir, ledger_dir=self.f.ledger_dir,
                                  now=lambda: "2026-11-21T09:00:00+00:00", out=out)
        text = out.getvalue()
        self.assertEqual(code, check_ledger.EXIT_PASSED, text)
        line = [ln for ln in text.splitlines() if ln.startswith("IntelliBooks figures: ")]
        self.assertEqual(len(line), 1, text)
        self.assertIn("not compared", line[0])
        self.assertIn("displayedTotals", line[0])
        self.assertNotIn("Difference: ", text)

    def test_the_differs_exit_code_is_its_own(self):
        codes = [check_ledger.EXIT_PASSED, check_ledger.EXIT_REFUSED, check_ledger.EXIT_SKIPPED,
                 check_ledger.EXIT_NO_SUCH_CLIENT, check_ledger.EXIT_LEDGER_CHECK_OFF,
                 check_ledger.EXIT_CANNOT_START, check_ledger.EXIT_DIFFERS]
        self.assertEqual(len(set(codes)), len(codes), codes)
        self.assertNotIn(1, codes)


if __name__ == "__main__":
    unittest.main()
