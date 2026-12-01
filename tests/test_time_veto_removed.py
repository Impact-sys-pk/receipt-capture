"""Item 87, Paul's decision of 2026-12-01: the receipt time no longer vetoes.

**What was wrong.** `find_by_transaction_loose()` matched `3068602d` on supplier,
invoice date and gross against `dc16f1ef`, within Client_007, and both
`is_published()` and `is_discarded()` passed. `_signals_differ()` then cleared
the match because the two readings' receipt times, 02:11 and 18:31, were more
than five minutes apart. **They were one receipt**, with one reference number,
`GB202600269248`. An overnight charging receipt prints a session start, a
session end and a third time, and the model took the end once and the third
time once. `2026-12-01_REPORT_claude_code_missed_possible_duplicate.md`.

**The third time a "distinguishing signal" has let a duplicate through**, after
the RingGo reference by case on 2026-09-10 and the Shell reference by field on
2026-11-14, item 35. **The decision is item 35's, applied to the last field
left**: nothing vetoes, both times go into the validation note.

**These tests use different bytes on purpose**, so item 34's file-hash block
cannot answer and the semantic check is the defence under test.
"""

import ast
import sys
import types
import unittest
from pathlib import Path

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

from resolution_fixtures import (  # noqa: E402
    RecordingExtractor,
    Routes,
    TempEnvironment,
    extraction_result,
    with_email_client,
)
from worker.database.repository import Repository  # noqa: E402

REF = "GB202600269248"


def shell_recharge(time, ref=REF):
    """The 2026-10-20 charging receipt, as the two live extractions read it."""
    return extraction_result(
        supplier_name="Shell U.K. Oil Products Limited",
        invoice_date="2026-10-20",
        net_amount=10.21,
        vat_amount=2.04,
        gross_amount=12.25,
        receipt_ref_number=ref,
        receipt_time=time,
    )


class TimeNoLongerVetoesTest(unittest.TestCase):

    def _two(self, first, second):
        """Drive one receipt twice as two different files. Returns
        (receipts in arrival order, the second receipt's newest extraction)."""
        with_email_client(self)
        Routes(RecordingExtractor(first)).email_attachment(
            message_id="the-jpeg", data=b"the JPEG added in Desktop")
        Routes(RecordingExtractor(second)).email_attachment(
            message_id="the-whatsapp", data=b"the WhatsApp image, different bytes")
        repo = Repository()
        try:
            receipts = [dict(r) for r in repo._conn.execute(
                "SELECT * FROM receipts ORDER BY created_at, rowid").fetchall()]
            extraction = repo.get_extraction_for_receipt(receipts[-1]["receipt_id"])
        finally:
            repo.close()
        return receipts, extraction

    def test_the_2026_12_01_receipt_is_flagged(self):
        """The red case, with the values off Paul's machine: 02:11 then 18:31."""
        with TempEnvironment():
            (first, second), _ = self._two(shell_recharge("02:11"),
                                           shell_recharge("18:31"))
            self.assertEqual(first["status"], "ok")
            self.assertEqual(
                second["status"], "possible_duplicate",
                "two receipt times 980 minutes apart still clear the match, "
                "which is how 3068602d reached the books beside dc16f1ef")
            self.assertEqual(second["duplicate_of"], first["receipt_id"])

    def test_the_note_names_both_times(self):
        with TempEnvironment():
            (first, _), extraction = self._two(shell_recharge("02:11"),
                                               shell_recharge("18:31"))
            self.assertEqual(
                extraction["validation_notes"],
                f"matches {first['receipt_id'][:8]}... (supplier, date, amount), "
                f"receipt times differ: 18:31 on this reading, 02:11 on "
                f"{first['receipt_id'][:8]}...")

    def test_times_that_agree_add_nothing_to_the_note(self):
        with TempEnvironment():
            (first, second), extraction = self._two(shell_recharge("18:31"),
                                                    shell_recharge("18:31"))
            self.assertEqual(second["status"], "possible_duplicate")
            self.assertEqual(extraction["validation_notes"],
                             f"matches {first['receipt_id'][:8]}... "
                             "(supplier, date, amount)")

    def test_the_same_time_written_differently_is_not_called_a_difference(self):
        """`2:11` and ` 02:11 ` are one time. Compared as hours and minutes."""
        with TempEnvironment():
            (_, second), extraction = self._two(shell_recharge(" 02:11 "),
                                                shell_recharge("2:11"))
            self.assertEqual(second["status"], "possible_duplicate")
            self.assertNotIn("receipt times differ", extraction["validation_notes"])

    def test_a_missing_time_adds_nothing_to_the_note(self):
        for first_time, second_time in (("02:11", None), (None, "18:31"),
                                        ("02:11", ""), (None, None)):
            with self.subTest(first=first_time, second=second_time), TempEnvironment():
                (_, second), extraction = self._two(shell_recharge(first_time),
                                                    shell_recharge(second_time))
                self.assertEqual(second["status"], "possible_duplicate")
                self.assertNotIn("receipt times differ",
                                 extraction["validation_notes"])

    def test_times_within_five_minutes_are_still_named(self):
        """The five minutes existed to decide a veto. With no veto there is
        nothing for a tolerance to decide, so any difference is named for the
        person comparing them against the paper."""
        with TempEnvironment():
            (_, second), extraction = self._two(shell_recharge("06:23"),
                                                shell_recharge("06:27"))
            self.assertEqual(second["status"], "possible_duplicate")
            self.assertIn("receipt times differ: 06:27 on this reading, 06:23 on",
                          extraction["validation_notes"])

    def test_an_unparseable_time_is_compared_as_written(self):
        with TempEnvironment():
            (_, second), extraction = self._two(shell_recharge("02:11"),
                                                shell_recharge("2am"))
            self.assertEqual(second["status"], "possible_duplicate")
            self.assertIn("receipt times differ: 2am on this reading, 02:11 on",
                          extraction["validation_notes"])

    def test_times_and_reference_numbers_both_named(self):
        """Both lines, reference numbers first, as item 35 wrote them."""
        with TempEnvironment():
            (first, _), extraction = self._two(shell_recharge("02:11", "000013"),
                                               shell_recharge("18:31"))
            short = first["receipt_id"][:8]
            self.assertEqual(
                extraction["validation_notes"],
                f"matches {short}... (supplier, date, amount), "
                f"reference numbers differ: {REF} on this reading, 000013 on {short}..., "
                f"receipt times differ: 18:31 on this reading, 02:11 on {short}...")

    def test_no_veto_function_remains(self):
        """`_signals_differ()` is gone and nothing in the duplicate decision
        reads `receipt_time` except to describe it. Read off the syntax tree,
        so this docstring and the struck wording in the module do not count."""
        path = Path(__file__).resolve().parent.parent / "worker" / "extraction_pipeline.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {n.name for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        self.assertNotIn("_signals_differ", names)
        calls = [n.func.id for n in ast.walk(tree)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        self.assertNotIn("_signals_differ", calls)


if __name__ == "__main__":
    unittest.main()
