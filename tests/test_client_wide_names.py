r"""No two documents filed for one client share a name. Item 85 revised, Paul's
decision of 2026-12-01, in his words: "no document should have the same name as
another, whether it be a named name or a file name."

**Before this, the `-2`, `-3` rule looked only in the one folder being written
to.** Bank Statements and Other Attachments are filed flat under the name they
arrived with, so one name could sit in both, and Shaun Brzyski's two documents
of 2026-12-01 did exactly that: `whatsapp_+447599736648_1.pdf` in each.

**The rule now looks across every folder the pipeline files a document into for
that client**: the four `PIPELINE_OWNED_CLIENT_FOLDERS` templates, with each
token read as any folder, so every tax year and every platform is included.
Names are compared without regard to case, which is what Windows already does
within one folder.

**A copy being moved does not hold its own name against itself.** A change of
kind moves the client folder copy, and without that a document keeping its
arrival name would become `-2` of itself.

Every poll is a real `app.process_once()` through `Routes`.
"""

import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

import config  # noqa: E402
import pymupdf  # noqa: E402

from resolution_fixtures import TempEnvironment  # noqa: E402
from test_attachments_stage_one import (  # noqa: E402
    ATTACHMENT_FOLDERS,
    FakeClassifier,
    NotesTestCase,
    bank,
    client_files,
    note,
    other,
    table,
    uber,
)
from worker import filing  # noqa: E402
from worker.client_copy import write_client_copy  # noqa: E402

CLIENT_FOLDER = "Test Client"


def folder(name):
    """A pipeline folder in the test client's folder, made."""
    path = config.CLIENTS_ROOT.joinpath(CLIENT_FOLDER, *ATTACHMENT_FOLDERS[name])
    path.mkdir(parents=True, exist_ok=True)
    return path


def put(name, filename, data=b"already there"):
    (folder(name) / filename).write_bytes(data)


