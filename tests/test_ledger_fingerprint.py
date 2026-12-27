"""The fingerprint tells a stale block from a real fault. 2026-12-27.

`PROMPT_claude_code_2026-12-27_the_fingerprint.md`, amendment 671.

IntelliBooks Desktop writes `displayedTotals.fingerprint` on every save: SHA-256,
lower case hex, over `JSON.stringify` of one row per line of every transaction,
`[transaction id, accountId or null, category or null, amount]`, in the file's
own order. `worker.ledger_check.fingerprint()` is the pipeline's half.

Where the figures differ, the fingerprint decides what the reason says:

- it matches: nothing has edited the lines, so IntelliBooks is reading them
  differently from the generator. Certain.
- it differs: the books were edited after the figures were written. Certain,
  and the ledger is right.
- it is absent: an older save, and the wording of 2026-12-26 stands.

**One test reads the live books files**, read-only, because a fixture written
here cannot prove that IntelliBooks and the pipeline agree: it would be this
file writing both sides.
"""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from worker import ledger_check
from test_ledger_check import Folders, books
from live_paths import LIVE_PRACTICE_ROOT

SAVED = "2026-11-20T14:00:00.000Z"

#: The live books folder. `config.INTELLIBOOKS_ROOT` / `LEDGER_BOOKS_FOLDER_NAME`,
#: composed here from the root the suite captured before it redirected config.
LIVE_BOOKS_DIR = LIVE_PRACTICE_ROOT / "IntelliBooks" / "Books"


def with_block(b, accounts, categories, fingerprint="current"):
    """`fingerprint`: "current" for the books' own, None to leave the key out,
    anything else written as it stands."""
    block = {"savedAt": b.get("savedAt"), "accounts": accounts, "categories": categories}
    if fingerprint == "current":
        block["fingerprint"] = ledger_check.fingerprint(b)
    elif fingerprint is not None:
        block["fingerprint"] = fingerprint
    b["displayedTotals"] = block
    return b


AGREE = ({"a1": "420.00"}, {"4000": "-420.00"})
DIFFER = ({"a1": "420.00"}, {"4000": "-400.00"})


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    def check(self, b):
        path = self.f.books_dir / f"{b['client_id']}-books.json"
        path.write_text(json.dumps(b), encoding="utf-8")
        return ledger_check.check_one(path, self.f.charts_dir, self.f.ledger_dir)


# ---------------------------------------------------------------------------
# 1. The serialisation, which is the whole contract.
# ---------------------------------------------------------------------------

class TheSerialisationTest(unittest.TestCase):

    def test_one_row_per_line_transactions_outer_lines_inner(self):
        b = {"transactions": [
            {"id": 1, "lines": [{"category": "4000", "amount": 420},
                                {"accountId": "a1", "amount": -420}]},
            {"id": "t2", "lines": [{"accountId": "a1", "category": "9995", "amount": 1.5}]}]}
        self.assertEqual(ledger_check.fingerprint_source(b),
                         '[[1,null,"4000",420],[1,"a1",null,-420],["t2","a1","9995",1.5]]')

    def test_the_hash_is_sha256_lower_case_hex_of_the_utf8_bytes(self):
        b = {"transactions": [{"id": 1, "lines": [{"category": "4000", "amount": 1}]}]}
        source = '[[1,null,"4000",1]]'
        self.assertEqual(ledger_check.fingerprint(b),
                         hashlib.sha256(source.encode("utf-8")).hexdigest())

    def test_no_transactions_is_the_empty_list(self):
        self.assertEqual(ledger_check.fingerprint_source({}), "[]")
        self.assertEqual(ledger_check.fingerprint_source({"transactions": []}), "[]")

    def test_numbers_print_as_javascript_prints_them(self):
        """JSON.parse gives JavaScript one number type, so 100.0 and 100 are one
        value and print `100`. json.load gives Python an int and a float, and a
        float prints `100.0`. These are the cases where the two languages part."""
        cases = [(100.0, "100"), (-0.0, "0"), (0.0, "0"), (420, "420"), (-12.5, "-12.5"),
                 (0.1, "0.1"), (548.53, "548.53"), (1e21, "1e+21"), (1e-7, "1e-7"),
                 (0.00001, "0.00001"), (1e16, "10000000000000000"),
                 (123456789012345680000.0, "123456789012345680000"),
                 (float("nan"), "null"), (float("inf"), "null"), (True, "true")]
        for value, expected in cases:
            with self.subTest(value=value):
                b = {"transactions": [{"id": 1, "lines": [{"amount": value}]}]}
                self.assertEqual(ledger_check.fingerprint_source(b),
                                 f"[[1,null,null,{expected}]]")

    def test_text_is_not_escaped_to_ascii(self):
        """ensure_ascii=False, as JSON.stringify: a pound sign is itself."""
        b = {"transactions": [{"id": "£1", "lines": [{"category": "é", "amount": 1}]}]}
        self.assertEqual(ledger_check.fingerprint_source(b), '[["£1",null,"é",1]]')

    def test_a_missing_amount_or_id_is_null_as_javascript_writes_undefined(self):
        b = {"transactions": [{"lines": [{"category": "4000"}]}]}
        self.assertEqual(ledger_check.fingerprint_source(b), '[[null,null,"4000",null]]')


