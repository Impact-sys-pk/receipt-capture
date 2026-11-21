r"""The on-demand ledger check, one client. Item 70, amendments 627, 628 and 631.

`PROMPT_claude_code_2026-11-21_the_on_demand_ledger_check.md`.

`check_ledger.py` is what `Ledger.bat` runs. **It must use the automatic
route's code and not a copy of it**, so the per-client check, its guard and the
enumeration of books files all come from `worker\ledger_check.py`, and a
source guard below holds that.

**The first class is the boundary rule**, proved the way item 69's off test in
`tests\test_ledger_check.py` proves it: an audit hook records every `open()`,
`os.listdir()` and `os.scandir()` under the IntelliBooks folder while the script
runs, with a positive control so the off test cannot pass by the hook seeing
nothing.

Nothing here reaches the live books or `C:\IntelliBooks\ledger\`.
"""

import ast
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
import source_guards

import check_ledger
from worker import ledger_check
# Not test classes, so importing them does not collect the tests twice. The
# hook is the one item 69's off test uses, installed once by that module.
from test_ledger_check import Folders, books, watching

SAVED = "2026-11-20T14:00:00.000Z"
NOW = "2026-11-21T09:00:00+00:00"


def _fixed_now():
    return NOW


class Run:
    """The outcome of one call: the exit code and every line printed."""

    def __init__(self, code, text):
        self.code = code
        self.text = text
        self.lines = text.splitlines()

    def line(self, key):
        found = [ln for ln in self.lines if ln.startswith(key + ": ")]
        if len(found) != 1:
            raise AssertionError(f"expected one {key!r} line, got {found} in:\n{self.text}")
        return found[0][len(key) + 2:]


def check(f: Folders, client_id, **kw):
    out = io.StringIO()
    code = check_ledger.check(client_id, books_dir=f.books_dir, charts_dir=f.charts_dir,
                              ledger_dir=f.ledger_dir, now=kw.pop("now", _fixed_now),
                              out=out, **kw)
    return Run(code, out.getvalue())


