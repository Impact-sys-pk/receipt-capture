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
name, a Bank Statement is filed as ~~`Bank statement {date}.{ext}`~~
`Bank statement{ext}` and an Other Attachment as ~~`Other attachment
{date}.{ext}`~~ `Other attachment{ext}`. ~~the date being the day it was
received, in Europe/London.~~ **No date, item 85 revised, Paul's decision of
2026-12-01**: "Neither are helpful. So I'll just leave the date off. This will
be dealt with when we actually deal with bank statements." A second is `-2`, a
third `-3`, and from the same revision the `-2` rule looks across every folder
the pipeline files into for the client, `tests/test_client_wide_names.py`.
Every other name is kept exactly as today. App Statements are untouched: they
are `{Platform}_{week}`.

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
from worker import filing  # noqa: E402

GENERATED = "whatsapp_+447599736648_1.pdf"

ROOT = Path(__file__).resolve().parent.parent


def production_files():
    return [ROOT / "app.py", ROOT / "config.py", *sorted((ROOT / "worker").rglob("*.py"))]


class TheNameRuleTest(unittest.TestCase):
    """`filing.attachment_filename()`, the one place the rule lives."""

    def name(self, original, kind=config.KIND_BANK_STATEMENT):
        return filing.attachment_filename(kind, original)

    def test_the_routers_name_becomes_the_kind_alone(self):
        """~~`Bank statement 2026-12-01.pdf`~~ No date, item 85 revised."""
        self.assertEqual(self.name(GENERATED), "Bank statement.pdf")
        self.assertEqual(self.name(GENERATED, config.KIND_OTHER_ATTACHMENT),
                         "Other attachment.pdf")

    def test_the_extension_is_the_one_it_arrived_with(self):
        self.assertEqual(self.name("whatsapp_+447599736648_1.jpg"), "Bank statement.jpg")
        self.assertEqual(self.name("whatsapp_+447599736648_3.bin"), "Bank statement.bin")

    def test_any_other_name_is_kept_exactly(self):
        """Narrow on purpose: a client's own file that merely starts with
        `whatsapp` is not renamed, and nor is anything the router did not
        generate in exactly its shape. The pattern is unchanged by the
        revision."""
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

    # ~~test_with_no_day_to_use_the_name_is_kept~~ Removed with the day, item 85
    # revised: there is no day to be missing.

    def test_a_clash_takes_the_dash_two_rule(self):
        with TempEnvironment():
            first = filing.attachment_destination(
                "Test Client", config.KIND_BANK_STATEMENT, GENERATED)
            first.write_bytes(b"one")
            second = filing.attachment_destination(
                "Test Client", config.KIND_BANK_STATEMENT, GENERATED)
            second.write_bytes(b"two")
            third = filing.attachment_destination(
                "Test Client", config.KIND_BANK_STATEMENT, GENERATED)
            self.assertEqual([first.name, second.name, third.name],
                             ["Bank statement.pdf", "Bank statement-2.pdf",
                              "Bank statement-3.pdf"])


# ~~class TheReceivedDayTest~~ Removed with `attachments.received_on()`, item 85
# revised. Its three cases, the London day, the email time first and
# `created_at` as the fallback, described a day that no name carries any more.


class TheDayIsGoneTest(unittest.TestCase):
    """Nothing naming a document reads a received day. Syntax tree, not prose."""

    def test_no_received_on_function_remains(self):
        defined = [f"{p.name}:{n.name}" for p in production_files()
                   for n in ast.walk(ast.parse(p.read_text(encoding="utf-8")))
                   if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.name == "received_on"]
        self.assertEqual(defined, [])

    def test_the_name_functions_take_no_day(self):
        for name in ("attachment_filename", "attachment_destination"):
            fn = getattr(filing, name)
            with self.subTest(function=name):
                self.assertNotIn("received_on", fn.__code__.co_varnames)


class ArrivalTest(NotesTestCase):
    """Through `record_attachment()`, over the three arrival routes."""

    def check(self, route, classification, folder, label):
        self.use(FakeClassifier({GENERATED: classification}))
        self.drive(route, GENERATED)
        row, = table("attachments")
        self.assertEqual(client_files(folder), [f"{label}.pdf"])
        self.assertEqual(Path(row["filed_path"]).name, f"{label}.pdf")
        self.assertTrue(exchange_items()[row["attachment_id"]]["client_copy"]
                        .endswith(f"{label}.pdf"))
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

    def test_two_from_whatsapp_are_bank_statement_and_dash_two(self):
        """Shaun Brzyski's case: every document from the router arrives under
        the same name, and two must not share one."""
        self.use(FakeClassifier({GENERATED: bank()}))
        self.routes.email_attachment(message_id="first", names=(GENERATED,), data=b"one")
        self.routes.email_attachment(message_id="second", names=(GENERATED,), data=b"two")
        self.assertEqual(client_files("Bank Statements"),
                         ["Bank statement-2.pdf", "Bank statement.pdf"])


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
        self.assertEqual(client_files("Other Attachments"), ["Other attachment.pdf"])
        self.assertTrue(exchange_items()[doc]["client_copy"]
                        .endswith("Other attachment.pdf"))

    def test_other_attachment_to_bank_statement(self):
        doc = self.arrive(other())
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT))
        self.poll()
        self.assertEqual(client_files("Other Attachments"), [])
        self.assertEqual(client_files("Bank Statements"), ["Bank statement.pdf"])


class EveryRouteUsesTheRuleTest(unittest.TestCase):
    """~~Every call of `attachment_destination()` in production passes the
    day~~ There are two calls of `attachment_destination()` in production, and
    nothing else composes a Bank Statement or Other Attachment folder name.
    Read off the syntax tree, so prose does not count."""

    def test_there_are_two_calls(self):
        calls = [(path.name, node.lineno) for path in production_files()
                 for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                 if isinstance(node, ast.Call)
                 and getattr(node.func, "id", None) == "attachment_destination"]
        self.assertEqual(len(calls), 2, calls)

    def test_only_attachment_destination_reads_the_folder_map(self):
        readers = []
        for path in production_files():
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
