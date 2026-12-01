r"""A retried email goes to its own folder, and missing mail folders are created.

Item 84 of `2026-11-14_LIST_outstanding_items.md`. Paul's decision of
2026-12-01: "it should be changed because they're not duplicates".

**What happened, from `C:\Intellibills\logs\run.log` on 2026-12-01.** Ten
emails from Client_007 were classified as not receipts, filed and published.
Each move to `INBOX.Attachments` failed, because that folder had never been
created on capture@. The next poll found them in INBOX, matched each attachment
on `repo.is_duplicate()`, and moved all ten to `INBOX.Duplicates`. Nothing was
processed twice. The folder was wrong.

**The decision these tests hold**, stated in the report and in `app.py`'s
`_recorded_outcome()`:

- **The same email again** is one whose attachment is already recorded for
  this Message-ID AND whose recorded document came from this same email. It
  goes to the folder that document's outcome gives, ranked as the first poll
  ranks it. A move that failed is the usual reason. The same Message-ID
  arriving again after a successful move is the same email, and is treated the
  same way.
- **A genuine second copy** is a different email whose bytes are already a
  document, which the hash checks catch. Its recorded document came from
  another email. It goes to `INBOX.Duplicates`, as before.

**The IMAP server is a fake that holds state**, `tests/fake_imap.py`: a copy to
a folder that does not exist fails with the server's own TRYCREATE refusal, and
a uid already moved cannot be moved again. `move_email_to_folder()` and the
folder check are the real ones.
"""

import base64
import json
import logging
import unittest
from unittest.mock import patch

import config
from fake_imap import FakeMailServer
from resolution_fixtures import (
    SENDER,
    RecordingExtractor,
    Routes,
    TempEnvironment,
    extraction_result,
    rows,
    with_email_client,
)
from worker import classification
from worker.classification import Classification
from worker.database.repository import Repository
from worker.email import reader

ALL_FOLDERS = (
    "INBOX",
    "INBOX.Unsupported Files",
    "INBOX.Failed Processing",
    "INBOX.Needs Review",
    "INBOX.Possible Duplicate",
    "INBOX.Attachments",
    "INBOX.Processed Receipts",
    "INBOX.Duplicates",
    "INBOX.No Attachments",
    "INBOX.Unknown Sender",
)

BANK = b"%PDF-1.4 a Barclays statement for March"
RECEIPT = b"%PDF-1.4 a till receipt from a car park"


def folders_without(*missing):
    return tuple(f for f in ALL_FOLDERS if f not in missing)


class ByName:
    """A classifier answering by filename. Anything it does not know is a receipt."""

    name = "by_name"

    def __init__(self, answers=None):
        self.answers = answers or {}
        self.calls = []

    def classify(self, data, filename):
        self.calls.append(filename)
        return self.answers.get(filename, Classification(kind=config.KIND_RECEIPT,
                                                         reply="{}"))


def bank():
    return Classification(kind=config.KIND_BANK_STATEMENT, reply="{}")


def table(sql):
    repo = Repository()
    try:
        return rows(repo, sql)
    finally:
        repo.close()


class Mailbox(Routes):
    """`Routes`, with the real move and the real folder check against a
    `FakeMailServer`, and an email offered only while its uid is in INBOX."""

    def __init__(self, extractor, server):
        super().__init__(extractor)
        self.server = server

    def poll_attachment_email(self, message_id, uid, attachments):
        message = {"id": message_id, "uid": str(uid), "subject": "documents",
                   "from": {"emailAddress": {"address": SENDER}},
                   "receivedDateTime": "2026-12-01T14:43:00Z", "msg": None}
        self.server.inbox.add(str(uid))
        fetched = [{"id": f"{message_id}_{name}", "name": name,
                    "contentBytes": base64.standard_b64encode(data).decode()}
                   for name, data in attachments]
        self.poll(
            fetch_new_messages=lambda *a, **k: (
                [message] if str(uid) in self.server.inbox else []),
            fetch_attachments=lambda *a, **k: fetched)

    def poll_embedded_email(self, message_id, uid, images):
        message = {"id": message_id, "uid": str(uid), "subject": "receipt",
                   "from": SENDER, "receivedDateTime": "2026-12-01T14:43:00Z",
                   "msg": None}
        self.server.inbox.add(str(uid))
        embedded = [{"id": f"embedded_{name}", "name": name,
                     "contentBytes": base64.standard_b64encode(data).decode(),
                     "is_embedded": True}
                    for name, data in images]
        self.poll(
            fetch_emails_without_attachments=lambda *a, **k: (
                [message] if str(uid) in self.server.inbox else []),
            extract_embedded_images=lambda *a, **k: embedded)

    def poll(self, **overrides):
        with patch.object(reader.imaplib, "IMAP4_SSL", self.server.connect):
            self._run(move_email_to_folder=reader.move_email_to_folder, **overrides)


