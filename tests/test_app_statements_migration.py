r"""`migrate_2026_11_27_app_statements_folder.py`, against temporary copies only.

Step 10br. The script renames `Clients\{name}\IntelliBooks\Statements\` to
`App Statements\` and repoints `statements.filed_path`. **Every test builds its
own database and client folder in a temp directory**, and passes both, so the
script never imports `config` and never sees the live ones.
"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import migrate_2026_11_27_app_statements_folder as migration  # noqa: E402
from worker.database.schema import SCHEMA_SQL  # noqa: E402


class MigrationTestCase(unittest.TestCase):

    def setUp(self):
        self._temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._temp.cleanup)
        root = Path(self._temp.name)
        self.db = root / "receipts.db"
        self.clients = root / "Clients"
        conn = sqlite3.connect(self.db)
        conn.executescript(SCHEMA_SQL)
        conn.close()

    def statement(self, client="Test Client", inside=True, exists=True):
        base = self.clients / client / ("IntelliBooks" if inside else "") / "Statements"
        path = base / "2026-27" / "uber" / "uber_2026-04-12.pdf"
        if exists:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"statement")
        (self.clients / client / "IntelliBooks").mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db)
        conn.execute(
            "INSERT INTO statements (statement_id, client_id, platform, week_ending, source,"
            " file_hash, file_path, filed_path, status, created_at) VALUES"
            " ('s-1', 'C1', 'uber', '2026-04-12', 'phone', 'h', 'archive', ?, 'filed', 'now')",
            (str(path),))
        conn.commit()
        conn.close()
        return path

    def run_it(self, *extra):
        return migration.main(["--db", str(self.db), "--clients-root", str(self.clients),
                               *extra])

    def stored(self):
        conn = sqlite3.connect(self.db)
        try:
            return conn.execute("SELECT filed_path FROM statements").fetchone()[0]
        finally:
            conn.close()


class TheRenameTest(MigrationTestCase):

    def test_the_folder_and_the_row_move_together(self):
        old = self.statement()
        self.assertEqual(self.run_it("--write"), 0)
        new = self.clients / "Test Client" / "IntelliBooks" / "App Statements" / \
            "2026-27" / "uber" / "uber_2026-04-12.pdf"
        self.assertTrue(new.is_file())
        self.assertFalse(old.exists())
        self.assertEqual(self.stored(), str(new))

    def test_a_database_copy_is_taken_first(self):
        self.statement()
        self.run_it("--write")
        backups = list(self.db.parent.glob("receipts-backup-*-before-app-statements.db"))
        self.assertEqual(len(backups), 1)
        conn = sqlite3.connect(backups[0])
        (held,) = conn.execute("SELECT filed_path FROM statements").fetchone()
        conn.close()
        self.assertIn("\\Statements\\", held.replace("/", "\\"))

    def test_a_dry_run_changes_nothing(self):
        old = self.statement()
        self.assertEqual(self.run_it(), 0)
        self.assertTrue(old.is_file())
        self.assertEqual(self.stored(), str(old))


class TheRefusalsTest(MigrationTestCase):

    def test_a_dangling_filed_path_refuses_everything(self):
        """Today's live state: the row names a file inside IntelliBooks that
        is not there."""
        path = self.statement(exists=False)
        self.assertEqual(self.run_it("--write"), 2)
        self.assertEqual(self.stored(), str(path))

    def test_an_app_statements_folder_already_there_refuses(self):
        old = self.statement()
        (self.clients / "Test Client" / "IntelliBooks" / "App Statements").mkdir()
        self.assertEqual(self.run_it("--write"), 2)
        self.assertTrue(old.is_file())

    def test_a_statements_folder_outside_intellibooks_is_reported_and_left(self):
        outside = self.clients / "Shaun" / "Statements" / "x.pdf"
        outside.parent.mkdir(parents=True)
        outside.write_bytes(b"x")
        self.statement()
        conn = sqlite3.connect(self.db)
        result = migration.plan(conn, self.clients)
        conn.close()
        self.assertEqual(result.untouched, [self.clients / "Shaun" / "Statements"])
        self.run_it("--write")
        self.assertTrue(outside.is_file())


if __name__ == "__main__":
    unittest.main()
