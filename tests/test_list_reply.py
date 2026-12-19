r"""A reply that is a list fails cleanly, and says so. 2026-11-15.

Brief `PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md`,
part 3. **The small version only: no multi-receipt support.**

Paul dropped a photo of four receipts into Add Receipts and the model replied
with a JSON list. `parsed.get()` raised `'list' object has no attribute 'get'`,
which is what the operator would have read, had anything been published.

**What the operator now reads** on the receipt's row in IntelliBooks Desktop's
review list: `MULTIPLE_RECEIPTS_NOTE`. **It is not the note an unreadable image
gets**, which is `validate()`'s `missing supplier_name` and the rest, and the
two need different actions from him: one is sent again as one image per
receipt, the other is read by hand or sent again as a better picture.

**The note does not state a count.** Nobody has established that one entry in
the list is one receipt: the reply Paul's test produced was never stored, the
extraction row holds a 36-character exception message, so there is no list to
examine. The count is in the exception's message and the log, as a fact about
the reply, and not in the note, which would make it a claim about the paper.

**Only a list of two or more entries gets the note.** An empty list or a list
of one is not evidence of several receipts, and gets the generic note.

No live model call: the replies below are stored-shape JSON handed to the real
`extract()` through a fake client, as `tests/test_declined_receipt_no_retry.py`
does.
"""

import json
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import config

from resolution_fixtures import Routes, TempEnvironment, rows
from worker.database.repository import Repository
from worker.extraction.base import MULTIPLE_RECEIPTS_NOTE, ExtractionReplyError
from worker.publish import NOTES_KEY

FOUR = json.dumps([
    {"supplier_name": "Shell Co-op Harborne", "gross_amount": 41.58},
    {"supplier_name": "Shell Co-op Harborne", "gross_amount": 51.11},
    {"supplier_name": "PGG Harborne", "gross_amount": 50.50},
    {"supplier_name": "PGG Harborne", "gross_amount": 13.07},
], indent=4)


class _FakeVision:
    """The real extractor with its client replaced. Counts calls."""

    def __init__(self, reply):
        from worker.extraction.openai_vision import OpenAIVisionExtractor

        self.calls = 0
        self.inner = OpenAIVisionExtractor()

        def create(**kwargs):
            self.calls += 1
            return SimpleNamespace(choices=[SimpleNamespace(
                message=SimpleNamespace(content=reply))])

        self.inner._client = SimpleNamespace(chat=SimpleNamespace(
            completions=SimpleNamespace(create=create)))
        self.name = self.inner.name

    def extract(self, file_path, filename):
        return self.inner.extract(file_path, filename)


class TheExtractorTest(unittest.TestCase):

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".jpg")
        os.write(fd, b"not really a jpeg")
        os.close(fd)
        self.addCleanup(os.remove, self.path)

    def _raised(self, reply):
        with self.assertRaises(ExtractionReplyError) as caught:
            _FakeVision(reply).extract(self.path, "x.jpg")
        return caught.exception

    def test_a_list_of_four_names_more_than_one_receipt(self):
        exc = self._raised(FOUR)
        self.assertEqual(exc.note, MULTIPLE_RECEIPTS_NOTE)
        self.assertEqual(exc.raw_response, FOUR)

    def test_a_fenced_list_is_the_same(self):
        self.assertEqual(self._raised("```json\n" + FOUR + "\n```").note,
                         MULTIPLE_RECEIPTS_NOTE)

    def test_an_empty_list_is_not_called_several(self):
        """~~An empty list or a list of one~~ **The empty list only, from
        2026-12-19.** A list of one is now read as its object, amendment 662,
        and is held by `AListOfOneIsItsObjectTest` below. An empty list still
        raises, ~~with the generic note~~ and not with the several-receipts
        note. **From 2026-12-19 its note is `EMPTY_REPLY_NOTE`**, held by the
        next test; this assertion is unchanged and still passes."""
        self.assertNotEqual(self._raised("[]").note, MULTIPLE_RECEIPTS_NOTE)

    def test_an_empty_list_says_the_reader_returned_no_receipt(self):
        """Paul's "Yes, do that", 2026-12-19, brief
        `PROMPT_claude_code_2026-12-19_empty_reply_note.md` part 1. Before it,
        the note was the exception's text, `'list' object has no attribute
        'get'`. The stored reply is still exactly what the model sent."""
        for reply in ("[]", "```json\n[]\n```", "[ ]"):
            with self.subTest(reply=reply):
                raised = self._raised(reply)
                self.assertEqual(raised.note, "the reader returned no receipt for this image")
                self.assertEqual(raised.raw_response, reply)

    def test_any_other_unusable_list_keeps_the_exception_s_own_text(self):
        """Only the empty list is reworded. A friendly sentence over an unknown
        cause hides the cause, so these carry no note and the caller writes
        `extraction error: <message>`."""
        for reply in ('["Shell"]', "[42]", "[[]]", "[null]"):
            with self.subTest(reply=reply):
                self.assertIsNone(self._raised(reply).note)

    def test_a_list_of_one_thing_that_is_not_an_object_is_not_unwrapped(self):
        """Only an OBJECT in a list of one is a receipt's fields."""
        # `[[{}, {}]]` is the case that tells: unwrapped, it would become a list
        # of two and be called several receipts.
        for reply in ('["Shell"]', "[42]", "[[]]", "[null]", "[[{}, {}]]"):
            with self.subTest(reply=reply):
                self.assertNotEqual(self._raised(reply).note, MULTIPLE_RECEIPTS_NOTE)

    def test_the_note_states_no_count(self):
        """Kept, 2026-12-19. `MULTIPLE_RECEIPTS_NOTE` is now the fallback for
        a caller that does not split, and it still claims no count. **The
        count is claimed by `split_note()` instead**, item 92, below."""
        self.assertFalse(any(ch.isdigit() for ch in MULTIPLE_RECEIPTS_NOTE))

    def test_the_split_note_states_which_of_how_many(self):
        from worker.extraction.base import split_note
        self.assertTrue(split_note(2, 4).startswith("receipt 2 of 4 read off one image"))
        self.assertTrue(split_note(7, 8).startswith("receipt 7 of 8 "))


