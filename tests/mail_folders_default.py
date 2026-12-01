"""The mailbox every test gets unless it asks for another. 2026-12-01.

**Why a default at all.** From 2026-12-01 the first email move of a poll first
makes sure every mail folder the pipeline moves to exists, which is an IMAP
connection of its own. About a dozen test files drive a poll that moves an
email, and they patch `app.move_email_to_folder` but not that check, so each
would otherwise open a connection to the real server named in `.env`.

**The default is a fake server on which every folder already exists**, which is
exactly the world those tests were written in, so nothing is created and
nothing new is logged. A test about mail folders patches
`worker.email.reader.imaplib.IMAP4_SSL` itself, inside this fixture, and wins.

**It also stands between the suite and the real mailbox**, the same way
`tests/classifier_default.py` stands between it and a paid call: anything in
`worker/email/reader.py` that a test forgets to patch reaches this fake rather
than capture@.

Registered from `tests/conftest.py` with `pytest_plugins`.
"""

import pytest

from fake_imap import FakeMailServer
from worker.email import reader


@pytest.fixture(autouse=True)
def default_mail_server(monkeypatch):
    server = FakeMailServer(every_folder_exists=True)
    monkeypatch.setattr(reader.imaplib, "IMAP4_SSL", server.connect)
    return server
