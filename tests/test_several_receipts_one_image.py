r"""Several receipts on one image become several records. Item 92.

Brief `PROMPT_claude_code_2026-12-19_item_92_several_receipts_one_image.md`,
Paul's four decisions of amendment 662 of `2026-07-25_CONSOLE_DESIGN.md`.

Paul, 2026-12-19: "I want 4 records from a 4 receipt photograph, 3 records from
a 3 receipt photograph, 2 records from a 2 receipt photograph, 8 records from an
8 receipt photograph, if such a thing existed."

What is held here, by number in the brief:

1. N objects make N records, for N of 2, 3, 4 and 8.
2. One archive file, never N.
3. N `receipts` rows, own ids, one `file_path`, one `file_hash`.
4. Each record read and validated on its own; an unreadable object is its own
   failed record and does not take the others down.
5. Every record reaches Review with "receipt k of N read off one image".
6. No new columns. Held by `tests/test_schema_drift.py` already, so not here.
7. Each record publishes its own item, all with the one archive address.
8. Per-image work once: the email moved once, the inbox pair moved once, the
   attachment marked processed once. Over every arrival route, and a guard
   over the set of routes.
9. The automatic sweep never splits an existing receipt.

**The real `OpenAIVisionExtractor` with its client replaced**, so the list is
parsed by the code that parses it live. No live call to OpenAI.
"""

import ast
import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import config
import source_guards

from chart_fixtures import TempChartBundle
from resolution_fixtures import Routes, TempEnvironment, rows, with_email_client
from worker.database.repository import Repository
from worker.extraction.base import (MULTIPLE_RECEIPTS_NOTE, ExtractionReplyError,
                                    ExtractionResult, SeveralReceipts, split_note)
from worker.publish import ARCHIVE_PATH_KEY, NOTES_KEY

CLIENT = "CLIENT001"


def receipt(k):
    """One complete, valid receipt's fields, different for every k."""
    return {
        "supplier_name": f"Shop {k}", "invoice_date": f"2026-08-{k:02d}",
        "invoice_date_raw": f"{k:02d}/08/26",
        "net_amount": round(10.0 * k, 2), "vat_amount": round(2.0 * k, 2),
        "gross_amount": round(12.0 * k, 2),
        "receipt_ref_number": None, "receipt_time": None, "details": None,
        "line_items": None, "currency": "GBP",
    }


def reply_of(objects):
    return json.dumps(objects, indent=2)


class Vision:
    """The real extractor, its client answering with `reply`. Counts calls."""

    name = "openai_vision"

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

    def extract(self, file_path, filename):
        return self.inner.extract(file_path, filename)


def all_receipts(repo):
    return rows(repo, "SELECT * FROM receipts ORDER BY created_at, rowid")


def items():
    folder = Path(config.INTELLIBOOKS_PUBLISH_DIR)
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in folder.glob("*.json")} if folder.exists() else {}


def archive_files():
    return [p for p in Path(config.FILES_DIR).rglob("*") if p.is_file()]


# ---------------------------------------------------------------------------
# The reader
# ---------------------------------------------------------------------------

