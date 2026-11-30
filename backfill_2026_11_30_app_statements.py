r"""Give the App Statements already in a client folder their `statements` rows. D14a.

`PROMPT_claude_code_2026-11-29_uber_statement_files_as_an_app_statement.md`,
section 4, and D14a of `2026-11-29_NOTE_client_folder_structure.md`, Paul's
decision of 2026-11-30, option A of three.

**What it is for.** Shaun Brzyski's Uber statements were moved into
`Source Docs\2026-27\Platform statements\Uber\` and renamed by hand on
2026-11-29, under D14. No `statements` row names any of them, so the pipeline
does not know those weeks are filed, the Documents tab in IntelliBooks Desktop
does not show them, and a Delete or a change of kind there cannot reach them.

**What a row is built from, and every value is read, none chosen.** Each file in
a client's App Statements folder is matched **by its bytes** to exactly one
`receipts` row for the same client with status `bank_attachment`: the receipt
Desktop's Attach Doc route recorded when the statement was attached to a bank
line, before D10 existed. That receipt holds the archive copy.

- `statement_id` is that receipt's id, which is the id the bank line's `docId`
  names in Desktop and the id D10's attach route would have given the row.
  ~~The receipt row is not changed.~~ **From 2026-11-30, D21b of
  `2026-11-29_NOTE_client_folder_structure.md`, the receipt's status goes from
  `bank_attachment` to `reclassified`**, which is what `_receipt_to_attachment()`
  in `worker\attachments.py` does when a receipt turns out to be a document.
  Paul's reason: `capture_report.py` describes a `bank_attachment` receipt as
  "never read or published on its own", which is untrue of a platform
  statement. **That makes this a write to `receipts` as well**, covered by the
  same database copy. Nothing else on the receipt row changes; `filed_path` is
  already empty, which the plan requires.
- `file_path` is the receipt's archive copy, checked on disk and by hash.
- `filed_path` is the file in the client folder, which is Intellibills' copy
  from the moment this row exists.
- `platform` and `week_ending` are read off the filename, `{Label}_{week}`,
  checked against the folder they sit in: the platform folder and the tax year.
- `source` is the receipt's own, `status` is `filed`, `save_statement()`'s
  default. One `recorded` event is written in `attachment_events`, shaped as
  `record_attachment()` writes it, so `find_document()` reads the row the way it
  reads one the attach route wrote.

**A dry run is the default and `--write` is required to change anything.** Run
it with the pipeline stopped. `--write` takes its own copy of the database
first, beside it, named for this script, then reads every row back.

**It refuses rather than guesses, and prints why.** A file whose name or folder
does not say its platform and week; a file whose bytes match no
`bank_attachment` receipt for that client, or more than one, or one whose
archive copy is missing or differs; bytes already a `statements` or
`attachments` row; an id already used. **Nothing in any client folder is
written, moved, renamed or deleted, with or without `--write`.**

Usage, from the repository root:

    .\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py
    .\.venv\Scripts\python.exe backfill_2026_11_30_app_statements.py --write
    ... --db C:\copy\receipts.db --clients-root C:\copy\Clients --firms C:\copy\firms.json --clients-json C:\copy\clients.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from worker import client_folder_template as tpl

# Read without importing config, as migrate_2026_11_29_client_folders.py does,
# so a rehearsal against copies touches nothing live.
from migrate_2026_11_29_client_folders import (
    find_instances, norm, read_firm_templates, tax_year)

#: The receipt status a match must carry: attached to a bank line. **Not the
#: document kind `bank_statement`**, which is one word apart.
BANK_ATTACHMENT_STATUS = "bank_attachment"
#: config.RECLASSIFIED_STATUS, D21b. What each matched receipt becomes.
RECLASSIFIED_STATUS = "reclassified"
#: `save_statement()`'s default, the only status a `statements` row has had.
STATEMENT_STATUS = "filed"
#: config.KIND_APP_STATEMENT and config.APP_STATEMENT_PLATFORMS, as literals for
#: the reason above. Held equal by tests/test_backfill_app_statements.py.
KIND_APP_STATEMENT = "app_statement"
APP_STATEMENT_PLATFORMS = ("uber", "bolt", "freenow")
#: `worker.attachments.ACT_RECORDED`.
ACT_RECORDED = "recorded"

NAME_RE = re.compile(r"^(?P<label>[^_]+)_(?P<week>\d{4}-\d{2}-\d{2})(?P<ext>\.[A-Za-z0-9]+)$")


def sha256(path: Path) -> str:
    """`worker.storage.store.compute_hash()`, which reads config."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass
class Row:
    statement_id: str
    client_id: str
    platform: str
    week_ending: str
    source: str
    file_hash: str
    file_path: str
    filed_path: str
    receipt: dict


@dataclass
class Plan:
    files: list = field(default_factory=list)      # every file enumerated
    rows: list = field(default_factory=list)       # Row
    already: list = field(default_factory=list)    # (file, statement_id)
    refusals: list = field(default_factory=list)

    @property
    def safe(self) -> bool:
        return not self.refusals


def read_clients(clients_json: Path) -> dict:
    """client_folder_name -> the client records carrying it."""
    payload = json.loads(Path(clients_json).read_text(encoding="utf-8"))
    records = payload.get("clients", []) if isinstance(payload, dict) else payload
    by_folder = {}
    for record in records:
        if isinstance(record, dict) and record.get("client_folder_name"):
            by_folder.setdefault(record["client_folder_name"], []).append(record)
    return by_folder


def platform_of(label: str):
    """The stored platform a filename label spells, exactly as
    `tpl.platform_label()` writes it, or None."""
    for platform in APP_STATEMENT_PLATFORMS:
        if tpl.platform_label(platform) == label:
            return platform
    return None


def _receipts_holding_bytes(conn, client_id: str, file_hash: str) -> list:
    """Every receipt for this client holding these bytes, any status, so a
    match on another status is refused by name rather than missed."""
    cursor = conn.cursor()
    cursor.row_factory = sqlite3.Row
    return [dict(r) for r in cursor.execute(
        "SELECT receipt_id, firm_id, client_id, source, message_id, email_subject, "
        "email_from, email_received_at, filename, file_path, file_hash, filed_path, "
        "status, created_at FROM receipts WHERE client_id = ? AND file_hash = ? "
        "ORDER BY created_at, rowid", (client_id, file_hash))]


def plan(conn, clients_root: Path, templates: dict, tax_year_format: str,
         clients_by_folder: dict) -> Plan:
    result = Plan()
    segments = templates[tpl.FOLDER_APP_STATEMENTS]
    statements = conn.execute(
        "SELECT statement_id, client_id, file_hash, filed_path FROM statements").fetchall()
    by_filed = {norm(r[3]): r[0] for r in statements if r[3]}
    # One set, added to as rows are planned, so two files can never be given
    # the same id in one run.
    used_ids = {r[0] for r in statements}
    attachment_ids = {r[0] for r in conn.execute("SELECT attachment_id FROM attachments")}

    for client in sorted(p for p in Path(clients_root).iterdir() if p.is_dir()):
        for folder, values in find_instances(client, segments, tax_year_format):
            for file in sorted(p for p in folder.iterdir() if p.is_file()):
                result.files.append(file)
                if norm(file) in by_filed:
                    result.already.append((file, by_filed[norm(file)]))
                    continue
                refusal = _plan_file(conn, client, file, values, clients_by_folder,
                                     used_ids, attachment_ids, result)
                if refusal:
                    result.refusals.append(f"{file}: {refusal}")
            for child in sorted(p for p in folder.iterdir() if p.is_dir()):
                result.refusals.append(f"{child} is a folder inside an App Statements "
                                       "folder, and this script does not account for it")
    return result


