r"""Step 10br, Attachments stage one: the pipeline half.

Brief `PROMPT_claude_code_2026-11-27_attachments_stage_one_resumed.md`, the
original brief of 2026-10-21, and Paul's decisions recorded in step 10br and in
`2026-11-27_REPORT_claude_code_attachments_stage_one.md`.

**Every poll here is a real `app.process_once()`** through `Routes` in
`tests/resolution_fixtures.py`: only the mailbox, the extractor and the
classifier are replaced. **No real model call is made**: the classifier is a
fake, and `tests/live_paths.py` sets `ANTHROPIC_API_KEY` empty for the suite.
"""

import json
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

from resolution_fixtures import (  # noqa: E402
    RecordingExtractor,
    Routes,
    TempEnvironment,
    extraction_result,
    rows,
    with_email_client,
)
from worker import attachments, classification  # noqa: E402
from worker.app_statement_period import uber_period, week_ending_for  # noqa: E402
from worker.classification import (  # noqa: E402
    Classification,
    ClassifierUnavailable,
    HaikuClassifier,
    parse_reply,
)
from worker.database.repository import Repository  # noqa: E402

KIND = config


def uber_pdf(start="6 Apr 2026", end="13 Apr 2026") -> bytes:
    """A PDF carrying an Uber weekly statement's headline, so the period reader
    has real text to read. The pipeline labels it 2026-04-13, the Monday, D35.
    The live phone app row for this week holds 2026-04-12, the Sunday, written
    before D35 and left as it is."""
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Weekly Statement")
    page.insert_text((72, 90), f"{start} 4 am - {end} 4 am")
    return doc.tobytes()


class FakeClassifier:
    """Answers by filename. A name it does not know is a receipt."""

    name = "fake_classifier"

    def __init__(self, answers=None, unavailable=None):
        self.answers = answers or {}
        self.unavailable = unavailable
        self.calls = []

    def classify(self, data, filename):
        self.calls.append(filename)
        if self.unavailable:
            raise ClassifierUnavailable(self.unavailable)
        answer = self.answers.get(filename, Classification(kind=config.KIND_RECEIPT))
        return answer if isinstance(answer, Classification) else Classification(**answer)


def bank():
    return Classification(kind=config.KIND_BANK_STATEMENT, reply="{}")


def other():
    return Classification(kind=config.KIND_OTHER_ATTACHMENT, reply="{}")


def uber():
    return Classification(kind=config.KIND_APP_STATEMENT, platform="uber", reply="{}")


def table(name):
    repo = Repository()
    try:
        return rows(repo, f"SELECT * FROM {name}")
    finally:
        repo.close()


def exchange_items():
    """Every published Attachment item, by document id."""
    folder = attachments.exchange_dir()
    if not folder.exists():
        return {}
    return {p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in folder.glob("*.json")}


def top_level_items():
    folder = Path(config.INTELLIBOOKS_PUBLISH_DIR)
    return sorted(p.name for p in folder.glob("*.json")) if folder.exists() else []


#: The fixture's own templates for the three Attachment folders, D6,
#: live_paths.TEMP_CLIENT_FOLDERS, keyed by the folder names these tests used
#: under the old IntelliBooks\ parent so the assertions below read unchanged.
ATTACHMENT_FOLDERS = {
    "App Statements": ("Test Source", "Platform"),
    "Bank Statements": ("Test Source", "Bank"),
    "Other Attachments": ("Test Source", "Other"),
}


def client_files(folder_name):
    root = config.CLIENTS_ROOT.joinpath("Test Client", *ATTACHMENT_FOLDERS[folder_name])
    if not root.exists():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


class StageOneTestCase(unittest.TestCase):
    """One temp practice, one email client, and a classifier to set per test."""

    def setUp(self):
        self.env = TempEnvironment()
        self.env.__enter__()
        self.addCleanup(self.env.__exit__, None, None, None)
        with_email_client(self)
        self.extractor = RecordingExtractor(extraction_result())
        self.routes = Routes(self.extractor)
        self.use(FakeClassifier())

    def use(self, fake):
        self.classifier = fake
        patcher = patch.object(classification, "get_classifier", lambda: fake)
        patcher.start()
        self.addCleanup(patcher.stop)

    def drive(self, route, name, data=b"a document"):
        if route == "email":
            self.routes.email_attachment(names=(name,), data=data)
        elif route == "embedded":
            self.routes.embedded_image(names=(name,), data=data)
        else:
            self.routes.inbox_file(name, "phone", data=data)


ROUTES = ("email", "embedded", "folder")