#: One receipt's full fields. Shell Co-op Harborne, 24 August, as amendment 589
#: records the document: net 54.42, VAT 10.88, gross 65.30.
ONE = {
    "supplier_name": "Shell Co-op Harborne", "invoice_date": "2026-08-24",
    "invoice_date_raw": "24/08/26", "net_amount": 54.42, "vat_amount": 10.88,
    "gross_amount": 65.30, "receipt_ref_number": "4471", "receipt_time": "09:14",
    "details": None,
    "line_items": [{"description": "Diesel", "amount": 54.42}],
    "currency": "GBP",
}
BARE = json.dumps(ONE, indent=4)
LIST_OF_ONE = json.dumps([ONE], indent=4)


class AListOfOneIsItsObjectTest(unittest.TestCase):
    """A JSON array holding exactly one object is read as that object.
    Amendment 662, Paul's "yes", 2026-12-19, brief
    `PROMPT_claude_code_2026-12-19_single_object_list.md`.

    **The comparison is with the same object returned on its own**, field by
    field, rather than with expected values, so the test says what the brief
    says: the receipt goes on exactly as it would have.
    """

    def setUp(self):
        from chart_fixtures import TempChartBundle

        fd, self.path = tempfile.mkstemp(suffix=".jpg")
        os.write(fd, b"not really a jpeg")
        os.close(fd)
        self.addCleanup(os.remove, self.path)
        # Post-processing reads the published VAT rate table.
        bundle = TempChartBundle()
        bundle.__enter__()
        self.addCleanup(bundle.__exit__, None, None, None)

    def _read(self, reply):
        return _FakeVision(reply).extract(self.path, "x.jpg")

    def test_every_field_is_what_the_bare_object_gives(self):
        for reply in (LIST_OF_ONE, "```json\n" + LIST_OF_ONE + "\n```"):
            with self.subTest(fenced=reply.startswith("```")):
                listed, bare = self._read(reply), self._read(BARE)
                for field in ("supplier_name", "invoice_date", "net_amount",
                              "vat_amount", "gross_amount", "details", "currency",
                              "engine", "receipt_ref_number", "receipt_time",
                              "line_items"):
                    with self.subTest(field=field):
                        self.assertEqual(getattr(listed, field), getattr(bare, field))
                self.assertEqual(listed.supplier_name, "Shell Co-op Harborne")
                self.assertEqual(listed.gross_amount, 65.30)

    def test_the_reply_stored_is_the_reply_the_model_sent(self):
        """The list, not the object taken out of it. `raw_response` is the
        evidence of what the model read."""
        self.assertEqual(self._read(LIST_OF_ONE).raw_response, LIST_OF_ONE)

    def test_a_stored_list_is_still_not_usable_to_the_retry_sweep(self):
        """So no existing receipt is re-read on the next version change.
        The brief requires this to stay true."""
        from worker.extraction.stored_reply import reply_is_usable
        self.assertFalse(reply_is_usable(LIST_OF_ONE))
        self.assertFalse(reply_is_usable(FOUR))
        self.assertTrue(reply_is_usable(BARE))

    def test_two_or_more_still_get_the_several_receipts_note(self):
        """The two-or-more path is untouched; item 92 changes it."""
        with self.assertRaises(ExtractionReplyError) as caught:
            self._read(json.dumps([ONE, ONE]))
        self.assertEqual(caught.exception.note, MULTIPLE_RECEIPTS_NOTE)


