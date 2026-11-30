r"""D25, D26, D28 and D29 of `2026-11-29_NOTE_client_folder_structure.md`.

`PROMPT_claude_code_2026-11-30_attach_pointer_and_replace.md`, Paul's decisions
of 2026-11-30, following flags F1, F3, F4 and F5 of
`2026-11-30_REPORT_claude_code_platform_statement_duplicates.md`.

- **D25.** The same document attached with no kind to more than one bank line
  is one `receipts` row, one archive copy and one client folder copy. The later
  ids are pointed at the first record and their `attached` notes are answered
  through the pointer.
- **D26.** A republish after a replacement logs one INFO line saying the file
  was replaced, not the auto-retry WARNING. Every other republish keeps that
  WARNING word for word.
- **D28.** A change of kind into an App Statement for a week already filed
  replaces that week's file under the row already filed.
- **D29.** A `discarded` note for an id that names a document, its own or
  through a pointer, discards that document.

**`bank_attachment` is a `receipts` status meaning attached to a bank line. It
is not the document kind `bank_statement`.**
"""

import ast
import json
import logging
import sys
import types
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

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
from worker import app_statement_period, attached, attachments, client_copy, publish  # noqa: E402
from worker.database.repository import Repository  # noqa: E402
from worker.filing import client_subfolder, determine_tax_year  # noqa: E402
from worker.resolution.service import ATTACHED_ACTION  # noqa: E402
from worker.storage.store import compute_hash  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

SCHEDULE = b"%PDF-1.4 an insurance instalment schedule, twelve monthly payments"
STATEMENT = b"%PDF-1.4 an Uber weekly statement, week ending 2026-10-05"
CLEARER = b"%PDF-1.4 the same Uber week, downloaded again and clearer"
OTHER = b"%PDF-1.4 something else entirely"

FIRST_ID = "0b3d6f1a-2c4e-4d5f-8a6b-7c8d9e0f1a2b"
SECOND_ID = "3d0b6c2e-5a41-4f8e-9b7d-2e6a1c9f4b50"
THIRD_ID = "9f8e7d6c-5b4a-4392-8170-6f5e4d3c2b1a"
WEEK = "2026-10-05"
LATER_WEEK = "2026-10-12"


@contextmanager
def trigger(value):
    """A local copy, for the reason `tests/test_attached_document.py` gives:
    importing a test module from another makes pytest collect it twice."""
    saved = config.CLIENT_COPY_TRIGGER
    config.CLIENT_COPY_TRIGGER = value
    try:
        yield
    finally:
        config.CLIENT_COPY_TRIGGER = saved


class Capture(logging.Handler):
    """Every logger this work writes through, `worker.publish` included.

    **`worker.publish` is the one the D21a tests did not listen to**, which is
    why `test_it_is_not_a_failure` there passed while every replacement logged
    the auto-retry WARNING, flag F1."""

    NAMES = ("worker.attached", "worker.attachments", "worker.publish",
             "worker.resolution.service", "app")

    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.records = []

    def emit(self, record):
        self.records.append(record)

    def __enter__(self):
        self._saved = []
        for name in self.NAMES:
            lg = logging.getLogger(name)
            self._saved.append((lg, lg.level))
            lg.addHandler(self)
            lg.setLevel(logging.DEBUG)
        return self

    def __exit__(self, *exc):
        for lg, level in self._saved:
            lg.removeHandler(self)
            lg.setLevel(level)
        return False

    def messages(self, level, logger=None):
        return [r.getMessage() for r in self.records
                if r.levelno == level and (logger is None or r.name == logger)]


def message(receipt_id, transaction_id, filename, **extra):
    """The Attach Doc message. With no `kind`, today's receipt-shaped route."""
    payload = {
        "schema": 1, "action": attached.ATTACH_ACTION, "receipt_id": receipt_id,
        "client_id": "CLIENT001", "transaction_id": transaction_id,
        "transaction_date": "2026-10-06", "transaction_description": "ACME INSURANCE DD",
        "transaction_amount": -42.50, "filename": filename, "attached_by": "desktop",
        "attached_at": "2026-11-30T10:00:00.000Z",
    }
    payload.update(extra)
    return payload


def statement_message(receipt_id, transaction_id, filename, week=WEEK, **extra):
    return message(receipt_id, transaction_id, filename, kind=config.KIND_APP_STATEMENT,
                   platform="uber", week_ending=week, **extra)


def everything_under(root: Path):
    if not root.exists():
        return []
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def events(document_id, act):
    repo = Repository()
    try:
        return [json.loads(e["detail_json"])
                for e in repo.list_attachment_events(document_id, act)]
    finally:
        repo.close()


