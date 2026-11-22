r"""Item 79: a `recategorise` note sends a receipt back through the engine.

**Paul's decision of 2026-11-22, option 1.** A receipt is categorised when the
pipeline reads it, so a rule or a mapping taught later never reaches a receipt
that arrived before it. IntelliBooks Desktop's **Categorise from Rules** button
writes one `recategorise` note per uncategorised receipt, and the pipeline runs
that receipt through its own layers on the next poll. Desktop does not copy the
layers.

The pipeline half, per
`PROMPT_claude_code_2026-11-22_item_79_recategorise_receipts.md`:

- a category found is saved as the engine saves any, and the receipt is
  republished through `publish_receipt()`, overwriting its item in `Incoming\`;
- no category found is recorded, nothing is republished, and the note is
  processed rather than failed;
- **a category the pipeline already holds is never overwritten**;
- a repeated note is idempotent;
- the AI layer runs only where `config.CLASSIFIER_ENABLED` is true, because the
  poll's own engine is the one used.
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

from chart_fixtures import TempChartBundle  # noqa: E402
from resolution_fixtures import (  # noqa: E402
    RecordingExtractor,
    TempEnvironment,
    categorise_as_the_pipeline_does,
    rows,
    run_pipeline_once,
)
from worker.categorisation.engine import CategorisationEngine  # noqa: E402
from worker.database.repository import Repository  # noqa: E402
from worker.resolution import service  # noqa: E402
from worker.resolution.service import (  # noqa: E402
    NOTE_ACTIONS,
    NOTE_APPLIED_OUTCOMES,
    RECATEGORISE_ACTION,
    apply_resolution_note,
    parse_resolution_note,
)

import app  # noqa: E402

RULE_ACCOUNT = ("7304", "Parking and tolls")
HELD_ACCOUNT = ("7300", "Motor expenses")
SUPPLIER = "Apcoa Parking"
NOW = "2026-11-22T10:00:00+00:00"


def recategorise_note(receipt_id="r-1", resolved_at="2026-11-22T10:15:00.000Z"):
    """The note in the shape the brief gives for IntelliBooks to write."""
    return {
        "schema": 1,
        "receipt_id": receipt_id,
        "client_id": "CLIENT001",
        "action": "recategorise",
        "resolved_by": "desktop",
        "resolved_at": resolved_at,
    }


def everything_under(root: Path):
    if not root.exists():
        return []
    return sorted((p.relative_to(root).as_posix(), p.stat().st_size)
                  for p in root.rglob("*") if p.is_file())


class RecategoriseTestCase(unittest.TestCase):

    def setUp(self):
        # The environment first, then the chart: `TempEnvironment` pins
        # `CHARTS_DIR`, so a bundle entered before it would be overwritten.
        self.env = TempEnvironment().__enter__()
        self.addCleanup(self.env.__exit__, None, None, None)
        self.chart = TempChartBundle(accounts=(RULE_ACCOUNT, HELD_ACCOUNT)).__enter__()
        self.addCleanup(self.chart.__exit__, None, None, None)
        self.repo = Repository()
        self.addCleanup(self.repo.close)

    def seed_ok(self, receipt_id="r-1", status="ok", categorise=True):
        """An `ok` receipt the pipeline read, categorised as unmatched, and published."""
        self.env.seed(
            self.repo, receipt_id=receipt_id, status=status,
            supplier_name=SUPPLIER, invoice_date="2026-04-01",
            net_amount=80.0, vat_amount=16.0, gross_amount=96.0,
            validation_status=status if status != "ok" else "ok",
            validation_notes=[])
        if categorise:
            categorise_as_the_pipeline_does(self.repo, receipt_id)
        self.repo.save_publish_event(
            event_id=f"pub-{receipt_id}", receipt_id=receipt_id,
            destination=config.INTELLIBOOKS_DESTINATION, outcome="published",
            created_at="2026-04-02T09:00:00+00:00",
            item_path=str(config.INTELLIBOOKS_PUBLISH_DIR / f"{receipt_id}.json"))

    def teach_rule(self, account=RULE_ACCOUNT):
        self.repo.save_rule("rule-1", config.RULE_SCOPE_CLIENT, "CLIENT001",
                            "parking", 90, None, "contains", "supplier_name",
                            "apcoa", account[0], account[1], NOW)

    def item_path(self, receipt_id="r-1"):
        return config.INTELLIBOOKS_PUBLISH_DIR / f"{receipt_id}.json"

    def categorisations(self, receipt_id="r-1"):
        return rows(self.repo,
                    "SELECT * FROM categorisations WHERE receipt_id = ? "
                    "ORDER BY categorised_at, rowid", (receipt_id,))

    def events(self, receipt_id="r-1"):
        return rows(self.repo,
                    "SELECT * FROM resolution_events WHERE receipt_id = ? "
                    "AND action = ?", (receipt_id, RECATEGORISE_ACTION))

    def published(self, receipt_id="r-1"):
        return [r for r in self.repo.list_publish_events(receipt_id)
                if r["outcome"] == "published"]

    def apply(self, note=None):
        return apply_resolution_note(
            self.repo, CategorisationEngine(repo=self.repo, enable_ai_fallback=False),
            note or recategorise_note())


class TheWordIsInTheContractTest(unittest.TestCase):

    def test_recategorise_is_a_note_action_and_an_applied_outcome(self):
        self.assertEqual(RECATEGORISE_ACTION, "recategorise")
        self.assertIn(RECATEGORISE_ACTION, NOTE_ACTIONS)
        self.assertIn(RECATEGORISE_ACTION, NOTE_APPLIED_OUTCOMES)

    def test_the_note_parses_without_values(self):
        parsed = parse_resolution_note(recategorise_note())
        self.assertEqual(parsed.action, RECATEGORISE_ACTION)
        self.assertEqual(parsed.receipt_id, "r-1")
        self.assertEqual(parsed.values, {})

    def test_the_other_four_actions_are_unchanged(self):
        """The tuple's first four members, in order, are what they were."""
        self.assertEqual(NOTE_ACTIONS[:4],
                         ("filed", "discarded", "attached", "corrected"))


