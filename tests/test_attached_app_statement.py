r"""An attached Uber statement files as an App Statement, not as a receipt. D10.

`PROMPT_claude_code_2026-11-29_uber_statement_files_as_an_app_statement.md`,
sections 1 to 3, and D10 of `2026-11-29_NOTE_client_folder_structure.md`.

**The fault.** `uberAttachStatement()` in IntelliBooks Desktop hands the PDF to
the Attach Doc route, whose message carried no kind, so the pipeline wrote a
`receipts` row with status `bank_attachment` and filed the copy at Post as a
receipt. The parser's runner wrote a second copy. D10: Intellibills writes one
copy, as an App Statement.

**Three halves here, all the pipeline's.** `parse_attached_message()` accepts
`kind`, `platform` and `week_ending`; `record_attached_document()` hands a kinded
document to `record_attachment()`; and the `attached` note that arrives at Post
for a document filed that way is applied and logged rather than failed.

**`bank_attachment` is a `receipts` status meaning attached to a bank line. It
is not the document kind `bank_statement`.** The two are one word apart.
"""

import json
import logging
import sys
import types
import unittest
from contextlib import contextmanager
from pathlib import Path

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

import config  # noqa: E402

from resolution_fixtures import (  # noqa: E402
    RecordingExtractor,
    Routes,
    TempEnvironment,
    extraction_result,
    rows,
)
from worker import attached, client_copy  # noqa: E402
from worker.database.repository import Repository  # noqa: E402
from worker.filing import client_subfolder, determine_tax_year  # noqa: E402
from worker.resolution.service import ATTACHED_ACTION  # noqa: E402
from worker.storage.store import compute_hash  # noqa: E402

STATEMENT = b"%PDF-1.4 an Uber weekly statement, week ending 2026-10-05"
RECEIPT_ID = "3d0b6c2e-5a41-4f8e-9b7d-2e6a1c9f4b50"
TRANSACTION_ID = "txn-uber-1005"
WEEK_ENDING = "2026-10-05"


@contextmanager
def trigger(value):
    """The firm's client copy trigger for one test. A local copy, for the reason
    `tests/test_attached_document.py` gives: importing a test module from
    another makes pytest collect it twice."""
    saved = config.CLIENT_COPY_TRIGGER
    config.CLIENT_COPY_TRIGGER = value
    try:
        yield
    finally:
        config.CLIENT_COPY_TRIGGER = saved


class Capture(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)

    def __enter__(self):
        self.loggers = [logging.getLogger(n) for n in
                        ("worker.attached", "worker.attachments",
                         "worker.resolution.service", "app")]
        self._saved = [(lg, lg.level) for lg in self.loggers]
        for lg in self.loggers:
            lg.addHandler(self)
            lg.setLevel(logging.DEBUG)
        return self

    def __exit__(self, *exc):
        for lg, level in self._saved:
            lg.removeHandler(self)
            lg.setLevel(level)
        return False

    def messages(self, level):
        return [r.getMessage() for r in self.records if r.levelno == level]


def message(**overrides):
    """The Attach Doc message as `uberAttachStatement()` will send it, D10's
    change 1: today's fields plus kind, platform and week ending."""
    payload = {
        "schema": 1,
        "action": attached.ATTACH_ACTION,
        "receipt_id": RECEIPT_ID,
        "client_id": "CLIENT001",
        "transaction_id": TRANSACTION_ID,
        "transaction_date": "2026-10-06",
        "transaction_description": "UBER BV PAYOUT",
        "transaction_amount": 974.10,
        "filename": "uber-weekly-statement-2026-09-28-to-2026-10-05.pdf",
        "attached_by": "desktop",
        "attached_at": "2026-11-30T10:00:00.000Z",
        "kind": config.KIND_APP_STATEMENT,
        "platform": "uber",
        "week_ending": WEEK_ENDING,
    }
    payload.update(overrides)
    return {k: v for k, v in payload.items() if v is not ...}


def everything_under(root: Path):
    if not root.exists():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


# ---------------------------------------------------------------------------
# Section 1: parse_attached_message()
# ---------------------------------------------------------------------------


