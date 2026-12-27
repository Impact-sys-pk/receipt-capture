"""The pipeline checks the ledger. Item 69, amendments 627 and 628.

`PROMPT_claude_code_2026-11-20_the_pipeline_checks_the_ledger.md`.

**The test that matters most is the first class.** With `ledger_check` off,
Intellibills opens nothing under the practice root's `IntelliBooks\\` folder,
which is point 5 of section 0 of `2026-08-18_BOUNDARY_two_products.md`. It is
asserted with an audit hook over a whole `process_once()`, so it sees every
`open()`, `os.listdir()` and `os.scandir()` the run makes, whoever makes them,
rather than trusting the one function written to make them.

Every other test drives `worker.ledger_check.run()` against temp folders. None
of them reaches `C:\\IntelliBooks\\ledger\\` or the live books.
"""

import ast
import json
import logging
import os
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import config
import source_guards

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

import app  # noqa: E402
from worker import ledger_check  # noqa: E402
# The shared fixture, which tests/test_logs_isolation.py requires of any module
# that drives process_once(). The first draft borrowed the narrower one in
# test_status_counts_from_db.py and that guard went red on ten constants.
from resolution_fixtures import TempEnvironment  # noqa: E402

LOGGER = "worker.ledger_check"


# ---------------------------------------------------------------------------
# An audit hook, installed once. It cannot be removed, so it does nothing
# unless a test has set _WATCH to a folder.
# ---------------------------------------------------------------------------

_WATCH = {"root": None, "seen": []}


def _audit(event, args):
    root = _WATCH["root"]
    if root is None or event not in ("open", "os.listdir", "os.scandir"):
        return
    target = args[0] if args else None
    if not isinstance(target, (str, bytes, os.PathLike)):
        return
    try:
        path = os.path.normcase(os.path.abspath(os.fsdecode(target)))
    except Exception:
        return
    if path == root or path.startswith(root + os.sep):
        _WATCH["seen"].append((event, path))


sys.addaudithook(_audit)


class watching:
    """Record every open, listdir and scandir under `root` while inside."""

    def __init__(self, root: Path):
        self.root = os.path.normcase(os.path.abspath(str(root)))

    def __enter__(self):
        _WATCH["seen"] = []
        _WATCH["root"] = self.root
        return _WATCH["seen"]

    def __exit__(self, *exc):
        _WATCH["root"] = None
        return False


# ---------------------------------------------------------------------------
# Books, in the lines shape generate_beancount.py reads.
# ---------------------------------------------------------------------------

def _cat(code, name, type_):
    return {"code": code, "name": name, "type": type_, "sa103fBox": "", "mtdCategory": "",
            "vat": "Not set"}


def books(client_id, saved_at="2026-11-20T14:00:00.000Z", *, broken=False):
    sale = {"id": 1, "date": "2026-04-10", "desc": "Sale", "status": "posted",
            "receiptId": None, "transferId": None,
            "lines": [{"category": "4000", "amount": 420},
                      {"accountId": "a1", "amount": -420}]}
    if broken:
        # Lines that do not sum to nil: generate_beancount.py refuses it.
        sale["lines"][1]["amount"] = -400
    b = {"client_id": client_id, "currency": "GBP", "chartSource": "TEST_CHART.csv",
         "accounts": [{"id": "a1", "name": "Bank current", "type": "bank", "code": "1200"}],
         "categories": [_cat("4000", "Sales", "income"), _cat("9995", "Uncategorised", "expenses")],
         "transactions": [sale]}
    if saved_at is not None:
        b["savedAt"] = saved_at
    return b


class Folders:
    """A pretend practice: IntelliBooks\\Books, IntelliBooks\\Charts, a ledger
    folder outside the practice, and the result file in Intellibills."""

    def __init__(self, base: Path):
        self.practice = base / "practice"
        self.books_dir = self.practice / "IntelliBooks" / "Books"
        self.charts_dir = self.practice / "IntelliBooks" / "Charts"
        self.result_path = self.practice / "Intellibills" / "ledger-check.json"
        self.ledger_dir = base / "ledger-outside"
        self.books_dir.mkdir(parents=True)
        self.charts_dir.mkdir(parents=True)
        self.result_path.parent.mkdir(parents=True)

    def save(self, client_id, **kw):
        path = self.books_dir / f"{client_id}-books.json"
        path.write_text(json.dumps(books(client_id, **kw)), encoding="utf-8")
        return path

    def run(self, state, **kw):
        return ledger_check.run(state, books_dir=self.books_dir, charts_dir=self.charts_dir,
                                ledger_dir=self.ledger_dir, result_path=self.result_path, **kw)

    def results(self):
        return json.loads(self.result_path.read_text(encoding="utf-8"))