class EachOutcomeOverEachRouteTest(StageOneTestCase):
    """Four outcomes, three arrival routes. One generated test per pair, below
    the class, so each gets its own temp practice."""

    def check_receipt(self, route):
        self.drive(route, "till.pdf")
        self.assertEqual(self.extractor.calls, 1)
        self.assertEqual(len(table("receipts")), 1)
        self.assertEqual(table("attachments"), [])
        self.assertEqual(table("statements"), [])
        self.assertEqual(exchange_items(), {})

    def check_bank(self, route):
        self.use(FakeClassifier({"barclays.pdf": bank()}))
        self.drive(route, "barclays.pdf")
        self.assertEqual(self.extractor.calls, 0, "it reached the extractor")
        self.assertEqual(table("receipts"), [])
        row, = table("attachments")
        self.assertEqual(row["kind"], config.KIND_BANK_STATEMENT)
        self.assertEqual(row["needs_review"], 0)
        self.assertEqual(client_files("Bank Statements"), ["barclays.pdf"])
        item = exchange_items()[row["attachment_id"]]
        self.assertEqual(item["kind"], config.KIND_BANK_STATEMENT)
        # Relative to the client folder from 2026-11-29, D5, and the fixture's
        # bank_statements template, D6.
        self.assertEqual(item["client_copy"], r"Test Source\Bank\barclays.pdf")
        self.assertFalse(item["needs_review"])
        self.assertTrue(Path(row["file_path"]).is_file(), "no archive copy")
        self.assertTrue(str(row["file_path"]).startswith(str(config.FILES_DIR)))

    def check_other(self, route):
        self.use(FakeClassifier({"mileage.pdf": other()}))
        self.drive(route, "mileage.pdf")
        self.assertEqual(self.extractor.calls, 0)
        row, = table("attachments")
        self.assertEqual(row["kind"], config.KIND_OTHER_ATTACHMENT)
        self.assertEqual(client_files("Other Attachments"), ["mileage.pdf"])

    def check_uber(self, route):
        """Monday, D35, Paul's decision of 2026-12-01: 6 to 13 April is
        2026-04-13. ~~Sunday, Paul's decision of 2026-11-27: 2026-04-12.~~"""
        self.use(FakeClassifier({"weekly.pdf": uber()}))
        self.drive(route, "weekly.pdf", data=uber_pdf())
        self.assertEqual(self.extractor.calls, 0)
        self.assertEqual(table("attachments"), [])
        row, = table("statements")
        self.assertEqual((row["platform"], row["week_ending"]), ("uber", "2026-04-13"))
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13.pdf"])
        item = exchange_items()[row["statement_id"]]
        self.assertEqual(item["kind"], config.KIND_APP_STATEMENT)
        self.assertEqual(item["week_ending"], "2026-04-13")


for _outcome in ("receipt", "bank", "other", "uber"):
    for _route in ROUTES:
        setattr(EachOutcomeOverEachRouteTest, f"test_{_outcome}_by_{_route}",
                (lambda o, r: lambda self: getattr(self, f"check_{o}")(r))(_outcome, _route))


class AppStatementsMarkedForReviewTest(StageOneTestCase):

    def test_one_whose_week_ending_cannot_be_read_is_still_an_app_statement(self):
        self.use(FakeClassifier({"weekly.jpg": uber()}))
        self.drive("email", "weekly.jpg", data=b"a photo of a statement")
        row, = table("attachments")
        self.assertEqual(row["kind"], config.KIND_APP_STATEMENT)
        self.assertEqual(row["platform"], "uber")
        self.assertIsNone(row["week_ending"])
        self.assertEqual(row["needs_review"], 1)
        self.assertEqual(table("statements"), [])
        self.assertEqual(self.routes.only_landing(), "INBOX.Needs Review")

    def test_a_bolt_statement_is_marked_for_review_with_its_platform(self):
        self.use(FakeClassifier({"bolt.pdf": Classification(
            kind=config.KIND_APP_STATEMENT, platform="bolt")}))
        self.drive("email", "bolt.pdf", data=uber_pdf())
        row, = table("attachments")
        self.assertEqual((row["kind"], row["platform"]), (config.KIND_APP_STATEMENT, "bolt"))
        self.assertEqual(json.loads(row["review_reasons"]), [attachments.NOT_UBER_WEEK])

    def test_a_freenow_statement_is_marked_for_review_too(self):
        self.use(FakeClassifier({"fn.pdf": Classification(
            kind=config.KIND_APP_STATEMENT, platform="freenow")}))
        self.drive("email", "fn.pdf", data=uber_pdf())
        row, = table("attachments")
        self.assertEqual(row["needs_review"], 1)


class UnplaceableTest(unittest.TestCase):
    """Decision eight: an Other Attachment marked for review, no fifth kind."""

    def test_a_reply_that_is_not_json(self):
        result = parse_reply("I think this is a receipt")
        self.assertEqual(result.kind, config.KIND_OTHER_ATTACHMENT)
        self.assertTrue(result.review_reasons)

    def test_a_kind_that_is_not_one_of_the_four(self):
        result = parse_reply('{"kind": "payslip"}')
        self.assertEqual(result.kind, config.KIND_OTHER_ATTACHMENT)
        self.assertTrue(result.review_reasons)

    def test_a_fenced_reply_is_read(self):
        result = parse_reply('```json\n{"kind": "bank_statement", "platform": null}\n```')
        self.assertEqual(result.kind, config.KIND_BANK_STATEMENT)
        self.assertEqual(result.review_reasons, [])

    def test_an_app_statement_with_no_platform_is_marked(self):
        result = parse_reply('{"kind": "app_statement", "platform": "lyft"}')
        self.assertEqual(result.kind, config.KIND_APP_STATEMENT)
        self.assertIsNone(result.platform)
        self.assertTrue(result.review_reasons)


class UnplaceableThroughAPollTest(StageOneTestCase):

    def test_it_reaches_the_documents_tab_marked_and_not_the_extractor(self):
        self.use(FakeClassifier({"odd.pdf": parse_reply("no idea")}))
        self.drive("email", "odd.pdf")
        row, = table("attachments")
        self.assertEqual((row["kind"], row["needs_review"]),
                         (config.KIND_OTHER_ATTACHMENT, 1))
        self.assertEqual(self.extractor.calls, 0)
        self.assertEqual(self.routes.only_landing(), "INBOX.Needs Review")