class TheMessageCarriesAKindTest(unittest.TestCase):
    """The three new fields, optional, and as strict as the rest of the parser."""

    def parse(self, **overrides):
        return attached.parse_attached_message(message(**overrides))

    def refused(self, **overrides):
        with self.assertRaises(attached.AttachedMessageError) as caught:
            self.parse(**overrides)
        return str(caught.exception)

    def test_a_message_with_none_of_the_three_still_parses(self):
        """Every message in flight today, and the Desktop half may ship after
        this one."""
        parsed = self.parse(kind=..., platform=..., week_ending=...)
        self.assertIsNone(parsed.kind)
        self.assertIsNone(parsed.platform)
        self.assertIsNone(parsed.week_ending)

    def test_an_app_statement_carries_all_three(self):
        parsed = self.parse()
        self.assertEqual((parsed.kind, parsed.platform, parsed.week_ending),
                         (config.KIND_APP_STATEMENT, "uber", WEEK_ENDING))

    def test_the_other_two_attachment_kinds_need_no_platform_or_week(self):
        for kind in (config.KIND_BANK_STATEMENT, config.KIND_OTHER_ATTACHMENT):
            with self.subTest(kind=kind):
                parsed = self.parse(kind=kind, platform=..., week_ending=...)
                self.assertEqual(parsed.kind, kind)
                self.assertIsNone(parsed.platform)
                self.assertIsNone(parsed.week_ending)

    def test_a_kind_this_pipeline_does_not_define_is_refused(self):
        for kind in ("invoice", "App Statement", "", 7, ["app_statement"]):
            with self.subTest(kind=kind):
                self.refused(kind=kind)

    def test_a_null_kind_is_an_absent_kind(self):
        """JSON `null` is what a browser writes for a field it holds no value
        for, so it reads as no kind and the message takes today's route."""
        parsed = self.parse(kind=None, platform=None, week_ending=None)
        self.assertIsNone(parsed.kind)

    def test_receipt_is_refused_as_a_kind(self):
        """The receipt route is the message with no kind, so `receipt` would be
        a second way of saying the same thing, and `record_attachment()` refuses
        it in any case."""
        # Without a platform or week, so `kind` is the only thing wrong. With
        # them, the platform check refused it instead and a mutation letting
        # `receipt` through survived, 2026-11-30.
        self.assertIn("'kind' must be one of", self.refused(
            kind=config.KIND_RECEIPT, platform=..., week_ending=...))

    def test_an_app_statement_without_a_platform_or_a_week_is_refused(self):
        self.assertIn("platform", self.refused(platform=...))
        self.assertIn("week_ending", self.refused(week_ending=...))

    def test_a_platform_outside_the_list_is_refused(self):
        for platform in ("Uber", "lyft", "", 1):
            with self.subTest(platform=platform):
                self.refused(platform=platform)

    def test_the_week_ending_is_held_to_the_transaction_dates_rules(self):
        """It names a tax year folder, so `2026-4-1` would file a statement
        where nobody would look; `0026-10-05` is a real calendar date."""
        for week in ("2026-10-5", "05/10/2026", "2026-02-31", "0026-10-05", "1999-12-31"):
            with self.subTest(week_ending=week):
                self.assertIn("week_ending", self.refused(week_ending=week))

    def test_a_platform_or_week_with_no_app_statement_is_refused(self):
        """A platform with no kind is a Desktop half that meant a statement and
        did not say so. Taken as it came, it would file as a receipt, which is
        the fault this change exists to remove."""
        self.refused(kind=...)
        self.refused(kind=..., platform=...)
        self.refused(kind=config.KIND_BANK_STATEMENT)
        self.refused(kind=config.KIND_OTHER_ATTACHMENT, platform=...)


# ---------------------------------------------------------------------------
# Section 2: record_attached_document(), driven through a real poll
# ---------------------------------------------------------------------------