class TempFolders(unittest.TestCase):
    def setUp(self):
        import tempfile
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()


# ---------------------------------------------------------------------------
# 1. Off reads nothing. The boundary rule, not a preference.
# ---------------------------------------------------------------------------

class OffReadsNothingTest(unittest.TestCase):

    def _run_once_with_books_on_disk(self, enabled):
        with TempEnvironment() as env:
            books_dir = config.INTELLIBOOKS_ROOT / config.LEDGER_BOOKS_FOLDER_NAME
            charts_dir = config.INTELLIBOOKS_ROOT / config.LEDGER_CHARTS_FOLDER_NAME
            books_dir.mkdir(parents=True, exist_ok=True)
            charts_dir.mkdir(parents=True, exist_ok=True)
            (books_dir / "Client_001-books.json").write_text(
                json.dumps(books("Client_001")), encoding="utf-8")
            saved = (config.LEDGER_CHECK, config.LEDGER_DIR, app._LEDGER_STATE)
            config.LEDGER_CHECK = enabled
            config.LEDGER_DIR = env.path / "ledger-outside" if enabled else None
            app._LEDGER_STATE = ledger_check.State()
            # INTELLIBILLS_ROOT is the session's temp root, shared by every
            # test, so the result file is cleared either side of the run. The
            # positive control below left one behind on the first attempt and
            # this test read it as written with the setting off.
            result = config.INTELLIBILLS_ROOT / config.LEDGER_CHECK_FILENAME
            result.unlink(missing_ok=True)
            try:
                with patch.object(app, "scan_inbox", return_value=[]), \
                     patch.object(app, "fetch_emails_without_attachments", return_value=[]), \
                     patch.object(app, "fetch_new_messages", return_value=[]), \
                     watching(config.INTELLIBOOKS_ROOT) as seen:
                    app.process_once()
                return list(seen), result.exists()
            finally:
                result.unlink(missing_ok=True)
                config.LEDGER_CHECK, config.LEDGER_DIR, app._LEDGER_STATE = saved

    def test_with_the_setting_off_nothing_under_intellibooks_is_opened(self):
        """**The one test that matters more than the rest**, per part 4 of the
        brief. A books file is on disk, so there is something to read."""
        seen, result_written = self._run_once_with_books_on_disk(False)
        self.assertEqual(seen, [], f"the pipeline touched IntelliBooks with the setting off: {seen}")
        self.assertFalse(result_written, "the result file was written with the setting off")

    def test_the_hook_sees_the_books_being_read_when_it_is_on(self):
        """The positive control. Without it the test above could pass because
        the hook saw nothing at all, which is a check that cannot fail."""
        seen, result_written = self._run_once_with_books_on_disk(True)
        opened = [p for e, p in seen if e == "open" and p.endswith("client_001-books.json")]
        self.assertTrue(opened, f"the hook saw no read of the books: {seen}")
        self.assertTrue(result_written)


# ---------------------------------------------------------------------------
# 2. The setting, F21. Absent is off; a non-boolean refuses.
# ---------------------------------------------------------------------------