class TheReaderTest(unittest.TestCase):
    """`extract()` raises `SeveralReceipts`, one reading per object."""

    def setUp(self):
        bundle = TempChartBundle()
        bundle.__enter__()
        self.addCleanup(bundle.__exit__, None, None, None)
        import tempfile, os
        fd, self.path = tempfile.mkstemp(suffix=".jpg")
        os.write(fd, b"photo")
        os.close(fd)
        self.addCleanup(os.remove, self.path)

    def raised(self, reply):
        with self.assertRaises(SeveralReceipts) as caught:
            Vision(reply).extract(self.path, "x.jpg")
        return caught.exception

    def test_one_reading_per_object_for_any_n(self):
        for n in (2, 3, 4, 8):
            with self.subTest(n=n):
                reply = reply_of([receipt(k) for k in range(1, n + 1)])
                several = self.raised(reply)
                self.assertEqual(len(several.readings), n)
                self.assertEqual([r.supplier_name for r in several.readings],
                                 [f"Shop {k}" for k in range(1, n + 1)])
                self.assertEqual([r.gross_amount for r in several.readings],
                                 [12.0 * k for k in range(1, n + 1)])
                # Every reading stores the whole reply, the list.
                self.assertEqual({r.raw_response for r in several.readings}, {reply})

    def test_it_is_still_a_reply_error_with_the_several_receipts_note(self):
        """So a caller that does not split, the sweep, meets what it did."""
        several = self.raised(reply_of([receipt(1), receipt(2)]))
        self.assertIsInstance(several, ExtractionReplyError)
        self.assertEqual(several.note, MULTIPLE_RECEIPTS_NOTE)

    def test_an_unreadable_object_is_kept_as_its_failure_and_the_rest_are_read(self):
        reply = reply_of([receipt(1), "not a receipt", receipt(3)])
        several = self.raised(reply)
        first, second, third = several.readings
        self.assertIsInstance(first, ExtractionResult)
        self.assertIsInstance(second, ExtractionReplyError)
        self.assertEqual(second.raw_response, reply)
        self.assertIsInstance(third, ExtractionResult)
        self.assertEqual(third.supplier_name, "Shop 3")

    def test_each_object_is_post_processed_on_its_own(self):
        """A VAT-inclusive pair read as net on one object is put right on that
        object and not on its neighbour, which is `_result_from()` being run
        per object rather than once."""
        odd = dict(receipt(2), net_amount=24.0, vat_amount=4.0, gross_amount=None)
        several = self.raised(reply_of([receipt(1), odd]))
        self.assertEqual(several.readings[0].gross_amount, 12.0)
        self.assertEqual(several.readings[1].gross_amount, 24.0)

    def test_the_retry_helper_logs_a_split_as_information_not_an_error(self):
        """A photo of four is not a fault, so `run.log` must not say ERROR for
        it, and it is still raised once and not retried."""
        from worker.extraction.retry_helper import extract_with_transient_retry

        vision = Vision(reply_of([receipt(1), receipt(2)]))
        with self.assertLogs("worker.extraction.retry_helper", level="INFO") as logs:
            with self.assertRaises(SeveralReceipts):
                extract_with_transient_retry(vision, self.path, "x.jpg")
        self.assertEqual(vision.calls, 1)
        self.assertEqual([r.levelname for r in logs.records], ["INFO"])
        self.assertIn("2 receipts off one image", logs.records[0].getMessage())


# ---------------------------------------------------------------------------
# The arrival routes
# ---------------------------------------------------------------------------

class SplitTestCase(unittest.TestCase):

    def setUp(self):
        self.env = TempEnvironment()
        self.env.__enter__()
        self.addCleanup(self.env.__exit__, None, None, None)
        bundle = TempChartBundle()
        bundle.__enter__()
        self.addCleanup(bundle.__exit__, None, None, None)
        with_email_client(self, CLIENT)
        self.repo = Repository()
        self.addCleanup(self.repo.close)

    def arrive(self, route, reply, name="photo.jpg", data=b"one photograph"):
        self.vision = Vision(reply)
        self.routes = Routes(self.vision)
        if route == "inbox":
            self.routes.inbox_file(name, "phone", data=data, client_id=CLIENT)
        elif route == "attachment":
            self.routes.email_attachment(names=(name,), data=data)
        else:
            self.routes.embedded_image(names=(name,), data=data)
        return all_receipts(self.repo)

    def check_split(self, records, n):
        self.assertEqual(len(records), n, "not one record per receipt")
        self.assertEqual(len({r["receipt_id"] for r in records}), n)
        self.assertEqual(len({r["file_path"] for r in records}), 1, "records point at different files")
        self.assertEqual(len({r["file_hash"] for r in records}), 1)
        self.assertEqual(len(archive_files()), 1, "the archive holds the image more than once")
        self.assertEqual(self.vision.calls, 1, "the image was read more than once")


ROUTES = ("inbox", "attachment", "embedded")


