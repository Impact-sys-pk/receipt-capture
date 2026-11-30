r"""Rename each client's `IntelliBooks\Statements\` to `App Statements\`. Step 10br.

Paul's decision of 2026-10-21: "\Statements folder must be changed to \App
Statements". **A migration and not a constant change**, the shape of amendment
539's client folder rename: three things move together or a stored path points
at nothing.

1. The folder on disk, `Clients\{client_folder_name}\IntelliBooks\Statements\`.
2. Every `statements.filed_path` under it, which holds the absolute path.
3. The name in code, `config.CLIENT_APP_STATEMENTS_FOLDER_NAME`, already
   changed by the same commit as this script.

**A dry run is the default and `--write` is required to change anything.** Run
it with the pipeline stopped and a backup taken; `--write` also takes its own
copy of the database first, beside it, named for this script.

**It refuses rather than guesses**, and prints why:

- an `App Statements\` already beside a `Statements\` it would rename into;
- a `statements.filed_path` that names no file, before or after the rename.

**What it reports and never touches**: a `Statements\` sitting directly in a
client folder rather than inside its `IntelliBooks\`. Two existed on
2026-11-27, `Clients\Shaun Brzyski\Statements\` and
`Clients\Test Sole Trader\Statements\`, and the one live row points inside
`IntelliBooks\` at a file that is not there. Which of those is right is Paul's
to decide, so this script lists them and leaves them.

Usage, from the repository root:

    .\.venv\Scripts\python.exe migrate_2026_11_27_app_statements_folder.py
    .\.venv\Scripts\python.exe migrate_2026_11_27_app_statements_folder.py --write
    ... --db C:\copy\receipts.db --clients-root C:\copy\Clients    (rehearsal)
"""

from __future__ import annotations

import argparse
import shutil
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

OLD = "Statements"
NEW = "App Statements"
INTELLIBOOKS = "IntelliBooks"


@dataclass
class Plan:
    renames: list = field(default_factory=list)       # (old dir, new dir)
    rows: list = field(default_factory=list)          # (statement_id, old path, new path)
    refusals: list = field(default_factory=list)
    untouched: list = field(default_factory=list)     # Statements\ outside IntelliBooks\

    @property
    def safe(self) -> bool:
        return not self.refusals


def plan(conn, clients_root: Path) -> Plan:
    result = Plan()
    clients_root = Path(clients_root)
    for client in sorted(p for p in clients_root.iterdir() if p.is_dir()):
        old = client / INTELLIBOOKS / OLD
        new = client / INTELLIBOOKS / NEW
        if old.is_dir():
            if new.exists():
                result.refusals.append(f"{new} already exists beside {old}")
            else:
                result.renames.append((old, new))
        if (client / OLD).is_dir():
            result.untouched.append(client / OLD)

    renamed = {str(old): str(new) for old, new in result.renames}
    for statement_id, filed in conn.execute(
            "SELECT statement_id, filed_path FROM statements ORDER BY created_at"):
        if not filed:
            continue
        target = filed
        for old, new in renamed.items():
            if filed.startswith(old + "\\") or filed.startswith(old + "/"):
                target = new + filed[len(old):]
                break
        if target != filed:
            if not Path(filed).is_file():
                result.refusals.append(f"statement {statement_id}: {filed} is not there to move")
            result.rows.append((statement_id, filed, target))
        elif not Path(filed).is_file():
            result.refusals.append(
                f"statement {statement_id}: filed_path {filed} names no file, and no "
                f"rename would put one there")
    return result


def report(result: Plan) -> None:
    print(f"folders to rename: {len(result.renames)}")
    for old, new in result.renames:
        print(f"  {old}\n    -> {new}")
    print(f"statements rows to repoint: {len(result.rows)}")
    for statement_id, old, new in result.rows:
        print(f"  {statement_id}: {old}\n    -> {new}")
    print(f"Statements folders outside IntelliBooks, left alone: {len(result.untouched)}")
    for path in result.untouched:
        print(f"  {path}")
    print(f"refusals: {len(result.refusals)}")
    for reason in result.refusals:
        print(f"  {reason}")


def apply(conn, db_path: Path, result: Plan) -> Path:
    """Back up, rename, repoint, read back. Raises on any mismatch."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = db_path.with_name(f"{db_path.stem}-backup-{stamp}-before-app-statements.db")
    target = sqlite3.connect(backup)
    conn.backup(target)
    target.close()

    for old, new in result.renames:
        old.rename(new)
    with conn:
        for statement_id, _old, new in result.rows:
            conn.execute("UPDATE statements SET filed_path = ? WHERE statement_id = ?",
                         (new, statement_id))

    for old, new in result.renames:
        if old.exists() or not new.is_dir():
            raise RuntimeError(f"read back: {old} -> {new} did not land")
    for statement_id, _old, new in result.rows:
        (stored,) = conn.execute("SELECT filed_path FROM statements WHERE statement_id = ?",
                                 (statement_id,)).fetchone()
        if stored != new or not Path(stored).is_file():
            raise RuntimeError(f"read back: statement {statement_id} holds {stored}")
    return backup


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="actually rename and repoint. Without it this is a dry run.")
    parser.add_argument("--db", help="a database other than config.DB_PATH, for rehearsing.")
    parser.add_argument("--clients-root",
                        help="a client top folder other than config.CLIENTS_ROOT.")
    args = parser.parse_args(argv)

    if args.db and args.clients_root:
        db_path, clients_root = Path(args.db), Path(args.clients_root)
    else:
        import config
        db_path = Path(args.db) if args.db else config.DB_PATH
        clients_root = Path(args.clients_root) if args.clients_root else config.CLIENTS_ROOT

    print(f"database: {db_path}\nclient top folder: {clients_root}")
    if not db_path.is_file():
        print("no database there; nothing done")
        return 1
    conn = sqlite3.connect(db_path)
    try:
        result = plan(conn, clients_root)
        report(result)
        if not result.safe:
            print("REFUSED: nothing changed. Resolve the refusals above first.")
            return 2
        if not args.write:
            print("dry run: nothing changed. Run again with --write to apply.")
            return 0
        backup = apply(conn, db_path, result)
        print(f"applied and read back. Database copy taken first: {backup}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