class ACategoryIsFoundTest(RecategoriseTestCase):

    def test_a_rule_taught_later_categorises_and_republishes(self):
        self.seed_ok()
        before = self.categorisations()
        self.assertEqual(len(before), 1)
        self.assertIsNone(before[0]["suggested_code"])
        self.teach_rule()

        outcome = self.apply()

        self.assertEqual(outcome.outcome, RECATEGORISE_ACTION)
        self.assertEqual(outcome.category_code, RULE_ACCOUNT[0])
        after = self.categorisations()
        self.assertEqual(len(after), 2, "a new categorisation row is appended")
        self.assertEqual(after[0], before[0], "the original row is untouched")
        new = after[1]
        self.assertEqual(new["suggested_code"], RULE_ACCOUNT[0])
        self.assertEqual(new["suggested_name"], RULE_ACCOUNT[1])
        self.assertEqual(new["match_source"], "rule")
        self.assertEqual(new["confidence"], "high")
        self.assertEqual(new["extraction_id"], "ext-r-1")

        item = json.loads(self.item_path().read_text(encoding="utf-8"))
        self.assertEqual(item["receipt_id"], "r-1")
        self.assertEqual(item["category_code"], RULE_ACCOUNT[0])
        self.assertEqual(item["category_name"], RULE_ACCOUNT[1])
        self.assertEqual(item["category"], RULE_ACCOUNT[1])
        self.assertEqual(item["confidence"], "high")
        self.assertEqual(item["validation_status"], "ok")
        self.assertEqual(item["supplier"], SUPPLIER)
        self.assertEqual(item["gross"], 96.0)
        self.assertIs(item["category_unconfirmed"], False)
        self.assertEqual(len(self.published()), 2, "a second published row")

        events = self.events()
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["outcome"], "categorised")

    def test_nothing_else_moves(self):
        """The receipt row, the client folder and the status are untouched."""
        self.seed_ok()
        self.teach_rule()
        receipt_before = self.repo.get_receipt("r-1")
        clients_before = everything_under(config.CLIENTS_ROOT)

        self.apply()

        self.assertEqual(self.repo.get_receipt("r-1"), receipt_before)
        self.assertEqual(everything_under(config.CLIENTS_ROOT), clients_before)


class NothingMatchesTest(RecategoriseTestCase):

    def test_no_category_gives_no_item_and_no_new_row(self):
        self.seed_ok()
        outcome = self.apply()
        self.assertEqual(outcome.outcome, RECATEGORISE_ACTION)
        self.assertIsNone(outcome.category_code)
        self.assertFalse(self.item_path().exists())
        self.assertEqual(len(self.categorisations()), 1)
        self.assertEqual(len(self.published()), 1)
        self.assertEqual([e["outcome"] for e in self.events()], ["unmatched"])

    def test_the_note_goes_to_processed(self):
        self.seed_ok()
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        note_path = config.RESOLUTIONS_DIR / "r-1_1763806500000.json"
        note_path.write_text(json.dumps(recategorise_note()), encoding="utf-8")

        app._consume_resolution_notes(
            self.repo, CategorisationEngine(repo=self.repo, enable_ai_fallback=False), {})

        self.assertFalse(note_path.exists())
        self.assertTrue((config.RESOLUTIONS_DIR / app.NOTE_PROCESSED_DIRNAME
                         / note_path.name).exists())
        self.assertFalse((config.RESOLUTIONS_DIR / app.NOTE_FAILED_DIRNAME
                          / note_path.name).exists())