class PollTestCase(unittest.TestCase):
    def hand_over(self, payload=None, data=STATEMENT, name=None):
        payload = message() if payload is None else payload
        config.ATTACHED_DIR.mkdir(parents=True, exist_ok=True)
        path = config.ATTACHED_DIR / (name or f"{payload['transaction_id']}_1764496800000.json")
        path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
        (config.ATTACHED_DIR / payload["filename"]).write_bytes(data)
        return path

    def poll(self):
        client_copy._reset_post_warning()
        Routes(RecordingExtractor(extraction_result()))._run()

    def table(self, sql, params=()):
        repo = Repository()
        try:
            return rows(repo, sql, params)
        finally:
            repo.close()

    def names_in(self, sub):
        base = config.ATTACHED_DIR / sub
        return sorted(p.name for p in base.iterdir()) if base.is_dir() else []

    def statements_folder(self, week=WEEK_ENDING, platform="uber"):
        return client_subfolder("Test Client", config.FOLDER_APP_STATEMENTS,
                                tax_year=determine_tax_year(week), platform=platform)

    def receipts_folder_files(self):
        receipts = client_subfolder("Test Client", config.FOLDER_RECEIPTS,
                                    tax_year=determine_tax_year(WEEK_ENDING))
        return everything_under(receipts)

    def write_attached_note(self, receipt_id=RECEIPT_ID,
                            resolved_at="2026-11-30T11:00:00.000Z"):
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = config.RESOLUTIONS_DIR / f"{receipt_id}_1764500400000.json"
        path.write_text(json.dumps({
            "schema": 1, "receipt_id": receipt_id, "client_id": "CLIENT001",
            "action": ATTACHED_ACTION, "resolved_by": "desktop",
            "resolved_at": resolved_at}, indent=1), encoding="utf-8")
        return path

    def resolution_names(self, sub):
        base = config.RESOLUTIONS_DIR / sub
        return sorted(p.name for p in base.iterdir()) if base.is_dir() else []