class TempFolders(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.f = Folders(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()


class ConfiguredPractice(unittest.TestCase):
    """`config` pointed at a temp practice, so `main()` runs whole.

    The roots are patched rather than the shared session ones written to, so a
    books file left here cannot reach any other test.
    """

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        base = Path(self._tmp.name)
        self.intellibooks = base / "practice" / "IntelliBooks"
        self.books_dir = self.intellibooks / config.LEDGER_BOOKS_FOLDER_NAME
        self.charts_dir = self.intellibooks / config.LEDGER_CHARTS_FOLDER_NAME
        self.intellibills = base / "practice" / "Intellibills"
        self.ledger_dir = base / "ledger-outside"
        self.books_dir.mkdir(parents=True)
        self.charts_dir.mkdir(parents=True)
        self.intellibills.mkdir(parents=True)
        self._patches = [patch.object(config, "INTELLIBOOKS_ROOT", self.intellibooks),
                         patch.object(config, "INTELLIBILLS_ROOT", self.intellibills)]
        for p in self._patches:
            p.start()

    def tearDown(self):
        for p in reversed(self._patches):
            p.stop()
        self._tmp.cleanup()

    def setting(self, on):
        p = patch.multiple(config, LEDGER_CHECK=on, LEDGER_DIR=self.ledger_dir if on else None)
        p.start()
        self._patches.append(p)

    def save(self, client_id, b=None):
        b = b if b is not None else books(client_id, saved_at=SAVED)
        (self.books_dir / f"{client_id}-books.json").write_text(json.dumps(b), encoding="utf-8")

    def main(self, argv):
        out = io.StringIO()
        code = check_ledger.main(argv, now=_fixed_now, out=out)
        return Run(code, out.getvalue())


# ---------------------------------------------------------------------------
# 1. F21 off reads nothing under IntelliBooks. Both routes, Paul's decision of
#    2026-11-21.
# ---------------------------------------------------------------------------

class OffReadsNothingTest(ConfiguredPractice):

    def test_with_the_setting_off_nothing_under_intellibooks_is_opened(self):
        self.save("Client_001")
        self.setting(False)
        with watching(self.intellibooks) as seen:
            run = self.main(["Client_001"])
        self.assertEqual(list(seen), [], f"the script touched IntelliBooks with the setting off: {seen}")
        self.assertEqual(run.code, check_ledger.EXIT_LEDGER_CHECK_OFF)
        self.assertFalse(self.ledger_dir.exists(), "a ledger folder was made with the setting off")

    def test_the_hook_sees_the_books_being_read_when_it_is_on(self):
        """The positive control, without which the test above cannot fail."""
        self.save("Client_001")
        self.setting(True)
        with watching(self.intellibooks) as seen:
            run = self.main(["Client_001"])
        opened = [p for e, p in seen if e == "open" and p.endswith("client_001-books.json")]
        self.assertTrue(opened, f"the hook saw no read of the books: {seen}")
        self.assertEqual(run.code, check_ledger.EXIT_PASSED, run.text)

    def test_the_refusal_names_the_switch_as_it_appears_on_screen(self):
        self.setting(False)
        run = self.main(["Client_001"])
        self.assertEqual(run.line("Ledger check for Client_001"), "off")
        for words in ("Firm Settings", "IntelliBooks Settings", "Ledger check"):
            self.assertIn(words, run.text)
        self.assertIn(str(config.FIRMS_JSON), run.text)


# ---------------------------------------------------------------------------
# 2. Where it reads from: the same answers the pipeline uses.
# ---------------------------------------------------------------------------

class WhereItReadsTest(ConfiguredPractice):

    def test_the_ledger_goes_to_the_pipelines_ledger_folder(self):
        self.save("Client_001")
        self.setting(True)
        run = self.main(["Client_001"])
        self.assertEqual(run.code, check_ledger.EXIT_PASSED, run.text)
        target = self.ledger_dir / "Client_001.beancount"
        self.assertTrue(target.exists())
        self.assertEqual(run.line("Ledger file"), str(target))

    def test_the_chart_comes_from_intellibooks_charts(self):
        """A code the books lack is found only in IntelliBooks' own chart."""
        b = books("Client_001", saved_at=SAVED)
        b["categories"] = [c for c in b["categories"] if c["code"] != "4000"]
        self.save("Client_001", b)
        (self.charts_dir / "TEST_CHART.csv").write_text(
            "code,name,type,sa103f_box,mtd_itsa_category,vat_default\n4000,Sales,income,,,\n",
            encoding="utf-8")
        self.setting(True)
        run = self.main(["Client_001"])
        self.assertEqual(run.code, check_ledger.EXIT_PASSED, run.text)

    def test_nothing_is_written_in_intellibills_including_the_result_file(self):
        """The pipeline owns `ledger-check.json`. This route prints and exits.

        A folder of this test's own, so an earlier test cannot have left the
        file behind. The first draft compared the session's shared folder
        before and after, and a mutation writing the file went uncaught.
        """
        self.save("Client_001")
        self.setting(True)
        run = self.main(["Client_001"])
        self.assertEqual(run.code, check_ledger.EXIT_PASSED, run.text)
        self.assertEqual(list(self.intellibills.iterdir()), [])


# ---------------------------------------------------------------------------
# 3. The outcomes, their exit codes and their words.
# ---------------------------------------------------------------------------

class OutcomesTest(TempFolders):

    def test_a_pass(self):
        self.f.save("Client_001", saved_at=SAVED)
        run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_PASSED)
        self.assertEqual(run.line("Ledger check for Client_001"), "passed")
        self.assertEqual(run.line("Reason"), "none")
        self.assertEqual(run.line("Ledger file"), str(self.f.ledger_dir / "Client_001.beancount"))
        self.assertEqual(run.line("Ledger written"), "yes, by this check")
        self.assertEqual(run.line("Books last saved"), "2026-11-20 14:00:00 GMT (UK time)")
        self.assertEqual(run.line("Checked at"), "2026-11-21 09:00:00 GMT (UK time)")

    def test_times_are_shown_in_uk_time_and_say_so_in_summer(self):
        self.f.save("Client_001", saved_at="2026-07-01T12:00:00.000Z")
        run = check(self.f, "Client_001", now=lambda: "2026-07-01T12:30:00+00:00")
        self.assertEqual(run.line("Books last saved"), "2026-07-01 13:00:00 BST (UK time)")
        self.assertEqual(run.line("Checked at"), "2026-07-01 13:30:00 BST (UK time)")

    def test_books_with_no_saved_at_say_so(self):
        self.f.save("Client_001", saved_at=None)
        run = check(self.f, "Client_001")
        self.assertEqual(run.line("Books last saved"), "not recorded in the books")

    def test_a_generator_refusal(self):
        self.f.save("Client_001", broken=True)
        run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_REFUSED)
        self.assertEqual(run.line("Ledger check for Client_001"), "refused")
        self.assertIn("not nil", run.line("Reason"))
        self.assertTrue(run.line("Ledger written").startswith("no"))
        self.assertFalse((self.f.ledger_dir / "Client_001.beancount").exists())

    def test_a_ledger_beancount_rejects(self):
        self.f.save("Client_001")
        bad = "2026-01-01 * \"x\"\n  Assets:Nowhere  1.00 GBP\n  Income:Nowhere  -1.00 GBP\n"
        with patch.object(ledger_check.generate_beancount, "generate", return_value=bad):
            run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_REFUSED)
        self.assertIn("Assets:Nowhere", run.line("Reason"))

    def test_beancount_missing_is_skipped(self):
        self.f.save("Client_001")
        with patch.dict(sys.modules, {"beancount": None, "beancount.loader": None}):
            run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_SKIPPED)
        self.assertEqual(run.line("Ledger check for Client_001"), "skipped")
        reason = run.line("Reason")
        self.assertIn("requirements.txt", reason)
        self.assertNotIn("requirements-dev.txt", reason)

    def test_a_ledger_folder_beside_the_books_is_refused_by_the_shared_guard(self):
        self.f.ledger_dir = self.f.practice / "ledger"
        self.f.save("Client_001")
        run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_REFUSED)
        self.assertIn("beside the books", run.line("Reason"))
        self.assertFalse(self.f.ledger_dir.exists())

    def test_no_books_file_says_so_and_stops(self):
        self.f.save("Client_001")
        (self.f.books_dir / "Client_002-books.json.bak-before-1910").write_text("{}", encoding="utf-8")
        for asked in ("Client_002", "Client_009", "..\\Intellibills\\x", "Client_001-books.json"):
            with self.subTest(asked=asked):
                run = check(self.f, asked)
                self.assertEqual(run.code, check_ledger.EXIT_NO_SUCH_CLIENT, run.text)
                self.assertEqual(run.line(f"Ledger check for {asked}"), "no books file")
                self.assertIn(str(self.f.books_dir), run.text)
                self.assertEqual(run.line("Books files there"), "Client_001")
                self.assertNotIn("Traceback", run.text)
        self.assertFalse(self.f.ledger_dir.exists())

    def test_an_empty_books_folder_says_none(self):
        run = check(self.f, "Client_001")
        self.assertEqual(run.code, check_ledger.EXIT_NO_SUCH_CLIENT)
        self.assertEqual(run.line("Books files there"), "none")