class EveryRouteSplitsTest(SplitTestCase):
    """Requirements 1, 2, 3, 5 and 7, on each arrival route."""

    def check_route(self, route, n=4):
        records = self.arrive(route, reply_of([receipt(k) for k in range(1, n + 1)]))
        self.check_split(records, n)
        published = items()
        self.assertEqual(sorted(published), sorted(r["receipt_id"] for r in records))
        notes = []
        for record in records:
            item = published[record["receipt_id"]]
            self.assertEqual(record["status"], "needs_review",
                             "a complete record off a split image did not go to Review")
            self.assertEqual(item["validation_status"], "needs_review")
            notes.extend(n_ for n_ in item[NOTES_KEY] if "read off one image" in n_)
            extraction, = rows(self.repo, "SELECT * FROM extractions WHERE receipt_id = ?",
                               (record["receipt_id"],))
            self.assertEqual(extraction["validation_status"], "needs_review")
            self.assertIn("read off one image", extraction["validation_notes"])
        self.assertEqual(sorted(notes), sorted(split_note(k, n) for k in range(1, n + 1)))
        self.assertEqual(len({item[ARCHIVE_PATH_KEY] for item in published.values()}), 1,
                         "View on one record would not open the same photograph")
        suppliers = sorted(rows(self.repo, "SELECT supplier_name FROM extractions"),
                           key=lambda r: r["supplier_name"])
        self.assertEqual([r["supplier_name"] for r in suppliers],
                         sorted(f"Shop {k}" for k in range(1, n + 1)))
        return records

    def test_inbox(self):
        self.check_route("inbox")

    def test_attachment(self):
        self.check_route("attachment")

    def test_embedded(self):
        self.check_route("embedded")

    def test_two_three_and_eight(self):
        """Paul's words, so it is not read as a four-receipt special case."""
        for n in (2, 3, 8):
            with self.subTest(n=n):
                self.tearDown_and_setUp()
                self.check_route("inbox", n)

    def tearDown_and_setUp(self):
        self.doCleanups()
        self.setUp()

    def test_no_client_folder_copy_is_written(self):
        """A copy is made only for an `ok` receipt, and none of these is."""
        records = self.arrive("inbox", reply_of([receipt(1), receipt(2)]))
        self.assertEqual([r["filed_path"] for r in records], [None, None])


class PerImageWorkOnceTest(SplitTestCase):
    """Requirement 8: the work that belongs to the image is done once."""

    def test_the_email_is_moved_once_on_the_worst_outcome(self):
        import app
        for route in ("attachment", "embedded"):
            with self.subTest(route=route):
                self.doCleanups()
                self.setUp()
                records = self.arrive(route, reply_of([receipt(1), receipt(2), receipt(3)]))
                self.assertEqual(len(self.routes.moved_to), 1, self.routes.moved_to)
                self.assertEqual(self.routes.only_landing(),
                                 app._worst_outcome_folder([r["status"] for r in records]))

    def test_the_attachment_is_marked_processed_once_against_record_one(self):
        records = self.arrive("attachment", reply_of([receipt(1), receipt(2), receipt(3)]))
        processed = rows(self.repo, "SELECT * FROM processed_attachments")
        self.assertEqual(len(processed), 1)
        self.assertEqual(processed[0]["receipt_id"], records[0]["receipt_id"])

    def test_the_inbox_pair_is_moved_once(self):
        self.arrive("inbox", reply_of([receipt(1), receipt(2), receipt(3)]))
        inbox = config.RECEIPT_INBOX_ROOT / CLIENT
        left = [p.name for p in inbox.iterdir() if p.is_file()]
        self.assertEqual(left, [], "the pair was not moved")
        moved = sorted(p.name for p in (inbox / "Processed").rglob("*") if p.is_file())
        self.assertEqual(moved, ["photo.jpg", "photo.json"])


class OnePassesAnotherFailsTest(SplitTestCase):
    """Requirement 4."""

    def test_each_record_has_its_own_status_and_reason(self):
        no_gross = dict(receipt(3), net_amount=None, vat_amount=None, gross_amount=None)
        records = self.arrive("inbox", reply_of([receipt(1), "unreadable", no_gross]))
        self.check_split(records, 3)
        statuses = [r["status"] for r in records]
        self.assertEqual(statuses, ["needs_review", "failed", "failed"])
        published = items()
        second = published[records[1]["receipt_id"]][NOTES_KEY]
        self.assertTrue(any(n.startswith("extraction error:") for n in second), second)
        self.assertIn(split_note(2, 3), second)
        third = published[records[2]["receipt_id"]][NOTES_KEY]
        self.assertTrue(any("gross" in n for n in third), third)
        self.assertIn(split_note(3, 3), third)

    def test_every_record_stores_the_whole_reply(self):
        reply = reply_of([receipt(1), "unreadable"])
        records = self.arrive("inbox", reply)
        for record in records:
            extraction, = rows(self.repo, "SELECT raw_response FROM extractions "
                                          "WHERE receipt_id = ?", (record["receipt_id"],))
            self.assertEqual(extraction["raw_response"], reply)

    def test_a_record_that_raises_in_the_pipeline_does_not_take_the_others_down(self):
        from worker import extraction_pipeline
        real = extraction_pipeline.process_extraction_result
        calls = []

        def second_raises(**kwargs):
            calls.append(kwargs["receipt_id"])
            if len(calls) == 2 and "raised_note" not in kwargs:
                raise RuntimeError("simulated fault on record two")
            return real(**kwargs)

        with patch.object(extraction_pipeline, "process_extraction_result", second_raises):
            records = self.arrive("inbox", reply_of([receipt(1), receipt(2), receipt(3)]))
        self.assertEqual(len(records), 3)
        self.assertEqual([r["status"] for r in records],
                         ["needs_review", "failed", "needs_review"])