class AKindedDocumentIsAnAttachmentTest(PollTestCase):

    def test_an_app_statement_is_a_statements_row_and_not_a_receipt(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over()
            self.poll()

            self.assertEqual(self.table("SELECT * FROM receipts"), [],
                             "a kinded document wrote a receipts row")
            statements = self.table("SELECT * FROM statements")
            self.assertEqual(len(statements), 1, statements)
            row = statements[0]
            # The id Desktop minted, so the transaction's docId names the row.
            self.assertEqual(row["statement_id"], RECEIPT_ID)
            self.assertEqual((row["client_id"], row["platform"], row["week_ending"]),
                             ("CLIENT001", "uber", WEEK_ENDING))
            self.assertEqual(row["source"], attached.ATTACHED_ROW_SOURCE)
            self.assertEqual(row["status"], "filed")
            self.assertEqual(row["file_hash"], compute_hash(STATEMENT))
            self.assertTrue(Path(row["file_path"]).is_relative_to(config.FILES_DIR))
            self.assertEqual(Path(row["file_path"]).read_bytes(), STATEMENT)

    def test_the_copy_is_written_on_arrival_as_an_app_statement(self):
        """D10's first accepted consequence: the copy is written when the
        statement is attached, not at Post, and on every trigger, because
        `worker\\attachments.py` never reads F16."""
        for value in (config.CLIENT_COPY_AT_POST, config.CLIENT_COPY_ON_PUBLISH,
                      config.CLIENT_COPY_NEVER):
            with self.subTest(trigger=value), TempEnvironment(), trigger(value):
                self.hand_over()
                self.poll()

                expected = self.statements_folder() / f"Uber_{WEEK_ENDING}.pdf"
                self.assertEqual(expected.read_bytes(), STATEMENT)
                (row,) = self.table("SELECT filed_path FROM statements")
                self.assertEqual(Path(row["filed_path"]), expected)
                self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1,
                                 everything_under(config.CLIENTS_ROOT))
                self.assertEqual(self.receipts_folder_files(), [])

    def test_both_files_move_to_processed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            path = self.hand_over()
            self.poll()
            self.assertEqual(self.names_in("processed"),
                             sorted([path.name, message()["filename"]]))
            self.assertEqual(self.names_in("failed"), [])

    def test_delivered_twice_it_is_one_row_and_one_copy(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(name="a_1.json")
            self.poll()
            self.hand_over(name="a_2.json")
            self.poll()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 1)
            self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1)
            self.assertEqual(len(everything_under(config.FILES_DIR)), 1)
            self.assertEqual(self.names_in("failed"), [])

    def test_a_bank_statement_files_as_a_bank_statement(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            payload = message(kind=config.KIND_BANK_STATEMENT, platform=...,
                              week_ending=..., filename="hsbc-october.pdf")
            self.hand_over(payload)
            self.poll()
            self.assertEqual(self.table("SELECT * FROM receipts"), [])
            (row,) = self.table("SELECT * FROM attachments")
            self.assertEqual((row["attachment_id"], row["kind"]),
                             (RECEIPT_ID, config.KIND_BANK_STATEMENT))
            folder = client_subfolder("Test Client", config.FOLDER_BANK_STATEMENTS)
            self.assertEqual(Path(row["filed_path"]), folder / "hsbc-october.pdf")

    def test_a_message_with_no_kind_keeps_todays_route_exactly(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(kind=..., platform=..., week_ending=...))
            self.poll()
            (row,) = self.table("SELECT * FROM receipts")
            self.assertEqual(row["status"], config.BANK_ATTACHMENT_STATUS)
            self.assertEqual(self.table("SELECT * FROM statements"), [])
            self.assertEqual(self.table("SELECT * FROM attachments"), [])
            self.assertEqual(everything_under(config.CLIENTS_ROOT), [])


FIRST_ID = "0b3d6f1a-2c4e-4d5f-8a6b-7c8d9e0f1a2b"
CLEARER = b"%PDF-1.4 the same Uber week, downloaded again and clearer"


def events(document_id, act):
    repo = Repository()
    try:
        return [json.loads(e["detail_json"])
                for e in repo.list_attachment_events(document_id, act)]
    finally:
        repo.close()


class TheSameBytesAreRefusedTest(PollTestCase):
    """Section 4's premise is that a filed week is refused rather than filed a
    second time. **Nothing on the attach route checked a hash before this
    change**, so these two are the checks every other caller of
    `record_attachment()` makes first, in the same order: app.py's email plan
    asks `find_blocker_by_hash()` and then `find_document_by_hash()`.

    ~~test_bytes_already_an_app_statement_are_refused~~ **D21c, Paul,
    2026-11-30: logged, and the id pointed at the document already filed.**
    The test that said refused is replaced by `TheSameBytesArePointedTest`."""

    def test_bytes_already_a_bank_attachment_receipt_are_refused(self):
        """The 14 Shaun Brzyski statements are `bank_attachment` receipts today.
        `config.HASH_DUPLICATE_STATUSES` holds that status for exactly this:
        filed against a posted transaction, nothing to retry."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(receipt_id="0b3d6f1a-2c4e-4d5f-8a6b-7c8d9e0f1a2b",
                                   transaction_id="txn-first", kind=...,
                                   platform=..., week_ending=...))
            self.poll()
            self.hand_over()
            self.poll()
            self.assertEqual(self.table("SELECT * FROM statements"), [])
            self.assertEqual(everything_under(config.CLIENTS_ROOT), [])
            # Still loud: D21c reaches a document already filed, not a receipt.
            failed = self.names_in("failed")
            self.assertEqual(len([n for n in failed if n.endswith(".error.txt")]), 1, failed)
            self.assertEqual(events(RECEIPT_ID, "pointed"), [])

    def test_the_same_bytes_for_another_client_are_not_refused(self):
        """10f.18: a hash check is scoped to the client."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            config.CLIENTS_BY_ID["CLIENT002"] = dict(
                config.CLIENTS_BY_ID["CLIENT001"], client_id="CLIENT002",
                client_folder_name="Other Client")
            self.hand_over(message(receipt_id="0b3d6f1a-2c4e-4d5f-8a6b-7c8d9e0f1a2b",
                                   client_id="CLIENT002", transaction_id="txn-other"))
            self.poll()
            self.hand_over()
            self.poll()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 2)