# ---------------------------------------------------------------------------
# 4. The arguments, and a pipeline configuration that will not load.
# ---------------------------------------------------------------------------

class CannotStartTest(unittest.TestCase):

    def _main(self, argv):
        out = io.StringIO()
        return Run(check_ledger.main(argv, now=_fixed_now, out=out), out.getvalue())

    def test_one_client_id_and_only_one(self):
        for argv in ([], ["Client_001", "Client_002"], [""], ["  "]):
            with self.subTest(argv=argv):
                run = self._main(argv)
                self.assertEqual(run.code, check_ledger.EXIT_CANNOT_START)
                self.assertIn("Usage", run.text)

    def test_a_settings_refusal_is_printed_rather_than_raised(self):
        """`config` refuses at import, for example F21 on and no
        INTELLIBILLS_LEDGER_DIR. That is words on screen, not a traceback."""
        with patch.object(check_ledger, "_load_config",
                          side_effect=RuntimeError("INTELLIBILLS_LEDGER_DIR is required")):
            run = self._main(["Client_001"])
        self.assertEqual(run.code, check_ledger.EXIT_CANNOT_START)
        self.assertIn("INTELLIBILLS_LEDGER_DIR is required", run.text)
        self.assertNotIn("Traceback", run.text)


class ExitCodesTest(unittest.TestCase):

    def test_each_outcome_has_its_own_code_and_none_is_a_crash(self):
        """1 is what Python exits with on an uncaught exception, so it means
        none of these."""
        codes = [check_ledger.EXIT_PASSED, check_ledger.EXIT_REFUSED, check_ledger.EXIT_SKIPPED,
                 check_ledger.EXIT_NO_SUCH_CLIENT, check_ledger.EXIT_LEDGER_CHECK_OFF,
                 check_ledger.EXIT_CANNOT_START]
        self.assertEqual(len(set(codes)), len(codes), codes)
        self.assertNotIn(1, codes)
        self.assertEqual(check_ledger.EXIT_PASSED, 0)


# ---------------------------------------------------------------------------
# 5. One check, not two.
# ---------------------------------------------------------------------------

class OneCheckNotTwoTest(unittest.TestCase):

    def _calls(self, *parts):
        tree = source_guards.tree_of(*parts)
        names = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                names.append(ast.unparse(node.func))
        return tree, names

    def test_the_script_calls_the_shared_check_and_never_the_generator(self):
        tree, calls = self._calls("check_ledger.py")
        self.assertEqual(calls.count("ledger_check.check_one"), 1, calls)
        self.assertEqual(calls.count("ledger_check.books_files"), 1, calls)
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        attrs = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        self.assertNotIn("generate_beancount", names | attrs,
                         "check_ledger.py reaches the generator itself, so its guard is a copy")
        self.assertNotIn("guarded_root", attrs)

    def test_the_automatic_route_calls_the_same_two(self):
        _, calls = self._calls("worker", "ledger_check.py")
        self.assertEqual(calls.count("check_one"), 1, calls)
        self.assertEqual(calls.count("books_files"), 1, calls)
        self.assertNotIn("_check_one", calls)


if __name__ == "__main__":
    unittest.main()