class AHeldCategoryIsNeverOverwrittenTest(RecategoriseTestCase):

    def test_a_suggested_code_already_held_is_left(self):
        self.repo.upsert_client_vendor("CLIENT001", "apcoa parking", HELD_ACCOUNT[0],
                                       HELD_ACCOUNT[1], NOW, vendor_name=SUPPLIER)
        self.seed_ok()
        self.assertEqual(self.categorisations()[0]["suggested_code"], HELD_ACCOUNT[0])
        self.teach_rule()
        before = self.categorisations()

        outcome = self.apply()

        self.assertEqual(outcome.outcome, RECATEGORISE_ACTION)
        self.assertEqual(self.categorisations(), before)
        self.assertFalse(self.item_path().exists())
        self.assertEqual(len(self.published()), 1)
        event = self.events()[0]
        self.assertEqual(event["outcome"], "already_categorised")
        self.assertEqual(json.loads(event["corrections_json"])["held_code"],
                         HELD_ACCOUNT[0])

    def test_a_correction_code_already_held_is_left(self):
        self.seed_ok()
        row = self.categorisations()[0]
        self.repo.update_categorisation(row["categorisation_id"], HELD_ACCOUNT[0],
                                        HELD_ACCOUNT[1], "set by hand")
        self.teach_rule()
        before = self.categorisations()

        self.apply()

        self.assertEqual(self.categorisations(), before)
        self.assertFalse(self.item_path().exists())
        self.assertEqual(self.events()[0]["outcome"], "already_categorised")


class ARepeatedNoteIsIdempotentTest(RecategoriseTestCase):

    def test_the_same_note_twice_applies_once(self):
        self.seed_ok()
        self.teach_rule()
        first = self.apply()
        second = self.apply()
        self.assertEqual(first.outcome, RECATEGORISE_ACTION)
        self.assertEqual(second.outcome, RECATEGORISE_ACTION)
        self.assertIn("Already applied", second.message)
        self.assertEqual(len(self.categorisations()), 2)
        self.assertEqual(len(self.published()), 2)
        self.assertEqual(len(self.events()), 1)


class OnlyAnOkReceiptIsCategorisedTest(RecategoriseTestCase):
    """The pipeline categorises only `ok`, so a recategorise does too."""

    def test_a_needs_review_receipt_is_recorded_and_left(self):
        self.seed_ok(status="needs_review", categorise=False)
        self.teach_rule()
        outcome = self.apply()
        self.assertEqual(outcome.outcome, RECATEGORISE_ACTION)
        self.assertEqual(self.categorisations(), [])
        self.assertFalse(self.item_path().exists())
        self.assertEqual([e["outcome"] for e in self.events()], ["not_eligible"])


class ACapitalReferralIsNotCategorisedTest(RecategoriseTestCase):
    """Item 55: a referred item's expense account is not saved or published."""

    def test_a_referral_saves_nothing_and_publishes_nothing(self):
        self.seed_ok()
        self.teach_rule()
        with patch.object(service, "referral_for",
                          return_value={"gross": 96.0, "threshold": 50.0}):
            outcome = self.apply()
        self.assertEqual(outcome.outcome, RECATEGORISE_ACTION)
        self.assertEqual(len(self.categorisations()), 1)
        self.assertFalse(self.item_path().exists())
        self.assertEqual([e["outcome"] for e in self.events()], ["referred"])


class TheAiLayerFollowsTheSettingTest(RecategoriseTestCase):
    """The poll's own engine, so layer 5 runs only where the setting says."""

    def run_poll_with(self, enabled):
        self.seed_ok()
        config.RESOLUTIONS_DIR.mkdir(parents=True, exist_ok=True)
        (config.RESOLUTIONS_DIR / "r-1_1763806500000.json").write_text(
            json.dumps(recategorise_note()), encoding="utf-8")
        calls = []

        def fake_ai(engine_self, *args, **kwargs):
            calls.append(args)
            return None

        with patch.object(config, "CLASSIFIER_ENABLED", enabled), \
             patch.object(CategorisationEngine, "_ai_suggest", fake_ai):
            run_pipeline_once(RecordingExtractor())
        return calls

    def test_off_means_no_call(self):
        self.assertEqual(self.run_poll_with(False), [])

    def test_on_means_a_call(self):
        """The control: without it, `off` could pass because nothing ran."""
        self.assertEqual(len(self.run_poll_with(True)), 1)


if __name__ == "__main__":
    unittest.main()