def weekly_pdf(extra=""):
    """An Uber week, 6 to 13 April 2026, labelled 2026-04-13, D35. `extra`
    changes the bytes without changing the week."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Weekly Statement")
    page.insert_text((72, 90), "6 Apr 2026 4 am - 13 Apr 2026 4 am")
    if extra:
        page.insert_text((72, 110), extra)
    return doc.tobytes()


class AcrossTheAttachmentFoldersTest(NotesTestCase):

    def test_a_real_name_already_used_in_the_other_folder_takes_dash_two(self):
        """The fixed name and an arrival name meeting: a WhatsApp bank
        statement is `Bank statement.pdf`, and a client's own file of that name
        classified as an Other Attachment must not share it."""
        self.use(FakeClassifier({"whatsapp_+447599736648_1.pdf": bank(),
                                 "Bank statement.pdf": other()}))
        self.drive("email", "whatsapp_+447599736648_1.pdf")
        self.routes.email_attachment(message_id="second", names=("Bank statement.pdf",),
                                     data=b"a different document")
        self.assertEqual(client_files("Bank Statements"), ["Bank statement.pdf"])
        self.assertEqual(client_files("Other Attachments"), ["Bank statement-2.pdf"])

    def test_one_arrival_name_sent_as_both_kinds(self):
        self.use(FakeClassifier({"scan.pdf": bank()}))
        self.drive("email", "scan.pdf")
        self.use(FakeClassifier({"scan.pdf": other()}))
        self.routes.email_attachment(message_id="second", names=("scan.pdf",),
                                     data=b"a different scan")
        self.assertEqual(client_files("Bank Statements"), ["scan.pdf"])
        self.assertEqual(client_files("Other Attachments"), ["scan-2.pdf"])

    def test_names_are_compared_without_regard_to_case(self):
        """Windows already treats them as one name inside a folder."""
        put("Bank Statements", "Bank statement.pdf")
        self.use(FakeClassifier({"BANK STATEMENT.pdf": other()}))
        self.drive("email", "BANK STATEMENT.pdf")
        self.assertEqual(client_files("Other Attachments"), ["BANK STATEMENT-2.pdf"])

    def test_the_same_stem_with_another_extension_is_a_different_name(self):
        """**Not decided: listed for the consultant session.** As built, the
        whole name including its extension is what must differ, which is what
        the `-2` rule has always compared, so `Bank statement.jpg` sits beside
        `Bank statement.pdf`. Pinned so a change is a deliberate one."""
        put("Bank Statements", "Bank statement.pdf")
        self.use(FakeClassifier({"Bank statement.jpg": other()}))
        self.drive("email", "Bank statement.jpg")
        self.assertEqual(client_files("Other Attachments"), ["Bank statement.jpg"])

    def test_a_change_of_kind_does_not_clash_with_its_own_copy(self):
        """The copy is moved, so its own name is not held against it."""
        self.use(FakeClassifier({"scan.pdf": bank()}))
        self.drive("email", "scan.pdf")
        doc = table("attachments")[0]["attachment_id"]
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT))
        self.poll()
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertEqual(client_files("Other Attachments"), ["scan.pdf"])

    def test_a_change_into_an_app_statement_does_not_clash_with_its_own_copy(self):
        """Added after mutation M9 survived. A document that arrived already
        named as its week, filed as a Bank Statement and changed into that
        week's App Statement, moves its own copy, and must take the plain name
        rather than `-2` of itself."""
        self.use(FakeClassifier({"Uber_2026-04-13.pdf": bank()}))
        self.drive("email", "Uber_2026-04-13.pdf", data=weekly_pdf())
        doc = table("attachments")[0]["attachment_id"]
        self.write_note(note(doc, kind=config.KIND_APP_STATEMENT, platform="uber",
                             week_ending="2026-04-13"))
        self.poll()
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13.pdf"])

    def test_a_change_of_kind_into_a_name_held_elsewhere_takes_dash_two(self):
        put("Other Attachments", "scan.pdf")
        self.use(FakeClassifier({"scan.pdf": bank()}))
        self.drive("email", "scan.pdf", data=b"a bank statement")
        self.assertEqual(client_files("Bank Statements"), ["scan-2.pdf"])
        doc = table("attachments")[0]["attachment_id"]
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT))
        self.poll()
        self.assertEqual(client_files("Other Attachments"), ["scan-2.pdf", "scan.pdf"])


class AcrossEveryKindTest(NotesTestCase):

    def test_an_app_statement_name_held_in_another_folder(self):
        put("Other Attachments", "Uber_2026-04-13.pdf")
        self.use(FakeClassifier({"weekly.pdf": uber()}))
        self.drive("email", "weekly.pdf", data=weekly_pdf())
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13-2.pdf"])

    def test_a_replaced_week_takes_the_first_free_name_not_a_gap(self):
        """D21a's step 3 took the plain name where it was free in the week's
        folder. It now takes the first name free across the client, so with the
        plain name held elsewhere the week reads `-2` and not `-3` beside a
        gap."""
        put("Other Attachments", "Uber_2026-04-13.pdf")
        self.use(FakeClassifier({"weekly.pdf": uber(), "weekly2.pdf": uber()}))
        self.drive("email", "weekly.pdf", data=weekly_pdf())
        self.routes.email_attachment(message_id="second", names=("weekly2.pdf",),
                                     data=weekly_pdf("a newer copy"))
        self.assertEqual(len(table("statements")), 1)
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13-2.pdf"])

    def test_a_replaced_week_still_takes_the_plain_name_when_it_is_free(self):
        """The control: D21a unchanged where nothing else holds the name."""
        self.use(FakeClassifier({"weekly.pdf": uber(), "weekly2.pdf": uber()}))
        self.drive("email", "weekly.pdf", data=weekly_pdf())
        self.routes.email_attachment(message_id="second", names=("weekly2.pdf",),
                                     data=weekly_pdf("a newer copy"))
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13.pdf"])

    def test_a_bank_statement_named_like_an_app_statement(self):
        """The other direction: the week's file is there first."""
        self.use(FakeClassifier({"weekly.pdf": uber(), "Uber_2026-04-13.pdf": bank()}))
        self.drive("email", "weekly.pdf", data=weekly_pdf())
        self.routes.email_attachment(message_id="second", names=("Uber_2026-04-13.pdf",),
                                     data=b"a bank statement with an odd name")
        self.assertEqual(client_files("Bank Statements"), ["Uber_2026-04-13-2.pdf"])


