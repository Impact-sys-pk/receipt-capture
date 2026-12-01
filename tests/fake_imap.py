"""A fake IMAP server that behaves like capture@ where these tests depend on it.

**Why a server and not a recorder.** `CLAUDE.md` records that a stub which only
records calls is wrong in both directions. This one holds the mailbox state:
which folders exist and which uids sit in INBOX. So a copy to a folder that is
not there fails, and a uid already moved cannot be moved again.

**The refusal is the one the real server gave**, quoted from
`C:\\Intellibills\\logs\\run.log` on 2026-12-01:

    ('NO', [b"[TRYCREATE] Mailbox doesn't exist: INBOX.Attachments ..."])

**What it models, read from `worker/email/reader.py`**: LOGIN, SELECT, UID
COPY, UID STORE +FLAGS \\Deleted, EXPUNGE, CLOSE, LOGOUT, LIST with a single
mailbox pattern, CREATE and SUBSCRIBE. A folder name arrives quoted when the
caller quotes it, so quotes are stripped the way the server would read them.
"""

from __future__ import annotations


def _unquote(name) -> str:
    if isinstance(name, bytes):
        name = name.decode()
    name = str(name)
    if len(name) >= 2 and name[0] == '"' and name[-1] == '"':
        name = name[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return name


class FakeMailServer:
    """One mailbox. `folders` exist; `inbox` is the set of uids in INBOX.

    `every_folder_exists` makes LIST answer yes for any name, which is the
    default every test gets from `tests/mail_folders_default.py`: no test
    that is not about mail folders sees one created.
    """

    def __init__(self, folders=("INBOX",), inbox=(), every_folder_exists=False,
                 refuse_create=False):
        self.folders = set(folders)
        self.inbox = {str(u) for u in inbox}
        self.every_folder_exists = every_folder_exists
        self.refuse_create = refuse_create
        #: uid -> folder it was copied to, every copy that succeeded.
        self.copied = {}
        self.created = []
        self.subscribed = []
        self.connections = 0

    def exists(self, name: str) -> bool:
        return self.every_folder_exists or name in self.folders

    def connect(self, *args, **kwargs):
        self.connections += 1
        return FakeIMAP(self)


class FakeIMAP:
    """The `imaplib.IMAP4_SSL` object, bound to one `FakeMailServer`."""

    def __init__(self, server: FakeMailServer):
        self.server = server
        self._flagged = set()

    def login(self, user, password):
        return "OK", [b"Logged in"]

    def select(self, mailbox="INBOX"):
        return "OK", [str(len(self.server.inbox)).encode()]

    def uid(self, command, *args):
        command = command.lower()
        if command == "copy":
            uid, folder = str(args[0]), _unquote(args[1])
            if uid not in self.server.inbox:
                return "NO", [b"No messages found"]
            if not self.server.exists(folder):
                return "NO", [f"[TRYCREATE] Mailbox doesn't exist: {folder} "
                              f"(0.001 + 0.000 secs).".encode()]
            self.server.copied[uid] = folder
            return "OK", [b"Copy completed"]
        if command == "store":
            uid = str(args[0])
            if uid not in self.server.inbox:
                return "NO", [b"No messages found"]
            self._flagged.add(uid)
            return "OK", [b"Store completed"]
        raise NotImplementedError(f"the fake IMAP server does not model UID {command}")

    def expunge(self):
        self.server.inbox -= self._flagged
        self._flagged.clear()
        return "OK", [None]

    def list(self, directory='""', pattern="*"):
        name = _unquote(pattern)
        if self.server.exists(name):
            return "OK", [f'(\\HasNoChildren) "." "{name}"'.encode()]
        return "OK", [None]

    def create(self, mailbox):
        name = _unquote(mailbox)
        if self.server.refuse_create:
            return "NO", [f"[NOPERM] Permission denied: {name}".encode()]
        if self.server.exists(name):
            return "NO", [b"[ALREADYEXISTS] Mailbox already exists"]
        self.server.folders.add(name)
        self.server.created.append(name)
        return "OK", [b"Create completed"]

    def subscribe(self, mailbox):
        self.server.subscribed.append(_unquote(mailbox))
        return "OK", [b"Subscribe completed"]

    def close(self):
        return "OK", [b"Close completed"]

    def logout(self):
        return "BYE", [b"Logging out"]
