"""A hand edit reaches the Dashboard at the next poll. 2026-12-27.

`PROMPT_claude_code_2026-12-27_the_recheck.md`, Paul's decision of the same day,
from section 6 of `2026-12-27_REPORT_claude_code_the_fingerprint.md`.

`worker.ledger_check.run()` used to recheck a client only when the `savedAt`
inside its books file moved. A hand edit leaves `savedAt` alone, so it reached
the Dashboard only when the pipeline next restarted. **It now keys every client
on the file itself**: its modification time and the SHA-256 of its bytes. Either
moving is a recheck.

Every test drives temp folders from `test_ledger_check.Folders`. None reaches
the live books or `C:\\IntelliBooks\\ledger\\`.
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from worker import ledger_check
from test_ledger_check import Folders, books

SAVED = "2026-11-20T14:00:00.000Z"
SECOND = 1_000_000_000  # nanoseconds


def write(path, b):
    path.write_text(json.dumps(b), encoding="utf-8")
    return path


def edited(client_id, amount):
    """The same books with the sale changed and `savedAt` left alone, as a hand
    migration leaves it."""
    b = books(client_id, SAVED)
    b["transactions"][0]["lines"][0]["amount"] = amount
    b["transactions"][0]["lines"][1]["amount"] = -amount
    return b


def set_mtime(path, ns):
    os.utime(path, ns=(ns, ns))


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))
        self.state = ledger_check.State()

    def tearDown(self):
        self._tmp.cleanup()

    def path(self, client_id):
        return self.f.books_dir / f"{client_id}-books.json"


class TheRecheckTest(Base):

    def test_a_file_nothing_has_touched_is_skipped(self):
        self.f.save("Client_001")
        self.f.save("Client_002")
        self.assertEqual(sorted(self.f.run(self.state)), ["Client_001", "Client_002"])
        self.assertEqual(self.f.run(self.state), [])
        self.assertEqual(self.f.run(self.state), [])

    def test_content_changed_and_saved_at_not_is_rechecked(self):
        """The hand edit. `savedAt` is the same string before and after."""
        p = self.f.save("Client_001")
        self.f.save("Client_002")
        self.f.run(self.state)
        before = p.stat().st_mtime_ns
        write(p, edited("Client_001", 500))
        set_mtime(p, before + SECOND)
        self.assertEqual(self.f.run(self.state), ["Client_001"])
        self.assertEqual(self.f.run(self.state), [], "checked again with nothing changed")

    def test_the_edit_reaches_the_result_file_at_that_poll(self):
        p = self.f.save("Client_001")
        self.f.run(self.state)
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "passed")
        b = edited("Client_001", 500)
        b["transactions"][0]["lines"][1]["amount"] = -499  # does not balance: refused
        write(p, b)
        set_mtime(p, p.stat().st_mtime_ns + SECOND)
        with self.assertLogs("worker.ledger_check", level="WARNING"):
            self.f.run(self.state)
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "refused")

    def test_a_new_time_on_the_same_bytes_is_rechecked(self):
        """What a OneDrive touch looks like. Paul's decision is the modification
        time, so a touch costs one check of that client."""
        p = self.f.save("Client_001")
        self.f.run(self.state)
        set_mtime(p, p.stat().st_mtime_ns + SECOND)
        self.assertEqual(self.f.run(self.state), ["Client_001"])

    def test_other_bytes_under_the_same_time_are_rechecked(self):
        """A restore from a backup by a tool that keeps the old time, or any
        writer that sets it back. The time alone would miss it."""
        p = self.f.save("Client_001")
        self.f.run(self.state)
        before = p.stat().st_mtime_ns
        write(p, edited("Client_001", 500))
        set_mtime(p, before)
        self.assertEqual(p.stat().st_mtime_ns, before)
        self.assertEqual(self.f.run(self.state), ["Client_001"])

    def test_the_first_run_takes_every_client(self):
        self.f.save("Client_001")
        self.f.save("Client_002", saved_at=None)
        write(self.path("Client_003"), {"not": "books"})
        self.assertEqual(sorted(self.f.run(self.state)),
                         ["Client_001", "Client_002", "Client_003"])

    def test_a_file_that_has_gone_drops_out_of_the_results(self):
        self.f.save("Client_001")
        gone = self.f.save("Client_002")
        self.f.run(self.state)
        gone.unlink()
        self.assertEqual(self.f.run(self.state), [])
        self.assertEqual(sorted(self.f.results()["clients"]), ["Client_001"])

    def test_an_unreadable_file_is_reported_once_and_again_only_when_it_changes(self):
        p = self.path("Client_001")
        p.write_text("{ not json", encoding="utf-8")
        with self.assertLogs("worker.ledger_check", level="WARNING") as logs:
            self.f.run(self.state)
        self.assertEqual(len(logs.records), 1)
        self.assertEqual(self.f.run(self.state), [])
        p.write_text("{ still not json", encoding="utf-8")
        set_mtime(p, p.stat().st_mtime_ns + SECOND)
        with self.assertLogs("worker.ledger_check", level="WARNING"):
            self.assertEqual(self.f.run(self.state), ["Client_001"])

    def test_a_file_gone_between_listing_and_reading_does_not_stop_the_run(self):
        """`books_files()` lists, then each file is read. A file removed in
        between is left for the next poll, which no longer lists it."""
        self.f.save("Client_001")
        listed = dict(ledger_check.books_files(self.f.books_dir))
        listed["Client_009"] = self.path("Client_009")  # never written
        with patch.object(ledger_check, "books_files", return_value=listed):
            checked = self.f.run(self.state)
        self.assertEqual(checked, ["Client_001"])
        self.assertNotIn("Client_009", self.f.results()["clients"])


class TheResultFileTest(Base):
    """A deleted result file is written again at the next poll. 2026-12-27,
    `PROMPT_claude_code_2026-12-27_the_three_loose_ends.md` part 2.

    `run()` wrote the file only when it checked someone, something had gone, or
    it was the first run, so a file deleted with nothing changed stayed gone until
    a restart, and the Dashboard said the pipeline had not written it yet.
    """

    def test_a_deleted_result_file_is_written_again_at_the_next_poll(self):
        self.f.save("Client_001")
        self.f.save("Client_002")
        self.f.run(self.state)
        before = self.f.results()
        self.f.result_path.unlink()
        self.assertEqual(self.f.run(self.state), [], "a missing result file rechecked a client")
        self.assertTrue(self.f.result_path.exists(), "the result file was not written again")
        self.assertEqual(self.f.results(), before)

    def test_a_result_file_that_is_there_is_not_rewritten_when_nothing_changed(self):
        self.f.save("Client_001")
        self.f.run(self.state)
        with patch.object(ledger_check, "_write_results") as written:
            self.assertEqual(self.f.run(self.state), [])
        written.assert_not_called()


if __name__ == "__main__":
    unittest.main()