class TheOperatorCanTellTheTwoApartTest(unittest.TestCase):
    """Through a real `process_once()`, the inbox route Paul used."""

    def _item_notes(self, reply):
        from chart_fixtures import TempChartBundle

        # The bundle because an unreadable reply goes on through post-processing,
        # which reads the published VAT rate table.
        with TempEnvironment(), TempChartBundle():
            extractor = _FakeVision(reply)
            with patch("worker.extraction.retry_helper.time.sleep", lambda s: None):
                Routes(extractor).inbox_file("photo of four.jpg", "desktop")
            repo = Repository()
            try:
                receipt, = rows(repo, "SELECT * FROM receipts")
                extraction, = rows(repo, "SELECT * FROM extractions WHERE receipt_id = ?",
                                   (receipt["receipt_id"],))
            finally:
                repo.close()
            item = json.loads((config.INTELLIBOOKS_PUBLISH_DIR /
                               f"{receipt['receipt_id']}.json").read_text(encoding="utf-8"))
            return extractor.calls, receipt, extraction, item

    def test_a_photo_of_four_is_one_call_and_four_records_for_review(self):
        """~~`..._is_one_call_failed_and_says_so`: one receipt, `failed`,
        `MULTIPLE_RECEIPTS_NOTE`.~~ **Item 92, amendment 662, 2026-12-19: four
        records, each for Review with "receipt k of 4".** Read in full in
        `tests/test_several_receipts_one_image.py`; this is the same photo of
        four this file has always used, so the change shows here too."""
        from chart_fixtures import TempChartBundle
        from worker.extraction.base import split_note

        with TempEnvironment(), TempChartBundle():
            extractor = _FakeVision(FOUR)
            with patch("worker.extraction.retry_helper.time.sleep", lambda s: None):
                Routes(extractor).inbox_file("photo of four.jpg", "desktop")
            repo = Repository()
            try:
                receipts = rows(repo, "SELECT * FROM receipts")
                extractions = rows(repo, "SELECT * FROM extractions")
            finally:
                repo.close()
            published = [json.loads(p.read_text(encoding="utf-8"))
                         for p in config.INTELLIBOOKS_PUBLISH_DIR.glob("*.json")]
        self.assertEqual(extractor.calls, 1, "a list reply was sent again")
        self.assertEqual(len(receipts), 4)
        self.assertEqual({r["status"] for r in receipts}, {"needs_review"})
        self.assertEqual({e["raw_response"] for e in extractions}, {FOUR})
        self.assertEqual(sorted(n for item in published for n in item[NOTES_KEY]
                                if "off one image" in n),
                         sorted(split_note(k, 4) for k in range(1, 5)))
        self.assertFalse(any(MULTIPLE_RECEIPTS_NOTE in item[NOTES_KEY] for item in published))

    def test_a_list_of_one_goes_on_as_the_bare_object_does(self):
        """Amendment 662. The same status and the same notes as the object
        on its own, through the inbox route, and never the untrue
        `missing supplier_name`."""
        listed_calls, listed, _, listed_item = self._item_notes(LIST_OF_ONE)
        _, bare, _, bare_item = self._item_notes(BARE)
        self.assertEqual(listed_calls, 1)
        self.assertEqual(listed["status"], bare["status"])
        self.assertEqual(listed_item["validation_status"], bare_item["validation_status"])
        self.assertEqual(listed_item[NOTES_KEY], bare_item[NOTES_KEY])
        self.assertNotIn("missing supplier_name", listed_item[NOTES_KEY])
        self.assertNotEqual(listed["status"], "failed")

    def test_an_empty_list_fails_with_a_note_paul_can_act_on(self):
        """Through the inbox route: `failed`, sent once, the reply stored as
        sent, and the note in plain words rather than the exception's."""
        calls, receipt, extraction, item = self._item_notes("[]")
        self.assertEqual(calls, 1, "an empty list was sent again")
        self.assertEqual(receipt["status"], "failed")
        self.assertEqual(extraction["raw_response"], "[]")
        self.assertIn("the reader returned no receipt for this image", item[NOTES_KEY])
        self.assertFalse(any("has no attribute" in n for n in item[NOTES_KEY]))
        self.assertNotIn(MULTIPLE_RECEIPTS_NOTE, item[NOTES_KEY])

    def test_an_unreadable_image_gets_a_different_note(self):
        _, receipt, _, item = self._item_notes("I can't read this image.")
        self.assertEqual(receipt["status"], "failed")
        self.assertNotIn(MULTIPLE_RECEIPTS_NOTE, item[NOTES_KEY])
        self.assertIn("missing supplier_name", item[NOTES_KEY])


if __name__ == "__main__":
    unittest.main()
