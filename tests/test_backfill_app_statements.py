r"""`backfill_2026_11_30_app_statements.py`: D14a, section 4 of the brief.

The script is rehearsed here on a temp database and a temp client folder, the
way `migrate_2026_11_29_client_folders.py` is: every path passed in, so nothing
live is read and `config` is never imported by the script itself.

**The claim this file exists to hold is that a backfilled row looks like a row
the pipeline wrote.** The brief's reason: a row that does not is a row that
behaves differently later. So the strongest test below builds the same
statement two ways, once through D10's attach route and once through the old
route plus this script, and compares what `find_document()` reads back.
"""

import hashlib
import inspect
import io
import json
import sys
import types
import unittest
from contextlib import redirect_stdout
from pathlib import Path

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

import config  # noqa: E402

import backfill_2026_11_30_app_statements as backfill  # noqa: E402
from resolution_fixtures import (  # noqa: E402
    RecordingExtractor,
    Routes,
    TempEnvironment,
    extraction_result,
    rows,
)
from worker import attached, attachments, client_copy  # noqa: E402
from worker.database.repository import Repository  # noqa: E402
from worker.filing import client_subfolder, determine_tax_year  # noqa: E402

STATEMENT = b"%PDF-1.4 Uber weekly statement 2026-09-28 to 2026-10-05"
RECEIPT_ID = "eb8cebe3-473f-47d3-9271-f5ae1deb539f"
WEEK = "2026-10-05"


def attach_message(**overrides):
    payload = {
        "schema": 1, "action": attached.ATTACH_ACTION, "receipt_id": RECEIPT_ID,
        "client_id": "CLIENT001", "transaction_id": "txn-1005",
        "transaction_date": "2026-10-06", "transaction_description": "UBER BV",
        "transaction_amount": 974.10,
        "filename": "Uber-weekly-statement-2026-09-28-to-2026-10-05.pdf",
        "attached_by": "desktop", "attached_at": "2026-11-29T10:00:00.000Z",
    }
    payload.update(overrides)
    return payload


