"""CLIENTS_ROOT is the firm's `client_top_folder`, and it has no default.

**The change this tests, 2026-09-07. Sub-step 10e.14, piece three.** `config.py`
composed the client top folder as `PRACTICE_ROOT / "Clients"`, so the word
`Clients` was written into the pipeline and a firm whose top folder is called
anything else needed a code change. It is now read from `client_top_folder` on
the firm record in `Intellibills\\firms.json`, which
`IntelliBooks-Desktop-v3.html` writes and refuses to save as a relative path.

**Why it refuses rather than defaults**, and it is the rule this project has
applied every other time: amendment 245 made the two roots required and
absolute, sub-steps 10d.13, 10d.17 and 10d.19 removed silent fallbacks one at a
time, and amendment 253 made all four SMTP settings required. **A default here
would also keep the literal `"Clients"` in `config.py`, which is the thing this
sub-step exists to remove.** What refusing costs is that a `firms.json` with no
`client_top_folder` will not start the pipeline, a fresh checkout included.

**Why a subprocess and not `importlib.reload`**, and the reasoning is
`tests/test_required_roots.py`'s: `config` is imported by `conftest.py` before
any test module and by twenty modules under `worker`, so a reload would
recompute constants other modules are already holding, and a reload that
succeeded would re-run the `mkdir` block. A fresh process is also the real
failure, which is an import on an installation whose firm record has not been
filled in.

**`dotenv` is stubbed out in the child**, as in the two files above, so the
child's environment is exactly what this file gives it and nothing is put back
from `.env` behind the test's back.
"""

import ast
import json

from live_paths import TEMP_CLIENT_FOLDERS  # D6, 2026-11-29
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

CHILD = (
    "import sys, types\n"
    "stub = types.ModuleType('dotenv')\n"
    "stub.load_dotenv = lambda *a, **k: None\n"
    "sys.modules['dotenv'] = stub\n"
    "import config\n"
    "print('IMPORTED', config.CLIENTS_ROOT)\n"
)

FIELD = "client_top_folder"

#: A record with everything a firm has today except the field under test, so a
#: refusal cannot be blamed on a record that was malformed for another reason.
FIRM = {
    "firm_id": "TESTFIRM001",
    "name": "Test Firm",
    "email": "bills@example.com",
    "phone_app_url": "https://example.invalid",
    # Added 2026-09-09 by stage 1 piece 3. `_publish_destination()` refuses a
    # record without it, and this file's whole AcceptedTest class asks for an
    # import that succeeds, so the field has to be here for those tests to be
    # about the field they name. It is deliberately not the live `Incoming`:
    # nothing here reads the value and a distinct one keeps the two files'
    # failures apart.
    "publish_destinations": {"intellibooks": "Published"},
    # Added 2026-09-09 by stage 4, F16 and sub-step 10f.12, and here for the
    # same reason as the field above it: `_client_copy_trigger()` refuses a
    # record without it. Amendment 294 predicted exactly this cost, which is
    # why the Firm Settings box and Paul's value were built before the reader.
    "client_copy_trigger": "publish",
    # Added 2026-11-29, D6, for the same reason again: `_client_folders()`
    # refuses a record without it.
    "client_folders": dict(TEMP_CLIENT_FOLDERS),
}


def write_firms(practice_root: Path, records) -> Path:
    """Write `Intellibills\\firms.json` under this practice root.

    `records` of None writes no file at all, which is a different state from a
    file holding a record with no field, and both are refused.
    """
    directory = Path(practice_root) / "Intellibills"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "firms.json"
    if records is not None:
        path.write_text(json.dumps({"version": 1, "firms": records}, indent=2),
                        encoding="utf-8")
    return path


def _swallowed_calls(function):
    """The names called inside a `try` that has a handler, in this function.

    A call whose exception is caught does not make its caller refuse, which is
    what separates `load_clients()` from `reload_clients_if_changed()`: both
    call something that raises, and only the second catches it.
    """
    swallowed = set()
    for node in ast.walk(function):
        if not isinstance(node, ast.Try) or not node.handlers:
            continue
        for guarded in node.body:
            for inner in ast.walk(guarded):
                if isinstance(inner, ast.Call):
                    swallowed.add(ast.unparse(inner.func))
    return swallowed