class DuplicatesTest(SplitTestCase):
    """The duplicate checks, within one image and on a second send."""

    def test_two_identical_receipts_on_one_photo_flag_the_second(self):
        records = self.arrive("inbox", reply_of([receipt(1), receipt(1)]))
        self.assertEqual([r["status"] for r in records], ["needs_review", "possible_duplicate"])
        self.assertEqual(records[1]["duplicate_of"], records[0]["receipt_id"])
        self.assertIn(split_note(2, 2), items()[records[1]["receipt_id"]][NOTES_KEY])

    def test_the_same_photo_again_while_none_is_ok_is_read_again_and_flagged(self):
        """Decision 4's cost, recorded in amendment 662: the second batch shares
        the first's hash. Each of its records is a possible duplicate of its
        twin in the first."""
        reply = reply_of([receipt(1), receipt(2)])
        first = self.arrive("inbox", reply, name="a.jpg")
        both = self.arrive("inbox", reply, name="b.jpg")
        second = both[2:]
        self.assertEqual(len(both), 4)
        self.assertEqual([r["status"] for r in second], ["possible_duplicate"] * 2)
        self.assertEqual([r["duplicate_of"] for r in second],
                         [r["receipt_id"] for r in first])

    def test_the_same_photo_again_once_one_record_is_ok_is_refused(self):
        reply = reply_of([receipt(1), receipt(2)])
        first = self.arrive("inbox", reply, name="a.jpg")
        self.repo.update_receipt_status(first[0]["receipt_id"], "ok")
        after = self.arrive("inbox", reply, name="b.jpg")
        self.assertEqual(len(after), 2, "a resend was read although a record was ok")
        self.assertEqual(self.vision.calls, 0)


class FiguresSentWithThePhotoTest(SplitTestCase):
    """Figures sent with a split photograph are a note, never data. Paul,
    2026-12-19: "Keep as a note." Brief
    `PROMPT_claude_code_2026-12-19_empty_reply_note.md` part 2.

    Only the Receipt Inbox route reads them, from the sidecar beside the image.
    """

    SENT = {"supplier_name": "Tesco", "invoice_date": "2026-08-01", "gross_amount": 42.5}
    STATED = ("the sender stated supplier Tesco, date 2026-08-01, gross 42.50 "
              "for the whole image, not for this receipt")

    def drop(self, reply, sent):
        self.vision = Vision(reply)
        self.routes = Routes(self.vision)
        inbox = config.RECEIPT_INBOX_ROOT / CLIENT
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / "photo.jpg").write_bytes(b"one photograph")
        (inbox / "photo.json").write_text(
            json.dumps(dict({"client_id": CLIENT, "source": "phone"}, **sent)),
            encoding="utf-8")
        self.routes._run()
        return all_receipts(self.repo), items()

    def test_a_split_photo_carries_them_as_a_note_on_every_record_and_as_data_on_none(self):
        records, published = self.drop(reply_of([receipt(k) for k in range(1, 5)]), self.SENT)
        self.assertEqual(len(records), 4)
        for k, record in enumerate(records, start=1):
            item = published[record["receipt_id"]]
            self.assertIsNone(item["asserted"], f"record {k} carries the figures as its own")
            self.assertEqual([n for n in item[NOTES_KEY] if "sender stated" in n], [self.STATED])
            self.assertEqual(len([n for n in item[NOTES_KEY] if "read off one image" in n]), 1,
                             "the split note was replaced rather than joined")
            extraction, = rows(self.repo, "SELECT * FROM extractions WHERE receipt_id = ?",
                               (record["receipt_id"],))
            self.assertIn(self.STATED, extraction["validation_notes"])

    def test_an_unreadable_record_off_the_photo_gets_it_too(self):
        records, published = self.drop(reply_of([receipt(1), "not a receipt"]), self.SENT)
        failed = [r for r in records if r["status"] == "failed"]
        self.assertEqual(len(failed), 1)
        self.assertIn(self.STATED, published[failed[0]["receipt_id"]][NOTES_KEY])

    def test_the_client_is_kept_on_the_record_and_not_recited(self):
        records, published = self.drop(reply_of([receipt(1), receipt(2)]), self.SENT)
        self.assertEqual({r["client_id"] for r in records}, {CLIENT})
        for item in published.values():
            self.assertFalse(any(CLIENT in n for n in item[NOTES_KEY]))

    def test_with_no_figures_sent_there_is_no_note(self):
        """The sidecar always holds `client_id`, so the route always has
        something in `asserted_values`. With no figure in it, nothing to state."""
        _, published = self.drop(reply_of([receipt(1), receipt(2)]), {})
        for item in published.values():
            self.assertIsNone(item["asserted"])
            self.assertFalse(any("sender stated" in n for n in item[NOTES_KEY]))

    def test_a_photo_that_is_not_split_is_unchanged(self):
        records, published = self.drop(reply_of(receipt(1)), self.SENT)
        record, = records
        item = published[record["receipt_id"]]
        self.assertEqual(item["asserted"], dict(self.SENT, client_id=CLIENT))
        self.assertFalse(any("sender stated" in n for n in item[NOTES_KEY]))