class RetriedEmailTestCase(unittest.TestCase):

    def setUp(self):
        self.env = TempEnvironment()
        self.env.__enter__()
        self.addCleanup(self.env.__exit__, None, None, None)
        with_email_client(self)
        self.classifier = ByName({"barclays.pdf": bank()})
        patcher = patch.object(classification, "get_classifier", lambda: self.classifier)
        patcher.start()
        self.addCleanup(patcher.stop)

    def mailbox(self, extraction=None, **server):
        self.server = FakeMailServer(**server)
        self.extractor = RecordingExtractor(extraction or extraction_result())
        return Mailbox(self.extractor, self.server)


class ARetriedMoveTest(RetriedEmailTestCase):
    """The incident of 2026-12-01, both kinds of document."""

    def test_an_attachment_email_retried_lands_in_attachments_not_duplicates(self):
        box = self.mailbox(folders=folders_without("INBOX.Attachments"),
                           refuse_create=True)
        box.poll_attachment_email("<m-34@client>", 34, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.inbox, {"34"}, "the first move should have failed")

        # Paul creates the folder by hand, as he did.
        self.server.folders.add("INBOX.Attachments")
        box.poll_attachment_email("<m-34@client>", 34, [("barclays.pdf", BANK)])

        self.assertEqual(self.server.copied, {"34": "INBOX.Attachments"})
        self.assertEqual(self.server.inbox, set())
        self.assertEqual(len(table("SELECT * FROM attachments")), 1)
        self.assertEqual(self.classifier.calls, ["barclays.pdf"],
                         "the retried email was classified again, which is a paid call")

    def test_a_receipt_email_retried_lands_in_processed_receipts(self):
        box = self.mailbox(folders=folders_without("INBOX.Processed Receipts"),
                           refuse_create=True)
        box.poll_attachment_email("<m-40@client>", 40, [("parking.pdf", RECEIPT)])
        self.assertEqual(self.server.inbox, {"40"})

        self.server.folders.add("INBOX.Processed Receipts")
        box.poll_attachment_email("<m-40@client>", 40, [("parking.pdf", RECEIPT)])

        self.assertEqual(self.server.copied, {"40": "INBOX.Processed Receipts"})
        self.assertEqual(self.extractor.calls, 1)
        self.assertEqual(len(table("SELECT * FROM receipts")), 1)

    def test_a_retried_email_is_not_counted_or_logged_as_a_duplicate(self):
        box = self.mailbox(folders=folders_without("INBOX.Attachments"),
                           refuse_create=True)
        box.poll_attachment_email("<m-34@client>", 34, [("barclays.pdf", BANK)])
        self.server.folders.add("INBOX.Attachments")
        box.poll_attachment_email("<m-34@client>", 34, [("barclays.pdf", BANK)])
        runs = [json.loads(line) for line in
                config.RUNS_LOG.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(runs[-1]["duplicates_skipped"], 0)


class AnEmbeddedEmailRetriedTest(RetriedEmailTestCase):
    """The embedded-image loop is a near copy, and it never checked
    `is_duplicate()`: a retried image was read again by the hash checks."""

    def test_an_ok_receipt_retried_lands_in_processed_receipts(self):
        box = self.mailbox(folders=folders_without("INBOX.Processed Receipts"),
                           refuse_create=True)
        box.poll_embedded_email("<m-50@client>", 50, [("photo.jpg", RECEIPT)])
        self.assertEqual(self.server.inbox, {"50"})

        self.server.folders.add("INBOX.Processed Receipts")
        box.poll_embedded_email("<m-50@client>", 50, [("photo.jpg", RECEIPT)])

        self.assertEqual(self.server.copied, {"50": "INBOX.Processed Receipts"})
        self.assertEqual(self.extractor.calls, 1)
        self.assertEqual(self.classifier.calls, ["photo.jpg"],
                         "the retried image was classified again, which is a paid call")

    def test_a_receipt_needing_review_is_not_read_again_when_retried(self):
        """A receipt that is not `ok` does not block on its hash, so before
        2026-12-01 the retry created a second receipt and paid for a second
        extraction, on every poll the move kept failing."""
        mismatch = extraction_result(net_amount=10.0, vat_amount=2.0, gross_amount=15.0)
        box = self.mailbox(extraction=mismatch,
                           folders=folders_without("INBOX.Needs Review"),
                           refuse_create=True)
        box.poll_embedded_email("<m-51@client>", 51, [("photo.jpg", RECEIPT)])
        self.assertEqual(self.server.inbox, {"51"})

        self.server.folders.add("INBOX.Needs Review")
        box.poll_embedded_email("<m-51@client>", 51, [("photo.jpg", RECEIPT)])

        self.assertEqual(self.extractor.calls, 1, "the retried image was extracted again")
        self.assertEqual(self.classifier.calls, ["photo.jpg"],
                         "the retried image was classified again, which is a paid call")
        self.assertEqual(len(table("SELECT * FROM receipts")), 1)
        self.assertEqual(self.server.copied, {"51": "INBOX.Needs Review"})


class AMissingFolderTest(RetriedEmailTestCase):

    def test_a_missing_folder_is_created_and_the_move_succeeds(self):
        box = self.mailbox(folders=folders_without("INBOX.Attachments"))
        with self.assertLogs("app", level="INFO") as logs:
            box.poll_attachment_email("<m-60@client>", 60, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.created, ["INBOX.Attachments"])
        self.assertEqual(self.server.subscribed, ["INBOX.Attachments"])
        self.assertEqual(self.server.copied, {"60": "INBOX.Attachments"})
        self.assertTrue(any("created mail folder INBOX.Attachments" in line
                            for line in logs.output), logs.output)

    def test_every_destination_is_checked_not_only_the_one_needed(self):
        box = self.mailbox(folders=("INBOX",))
        box.poll_attachment_email("<m-61@client>", 61, [("barclays.pdf", BANK)])
        self.assertEqual(sorted(self.server.created), sorted(ALL_FOLDERS[1:]))

    def test_nothing_is_created_when_every_folder_exists(self):
        box = self.mailbox(folders=ALL_FOLDERS)
        box.poll_attachment_email("<m-62@client>", 62, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.created, [])
        self.assertEqual(self.server.copied, {"62": "INBOX.Attachments"})

    def test_a_folder_that_cannot_be_created_is_an_error_paul_can_see(self):
        box = self.mailbox(folders=folders_without("INBOX.Attachments"),
                           refuse_create=True)
        with self.assertLogs("app", level="ERROR") as logs:
            box.poll_attachment_email("<m-63@client>", 63, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.inbox, {"63"}, "the email should stay in INBOX")
        self.assertEqual(self.server.connections, 1,
                         "a move to a folder the server would not create was tried anyway")
        status = json.loads(config.PIPELINE_STATUS_PATH.read_text(encoding="utf-8"))
        self.assertIn("INBOX.Attachments", status["last_error"] or "")
        self.assertTrue(any("INBOX.Attachments" in line for line in logs.output))

    def test_a_poll_with_nothing_to_move_does_not_connect(self):
        box = self.mailbox(folders=("INBOX",))
        box.poll()
        self.assertEqual(self.server.connections, 0)


class AGenuineSecondCopyTest(RetriedEmailTestCase):

    def test_a_different_email_with_the_same_bytes_goes_to_duplicates(self):
        box = self.mailbox(folders=ALL_FOLDERS)
        box.poll_attachment_email("<first@client>", 70, [("barclays.pdf", BANK)])
        box.poll_attachment_email("<second@client>", 71, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.copied, {"70": "INBOX.Attachments",
                                              "71": "INBOX.Duplicates"})

    def test_a_second_copy_retried_still_goes_to_duplicates(self):
        """The second copy's own move fails, then is retried: its recorded
        document is the first email's, so it is still a duplicate."""
        box = self.mailbox(folders=ALL_FOLDERS)
        box.poll_attachment_email("<first@client>", 72, [("barclays.pdf", BANK)])
        self.server.folders.discard("INBOX.Duplicates")
        self.server.refuse_create = True
        box.poll_attachment_email("<second@client>", 73, [("barclays.pdf", BANK)])
        self.assertIn("73", self.server.inbox)
        self.server.folders.add("INBOX.Duplicates")
        box.poll_attachment_email("<second@client>", 73, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.copied["73"], "INBOX.Duplicates")

    def test_the_same_message_id_again_after_a_good_move_is_the_same_email(self):
        """The decision, held: one Message-ID is one email. Delivered again
        after its first copy moved, it goes where that email's documents went."""
        box = self.mailbox(folders=ALL_FOLDERS)
        box.poll_attachment_email("<m-80@client>", 80, [("barclays.pdf", BANK)])
        box.poll_attachment_email("<m-80@client>", 81, [("barclays.pdf", BANK)])
        self.assertEqual(self.server.copied, {"80": "INBOX.Attachments",
                                              "81": "INBOX.Attachments"})


class TheFakeServerTest(unittest.TestCase):
    """The fake refuses what the real server refused, so the tests above can fail."""

    def test_a_copy_to_a_missing_folder_is_refused_with_trycreate(self):
        server = FakeMailServer(folders=("INBOX",), inbox=("1",))
        typ, data = server.connect().uid("copy", "1", "INBOX.Attachments")
        self.assertEqual(typ, "NO")
        self.assertIn(b"[TRYCREATE]", data[0])

    def test_the_real_move_reports_the_refusal(self):
        server = FakeMailServer(folders=("INBOX",), inbox=("1",))
        with patch.object(reader.imaplib, "IMAP4_SSL", server.connect), \
                self.assertLogs("worker.email.reader", level="WARNING"):
            self.assertFalse(reader.move_email_to_folder("1", "INBOX.Attachments"))
        self.assertEqual(server.inbox, {"1"})


if __name__ == "__main__":
    unittest.main()