class PollTestCase(unittest.TestCase):
    _note_seq = 0

    def hand_over(self, payload, data, name=None):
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

    def names_in(self, base: Path, sub: str):
        folder = base / sub
        return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []

    def note(self, payload, key):
        """Notes are applied oldest first by filename, so each is numbered."""
        PollTestCase._note_seq += 1
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        path = config.RESOLUTIONS_DIR / f"{key}_{1764500400000 + PollTestCase._note_seq}.json"
        path.write_text(json.dumps(payload, indent=1), encoding="utf-8")
        return path

    def attached_note(self, receipt_id, resolved_at="2026-11-30T11:00:00.000Z"):
        return self.note({"schema": 1, "receipt_id": receipt_id, "client_id": "CLIENT001",
                          "action": ATTACHED_ACTION, "resolved_by": "desktop",
                          "resolved_at": resolved_at}, receipt_id)

    def discarded_note(self, receipt_id, delete_client_copy=False,
                       resolved_at="2026-11-30T12:00:00.000Z"):
        return self.note({"schema": 1, "receipt_id": receipt_id, "client_id": "CLIENT001",
                          "action": "discarded", "resolved_by": "desktop",
                          "resolved_at": resolved_at,
                          "reason": "Uber week import undone in IntelliBooks Desktop",
                          "delete_client_copy": delete_client_copy}, receipt_id)

    def change_kind_note(self, document_id, kind, platform=None, week=None,
                         resolved_at="2026-11-30T13:00:00.000Z"):
        return self.note({"schema": 1, "action": config.CHANGE_KIND_ACTION,
                          "document_id": document_id, "kind": kind, "platform": platform,
                          "week_ending": week, "resolved_at": resolved_at}, document_id)

    def resolution_names(self, sub):
        return self.names_in(config.RESOLUTIONS_DIR, sub)

    def statements_folder(self, week=WEEK):
        return client_subfolder("Test Client", config.FOLDER_APP_STATEMENTS,
                                tax_year=determine_tax_year(week), platform="uber")

    def receipts_folder(self):
        return client_subfolder("Test Client", config.FOLDER_RECEIPTS,
                                tax_year=determine_tax_year("2026-10-06"))


# ---------------------------------------------------------------------------
# D25. The same document attached to more than one transaction
# ---------------------------------------------------------------------------