class TheSettingTest(unittest.TestCase):

    def _read(self, firm):
        return config._ledger_check({"TESTFIRM001": firm} if firm is not None else {})

    def test_absent_is_off(self):
        self.assertFalse(self._read({"firm_id": "TESTFIRM001", "name": "Test"}))
        self.assertFalse(self._read(None))

    def test_true_and_false(self):
        self.assertTrue(self._read({config.LEDGER_CHECK_FIELD: True}))
        self.assertFalse(self._read({config.LEDGER_CHECK_FIELD: False}))

    def test_a_value_that_is_not_a_boolean_refuses(self):
        for value in ("false", "true", 0, 1, "", None, [], {}):
            with self.subTest(value=value):
                with self.assertRaises(RuntimeError) as caught:
                    self._read({config.LEDGER_CHECK_FIELD: value})
                self.assertIn(config.LEDGER_CHECK_FIELD, str(caught.exception))

    def test_the_key_is_exactly_this_and_written_once(self):
        """IntelliBooks writes it and the pipeline reads it, from two sessions."""
        self.assertEqual(config.LEDGER_CHECK_FIELD, "ledger_check")
        lines = source_guards.string_constants_equal_to(
            source_guards.tree_of("config.py"), "ledger_check")
        self.assertEqual(len(lines), 1, f"the key is written twice, at lines {lines}")

    def test_the_suite_runs_with_it_off_and_no_ledger_folder(self):
        self.assertFalse(config.LEDGER_CHECK)
        self.assertIsNone(config.LEDGER_DIR)

    def test_the_ledger_folder_is_not_read_when_off(self):
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop(config.LEDGER_DIR_VARIABLE, None)
            self.assertIsNone(config._ledger_dir(False))

    def test_on_with_no_ledger_folder_refuses_naming_the_variable(self):
        for value in (None, "", "relative\\ledger"):
            with self.subTest(value=value), patch.dict(os.environ, {}, clear=False):
                os.environ.pop(config.LEDGER_DIR_VARIABLE, None)
                if value is not None:
                    os.environ[config.LEDGER_DIR_VARIABLE] = value
                with self.assertRaises(RuntimeError) as caught:
                    config._ledger_dir(True)
                self.assertIn(config.LEDGER_DIR_VARIABLE, str(caught.exception))

    def test_on_with_an_absolute_folder_returns_it(self):
        with patch.dict(os.environ, {config.LEDGER_DIR_VARIABLE: str(Path.cwd() / "x")}):
            self.assertEqual(config._ledger_dir(True), Path.cwd() / "x")


# ---------------------------------------------------------------------------
# 3. Which clients.
# ---------------------------------------------------------------------------

class WhichClientsTest(TempFolders):

    def test_the_first_run_takes_every_client_including_one_with_no_saved_at(self):
        """Every client once on the first run after the setting is turned on.
        A books file saved before `savedAt` existed carries none, and it is
        still checked the first time."""
        self.f.save("Client_001")
        self.f.save("Client_002", saved_at=None)
        self.f.run(ledger_check.State())
        self.assertEqual(sorted(self.f.results()["clients"]), ["Client_001", "Client_002"])

    def test_a_result_file_from_an_earlier_process_does_not_stand_in_for_a_check(self):
        """The setting is read at start, so turning it on is a new process. A
        result file left on disk by an earlier process, the setting having been
        on, then off, then on again, must not make the first run skip anybody."""
        self.f.save("Client_001")
        self.f.save("Client_002")
        self.f.run(ledger_check.State())
        self.assertEqual(self.f.run(ledger_check.State()), ["Client_001", "Client_002"])

    def test_only_a_changed_client_is_checked_after_that(self):
        state = ledger_check.State()
        self.f.save("Client_001")
        self.f.save("Client_002")
        first = self.f.run(state)
        self.assertEqual(sorted(first), ["Client_001", "Client_002"])
        self.assertEqual(self.f.run(state), [], "an unchanged client was checked again")
        self.f.save("Client_002", saved_at="2026-11-20T15:00:00.000Z")
        self.assertEqual(self.f.run(state), ["Client_002"])

    def test_an_unchanged_client_keeps_its_earlier_result(self):
        state = ledger_check.State()
        self.f.save("Client_001")
        self.f.save("Client_002")
        self.f.run(state)
        before = self.f.results()["clients"]["Client_001"]
        self.f.save("Client_002", saved_at="2026-11-20T15:00:00.000Z")
        self.f.run(state)
        self.assertEqual(self.f.results()["clients"]["Client_001"], before)

    def test_a_client_whose_books_file_has_gone_drops_out(self):
        state = ledger_check.State()
        self.f.save("Client_001")
        gone = self.f.save("Client_002")
        self.f.run(state)
        gone.unlink()
        self.f.run(state)
        self.assertEqual(sorted(self.f.results()["clients"]), ["Client_001"])

    def test_backups_beside_the_books_are_not_clients(self):
        self.f.save("Client_001")
        for name in ("Client_001-books.json.bak-before-1910",
                     "TEST-books.json.superseded-2026-09-01"):
            (self.f.books_dir / name).write_text("{}", encoding="utf-8")
        self.f.run(ledger_check.State())
        self.assertEqual(sorted(self.f.results()["clients"]), ["Client_001"])