def _plan_file(conn, client: Path, file: Path, values: dict, clients_by_folder: dict,
               used_ids: set, attachment_ids: set, result: Plan):
    """Plan one row, or return why not."""
    records = clients_by_folder.get(client.name, [])
    if len(records) != 1:
        return (f"{len(records)} client records carry client_folder_name "
                f"{client.name!r}, so whose statement this is cannot be told")
    client_id = records[0]["client_id"]

    match = NAME_RE.match(file.name)
    platform = platform_of(match.group("label")) if match else None
    if not match or platform is None:
        return ("the name is not {Platform}_{YYYY-MM-DD}, with the platform spelled "
                f"{[tpl.platform_label(p) for p in APP_STATEMENT_PLATFORMS]}, so its "
                "platform and week cannot be read")
    week = match.group("week")
    try:
        datetime.fromisoformat(week)
    except ValueError:
        return f"{week} in the name is not a date"
    folder_platform = values.get("platform")
    if folder_platform is not None and folder_platform.lower() != platform:
        return f"the name says {platform} and the folder says {folder_platform}"
    if values.get("tax_year") and tax_year(week) != values["tax_year"]:
        return (f"week ending {week} is in tax year {tax_year(week)} and the "
                f"folder is {values['tax_year']}")

    file_hash = sha256(file)
    same_bytes = conn.execute(
        "SELECT 'statements', statement_id FROM statements WHERE client_id = ? AND file_hash = ? "
        "UNION ALL SELECT 'attachments', attachment_id FROM attachments "
        "WHERE client_id = ? AND file_hash = ?",
        (client_id, file_hash, client_id, file_hash)).fetchall()
    if same_bytes:
        return f"these bytes are already {same_bytes}, filed somewhere else"
    receipts = _receipts_holding_bytes(conn, client_id, file_hash)
    if len(receipts) != 1:
        return (f"{len(receipts)} receipts for {client_id} hold these bytes "
                f"{[(r['receipt_id'], r['status']) for r in receipts]}; exactly one "
                f"with status {BANK_ATTACHMENT_STATUS} is required")
    receipt = receipts[0]
    if receipt["status"] != BANK_ATTACHMENT_STATUS:
        return (f"the receipt holding these bytes, {receipt['receipt_id']}, is "
                f"{receipt['status']}, not {BANK_ATTACHMENT_STATUS}")
    if receipt["filed_path"]:
        return (f"receipt {receipt['receipt_id']} still names a client folder copy, "
                f"{receipt['filed_path']}, so this would be a second record of one copy")
    archive = Path(receipt["file_path"])
    if not archive.is_file():
        return (f"receipt {receipt['receipt_id']}'s archive copy {archive} is not "
                "there, and statements.file_path means the archive copy")
    if sha256(archive) != file_hash:
        return f"receipt {receipt['receipt_id']}'s archive copy {archive} has different bytes"
    if receipt["receipt_id"] in used_ids or receipt["receipt_id"] in attachment_ids:
        return f"id {receipt['receipt_id']} is already a statement or an attachment"

    result.rows.append(Row(
        statement_id=receipt["receipt_id"], client_id=client_id, platform=platform,
        week_ending=week, source=receipt["source"], file_hash=file_hash,
        file_path=receipt["file_path"], filed_path=str(file), receipt=receipt))
    used_ids.add(receipt["receipt_id"])
    return None


def report(result: Plan) -> None:
    print(f"files in App Statements folders: {len(result.files)}")
    print(f"already a statements row: {len(result.already)}")
    for file, statement_id in result.already:
        print(f"  {file} = {statement_id}")
    print(f"statements rows to write: {len(result.rows)}")
    for row in result.rows:
        print(f"  {row.statement_id}  {row.client_id} {row.platform} {row.week_ending} "
              f"source={row.source} status={STATEMENT_STATUS}")
        print(f"    filed_path {row.filed_path}")
        print(f"    file_path  {row.file_path}")
        print(f"    from receipt {row.receipt['receipt_id']}, {row.receipt['filename']}")
        print(f"    receipts.status {row.receipt['status']} -> {RECLASSIFIED_STATUS}")
    print(f"refusals: {len(result.refusals)}")
    for reason in result.refusals:
        print(f"  {reason}")


def recorded_detail(row: Row, now: str) -> dict:
    """The `recorded` event's detail, as `record_attachment()` builds it."""
    receipt = row.receipt
    return {
        "attachment_id": row.statement_id, "firm_id": receipt["firm_id"],
        "client_id": row.client_id, "kind": KIND_APP_STATEMENT,
        "platform": row.platform, "week_ending": row.week_ending,
        "source": row.source, "message_id": receipt["message_id"],
        "email_subject": receipt["email_subject"], "email_from": receipt["email_from"],
        "email_received_at": receipt["email_received_at"],
        "filename": receipt["filename"], "file_hash": row.file_hash,
        "file_path": row.file_path, "filed_path": row.filed_path,
        "created_at": now, "updated_at": now, "needs_review": 0,
        "review_reasons": "[]", "table": "statements",
        "backfilled_by": Path(__file__).name,
    }


