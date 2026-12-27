"""A republished chart is rechecked too. 2026-12-27.

`PROMPT_claude_code_2026-12-27_the_chart_in_the_key.md`, Paul's decision of the
same day, from flag 1 of `2026-12-27_REPORT_claude_code_the_recheck.md`.

A ledger is generated from the books file and the chart the books name. Since
`393e824` `run()` keys a client on its books file. **It now also keys every
client on the state of the charts folder as a whole**: each file's name,
modification time and the SHA-256 of its bytes. Any change in the folder
rechecks every client. A chart the books name and the folder lacks is not an
error, as before, and the folder's state is the same from poll to poll, so it is
not rechecked on every poll.

Every test drives temp folders from `test_ledger_check.Folders`. None reaches
the live charts or `C:\\IntelliBooks\\ledger\\`.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path

from worker import ledger_check
from test_ledger_check import Folders, books

SECOND = 1_000_000_000  # nanoseconds
CHART = ("code,name,type,sa103f_box,mtd_itsa_category,vat_default\n"
         "4000,{name},income,,,\n")


def set_mtime(path, ns):
    os.utime(path, ns=(ns, ns))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))
        self.state = ledger_check.State()
        self.chart = self.f.charts_dir / "TEST_CHART.csv"

    def tearDown(self):
        self._tmp.cleanup()

    def save_needing_the_chart(self, client_id):
        """Books without 4000 in their own categories, so the sale's account
        comes from the chart."""
        b = books(client_id)
        b["categories"] = [c for c in b["categories"] if c["code"] != "4000"]
        path = self.f.books_dir / f"{client_id}-books.json"
        path.write_text(json.dumps(b), encoding="utf-8")
        return path

    def ledger_text(self, client_id):
        return (self.f.ledger_dir / f"{client_id}.beancount").read_text(encoding="utf-8")


class TheChartInTheKeyTest(Base):

    def test_a_chart_changed_with_the_books_untouched_is_rechecked(self):
        self.chart.write_text(CHART.format(name="Sales"), encoding="utf-8")
        books_file = self.save_needing_the_chart("Client_001")
        self.f.run(self.state)
        self.assertIn("Income:4000-Sales", self.ledger_text("Client_001"))
        books_before = (books_file.stat().st_mtime_ns, books_file.read_bytes())

        self.chart.write_text(CHART.format(name="Turnover"), encoding="utf-8")
        set_mtime(self.chart, self.chart.stat().st_mtime_ns + SECOND)
        self.assertEqual(self.f.run(self.state), ["Client_001"])
        self.assertIn("Income:4000-Turnover", self.ledger_text("Client_001"))
        self.assertEqual((books_file.stat().st_mtime_ns, books_file.read_bytes()), books_before)
        self.assertEqual(self.f.run(self.state), [], "checked again with nothing changed")

    def test_a_chart_with_other_bytes_under_the_same_time_is_rechecked(self):
        """A chart restored from a backup by a tool that keeps the time. Added
        after mutation C4, which dropped the hash, survived every other test."""
        self.chart.write_text(CHART.format(name="Sales"), encoding="utf-8")
        self.save_needing_the_chart("Client_001")
        self.f.run(self.state)
        before = self.chart.stat().st_mtime_ns
        self.chart.write_text(CHART.format(name="Turnover"), encoding="utf-8")
        set_mtime(self.chart, before)
        self.assertEqual(self.chart.stat().st_mtime_ns, before)
        self.assertEqual(self.f.run(self.state), ["Client_001"])

    def test_a_chart_untouched_is_still_skipped(self):
        self.chart.write_text(CHART.format(name="Sales"), encoding="utf-8")
        self.save_needing_the_chart("Client_001")
        self.f.save("Client_002")
        self.assertEqual(sorted(self.f.run(self.state)), ["Client_001", "Client_002"])
        self.assertEqual(self.f.run(self.state), [])
        self.assertEqual(self.f.run(self.state), [])

    def test_a_chart_named_and_absent_is_not_rechecked_on_every_poll(self):
        """The fixture's books carry 4000 themselves, so a missing chart does
        not stop them passing: `check_one()` falls back to an empty chart."""
        self.f.save("Client_001")
        self.assertFalse(self.chart.exists())
        self.assertEqual(self.f.run(self.state), ["Client_001"])
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "passed")
        self.assertEqual(self.f.run(self.state), [])
        self.assertEqual(self.f.run(self.state), [])

    def test_a_named_chart_arriving_is_rechecked(self):
        self.save_needing_the_chart("Client_001")
        with self.assertLogs("worker.ledger_check", level="WARNING"):
            self.f.run(self.state)
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "refused")
        self.chart.write_text(CHART.format(name="Sales"), encoding="utf-8")
        self.assertEqual(self.f.run(self.state), ["Client_001"])
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "passed")

    def test_any_change_in_the_charts_folder_rechecks_every_client(self):
        """The choice, written down: the folder as a whole, not the chart each
        client names, so no books file is parsed to decide."""
        self.chart.write_text(CHART.format(name="Sales"), encoding="utf-8")
        self.f.save("Client_001")
        self.f.save("Client_002")
        self.f.run(self.state)
        (self.f.charts_dir / "OTHER_CHART.csv").write_text(CHART.format(name="Other"),
                                                           encoding="utf-8")
        self.assertEqual(sorted(self.f.run(self.state)), ["Client_001", "Client_002"])

    def test_no_charts_folder_is_a_steady_state(self):
        self.f.charts_dir.rmdir()
        self.f.save("Client_001")
        self.assertEqual(self.f.run(self.state), ["Client_001"])
        self.assertEqual(self.f.run(self.state), [])


if __name__ == "__main__":
    unittest.main()