def refusing_functions(tree):
    """Every module-level function in `config.py` that can refuse.

    **Derived rather than listed, and that is the point of it.** The guard
    below used to hold five names typed out by hand, and its own docstring
    said a refusal of an unlisted shape would pass in silence. It did: a
    mutation adding a fresh refusing helper below the `mkdir` block passed all
    822 tests on 2026-09-09.

    A function refuses if it contains a `raise`, or if it calls one that does
    and does not catch it. The delegation pass runs to a fixpoint, so a chain
    of any length is followed.

    **Over-including is safe here and under-including is not**, which is why
    the rule is the loose one. An extra name can only add lines that must sit
    above the `mkdir` block, so at worst the guard becomes stricter and fails
    loudly. A missing name is the silence this replaces.
    """
    functions = {node.name: node for node in tree.body
                 if isinstance(node, ast.FunctionDef)}
    refusing = {name for name, node in functions.items()
                if any(isinstance(inner, ast.Raise) for inner in ast.walk(node))}
    changed = True
    while changed:
        changed = False
        for name, node in functions.items():
            if name in refusing:
                continue
            called = {ast.unparse(call.func) for call in ast.walk(node)
                      if isinstance(call, ast.Call)}
            if (called - _swallowed_calls(node)) & refusing:
                refusing.add(name)
                changed = True
    return refusing


def import_config(tmp: Path, records, cwd=None):
    """Import config in a fresh process against a practice root we control."""
    practice = tmp / "practice"
    unsynced = tmp / "unsynced"
    practice.mkdir(parents=True, exist_ok=True)
    write_firms(practice, records)
    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["INTELLIBILLS_PRACTICE_ROOT"] = str(practice)
    env["INTELLIBILLS_UNSYNCED_ROOT"] = str(unsynced)
    return subprocess.run([sys.executable, "-c", CHILD], env=env,
                          cwd=str(cwd or tmp), capture_output=True, text=True)


class AcceptedTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_the_stored_path_is_the_client_top_folder(self):
        """The control, and it is not optional.

        Every test in the class below asserts that an import failed. Without
        this one they would all pass against a child that could not start at
        all.
        """
        wanted = self.tmp / "practice" / "Klienten"
        result = import_config(self.tmp, [dict(FIRM, **{FIELD: str(wanted)})])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"IMPORTED {wanted}", result.stdout)

    def test_the_word_clients_is_not_required_anywhere_in_the_value(self):
        # The deliverable in one assertion: a firm whose top folder is called
        # something else works with no code change.
        wanted = self.tmp / "practice" / "Customer Files"
        result = import_config(self.tmp, [dict(FIRM, **{FIELD: str(wanted)})])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"IMPORTED {wanted}", result.stdout)

    def test_a_good_import_still_makes_the_five_directories(self):
        """The counterpart to `test_the_refusal_creates_nothing_at_all`.

        Moving the `mkdir` block below the last refusal on 2026-09-07 could as
        easily have moved it somewhere that never runs, and **nothing in the
        suite would have noticed**: every test that touches those folders makes
        its own. The two tests together pin both halves, that the block is
        below every check and that it is still reached.

        Found by checking the move rather than by a test going red, which is
        the disclosure: the gap existed before this change and this closes it.
        """
        wanted = self.tmp / "practice" / "Klienten"
        result = import_config(self.tmp, [dict(FIRM, **{FIELD: str(wanted)})])
        self.assertEqual(result.returncode, 0, result.stderr)

        intellibills = self.tmp / "practice" / "Intellibills"
        unsynced = self.tmp / "unsynced"
        for made in (intellibills, intellibills / "Documents",
                     intellibills / "Backups", unsynced / "db",
                     unsynced / "logs"):
            with self.subTest(directory=made.name):
                self.assertTrue(made.is_dir(),
                                f"{made} was not created, so config.py's mkdir "
                                "block is no longer reached at import")

    def test_a_firm_that_is_not_FIRM001_works(self):
        """The behavioural half of the DEFAULT_FIRM_ID guard below.

        Mutating `next(iter(firms.items()))` to `firms.get(DEFAULT_FIRM_ID, {})`
        on 2026-09-07 was caught by the source-level test alone, because the
        one firm the suite wrote happened to be FIRM001, so naming it and
        taking the only one gave the same answer. **Since flag F6 of
        2026-11-14 the suite's firm is `TESTFIRM001`**, so the two now differ
        in every test as well, and this one still pins the case directly. This is the case where they
        differ: another firm's installation has another firm's id and must not
        need this repository's default to match it.
        """
        wanted = self.tmp / "practice" / "Dossiers"
        result = import_config(
            self.tmp,
            [dict(FIRM, firm_id="FIRM042", **{FIELD: str(wanted)})])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"IMPORTED {wanted}", result.stdout)

    def test_it_need_not_sit_under_the_practice_root(self):
        # Sub-step 10e.14: it is an absolute path in its own right. The firm's
        # filing structure is not storage this product owns.
        wanted = self.tmp / "elsewhere" / "Clients"
        result = import_config(self.tmp, [dict(FIRM, **{FIELD: str(wanted)})])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(f"IMPORTED {wanted}", result.stdout)
        self.assertFalse(wanted.exists(),
                         "importing config must not create the firm's folder")


class RefusalTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _refused(self, records):
        result = import_config(self.tmp, records)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("RuntimeError", result.stderr)
        return result.stderr

    def test_a_record_with_no_field_is_refused(self):
        stderr = self._refused([dict(FIRM)])
        self.assertIn(FIELD, stderr, "the message must name the field")
        self.assertIn("firms.json", stderr, "the message must name the file")

    def test_an_empty_value_is_refused(self):
        stderr = self._refused([dict(FIRM, **{FIELD: ""})])
        self.assertIn(FIELD, stderr)

    def test_a_blank_value_is_refused(self):
        stderr = self._refused([dict(FIRM, **{FIELD: "   "})])
        self.assertIn(FIELD, stderr)

    def test_a_relative_value_is_refused(self):
        # A relative one would file client documents where nobody looks, and on
        # Linux a Windows path string is relative, which is the fourth trap in
        # CLAUDE.md holding for this field as it does for the two roots.
        stderr = self._refused([dict(FIRM, **{FIELD: "Clients"})])
        self.assertIn(FIELD, stderr)
        self.assertIn("'Clients'", stderr,
                      "the message must quote the value it read")

    def test_no_firms_json_at_all_is_refused(self):
        stderr = self._refused(None)
        self.assertIn(FIELD, stderr)
        self.assertIn("firms.json", stderr)

    def test_an_empty_firms_list_is_refused(self):
        stderr = self._refused([])
        self.assertIn("firms.json", stderr)

    def test_two_firms_are_refused_with_a_plain_message(self):
        # Local multi-firm is not built and will not be built. Paul's decision
        # of 2026-08-20, amendment 117 and section 1 of
        # 2026-09-01_DESIGN_cloud_multi_firm.md.
        records = [
            dict(FIRM, **{FIELD: str(self.tmp / "practice" / "Clients")}),
            dict(FIRM, firm_id="FIRM002",
                 **{FIELD: str(self.tmp / "practice" / "Others")}),
        ]
        stderr = self._refused(records)
        self.assertIn("firms.json", stderr)
        self.assertIn("TESTFIRM001", stderr)
        self.assertIn("FIRM002", stderr)

    def test_the_refusal_creates_no_client_folder(self):
        # Whatever else a refusal does, it must not build the folder it is
        # refusing to be told about.
        wanted = self.tmp / "practice" / "Clients"
        self._refused([dict(FIRM)])
        self.assertFalse(wanted.exists())

    def test_the_refusal_creates_nothing_at_all(self):
        """Every refusal precedes every mkdir. Paul's instruction, 2026-09-07.

        The wider form of the test above, and it was red when written. This
        refusal was the one exception in `config.py`: both root checks and all
        four SMTP checks already sat above the `mkdir` block, and only
        `_client_top_folder()` ran below it, so an installation with no
        `client_top_folder` built five directories and then refused.

        It is the property `_required_root()`'s own docstring states, that the
        check is the definition and cannot run after the folders are made, and
        it is the reason `tests/test_required_roots.py` has a whole class
        called `ChecksRunBeforeTheFoldersAreMadeTest`.

        What the harness itself made is excluded by naming it: `import_config()`
        creates the practice root and `Intellibills\\` to put `firms.json` in.
        Everything else appearing under either root is `config.py`'s doing.
        """
        practice = self.tmp / "practice"
        unsynced = self.tmp / "unsynced"
        self._refused([dict(FIRM)])

        self.assertFalse(unsynced.exists(),
                         "config made the unsynced root before refusing; it "
                         f"holds {[p.name for p in unsynced.iterdir()] if unsynced.is_dir() else []}")
        self.assertEqual(
            sorted(p.name for p in (practice / "Intellibills").iterdir()),
            ["firms.json"],
            "only the firms.json this test wrote may be under Intellibills\\; "
            "anything else is a folder config made before refusing")
        self.assertEqual(
            sorted(p.name for p in practice.iterdir()), ["Intellibills"])