class TheMailFolderTest(StageOneTestCase):
    """INBOX.Attachments ranks just above Processed Receipts, Paul's answer of
    2026-11-26, and an Attachment marked for review is Needs Review."""

    def test_a_receipt_and_a_bank_statement_go_to_attachments(self):
        self.use(FakeClassifier({"barclays.pdf": bank()}))
        self.routes.email_attachment(names=("till.pdf", "barclays.pdf"),
                                     data=[b"receipt bytes", b"statement bytes"])
        self.assertEqual(self.routes.only_landing(), "INBOX.Attachments")

    def test_an_email_of_attachments_alone_goes_to_attachments(self):
        self.use(FakeClassifier({"barclays.pdf": bank()}))
        self.drive("email", "barclays.pdf")
        self.assertEqual(self.routes.only_landing(), "INBOX.Attachments")

    def test_an_attachment_marked_for_review_outranks_a_good_receipt(self):
        self.use(FakeClassifier({"weekly.jpg": uber()}))
        self.routes.email_attachment(names=("till.pdf", "weekly.jpg"),
                                     data=[b"receipt bytes", b"photo bytes"])
        self.assertEqual(self.routes.only_landing(), "INBOX.Needs Review")


class DuplicatesTest(StageOneTestCase):

    def test_a_bank_statement_emailed_twice_is_one_row(self):
        self.use(FakeClassifier({"barclays.pdf": bank()}))
        self.routes.email_attachment(message_id="first", names=("barclays.pdf",))
        self.routes.email_attachment(message_id="second", names=("barclays.pdf",))
        self.assertEqual(len(table("attachments")), 1)
        self.assertEqual(self.classifier.calls, ["barclays.pdf"],
                         "the duplicate was classified, which is a paid call")

    def test_an_uber_statement_sent_twice_is_one_row(self):
        self.use(FakeClassifier({"weekly.pdf": uber()}))
        # Built once: PyMuPDF stamps each PDF it writes, so two calls are two
        # different documents and would rightly be two rows.
        pdf = uber_pdf()
        self.routes.email_attachment(message_id="first", names=("weekly.pdf",), data=pdf)
        self.routes.email_attachment(message_id="second", names=("weekly.pdf",), data=pdf)
        self.assertEqual(len(table("statements")), 1)

    def two_downloads_of_one_uber_week(self, route):
        """D21a of `2026-11-29_NOTE_client_folder_structure.md`, Paul, 2026-11-30:
        a different file for a week already filed replaces the first, on every
        arrival route. `uber_pdf()` twice is two different files for one week."""
        self.use(FakeClassifier({"weekly.pdf": uber(), "weekly2.pdf": uber()}))
        first, second = uber_pdf(), uber_pdf()
        self.assertNotEqual(first, second)
        if route == "email":
            self.routes.email_attachment(message_id="first", names=("weekly.pdf",),
                                         data=first)
        else:
            self.drive(route, "weekly.pdf", data=first)
        (kept,) = table("statements")
        if route == "email":
            self.routes.email_attachment(message_id="second", names=("weekly2.pdf",),
                                         data=second)
        else:
            self.drive(route, "weekly2.pdf", data=second)
        (row,) = table("statements")
        self.assertEqual(row["statement_id"], kept["statement_id"])
        self.assertEqual(Path(row["file_path"]).read_bytes(), second)
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-04-13.pdf"])

    def test_two_downloads_of_one_uber_week_by_email_are_one_row(self):
        self.two_downloads_of_one_uber_week("email")

    def test_two_downloads_of_one_uber_week_by_the_folder_are_one_row(self):
        self.two_downloads_of_one_uber_week("folder")

    def test_an_emailed_week_already_held_as_a_monday_replaces_it(self):
        """D35 with D21a. The week of 28 Sept to 5 Oct 2026 is already filed
        under 2026-10-05, the Monday, as Import Uber Weeks and the backfill of
        2026-11-30 file it. The same week arriving by email replaces that row's
        file rather than filing a second row and an `Uber_2026-10-04.pdf`."""
        inbox = config.RECEIPT_INBOX_ROOT / "CLIENT001"
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / "held.pdf").write_bytes(b"%PDF-1.4 the week as first filed")
        (inbox / "held.json").write_text(json.dumps({
            "type": "statement", "platform": "uber", "week_ending": "2026-10-05",
            "client_id": "CLIENT001", "source": "phone"}), encoding="utf-8")
        self.routes._run()
        (kept,) = table("statements")
        self.assertEqual(kept["week_ending"], "2026-10-05")

        self.use(FakeClassifier({"weekly.pdf": uber()}))
        emailed = uber_pdf("28 Sept 2026", "5 Oct 2026")
        self.routes.email_attachment(message_id="emailed", names=("weekly.pdf",),
                                     data=emailed)
        (row,) = table("statements")
        self.assertEqual(row["statement_id"], kept["statement_id"])
        self.assertEqual(row["week_ending"], "2026-10-05")
        self.assertEqual(Path(row["file_path"]).read_bytes(), emailed)
        self.assertEqual(client_files("App Statements"),
                         ["2026-27/Uber/Uber_2026-10-05.pdf"])


