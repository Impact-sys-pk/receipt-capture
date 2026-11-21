"""The gross case goes to Review, and its note reaches the books.

Brief `PROMPT_claude_code_2026-11-20_the_gross_case_goes_to_review.md`, Paul's
decision of 2026-11-20 at 21:08 GMT, option (b) of flag 1 of
`archive\\2026-11-20_REPORT_claude_code_the_config_comment_and_the_note.md`.

`establish_gross_from_vat()` in `worker\\extraction\\postprocess.py` changes
nothing where a figure and a VAT figure do not verify as a gross and its VAT, and
writes `gross_not_established(...)` into `details`. Until this change `validate()`
saw only the missing gross, set `failed`, and the note stayed in `details`, which
nothing the operator sees reads. `validation_notes` is what `extra_for()` in
`worker\\publish.py` carries to the books as `NOTES_KEY`.

**What stays as it is**, and the last class holds it: every other missing gross is
still `failed`, and so is a gross case that would have been `failed` with a gross,
which is no supplier and no usable date. The gross case is treated as a receipt
with a figure for that decision, because it has one, and nothing else moves.

Each test drives `establish_gross_from_vat()` to produce the `details` it would
produce in the pipeline, rather than writing the note out by hand, so a change to
the note's wording cannot leave these tests passing against a string the
pipeline no longer writes.
"""

import unittest

import config
from worker import publish
from worker.extraction.base import ExtractionResult
from worker.extraction.postprocess import establish_gross_from_vat
from worker.validation.rules import validate

# The rates impliable_rates() gives for the treatment list published on
# 2026-11-20. Written out, as tests/test_postprocess.py does, so the case does not
# depend on the bundle on this machine.
RECOGNISED_RATES = (0.05, 0.2)


def result_for(net, vat, *, supplier="Shell", invoice_date="2026-11-01",
               rates=RECOGNISED_RATES, model_details=None):
    """An ExtractionResult carrying exactly what the extractor would hand on."""
    net, vat, gross, details = establish_gross_from_vat(
        net, vat, None, model_details, rates, config.VAT_RATE_ROUNDING_ALLOWANCE)
    return ExtractionResult(
        supplier_name=supplier, invoice_date=invoice_date,
        net_amount=net, vat_amount=vat, gross_amount=gross,
        currency="GBP", raw_response="{}", engine="test", details=details)


def gross_notes(notes):
    return [n for n in notes if n.startswith("gross_not_established(")]


class TheGrossCaseReachesReviewTest(unittest.TestCase):
    """100.00 and 20.00 implies 25%, which is no recognised rate."""

    def setUp(self):
        self.result = result_for(100.0, 20.0)
        self.assertIsNone(self.result.gross_amount, "precondition: the gross was not established")

    def test_it_is_needs_review(self):
        self.assertEqual(validate(self.result).status, "needs_review")

    def test_the_note_is_in_validation_notes(self):
        self.assertEqual(len(gross_notes(validate(self.result).notes)), 1,
                         validate(self.result).notes)

    def test_the_implied_percentage_is_in_the_note(self):
        self.assertEqual(gross_notes(validate(self.result).notes),
                         ["gross_not_established(implied_rate=25.0%)"])

    def test_the_note_reaches_the_published_item(self):
        item = publish.extra_for(validate(self.result).notes)
        self.assertIn("gross_not_established(implied_rate=25.0%)", item[publish.NOTES_KEY])

    def test_the_missing_gross_note_is_still_there(self):
        self.assertIn("missing gross_amount", validate(self.result).notes)

    def test_an_empty_rate_set_is_the_outage_and_also_goes_to_review(self):
        """What an unreadable treatment list costs, per worker/vat_rates.py: every
        such receipt fails verification. That must reach a person."""
        result = result_for(120.0, 20.0, rates=())
        validation = validate(result)
        self.assertEqual(validation.status, "needs_review")
        self.assertEqual(gross_notes(validation.notes),
                         ["gross_not_established(implied_rate=20.0%)"])

    def test_vat_not_less_than_the_figure_goes_to_review_with_both_figures(self):
        validation = validate(result_for(5.0, 5.0))
        self.assertEqual(validation.status, "needs_review")
        self.assertEqual(
            gross_notes(validation.notes),
            ["gross_not_established(vat_not_less_than_amount, amount=5.00, vat=5.00)"])

    def test_the_note_is_found_after_model_prose_and_before_a_date_note(self):
        details_prose = "Thank you for choosing Shell; PUMP 2"
        result = result_for(100.0, 20.0, model_details=details_prose)
        result.details += "; ambiguous_invoice_date_unparsed_raw(raw=01 Nov 2026, model_iso=2026-11-01)"
        self.assertEqual(gross_notes(validate(result).notes),
                         ["gross_not_established(implied_rate=25.0%)"])

    def test_no_supplier_with_a_valid_date_is_needs_review(self):
        """With a gross this is the existing needs_review branch, and it is here."""
        self.assertEqual(validate(result_for(100.0, 20.0, supplier=None)).status, "needs_review")