# ---------------------------------------------------------------------------
# 4. What it writes.
# ---------------------------------------------------------------------------

class WhatItWritesTest(TempFolders):

    def test_a_pass_writes_the_ledger_and_a_result_with_both_times(self):
        self.f.save("Client_001")
        self.f.run(ledger_check.State(), now=lambda: "2026-11-20T22:00:00+00:00")
        self.assertTrue((self.f.ledger_dir / "Client_001.beancount").exists())
        self.assertEqual(self.f.results(), {"clients": {"Client_001": {
            "client_id": "Client_001",
            "outcome": "passed",
            "reason": None,
            "checked_at": "2026-11-20T22:00:00+00:00",
            "ledger_generated_at": "2026-11-20T22:00:00+00:00",
            "books_saved_at": "2026-11-20T14:00:00.000Z",
            "ledger_file": str(self.f.ledger_dir / "Client_001.beancount"),
            # 2026-12-26, the check compares the screen. These books carry no
            # displayedTotals, so nothing is compared and the field says so.
            "displayed_totals": "absent",
            "displayed_saved_at": None,
            "differences": [],
            # 2026-12-27, the fingerprint. No block, so no fingerprint either.
            "displayed_fingerprint": "absent",
        }}})

    def test_a_generator_refusal_writes_no_ledger_and_gives_the_reason(self):
        self.f.save("Client_001", broken=True)
        self.f.run(ledger_check.State())
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["outcome"], "refused")
        self.assertIn("not nil", r["reason"])
        self.assertIsNone(r["ledger_generated_at"])
        self.assertFalse((self.f.ledger_dir / "Client_001.beancount").exists())

    def test_a_ledger_beancount_rejects_is_refused_with_its_reason(self):
        self.f.save("Client_001")
        bad = "2026-01-01 * \"x\"\n  Assets:Nowhere  1.00 GBP\n  Income:Nowhere  -1.00 GBP\n"
        with patch.object(ledger_check.generate_beancount, "generate", return_value=bad):
            self.f.run(ledger_check.State())
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["outcome"], "refused")
        self.assertIn("Assets:Nowhere", r["reason"])
        self.assertIsNotNone(r["ledger_generated_at"], "the file was written, so it was generated")

    def test_an_unreadable_books_file_is_refused_and_the_others_still_run(self):
        self.f.save("Client_001")
        (self.f.books_dir / "Client_002-books.json").write_text("{not json", encoding="utf-8")
        self.f.run(ledger_check.State())
        res = self.f.results()["clients"]
        self.assertEqual(res["Client_001"]["outcome"], "passed")
        self.assertEqual(res["Client_002"]["outcome"], "refused")

    def test_the_chart_comes_from_intellibooks_charts(self):
        """A code the books lack is read from the chart the books name, in the
        charts folder given, which is IntelliBooks' and not Intellibills' own."""
        b = books("Client_001")
        b["categories"] = [c for c in b["categories"] if c["code"] != "4000"]
        (self.f.books_dir / "Client_001-books.json").write_text(json.dumps(b), encoding="utf-8")
        (self.f.charts_dir / "TEST_CHART.csv").write_text(
            "code,name,type,sa103f_box,mtd_itsa_category,vat_default\n4000,Sales,income,,,\n",
            encoding="utf-8")
        self.f.run(ledger_check.State())
        self.assertEqual(self.f.results()["clients"]["Client_001"]["outcome"], "passed")

    def test_a_ledger_folder_beside_the_books_is_refused(self):
        """generate_beancount.py's own guard, guarded_root(), applied here."""
        self.f.ledger_dir = self.f.practice / "ledger"
        self.f.save("Client_001")
        self.f.run(ledger_check.State())
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["outcome"], "refused")
        self.assertFalse(self.f.ledger_dir.exists())


class TheFavaOptionPassesTheCheckTest(TempFolders):
    """The Fava option must not turn any client `refused`: check_one() loads
    every ledger through Beancount's own loader. With income and without."""

    def _expenses_only(self):
        b = books("Client_002")
        b["transactions"][0]["lines"] = [{"category": "9995", "amount": -97.48},
                                         {"accountId": "a1", "amount": 97.48}]
        path = self.f.books_dir / "Client_002-books.json"
        path.write_text(json.dumps(b), encoding="utf-8")
        return path

    def test_with_income_and_without_both_pass_and_carry_the_option(self):
        cases = {"with income": self.f.save("Client_001"), "without income": self._expenses_only()}
        for label, path in cases.items():
            with self.subTest(label):
                r = ledger_check.check_one(path, self.f.charts_dir, self.f.ledger_dir)
                self.assertEqual((r["outcome"], r["reason"]), ("passed", None))
                text = Path(r["ledger_file"]).read_text(encoding="utf-8")
                self.assertIn('custom "fava-option" "invert-income-liabilities-equity" "true"', text)


