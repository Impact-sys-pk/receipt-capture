r"""Item 85, Paul's decision of 2026-12-01: a document sent on WhatsApp is filed
under a name that says what it is.

Intellitax's WhatsApp router names an attachment
`whatsapp_{from_number}_{num_media}{file_extension}` whenever the message
carries no file name of its own (`handle_inbound_message()` in
`C:\LastingImpact\whatsapp-message-router\handler.py`, the `generated_filename`
line). Bank Statements and Other Attachments are filed flat under the name they
arrived with, step 10br, so every one a client sent landed as
`whatsapp_+447599736648_1.pdf`, then `-2`, `-3`.

**The rule**: where, and only where, the arrival name is the router's generated
name, a Bank Statement is filed as `Bank statement {date}.{ext}` and an Other
Attachment as `Other attachment {date}.{ext}`, the date being the day it was
received, in Europe/London. Every other name is kept exactly as today. App
Statements are untouched: they are `{Platform}_{week}`.

Every poll here is a real `app.process_once()` through `Routes`, with the
classifier replaced, as in `tests/test_attachments_stage_one.py`.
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

import config  # noqa: E402

from resolution_fixtures import TempEnvironment  # noqa: E402
from test_attachments_stage_one import (  # noqa: E402
    FakeClassifier,
    NotesTestCase,
    bank,
    client_files,
    exchange_items,
    note,
    other,
    table,
)
from worker import attachments, filing  # noqa: E402

GENERATED = "whatsapp_+447599736648_1.pdf"

#: The fixture's emails arrive at 2026-04-01T00:00:00Z, which is 01:00 BST on
#: 1 April in London.
FIXTURE_DAY = "2026-04-01"


class TheNameRuleTest(unittest.TestCase):
    """`filing.attachment_filename()`, the one place the rule lives."""

    def name(self, original, kind=config.KIND_BANK_STATEMENT, day="2026-12-01"):
        return filing.attachment_filename(kind, original, day)

    def test_the_routers_name_becomes_the_kind_and_the_day(self):
        self.assertEqual(self.name(GENERATED), "Bank statement 2026-12-01.pdf")
        self.assertEqual(self.name(GENERATED, config.KIND_OTHER_ATTACHMENT),
                         "Other attachment 2026-12-01.pdf")

    def test_the_extension_is_the_one_it_arrived_with(self):
        self.assertEqual(self.name("whatsapp_+447599736648_1.jpg"),
                         "Bank statement 2026-12-01.jpg")
        self.assertEqual(self.name("whatsapp_+447599736648_3.bin"),
                         "Bank statement 2026-12-01.bin")

    def test_any_other_name_is_kept_exactly(self):
        """Narrow on purpose: a client's own file that merely starts with
        `whatsapp` is not renamed, and nor is anything the router did not
        generate in exactly its shape."""
        for kept in (
            "Driversnote-report-2026-11-22.pdf",
            "barclays.pdf",
            "whatsapp_statement.pdf",
            "whatsapp_+447599736648.pdf",            # no media count
            "whatsapp_447599736648_1.pdf",           # no plus
            "WhatsApp_+447599736648_1.pdf",          # the router writes lower case
            "whatsapp_+447599736648_1 (2).pdf",      # a copy someone renamed
            "whatsapp_+447599736648_1.pdf.pdf",      # two extensions
            "my whatsapp_+447599736648_1.pdf",       # not at the start
            "whatsapp_+447599736648_1",              # no extension
            "whatsapp_+44_1.pdf",                    # too short to be a number
            "whatsapp_+4475997366481234567_1.pdf",   # longer than E.164 allows
        ):
            with self.subTest(name=kept):
                self.assertEqual(self.name(kept), kept)

    def test_with_no_day_to_use_the_name_is_kept(self):
        """Nothing to put in the name is not a reason to invent one."""
        self.assertEqual(self.name(GENERATED, day=""), GENERATED)
        self.assertEqual(self.name(GENERATED, day=None), GENERATED)

    def test_a_clash_takes_the_existing_dash_two_rule(self):
        with TempEnvironment():
            first = filing.attachment_destination(
                "Test Client", config.KIND_BANK_STATEMENT, GENERATED, "2026-12-01")
            first.write_bytes(b"one")
            second = filing.attachment_destination(
                "Test Client", config.KIND_BANK_STATEMENT, GENERATED, "2026-12-01")
            self.assertEqual(first.name, "Bank statement 2026-12-01.pdf")
            self.assertEqual(second.name, "Bank statement 2026-12-01-2.pdf")


class TheReceivedDayTest(unittest.TestCase):
    """`attachments.received_on()`: the London day of the arrival."""

    def test_it_is_the_london_day_not_the_utc_one(self):
        self.assertEqual(attachments.received_on(
            {"email_received_at": "2026-06-30T23:30:00+00:00",
             "created_at": "2026-07-02T09:00:00+00:00"}), "2026-07-01")

    def test_the_email_time_comes_first(self):
        self.assertEqual(attachments.received_on(
            {"email_received_at": "2026-11-22T18:56:54+00:00",
             "created_at": "2026-12-01T14:43:49+00:00"}), "2026-11-22")

    def test_with_no_email_time_it_is_when_the_row_was_made(self):
        self.assertEqual(attachments.received_on(
            {"email_received_at": None, "created_at": "2026-12-01T14:43:49+00:00"}),
            "2026-12-01")


class ArrivalTest(NotesTestCase):
    """Through `record_attachment()`, over the three arrival routes."""

    def check(self, route, classification, folder, label):
        self.use(FakeClassifier({GENERATED: classification}))
        self.drive(route, GENERATED)
        row, = table("attachments")
        day = FIXTURE_DAY if route != "folder" else attachments.received_on(row)
        self.assertEqual(client_files(folder), [f"{label} {day}.pdf"])
        self.assertEqual(Path(row["filed_path"]).name, f"{label} {day}.pdf")
        self.assertTrue(exchange_items()[row["attachment_id"]]["client_copy"]
                        .endswith(f"{label} {day}.pdf"))
        self.assertEqual(row["filename"], GENERATED,
                         "the arrival name is a record of what came in and stays")
        self.assertTrue(Path(row["file_path"]).name.endswith(GENERATED),
                        "the archive copy keeps its arrival name")

    def test_a_bank_statement_by_email(self):
        self.check("email", bank(), "Bank Statements", "Bank statement")

    def test_an_other_attachment_by_email(self):
        self.check("email", other(), "Other Attachments", "Other attachment")

    def test_a_bank_statement_by_embedded_image(self):
        self.check("embedded", bank(), "Bank Statements", "Bank statement")

    def test_a_bank_statement_by_the_inbox(self):
        self.check("folder", bank(), "Bank Statements", "Bank statement")

    def test_a_real_name_is_kept(self):
        self.use(FakeClassifier({"Driversnote-report-2026-11-22.pdf": other()}))
        self.drive("email", "Driversnote-report-2026-11-22.pdf")
        self.assertEqual(client_files("Other Attachments"),
                         ["Driversnote-report-2026-11-22.pdf"])


class ChangeOfKindTest(NotesTestCase):
    """A change of kind into either kind names the copy by the same rule."""

    def arrive(self, classification):
        self.use(FakeClassifier({GENERATED: classification}))
        self.drive("email", GENERATED)
        return table("attachments")[0]["attachment_id"]

    def test_bank_statement_to_other_attachment(self):
        doc = self.arrive(bank())
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT))
        self.poll()
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertEqual(client_files("Other Attachments"),
                         [f"Other attachment {FIXTURE_DAY}.pdf"])
        self.assertTrue(exchange_items()[doc]["client_copy"]
                        .endswith(f"Other attachment {FIXTURE_DAY}.pdf"))

    def test_other_attachment_to_bank_statement(self):
        doc = self.arrive(other())
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT))
        self.poll()
        self.assertEqual(client_files("Other Attachments"), [])
        self.assertEqual(client_files("Bank Statements"),
                         [f"Bank statement {FIXTURE_DAY}.pdf"])


class EveryRouteUsesTheRuleTest(unittest.TestCase):
    """Every call of `attachment_destination()` in production passes the day,
    and nothing else composes a Bank Statement or Other Attachment folder
    name. Read off the syntax tree, so prose does not count."""

    ROOT = Path(__file__).resolve().parent.parent

    def files(self):
        return [self.ROOT / "app.py", self.ROOT / "config.py",
                *sorted((self.ROOT / "worker").rglob("*.py"))]

    def test_every_call_passes_four_arguments(self):
        calls = []
        for path in self.files():
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.Call) and getattr(node.func, "id", None) \
                        == "attachment_destination":
                    calls.append((path.name, node.lineno,
                                  len(node.args) + len(node.keywords)))
        self.assertEqual(len(calls), 2, calls)
        self.assertEqual([n for _, _, n in calls], [4, 4], calls)

    def test_only_attachment_destination_reads_the_folder_map(self):
        readers = []
        for path in self.files():
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for func in ast.walk(tree):
                if isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    for node in ast.walk(func):
                        if isinstance(node, ast.Attribute) \
                                and node.attr == "ATTACHMENT_CLIENT_FOLDERS":
                            readers.append(f"{path.name}:{func.name}")
        self.assertEqual(readers, ["filing.py:attachment_destination"])


if __name__ == "__main__":
    unittest.main()