class ReceiptCopiesTest(unittest.TestCase):
    """`write_client_copy()`, the only writer of a receipt's client copy."""

    def test_a_receipt_name_held_in_another_folder_takes_dash_two(self):
        with TempEnvironment():
            put("Other Attachments", "2026-05-01_apcoa-parking_12.00.pdf")
            source = config.CLIENTS_ROOT.parent / "source.pdf"
            source.write_bytes(b"the receipt")
            result = write_client_copy(source, CLIENT_FOLDER, "2026-27",
                                       "Apcoa Parking", 12.0, "2026-05-01")
            self.assertTrue(result.written)
            self.assertEqual(result.path.name, "2026-05-01_apcoa-parking_12.00-2.pdf")

    def test_the_same_receipt_again_is_found_at_dash_two(self):
        """The bytes check must step the way the name rule steps. With the
        plain name held in another folder the receipt is `-2`, and a resend of
        the same bytes is that `-2`, not a new `-3`."""
        with TempEnvironment():
            put("Other Attachments", "2026-05-01_apcoa-parking_12.00.pdf")
            source = config.CLIENTS_ROOT.parent / "source.pdf"
            source.write_bytes(b"the receipt")
            first = write_client_copy(source, CLIENT_FOLDER, "2026-27",
                                      "Apcoa Parking", 12.0, "2026-05-01")
            again = write_client_copy(source, CLIENT_FOLDER, "2026-27",
                                      "Apcoa Parking", 12.0, "2026-05-01")
            self.assertFalse(again.written)
            self.assertEqual(again.path, first.path)
            self.assertEqual(sorted(p.name for p in first.path.parent.iterdir()),
                             ["2026-05-01_apcoa-parking_12.00-2.pdf"])

    def test_a_document_already_in_another_folder_counts_on_the_receipt_side_too(self):
        """And the reverse: an Other Attachment named like a receipt copy."""
        with TempEnvironment():
            source = config.CLIENTS_ROOT.parent / "source.pdf"
            source.write_bytes(b"the receipt")
            first = write_client_copy(source, CLIENT_FOLDER, "2026-27",
                                      "Apcoa Parking", 12.0, "2026-05-01")
            dest = filing.attachment_destination(
                CLIENT_FOLDER, config.KIND_OTHER_ATTACHMENT, first.path.name)
            self.assertEqual(dest.name, "2026-05-01_apcoa-parking_12.00-2.pdf")


class TheScopeTest(unittest.TestCase):
    """What counts, as built. Listed for the consultant session."""

    def test_a_folder_the_pipeline_does_not_file_into_is_not_counted(self):
        """The Capture Reports folder, Workings and the Handover Pack are not
        among the four `PIPELINE_OWNED_CLIENT_FOLDERS`, so a name there does not
        push a document to `-2`."""
        with TempEnvironment():
            reports = config.CLIENTS_ROOT / CLIENT_FOLDER / "Test Capture Reports"
            reports.mkdir(parents=True)
            (reports / "Bank statement.pdf").write_bytes(b"a report")
            dest = filing.attachment_destination(
                CLIENT_FOLDER, config.KIND_BANK_STATEMENT, "whatsapp_+447599736648_1.pdf")
            self.assertEqual(dest.name, "Bank statement.pdf")

    def test_another_client_is_not_counted(self):
        with TempEnvironment():
            elsewhere = config.CLIENTS_ROOT / "Another Client" / "Test Source" / "Bank"
            elsewhere.mkdir(parents=True)
            (elsewhere / "Bank statement.pdf").write_bytes(b"theirs")
            dest = filing.attachment_destination(
                CLIENT_FOLDER, config.KIND_BANK_STATEMENT, "whatsapp_+447599736648_1.pdf")
            self.assertEqual(dest.name, "Bank statement.pdf")


if __name__ == "__main__":
    unittest.main()
