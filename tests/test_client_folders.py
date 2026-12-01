r"""The `client_folders` firm setting, the start guard, and the migration. D5, D6,
D7, D13 and D14 of `2026-11-29_NOTE_client_folder_structure.md`, built from
`PROMPT_claude_code_2026-11-29_client_folders_and_migration.md`.

Four things, one class each group:

1. **The reader.** A firms.json with no `client_folders` stops the pipeline with
   a message naming the key and where it is set. A value that is absolute,
   climbs out, misses a token it must carry or carries one it cannot is refused.
   Where `{tax_year}` sits is not checked, D6.
2. **The composition.** Nothing sits under a client `IntelliBooks\` any more, and
   the platform is `Uber` in the folder and the filename.
3. **The guard.** A changed pipeline-owned template refuses the start and names
   the migration. A changed Desktop-owned or Capture Reports template does not.
4. **The migration.** Dry run changes nothing; `--write` moves, repoints, clears
   the stale rows, removes the empty `IntelliBooks\` and writes the record; it
   refuses on each of the brief's three grounds.
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from live_paths import TEMP_CLIENT_FOLDERS

import config
import migrate_2026_11_29_client_folders as migration
from worker import client_folders_guard as guard
from worker import client_folder_template as tpl
from worker.filing import (
    attachment_destination,
    client_subfolder,
    determine_tax_year,
    get_client_directory,
    statement_destination,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

#: The live layout Paul decided on 2026-11-29, D2, D3, D5 and D7. The migration
#: tests move into this, so they rehearse the real target.
LIVE_LAYOUT = {
    "receipts": r"Source Docs\{tax_year}\Receipts",
    "app_statements": r"Source Docs\{tax_year}\Platform statements\{platform}",
    "bank_statements": r"Source Docs\Bank Statements",
    "other_attachments": r"Source Docs\Other Attachments",
    "capture_reports": "Capture Reports",
    "hmrc_summaries": r"Workings\{tax_year}\HMRC Summaries",
    "handover_pack": r"Handover Pack\{pack_date}",
}

CHILD = (
    "import sys, types\n"
    "stub = types.ModuleType('dotenv')\n"
    "stub.load_dotenv = lambda *a, **k: None\n"
    "sys.modules['dotenv'] = stub\n"
    "import config\n"
    "print('IMPORTED', sorted(config.CLIENT_FOLDERS))\n"
)


def parse(block):
    return tpl.parse_block(block, "TESTFIRM001", "client_folders", "firms.json", "")


def with_value(key, value):
    block = dict(LIVE_LAYOUT)
    block[key] = value
    return block


class TheReaderTest(unittest.TestCase):

    def import_config(self, block):
        with tempfile.TemporaryDirectory() as tmp:
            practice = Path(tmp) / "practice"
            (practice / "Intellibills").mkdir(parents=True)
            firm = {"firm_id": "TESTFIRM001", "name": "Test Firm",
                    "client_top_folder": str(Path(tmp) / "Client Folders"),
                    "publish_destinations": {"intellibooks": "Published"},
                    "client_copy_trigger": "publish"}
            if block is not None:
                firm["client_folders"] = block
            (practice / "Intellibills" / "firms.json").write_text(
                json.dumps({"version": 1, "firms": [firm]}), encoding="utf-8")
            env = dict(os.environ, PYTHONPATH=str(REPO_ROOT),
                       INTELLIBILLS_PRACTICE_ROOT=str(practice),
                       INTELLIBILLS_UNSYNCED_ROOT=str(Path(tmp) / "unsynced"))
            return subprocess.run([sys.executable, "-c", CHILD], env=env, cwd=tmp,
                                  capture_output=True, text=True)

    def test_no_block_stops_the_import_naming_the_key_and_where_it_is_set(self):
        done = self.import_config(None)
        self.assertNotEqual(done.returncode, 0, done.stdout)
        self.assertIn("client_folders", done.stderr)
        self.assertIn("firms.json", done.stderr)
        self.assertIn("Firm Settings", done.stderr)

    def test_the_live_layout_imports(self):
        done = self.import_config(LIVE_LAYOUT)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("IMPORTED", done.stdout)

    def test_a_missing_key_is_refused(self):
        block = dict(LIVE_LAYOUT)
        del block["handover_pack"]
        with self.assertRaisesRegex(RuntimeError, "Missing: handover_pack"):
            parse(block)

    def test_an_unknown_key_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "Not known: reciepts"):
            parse(dict(LIVE_LAYOUT, reciepts="x/{tax_year}"))

    def test_an_absolute_value_is_refused_in_either_spelling(self):
        for value in (r"C:\Source Docs\{tax_year}", "/Source Docs/{tax_year}",
                      r"\Source Docs\{tax_year}"):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, "relative"):
                parse(with_value("receipts", value))

    def test_a_value_that_climbs_out_is_refused(self):
        for value in (r"..\{tax_year}", r"Source Docs\.\{tax_year}", r"Source Docs\\{tax_year}"):
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                parse(with_value("receipts", value))

    def test_receipts_without_a_tax_year_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, r"must carry \{tax_year\}"):
            parse(with_value("receipts", r"Source Docs\Receipts"))

    def test_a_platform_folder_without_the_platform_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, r"must carry \{platform\}"):
            parse(with_value("app_statements", r"Source Docs\{tax_year}\Platform statements"))

    def test_bank_statements_may_not_carry_a_tax_year(self):
        """D3 as amended 2026-11-29: the pipeline holds no date for them."""
        with self.assertRaisesRegex(RuntimeError, "cannot have"):
            parse(with_value("bank_statements", r"Source Docs\{tax_year}\Bank Statements"))

    def test_capture_reports_may_not_carry_a_tax_year(self):
        """D7: a report's scope can belong to no tax year."""
        with self.assertRaisesRegex(RuntimeError, "cannot have"):
            parse(with_value("capture_reports", r"Capture Reports\{tax_year}"))

    def test_an_unknown_token_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "not one of"):
            parse(with_value("receipts", r"Source Docs\{tax_year}\{month}"))

    def test_a_character_windows_refuses_is_refused(self):
        with self.assertRaisesRegex(RuntimeError, "Windows refuses"):
            parse(with_value("other_attachments", r"Source Docs\Other: Attachments"))

    def test_where_the_tax_year_sits_is_the_firms_choice(self):
        """D6, Paul's decision: the position is not enforced."""
        # ~~r"Source Docs\YE {tax_year}\Receipts"~~ D17a, 2026-11-29: a token
        # must be a whole folder name, so that one now refuses, below.
        for value in (r"{tax_year}\Receipts", r"Source Docs\Receipts\{tax_year}",
                      r"Source Docs\{tax_year}\Receipts", "Receipts/{tax_year}"):
            with self.subTest(value=value):
                parsed = parse(with_value("receipts", value))
                self.assertIn("{tax_year}", parsed["receipts"])

    def test_a_token_must_be_a_whole_folder_name(self):
        """D17a: Desktop finds a token only as a whole folder name, so the
        pipeline must never file under one that shares a name with other text."""
        for key, value in (("receipts", r"Source Docs\YE {tax_year}\Receipts"),
                           ("receipts", r"Source Docs\{tax_year}-docs\Receipts"),
                           ("app_statements", r"Source Docs\{tax_year}\Platform {platform}"),
                           ("hmrc_summaries", r"Workings\FY{tax_year}\HMRC Summaries"),
                           ("handover_pack", r"Handover Pack\Pack {pack_date}")):
            with self.subTest(value=value), self.assertRaisesRegex(RuntimeError, "whole folder name"):
                parse(with_value(key, value))

    def test_the_tax_year_format_renders_each_of_the_three_forms(self):
        """D17b's table, for a tax year beginning 6 April 2026."""
        for fmt, rendered in (("short", "2026-27"), ("long", "2026-2027"), ("ye", "YE 2027")):
            with self.subTest(fmt=fmt):
                self.assertEqual(tpl.format_tax_year("2026-27", fmt), rendered)
                self.assertEqual(tpl.canonical_tax_year(rendered, fmt), "2026-27",
                                 "it must read back to the canonical form")

    def test_the_century_turns_over_in_every_form(self):
        for fmt, rendered in (("short", "2099-00"), ("long", "2099-2100"), ("ye", "YE 2100")):
            with self.subTest(fmt=fmt):
                self.assertEqual(tpl.format_tax_year("2099-00", fmt), rendered)
                self.assertEqual(tpl.canonical_tax_year(rendered, fmt), "2099-00")

    def test_a_folder_in_another_form_does_not_read_back(self):
        for name, fmt in (("2026-2027", "short"), ("2026-27", "long"), ("2026-27", "ye"),
                          ("YE 2027", "short"), ("2026-28", "short"), ("2026-2028", "long")):
            with self.subTest(name=name, fmt=fmt):
                self.assertIsNone(tpl.canonical_tax_year(name, fmt))

    def test_absent_tax_year_format_is_short_and_a_bad_one_refuses(self):
        """D17b: short is the default and what every folder holds today."""
        self.assertEqual(tpl.parse_tax_year_format(None, "here"), "short")
        for bad in ("Short", "YE", "", "2026-27", 1, True):
            with self.subTest(bad=bad), self.assertRaisesRegex(RuntimeError, "tax_year_format"):
                tpl.parse_tax_year_format(bad, "tax_year_format here")

    def test_the_suite_runs_with_the_default_format(self):
        self.assertEqual(config.TAX_YEAR_FORMAT, "short")

    def test_both_separators_give_the_same_segments(self):
        self.assertEqual(parse(with_value("receipts", r"Source Docs\{tax_year}\Receipts"))["receipts"],
                         parse(with_value("receipts", "Source Docs/{tax_year}/Receipts"))["receipts"])

    def test_the_suite_runs_against_the_fixtures_setting(self):
        """What the rest of the suite's paths rest on."""
        self.assertEqual({k: tpl.as_text(v) for k, v in config.CLIENT_FOLDERS.items()},
                         TEMP_CLIENT_FOLDERS)