class TheSameBytesArePointedTest(PollTestCase):
    """D21c of `2026-11-29_NOTE_client_folder_structure.md`, Paul, 2026-11-30.

    The same PDF attached twice, byte for byte. Desktop minted the second id and
    put it on the bank line before the pipeline saw the message, so the id is
    pointed at the document already filed, the refusal is logged, and the
    `attached` note at Post is answered."""

    def attach_twice(self):
        self.hand_over(message(receipt_id=FIRST_ID, transaction_id="txn-first"))
        self.poll()
        with Capture() as log:
            second = self.hand_over()
            self.poll()
        return second, log

    def test_no_second_copy_and_nothing_in_failed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            second, log = self.attach_twice()

            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["statement_id"], FIRST_ID)
            self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1)
            self.assertEqual(len(everything_under(config.FILES_DIR)), 1,
                             "the same bytes were archived a second time")
            self.assertEqual(self.names_in("failed"), [])
            self.assertIn(second.name, self.names_in("processed"))
            self.assertEqual(log.messages(logging.ERROR), [])

    def test_it_is_logged_and_not_quiet(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            _second, log = self.attach_twice()
            self.assertTrue(any(RECEIPT_ID in m and FIRST_ID in m
                                for m in log.messages(logging.WARNING)),
                            log.messages(logging.WARNING))

    def test_the_id_points_at_the_document_already_filed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_twice()
            (pointer,) = events(RECEIPT_ID, "pointed")
            self.assertEqual((pointer["document_id"], pointer["reason"]),
                             (FIRST_ID, "same_bytes"))

    def test_the_note_at_post_for_the_second_id_is_answered(self):
        """The reason for D21c: without it the note failed as `not_found`."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_twice()
            note = self.write_attached_note(receipt_id=RECEIPT_ID)
            with Capture() as log:
                self.poll()
            self.assertEqual(self.resolution_names("processed"), [note.name])
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertTrue(any(RECEIPT_ID in m and FIRST_ID in m
                                for m in log.messages(logging.INFO)),
                            log.messages(logging.INFO))
            self.assertEqual(self.table("SELECT * FROM receipts"), [])

    def test_delivered_again_it_writes_no_second_pointer(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_twice()
            self.hand_over(name="again_1.json")
            self.poll()
            self.assertEqual(len(events(RECEIPT_ID, "pointed")), 1)
            self.assertEqual(self.names_in("failed"), [])


class ASecondFileForTheWeekReplacesTheFirstTest(PollTestCase):
    """D21a of `2026-11-29_NOTE_client_folder_structure.md`, Paul, 2026-11-30.

    A different file for a client, platform and week that already has a
    `statements` row. The row keeps its id and is pointed at the new file, the
    earlier client folder copy goes, and the archive keeps both."""

    def attach_both(self):
        self.hand_over(message(receipt_id=FIRST_ID, transaction_id="txn-first"))
        self.poll()
        with Capture() as log:
            second = self.hand_over(message(filename="uber-clearer-copy.pdf"),
                                    data=CLEARER)
            self.poll()
        return second, log

    def test_one_row_keeping_its_id_and_holding_the_newer_file(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["statement_id"], FIRST_ID)
            self.assertEqual(row["file_hash"], compute_hash(CLEARER))
            self.assertEqual(Path(row["file_path"]).read_bytes(), CLEARER)
            self.assertEqual((row["platform"], row["week_ending"], row["status"]),
                             ("uber", WEEK_ENDING, "filed"))

    def test_one_client_folder_copy_under_the_plain_name_and_two_in_the_archive(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            plain = self.statements_folder() / f"Uber_{WEEK_ENDING}.pdf"
            self.assertEqual(everything_under(config.CLIENTS_ROOT),
                             [plain.relative_to(config.CLIENTS_ROOT).as_posix()])
            self.assertEqual(plain.read_bytes(), CLEARER)
            (row,) = self.table("SELECT filed_path FROM statements")
            self.assertEqual(Path(row["filed_path"]), plain)
            archived = sorted((config.FILES_DIR / p).read_bytes()
                              for p in everything_under(config.FILES_DIR))
            self.assertEqual(archived, sorted([STATEMENT, CLEARER]))

    def test_it_is_not_a_failure(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            second, log = self.attach_both()
            self.assertEqual(self.names_in("failed"), [])
            self.assertIn(second.name, self.names_in("processed"))
            self.assertEqual(log.messages(logging.ERROR), [])
            self.assertEqual(log.messages(logging.WARNING), [])
            self.assertTrue(any(m.startswith("App Statement replaced") and FIRST_ID in m
                                for m in log.messages(logging.INFO)),
                            log.messages(logging.INFO))

    def test_the_trail_names_both_files(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            (replaced,) = events(FIRST_ID, "replaced")
            self.assertEqual(replaced["replaced_by"], RECEIPT_ID)
            self.assertEqual(replaced["before"]["file_hash"], compute_hash(STATEMENT))
            self.assertTrue(Path(replaced["before"]["file_path"]).is_file())
            (pointer,) = events(RECEIPT_ID, "pointed")
            self.assertEqual((pointer["document_id"], pointer["reason"]),
                             (FIRST_ID, "replaced"))

    def test_the_document_reads_back_as_the_newer_file(self):
        from worker import attachments
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            repo = Repository()
            try:
                found = attachments.find_document(repo, FIRST_ID)
                via = attachments.resolve_document(repo, RECEIPT_ID)
            finally:
                repo.close()
            self.assertEqual(found["filename"], "uber-clearer-copy.pdf")
            self.assertEqual(via["attachment_id"], FIRST_ID)

    def test_both_bank_lines_notes_at_post_are_answered(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            first = self.write_attached_note(receipt_id=FIRST_ID)
            second = self.write_attached_note(receipt_id=RECEIPT_ID)
            self.poll()
            self.assertEqual(self.resolution_names("processed"),
                             sorted([first.name, second.name]))
            self.assertEqual(self.resolution_names("failed"), [])

    def test_a_third_file_replaces_the_second(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_both()
            third = b"%PDF-1.4 a third copy of that week"
            self.hand_over(message(receipt_id="9f8e7d6c-5b4a-4392-8170-6f5e4d3c2b1a",
                                   transaction_id="txn-third",
                                   filename="uber-third.pdf"), data=third)
            self.poll()
            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["file_hash"], compute_hash(third))
            self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1)
            self.assertEqual(len(everything_under(config.FILES_DIR)), 3)
            newest = events(FIRST_ID, "replaced")[-1]
            self.assertNotIn("before", newest["before"]["recorded"])

    def test_a_different_week_is_not_a_replacement(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(receipt_id=FIRST_ID, transaction_id="txn-first"))
            self.poll()
            self.hand_over(message(week_ending="2026-10-12"), data=CLEARER)
            self.poll()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 2)
            self.assertEqual(events(FIRST_ID, "replaced"), [])

    def test_the_inbox_route_replaces_too(self):
        """Paul's decision says both routes. The capture app's statement
        sidecar is the inbox route's App Statement."""
        def drop(name, data):
            inbox = config.RECEIPT_INBOX_ROOT / "CLIENT001"
            inbox.mkdir(parents=True, exist_ok=True)
            (inbox / name).write_bytes(data)
            (inbox / name).with_suffix(".json").write_text(json.dumps({
                "client_id": "CLIENT001", "source": "desktop", "type": "statement",
                "platform": "uber", "week_ending": WEEK_ENDING}), encoding="utf-8")
            self.poll()

        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            drop("first.pdf", STATEMENT)
            (first,) = self.table("SELECT statement_id FROM statements")
            drop("second.pdf", CLEARER)
            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["statement_id"], first["statement_id"])
            self.assertEqual(row["file_hash"], compute_hash(CLEARER))
            plain = self.statements_folder() / f"Uber_{WEEK_ENDING}.pdf"
            self.assertEqual(everything_under(self.statements_folder()), [plain.name])
            self.assertEqual(plain.read_bytes(), CLEARER)

    def test_without_the_flag_a_statement_files_beside(self):
        """`record_attachment()` with `replace_same_week` left at its default
        files beside, as `-2`. ~~The two routes that convert an existing
        receipt leave `replace_same_week` False~~ **From D28 no production
        caller leaves it False**, `EveryCallerSaysWhetherItReplacesTest`; this
        holds what the default itself does, and
        `tests/test_attach_pointer_and_replace.py` holds the conversions."""
        from worker import attachments
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(receipt_id=FIRST_ID, transaction_id="txn-first"))
            self.poll()
            archive = config.FILES_DIR / "elsewhere.pdf"
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(CLEARER)
            repo = Repository()
            try:
                attachments.record_attachment(
                    repo, document_id=RECEIPT_ID, kind=config.KIND_APP_STATEMENT,
                    client_id="CLIENT001",
                    firm_id=config.CLIENTS_BY_ID["CLIENT001"]["firm_id"], source="email",
                    message_id="m", filename="x.pdf", file_hash=compute_hash(CLEARER),
                    file_path=archive, platform="uber", week_ending=WEEK_ENDING)
            finally:
                repo.close()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 2)
            self.assertEqual(sorted(everything_under(self.statements_folder())),
                             [f"Uber_{WEEK_ENDING}-2.pdf", f"Uber_{WEEK_ENDING}.pdf"])