class WhenTheClassifierCannotAnswerTest(StageOneTestCase):
    """Paul's decision of 2026-11-27: the document waits where it is, and the
    status file and run.log say how many are waiting."""

    def setUp(self):
        super().setUp()
        self.use(FakeClassifier(unavailable="ANTHROPIC_API_KEY is not set"))

    def status(self):
        return json.loads(config.PIPELINE_STATUS_PATH.read_text(encoding="utf-8"))

    def last_run(self):
        lines = config.RUNS_LOG.read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1])

    def test_an_email_stays_in_inbox_and_nothing_is_written(self):
        self.drive("email", "till.pdf")
        self.assertEqual(self.routes.moved_to, [], "the email was moved")
        self.assertEqual(self.extractor.calls, 0)
        self.assertEqual(table("receipts"), [])
        self.assertEqual(table("attachments"), [])
        self.assertEqual(table("processed_attachments"), [])

    def test_an_embedded_image_email_stays_in_inbox(self):
        self.drive("embedded", "photo.jpg")
        self.assertEqual(self.routes.moved_to, [])
        self.assertEqual(table("receipts"), [])

    def test_an_inbox_file_stays_where_it_is(self):
        original = self.routes.inbox_file("till.pdf", "phone")
        self.assertTrue(original.is_file(), "the inbox file moved")
        self.assertTrue(original.with_suffix(".json").is_file())
        self.assertEqual(table("receipts"), [])

    def test_the_status_file_and_the_run_say_how_many_are_waiting(self):
        self.routes.email_attachment(names=("a.pdf", "b.pdf"), data=[b"a", b"b"])
        error = self.status()["last_error"]
        self.assertIn("2 document(s) waiting", error)
        self.assertIn("ANTHROPIC_API_KEY", error)
        self.assertEqual(self.last_run()["documents_waiting"], 2)

    def test_an_email_whose_one_document_waits_is_not_half_processed(self):
        """A first document classified and a second not: nothing of the email
        is written, so it is not ranked on duplicates next poll."""
        class SecondFails(FakeClassifier):
            def classify(self, data, filename):
                if filename == "second.pdf":
                    raise ClassifierUnavailable("down")
                return super().classify(data, filename)

        self.use(SecondFails())
        self.routes.email_attachment(names=("first.pdf", "second.pdf"), data=[b"1", b"2"])
        self.assertEqual(table("receipts"), [])
        self.assertEqual(self.routes.moved_to, [])


class ConversionsTest(unittest.TestCase):
    """TIFF and BMP become PNG, Paul's decision of 2026-11-27; a PDF is cut to
    its first page."""

    def test_a_bmp_is_sent_as_png(self):
        pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 4, 4), False)
        png = pixmap.tobytes("png")
        block = classification.content_block(png, "scan.png")
        self.assertEqual(block["source"]["media_type"], "image/png")
        with patch.object(classification, "_to_png", lambda data: png) as _:
            block = classification.content_block(b"BM...", "scan.bmp")
        self.assertEqual((block["type"], block["source"]["media_type"]), ("image", "image/png"))

    def test_a_real_bmp_converts(self):
        import struct
        row = b"\x00\x00\xff" * 2 + b"\x00\x00"
        data = b"".join([row, row])
        bmp = (b"BM" + struct.pack("<IHHI", 54 + len(data), 0, 0, 54)
               + struct.pack("<IiiHHIIiiII", 40, 2, 2, 1, 24, 0, len(data), 2835, 2835, 0, 0)
               + data)
        block = classification.content_block(bmp, "scan.BMP")
        self.assertEqual(block["source"]["media_type"], "image/png")

    def test_a_pdf_is_cut_to_its_first_page(self):
        import base64
        doc = pymupdf.open()
        for _ in range(3):
            doc.new_page()
        block = classification.content_block(doc.tobytes(), "statement.pdf")
        sent = pymupdf.open(stream=base64.b64decode(block["source"]["data"]), filetype="pdf")
        self.assertEqual(sent.page_count, 1)


class _Status(Exception):
    def __init__(self, code):
        super().__init__(f"status {code}")
        self.status_code = code


class FakeMessages:
    """Stands in for `client.messages`. **Never a real call.**

    `create()` binds its keywords to the installed SDK's own
    `Messages.create` signature before anything else, so a keyword the real
    SDK would refuse raises `TypeError` here too. 2026-11-30: without this,
    `temperature=0` passed every test for eleven weeks while every real call
    failed. `anthropic` is imported for the signature only; nothing in it is
    instantiated or called. It is whatever version is installed, which is the
    one that runs live. The shape inside `messages` is not checked."""

    from inspect import signature as _signature
    from anthropic.resources.messages import Messages as _Messages
    REAL_CREATE = _signature(_Messages.create)
    del _signature, _Messages

    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0

    def create(self, **kwargs):
        # `None` stands in for `self`, the real method's first parameter.
        self.REAL_CREATE.bind(None, **kwargs)
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return types.SimpleNamespace(
            content=[types.SimpleNamespace(text=outcome)],
            usage=types.SimpleNamespace(input_tokens=1500, output_tokens=12))


def haiku(*outcomes):
    messages = FakeMessages(outcomes)
    client = types.SimpleNamespace(messages=messages)
    return HaikuClassifier("key", client=client, sleep=lambda s: None), messages


class TheStubIsHeldToTheRealSignatureTest(unittest.TestCase):
    """`PROMPT_claude_code_2026-11-30_classifier_stub_signature_guard.md`.

    `temperature=0` sat on the Haiku call from 2026-09-12 to 2026-11-30 and the
    installed `anthropic` never accepted it, so every real call raised
    `TypeError`. The suite passed throughout because `FakeMessages.create()`
    took any keyword. It now refuses what the real one refuses."""

    def call(self, **extra):
        return FakeMessages(['{"kind": "receipt", "platform": null}']).create(
            model="m", max_tokens=10, messages=[], **extra)

    def test_a_keyword_the_real_sdk_refuses_is_refused(self):
        with self.assertRaises(TypeError) as caught:
            self.call(temperature=0)
        self.assertIn("temperature", str(caught.exception))

    def test_a_keyword_the_real_sdk_takes_is_taken(self):
        self.assertTrue(self.call(system="be brief").content)

    def test_it_is_the_installed_signature_and_not_a_list(self):
        """Whatever `anthropic` is installed is what runs live,
        `requirements.txt` asking only `>=2.14.0`."""
        import inspect
        from anthropic.resources.messages import Messages
        self.assertEqual(FakeMessages.REAL_CREATE, inspect.signature(Messages.create))


