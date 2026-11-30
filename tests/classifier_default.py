"""The classifier every test gets unless it asks for another. Step 10br.

**Why a default at all.** From step 10br every document is classified before the
receipt extractor sees it, on every route. About forty test files drive a poll
or the retry and were written when every document was a receipt. Each would
otherwise meet the real `HaikuClassifier` with no key, which leaves the document
waiting, by Paul's decision of 2026-11-27, and every one of them would fail for
a reason that has nothing to do with what it tests.

**The default says `receipt`, which is exactly the world those tests were
written in**, so their behaviour is unchanged rather than re-stubbed file by
file. A test about Attachments patches `worker.classification.get_classifier`
itself, inside this fixture, and wins.

**It also stands between the suite and a real call**, with
`tests/live_paths.py` setting `ANTHROPIC_API_KEY` empty: two locks on one door.

Registered from `tests/conftest.py` with `pytest_plugins`, so it applies to
unittest classes run under pytest as well.
"""

import pytest

import config
from worker import classification


class AlwaysReceipt:
    """Calls everything a receipt, and counts the calls."""

    name = "always_receipt"

    def __init__(self):
        self.calls = []

    def classify(self, data, filename):
        self.calls.append(filename)
        return classification.Classification(kind=config.KIND_RECEIPT, reply="test default")


@pytest.fixture(autouse=True)
def default_classifier(monkeypatch):
    fake = AlwaysReceipt()
    monkeypatch.setattr(classification, "get_classifier", lambda: fake)
    return fake
