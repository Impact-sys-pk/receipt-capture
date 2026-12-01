"""Step 10f, sub-steps 10f.18 to 10f.24: what counts as a duplicate, and of whom.

**10f.24 joined this file 2026-09-09**, because it asks the same question one
step further back: not "whose duplicate is it" but "is the earlier receipt real
enough to be duplicated". `SettledMeansPublishedTest` holds it.

**Six sub-steps split out of step 10f on Paul's decision of 2026-09-07**, because
none of them depends on the publish step or on the client folder copy. Amendments
136 and 137 carry the reasoning.

**The one idea underneath all of them: a duplicate is a duplicate of a receipt
belonging to the same client.** One capture mailbox serves every client, and a
PDF is produced by software, so the same PDF is the same bytes every time: a
shared insurance schedule, MOT or breakdown-cover document between two drivers on
one car arrives byte-identical from two people. Today the second one is discarded
and credited to the first, and nothing reports it. Amendment 136, and Paul's
reasoning decided the shape rather than only the answer: scoping the lookup
removes the case rather than deprioritising it.

**Two people photographing one receipt produce different bytes**, which is why
this was invisible until the file type was considered separately.
"""

import sys
import types
import unittest

fake_openai = types.ModuleType("openai")


class OpenAI:
    def __init__(self, *args, **kwargs):
        pass


fake_openai.OpenAI = OpenAI
sys.modules.setdefault("openai", fake_openai)

import config  # noqa: E402
from resolution_fixtures import (  # noqa: E402
    DOCUMENT,
    Routes,
    TempEnvironment,
    with_email_client,
)
from worker.database.repository import Repository  # noqa: E402

CLIENT_A = "CLIENT001"
CLIENT_B = "CLIENT002"
SHARED_HASH = "a" * 64

def seed_receipt(repo, receipt_id, client_id, file_hash=SHARED_HASH, filed=True,
                 firm_id="TESTFIRM001", published=False, status=None):
    """One receipt row for `client_id`, filed unless told otherwise.

    ~~Filed matters: every caller of find_by_hash() pairs it with
    is_recorded_and_filed(), from 10f.20 onwards, so an unfiled seed tests a
    different thing.~~ **From 2026-11-14 the hash block is
    `find_blocker_by_hash()`, which decides on `status` and never reads
    `filed_path`**, so a seed meant to be a hash duplicate passes `status`, and
    `filed` matters only to tests about the client folder copy.

    **`published` is the other marker and it is a separate axis on purpose.**
    Sub-step 10f.24 moved the semantic duplicate check off `filed_path` and on
    to a `published` row, and the two are independent: on the `never` trigger a
    receipt publishes and is never filed, and before the publish step existed a
    receipt was filed and never published. A seed that set both could not tell
    the two questions apart.

    **`status` is the third axis, from item 34 on 2026-11-14.** The hash block
    stopped asking `filed_path` and asks for an `ok` receipt, so a seed meant to
    be a hash duplicate passes `status="ok"`. Left as `None` the row keeps the
    `pending` that `save_receipt()` writes, which is what every other test here
    has always seeded.
    """
    repo.save_receipt(
        receipt_id=receipt_id,
        message_id=f"seed:{receipt_id}",
        email_subject=None,
        email_from=None,
        email_received_at="2026-04-01T00:00:00+00:00",
        filename="shared.pdf",
        file_path=f"/store/{receipt_id}.pdf",
        file_hash=file_hash,
        firm_id=firm_id,
        client_id=client_id,
        source="email",
    )
    if filed:
        repo.mark_receipt_filed(receipt_id, f"/clients/{client_id}/shared.pdf")
    if status is not None:
        repo.update_receipt_status(receipt_id, status)
    if published:
        repo.save_publish_event(
            event_id=f"pub-{receipt_id}",
            receipt_id=receipt_id,
            destination="intellibooks",
            outcome="published",
            created_at="2026-04-01T00:00:00+00:00",
            item_path=f"/published/{receipt_id}.json",
        )
    return receipt_id


class HashLookupIsScopedToTheClientTest(unittest.TestCase):
    """10f.18. `find_by_hash()` matches within one client and no further.

    **Both of its queries, and the first one is the awkward half.**
    `processed_attachments` carries no `client_id` column, only a `receipt_id`,
    so the scope has to come from a join onto `receipts`. Read out of
    `worker/database/schema.py` rather than assumed.
    """

    def test_another_clients_identical_file_is_not_a_duplicate(self):
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A)
                self.assertEqual(repo.find_by_hash(SHARED_HASH, CLIENT_A), "r-a")
                self.assertIsNone(
                    repo.find_by_hash(SHARED_HASH, CLIENT_B),
                    "client B's identical PDF was credited to client A, which is "
                    "the shared insurance schedule case in amendment 136",
                )
            finally:
                repo.close()

    def test_the_same_client_resending_is_still_a_duplicate(self):
        # The other half. Scoping must not switch the check off.
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A)
                self.assertEqual(repo.find_by_hash(SHARED_HASH, CLIENT_A), "r-a")
            finally:
                repo.close()

    def test_the_processed_attachments_query_is_scoped_too(self):
        """The first of the two queries, exercised on its own.

        A receipt row alone would be found by the second query, so this seeds a
        receipt for client A and asks as client B with the attachment row
        present: if only the `receipts` query were scoped, the attachment row
        would still answer.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A)
                repo.mark_processed("msg-1", "att-1", SHARED_HASH, "r-a", "TESTFIRM001")
                self.assertEqual(repo.find_by_hash(SHARED_HASH, CLIENT_A), "r-a")
                self.assertIsNone(repo.find_by_hash(SHARED_HASH, CLIENT_B))
            finally:
                repo.close()

    def test_an_attachment_row_whose_receipt_is_gone_matches_nobody(self):
        """A consequence of the join, pinned rather than left to be discovered.

        `processed_attachments` outlives the receipt it names if a rebuild drops
        the receipt row, which is the case `worker/database/schema.py` describes
        for `resolution_events`. Before 10f.18 the unscoped query returned that
        dangling id; the join cannot, because there is no row to take a client
        from.

        **It changes nothing a caller can see**, and that is the point of
        asserting it: ~~all three call sites pair the lookup with
        `is_recorded_and_filed()` from 10f.20, and a receipt with no row is not
        filed~~ **the three call sites ask `find_blocker_by_hash()` from 2026-11-14,
        whose subquery is joined to `receipts` the same way**, so both the old
        answer and the new one allow reprocessing.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                repo.mark_processed("msg-1", "att-1", SHARED_HASH, "r-gone", "TESTFIRM001")
                self.assertIsNone(repo.find_by_hash(SHARED_HASH, CLIENT_A))
                self.assertIsNone(repo.find_blocker_by_hash(SHARED_HASH, CLIENT_A),
                                  "and the block finds no row either, so the "
                                  "outcome for a caller is unchanged")
            finally:
                repo.close()

    def test_the_client_is_required_rather_than_defaulted(self):
        """No caller may reach this without a client, so none may omit one.

        A keyword with a default of None would have let a call site keep
        compiling while asking the old, unscoped question. All three callers
        already hold the client at the point of the call, established by reading
        them, so there is nothing for a default to serve.
        """
        import inspect

        signature = inspect.signature(Repository.find_by_hash)
        parameters = list(signature.parameters.values())
        self.assertEqual([p.name for p in parameters],
                         ["self", "file_hash", "client_id"])
        self.assertIs(parameters[2].default, inspect.Parameter.empty,
                      "client_id has a default, so a call site can still ask "
                      "the unscoped question")