class NoDefaultSurvivesInTheSourceTest(unittest.TestCase):
    """A fallback reintroduced later would make every test above pass.

    Each of them writes a firm record, and a default would simply answer in its
    place. This reads the source instead, which is the check the behavioural
    tests cannot make. It is the same guard tests/test_required_roots.py and
    tests/test_required_smtp.py keep over the roots and the SMTP settings.
    """

    def setUp(self):
        self.source = (REPO_ROOT / "config.py").read_text(encoding="utf-8")
        self.tree = ast.parse(self.source)

    def test_config_composes_no_path_from_the_word_clients(self):
        """The literal this sub-step exists to remove.

        A `"Clients"` inside a BinOp with `/` is a composed path, which is the
        thing that is gone. Prose mentioning the folder is not, so this looks at
        the shape rather than at the word.

        The segment is compared whole rather than searched for. A substring test
        also matched `INTELLIBILLS_ROOT / "clients.json"`, which is the client
        registry file and has nothing to do with the top folder. Caught while
        writing this test, on its first red run.
        """
        offenders = []
        for node in ast.walk(self.tree):
            if not isinstance(node, ast.BinOp) or not isinstance(node.op, ast.Div):
                continue
            for side in (node.left, node.right):
                if (isinstance(side, ast.Constant)
                        and isinstance(side.value, str)
                        and side.value.strip().lower() == "clients"):
                    offenders.append(ast.unparse(node))
        self.assertEqual(offenders, [],
                         f"config.py still composes a client folder path: {offenders}")

    def test_clients_root_is_not_assigned_from_the_practice_root(self):
        assigned = [
            node.value for node in self.tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "CLIENTS_ROOT"
                    for t in node.targets)
        ]
        self.assertEqual(len(assigned), 1, "CLIENTS_ROOT is assigned once")
        source = ast.unparse(assigned[0])
        self.assertNotIn("PRACTICE_ROOT", source,
                         f"CLIENTS_ROOT is still composed: {source}")

    def test_the_default_firm_id_is_not_used_to_pick_the_record(self):
        """Sub-step 10d.19 stopped DEFAULT_FIRM_ID being a fallback.

        Picking the firm record with it would revive it as one. The record is
        taken because there is exactly one, never because it is named.

        The docstring is dropped before the comparison. This test read the whole
        unparsed function on its first green run and failed on the docstring's
        own sentence saying DEFAULT_FIRM_ID is not used here, which is prose
        rather than code. A check on what a function does must not read its
        explanation of what it does not do.
        """
        picker = None
        for node in ast.walk(self.tree):
            if isinstance(node, ast.FunctionDef) and node.name == "_client_top_folder":
                picker = node
        self.assertIsNotNone(picker, "config.py has no _client_top_folder()")
        statements = [n for n in picker.body if not (
            isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant)
            and isinstance(n.value.value, str))]
        body = "\n".join(ast.unparse(n) for n in statements)
        self.assertNotIn("DEFAULT_FIRM_ID", body)
        self.assertNotIn("FIRM001", body)

    def test_every_refusal_sits_above_every_mkdir(self):
        """The ordering, read off the source rather than inferred from one case.

        `test_the_refusal_creates_nothing_at_all` proves it for the client top
        folder. This proves it for every refusal `config.py` makes today, which
        is the set claim, and it catches a **new** refusal being added below the
        `mkdir` block rather than only this one moving back.

        **The helper names are derived from the module, not listed here.
        Changed 2026-09-09.** ~~The four helper calls and `os.environ[...]` are
        every way this module raises today. A new shape needs adding here, and
        the failure would be silence.~~ **They were listed by hand and the
        silence was real**: adding `_publish_destination` on 2026-09-09 was a
        manual step nothing would have prompted, and a mutation adding a fresh
        refusing helper below the `mkdir` block passed all 822 tests. See
        `refusing_functions()` above.

        **What it still does not catch, stated because a check whose limits are
        unwritten gets trusted too far.** Two things. A refusal that is neither
        a call to a module-level function nor `os.environ[...]`, an inline
        `raise` at module level for instance. And a refusal reached through a
        call this test cannot see, such as a method on an imported object.
        """
        helpers = refusing_functions(self.tree)
        self.assertIn("_required_root", helpers,
                      "the derivation found no known refusal, so it has broken "
                      "and this test is passing for the wrong reason")
        refusals = {}
        mkdirs = {}
        for node in self.tree.body:
            if isinstance(node, ast.Assign):
                for inner in ast.walk(node.value):
                    if (isinstance(inner, ast.Call)
                            and isinstance(inner.func, ast.Name)
                            and inner.func.id in helpers):
                        refusals[node.lineno] = ast.unparse(node.targets[0])
                    if (isinstance(inner, ast.Subscript)
                            and ast.unparse(inner.value) == "os.environ"):
                        refusals[node.lineno] = ast.unparse(node.targets[0])
            if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Attribute)
                    and node.value.func.attr == "mkdir"):
                mkdirs[node.lineno] = ast.unparse(node.value.func.value)

        self.assertTrue(refusals, "no refusal found; the shapes have moved")
        self.assertTrue(mkdirs, "no module-level mkdir found; the block moved")
        last_refusal = max(refusals)
        first_mkdir = min(mkdirs)
        self.assertGreater(
            first_mkdir, last_refusal,
            f"{mkdirs[first_mkdir]}.mkdir() at line {first_mkdir} runs before "
            f"{refusals[last_refusal]} at line {last_refusal} can refuse, so a "
            f"misconfigured installation makes folders and then fails. "
            f"Refusals: {sorted(refusals.items())}. mkdirs: {sorted(mkdirs.items())}.")

    def test_the_derivation_finds_every_helper_that_was_listed_by_hand(self):
        """The five names the guard used to carry, so nothing was lost.

        A derivation that returned an empty set would make
        `test_every_refusal_sits_above_every_mkdir` pass against anything, and
        that test's own guard against it only checks one name.
        """
        was_listed_by_hand = {"_required_root", "_required", "_required_int",
                              "_client_top_folder", "_publish_destination"}
        self.assertEqual(was_listed_by_hand - refusing_functions(self.tree), set())

    def test_the_derivation_also_finds_the_two_registry_loaders(self):
        """What the hand-written list was missing on the day it was replaced.

        `_read_registry()` raises on unreadable JSON and neither loader catches
        it, read in `config.py`, so both can stop an import. Both are called at
        module level and both sit above the `mkdir` block already, so nothing
        moves; the guard simply now holds them there.
        """
        found = refusing_functions(self.tree)
        self.assertIn("_read_registry", found)
        self.assertIn("load_clients", found)
        self.assertIn("load_firms", found)

    def test_a_function_that_catches_what_it_calls_does_not_refuse(self):
        """`reload_clients_if_changed()` is the case that separates the two.

        It calls `load_clients()`, which can raise, and catches it, because it
        runs inside the poll loop and an exception there would end the run. A
        delegation rule that ignored `try` would call it a refusal, and the
        over-inclusion would be harmless but wrong.
        """
        self.assertNotIn("reload_clients_if_changed", refusing_functions(self.tree))

    def test_the_derivation_follows_a_chain(self):
        # Driven on a module written here, because config.py has no three-deep
        # chain today and a rule with no test is a rule nobody can rely on.
        tree = ast.parse(
            "def a():\n    raise ValueError('no')\n\n"
            "def b():\n    return a()\n\n"
            "def c():\n    return b()\n\n"
            "def d():\n    return 1\n\n"
            "def e():\n    try:\n        return c()\n    except Exception:\n        return None\n"
        )
        self.assertEqual(refusing_functions(tree), {"a", "b", "c"})

    def test_the_field_name_is_stated_once(self):
        # Two products built by two sessions that cannot see each other have to
        # agree on this key, which is why amendment 261 fixed it in the design
        # document. One constant, so a rename cannot go half done.
        declaration = 'CLIENT_TOP_FOLDER_FIELD = "client_top_folder"'
        # A bare assertIn here prints the whole of config.py on failure, which
        # is 20 KB of haystack for a one-line claim. Caught on the first red run.
        self.assertTrue(declaration in self.source,
                        f"config.py does not declare {declaration}")
        self.assertEqual(self.source.count('"client_top_folder"'), 1,
                         "the field name is a literal in more than one place")


