"""One-off: count receipts still at status bank_attachment, by client.

Written by the consultant session 2026-11-30 to settle a disagreement between
2026-11-30_SCRIPT_uber_statement_batch.md, which says Shaun Brzyski has 15
bank_attachment receipts, and D30 of 2026-11-29_NOTE_client_folder_structure.md,
which enumerated 14.

Read-only. Opens config.DB_PATH's file with mode=ro and writes nothing.
"""

import sqlite3
import sys
from pathlib import Path

DB = Path(r"C:\Intellibills\db\receipts.db")

if not DB.exists():
    print(f"not found: {DB}")
    sys.exit(1)

con = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)

print("bank_attachment receipts by client:")
for client_id, n in con.execute(
    "SELECT client_id, COUNT(*) FROM receipts "
    "WHERE status = 'bank_attachment' GROUP BY client_id ORDER BY client_id"
):
    print(f"  {client_id}: {n}")

print()
print("reclassified receipts by client:")
for client_id, n in con.execute(
    "SELECT client_id, COUNT(*) FROM receipts "
    "WHERE status = 'reclassified' GROUP BY client_id ORDER BY client_id"
):
    print(f"  {client_id}: {n}")

print()
print("statements rows by client and platform:")
for row in con.execute(
    "SELECT client_id, platform, COUNT(*) FROM statements "
    "GROUP BY client_id, platform ORDER BY client_id, platform"
):
    print(f"  {row[0]} {row[1]}: {row[2]}")

con.close()