def apply(conn, db_path: Path, result: Plan) -> Path:
    """Back up, insert, read back. Raises on any mismatch."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = db_path.with_name(f"{db_path.stem}-backup-{stamp}-before-app-statements-backfill.db")
    copy = sqlite3.connect(backup)
    conn.backup(copy)
    copy.close()

    now = datetime.now(timezone.utc).isoformat()
    with conn:
        for row in result.rows:
            # save_statement()'s own column list and order.
            conn.execute(
                "INSERT INTO statements (statement_id, client_id, platform, week_ending, "
                "source, file_hash, file_path, filed_path, status, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (row.statement_id, row.client_id, row.platform, row.week_ending,
                 row.source, row.file_hash, row.file_path, row.filed_path,
                 STATEMENT_STATUS, now))
            conn.execute(
                "INSERT INTO attachment_events (event_id, document_id, act, detail_json, "
                "requested_at, recorded_at) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), row.statement_id, ACT_RECORDED,
                 json.dumps(recorded_detail(row, now), ensure_ascii=False), None, now))
            # D21b. Guarded on the status the plan read, so a row something else
            # changed since the plan is refused rather than overwritten, and in
            # the same transaction, so a refusal undoes the inserts above too.
            changed = conn.execute(
                "UPDATE receipts SET status = ? WHERE receipt_id = ? AND status = ?",
                (RECLASSIFIED_STATUS, row.statement_id, BANK_ATTACHMENT_STATUS)).rowcount
            if changed != 1:
                raise RuntimeError(
                    f"receipt {row.statement_id} is no longer {BANK_ATTACHMENT_STATUS}; "
                    "nothing written")

    for row in result.rows:
        status = conn.execute("SELECT status FROM receipts WHERE receipt_id = ?",
                              (row.statement_id,)).fetchone()
        if tuple(status or ()) != (RECLASSIFIED_STATUS,):
            raise RuntimeError(f"read back: receipt {row.statement_id} is {status}")
        stored = conn.execute(
            "SELECT client_id, platform, week_ending, source, file_hash, file_path, "
            "filed_path, status FROM statements WHERE statement_id = ?",
            (row.statement_id,)).fetchone()
        expected = (row.client_id, row.platform, row.week_ending, row.source,
                    row.file_hash, row.file_path, row.filed_path, STATEMENT_STATUS)
        if tuple(stored or ()) != expected:
            raise RuntimeError(f"read back: statements {row.statement_id} holds {stored}")
        if sha256(row.filed_path) != row.file_hash or sha256(row.file_path) != row.file_hash:
            raise RuntimeError(f"read back: {row.statement_id}'s files no longer match")
        events = conn.execute(
            "SELECT COUNT(*) FROM attachment_events WHERE document_id = ? AND act = ?",
            (row.statement_id, ACT_RECORDED)).fetchone()[0]
        if events != 1:
            raise RuntimeError(f"read back: {row.statement_id} has {events} recorded events")
    return backup


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="actually write the rows. Without it this is a dry run.")
    parser.add_argument("--db", help="a database other than config.DB_PATH, for rehearsing.")
    parser.add_argument("--clients-root", help="a client top folder other than config.CLIENTS_ROOT.")
    parser.add_argument("--firms", help="a firms.json other than config.FIRMS_JSON.")
    parser.add_argument("--clients-json", help="a clients.json other than config.CLIENTS_JSON.")
    args = parser.parse_args(argv)

    if args.db and args.clients_root and args.firms and args.clients_json:
        db_path, clients_root = Path(args.db), Path(args.clients_root)
        firms_json, clients_json = Path(args.firms), Path(args.clients_json)
    else:
        import config
        db_path = Path(args.db) if args.db else config.DB_PATH
        clients_root = Path(args.clients_root) if args.clients_root else config.CLIENTS_ROOT
        firms_json = Path(args.firms) if args.firms else config.FIRMS_JSON
        clients_json = Path(args.clients_json) if args.clients_json else config.CLIENTS_JSON

    print(f"database: {db_path}\nclient top folder: {clients_root}\n"
          f"firms: {firms_json}\nclients: {clients_json}")
    for label, path, check in (("database", db_path, Path.is_file),
                               ("client top folder", clients_root, Path.is_dir),
                               ("clients.json", clients_json, Path.is_file)):
        if not check(path):
            print(f"no {label} there; nothing done")
            return 1
    templates, fmt = read_firm_templates(firms_json)
    print(f"App Statements template: {tpl.as_text(templates[tpl.FOLDER_APP_STATEMENTS])}")
    conn = (sqlite3.connect(db_path) if args.write
            else sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True))
    try:
        result = plan(conn, clients_root, templates, fmt, read_clients(clients_json))
        report(result)
        if not result.safe:
            print("REFUSED: nothing changed. Resolve the refusals above first.")
            return 2
        if not args.write:
            print("dry run: nothing changed. Run again with --write to apply.")
            return 0
        backup = apply(conn, db_path, result)
        print(f"applied and read back: {len(result.rows)} statements rows, "
              f"{len(result.rows)} receipts set {RECLASSIFIED_STATUS}. "
              f"Database copy taken first: {backup}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