class MkdirMembershipTest(unittest.TestCase):
    """Which folders `config.py` creates at import, named rather than counted.

    **Paul's decision, 2026-09-14, on flag 8.4 of
    `2026-09-12_REPORT_claude_code_exports_dir.md`.** Nothing held this.
    `test_every_refusal_sits_above_every_mkdir` above reads the same block and
    asks a different question, whether every refusal precedes every `mkdir`, and
    it passes with any number of lines in the block including one. **Measured
    rather than argued at the time: removing a `mkdir` line left all 1458 tests
    green.** Any of the folders could have gone and nothing would have said so
    until a first run failed on a folder that was not there.

    **Two tests over one block, each with one job.** The ordering test is
    unchanged.

    ## Named, not counted, and this project has the receipts for why

    A count passes when one folder is swapped for another, which is the failure
    this exists to catch. It also goes stale silently, and on this block it has
    done so repeatedly: **the brief for this test said "the six as they stand
    today" and the answer was already seven when it was written.** Enumerated
    from the syntax tree across the last twelve commits that touched
    `config.py`: five until `8762250` on 2026-09-09, six until `ce520f7` on
    2026-09-14, seven since. `ce520f7` is step 10r, which landed the same day
    the brief was written.

    **Four other stale counts were circulating at the same time**, each written
    in good faith by whoever was looking at the block that week:
    `config.py`'s own `_required_root` docstring says five, amendment 287 of
    `2026-07-25_CONSOLE_DESIGN.md` and step 10f.4's row in
    `2026-07-25_BUILD_STATUS.md` both say six, and
    `2026-09-09_HANDOVER_consultant_session_19.md` says six. **None of them was
    wrong when written and all of them were wrong by 2026-09-16.** That is what
    a count does and what a list does not.

    ## Sorted rather than ordered

    The order inside the block is not load-bearing: every call passes
    `parents=True`, so a parent listed after its child still works. Pinning the
    order would make a harmless reorder fail for a non-reason. **Sorted rather
    than a set**, because a set comparison hides a line duplicated.

    ## The set records what is there rather than what should be

    Paul's decision, and it is the reason this is one commit rather than a
    discussion. A folder that should not be created at import is a separate
    decision; flag it and leave it.
    """

    #: Every folder `config.py`'s module-level `mkdir` block creates, as the
    #: expression each call is made on. **Read off the block on 2026-09-16 and
    #: written out here by name.** `DB_PATH.parent` is an attribute rather than
    #: a constant because the constant is the database file and the block makes
    #: the folder holding it.
    #:
    #: Adding or removing a name here is a design decision and should arrive
    #: with the `config.py` change that needs it.
    EXPECTED = [
        "BACKUPS_ROOT",
        "DB_PATH.parent",
        "EXPORTS_DIR",
        "FILES_DIR",
        "INTELLIBILLS_ROOT",
        "INTELLIBOOKS_PUBLISH_DIR",
        "LOGS_DIR",
    ]

    def setUp(self):
        self.tree = ast.parse((REPO_ROOT / "config.py").read_text(encoding="utf-8"))

    def mkdir_targets(self):
        """What each module-level `mkdir` call is made on, off the syntax tree.

        Module scope only, so a `mkdir` inside a function is not this block:
        `acquire_lock()` calls one on the lock file's parent and it is not an
        import-time folder. Off the tree rather than off a grep, because
        `config.py` carries four comments mentioning `mkdir` and a text search
        reads every one of them.
        """
        return [ast.unparse(node.value.func.value)
                for node in self.tree.body
                if isinstance(node, ast.Expr)
                and isinstance(node.value, ast.Call)
                and isinstance(node.value.func, ast.Attribute)
                and node.value.func.attr == "mkdir"]

    def test_the_block_creates_exactly_these_folders(self):
        found = sorted(self.mkdir_targets())
        self.assertEqual(
            found, sorted(self.EXPECTED),
            "config.py's import-time mkdir block does not create what this "
            "test says it creates. If a folder was added, add it to EXPECTED "
            "and say in the commit why it is created at import. If one was "
            "removed, check nothing depends on it existing before first use: "
            "the whole point of this test is that removing a line used to "
            "leave the suite green.")

    def test_the_block_is_read_rather_than_this_list_being_trusted(self):
        """The control, so the test above cannot pass by finding nothing.

        Without it, a `mkdir` block that had moved out of module scope, or a
        parser that had stopped matching the call shape, would return an empty
        list and the comparison would be against an empty expectation only if
        somebody had also emptied `EXPECTED`. This asserts the reader works,
        independently of what it finds.
        """
        found = self.mkdir_targets()
        self.assertTrue(found, "no module-level mkdir found; the block moved")
        self.assertIn("INTELLIBILLS_ROOT", found,
                      "the practice root's own folder is not created at import, "
                      "which means the reader has broken rather than that the "
                      "block has")
        self.assertEqual(len(found), len(set(found)),
                         f"a folder is created twice: {found}")