def seed_extraction(repo, receipt_id, supplier="Apcoa Parking",
                    invoice_date="2026-04-01", gross=12.0):
    """One settled receipt's extraction, so the loose lookup can find it.

    ~~`find_by_transaction_loose()` requires `r.filed_path IS NOT NULL`, which
    `seed_receipt()` supplies.~~ **Corrected 2026-09-09 by sub-step 10f.24: it
    requires a `published` row**, so every caller here passes
    `published=True`. `filed=True` is left as it was, because it is now
    irrelevant to this lookup and a seed that dropped it would stop proving
    that.
    """
    repo.save_extraction(
        extraction_id=f"x-{receipt_id}",
        receipt_id=receipt_id,
        engine="fake",
        supplier_name=supplier,
        invoice_date=invoice_date,
        net_amount=10.0,
        vat_amount=2.0,
        gross_amount=gross,
        currency="GBP",
        raw_response="{}",
        validation_status="ok",
        validation_notes=[],
    )


class SemanticLookupIsScopedToTheClientTest(unittest.TestCase):
    """10f.19. `find_by_transaction_loose()` matches within one client.

    **This is amendment 107's "same client", which step 10f dropped when it was
    written.** Supplier, date and amount within a penny is a wide net on purpose,
    and across clients it is far wider than the hash: two drivers filling up at
    the same garage on the same day for the same amount need not have shared any
    document at all.

    Without it, two clients sending one document reach Review rather than being
    no duplicate at all, which is worse than it sounds: 10f.24 routes a
    `possible_duplicate` to Review and never publishes it.
    """

    def test_another_clients_identical_transaction_is_not_a_duplicate(self):
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             published=True)
                seed_extraction(repo, "r-a")
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A),
                    "r-a")
                self.assertIsNone(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_B),
                    "two clients buying the same thing on the same day for the "
                    "same amount are not a duplicate")
            finally:
                repo.close()

    def test_the_same_client_buying_it_twice_is_still_caught(self):
        # Scoping must not switch the check off. ~~`_signals_differ()` in
        # worker/extraction_pipeline.py is what separates a genuine second
        # purchase from a resend, and it is untouched by this sub-step.~~
        # Nothing separates them any more: `_signals_differ()` was deleted on
        # 2026-12-01, item 87, and a genuine second purchase reaches review.
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             published=True)
                seed_extraction(repo, "r-a")
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A),
                    "r-a")
            finally:
                repo.close()

    def test_it_is_scoped_on_the_no_date_branch_too(self):
        """The function has two queries and only one is the obvious one.

        A receipt with no invoice date takes the second branch, matching on
        supplier and amount alone. That is the wider of the two, so leaving it
        unscoped would have left the worse half of the fault in place.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             published=True)
                seed_extraction(repo, "r-a", invoice_date=None)
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", None, 12.0, client_id=CLIENT_A),
                    "r-a")
                self.assertIsNone(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", None, 12.0, client_id=CLIENT_B))
            finally:
                repo.close()

    def test_the_client_is_required_rather_than_defaulted(self):
        import inspect

        parameters = inspect.signature(
            Repository.find_by_transaction_loose).parameters
        self.assertIn("client_id", parameters)
        self.assertIs(parameters["client_id"].default, inspect.Parameter.empty,
                      "client_id has a default, so the one caller can still ask "
                      "the unscoped question")


class SettledMeansPublishedTest(unittest.TestCase):
    """10f.24. A receipt is worth duplicating once it has PUBLISHED.

    **This replaced `filed_path`, and it had to.** Stage 4 stopped writing the
    client folder copy on arrival, so `filed_path` is now written only when the
    firm's `client_copy_trigger` is `publish`. On `never` and on `post` no
    receipt ever gets one, and every reader of that column on this path
    silently answered "there is nothing here to duplicate". Claude Code's flag
    1 of `2026-09-09_REPORT_claude_code_stage4_pipeline.md`, amendment 303.

    **Two readers, not one.** The brief and amendment 303 both name the
    `is_recorded_and_filed()` call in `process_extraction_result()`.
    `find_by_transaction_loose()` carries `filed_path IS NOT NULL` in BOTH of
    its queries as well, and it runs first, so changing only the call site
    would have changed nothing at all. Flagged in
    `2026-09-09_REPORT_claude_code_duplicates.md`. **Both are tested**, the
    query here and the guard by
    `DuplicateDetectionDoesNotDependOnTheTriggerTest` in
    `tests/test_stage4_client_copy.py`, which drives the real pipeline.

    **Why the redundancy is kept rather than tidied.** The query narrows and
    then takes `LIMIT 1`. Leaving the marker out of the query would let it
    return an unsettled row while a settled one existed, and the guard would
    then reject a real duplicate. That is the same pairing the code had
    before, with the marker swapped in both halves.
    """

    def test_a_published_receipt_that_was_never_filed_is_still_found(self):
        """The `never` trigger, at the level of the query. Red before 10f.24."""
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=False, published=True)
                seed_extraction(repo, "r-a")
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A),
                    "r-a",
                    "a published receipt with no client folder copy was not "
                    "found, so the lookup is still reading filed_path")
            finally:
                repo.close()

    def test_the_no_date_branch_asks_the_same_question(self):
        """The function has two queries and only one is the obvious one.

        10f.19 had to say this too. The wider branch is the one that would
        have been left behind.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=False, published=True)
                seed_extraction(repo, "r-a", invoice_date=None)
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", None, 12.0, client_id=CLIENT_A),
                    "r-a")
            finally:
                repo.close()

    def test_the_no_date_branch_refuses_an_unpublished_receipt(self):
        """The negative control for the WIDER branch, and it was missing.

        **Added 2026-09-09 because a mutation survived.** Removing the marker
        from the no-date branch alone left the whole suite green: every no-date
        test above seeded a published receipt, so all of them proved the
        positive direction and none proved the refusal, and the guard at the
        call site covered for it. `CLAUDE.md`: a per-path test proves a path,
        and this branch had one direction of one path.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=True, published=False)
                seed_extraction(repo, "r-a", invoice_date=None)
                self.assertIsNone(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", None, 12.0, client_id=CLIENT_A))
            finally:
                repo.close()

    def test_a_filed_receipt_that_never_published_is_not_found(self):
        """The control, and the half that says the marker really moved.

        Without it every test above would pass against a query with no marker
        at all, which would flag a duplicate of a receipt that failed
        extraction and went nowhere.

        **It is also the cutover, stated rather than discovered.** Every
        receipt on Paul's machine created before publishing began at
        2026-09-09T10:43:37Z is exactly this shape: filed, never published. It
        is no longer available to be duplicated. Flagged in
        `2026-09-09_REPORT_claude_code_duplicates.md`.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=True, published=False)
                seed_extraction(repo, "r-a")
                self.assertIsNone(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A))
            finally:
                repo.close()

    def test_a_failed_publish_row_does_not_count(self):
        """A decision the brief left open, taken here.

        Only `outcome = 'published'` settles a receipt. A row saying `failed`
        means it was offered and did not land, which
        `get_unpublished_ok_receipts()` already treats as a genuine gap to be
        offered again. Counting it would leave the new receipt in Review as a
        duplicate of something that has not arrived anywhere.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=False, published=False)
                seed_extraction(repo, "r-a")
                repo.save_publish_event(
                    event_id="pub-failed", receipt_id="r-a",
                    destination="intellibooks", outcome="failed",
                    created_at="2026-04-01T00:00:00+00:00",
                    reason="the folder was not there")
                self.assertIsNone(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A))
                self.assertFalse(repo.is_published("r-a"))
            finally:
                repo.close()

    def test_a_later_published_row_settles_a_receipt_that_failed_first(self):
        """The other side of the same decision.

        `publish_events` is append-only and one receipt can have several rows,
        so the question is whether ANY row says `published`, not what the
        newest one says.
        """
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=False, published=False)
                seed_extraction(repo, "r-a")
                repo.save_publish_event(
                    event_id="pub-1", receipt_id="r-a",
                    destination="intellibooks", outcome="failed",
                    created_at="2026-04-01T00:00:00+00:00", reason="locked")
                repo.save_publish_event(
                    event_id="pub-2", receipt_id="r-a",
                    destination="intellibooks", outcome="published",
                    created_at="2026-04-01T00:05:00+00:00",
                    item_path="/published/r-a.json")
                self.assertTrue(repo.is_published("r-a"))
                self.assertEqual(
                    repo.find_by_transaction_loose(
                        "Apcoa Parking", "2026-04-01", 12.0, client_id=CLIENT_A),
                    "r-a")
            finally:
                repo.close()

    def test_a_receipt_with_no_publish_row_at_all_is_not_published(self):
        """The third state of 10f.36: never offered to any destination."""
        with TempEnvironment():
            repo = Repository()
            try:
                seed_receipt(repo, "r-a", CLIENT_A, file_hash="h-a",
                             filed=True, published=False)
                self.assertFalse(repo.is_published("r-a"))
                self.assertEqual(repo.list_publish_events("r-a"), [])
            finally:
                repo.close()

    def test_an_id_that_names_no_receipt_is_not_published(self):
        with TempEnvironment():
            repo = Repository()
            try:
                self.assertFalse(repo.is_published("r-nobody"))
            finally:
                repo.close()

    # `test_the_shared_helper_still_answers_the_filed_question` was here and is
    # DELETED, 2026-11-14, with `is_recorded_and_filed()`. It pinned that the
    # helper was not widened from `filed_path` to a `published` row, which
    # amendment 303 decided because every status publishes (amendment 293) and
    # a resent review item must not look like a duplicate. **The rule is held
    # now by status**: `find_blocker_by_hash()` refuses only the statuses in
    # `config.HASH_DUPLICATE_STATUSES`, and the matrix in
    # `tests/test_hash_duplicate_blocker.py` seeds every status published.


class EmbeddedImageGuardTest(unittest.TestCase):
    """10f.20. The third hash call site gains the guard the other two have.

    Two of the three `find_by_hash()` call sites in `app.py` check
    `is_recorded_and_filed()` before treating a match as a duplicate. The
    embedded-image path did not, so it skipped on **any** hash match, including
    one against a receipt that failed extraction and was never filed.

    **The reprocessing rule this restores is deliberate and is described on
    `_move_inbox_pair_to_processed()`'s docstring**: a hash matching a receipt
    with a NULL `filed_path` is not a reason to skip, because that receipt never
    became anything and the resend is the operator's second attempt. This change
    makes that rule reachable on a route where it was not.

    **It cannot loop.** The embedded path calls `mark_processed()` for every
    image and moves the email to `INBOX.Processed Receipts` afterwards, so the
    same email is not offered again. Established by reading the block, because
    "allow reprocessing" on a path that re-reads its own input is how you get an
    OpenAI call every five minutes indefinitely.
    """

    def _receipts(self):
        repo = Repository()
        try:
            return [dict(r) for r in repo._conn.execute(
                "SELECT * FROM receipts ORDER BY created_at").fetchall()]
        finally:
            repo.close()

    def test_an_unfiled_hash_match_is_reprocessed_rather_than_skipped(self):
        from resolution_fixtures import RecordingExtractor, extraction_result

        with TempEnvironment():
            with_email_client(self)
            import app
            repo = Repository()
            try:
                seed_receipt(repo, "r-unfiled", CLIENT_A,
                             file_hash=app.compute_hash(DOCUMENT), filed=False)
            finally:
                repo.close()

            Routes(RecordingExtractor(extraction_result())).embedded_image()

            created = [r for r in self._receipts() if r["receipt_id"] != "r-unfiled"]
            self.assertEqual(
                len(created), 1,
                "the embedded path skipped on a hash match against a receipt "
                "that was never filed, so the operator's resend produced "
                "nothing at all")

    def test_a_filed_hash_match_is_still_skipped(self):
        # The other half. The guard must not switch the duplicate check off.
        from resolution_fixtures import RecordingExtractor, extraction_result

        with TempEnvironment():
            with_email_client(self)
            import app
            repo = Repository()
            try:
                seed_receipt(repo, "r-filed", CLIENT_A,
                             file_hash=app.compute_hash(DOCUMENT), filed=True,
                             status="ok")
            finally:
                repo.close()

            routes = Routes(RecordingExtractor(extraction_result()))
            routes.embedded_image()

            created = [r for r in self._receipts() if r["receipt_id"] != "r-filed"]
            self.assertEqual(created, [], "a filed duplicate was processed again")
            self.assertIn("INBOX.Duplicates", routes.moved_to)

    def test_all_three_hash_call_sites_read_the_same_way(self):
        """The set claim, read off `app.py`'s syntax tree.

        Every `find_by_hash()` call in `app.py` must be followed by a statement
        that calls `is_recorded_and_filed()`. Reading the source catches a
        fourth call site being added later without the guard, which no
        behavioural test would.

        **Rewritten 2026-09-08 to look at the tree rather than at three lines of
        text.** It found the call sites by parsing and then asserted
        `"is_recorded_and_filed" in window`, where `window` was the call's line
        and the two after it. **A comment mentioning the guard within two lines
        of a `find_by_hash()` call would have satisfied it**, and on this project
        the comment beside a call is usually about exactly that call.

        **The structural rule is the statement after the assignment**, which
        covers both shapes `app.py` uses: `if existing and
        repo.is_recorded_and_filed(existing):` on the two email paths, and `if
        existing:` with the check nested inside on the folder-intake path.
        Searching the whole following statement rather than only its condition
        is what makes one rule cover both.

        **Item 34, 2026-11-14: the lookup is `find_blocker_by_hash()` and the guard
        is inside it.** ~~Every `find_by_hash()` call in `app.py` must be
        followed by a statement that calls `is_recorded_and_filed()`.~~ The
        status test moved into the query, because `find_by_hash()` is `LIMIT 1`
        and handed back a discarded row ahead of an `ok` one on 2026-11-14. So
        the rule now is that every `find_blocker_by_hash()` call is followed by the
        `if` that acts on it, and that there are three. ~~`is_recorded_and_filed()`
        having no caller is held by `tests/test_stage4_client_copy.py`.~~
        `is_recorded_and_filed()` is deleted, 2026-11-14, and
        `tests/test_hash_duplicate_blocker.py` holds that it stays gone.
        """
        import ast
        from pathlib import Path

        tree = ast.parse(
            (Path(__file__).resolve().parent.parent / "app.py").read_text(
                encoding="utf-8"))

        def calls_the_guard(node):
            # Item 34: the `if` that refuses, testing the very name the lookup
            # was assigned to. ~~`if existing:`~~ `if blocker:` from
            # 2026-11-14, when the lookup started returning id and status.
            return (isinstance(node, ast.If)
                    and isinstance(node.test, ast.Name)
                    and node.test.id == "blocker")

        BLOCKS = ("body", "orelse", "finalbody", "handlers")

        def own_nodes(statement):
            """Every node of `statement` except those in its nested blocks.

            Without this, `ast.walk()` reports the call against every compound
            statement enclosing it, so one call site was counted at eleven
            places: the `for` loop, the `with`, the `try` and so on all the way
            out. Caught on the first run of this rewrite.
            """
            seen = []
            stack = [statement]
            while stack:
                node = stack.pop()
                seen.append(node)
                for name, value in ast.iter_fields(node):
                    if node is statement and name in BLOCKS:
                        continue
                    items = value if isinstance(value, list) else [value]
                    stack.extend(i for i in items if isinstance(i, ast.AST))
            return seen

        def uses_the_lookup(statement):
            return any(
                isinstance(inner, ast.Call)
                and isinstance(inner.func, ast.Attribute)
                and inner.func.attr == "find_blocker_by_hash"
                for inner in own_nodes(statement))

        # Every statement holding a find_by_hash() call, with the statement that
        # follows it in the same block. A call in the last statement of a block
        # has no follower, which is itself a failure: nothing can be guarding it.
        found, offenders = [], []
        for parent in ast.walk(tree):
            for field in ("body", "orelse", "finalbody"):
                block = getattr(parent, field, None)
                if not isinstance(block, list):
                    continue
                for index, statement in enumerate(block):
                    if not uses_the_lookup(statement):
                        continue
                    found.append(statement.lineno)
                    following = block[index + 1] if index + 1 < len(block) else None
                    if following is None or not calls_the_guard(following):
                        offenders.append(
                            f"app.py:{statement.lineno}, followed by "
                            + ("nothing" if following is None
                               else f"line {following.lineno}"))

        self.assertEqual(sorted(found), sorted(set(found)),
                         f"a statement was counted twice: {found}")
        # ~~3~~ Step 10br, 2026-11-27: four. `_classify_email_documents()`
        # asks the same question before classifying, so a duplicate costs no
        # classification call, and in the same guarded shape.
        self.assertEqual(len(found), 4,
                         f"the number of find_blocker_by_hash call sites moved: {found}")
        self.assertEqual(
            offenders, [],
            "a find_blocker_by_hash call is not followed by the `if blocker:` that "
            f"refuses: {offenders}")


class StatementHashLookupIsScopedToTheClientTest(unittest.TestCase):
    """Amendment 1 to the brief, Paul's ruling of 2026-09-07 19:35 BST.

    **No sub-step of step 10f covers this**, which is why it arrived as an
    amendment after the work had started. `find_statement_by_hash()` filtered on
    the hash alone in exactly the way `find_by_hash()` did, so a platform
    statement sent by two clients collided and the second client's was credited
    to the first.

    **A statement is more exposed to this than a receipt.** An uber,
    bolt or freenow weekly statement is a generated PDF, which is the file type
    amendment 136 identified as the one where byte-identical copies actually
    happen, and two drivers on one account is an ordinary arrangement.

    `statements` held 0 rows when this landed, so nothing on disk was affected
    and no migration arose.
    """

    def _seed_statement(self, repo, statement_id, client_id, file_hash="s" * 64):
        repo.save_statement(
            statement_id=statement_id,
            client_id=client_id,
            platform="uber",
            week_ending="2026-04-05",
            source="desktop",
            file_hash=file_hash,
            file_path=f"/store/{statement_id}.pdf",
            filed_path=f"/clients/{client_id}/{statement_id}.pdf",
        )

    def test_another_clients_identical_statement_is_not_a_duplicate(self):
        with TempEnvironment():
            repo = Repository()
            try:
                self._seed_statement(repo, "s-a", CLIENT_A)
                self.assertEqual(
                    repo.find_statement_by_hash("s" * 64, CLIENT_A), "s-a")
                self.assertIsNone(
                    repo.find_statement_by_hash("s" * 64, CLIENT_B),
                    "client B's identical weekly statement was credited to "
                    "client A and B's copy was removed from the inbox")
            finally:
                repo.close()

    def test_the_same_client_resending_is_still_a_duplicate(self):
        with TempEnvironment():
            repo = Repository()
            try:
                self._seed_statement(repo, "s-a", CLIENT_A)
                self.assertEqual(
                    repo.find_statement_by_hash("s" * 64, CLIENT_A), "s-a")
            finally:
                repo.close()

    def test_the_client_is_required_rather_than_defaulted(self):
        import inspect

        parameters = list(
            inspect.signature(Repository.find_statement_by_hash).parameters.values())
        self.assertEqual([p.name for p in parameters],
                         ["self", "file_hash", "client_id"])
        self.assertIs(parameters[2].default, inspect.Parameter.empty)


class EveryArrivalRouteReachesTheSameVerdictTest(unittest.TestCase):
    """10f.22, and it is the acceptance criterion for the four before it.

    **Email, phone and Add Receipts, plus the embedded-image path**, which is a
    fourth code path rather than a fourth route: an iOS share button puts the
    image in the body, and 10f.20 is the sub-step that brought it into line.
    Four are driven because four exist, and the brief's three would have left
    the one that was actually different untested.

    **What must be identical is the verdict. What must differ is the disposal**,
    and only the disposal: an email is moved to `INBOX.Duplicates` and an inbox
    file to `Processed\\`, and in both cases the thing that arrived is kept.

    Amendment 107 chose detection on the extracted values precisely because it
    catches every arrival route, so a route deciding differently would undo the
    reason for the check.
    """

    def _receipt_ids(self):
        repo = Repository()
        try:
            return {r["receipt_id"] for r in repo._conn.execute(
                "SELECT receipt_id FROM receipts").fetchall()}
        finally:
            repo.close()

    def _verdicts(self, seed_filed):
        """Drive all four routes and report what each did.

        Returns {route: (verdict, disposal)}. `verdict` is "duplicate" when the
        route created no receipt row and "processed" when it created one, which
        is the decision 10f.22 requires to be identical.

        **`seed_filed` decides whether the four share a document, and that is
        not a detail.** With a filed receipt already on record, all four carry
        the same bytes, which is the case 10f.22 is about. Without one, each
        route carries its own document, because the routes run in sequence
        against one database and the first would otherwise file the very
        receipt the second is asked about. The first draft shared the document
        in both cases and reported that three routes disagreed with the first;
        the routes were right and the test was wrong.
        """
        from resolution_fixtures import RecordingExtractor, extraction_result

        import app

        if seed_filed:
            repo = Repository()
            try:
                seed_receipt(repo, "r-seed", CLIENT_A,
                             file_hash=app.compute_hash(DOCUMENT), filed=True,
                             status="ok")
            finally:
                repo.close()

        def payload(route):
            return DOCUMENT if seed_filed else DOCUMENT + route.encode()

        results = {}
        for name, drive in (
            ("email attachment",
             lambda r, d: r.email_attachment(data=d)),
            ("embedded image",
             lambda r, d: r.embedded_image(data=d)),
            ("phone",
             lambda r, d: r.inbox_file("phone.pdf", "phone", data=d)),
            ("Add Receipts",
             lambda r, d: r.inbox_file("desktop.pdf", "desktop", data=d)),
        ):
            before = self._receipt_ids()
            routes = Routes(RecordingExtractor(extraction_result()))
            original = drive(routes, payload(name))
            after = self._receipt_ids()

            verdict = "duplicate" if after == before else "processed"
            if routes.landed:
                # Where the email actually ended up, which is the first move
                # that succeeded. See Routes._move().
                disposal = next(iter(routes.landed.values()))
            else:
                processed = original.parent / app.INBOX_PROCESSED_DIRNAME
                kept = (processed / original.name).exists()
                disposal = (f"{app.INBOX_PROCESSED_DIRNAME}\\" if kept
                            else "GONE FROM DISK")
            results[name] = (verdict, disposal)
        return results

    def test_all_four_routes_call_the_same_document_a_duplicate(self):
        with TempEnvironment():
            with_email_client(self)
            results = self._verdicts(seed_filed=True)

            # Printed as well as asserted: the brief asks for the verdict from
            # each route, and a dict in a failure message is only visible when
            # it fails.
            print("\n10f.22 verdicts, one filed receipt already on record:")
            for route, (verdict, disposal) in results.items():
                print(f"  {route:<18} verdict={verdict:<10} disposal={disposal}")

            self.assertEqual({v for v, _ in results.values()}, {"duplicate"},
                             f"the routes disagree: {results}")

    def test_the_disposal_differs_and_nothing_is_lost(self):
        with TempEnvironment():
            with_email_client(self)
            results = self._verdicts(seed_filed=True)

            self.assertEqual(results["email attachment"][1], "INBOX.Duplicates")
            self.assertEqual(results["embedded image"][1], "INBOX.Duplicates")
            for route in ("phone", "Add Receipts"):
                with self.subTest(route=route):
                    self.assertEqual(results[route][1], "Processed\\",
                                     "the inbox original was deleted rather "
                                     "than kept")

    def test_all_four_routes_process_a_document_that_is_not_a_duplicate(self):
        """The other direction, and it is not optional.

        Every assertion above is that a route said "duplicate". Without this one
        they would all pass against a pipeline that called everything a
        duplicate and processed nothing.
        """
        with TempEnvironment():
            with_email_client(self)
            results = self._verdicts(seed_filed=False)

            print("\n10f.22 verdicts, nothing on record:")
            for route, (verdict, disposal) in results.items():
                print(f"  {route:<18} verdict={verdict:<10} disposal={disposal}")

            self.assertEqual({v for v, _ in results.values()}, {"processed"},
                             f"the routes disagree: {results}")

    def test_another_clients_copy_is_a_duplicate_on_no_route(self):
        """10f.18 and 10f.19 through the routes rather than through the queries.

        The seeded receipt belongs to client A and every arrival is client B's.
        Before this brief all four routes credited B's document to A and
        produced nothing for B at all.

        **Each route gets its own environment, and it has to.** To ask whether
        A's receipt blocks B, B's document must be byte-identical to A's; run
        two routes in sequence against one database and the first legitimately
        files it for B, so the second is looking at B's own duplicate and says
        so. The first draft shared the environment and reported a failure that
        belonged to the test rather than to the code.
        """
        from resolution_fixtures import RecordingExtractor, extraction_result

        import app

        for name, drive in (
            ("email attachment", lambda r: r.email_attachment()),
            ("embedded image", lambda r: r.embedded_image()),
            ("phone", lambda r: r.inbox_file("b.pdf", "phone", client_id=CLIENT_B)),
            ("Add Receipts", lambda r: r.inbox_file("b.pdf", "desktop", client_id=CLIENT_B)),
        ):
            with self.subTest(route=name):
                with TempEnvironment():
                    config.CLIENTS_BY_ID = dict(config.CLIENTS_BY_ID)
                    config.CLIENTS_BY_ID[CLIENT_B] = {
                        "client_name": "Other Client",
                        "client_folder_name": "Other Client",
                        "client_id": CLIENT_B,
                        "firm_id": "TESTFIRM001",
                        "sector": "UNSPECIFIED",
                    }
                    with_email_client(self, CLIENT_B)

                    repo = Repository()
                    try:
                        seed_receipt(repo, "r-client-a", CLIENT_A,
                                     file_hash=app.compute_hash(DOCUMENT),
                                     filed=True)
                    finally:
                        repo.close()

                    before = self._receipt_ids()
                    drive(Routes(RecordingExtractor(extraction_result())))
                    self.assertNotEqual(
                        self._receipt_ids(), before,
                        f"on the {name} route, client B's identical document "
                        "was credited to client A and B got nothing, which is "
                        "the case amendment 136 exists to remove")


class DeadFunctionsAreGoneTest(unittest.TestCase):
    """10f.23. Two duplicate lookups nothing called.

    They are the strict ancestors of `find_by_transaction_loose()`: exact
    supplier and exact amount, one with a date and one without. Neither was
    reachable, so neither was ever going to gain the client filter that 10f.19
    gives the one that is, and leaving them would have left two functions that
    look like duplicate detection and answer without regard to whose receipt it
    is.

    **Kept as a test rather than trusted to the deletion**, in the shape
    `tests/test_path_layout.py` uses for `DATA_DIR`: the risk is not that
    somebody fails to delete them, it is that somebody writes them again.
    """

    def test_neither_dead_transaction_lookup_is_on_the_repository(self):
        for name in ("find_by_transaction", "find_by_transaction_no_date"):
            with self.subTest(method=name):
                self.assertFalse(
                    hasattr(Repository, name),
                    f"Repository.{name}() is back. It matched on supplier and "
                    "amount with no client, which is the fault 10f.18 and "
                    "10f.19 exist to remove, and nothing called it.",
                )

    def test_the_lookup_that_survived_is_still_there(self):
        # Without this the test above is satisfied by deleting all three, which
        # would take the semantic duplicate check with them.
        self.assertTrue(hasattr(Repository, "find_by_transaction_loose"))


class ReferenceNumberCaseTest(unittest.TestCase):
    r"""A reference number differing only in case is one transaction, not two.

    **A live fault, found on Paul's machine on 2026-09-10 and the first thing
    sub-step 10f.30's check 5 produced.** A RingGo parking receipt was put
    through twice, once as the PDF and once as a screen capture of that PDF, so
    the bytes differ and the file-hash check cannot see it. That is amendment
    107's own case. `find_by_transaction_loose()` matched, `is_published()`
    passed, and then `_signals_differ()` compared
    `LBCAMRL-2021-09-04-01303` with `LBcAMRL-2021-09-04-01303` using a plain
    `!=`, said they were different transactions, and the receipt validated
    `ok`, published, reached the books and was copied into the client folder
    beside the first.

    **The supplier was already compared case-insensitively and the reference
    number was not**, and that inconsistency is the whole of the fault:
    `find_by_transaction_loose()` is called with `case_insensitive=True`.

    **The fix is narrow, on Paul's decision of 2026-09-10, option 1 of three.**
    Case and surrounding whitespace only. No removing hyphens, no stripping
    internal spaces, no collapsing runs, because the wider option starts
    guessing at what a supplier meant.

    ~~**The veto itself stays**, and half the tests below are about that. A
    reference number that genuinely differs still separates two transactions,
    which is the only reason this comparison exists.~~

    **The veto is removed, item 35, Paul's decision of 2026-11-14**, after it
    let a second duplicate through: a Shell receipt read once as the footer
    `16871102102` and once as `Receipt no.` `000013`. A differing reference
    number now flags `possible_duplicate` like any other match and both values
    go into the validation note. **Option 1's normalising still decides what
    the note calls different**, so the tests below that pinned it now pin the
    note rather than the status. `tests/test_reference_veto_removed.py` holds
    the incident itself.
    """

    #: The two readings, as they sit in `C:\Intellibills\db\receipts.db`.
    REF = "LBCAMRL-2021-09-04-01303"
    REF_ONE_CHARACTER_OF_CASE = "LBcAMRL-2021-09-04-01303"

    def _ringgo(self, ref):
        from resolution_fixtures import extraction_result

        return extraction_result(
            supplier_name="RingGo",
            invoice_date="2021-09-04",
            net_amount=None,
            vat_amount=None,
            gross_amount=5.17,
            receipt_ref_number=ref,
            receipt_time="12:30",
        )

    def _receipts(self):
        repo = Repository()
        try:
            return [dict(r) for r in repo._conn.execute(
                "SELECT * FROM receipts ORDER BY created_at, receipt_id").fetchall()]
        finally:
            repo.close()

    def _two_readings(self, first_ref, second_ref):
        """Drive one document twice, each reading with its own reference number.

        Different bytes each time, so the file-hash check cannot answer and the
        semantic check is the one under test. Two `RecordingExtractor`s rather
        than one, because one returns a fixed result and the reference number
        is the thing that has to differ.

        Returns the receipts in arrival order.
        """
        from resolution_fixtures import RecordingExtractor

        with_email_client(self)
        Routes(RecordingExtractor(self._ringgo(first_ref))).email_attachment(
            message_id="the-pdf", data=b"the RingGo PDF")
        Routes(RecordingExtractor(self._ringgo(second_ref))).email_attachment(
            message_id="the-screenshot", data=b"a screen capture of that PDF")
        return self._receipts()

    def test_one_character_of_case_no_longer_defeats_the_check(self):
        """The red case, with the values off Paul's machine."""
        with TempEnvironment():
            first, second = self._two_readings(
                self.REF, self.REF_ONE_CHARACTER_OF_CASE)
            self.assertEqual(first["status"], "ok")
            self.assertEqual(
                second["status"], "possible_duplicate",
                f"{self.REF_ONE_CHARACTER_OF_CASE!r} against {self.REF!r} was "
                "treated as a second transaction, so the reference numbers are "
                "still being compared case-sensitively")
            self.assertEqual(second["duplicate_of"], first["receipt_id"])

    def test_the_same_reference_number_twice_is_still_caught(self):
        """The control. Byte-different scans of one document, one reference.

        Without it the test above is satisfied by a comparison that always says
        the signals match, which would be the veto deleted rather than fixed.
        """
        with TempEnvironment():
            first, second = self._two_readings(self.REF, self.REF)
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])
            self.assertEqual(second["duplicate_of"], first["receipt_id"])

    def _note(self, receipt_id):
        repo = Repository()
        try:
            return repo.get_extraction_for_receipt(receipt_id)["validation_notes"]
        finally:
            repo.close()

    def test_a_genuinely_different_reference_number_is_flagged_and_named(self):
        """~~The veto, which is what this comparison is for and it stays.~~
        ~~Both must reach `ok`.~~

        **Item 35, 2026-11-14: flagged, with both numbers in the note.** Same
        supplier, same date, same amount, same time. Two real sessions now cost
        the operator one row to dismiss, which is the trade Paul accepted.
        """
        with TempEnvironment():
            first, second = self._two_readings(
                self.REF, "LBCAMRL-2021-09-04-09999")
            self.assertEqual(
                [first["status"], second["status"]], ["ok", "possible_duplicate"])
            self.assertEqual(second["duplicate_of"], first["receipt_id"])
            note = self._note(second["receipt_id"])
            self.assertIn("LBCAMRL-2021-09-04-09999", note)
            self.assertIn(self.REF, note)

    def test_surrounding_whitespace_is_stripped(self):
        with TempEnvironment():
            first, second = self._two_readings(self.REF, f"  {self.REF}\t")
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])

    def test_internal_spacing_is_left_alone(self):
        """Paul's decision, pinned so a later widening is a deliberate one.

        Option 2 of the three would have ignored punctuation and spacing as
        well. He chose not to, on the grounds that it starts guessing. A
        reference number with a space in the middle of it is therefore still a
        different reference number.

        **Item 35, 2026-11-14: the ruling now decides the note, not the
        status.** ~~`["ok", "ok"]`~~ The receipt is flagged whatever the
        reference numbers say, and the note calls these two different.
        """
        with TempEnvironment():
            first, second = self._two_readings(
                self.REF, "LB CAMRL-2021-09-04-01303")
            self.assertEqual(
                [first["status"], second["status"]], ["ok", "possible_duplicate"])
            self.assertIn("reference numbers differ", self._note(second["receipt_id"]),
                          "internal spacing is being normalised, which is option 2 "
                          "and was not chosen")

    def test_a_hyphen_is_left_alone(self):
        with TempEnvironment():
            first, second = self._two_readings(
                self.REF, "LBCAMRL 2021-09-04-01303")
            self.assertEqual(
                [first["status"], second["status"]], ["ok", "possible_duplicate"])
            self.assertIn("reference numbers differ", self._note(second["receipt_id"]))

    def test_one_reference_number_missing_behaves_as_it_did(self):
        """The absent case. ~~It falls through to the time comparison.~~

        ~~Neither `and` in `_signals_differ()` changes, so a reading with no
        reference number cannot veto anything: the times are both 12:30, the
        comparison finds no difference, and the receipt is flagged.~~ **Item
        87, 2026-12-01: nothing vetoes any more**, so the receipt is flagged
        whatever either reading holds.
        """
        with TempEnvironment():
            first, second = self._two_readings(self.REF, None)
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])

    def test_an_empty_reference_number_behaves_as_it_did(self):
        with TempEnvironment():
            first, second = self._two_readings(self.REF, "")
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])

    def test_a_reference_number_of_only_whitespace_vetoes_nothing(self):
        """Where stripping changes an answer, and it changes it the right way.

        `"   "` is truthy, so before this it was compared as itself and vetoed
        against any real reference number. Stripped it is empty and vetoes
        nothing, which is what a reading that found no reference number should
        do. Stated because it is the one behaviour change beyond case.
        """
        with TempEnvironment():
            first, second = self._two_readings(self.REF, "   ")
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])

    def test_a_reference_number_the_model_returned_as_a_number(self):
        """Through the real pipeline, because the risk here is an exception.

        `openai_vision.py` passes `parsed.get("receipt_ref_number")` out of the
        model's JSON without coercing it, and the schema it asks for says
        "string or null" without enforcing that. The bare `!=` this brief
        replaced compared an int without complaint; `.strip()` on one raises
        `AttributeError`, and the only `try` in `_signals_differ()` is around
        the time parse, so it would come out through
        `process_extraction_result()`. This is the pair that says it does not.
        """
        with TempEnvironment():
            first, second = self._two_readings("1303", 1303)
            self.assertEqual(
                [first["status"], second["status"]],
                ["ok", "possible_duplicate"])

    def test_the_signals_helper_answers_the_same_way_on_its_own(self):
        """The same matrix at the level of the function, table-driven.

        **Item 35, 2026-11-14: the function is `_differing_refs()` now**, which
        says whether the note names two reference numbers. ~~`_signals_differ()`
        no longer reads them, so it answers False on every row here, where the
        times are both 12:30, and that is asserted beside each row.~~
        **`_signals_differ()` was deleted on 2026-12-01, item 87**, so that
        assertion went with it.

        The pipeline tests above are the ones that matter, per the brief: they
        prove the receipt reaches `possible_duplicate` with `duplicate_of` set.
        This one is here because it enumerates the pairs cheaply, including
        both orders of every asymmetric pair, which the pipeline tests do not.
        """
        from worker.extraction_pipeline import _differing_refs

        cases = [
            (self.REF, self.REF, False, "identical"),
            (self.REF, self.REF_ONE_CHARACTER_OF_CASE, False,
             "one character of case"),
            (self.REF_ONE_CHARACTER_OF_CASE, self.REF, False,
             "the same pair, reversed"),
            (self.REF, self.REF.lower(), False, "every character of case"),
            (self.REF, f" {self.REF} ", False, "surrounding whitespace"),
            (f" {self.REF} ", self.REF, False,
             "surrounding whitespace, reversed"),
            (self.REF, "LBCAMRL-2021-09-04-09999", True, "a different session"),
            (self.REF, "LB CAMRL-2021-09-04-01303", True,
             "internal spacing, kept"),
            (self.REF, None, False, "the new reading has none"),
            (None, self.REF, False, "the earlier reading has none"),
            (self.REF, "", False, "the new reading has an empty one"),
            ("", self.REF, False, "the earlier reading has an empty one"),
            (self.REF, "   ", False, "the new reading has only whitespace"),
            ("   ", self.REF, False, "the earlier reading has only whitespace"),
            (None, None, False, "neither has one"),
            # A number rather than a string, which the model can return: the
            # schema in `openai_vision.py` asks for "string or null" and does
            # not enforce it, and the value goes into the extraction as parsed.
            # `.strip()` on an int raises AttributeError and nothing here
            # catches one, so these are about the fix not introducing a crash
            # the bare `!=` did not have.
            #
            # **Only the new reading can be a number, and that is checked
            # rather than assumed.** `receipt_ref_number` is a TEXT column, and
            # SQLite's TEXT affinity converts a numeric value to text on the
            # way in: 1303 written through `save_extraction()` comes back as
            # `'1303'`, `typeof()` `'text'`. So the row below that writes a
            # number pins that conversion; it cannot exercise the coercion.
            (1303, "1303", False, "the new reading gave a number"),
            ("1303", 1303, False, "a number stored, which comes back as text"),
            (1303, "01303", True, "two numbers that really differ"),
            (1303, None, False, "a number against nothing"),
        ]
        with TempEnvironment():
            repo = Repository()
            try:
                for i, (new, dup, expected, label) in enumerate(cases):
                    with self.subTest(case=label):
                        receipt_id = f"r-{i}"
                        seed_receipt(repo, receipt_id, CLIENT_A,
                                     file_hash=f"h-{i}", published=True)
                        repo.save_extraction(
                            extraction_id=f"x-{i}",
                            receipt_id=receipt_id,
                            engine="fake",
                            supplier_name="RingGo",
                            invoice_date="2021-09-04",
                            net_amount=None,
                            vat_amount=None,
                            gross_amount=5.17,
                            currency="GBP",
                            raw_response="{}",
                            validation_status="ok",
                            validation_notes=[],
                            receipt_ref_number=dup,
                            receipt_time="12:30",
                        )
                        self.assertIs(
                            _differing_refs(self._ringgo(new),
                                            repo.get_extraction_for_receipt(receipt_id))
                            is not None,
                            expected,
                            f"{new!r} against {dup!r}")
                        # ~~`_signals_differ(...)` is False on every row~~
                        # Deleted 2026-12-01, item 87, with the function.
                        # `tests/test_time_veto_removed.py` asserts it is gone.
            finally:
                repo.close()


if __name__ == "__main__":
    unittest.main()