class TheLiveBooksTest(unittest.TestCase):
    """Read-only. Every live books file that carries a fingerprint, recomputed
    from its own transactions. IntelliBooks wrote one side and this the other."""

    def test_every_live_fingerprint_recomputes_to_the_same_hex_string(self):
        if not LIVE_BOOKS_DIR.is_dir():
            self.skipTest(f"no live books folder at {LIVE_BOOKS_DIR}")
        carrying = {}
        for client_id, path in ledger_check.books_files(LIVE_BOOKS_DIR).items():
            b = json.loads(path.read_text(encoding="utf-8"))
            block = b.get("displayedTotals")
            if isinstance(block, dict) and isinstance(block.get("fingerprint"), str):
                carrying[client_id] = (block["fingerprint"], b)
        if not carrying:
            self.skipTest(f"no live books file in {LIVE_BOOKS_DIR} carries a fingerprint")
        print(f"\nlive books carrying a fingerprint: {sorted(carrying)}")
        for client_id, (theirs, b) in carrying.items():
            with self.subTest(client_id=client_id):
                self.assertEqual(ledger_check.fingerprint(b), theirs)


# ---------------------------------------------------------------------------
# 2. What the fingerprint decides.
# ---------------------------------------------------------------------------

class WhatItDecidesTest(Base):

    def test_figures_agree_and_the_fingerprint_matches(self):
        r = self.check(with_block(books("Client_001", SAVED), *AGREE))
        self.assertEqual((r["outcome"], r["reason"]), ("passed", None), r)
        self.assertEqual(r["displayed_fingerprint"], "matches")

    def test_figures_differ_and_the_fingerprint_matches_is_the_certain_fault(self):
        r = self.check(with_block(books("Client_001", SAVED), *DIFFER))
        self.assertEqual(r["outcome"], "differs", r)
        self.assertEqual(r["displayed_fingerprint"], "matches")
        reason = r["reason"]
        self.assertIn("Income:4000-Sales", reason)
        self.assertIn("Trial Balance and SA103F export are wrong", reason)
        for word in ("migration", "outside IntelliBooks", "usual cause", "Save books now"):
            self.assertNotIn(word, reason)

    def test_figures_differ_and_the_fingerprint_differs_is_an_edit_since_the_save(self):
        """IntelliBooks saved a sale of 400 and wrote its figures and the
        fingerprint of those lines. The file was then edited to 420."""
        b = books("Client_001", SAVED)
        b["transactions"][0]["lines"][0]["amount"] = 400
        b["transactions"][0]["lines"][1]["amount"] = -400
        b = with_block(b, {"a1": "400.00"}, {"4000": "-400.00"})
        b["transactions"][0]["lines"][0]["amount"] = 420
        b["transactions"][0]["lines"][1]["amount"] = -420
        r = self.check(b)
        self.assertEqual(r["outcome"], "differs", r)
        self.assertEqual(r["displayed_fingerprint"], "differs")
        reason = r["reason"]
        self.assertIn("edited", reason)
        self.assertIn("The ledger is right", reason)
        self.assertIn("Client_001", reason)
        self.assertIn("Save books now", reason)
        self.assertIn("Dashboard", reason)
        self.assertNotIn("SA103F export are wrong", reason)

    def test_figures_agree_and_the_fingerprint_differs_says_nothing(self):
        """A migration that changes no total: the block is stale and still right."""
        r = self.check(with_block(books("Client_001", SAVED), *AGREE, fingerprint="f" * 64))
        self.assertEqual((r["outcome"], r["reason"]), ("passed", None), r)
        self.assertEqual(r["displayed_totals"], "agreed")
        self.assertEqual(r["displayed_fingerprint"], "differs")

    def test_a_block_with_no_fingerprint_is_an_older_save_and_keeps_its_words(self):
        r = self.check(with_block(books("Client_001", SAVED), *DIFFER, fingerprint=None))
        self.assertEqual(r["outcome"], "differs", r)
        self.assertEqual(r["displayed_fingerprint"], "absent")
        reason = r["reason"]
        self.assertIn("outside IntelliBooks", reason)
        self.assertIn("Trial Balance and SA103F export are wrong", reason)
        self.assertIn("Save books now", reason)
        r = self.check(with_block(books("Client_001", SAVED), *AGREE, fingerprint=None))
        self.assertEqual((r["outcome"], r["reason"], r["displayed_fingerprint"]),
                         ("passed", None, "absent"), r)

    def test_no_block_at_all_reads_absent(self):
        r = self.check(books("Client_001", SAVED))
        self.assertEqual(r["displayed_fingerprint"], "absent")

    def test_nothing_compared_carries_null(self):
        r = self.check(with_block(books("Client_001", SAVED, broken=True), *AGREE))
        self.assertEqual(r["outcome"], "refused")
        self.assertIsNone(r["displayed_fingerprint"])

    def test_the_automatic_route_writes_the_answer_into_the_result_file(self):
        path = self.f.books_dir / "Client_001-books.json"
        path.write_text(json.dumps(with_block(books("Client_001", SAVED), *DIFFER)),
                        encoding="utf-8")
        with self.assertLogs("worker.ledger_check", level="WARNING"):
            self.f.run(ledger_check.State())
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["displayed_fingerprint"], "matches")


# ---------------------------------------------------------------------------
# 3. A block that will not read.
# ---------------------------------------------------------------------------

class AFingerprintThatWillNotReadTest(Base):

    def test_not_a_string_or_empty_is_refused_by_name(self):
        for bad in (12, "", "   ", ["a"], {"x": 1}, False):
            with self.subTest(fingerprint=bad):
                r = self.check(with_block(books("Client_001", SAVED), *AGREE, fingerprint=bad))
                self.assertEqual(r["outcome"], "refused", r)
                self.assertIn("displayedTotals", r["reason"])
                self.assertIn("fingerprint", r["reason"])

    def test_null_reads_as_absent_as_a_null_block_does(self):
        b = with_block(books("Client_001", SAVED), *AGREE, fingerprint=None)
        b["displayedTotals"]["fingerprint"] = None
        r = self.check(b)
        self.assertEqual((r["outcome"], r["displayed_fingerprint"]), ("passed", "absent"), r)


if __name__ == "__main__":
    unittest.main()