class TheCallTest(unittest.TestCase):
    """HaikuClassifier with a fake client. Never a real one."""

    def test_no_key_means_unavailable_and_no_call(self):
        with self.assertRaises(ClassifierUnavailable):
            HaikuClassifier(None).classify(b"x", "a.png")

    def test_an_answer_carries_its_token_counts(self):
        c, _ = haiku('{"kind": "bank_statement", "platform": null}')
        result = c.classify(b"x", "a.png")
        self.assertEqual((result.kind, result.input_tokens, result.output_tokens),
                         (config.KIND_BANK_STATEMENT, 1500, 12))

    def test_a_refused_key_is_unavailable_at_once(self):
        c, messages = haiku(_Status(401))
        with self.assertRaises(ClassifierUnavailable):
            c.classify(b"x", "a.png")
        self.assertEqual(messages.calls, 1)

    def test_a_refused_document_is_an_other_attachment_for_review(self):
        c, _ = haiku(_Status(400))
        result = c.classify(b"x", "a.png")
        self.assertEqual(result.kind, config.KIND_OTHER_ATTACHMENT)
        self.assertTrue(result.review_reasons)

    def test_a_failing_service_is_retried_then_unavailable(self):
        c, messages = haiku(_Status(500), _Status(500), _Status(500))
        with self.assertRaises(ClassifierUnavailable):
            c.classify(b"x", "a.png")
        self.assertEqual(messages.calls, classification.ATTEMPTS)

    def test_a_blip_that_clears_is_answered(self):
        c, _ = haiku(_Status(529), '{"kind": "receipt", "platform": null}')
        self.assertTrue(c.classify(b"x", "a.png").is_receipt)

    def test_the_poll_classifier_stops_asking_after_one_failure(self):
        c, messages = haiku(_Status(401))
        poll = classification.PollClassifier(c)
        for _ in range(3):
            with self.assertRaises(ClassifierUnavailable):
                poll.classify(b"x", "a.png")
        self.assertEqual(messages.calls, 1)


class ThePeriodReaderTest(unittest.TestCase):

    def test_the_headline_gives_the_monday(self):
        """D35, Paul, 2026-12-01. ~~The Sunday, 2026-04-12, his decision of
        2026-11-27.~~"""
        period = uber_period("Weekly Statement\n6 Apr 2026 4 am - 13 Apr 2026 4 am")
        self.assertEqual(period, ("2026-04-06", "2026-04-13"))
        self.assertEqual(week_ending_for(period), "2026-04-13")

    def test_sept_with_a_t_gives_the_printed_monday(self):
        """The brief's own case, and the month spelled as Uber prints it."""
        period = uber_period("Weekly Statement\n28 Sept 2026 4 am - 5 Oct 2026 4 am")
        self.assertEqual(period, ("2026-09-28", "2026-10-05"))
        self.assertEqual(week_ending_for(period), "2026-10-05")

    def test_the_balance_lines_are_the_fallback(self):
        text = ("Starting balance at Mon 22 Dec, 04:00 ...\n"
                "Ending balance at Mon 29 Dec, 04:00 ... 2025")
        self.assertEqual(week_ending_for(uber_period(text)), "2025-12-29")

    def test_a_period_not_one_week_gives_none(self):
        self.assertIsNone(week_ending_for(("2026-04-01", "2026-04-13")))


def note(document_id, **fields):
    body = {"schema": 1, "action": config.CHANGE_KIND_ACTION, "document_id": document_id,
            "resolved_at": "2026-11-27T10:00:00Z"}
    body.update(fields)
    return body


class NotesTestCase(StageOneTestCase):

    def write_note(self, body, name=None):
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = config.RESOLUTIONS_DIR / (name or f"{body['document_id']}_1.json")
        path.write_text(json.dumps(body), encoding="utf-8")
        return path

    def poll(self):
        self.routes._run()

    def failed_notes(self):
        folder = config.RESOLUTIONS_DIR / "failed"
        return sorted(p.name for p in folder.glob("*")) if folder.exists() else []

    def arrive_bank(self):
        self.use(FakeClassifier({"barclays.pdf": bank()}))
        self.drive("email", "barclays.pdf")
        return table("attachments")[0]["attachment_id"]