class OneScheduleOnTwelveDirectDebitsTest(PollTestCase):
    """Paul's instalment schedule: one PDF, attached with no kind to several
    bank lines. Before this, each attach wrote its own `receipts` row, its own
    archive copy and at Post its own client folder copy."""

    def attach(self, receipt_id, transaction_id, data=SCHEDULE, client="CLIENT001"):
        self.hand_over(message(receipt_id, transaction_id, "acme-schedule.pdf",
                               client_id=client), data)
        self.poll()

    def attach_three(self):
        self.attach(FIRST_ID, "txn-jan")
        with Capture() as log:
            self.attach(SECOND_ID, "txn-feb")
            self.attach(THIRD_ID, "txn-mar")
        return log

    def test_one_receipts_row_and_one_archive_copy(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_three()
            receipts = self.table("SELECT receipt_id, status FROM receipts")
            self.assertEqual(receipts, [{"receipt_id": FIRST_ID,
                                         "status": config.BANK_ATTACHMENT_STATUS}])
            self.assertEqual(len(everything_under(config.FILES_DIR)), 1,
                             everything_under(config.FILES_DIR))

    def test_nothing_in_failed_and_both_files_in_processed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            log = self.attach_three()
            self.assertEqual(self.names_in(config.ATTACHED_DIR, "failed"), [])
            processed = self.names_in(config.ATTACHED_DIR, "processed")
            self.assertIn("txn-feb_1764496800000.json", processed)
            self.assertIn("txn-mar_1764496800000.json", processed)
            self.assertEqual(log.messages(logging.ERROR), [])
            # Normal work, not a mistake, so not a WARNING either.
            self.assertEqual(log.messages(logging.WARNING), [])

    def test_each_later_id_points_at_the_first_record(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            log = self.attach_three()
            for later in (SECOND_ID, THIRD_ID):
                with self.subTest(id=later):
                    (pointer,) = events(later, attachments.ACT_POINTED)
                    self.assertEqual((pointer["document_id"], pointer["reason"]),
                                     (FIRST_ID, attachments.POINTED_SAME_BYTES))
                    self.assertTrue(any(later in m and FIRST_ID in m
                                        for m in log.messages(logging.INFO)),
                                    log.messages(logging.INFO))
            self.assertEqual(events(FIRST_ID, attachments.ACT_POINTED), [])

    def test_every_lines_note_at_post_is_answered_and_one_copy_is_filed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_three()
            notes = [self.attached_note(FIRST_ID, "2026-11-30T11:00:01.000Z"),
                     self.attached_note(SECOND_ID, "2026-11-30T11:00:02.000Z"),
                     self.attached_note(THIRD_ID, "2026-11-30T11:00:03.000Z")]
            with Capture() as log:
                self.poll()
            self.assertEqual(self.resolution_names("processed"),
                             sorted(n.name for n in notes))
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), 1,
                             everything_under(config.CLIENTS_ROOT))
            self.assertTrue(any(SECOND_ID in m and FIRST_ID in m
                                for m in log.messages(logging.INFO)),
                            log.messages(logging.INFO))

    def test_a_later_line_posted_first_files_the_one_copy(self):
        """Post order is Paul's, not the order of attaching."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach_three()
            note = self.attached_note(THIRD_ID)
            self.poll()
            self.assertEqual(self.resolution_names("processed"), [note.name])
            (copy,) = everything_under(config.CLIENTS_ROOT)
            (row,) = self.table("SELECT filed_path FROM receipts")
            self.assertEqual(Path(row["filed_path"]),
                             config.CLIENTS_ROOT / copy)

    def test_delivered_again_it_writes_no_second_pointer(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach(FIRST_ID, "txn-jan")
            self.attach(SECOND_ID, "txn-feb")
            self.hand_over(message(SECOND_ID, "txn-feb", "acme-schedule.pdf"),
                           SCHEDULE, name="again_1.json")
            self.poll()
            self.assertEqual(len(events(SECOND_ID, attachments.ACT_POINTED)), 1)
            self.assertEqual(len(self.table("SELECT * FROM receipts")), 1)
            self.assertEqual(self.names_in(config.ATTACHED_DIR, "failed"), [])

    def test_a_different_document_is_a_record_of_its_own(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach(FIRST_ID, "txn-jan")
            self.attach(SECOND_ID, "txn-feb", data=OTHER)
            self.assertEqual(len(self.table("SELECT * FROM receipts")), 2)
            self.assertEqual(events(SECOND_ID, attachments.ACT_POINTED), [])

    def test_the_same_bytes_for_another_client_are_their_own_record(self):
        """10f.18: a hash check is scoped to the client."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            config.CLIENTS_BY_ID["CLIENT002"] = dict(
                config.CLIENTS_BY_ID["CLIENT001"], client_id="CLIENT002",
                client_folder_name="Other Client")
            self.attach(FIRST_ID, "txn-jan")
            self.attach(SECOND_ID, "txn-other", client="CLIENT002")
            self.assertEqual(len(self.table("SELECT * FROM receipts")), 2)
            self.assertEqual(events(SECOND_ID, attachments.ACT_POINTED), [])

    def test_bytes_whose_first_record_was_discarded_are_a_new_record(self):
        """A discarded receipt stopped blocking a resend on Paul's decision of
        2026-09-10, and the first line was detached, so nothing holds them."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach(FIRST_ID, "txn-jan")
            self.discarded_note(FIRST_ID)
            self.poll()
            self.attach(SECOND_ID, "txn-feb")
            statuses = {r["receipt_id"]: r["status"]
                        for r in self.table("SELECT receipt_id, status FROM receipts")}
            self.assertEqual(statuses, {FIRST_ID: "discarded",
                                        SECOND_ID: config.BANK_ATTACHMENT_STATUS})
            self.assertEqual(events(SECOND_ID, attachments.ACT_POINTED), [])

    def test_a_discarded_note_on_a_pointed_line_leaves_the_record(self):
        """D25: Detach on a pointed line sends no note, because the other lines
        rely on the document. **If a note comes anyway it must not follow the
        pointer and discard the record**, so it fails as it did before."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.attach(FIRST_ID, "txn-jan")
            self.attach(SECOND_ID, "txn-feb")
            self.discarded_note(SECOND_ID)
            self.poll()
            (row,) = self.table("SELECT status FROM receipts")
            self.assertEqual(row["status"], config.BANK_ATTACHMENT_STATUS)
            self.assertEqual(len(self.resolution_names("failed")), 2)  # note and reason


class TheAttachedNoteFollowsOnlyAReceiptPointerTest(PollTestCase):
    """The pointer is followed for an `attached` note and nothing else, and
    only to a record still attached to a bank line."""

    def test_a_pointer_to_a_discarded_record_is_not_followed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(FIRST_ID, "txn-jan", "acme-schedule.pdf"), SCHEDULE)
            self.poll()
            self.hand_over(message(SECOND_ID, "txn-feb", "acme-schedule.pdf"), SCHEDULE)
            self.poll()
            self.discarded_note(FIRST_ID)
            self.poll()
            self.attached_note(SECOND_ID, "2026-11-30T12:30:00.000Z")
            self.poll()
            self.assertEqual(everything_under(config.CLIENTS_ROOT), [])
            failed = [n for n in self.resolution_names("failed") if n.startswith(SECOND_ID)]
            self.assertEqual(len(failed), 2, failed)


# ---------------------------------------------------------------------------
# D26. The republish log line after a replacement
# ---------------------------------------------------------------------------