# ---------------------------------------------------------------------------
# 5. The log: a refusal, and nothing else.
# ---------------------------------------------------------------------------

class TheLogTest(TempFolders):

    def test_a_refusal_is_logged(self):
        self.f.save("Client_001", broken=True)
        with self.assertLogs(LOGGER, level="WARNING") as logs:
            self.f.run(ledger_check.State())
        self.assertEqual(len(logs.records), 1)
        self.assertIn("Client_001", logs.output[0])

    def test_a_pass_is_not_logged(self):
        self.f.save("Client_001")
        with self.assertNoLogs(LOGGER, level=logging.DEBUG):
            self.f.run(ledger_check.State())


# ---------------------------------------------------------------------------
# 6. Beancount is optional.
# ---------------------------------------------------------------------------

class WithoutBeancountTest(TempFolders):

    def test_a_missing_beancount_writes_the_file_and_skips_the_check(self):
        self.f.save("Client_001")
        with patch.dict(sys.modules, {"beancount": None, "beancount.loader": None}), \
                self.assertNoLogs(LOGGER, level=logging.DEBUG):
            self.f.run(ledger_check.State())
        r = self.f.results()["clients"]["Client_001"]
        self.assertEqual(r["outcome"], "skipped")
        self.assertIn("Beancount", r["reason"])
        self.assertIsNotNone(r["ledger_generated_at"])
        self.assertTrue((self.f.ledger_dir / "Client_001.beancount").exists())

    def test_nothing_imports_beancount_at_module_level(self):
        """Or the pipeline would refuse to start without it."""
        for parts in (("worker", "ledger_check.py"), ("app.py",), ("config.py",)):
            tree = source_guards.tree_of(*parts)
            for node in tree.body:
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                    self.assertFalse(any(n.startswith("beancount") for n in names),
                                     f"{'/'.join(parts)} imports beancount at module level")


# ---------------------------------------------------------------------------
# 7. Where it runs, and that it cannot abandon a run.
# ---------------------------------------------------------------------------

class WhereItRunsTest(unittest.TestCase):

    def _finally_of_process_once(self):
        tree = source_guards.tree_of("app.py")
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "process_once":
                for sub in ast.walk(node):
                    if isinstance(sub, ast.Try) and sub.finalbody:
                        return sub.finalbody
        self.fail("process_once has no try/finally")

    def test_after_the_status_file_and_before_run_complete_inside_a_guard(self):
        body = self._finally_of_process_once()
        order = []
        for i, stmt in enumerate(body):
            text = ast.unparse(stmt)
            if "_write_pipeline_status(" in text:
                order.append(("status", i))
            if isinstance(stmt, ast.Try) and "_check_ledgers()" in text:
                self.assertTrue(stmt.handlers, "the ledger check is not guarded")
                self.assertEqual(ast.unparse(stmt.handlers[0].type), "Exception")
                order.append(("ledger", i))
            if "run complete" in text:
                order.append(("complete", i))
        self.assertEqual([k for k, _ in order], ["status", "ledger", "complete"], order)

    def test_a_raise_inside_the_check_does_not_abandon_the_run(self):
        with TempEnvironment():
            saved = config.LEDGER_CHECK
            config.LEDGER_CHECK = True
            try:
                with patch.object(app, "scan_inbox", return_value=[]), \
                     patch.object(app, "fetch_emails_without_attachments", return_value=[]), \
                     patch.object(app, "fetch_new_messages", return_value=[]), \
                     patch.object(ledger_check, "run", side_effect=OSError("boom")), \
                     self.assertLogs("app", level="INFO") as logs:
                    app.process_once()
            finally:
                config.LEDGER_CHECK = saved
        self.assertTrue(any("boom" in line for line in logs.output), logs.output)
        self.assertTrue(any("run complete" in line for line in logs.output), logs.output)


if __name__ == "__main__":
    unittest.main()