class ChangeKindTest(NotesTestCase):

    def test_bank_to_other_moves_the_copy_and_republishes(self):
        doc = self.arrive_bank()
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT))
        self.poll()
        row, = table("attachments")
        self.assertEqual(row["kind"], config.KIND_OTHER_ATTACHMENT)
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertEqual(client_files("Other Attachments"), ["barclays.pdf"])
        self.assertEqual(exchange_items()[doc]["kind"], config.KIND_OTHER_ATTACHMENT)
        self.assertEqual(self.failed_notes(), [])

    def test_to_app_statement_moves_it_to_the_statements_table(self):
        doc = self.arrive_bank()
        self.write_note(note(doc, kind=config.KIND_APP_STATEMENT, platform="uber",
                             week_ending="2026-04-12"))
        self.poll()
        self.assertEqual(table("attachments"), [])
        row, = table("statements")
        self.assertEqual((row["statement_id"], row["week_ending"]), (doc, "2026-04-12"))
        self.assertEqual(client_files("App Statements"), ["2026-27/Uber/Uber_2026-04-12.pdf"])
        self.assertEqual(client_files("Bank Statements"), [])

    def test_from_app_statement_moves_it_back(self):
        self.use(FakeClassifier({"weekly.pdf": uber()}))
        self.drive("email", "weekly.pdf", data=uber_pdf())
        doc = table("statements")[0]["statement_id"]
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT))
        self.poll()
        self.assertEqual(table("statements"), [])
        row, = table("attachments")
        self.assertEqual((row["attachment_id"], row["kind"]), (doc, config.KIND_BANK_STATEMENT))
        self.assertEqual(client_files("App Statements"), [])
        self.assertEqual(client_files("Bank Statements"), ["weekly.pdf"])

    def test_supplying_a_pending_app_statements_week_ending_files_it(self):
        self.use(FakeClassifier({"weekly.jpg": uber()}))
        self.drive("email", "weekly.jpg", data=b"photo")
        doc = table("attachments")[0]["attachment_id"]
        self.write_note(note(doc, kind=config.KIND_APP_STATEMENT, platform="uber",
                             week_ending="2026-04-12"))
        self.poll()
        self.assertEqual(table("attachments"), [])
        self.assertEqual(table("statements")[0]["week_ending"], "2026-04-12")
        self.assertFalse(exchange_items()[doc]["needs_review"])

    def test_an_app_statement_needs_its_platform_and_week_ending(self):
        doc = self.arrive_bank()
        self.write_note(note(doc, kind=config.KIND_APP_STATEMENT, platform="uber"))
        self.poll()
        self.assertEqual(len(self.failed_notes()), 2, "the note was applied")
        self.assertEqual(table("attachments")[0]["kind"], config.KIND_BANK_STATEMENT)

    def test_to_receipt_makes_a_receipt_and_reads_it(self):
        doc = self.arrive_bank()
        archive = table("attachments")[0]["file_path"]
        self.write_note(note(doc, kind=config.KIND_RECEIPT))
        self.poll()
        self.assertEqual(table("attachments"), [])
        receipt, = table("receipts")
        self.assertEqual((receipt["receipt_id"], receipt["file_path"]), (doc, archive))
        self.assertEqual(self.extractor.calls, 1)
        self.assertEqual(exchange_items()[doc]["kind"], config.KIND_RECEIPT)
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertTrue(Path(archive).is_file(), "the archive copy went")

    def test_the_same_note_twice_changes_nothing_the_second_time(self):
        doc = self.arrive_bank()
        body = note(doc, kind=config.KIND_OTHER_ATTACHMENT)
        self.write_note(body, "a.json")
        self.poll()
        self.write_note(body, "b.json")
        self.poll()
        self.assertEqual(self.failed_notes(), [])
        events = [e for e in Repository().list_attachment_events(doc, "kind_changed")]
        self.assertEqual(len(events), 1)

    def test_an_older_note_after_a_newer_one_is_refused(self):
        doc = self.arrive_bank()
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT,
                             resolved_at="2026-11-27T11:00:00Z"), "a.json")
        self.poll()
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT,
                             resolved_at="2026-11-27T10:00:00Z"), "b.json")
        self.poll()
        self.assertEqual(table("attachments")[0]["kind"], config.KIND_OTHER_ATTACHMENT)
        self.assertTrue(self.failed_notes())


class ReceiptToAttachmentTest(NotesTestCase):
    """Paul's decision of 2026-11-27: from the Receipts tab."""

    def test_a_receipt_becomes_an_attachment_under_the_same_id(self):
        self.drive("email", "till.pdf")
        receipt, = table("receipts")
        doc = receipt["receipt_id"]
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT))
        self.poll()
        receipt, = table("receipts")
        self.assertEqual(receipt["status"], config.RECLASSIFIED_STATUS)
        row, = table("attachments")
        self.assertEqual((row["attachment_id"], row["kind"]), (doc, config.KIND_BANK_STATEMENT))
        item = exchange_items()[doc]
        self.assertTrue(item["replaces_receipt"])
        self.assertEqual(client_files("Bank Statements"), ["till.pdf"])
        self.assertEqual(self.failed_notes(), [])

    def test_its_client_folder_copy_moves_rather_than_doubling(self):
        self.drive("email", "till.pdf")
        doc = table("receipts")[0]["receipt_id"]
        # D6, 2026-11-29: the fixture's receipts template, live_paths.TEMP_CLIENT_FOLDERS.
        receipts_dir = (config.CLIENTS_ROOT / "Test Client" / "Test Source" /
                        "2026-27" / "Receipt Copies")
        receipts_dir.mkdir(parents=True, exist_ok=True)
        copy = receipts_dir / "2026-04-01_apcoa-parking_12.00.pdf"
        copy.write_bytes(b"the receipt's copy")
        repo = Repository()
        repo._conn.execute("UPDATE receipts SET filed_path = ? WHERE receipt_id = ?",
                           (str(copy), doc))
        repo._conn.commit()
        repo.close()
        self.write_note(note(doc, kind=config.KIND_OTHER_ATTACHMENT))
        self.poll()
        self.assertFalse(copy.exists(), "the receipt's copy was left behind")
        self.assertEqual(client_files("Other Attachments"), ["till.pdf"])
        self.assertIsNone(table("receipts")[0]["filed_path"])

    def test_a_discarded_receipt_is_refused(self):
        self.drive("email", "till.pdf")
        doc = table("receipts")[0]["receipt_id"]
        repo = Repository()
        repo.update_receipt_status(doc, "discarded")
        repo.close()
        self.write_note(note(doc, kind=config.KIND_BANK_STATEMENT))
        self.poll()
        self.assertEqual(table("attachments"), [])
        self.assertTrue(self.failed_notes())