class _FakeRepo:
    def __init__(self, landed=True):
        self.landed = landed
        self.saved = []

    def list_publish_events(self, receipt_id):
        if not self.landed:
            return []
        return [{"outcome": publish.PUBLISHED, "created_at": "2026-11-30T10:00:00+00:00",
                 "item_path": "C:/x/item.json"}]

    def save_publish_event(self, **kwargs):
        self.saved.append(kwargs)


class TheRepublishLineTest(unittest.TestCase):

    #: The WARNING as it stood before D26, word for word, with the values the
    #: fake repo gives. "exactly as it is today" is held to this string.
    TODAY = ("receipt R1 is already published to D: 1 items(s) landed before, the "
             "last at {stamp} as C:/x/item.json. Publishing again overwrites it, which "
             "is deliberate: an auto-retry that turns a failed receipt into an ok one "
             "has to reach IntelliBooks a second time.")

    def run_publish(self, repo, **kwargs):
        import tempfile
        # The item itself is not under test, only the line said before it, so
        # building and writing it are stood in for: a real build refuses a
        # document outside the practice root and logs an ERROR that is noise.
        with tempfile.TemporaryDirectory() as tmp, Capture() as log, \
                mock.patch.object(publish, "build_item", return_value={}), \
                mock.patch.object(publish, "write_item", return_value=Path(tmp) / "R1.json"):
            publish.publish_receipt(repo, "R1", {"receipt_id": "R1"}, Path(tmp) / "d.pdf",
                                    directory=tmp, destination="D", **kwargs)
        return log

    def test_with_no_reason_the_warning_is_word_for_word_as_before(self):
        from worker import london_time
        log = self.run_publish(_FakeRepo())
        expected = self.TODAY.format(stamp=london_time.stamp("2026-11-30T10:00:00+00:00"))
        self.assertEqual(log.messages(logging.WARNING, "worker.publish"), [expected])

    def test_with_a_reason_one_info_line_and_no_warning(self):
        log = self.run_publish(_FakeRepo(), republish_reason=publish.REPUBLISH_FILE_REPLACED)
        self.assertEqual(log.messages(logging.WARNING, "worker.publish"), [])
        said = [m for m in log.messages(logging.INFO, "worker.publish")
                if "republished: the file was replaced" in m]
        self.assertEqual(len(said), 1, log.messages(logging.INFO, "worker.publish"))
        self.assertIn("R1", said[0])

    def test_a_first_publish_says_nothing_either_way(self):
        for kwargs in ({}, {"republish_reason": publish.REPUBLISH_FILE_REPLACED}):
            with self.subTest(**kwargs):
                log = self.run_publish(_FakeRepo(landed=False), **kwargs)
                self.assertEqual(log.messages(logging.WARNING, "worker.publish"), [])
                self.assertFalse(any("republished" in m for m in
                                     log.messages(logging.INFO, "worker.publish")))