class EveryCallerSaysWhetherItReplacesTest(unittest.TestCase):
    """D21a over the set of callers, not one route at a time. Enumerated from
    the syntax tree, so a seventh caller of `record_attachment()` goes red and
    has to be considered. ~~an arrival replaces, a receipt converted into a
    document does not~~ **From D28, Paul, 2026-11-30: every caller replaces**,
    the two that convert a receipt included."""

    def test_the_set(self):
        import ast
        root = Path(__file__).resolve().parent.parent
        found = []
        for path in [root / "app.py", *sorted((root / "worker").rglob("*.py"))]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for func in ast.walk(tree):
                if not isinstance(func, ast.FunctionDef):
                    continue
                for call in ast.walk(func):
                    if (isinstance(call, ast.Call)
                            and getattr(call.func, "attr", getattr(call.func, "id", None))
                            == "record_attachment"):
                        value = next((k.value.value for k in call.keywords
                                      if k.arg == "replace_same_week"), None)
                        found.append((path.name, func.name, value))
        self.assertEqual(sorted(found, key=str), sorted([
            ("app.py", "_record_email_attachment", True),
            ("app.py", "process_once", True),
            ("app.py", "process_once", True),
            ("attached.py", "_record_kinded_document", True),
            # None until D28, 2026-11-30.
            ("attachments.py", "reclassify_failed_receipt", True),
            ("attachments.py", "_receipt_to_attachment", True),
        ], key=str), found)