class EveryOtherMissingGrossIsUnchangedTest(unittest.TestCase):

    def test_nothing_read_at_all_is_failed(self):
        result = ExtractionResult(None, None, None, None, None, "GBP", "{}", "test")
        self.assertEqual(validate(result).status, "failed")

    def test_a_missing_gross_with_no_note_is_failed(self):
        result = ExtractionResult("Shell", "2026-11-01", 100.0, None, None, "GBP", "{}", "test")
        validation = validate(result)
        self.assertEqual(validation.status, "failed")
        self.assertEqual(gross_notes(validation.notes), [])

    def test_a_missing_gross_with_unrelated_details_is_failed(self):
        result = ExtractionResult("Shell", "2026-11-01", 100.0, 20.0, None, "GBP", "{}", "test",
                                  details="Thank you for choosing Shell")
        self.assertEqual(validate(result).status, "failed")

    def test_the_word_in_details_is_not_enough_without_the_note_shape(self):
        result = ExtractionResult("Shell", "2026-11-01", 100.0, 20.0, None, "GBP", "{}", "test",
                                  details="gross_not_established")
        self.assertEqual(validate(result).status, "failed")

    def test_no_supplier_and_no_date_is_still_failed(self):
        """The route to failed that has a gross: nothing is left to review against."""
        result = result_for(100.0, 20.0, supplier=None, invoice_date=None)
        self.assertEqual(validate(result).status, "failed")

    def test_a_note_beside_an_established_gross_is_ignored(self):
        """The gross is set, so the gross case cannot apply whatever details says."""
        result = ExtractionResult("Shell", "2026-11-01", 100.0, 20.0, 120.0, "GBP", "{}", "test",
                                  details="gross_not_established(implied_rate=25.0%)")
        validation = validate(result)
        self.assertEqual(validation.status, "ok")
        self.assertEqual(gross_notes(validation.notes), [])

    def test_treated_amount_as_gross_is_unchanged(self):
        """The verified case rewrites the figure and stays ok. Not this decision."""
        result = result_for(120.0, 20.0)
        self.assertEqual(result.gross_amount, 120.0)
        validation = validate(result)
        self.assertEqual(validation.status, "ok")
        self.assertEqual(validation.notes, [])


class ResolutionPathCannotCarryTheNoteTest(unittest.TestCase):
    """`decided_by_operator` must not be able to force the gross case through.

    The note is read out of `details`, so a resolution that validates an
    ExtractionResult with no `details` can never produce it. This holds that,
    from the syntax tree of `worker\\resolution\\service.py` rather than from
    its text, and holds the count of constructions so a third is looked at.
    `tests/test_resolution_backfeed.py`'s
    `test_validate_can_append_exactly_eight_notes` names this as its reason.
    """

    def test_no_extraction_result_on_the_resolution_path_carries_details(self):
        import ast
        from pathlib import Path

        source = (Path(__file__).resolve().parents[1] / "worker" / "resolution"
                  / "service.py").read_text(encoding="utf-8")
        calls = [node for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.Call)
                 and ast.unparse(node.func) == "ExtractionResult"]
        self.assertEqual(len(calls), 2, [c.lineno for c in calls])
        for call in calls:
            with self.subTest(line=call.lineno):
                self.assertNotIn("details", [k.arg for k in call.keywords])
                # Positionally, details is the ninth field.
                self.assertLessEqual(len(call.args), 8)


if __name__ == "__main__":
    unittest.main()