if __name__ == "__main__":
    unittest.main()


class TheTestFixtureUsesTheSameDerivationTest(unittest.TestCase):
    r"""`TempEnvironment` reads the client folder off a firm record too.

    **Step 10bl, 2026-09-20.** `tests\resolution_fixtures.py` went on composing
    `config.PRACTICE_ROOT / "Clients"` for thirteen days after `config.py`
    stopped, so the tests worked the location out one way and the live system
    worked it out another. Nothing was wrong in practice only because Paul's
    `firms.json` happens to name a folder called `Clients`.

    ## Why this class exists rather than just the fix

    **A mutation putting the composed literal back was caught by nothing**,
    across 1603 tests on 2026-09-20, and that is not a surprise: while the
    record names `Clients` under the practice root, the composition and the
    derivation produce the same path, character for character. **A fix nothing
    can catch is where both of this week's defects came from**, so the check is
    part of the change rather than a nicety.

    **What makes it discriminate is pointing the record somewhere a composition
    from the practice root cannot reach.** `_client_top_folder()`'s own
    docstring says the value "is an absolute path in its own right and need not
    sit under the practice root", so a folder outside it is a real case and not
    a contrived one.
    """

    def _fixture(self, **kwargs):
        sys.path.insert(0, str(Path(__file__).parent))
        from resolution_fixtures import TempEnvironment

        return TempEnvironment(**kwargs)

    def test_the_default_keeps_the_name_every_other_test_expects(self):
        """The control on the two below. Sixteen tests spell `Clients` out in
        their `filed_path` constants, so this is what stops the guard being
        bought at their expense."""
        import config

        with self._fixture() as env:
            self.assertEqual(config.CLIENTS_ROOT, env.path / "Clients")

    def test_the_client_root_follows_the_record_and_not_the_practice_root(self):
        """The discriminator. A composed `PRACTICE_ROOT / "Clients"` fails here."""
        import config

        with tempfile.TemporaryDirectory() as outside:
            elsewhere = Path(outside) / "Somebody Elses Filing"
            with self._fixture(client_top_folder=elsewhere) as env:
                self.assertEqual(config.CLIENTS_ROOT, elsewhere)
                self.assertNotEqual(
                    config.CLIENTS_ROOT, env.path / "Clients",
                    "the fixture composed the path from the practice root "
                    "instead of reading it off the firm record")
                self.assertFalse(
                    str(config.CLIENTS_ROOT).startswith(str(env.path)),
                    "the client top folder need not sit under the practice "
                    "root, and this one deliberately does not")

    def test_the_firm_record_and_the_client_root_agree(self):
        """`app.py` reads `config.FIRMS` at runtime for the firm name on an
        alert, so a client root derived from a record the environment does not
        hold would be an environment disagreeing with itself."""
        import config

        with tempfile.TemporaryDirectory() as outside:
            elsewhere = Path(outside) / "Somebody Elses Filing"
            with self._fixture(client_top_folder=elsewhere):
                record, = config.FIRMS.values()
                self.assertEqual(
                    record[config.CLIENT_TOP_FOLDER_FIELD], str(elsewhere))
                self.assertEqual(
                    config._client_top_folder(config.FIRMS),
                    config.CLIENTS_ROOT)