class TheCompositionTest(unittest.TestCase):
    """D5, D13 and D14 against the fixture's setting."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self._saved = config.CLIENTS_ROOT
        config.CLIENTS_ROOT = Path(self._tmp.name)

    def tearDown(self):
        config.CLIENTS_ROOT = self._saved
        self._tmp.cleanup()

    def test_the_firms_tax_year_format_names_the_folder_only(self):
        """D17b: the folder takes the format; the value passed in stays
        canonical, and a statement's filename carries no year to format."""
        saved = config.TAX_YEAR_FORMAT
        try:
            for fmt, folder in (("short", "2026-27"), ("long", "2026-2027"), ("ye", "YE 2027")):
                config.TAX_YEAR_FORMAT = fmt
                with self.subTest(fmt=fmt):
                    self.assertEqual(client_subfolder("A Client", "receipts", tax_year="2026-27").parent.name,
                                     folder)
                    dest = statement_destination("A Client", "2026-27", "uber", "2026-10-05", ".pdf")
                    self.assertEqual((dest.parent.parent.name, dest.name),
                                     (folder, "Uber_2026-10-05.pdf"))
        finally:
            config.TAX_YEAR_FORMAT = saved

    def test_a_tax_year_that_is_not_canonical_raises(self):
        """The format is applied to determine_tax_year()'s form and nothing else."""
        for bad in ("2026-2027", "YE 2027", "2026-28", "26-27"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                client_subfolder("A Client", "receipts", tax_year=bad)

    def test_the_client_directory_is_the_client_folder_itself(self):
        self.assertEqual(get_client_directory("A Client"),
                         Path(self._tmp.name) / "A Client")

    def test_no_composed_path_has_an_intellibooks_level(self):
        paths = [client_subfolder("A Client", "receipts", tax_year="2026-27"),
                 statement_destination("A Client", "2026-27", "uber", "2026-10-05", ".pdf"),
                 # The received day is required from 2026-12-01, item 85.
                 attachment_destination("A Client", config.KIND_BANK_STATEMENT, "b.pdf",
                                        "2026-12-01"),
                 attachment_destination("A Client", config.KIND_OTHER_ATTACHMENT, "o.pdf",
                                        "2026-12-01")]
        for path in paths:
            with self.subTest(path=path):
                self.assertNotIn("IntelliBooks", path.parts)

    def test_the_platform_is_capitalised_in_the_folder_and_the_filename(self):
        dest = statement_destination("A Client", "2026-27", "uber", "2026-10-05", "pdf")
        self.assertEqual(dest.relative_to(Path(self._tmp.name)).as_posix(),
                         "A Client/Test Source/Platform/2026-27/Uber/Uber_2026-10-05.pdf")

    def test_every_known_platform_takes_its_label(self):
        for stored, label in (("uber", "Uber"), ("bolt", "Bolt"), ("freenow", "FreeNow"),
                              ("UBER", "Uber")):
            with self.subTest(stored=stored):
                dest = statement_destination("A Client", "2026-27", stored, "2026-10-05", ".pdf")
                self.assertEqual((dest.parent.name, dest.name.split("_")[0]), (label, label))

    def test_a_platform_outside_the_map_is_written_as_it_comes(self):
        """As Desktop's ATTACHMENT_PLATFORM_LABEL does, and as it always was."""
        dest = statement_destination("A Client", "2026-27", "ola", "2026-10-05", ".pdf")
        self.assertEqual((dest.parent.name, dest.name), ("ola", "ola_2026-10-05.pdf"))

    def test_a_template_token_with_no_value_raises(self):
        with self.assertRaisesRegex(ValueError, "needs"):
            client_subfolder("A Client", "receipts")

    def test_the_pipeline_never_fills_the_pack_date(self):
        with self.assertRaisesRegex(ValueError, "does not fill"):
            client_subfolder("A Client", "handover_pack")


def make_db(path: Path, receipts=(), statements=(), attachments=()):
    """Only the columns the guard and the migration read."""
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE receipts (receipt_id TEXT, client_id TEXT, status TEXT, filed_path TEXT)")
    conn.execute("CREATE TABLE statements (statement_id TEXT, client_id TEXT, platform TEXT, filed_path TEXT)")
    conn.execute("CREATE TABLE attachments (attachment_id TEXT, client_id TEXT, kind TEXT, filed_path TEXT)")
    conn.executemany("INSERT INTO receipts VALUES (?,?,?,?)", receipts)
    conn.executemany("INSERT INTO statements VALUES (?,?,?,?)", statements)
    conn.executemany("INSERT INTO attachments VALUES (?,?,?,?)", attachments)
    conn.commit()
    conn.close()


class TheGuardTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.db = Path(self._tmp.name) / "receipts.db"
        self.folders = parse(LIVE_LAYOUT)

    def tearDown(self):
        self._tmp.cleanup()

    def test_a_fresh_installation_records_the_templates_and_starts(self):
        make_db(self.db)
        self.assertIsNone(guard.check(self.db, self.folders))
        recorded = guard.read_record(guard.record_path(self.db))
        self.assertEqual(recorded, guard.current_templates(self.folders))

    def test_stored_paths_with_no_record_refuse_and_name_the_migration(self):
        make_db(self.db, receipts=[("r1", "C1", "ok", r"C:\Clients\A\IntelliBooks\Receipts\x.pdf")])
        message = guard.check(self.db, self.folders)
        self.assertIn(guard.MIGRATION_SCRIPT, message)
        self.assertFalse(guard.record_path(self.db).exists(),
                         "a refusal must not write the record")

    def test_a_matching_record_starts(self):
        make_db(self.db, receipts=[("r1", "C1", "ok", "x")])
        guard.write_record(guard.current_templates(self.folders), guard.record_path(self.db), "t")
        self.assertIsNone(guard.check(self.db, self.folders))

    def test_the_record_holds_the_tax_year_format(self):
        """D17b: pipeline-owned under D6's guard, so it is recorded."""
        make_db(self.db)
        guard.check(self.db, self.folders, "long")
        self.assertEqual(guard.read_record(guard.record_path(self.db))["tax_year_format"], "long")

    def test_a_changed_tax_year_format_refuses_and_names_the_migration(self):
        make_db(self.db)
        guard.write_record(guard.current_templates(self.folders, "short"),
                           guard.record_path(self.db), "t")
        for fmt in ("long", "ye"):
            with self.subTest(fmt=fmt):
                message = guard.check(self.db, self.folders, fmt)
                self.assertIsNotNone(message)
                self.assertIn("tax_year_format", message)
                self.assertIn(guard.MIGRATION_SCRIPT, message)
        self.assertIsNone(guard.check(self.db, self.folders, "short"))

    def test_a_record_from_before_the_format_reads_as_short(self):
        make_db(self.db)
        templates = guard.current_templates(self.folders, "short")
        del templates["tax_year_format"]
        guard.write_record(templates, guard.record_path(self.db), "t")
        self.assertIsNone(guard.check(self.db, self.folders, "short"))
        self.assertIsNotNone(guard.check(self.db, self.folders, "ye"))

    def test_each_pipeline_owned_change_refuses(self):
        make_db(self.db)
        guard.write_record(guard.current_templates(self.folders), guard.record_path(self.db), "t")
        changes = {"receipts": r"Docs\{tax_year}\Receipts",
                   "app_statements": r"Docs\{tax_year}\{platform}",
                   "bank_statements": "Bank", "other_attachments": "Other"}
        self.assertEqual(set(changes), set(config.PIPELINE_OWNED_CLIENT_FOLDERS))
        for key, value in changes.items():
            with self.subTest(key=key):
                message = guard.check(self.db, parse(with_value(key, value)))
                self.assertIsNotNone(message)
                self.assertIn(key, message)
                self.assertIn(guard.MIGRATION_SCRIPT, message)

    def test_a_desktop_owned_or_capture_reports_change_never_refuses(self):
        """D6: the pipeline holds no path to these three."""
        make_db(self.db)
        guard.write_record(guard.current_templates(self.folders), guard.record_path(self.db), "t")
        for key, value in (("hmrc_summaries", r"Elsewhere\{tax_year}"),
                           ("handover_pack", r"Packs\{pack_date}"),
                           ("capture_reports", "Reports")):
            with self.subTest(key=key):
                self.assertIsNone(guard.check(self.db, parse(with_value(key, value))))

    def test_an_unreadable_record_refuses_and_is_not_overwritten(self):
        make_db(self.db)
        guard.record_path(self.db).write_text("not json", encoding="utf-8")
        self.assertIn("cannot be read", guard.check(self.db, self.folders))
        self.assertEqual(guard.record_path(self.db).read_text(encoding="utf-8"), "not json")

    def test_app_main_runs_the_guard_before_the_lock(self):
        """Read off app.py's syntax tree, not its text: the prose mentions both."""
        import ast
        tree = ast.parse((REPO_ROOT / "app.py").read_text(encoding="utf-8"))
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        calls = [ast.unparse(n.func) for n in ast.walk(main) if isinstance(n, ast.Call)]
        self.assertIn("client_folders_guard.check", calls)
        lines = {ast.unparse(n.func): n.lineno for n in ast.walk(main) if isinstance(n, ast.Call)}
        self.assertLess(lines["client_folders_guard.check"], lines["acquire_lock"])


def tree_snapshot(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): (hashlib.md5(p.read_bytes()).hexdigest()
                                             if p.is_file() else "dir")
            for p in sorted(root.rglob("*"))}