def files_and_bytes(root: Path):
    return {p.relative_to(root).as_posix(): hashlib.md5(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


class BackfillTestCase(unittest.TestCase):

    def hand_over(self, payload, data=STATEMENT):
        config.ATTACHED_DIR.mkdir(parents=True, exist_ok=True)
        (config.ATTACHED_DIR / f"{payload['transaction_id']}_1.json").write_text(
            json.dumps(payload), encoding="utf-8")
        (config.ATTACHED_DIR / payload["filename"]).write_bytes(data)
        client_copy._reset_post_warning()
        Routes(RecordingExtractor(extraction_result()))._run()

    def kept_folder(self):
        return client_subfolder("Test Client", config.FOLDER_APP_STATEMENTS,
                                tax_year=determine_tax_year(WEEK), platform="uber")

    def keep(self, name=f"Uber_{WEEK}.pdf", data=STATEMENT):
        """The kept file, placed by hand as Paul placed Shaun Brzyski's."""
        folder = self.kept_folder()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(data)
        return folder / name

    def run_script(self, *extra):
        firms = config.PRACTICE_ROOT / "firms-for-backfill.json"
        firms.write_text(json.dumps({"firms": list(config.FIRMS.values())}), encoding="utf-8")
        clients = config.PRACTICE_ROOT / "clients-for-backfill.json"
        clients.write_text(json.dumps({"clients": list(config.CLIENTS_BY_ID.values())}),
                           encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            code = backfill.main(["--db", str(config.DB_PATH),
                                  "--clients-root", str(config.CLIENTS_ROOT),
                                  "--firms", str(firms), "--clients-json", str(clients),
                                  *extra])
        return code, out.getvalue()

    def table(self, sql, params=()):
        repo = Repository()
        try:
            return rows(repo, sql, params)
        finally:
            repo.close()

    def setup_shaun(self):
        """Today's state: a bank_attachment receipt whose copy was removed, and
        the parser's copy kept under its new name."""
        self.hand_over(attach_message())
        return self.keep()


class TheConstantsAreTheSystemsTest(unittest.TestCase):
    """Literals in the script, for the migration's reason. Held equal here."""

    def test_each_literal_equals_its_source(self):
        self.assertEqual(backfill.BANK_ATTACHMENT_STATUS, config.BANK_ATTACHMENT_STATUS)
        self.assertEqual(backfill.RECLASSIFIED_STATUS, config.RECLASSIFIED_STATUS)
        self.assertEqual(backfill.KIND_APP_STATEMENT, config.KIND_APP_STATEMENT)
        self.assertEqual(backfill.APP_STATEMENT_PLATFORMS, config.APP_STATEMENT_PLATFORMS)
        self.assertEqual(backfill.ACT_RECORDED, attachments.ACT_RECORDED)
        self.assertEqual(
            backfill.STATEMENT_STATUS,
            inspect.signature(Repository.save_statement).parameters["status"].default)

    def test_the_script_does_not_import_config(self):
        """Only `main()`'s default branch does, as the migration's does."""
        import ast
        tree = ast.parse(Path(backfill.__file__).read_text(encoding="utf-8"))
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        names = {a.name for n in top for a in n.names} | {
            n.module for n in top if isinstance(n, ast.ImportFrom)}
        self.assertNotIn("config", names)


class TheDryRunTest(BackfillTestCase):

    def test_it_plans_one_row_and_changes_nothing(self):
        with TempEnvironment():
            self.setup_shaun()
            before_db = config.DB_PATH.read_bytes()
            before_clients = files_and_bytes(config.CLIENTS_ROOT)

            code, out = self.run_script()

            self.assertEqual(code, 0, out)
            self.assertIn("statements rows to write: 1", out)
            self.assertIn("refusals: 0", out)
            # D21b: the plan names the status change, and the dry run makes none.
            self.assertIn("receipts.status bank_attachment -> reclassified", out)
            self.assertEqual(config.DB_PATH.read_bytes(), before_db)
            self.assertEqual(files_and_bytes(config.CLIENTS_ROOT), before_clients)
            self.assertEqual(self.table("SELECT * FROM statements"), [])


class TheWriteTest(BackfillTestCase):

    def test_the_row_carries_values_read_and_none_chosen(self):
        with TempEnvironment():
            kept = self.setup_shaun()
            (receipt,) = self.table("SELECT * FROM receipts")
            before_clients = files_and_bytes(config.CLIENTS_ROOT)

            code, out = self.run_script("--write")

            self.assertEqual(code, 0, out)
            (row,) = self.table("SELECT * FROM statements")
            self.assertEqual(row["statement_id"], receipt["receipt_id"])
            self.assertEqual((row["client_id"], row["platform"], row["week_ending"]),
                             ("CLIENT001", "uber", WEEK))
            self.assertEqual(row["source"], receipt["source"])
            self.assertEqual(row["status"], "filed")
            self.assertEqual(row["file_hash"], receipt["file_hash"])
            self.assertEqual(row["file_path"], receipt["file_path"])
            self.assertEqual(Path(row["filed_path"]), kept)
            # ~~The receipt is not touched~~ D21b, 2026-11-30: only its status
            # moves, to `reclassified`. Nothing in the client folder is touched.
            self.assertEqual(self.table("SELECT * FROM receipts"),
                             [dict(receipt, status=config.RECLASSIFIED_STATUS)])
            self.assertEqual(files_and_bytes(config.CLIENTS_ROOT), before_clients)
            backups = list(config.DB_PATH.parent.glob("*before-app-statements-backfill.db"))
            self.assertEqual(len(backups), 1, backups)

    def test_a_second_write_writes_nothing(self):
        with TempEnvironment():
            self.setup_shaun()
            self.run_script("--write")
            code, out = self.run_script("--write")
            self.assertEqual(code, 0, out)
            self.assertIn("already a statements row: 1", out)
            self.assertIn("statements rows to write: 0", out)
            self.assertEqual(len(self.table("SELECT * FROM statements")), 1)
            self.assertEqual(len(self.table(
                "SELECT * FROM attachment_events WHERE act = 'recorded'")), 1)

    def test_it_reads_back_as_the_attach_route_would_have_written_it(self):
        """The same statement, two ways. Only the ids, the times and the temp
        roots may differ, and `message_id`, `email_*` and `filename` must not."""
        def read(document_id):
            repo = Repository()
            try:
                found = attachments.find_document(repo, document_id)
            finally:
                repo.close()
            for key in ("created_at", "updated_at"):
                found.pop(key)
            for key in ("file_path", "filed_path"):
                path = Path(found[key])
                root = config.FILES_DIR if key == "file_path" else config.CLIENTS_ROOT
                found[key] = path.relative_to(root).as_posix()
            return found

        with TempEnvironment():
            self.hand_over(attach_message(kind=config.KIND_APP_STATEMENT,
                                          platform="uber", week_ending=WEEK))
            by_the_route = read(RECEIPT_ID)
        with TempEnvironment():
            self.setup_shaun()
            self.run_script("--write")
            by_the_backfill = read(RECEIPT_ID)

        # The archive path carries the arrival year and month, which are the
        # same run. The copy's name differs only if the route wrote a `-2`.
        self.assertEqual(by_the_backfill, by_the_route)

    def test_after_it_the_same_week_attached_again_is_refused(self):
        """Section 4's purpose, through section 2's route."""
        with TempEnvironment():
            self.setup_shaun()
            self.run_script("--write")
            before = files_and_bytes(config.CLIENTS_ROOT)
            self.hand_over(attach_message(
                receipt_id="7d1c0c43-55c5-4b1c-9c1e-2b9d5d2f0a11", transaction_id="txn-again",
                kind=config.KIND_APP_STATEMENT, platform="uber", week_ending=WEEK))
            self.assertEqual(files_and_bytes(config.CLIENTS_ROOT), before)
            self.assertEqual(len(self.table("SELECT * FROM statements")), 1)


class TheReceiptIsReclassifiedTest(BackfillTestCase):
    """D21b of `2026-11-29_NOTE_client_folder_structure.md`, Paul, 2026-11-30."""

    def test_the_capture_report_no_longer_calls_it_a_bank_attachment(self):
        """Paul's reason for D21b, read from `capture_report.py` itself."""
        import capture_report
        with TempEnvironment():
            self.setup_shaun()
            self.run_script("--write")
            (receipt,) = self.table("SELECT status FROM receipts")
            self.assertEqual(receipt["status"], config.RECLASSIFIED_STATUS)
            sentence = capture_report.OUTCOMES[receipt["status"]]
            self.assertNotEqual(sentence,
                                capture_report.OUTCOMES[config.BANK_ATTACHMENT_STATUS])

    def test_a_receipt_changed_after_the_plan_writes_nothing(self):
        """The status write is guarded on the status the plan read, and it is in
        the inserts' transaction, so a refusal there leaves no statements row."""
        import sqlite3
        with TempEnvironment():
            self.setup_shaun()
            firms = config.PRACTICE_ROOT / "firms-for-backfill.json"
            firms.write_text(json.dumps({"firms": list(config.FIRMS.values())}),
                             encoding="utf-8")
            templates, fmt = backfill.read_firm_templates(firms)
            conn = sqlite3.connect(config.DB_PATH)
            try:
                result = backfill.plan(conn, config.CLIENTS_ROOT, templates, fmt,
                                       {"Test Client": [config.CLIENTS_BY_ID["CLIENT001"]]})
                self.assertEqual(len(result.rows), 1)
                conn.execute("UPDATE receipts SET status = 'discarded'")
                conn.commit()
                with self.assertRaises(RuntimeError):
                    backfill.apply(conn, config.DB_PATH, result)
            finally:
                conn.close()
            self.assertEqual(self.table("SELECT * FROM statements"), [])
            self.assertEqual(self.table(
                "SELECT * FROM attachment_events WHERE act = 'recorded'"), [])


class TheRefusalsTest(BackfillTestCase):

    def refused(self):
        code, out = self.run_script("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("REFUSED", out)
        self.assertEqual(self.table("SELECT * FROM statements"), [])
        return out

    def test_bytes_matching_no_receipt(self):
        with TempEnvironment():
            self.hand_over(attach_message())
            self.keep(data=b"%PDF-1.4 a different download of that week")
            self.assertIn("0 receipts for CLIENT001 hold these bytes", self.refused())

    def test_an_archive_copy_that_is_missing(self):
        with TempEnvironment():
            self.setup_shaun()
            (receipt,) = self.table("SELECT * FROM receipts")
            Path(receipt["file_path"]).unlink()
            self.assertIn("archive copy", self.refused())

    def test_an_archive_copy_whose_bytes_differ(self):
        """Added after a mutation removing this check survived, 2026-11-30."""
        with TempEnvironment():
            self.setup_shaun()
            (receipt,) = self.table("SELECT * FROM receipts")
            Path(receipt["file_path"]).write_bytes(b"not the statement any more")
            self.assertIn("has different bytes", self.refused())

    def test_a_name_that_does_not_say_platform_and_week(self):
        for name in ("uber_2026-10-05.pdf", f"Uber_{WEEK}-2.pdf", "statement.pdf",
                     "Bolt_2026-10-05.pdf"):
            with self.subTest(name=name), TempEnvironment():
                self.hand_over(attach_message())
                self.keep(name=name)
                self.refused()

    def test_a_week_outside_the_folders_tax_year(self):
        with TempEnvironment():
            self.hand_over(attach_message())
            self.keep(name="Uber_2026-04-05.pdf")
            self.assertIn("tax year", self.refused())

    def test_a_receipt_that_still_names_a_copy(self):
        with TempEnvironment():
            self.setup_shaun()
            repo = Repository()
            try:
                repo._conn.execute("UPDATE receipts SET filed_path = 'C:/x.pdf'")
                repo._conn.commit()
            finally:
                repo.close()
            self.assertIn("still names a client folder copy", self.refused())

    def test_a_receipt_that_is_not_a_bank_attachment(self):
        with TempEnvironment():
            self.setup_shaun()
            repo = Repository()
            try:
                repo.update_receipt_status(RECEIPT_ID, "discarded")
            finally:
                repo.close()
            self.assertIn("is discarded, not bank_attachment", self.refused())


if __name__ == "__main__":
    unittest.main()