class TheChangeOfKindRouteSplitsTest(SplitTestCase):
    """The fourth route: a document Paul makes a receipt, `_change_to_receipt()`."""

    def test_a_document_made_a_receipt_splits(self):
        from test_attachments_stage_one import FakeClassifier, bank, note
        from worker import classification

        fake = FakeClassifier({"photo.jpg": bank()})
        patcher = patch.object(classification, "get_classifier", lambda: fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.arrive("attachment", reply_of([receipt(1), receipt(2), receipt(3)]))
        self.assertEqual(all_receipts(self.repo), [], "it was not filed as a document")
        doc = rows(self.repo, "SELECT attachment_id FROM attachments")[0]["attachment_id"]
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        (config.RESOLUTIONS_DIR / f"{doc}_1.json").write_text(
            json.dumps(note(doc, kind=config.KIND_RECEIPT)), encoding="utf-8")
        self.routes._run()
        records = all_receipts(self.repo)
        self.check_split(records, 3)
        self.assertEqual(records[0]["receipt_id"], doc)
        self.assertEqual([r["status"] for r in records], ["needs_review"] * 3)


# ---------------------------------------------------------------------------
# Requirement 9: the sweep never splits
# ---------------------------------------------------------------------------

OLD = "old-version"
NEW = "new-version"


class TheSweepNeverSplitsTest(unittest.TestCase):

    def setUp(self):
        self.env = TempEnvironment().__enter__()
        self.addCleanup(self.env.__exit__, None, None, None)
        bundle = TempChartBundle()
        bundle.__enter__()
        self.addCleanup(bundle.__exit__, None, None, None)
        self.repo = Repository()
        self.addCleanup(self.repo.close)

    def sweep(self, extractor):
        import app
        from worker.categorisation.engine import CategorisationEngine
        with patch("worker.extraction.retry_helper.time.sleep"):
            app._retry_failed_receipts(
                repo=self.repo, extractor=extractor,
                categorisation_engine=CategorisationEngine(repo=self.repo),
                stats={}, run_id="test", pipeline_version=NEW)

    def test_a_failed_photo_with_a_stored_list_is_not_read_again(self):
        """The photograph already sitting failed with the several-receipts
        note. Its stored reply is the list, which is not usable."""
        stored = reply_of([receipt(1), receipt(2), receipt(3), receipt(4)])
        self.env.seed(self.repo, receipt_id="old-photo", status="failed",
                      raw_response=stored, pipeline_version=OLD,
                      validation_status="failed",
                      validation_notes=[MULTIPLE_RECEIPTS_NOTE])
        vision = Vision(stored)
        self.sweep(vision)
        self.assertEqual(vision.calls, 0, "an existing failed photograph was read again")
        self.assertEqual(len(all_receipts(self.repo)), 1)

    def test_an_existing_receipt_read_again_as_several_is_not_split(self):
        """An older receipt with a usable stored reply IS retried, and if the
        new read is a list it is handled as the sweep has always handled a
        reply error: no new rows, the receipt's status left as it was
        (`update_status=False`), a `failed` row holding the reply. **The
        stored reply is then the list, so it is never retried again.**"""
        self.env.seed(self.repo, receipt_id="old-one", status="needs_review",
                      raw_response='{"supplier_name": null}', pipeline_version=OLD)
        # The seed writes a dummy `.pdf`, which the reader would try to render.
        photo = self.env.path / "old-one.jpg"
        photo.write_bytes(b"photo")
        self.repo._conn.execute("UPDATE receipts SET file_path = ? WHERE receipt_id = ?",
                                (str(photo), "old-one"))
        self.repo._conn.commit()
        vision = Vision(reply_of([receipt(1), receipt(2), receipt(3), receipt(4)]))
        self.sweep(vision)
        self.assertEqual(vision.calls, 1)
        record, = all_receipts(self.repo)
        self.assertEqual(record["status"], "needs_review")
        latest = rows(self.repo, "SELECT * FROM extractions WHERE receipt_id = 'old-one' "
                                 "ORDER BY extracted_at DESC, rowid DESC")[0]
        self.assertEqual(latest["validation_status"], "failed")
        self.assertEqual(latest["pipeline_version"], NEW)
        self.assertNotIn("read off one image", latest["validation_notes"])
        from worker.extraction.stored_reply import reply_is_usable
        self.assertFalse(reply_is_usable(latest["raw_response"]))
        self.assertEqual(items(), {}, "the sweep published a split")


# ---------------------------------------------------------------------------
# The set of routes, from the syntax tree
# ---------------------------------------------------------------------------

class EveryArrivalRouteSplitsGuard(unittest.TestCase):
    """**Requirement 8 asks for the set to be proved complete.** Every function
    in `app.py` that calls `extract_with_transient_retry()` either splits, with
    an `except SeveralReceipts` handler calling `process_several_receipts()`,
    or is the sweep, which must not. A sixth extracting route added without
    either goes red here."""

    def test_the_set(self):
        tree = source_guards.tree_of("app.py")
        parents = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[child] = node
        splitting, not_splitting = [], []
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and ast.unparse(n.func) == "extract_with_transient_retry"]
        for call in calls:
            # The innermost `try` whose BODY holds the call, and the function
            # the call is in. An outer try around a whole loop is not it.
            node, guard, owner = call, None, None
            while node in parents:
                parent = parents[node]
                if (guard is None and isinstance(parent, ast.Try)
                        and node in parent.body):
                    guard = parent
                if isinstance(parent, ast.FunctionDef):
                    owner = parent.name
                    break
                node = parent
            handles = [h for h in (guard.handlers if guard else [])
                       if h.type is not None and ast.unparse(h.type) == "SeveralReceipts"]
            splits = any(isinstance(n, ast.Call)
                         and ast.unparse(n.func) == "process_several_receipts"
                         for h in handles for n in ast.walk(h))
            (splitting if splits else not_splitting).append(f"{owner}:{call.lineno}")
        self.assertEqual(len(calls), 5, "an extracting route was added or removed")
        self.assertEqual(len(splitting), 4, splitting)
        self.assertEqual(sorted(name.split(":")[0] for name in splitting),
                         ["process_once", "process_once", "process_once", "to_receipt"])
        self.assertEqual([name.split(":")[0] for name in not_splitting],
                         ["_retry_failed_receipts"])

    def test_the_handler_comes_before_the_catch_all(self):
        """An `except Exception` first would swallow it, since
        `SeveralReceipts` is an Exception, and the route would fail the
        photograph exactly as before with every test of it still compiling."""
        tree = source_guards.tree_of("app.py")
        for node in ast.walk(tree):
            if isinstance(node, ast.Try):
                names = [ast.unparse(h.type) for h in node.handlers if h.type is not None]
                if "SeveralReceipts" in names:
                    self.assertEqual(names.index("SeveralReceipts"), 0, names)


if __name__ == "__main__":
    unittest.main()