class AReplacementLogsTheReplacementTest(PollTestCase):

    def test_a_d21a_replacement_logs_no_warning_from_publish(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(statement_message(FIRST_ID, "txn-first", "a.pdf"), STATEMENT)
            self.poll()
            with Capture() as log:
                self.hand_over(statement_message(SECOND_ID, "txn-second", "b.pdf"), CLEARER)
                self.poll()
            self.assertEqual(log.messages(logging.WARNING), [])
            self.assertTrue(any(FIRST_ID in m and "republished: the file was replaced" in m
                                for m in log.messages(logging.INFO, "worker.publish")),
                            log.messages(logging.INFO, "worker.publish"))


class TheResolutionServiceCallIsUntouchedTest(unittest.TestCase):
    """D26: the call from `worker\\resolution\\service.py` passes no reason and
    keeps the WARNING. Enumerated from the syntax tree over production code, so
    a new caller passing a reason has to be considered here."""

    def test_who_passes_a_reason(self):
        found = []
        for path in [ROOT / "app.py", *sorted((ROOT / "worker").rglob("*.py"))]:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for func in ast.walk(tree):
                if not isinstance(func, ast.FunctionDef):
                    continue
                for call in ast.walk(func):
                    if not isinstance(call, ast.Call):
                        continue
                    name = getattr(call.func, "attr", getattr(call.func, "id", None))
                    if name in ("publish_receipt", "publish_document", "_publish"):
                        passes = any(k.arg == "republish_reason" for k in call.keywords)
                        found.append((path.name, func.name, name, passes))
        service = [f for f in found if f[0] == "service.py"]
        self.assertTrue(service, found)
        self.assertTrue(all(not passes for *_x, passes in service), service)
        passing = sorted({(f[0], f[1], f[2]) for f in found if f[3]})
        # D26 extended, 2026-11-30: a change of kind passes "the kind was
        # changed" at the end of `_apply()`, through `record_attachment()` for
        # the two receipt conversions, in `publish_receipt_moved()`, and
        # through `process_extraction_result()`, whose keyword carries the
        # caller's value and is None on every route but `_change_to_receipt()`.
        self.assertEqual(passing, [("attachments.py", "_apply", "publish_document"),
                                   ("attachments.py", "_publish", "publish_receipt"),
                                   ("attachments.py", "_replace_statement", "publish_document"),
                                   ("attachments.py", "publish_document", "_publish"),
                                   ("attachments.py", "publish_receipt_moved", "_publish"),
                                   # 2026-11-30, the removed item: "the
                                   # document was removed".
                                   ("attachments.py", "publish_removed", "_publish"),
                                   ("attachments.py", "record_attachment", "publish_document"),
                                   ("extraction_pipeline.py", "process_extraction_result",
                                    "publish_receipt")],
                         passing)

    def test_only_the_change_to_receipt_route_gives_the_receipt_pipeline_a_reason(self):
        """`process_extraction_result()` has many callers in `app.py` and the
        reason reaches it through an `arguments` dict, which the test above
        cannot see. So every `republish_reason` keyword in `app.py`, with the
        function it sits in: one, in `_change_to_receipt()`."""
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
        found = []
        # The top-level function a keyword sits in, by line span.
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg == "republish_reason":
                owner = [f.name for f in ast.walk(tree)
                         if isinstance(f, ast.FunctionDef) and f.lineno <= node.value.lineno
                         <= f.end_lineno and f.col_offset == 0]
                found.append((owner, ast.unparse(node.value)))
        self.assertEqual(found, [(["_change_to_receipt"], "REPUBLISH_KIND_CHANGED")], found)


class AChangeOfKindLogsTheChangeOfKindTest(PollTestCase):
    """D26 extended, Paul, 2026-11-30, flag F3 of
    `2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`. A change of
    kind that does not replace republishes with "the kind was changed", not the
    auto-retry WARNING. **Every publish a change of kind makes**, enumerated by
    reading the routes: the end of `_apply()`, `record_attachment()` from the
    two receipt conversions, and both publishes of a document made a receipt."""

    KIND = "republished: the kind was changed"

    def kind_lines(self, log):
        return [m for m in log.messages(logging.INFO, "worker.publish") if self.KIND in m]

    def assert_said(self, log, document_id, times=1):
        self.assertEqual(log.messages(logging.WARNING, "worker.publish"), [])
        said = self.kind_lines(log)
        self.assertEqual(len(said), times, log.messages(logging.INFO, "worker.publish"))
        self.assertTrue(all(document_id in m for m in said), said)

    def landed(self, receipt_id, destination=config.INTELLIBOOKS_DESTINATION):
        """A receipt that reached the Receipts tab before it was converted."""
        repo = Repository()
        try:
            repo.save_publish_event(event_id=f"e-{receipt_id}", receipt_id=receipt_id,
                                    destination=destination, outcome=publish.PUBLISHED,
                                    created_at="2026-11-30T09:00:00+00:00",
                                    item_path="C:/x/item.json")
        finally:
            repo.close()

    def test_a_document_changed_to_another_document_kind(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_BANK_STATEMENT)
            with Capture() as log:
                self.poll()
            self.assert_said(log, SECOND_ID)

    def test_a_statement_moved_to_a_week_not_yet_filed(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(statement_message(FIRST_ID, "txn-first", "a.pdf"), STATEMENT)
            self.poll()
            self.change_kind_note(FIRST_ID, config.KIND_APP_STATEMENT, "uber", LATER_WEEK)
            with Capture() as log:
                self.poll()
            self.assert_said(log, FIRST_ID)

    def test_a_receipt_changed_into_a_document(self):
        """`_receipt_to_attachment()`. The id landed as a receipt, so the
        document's item under the same id is a republish."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf"), CLEARER)
            self.poll()
            self.landed(SECOND_ID)
            self.change_kind_note(SECOND_ID, config.KIND_OTHER_ATTACHMENT)
            with Capture() as log:
                self.poll()
            self.assert_said(log, SECOND_ID)

    def test_a_receipt_changed_into_an_app_statement_for_a_new_week(self):
        """The `statements` branch of `record_attachment()`, which the test
        above does not reach. Added after mutation K2 survived without it."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(SECOND_ID, "txn-second", "uber-scan.pdf"), CLEARER)
            self.poll()
            self.landed(SECOND_ID)
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            with Capture() as log:
                self.poll()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 1)
            self.assert_said(log, SECOND_ID)

    def test_a_failed_receipt_the_retry_finds_is_a_document(self):
        """`reclassify_failed_receipt()`. A failed receipt is published too,
        amendment 293, so its document's item is a republish."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            archive = config.FILES_DIR / "CLIENT001" / "2026" / "11" / f"{SECOND_ID}_scan.pdf"
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(CLEARER)
            repo = Repository()
            try:
                repo.save_receipt(
                    receipt_id=SECOND_ID, message_id="m-1", email_subject="s",
                    email_from="a@b.c", email_received_at=None, filename="scan.pdf",
                    file_path=archive, file_hash=compute_hash(CLEARER),
                    firm_id=config.CLIENTS_BY_ID["CLIENT001"]["firm_id"],
                    client_id="CLIENT001", source="email")
                repo.update_receipt_status(SECOND_ID, "failed")
            finally:
                repo.close()
            self.landed(SECOND_ID)
            repo = Repository()
            try:
                classification = types.SimpleNamespace(
                    kind=config.KIND_OTHER_ATTACHMENT, platform=None, review_reasons=[])
                with Capture() as log:
                    attachments.reclassify_failed_receipt(
                        repo, repo.get_receipt(SECOND_ID), classification)
            finally:
                repo.close()
            self.assert_said(log, SECOND_ID)

    def test_a_document_made_a_receipt_says_so_at_both_publishes(self):
        """The `kind` `receipt` item that drops it from the Documents tab, and
        the receipt's own item from `process_extraction_result()`."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_RECEIPT)
            with Capture() as log:
                self.poll()
            self.assertEqual(self.resolution_names("failed"), [])
            self.assert_said(log, SECOND_ID, times=2)

    def test_a_first_publish_of_a_new_document_still_says_nothing(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            with Capture() as log:
                self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                       kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
                self.poll()
            self.assertEqual(self.kind_lines(log), [])
            self.assertEqual(log.messages(logging.WARNING, "worker.publish"), [])


# ---------------------------------------------------------------------------
# D28. A change of kind into an App Statement for a week already filed
# ---------------------------------------------------------------------------


class AChangeOfKindReplacesAWeekAlreadyFiledTest(PollTestCase):
    """The row already filed keeps its id and takes the converted file. Its
    earlier client folder copy goes, the new copy takes the plain name, the
    archive keeps both, and the converted id points at the kept row."""

    def file_the_week(self):
        self.hand_over(statement_message(FIRST_ID, "txn-first", "uber-week.pdf"), STATEMENT)
        self.poll()

    def assert_one_week_holding(self, data, converted_id):
        (row,) = self.table("SELECT * FROM statements")
        self.assertEqual(row["statement_id"], FIRST_ID)
        self.assertEqual(row["file_hash"], compute_hash(data))
        plain = self.statements_folder() / f"Uber_{WEEK}.pdf"
        self.assertEqual(everything_under(self.statements_folder()), [plain.name])
        self.assertEqual(plain.read_bytes(), data)
        self.assertEqual(Path(row["filed_path"]), plain)
        archived = sorted((config.FILES_DIR / p).read_bytes()
                          for p in everything_under(config.FILES_DIR))
        self.assertIn(STATEMENT, archived)
        self.assertIn(data, archived)
        (pointer,) = events(converted_id, attachments.ACT_POINTED)
        self.assertEqual((pointer["document_id"], pointer["reason"]),
                         (FIRST_ID, attachments.POINTED_REPLACED))
        (replaced,) = events(FIRST_ID, attachments.ACT_REPLACED)
        self.assertEqual(replaced["replaced_by"], converted_id)

    def test_a_receipt_changed_into_an_app_statement(self):
        """`_receipt_to_attachment()`. The receipt's own client folder copy in
        `Receipts\\` moves to be the week's file, so no copy is left there."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(message(SECOND_ID, "txn-second", "uber-scan.pdf"), CLEARER)
            self.poll()
            self.attached_note(SECOND_ID)
            self.poll()
            self.assertEqual(len(everything_under(self.receipts_folder())), 1)
            note = self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            with Capture() as log:
                self.poll()
            self.assertIn(note.name, self.resolution_names("processed"))
            self.assert_one_week_holding(CLEARER, SECOND_ID)
            self.assertEqual(everything_under(self.receipts_folder()), [])
            (receipt,) = self.table("SELECT status, filed_path FROM receipts")
            self.assertEqual((receipt["status"], receipt["filed_path"]),
                             (config.RECLASSIFIED_STATUS, None))
            self.assertEqual(log.messages(logging.WARNING), [])
            self.assertEqual(self.table("SELECT * FROM attachments"), [])

    def test_a_statement_moved_to_a_week_already_filed(self):
        """`apply_change_kind_note()` on a `statements` row: its week changes
        to one that already has a row. Its own row goes, its own copy goes."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(statement_message(SECOND_ID, "txn-second", "wrong-week.pdf",
                                             week=LATER_WEEK), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            # Both weeks are in one tax year, so one folder: the moved
            # statement's own `Uber_2026-10-12.pdf` must be gone from it, which
            # `assert_one_week_holding()` already holds by listing the folder.
            self.assert_one_week_holding(CLEARER, SECOND_ID)
            self.assertEqual(self.table("SELECT statement_id FROM statements"),
                             [{"statement_id": FIRST_ID}])
            self.assertEqual(self.resolution_names("failed"), [])

    def test_an_attachment_changed_into_an_app_statement(self):
        """`apply_change_kind_note()` on an `attachments` row."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            self.assert_one_week_holding(CLEARER, SECOND_ID)
            self.assertEqual(self.table("SELECT * FROM attachments"), [])
            other = client_subfolder("Test Client", config.FOLDER_OTHER_ATTACHMENTS)
            self.assertEqual(everything_under(other), [])
            self.assertEqual(self.resolution_names("failed"), [])

    def test_a_failed_receipt_the_retry_finds_is_an_app_statement(self):
        """`reclassify_failed_receipt()`, called as the retry calls it."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            archive = config.FILES_DIR / "CLIENT001" / "2026" / "11" / f"{SECOND_ID}_scan.pdf"
            archive.parent.mkdir(parents=True, exist_ok=True)
            archive.write_bytes(CLEARER)
            repo = Repository()
            try:
                repo.save_receipt(
                    receipt_id=SECOND_ID, message_id="m-1", email_subject="s",
                    email_from="a@b.c", email_received_at=None, filename="scan.pdf",
                    file_path=archive, file_hash=compute_hash(CLEARER),
                    firm_id=config.CLIENTS_BY_ID["CLIENT001"]["firm_id"],
                    client_id="CLIENT001", source="email")
                repo.update_receipt_status(SECOND_ID, "failed")
                classification = types.SimpleNamespace(
                    kind=config.KIND_APP_STATEMENT, platform="uber", review_reasons=[])
                with mock.patch.object(app_statement_period, "uber_week_ending",
                                       return_value=(WEEK, None)):
                    attachments.reclassify_failed_receipt(
                        repo, repo.get_receipt(SECOND_ID), classification)
            finally:
                repo.close()
            self.assert_one_week_holding(CLEARER, SECOND_ID)
            (receipt,) = self.table("SELECT status FROM receipts")
            self.assertEqual(receipt["status"], config.RECLASSIFIED_STATUS)

    def test_the_same_note_delivered_again_changes_nothing(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            again = self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            self.assertIn(again.name, self.resolution_names("processed"))
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertEqual(len(events(FIRST_ID, attachments.ACT_REPLACED)), 1)
            self.assertEqual(len(events(SECOND_ID, attachments.ACT_POINTED)), 1)

    def test_desktop_is_told_the_converted_document_has_gone(self):
        """The converted id's row is removed and Desktop holds a row under it.
        The kept row's item stays an ordinary one."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            folder = attachments.exchange_dir()
            converted = json.loads((folder / f"{SECOND_ID}.json").read_text(encoding="utf-8"))
            kept = json.loads((folder / f"{FIRST_ID}.json").read_text(encoding="utf-8"))
            self.assertIs(converted["removed"], True)
            self.assertIs(kept["removed"], False)

    def test_a_statement_kept_in_its_own_week_is_not_replaced_by_itself(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.change_kind_note(FIRST_ID, config.KIND_APP_STATEMENT, "uber", WEEK)
            self.poll()
            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["file_hash"], compute_hash(STATEMENT))
            self.assertEqual(events(FIRST_ID, attachments.ACT_REPLACED), [])
            self.assertEqual(events(FIRST_ID, attachments.ACT_POINTED), [])
            self.assertEqual(everything_under(self.statements_folder()), [f"Uber_{WEEK}.pdf"])

    def test_a_different_week_is_not_a_replacement(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_the_week()
            self.hand_over(message(SECOND_ID, "txn-second", "misc.pdf",
                                   kind=config.KIND_OTHER_ATTACHMENT), CLEARER)
            self.poll()
            self.change_kind_note(SECOND_ID, config.KIND_APP_STATEMENT, "uber", LATER_WEEK)
            self.poll()
            self.assertEqual(len(self.table("SELECT * FROM statements")), 2)
            self.assertEqual(events(FIRST_ID, attachments.ACT_REPLACED), [])


# ---------------------------------------------------------------------------
# D29. The discard path follows a pointer
# ---------------------------------------------------------------------------


class ADiscardedNoteForADocumentTest(PollTestCase):
    """`uberUndo()` in IntelliBooks Desktop writes a `discarded` note for every
    document id in the week it undoes, and Detach writes one for a document
    line. The id names a document, its own or through a pointer."""

    def file_and_replace(self):
        self.hand_over(statement_message(FIRST_ID, "txn-first", "a.pdf"), STATEMENT)
        self.poll()
        self.hand_over(statement_message(SECOND_ID, "txn-second", "b.pdf"), CLEARER)
        self.poll()

    def test_a_pointed_id_discards_the_document_it_points_at(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_and_replace()
            note = self.discarded_note(SECOND_ID)
            self.poll()
            self.assertEqual(self.resolution_names("processed"), [note.name])
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertEqual(self.table("SELECT * FROM statements"), [])

    def test_a_documents_own_id_is_discarded_too(self):
        """The same lookup the `attached` note uses answers both."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(statement_message(FIRST_ID, "txn-first", "a.pdf"), STATEMENT)
            self.poll()
            note = self.discarded_note(FIRST_ID)
            self.poll()
            self.assertEqual(self.resolution_names("processed"), [note.name])
            self.assertEqual(self.table("SELECT * FROM statements"), [])

    def test_the_operators_answer_on_the_client_folder_copy_is_kept(self):
        for delete, left in ((True, 0), (False, 1)):
            with self.subTest(delete_client_copy=delete), TempEnvironment(), \
                    trigger(config.CLIENT_COPY_AT_POST):
                self.file_and_replace()
                self.discarded_note(SECOND_ID, delete_client_copy=delete)
                self.poll()
                self.assertEqual(len(everything_under(config.CLIENTS_ROOT)), left)
                self.assertEqual(len(everything_under(config.FILES_DIR)), 2,
                                 "the archive keeps both files")

    def test_the_trail_says_what_was_discarded(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_and_replace()
            self.discarded_note(SECOND_ID, delete_client_copy=True)
            self.poll()
            (deleted,) = events(FIRST_ID, attachments.ACT_DELETED)
            self.assertEqual(deleted["before"]["attachment_id"], FIRST_ID)
            self.assertEqual(deleted["note_receipt_id"], SECOND_ID)
            self.assertTrue(deleted["client_copy_deleted"])

    def test_the_same_note_delivered_again_is_applied_once(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_and_replace()
            self.discarded_note(SECOND_ID)
            self.poll()
            again = self.discarded_note(SECOND_ID)
            self.poll()
            self.assertIn(again.name, self.resolution_names("processed"))
            self.assertEqual(self.resolution_names("failed"), [])
            self.assertEqual(len(events(FIRST_ID, attachments.ACT_DELETED)), 1)

    def test_a_receipt_is_still_discarded_as_a_receipt(self):
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(FIRST_ID, "txn-jan", "acme-schedule.pdf"), SCHEDULE)
            self.poll()
            self.discarded_note(FIRST_ID)
            self.poll()
            (row,) = self.table("SELECT status FROM receipts")
            self.assertEqual(row["status"], "discarded")
            self.assertEqual(events(FIRST_ID, attachments.ACT_DELETED), [])

    def test_desktop_is_told_the_document_has_gone(self):
        """2026-11-30, `PROMPT_claude_code_2026-11-30_deleted_document_item.md`.
        The item goes under the id Desktop holds the row by, which for a
        pointed note is the document's own id, not the note's."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.file_and_replace()
            self.discarded_note(SECOND_ID, delete_client_copy=True)
            self.poll()
            item = json.loads((attachments.exchange_dir() / f"{FIRST_ID}.json")
                              .read_text(encoding="utf-8"))
            self.assertIs(item["removed"], True)
            self.assertEqual(item["client_id"], "CLIENT001")
            self.assertIsNone(item["client_copy"])

    def test_a_backfilled_week_discards_the_statement_not_the_receipt(self):
        """Section 4's backfill: a `reclassified` receipt and a `statements`
        row under one id. Asked receipt first, the note would mark a receipt
        nobody sees and leave the week filed."""
        with TempEnvironment(), trigger(config.CLIENT_COPY_AT_POST):
            self.hand_over(message(FIRST_ID, "txn-jan", "uber.pdf"), STATEMENT)
            self.poll()
            repo = Repository()
            try:
                receipt = repo.get_receipt(FIRST_ID)
                kept = self.statements_folder() / f"Uber_{WEEK}.pdf"
                kept.parent.mkdir(parents=True, exist_ok=True)
                kept.write_bytes(STATEMENT)
                repo.save_statement(
                    statement_id=FIRST_ID, client_id="CLIENT001", platform="uber",
                    week_ending=WEEK, source=receipt["source"],
                    file_hash=receipt["file_hash"], file_path=receipt["file_path"],
                    filed_path=kept)
                repo.update_receipt_status(FIRST_ID, config.RECLASSIFIED_STATUS)
            finally:
                repo.close()
            self.discarded_note(FIRST_ID, delete_client_copy=True)
            self.poll()
            self.assertEqual(self.table("SELECT * FROM statements"), [])
            (row,) = self.table("SELECT status FROM receipts")
            self.assertEqual(row["status"], config.RECLASSIFIED_STATUS)
            self.assertEqual(everything_under(config.CLIENTS_ROOT), [])


if __name__ == "__main__":
    unittest.main()