class DeleteTest(NotesTestCase):
    """Paul's decision of 2026-11-27: the row and the client folder copy go,
    and the archive copy stays."""

    def delete_note(self, doc, resolved_at="2026-11-27T10:00:00Z"):
        return {"schema": 1, "action": config.ATTACHMENT_DELETED_ACTION,
                "document_id": doc, "resolved_at": resolved_at}

    def test_the_row_and_the_copy_go_and_the_archive_stays(self):
        doc = self.arrive_bank()
        archive = Path(table("attachments")[0]["file_path"])
        self.write_note(self.delete_note(doc))
        self.poll()
        self.assertEqual(table("attachments"), [])
        self.assertEqual(client_files("Bank Statements"), [])
        self.assertTrue(archive.is_file())
        self.assertEqual(self.failed_notes(), [])
        events = Repository().list_attachment_events(doc, "deleted")
        self.assertEqual(len(events), 1)
        self.assertEqual(json.loads(events[0]["detail_json"])["before"]["kind"],
                         config.KIND_BANK_STATEMENT)

    def test_an_app_statement_in_the_statements_table_is_deleted_too(self):
        self.use(FakeClassifier({"weekly.pdf": uber()}))
        self.drive("email", "weekly.pdf", data=uber_pdf())
        doc = table("statements")[0]["statement_id"]
        self.write_note(self.delete_note(doc))
        self.poll()
        self.assertEqual(table("statements"), [])
        self.assertEqual(client_files("App Statements"), [])

    def test_the_same_delete_twice_is_applied_once(self):
        doc = self.arrive_bank()
        self.write_note(self.delete_note(doc), "a.json")
        self.poll()
        self.write_note(self.delete_note(doc), "b.json")
        self.poll()
        self.assertEqual(self.failed_notes(), [])

    def test_a_resend_after_a_delete_is_let_in(self):
        doc = self.arrive_bank()
        self.write_note(self.delete_note(doc))
        self.poll()
        self.routes.email_attachment(message_id="again", names=("barclays.pdf",))
        self.assertEqual(len(table("attachments")), 1)

    # --- 2026-11-30, PROMPT_claude_code_2026-11-30_deleted_document_item.md ---
    # A delete was applied and nothing was published, so the row stayed on the
    # Documents tab for ever. The item now says the document is gone.

    def test_a_delete_publishes_an_item_saying_the_document_is_gone(self):
        doc = self.arrive_bank()
        before = exchange_items()[doc]
        self.assertIs(before["removed"], False)
        archive = table("attachments")[0]["file_path"]
        self.write_note(self.delete_note(doc))
        self.poll()
        item = exchange_items()[doc]
        self.assertIs(item["removed"], True)
        # What Desktop finds the row by, and what tells it the client.
        self.assertEqual((item["document_id"], item["client_id"]),
                         (doc, before["client_id"]))
        # The row as it was, except the client folder copy, which has gone.
        self.assertEqual(item["kind"], config.KIND_BANK_STATEMENT)
        self.assertIsNone(item["client_copy"])
        self.assertIsNotNone(before["client_copy"])
        # The archive copy is kept, so its address is still true.
        self.assertTrue(Path(archive).is_file())
        self.assertEqual(item["archive_path"], before["archive_path"])

    def test_the_removal_is_recorded_as_a_publish(self):
        doc = self.arrive_bank()
        self.write_note(self.delete_note(doc))
        self.poll()
        landed = [e for e in Repository().list_publish_events(doc)
                  if e["outcome"] == "published"]
        self.assertEqual(len(landed), 2)

    def test_the_removal_logs_why_it_republished(self):
        doc = self.arrive_bank()
        self.write_note(self.delete_note(doc))
        with self.assertLogs("worker.publish", level="INFO") as log:
            self.poll()
        self.assertFalse([m for m in log.output if m.startswith("WARNING")], log.output)
        self.assertTrue(any(doc in m and "republished: the document was removed" in m
                            for m in log.output), log.output)

    def test_the_same_delete_twice_publishes_once(self):
        doc = self.arrive_bank()
        self.write_note(self.delete_note(doc), "a.json")
        self.poll()
        self.write_note(self.delete_note(doc), "b.json")
        self.poll()
        landed = [e for e in Repository().list_publish_events(doc)
                  if e["outcome"] == "published"]
        self.assertEqual(len(landed), 2)

    def test_a_delete_that_is_not_applied_publishes_nothing(self):
        self.write_note(self.delete_note("no-such-document"))
        self.poll()
        self.assertNotIn("no-such-document", exchange_items())
        self.assertTrue(self.failed_notes())

    def test_a_document_made_a_receipt_says_removed_and_keeps_kind_receipt(self):
        """~~The brief: do not change that route.~~ **Paul, 2026-11-30: one
        signal.** The row leaves the tab, so `removed` is true, and `kind`
        `receipt` stays as the record of what it became."""
        doc = self.arrive_bank()
        self.write_note(note(doc, kind=config.KIND_RECEIPT))
        self.poll()
        item = exchange_items()[doc]
        self.assertEqual(item["kind"], config.KIND_RECEIPT)
        self.assertIs(item["removed"], True)