# ---------------------------------------------------------------------------
# Section 3: the `attached` note that arrives at Post
# ---------------------------------------------------------------------------


class TheNoteAtPostTest(PollTestCase):

    def test_a_note_for_a_document_filed_as_a_statement_is_applied(self):
        """Before this change it went to `failed\\` as `not_found`, "no receipt
        matched this id", logged at ERROR. Nothing is left to do: the copy was
        written on arrival."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over()
            self.poll()
            note = self.write_attached_note()
            with Capture() as log:
                self.poll()

            self.assertEqual(self.resolution_names("processed"), [note.name])
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertEqual(log.messages(logging.ERROR), [])
            self.assertTrue(any(RECEIPT_ID in m and "statement" in m
                                for m in log.messages(logging.INFO)),
                            log.messages(logging.INFO))
            self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1)
            self.assertEqual(self.receipts_folder_files(), [])
            self.assertEqual(self.table("SELECT * FROM receipts"), [])

    def test_a_note_for_an_id_nobody_holds_is_still_not_found(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.write_attached_note()
            self.poll()
            self.assertEqual(len(self.resolution_names("failed")), 2)  # note and reason

    def test_a_receipt_that_shares_its_id_with_a_statement_is_not_copied_again(self):
        """The shape section 4's backfill writes: a `bank_attachment` receipt
        whose client folder copy Paul removed, and a `statements` row under the
        same id naming the kept copy. A second Post of that transaction would
        otherwise write the receipt-style copy back into `Receipts\\`, because
        the receipt's `filed_path` is empty and the copy gate lets
        `bank_attachment` through, which is the duplicate D10 removes."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(kind=..., platform=..., week_ending=...))
            self.poll()
            repo = Repository()
            try:
                receipt = repo.get_receipt(RECEIPT_ID)
                kept = self.statements_folder() / f"Uber_{WEEK_ENDING}.pdf"
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_bytes(STATEMENT)
                repo.save_statement(
                    statement_id=RECEIPT_ID, client_id="CLIENT001", platform="uber",
                    week_ending=WEEK_ENDING, source=receipt["source"],
                    file_hash=receipt["file_hash"], file_path=receipt["file_path"],
                    filed_path=kept)
            finally:
                repo.close()
            note = self.write_attached_note()
            self.poll()

            self.assertEqual(self.resolution_names("processed"), [note.name])
            self.assertEqual(self.receipts_folder_files(), [])
            self.assertEqual(everything_under(config.CLIENTS_ROOT),
                             [kept.relative_to(config.CLIENTS_ROOT).as_posix()])


if __name__ == "__main__":
    unittest.main()