class TheMigrationTest(unittest.TestCase):
    """Against a copy of the old layout built in temp, moving into LIVE_LAYOUT."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.clients = base / "Clients"
        self.db = base / "db" / "receipts.db"
        self.db.parent.mkdir()
        self.firms = base / "firms.json"
        self.delivery = base / "Delivery"
        self.firms.write_text(json.dumps({"version": 1, "firms": [
            {"firm_id": "F1", "client_folders": LIVE_LAYOUT}]}), encoding="utf-8")

    def tearDown(self):
        self._tmp.cleanup()

    def put(self, rel: str, data: bytes = b"x") -> Path:
        path = self.clients / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def run_it(self, *extra):
        out = StringIO()
        with redirect_stdout(out):
            code = migration.main(["--db", str(self.db), "--clients-root", str(self.clients),
                                   "--firms", str(self.firms),
                                   "--delivery-dir", str(self.delivery), *extra])
        return code, out.getvalue()

    def stored(self, table, id_col, row_id):
        conn = sqlite3.connect(self.db)
        try:
            return conn.execute(f"SELECT filed_path FROM {table} WHERE {id_col} = ?",
                                (row_id,)).fetchone()[0]
        finally:
            conn.close()

    def build_old_layout(self):
        r1 = self.put(r"Ann\IntelliBooks\Receipts\2025-26\2026-03-01_shell_10.00.pdf", b"r1")
        r2 = self.put(r"Ann\IntelliBooks\Receipts\2026-27\2026-05-01_tesco_5.00.jpg", b"r2")
        s1 = self.put(r"Ann\IntelliBooks\App Statements\2026-27\uber\uber_2026-10-05.pdf", b"s1")
        a1 = self.put(r"Ann\IntelliBooks\Bank Statements\barclays.pdf", b"a1")
        self.put(r"Ann\IntelliBooks\Reports\capture-report_x.txt", b"rep")
        self.put(r"Ann\IntelliBooks\HMRC Summaries\ann-hmrc-2025-04-06-to-2026-04-05.csv", b"h1")
        self.put(r"Ann\IntelliBooks\HMRC Summaries\ann-hmrc-2026-04-06-to-2026-09-13.csv", b"h2")
        self.put(r"Ann\IntelliBooks\Handover Pack\2026-09-18\README.txt", b"hp")
        self.put(r"Ann\Correspondence\letter.pdf", b"hand filed")
        make_db(self.db,
                receipts=[("r1", "C1", "ok", str(r1)), ("r2", "C1", "ok", str(r2))],
                statements=[("s1", "C1", "uber", str(s1))],
                attachments=[("a1", "C1", "bank_statement", str(a1))])

    def test_a_dry_run_changes_nothing_at_all(self):
        self.build_old_layout()
        before = tree_snapshot(self.clients), hashlib.md5(self.db.read_bytes()).hexdigest()
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("dry run: nothing changed", out)
        self.assertEqual((tree_snapshot(self.clients), hashlib.md5(self.db.read_bytes()).hexdigest()),
                         before)
        self.assertFalse((self.db.parent / migration.RECORD_NAME).exists())

    def test_write_moves_everything_and_repoints_every_stored_path(self):
        self.build_old_layout()
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        after = tree_snapshot(self.clients)
        files = sorted(k for k, v in after.items() if v != "dir")
        self.assertEqual(files, [
            "Ann/Capture Reports/capture-report_x.txt",
            "Ann/Correspondence/letter.pdf",
            "Ann/Handover Pack/2026-09-18/README.txt",
            "Ann/Source Docs/2025-26/Receipts/2026-03-01_shell_10.00.pdf",
            "Ann/Source Docs/2026-27/Platform statements/Uber/Uber_2026-10-05.pdf",
            "Ann/Source Docs/2026-27/Receipts/2026-05-01_tesco_5.00.jpg",
            "Ann/Source Docs/Bank Statements/barclays.pdf",
            "Ann/Workings/2025-26/HMRC Summaries/ann-hmrc-2025-04-06-to-2026-04-05.csv",
            "Ann/Workings/2026-27/HMRC Summaries/ann-hmrc-2026-04-06-to-2026-09-13.csv",
        ])
        self.assertNotIn("Ann/IntelliBooks", after, "D5: nothing is left under it")
        self.assertEqual(after["Ann/Source Docs/2026-27/Platform statements/Uber/Uber_2026-10-05.pdf"],
                         hashlib.md5(b"s1").hexdigest())
        self.assertEqual(self.stored("receipts", "receipt_id", "r2"),
                         str(self.clients / "Ann/Source Docs/2026-27/Receipts/2026-05-01_tesco_5.00.jpg"))
        self.assertEqual(self.stored("statements", "statement_id", "s1"),
                         str(self.clients / "Ann/Source Docs/2026-27/Platform statements/Uber/Uber_2026-10-05.pdf"))
        self.assertEqual(self.stored("attachments", "attachment_id", "a1"),
                         str(self.clients / "Ann/Source Docs/Bank Statements/barclays.pdf"))
        backups = list(self.db.parent.glob("*-before-client-folders.db"))
        self.assertEqual(len(backups), 1)

    def test_the_record_it_writes_is_the_one_the_guard_accepts(self):
        self.build_old_layout()
        self.assertIsNotNone(guard.check(self.db, parse(LIVE_LAYOUT)),
                             "before the migration the guard must refuse")
        self.assertEqual(self.run_it("--write")[0], 0)
        self.assertIsNone(guard.check(self.db, parse(LIVE_LAYOUT)))

    def test_a_second_run_finds_nothing_to_move(self):
        self.build_old_layout()
        self.run_it("--write")
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("folders to move: 0", out)
        self.assertIn("stored paths to repoint: 0", out)

    def test_the_stale_bank_attachment_rows_are_cleared_not_moved(self):
        kept = self.put(r"Shaun Brzyski\IntelliBooks\Receipts\2026-27\2026-05-01_shell_9.00.jpg")
        gone = self.clients / r"Shaun Brzyski\IntelliBooks\Receipts\2026-27\2026-10-05_uber-weekly-statement_659.24.pdf"
        make_db(self.db, receipts=[("ok1", "C7", "ok", str(kept)),
                                   ("ba1", "C7", "bank_attachment", str(gone))])
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertIsNone(self.stored("receipts", "receipt_id", "ba1"))
        self.assertTrue(Path(self.stored("receipts", "receipt_id", "ok1")).is_file())

    def test_a_missing_bank_attachment_elsewhere_still_refuses(self):
        """The exception is the folder Paul cleared, not every such row."""
        gone = self.clients / r"Other\IntelliBooks\Receipts\2026-27\x.jpg"
        self.clients.mkdir()
        make_db(self.db, receipts=[("ba1", "C4", "bank_attachment", str(gone))])
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("ba1", out)

    def test_the_named_test_client_rows_are_cleared_too(self):
        """Paul's decision of 2026-11-29: the 23 test-client receipts and the
        one statement are cleared like the 14, by id. One of each table here."""
        receipt_id = next(i for t, i in migration.CLEARED_BY_DECISION if t == "receipts")
        statement_id = next(i for t, i in migration.CLEARED_BY_DECISION if t == "statements")
        self.clients.mkdir()
        make_db(self.db,
                receipts=[(receipt_id, "C1", "ok",
                           str(self.clients / r"Vat\IntelliBooks\Receipts\2022-23\gone.pdf"))],
                statements=[(statement_id, "C4", "uber",
                             str(self.clients / r"T\IntelliBooks\Statements\2026-27\uber\gone.pdf"))])
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertIsNone(self.stored("receipts", "receipt_id", receipt_id))
        self.assertIsNone(self.stored("statements", "statement_id", statement_id))

    def test_the_decision_names_exactly_the_24_rows(self):
        self.assertEqual(len(migration.CLEARED_BY_DECISION), 24)
        tables = [t for t, _i in migration.CLEARED_BY_DECISION]
        self.assertEqual((tables.count("receipts"), tables.count("statements")), (23, 1))

    def test_a_named_row_whose_file_exists_is_moved_not_cleared(self):
        """The decision covers a missing file. If the file is there, it moves."""
        receipt_id = next(i for t, i in migration.CLEARED_BY_DECISION if t == "receipts")
        present = self.put(r"Vat\IntelliBooks\Receipts\2022-23\here.pdf")
        make_db(self.db, receipts=[(receipt_id, "C1", "ok", str(present))])
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stored("receipts", "receipt_id", receipt_id),
                         str(self.clients / r"Vat\Source Docs\2022-23\Receipts\here.pdf"))

    def test_a_stored_path_naming_no_file_refuses_and_changes_nothing(self):
        self.build_old_layout()
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO receipts VALUES ('r9', 'C1', 'ok', ?)",
                     (str(self.clients / r"Ann\IntelliBooks\Receipts\2026-27\gone.pdf"),))
        conn.commit()
        conn.close()
        before = tree_snapshot(self.clients)
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("r9", out)
        self.assertIn("REFUSED: nothing changed", out)
        self.assertEqual(tree_snapshot(self.clients), before)

    def test_a_destination_that_already_exists_refuses(self):
        self.build_old_layout()
        (self.clients / r"Ann\Source Docs\2026-27\Receipts").mkdir(parents=True)
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("already exists", out)

    def test_something_unaccounted_for_under_intellibooks_refuses(self):
        self.build_old_layout()
        self.put(r"Ann\IntelliBooks\Notes\mine.txt")
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("does not account for", out)

    def test_an_hmrc_summary_with_no_date_range_refuses(self):
        self.build_old_layout()
        self.put(r"Ann\IntelliBooks\HMRC Summaries\summary.csv")
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("tax year cannot be read", out)

    def test_a_year_folder_that_is_not_a_tax_year_refuses(self):
        self.put(r"Ann\IntelliBooks\Receipts\26-27\x.png")
        make_db(self.db)
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("26-27", out)

    # --- D16: the delivery log -------------------------------------------------

    def delivery_log(self, client_id="C1") -> Path:
        return self.delivery / f"{client_id}.log"

    def seed_delivery(self):
        """One delivered receipt with its line, one receipt never logged."""
        self.build_old_layout()
        self.delivery.mkdir()
        old_line = {"client_id": "C1", "receipt_id": "r2",
                    "document_path": "IntelliBooks/Receipts/2026-27/2026-05-01_tesco_5.00.jpg",
                    "timestamp": "2026-11-22T09:41:23+00:00", "pipeline_version": "abc1234"}
        self.delivery_log().write_text(json.dumps(old_line) + "\n", encoding="utf-8")
        return old_line

    def test_write_appends_one_moved_line_per_logged_document(self):
        old_line = self.seed_delivery()
        before = self.delivery_log().read_bytes()
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        after = self.delivery_log().read_bytes()
        self.assertTrue(after.startswith(before), "the old line must be left exactly as it was")
        added = [json.loads(l) for l in after[len(before):].decode("utf-8").splitlines() if l]
        self.assertEqual(len(added), 1, "r1 had no line before, so it gets none now")
        line = added[0]
        self.assertEqual(set(line), {"client_id", "receipt_id", "document_path", "timestamp",
                                     "pipeline_version", "moved_from", "moved_by"})
        self.assertEqual((line["client_id"], line["receipt_id"]), ("C1", "r2"))
        self.assertEqual(line["document_path"], "Source Docs/2026-27/Receipts/2026-05-01_tesco_5.00.jpg")
        self.assertEqual(line["moved_from"], old_line["document_path"])
        self.assertEqual(line["moved_by"], migration.Path(migration.__file__).name)
        self.assertTrue((self.clients / "Ann" / line["document_path"]).is_file())

    def test_a_dry_run_appends_nothing_and_says_how_many_it_would(self):
        self.seed_delivery()
        before = self.delivery_log().read_bytes()
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.delivery_log().read_bytes(), before)
        self.assertIn("delivery log lines to append: 1", out)

    def test_no_delivery_folder_appends_nothing_and_still_moves(self):
        self.build_old_layout()
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertFalse(self.delivery.exists(), "the migration must not create the folder")

    def build_the_state_after_the_failed_write(self):
        """What the live run of 2026-11-29 21:46:53 left behind: the file is in
        the new layout, the stored path already names it, the log holds only
        the old line, and there is no record."""
        new = self.put(r"Ann\Source Docs\2026-27\Receipts\2026-05-01_tesco_5.00.jpg", b"r2")
        never_logged = self.put(r"Ann\Source Docs\2025-26\Receipts\2026-03-01_shell_10.00.pdf", b"r1")
        make_db(self.db, receipts=[("r1", "C1", "ok", str(never_logged)),
                                   ("r2", "C1", "ok", str(new))])
        self.delivery.mkdir()
        old_line = {"client_id": "C1", "receipt_id": "r2",
                    "document_path": "IntelliBooks/Receipts/2026-27/2026-05-01_tesco_5.00.jpg",
                    "timestamp": "2026-11-22T09:41:23+00:00", "pipeline_version": "abc1234"}
        self.delivery_log().write_text(json.dumps(old_line) + "\n", encoding="utf-8")
        return old_line

    def test_a_resumed_run_moves_nothing_and_writes_the_missing_lines(self):
        """The delivery line no longer depends on the move happening in the same run."""
        old_line = self.build_the_state_after_the_failed_write()
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        for line in ("folders to move: 0", "single files to move: 0",
                     "stored paths to repoint: 0", "stale stored paths to clear: 0",
                     "delivery log lines to append: 1", "refusals: 0"):
            self.assertIn(line, out)
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        lines = [json.loads(l) for l in self.delivery_log().read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(lines), 2, "r1 was never logged, so it gets no line")
        self.assertEqual(lines[0], old_line)
        self.assertEqual((lines[1]["receipt_id"], lines[1]["moved_from"], lines[1]["document_path"]),
                         ("r2", old_line["document_path"],
                          "Source Docs/2026-27/Receipts/2026-05-01_tesco_5.00.jpg"))
        self.assertTrue((self.db.parent / migration.RECORD_NAME).exists())

    def test_a_receipt_whose_line_is_already_right_gets_no_second(self):
        """Run after run, and after the normal path: one moved line, never two."""
        self.seed_delivery()
        self.assertEqual(self.run_it("--write")[0], 0)
        after_first = self.delivery_log().read_bytes()
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertIn("delivery log lines to append: 0", out)
        self.assertEqual(self.delivery_log().read_bytes(), after_first)

    def test_a_receipt_moved_twice_gets_a_line_from_its_latest_path(self):
        """A format change after the first migration: the line written then is
        the current one, and the original is superseded by it."""
        old_line = self.seed_delivery()
        self.assertEqual(self.run_it("--write")[0], 0)
        self.set_format("ye")
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        lines = [json.loads(l) for l in self.delivery_log().read_text(encoding="utf-8").splitlines()]
        self.assertEqual([l.get("moved_from") for l in lines],
                         [None, old_line["document_path"],
                          "Source Docs/2026-27/Receipts/2026-05-01_tesco_5.00.jpg"])
        self.assertEqual(lines[-1]["document_path"],
                         "Source Docs/YE 2027/Receipts/2026-05-01_tesco_5.00.jpg")

    def test_a_folder_that_will_not_delete_is_a_warning_and_comes_last(self):
        """OneDrive's read-only folders, 2026-11-29: an emptied folder that
        refuses removal is named and left, and the record and delivery lines
        are written regardless."""
        self.seed_delivery()
        real_rmdir = Path.rmdir

        def refuse(path):
            if path.name == "IntelliBooks":
                raise PermissionError(13, "Access is denied", str(path))
            return real_rmdir(path)

        with mock.patch.object(Path, "rmdir", refuse):
            code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertIn("could not remove", out)
        self.assertIn(str(self.clients / "Ann" / "IntelliBooks"), out)
        self.assertTrue((self.db.parent / migration.RECORD_NAME).exists())
        self.assertEqual(len(self.delivery_log().read_text(encoding="utf-8").splitlines()), 2)

    # --- D17b: the tax year format -------------------------------------------

    def set_format(self, fmt):
        self.firms.write_text(json.dumps({"version": 1, "firms": [
            {"firm_id": "F1", "client_folders": LIVE_LAYOUT, "tax_year_format": fmt}]}),
            encoding="utf-8")

    def test_the_old_layout_can_move_straight_into_the_long_form(self):
        self.build_old_layout()
        self.set_format("long")
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        files = sorted(k for k, v in tree_snapshot(self.clients).items() if v != "dir")
        self.assertIn("Ann/Source Docs/2026-2027/Receipts/2026-05-01_tesco_5.00.jpg", files)
        self.assertIn("Ann/Source Docs/2026-2027/Platform statements/Uber/Uber_2026-10-05.pdf", files)
        self.assertIn("Ann/Workings/2025-2026/HMRC Summaries/ann-hmrc-2025-04-06-to-2026-04-05.csv", files)
        self.assertEqual(self.stored("receipts", "receipt_id", "r2"),
                         str(self.clients / "Ann/Source Docs/2026-2027/Receipts/2026-05-01_tesco_5.00.jpg"))
        self.assertEqual(json.loads((self.db.parent / migration.RECORD_NAME).read_text(
            encoding="utf-8"))["templates"]["tax_year_format"], "long")

    def test_a_format_change_alone_moves_the_year_folders_and_repoints(self):
        """Short to ye after a first migration: only the year folder's name moves."""
        self.build_old_layout()
        self.assertEqual(self.run_it("--write")[0], 0)
        self.set_format("ye")
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        files = sorted(k for k, v in tree_snapshot(self.clients).items() if v != "dir")
        self.assertIn("Ann/Source Docs/YE 2027/Receipts/2026-05-01_tesco_5.00.jpg", files)
        self.assertIn("Ann/Source Docs/YE 2026/Receipts/2026-03-01_shell_10.00.pdf", files)
        self.assertIn("Ann/Source Docs/YE 2027/Platform statements/Uber/Uber_2026-10-05.pdf", files)
        self.assertNotIn("Ann/Source Docs/2026-27", tree_snapshot(self.clients))
        self.assertEqual(self.stored("statements", "statement_id", "s1"),
                         str(self.clients / "Ann/Source Docs/YE 2027/Platform statements/Uber/Uber_2026-10-05.pdf"))
        self.assertIsNone(guard.check(self.db, parse(LIVE_LAYOUT), "ye"))
        self.assertIsNotNone(guard.check(self.db, parse(LIVE_LAYOUT), "short"))

    def test_a_change_from_a_non_short_format_reads_the_old_folders_back(self):
        """ye to long: the YE folders must be read back as ye, not as short."""
        self.build_old_layout()
        self.set_format("ye")
        self.assertEqual(self.run_it("--write")[0], 0)
        self.set_format("long")
        code, out = self.run_it("--write")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.stored("receipts", "receipt_id", "r2"),
                         str(self.clients / "Ann/Source Docs/2026-2027/Receipts/2026-05-01_tesco_5.00.jpg"))
        self.assertNotIn("Ann/Source Docs/YE 2027", tree_snapshot(self.clients))

    def test_a_stored_path_outside_the_new_layout_that_nothing_moves_refuses(self):
        """The backstop: whatever the reason a folder was not matched, a stored
        path left in a folder the new layout does not have is refused, never
        recorded as filed under the new templates."""
        self.build_old_layout()
        self.assertEqual(self.run_it("--write")[0], 0)
        stray = self.put(r"Ann\Somewhere Else\stray.pdf")
        conn = sqlite3.connect(self.db)
        conn.execute("INSERT INTO receipts VALUES ('r8', 'C1', 'ok', ?)", (str(stray),))
        conn.commit()
        conn.close()
        self.set_format("ye")
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("r8", out)
        self.assertIn("in no folder of the new layout", out)

    def test_a_format_change_is_in_the_dry_run_plan(self):
        self.build_old_layout()
        self.run_it("--write")
        self.set_format("ye")
        code, out = self.run_it()
        self.assertEqual(code, 0, out)
        self.assertIn("tax year format: short -> ye", out)
        self.assertIn("folders to move: 3", out)

    def test_a_year_folder_in_the_wrong_form_refuses(self):
        """Under short, a folder named 2026-2027 is not one this script can read."""
        self.put(r"Ann\IntelliBooks\Receipts\2026-2027\x.png")
        make_db(self.db)
        code, out = self.run_it("--write")
        self.assertEqual(code, 2, out)
        self.assertIn("2026-2027", out)

    def test_its_tax_year_is_the_pipelines(self):
        for date in ("2026-04-05", "2026-04-06", "2026-01-01", "2025-12-31", "2026-10-05"):
            with self.subTest(date=date):
                self.assertEqual(migration.tax_year(date), determine_tax_year(date))

    def test_it_counts_every_table_in_its_output(self):
        self.build_old_layout()
        _code, out = self.run_it()
        for table in ("receipts: 2 rows", "statements: 1 rows", "attachments: 1 rows"):
            self.assertIn(table, out)


if __name__ == "__main__":
    unittest.main()