class TheExchangeFolderTest(StageOneTestCase):
    """Paul's instruction of 2026-11-27. An Attachment item lands in
    `Intellibills\\Incoming\\Attachments\\` and never at the top level of
    `Incoming\\`, which IntelliBooks Desktop takes as a receipt."""

    def test_every_kind_lands_in_the_subfolder_and_nothing_at_the_top(self):
        self.use(FakeClassifier({"b.pdf": bank(), "o.pdf": other(), "w.pdf": uber(),
                                 "w.jpg": uber()}))
        self.routes.email_attachment(names=("b.pdf", "o.pdf", "w.pdf", "w.jpg"),
                                     data=[b"b", b"o", uber_pdf(), b"photo"])
        self.assertEqual(len(exchange_items()), 4)
        self.assertEqual(top_level_items(), [],
                         "an Attachment item reached the top level of Incoming, "
                         "where IntelliBooks Desktop drains it as a receipt")

    def test_a_folder_route_app_statement_lands_in_the_subfolder(self):
        inbox = config.RECEIPT_INBOX_ROOT / "CLIENT001"
        inbox.mkdir(parents=True, exist_ok=True)
        (inbox / "stmt.pdf").write_bytes(b"statement")
        (inbox / "stmt.json").write_text(json.dumps({
            "type": "statement", "platform": "uber", "week_ending": "2026-04-12",
            "client_id": "CLIENT001", "source": "phone"}), encoding="utf-8")
        self.routes._run()
        self.assertEqual(len(exchange_items()), 1)
        self.assertEqual(top_level_items(), [])

    def test_a_receipt_still_lands_at_the_top_level(self):
        """The other half, so the test above cannot pass by publishing nothing
        at the top level at all."""
        self.drive("email", "till.pdf")
        self.assertEqual(len(top_level_items()), 1)
        self.assertEqual(exchange_items(), {})


class TheRetryClassifiesFirstTest(StageOneTestCase):
    """Paul's answer of 2026-11-26: an older failed receipt that is a
    non-receipt becomes an Attachment and is never extracted again."""

    def seed_failed(self):
        repo = Repository()
        archive = self.env.path / "old_statement.pdf"
        archive.write_bytes(b"an old bank statement")
        self.env.seed(repo, "r-old", status="failed", pipeline_version="old-version",
                      raw_response="{}")
        repo._conn.execute("UPDATE receipts SET file_path = ?, filename = ? "
                           "WHERE receipt_id = 'r-old'", (str(archive), "old_statement.pdf"))
        repo._conn.commit()
        repo.close()

    def test_a_non_receipt_is_reclassified_and_not_extracted(self):
        self.seed_failed()
        self.use(FakeClassifier({"old_statement.pdf": bank()}))
        self.routes._run()
        self.assertEqual(self.extractor.calls, 0)
        receipt, = table("receipts")
        self.assertEqual(receipt["status"], config.RECLASSIFIED_STATUS)
        row, = table("attachments")
        self.assertEqual((row["attachment_id"], row["kind"]), ("r-old", config.KIND_BANK_STATEMENT))
        self.assertTrue(exchange_items()["r-old"]["replaces_receipt"])

    def test_a_receipt_is_retried_as_before(self):
        self.seed_failed()
        self.routes._run()
        self.assertEqual(self.extractor.calls, 1)
        self.assertEqual(table("attachments"), [])

    def test_it_waits_and_writes_nothing_when_the_classifier_cannot_answer(self):
        self.seed_failed()
        self.use(FakeClassifier(unavailable="down"))
        self.routes._run()
        self.assertEqual(self.extractor.calls, 0)
        self.assertEqual(table("receipts")[0]["status"], "failed")
        self.assertEqual(len(table("extractions")), 1, "an extraction row was written")


class TheExtractorIsNotReachedForANonReceiptGuard(unittest.TestCase):
    """A source guard, read off `app.py`'s syntax tree.

    In each function that extracts on arrival or on retry, a classification
    comes before the extraction. `_change_to_receipt()` is the one extracting
    function with no classification, because a person has said it is a receipt.
    """

    def test_every_extracting_function_classifies_first(self):
        import ast

        tree = ast.parse(Path(__file__).resolve().parent.parent.joinpath("app.py")
                         .read_text(encoding="utf-8"))
        owners = {}
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef):
                continue
            calls = [n for n in ast.walk(function) if isinstance(n, ast.Call)]
            extracts = sorted(n.lineno for n in calls
                              if ast.unparse(n.func) == "extract_with_transient_retry")
            classifies = sorted(n.lineno for n in calls
                                if ast.unparse(n.func).endswith(".classify")
                                or ast.unparse(n.func) == "_classify_email_documents")
            if extracts:
                owners[function.name] = (extracts, classifies)
        # Nested functions are walked inside their parent as well, so the
        # parent's lists include them; `to_receipt` is the nested one.
        self.assertEqual(sorted(owners),
                         ["_change_to_receipt", "_retry_failed_receipts", "process_once",
                          "to_receipt"])
        for name in ("_retry_failed_receipts", "process_once"):
            extracts, classifies = owners[name]
            with self.subTest(function=name):
                self.assertTrue(classifies, f"{name} extracts and never classifies")
                self.assertLess(min(classifies), min(extracts))
        _extracts, classifies = owners["process_once"]
        self.assertEqual(len(classifies), 3,
                         "process_once classifies on three routes: embedded, folder, email")


if __name__ == "__main__":
    unittest.main()
