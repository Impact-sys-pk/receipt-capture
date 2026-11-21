"""What the pipeline would auto-retry on its next start.

Written 2026-11-14 by the consultant session, for flag H4. Read-only.

It repeats `Repository.find_failed_by_version()`'s own query against the live
database, then applies `_retry_failed_receipts()`'s two further filters: the
stale-lock window of 60 minutes and `AUTO_RETRY_MAX_AGE_DAYS = 7` measured from
`receipts.created_at`. A receipt past that age is marked `retry_exhausted`
instead of being retried, so it is listed separately.

It does NOT import config, per CLAUDE.md. The database path is the default
below, or argv[1].

Usage, from the repository root:
    .venv\\Scripts\\python.exe check_auto_retry.py
    .venv\\Scripts\\python.exe check_auto_retry.py "D:\\some\\other\\receipts.db"
"""

import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Stored timestamps are rendered through this and never with a bare f-string,
# which `tests\test_london_surfaces.py` holds for every script at the root.
# It imports nothing from `config`, so this script still reads no live roots.
from worker import london_time

DEFAULT_DB = r"C:\Intellibills\db\receipts.db"
AUTO_RETRY_MAX_AGE_DAYS = 7
STALE_LOCK_MINUTES = 60

QUERY = """
    SELECT r.receipt_id, r.firm_id, r.client_id, r.source, r.filename,
           r.status, r.locked_at, r.created_at,
           (SELECT e2.pipeline_version FROM extractions e2
             WHERE e2.receipt_id = r.receipt_id
             ORDER BY e2.extracted_at DESC, e2.rowid DESC LIMIT 1) AS latest_version,
           (SELECT e2.raw_response FROM extractions e2
             WHERE e2.receipt_id = r.receipt_id
             ORDER BY e2.extracted_at DESC, e2.rowid DESC LIMIT 1) AS latest_raw,
           (SELECT COUNT(*) FROM extractions e3
             WHERE e3.receipt_id = r.receipt_id) AS attempts
    FROM receipts r
    INNER JOIN extractions e ON r.receipt_id = e.receipt_id
    WHERE r.status IN ('failed', 'needs_review')
      AND (r.locked_at IS NULL OR r.locked_at < ?)
      AND (
        (SELECT e2.pipeline_version FROM extractions e2 WHERE e2.receipt_id = r.receipt_id
          ORDER BY e2.extracted_at DESC, e2.rowid DESC LIMIT 1) IS NULL
        OR
        (SELECT e2.pipeline_version FROM extractions e2 WHERE e2.receipt_id = r.receipt_id
          ORDER BY e2.extracted_at DESC, e2.rowid DESC LIMIT 1) != ?
      )
    GROUP BY r.receipt_id
    ORDER BY r.created_at ASC
"""

STATUS_COUNTS = """
    SELECT status, COUNT(*) FROM receipts GROUP BY status ORDER BY status
"""


def git_short_hash() -> str:
    out = subprocess.run(
        ["git", "--no-optional-locks", "rev-parse", "--short", "HEAD"],
        cwd=str(Path(__file__).resolve().parent),
        capture_output=True, text=True,
    )
    return out.stdout.strip()


def parse_iso(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def looks_unparsable(raw):
    """True where the stored reply is not JSON, which is what a declined
    document leaves behind: `extract()` sets `parsed = {}` and every field
    comes back null. A truncated reply looks the same from here."""
    if raw is None:
        return True
    text = raw.strip()
    if text.startswith("```"):
        text = text.lstrip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip().rstrip("`").strip()
    import json
    try:
        json.loads(text)
    except Exception:
        return True
    return False


def main():
    db_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_DB
    version = git_short_hash()
    if not version:
        # Without the real hash every receipt looks out of date, so the answer
        # would be wrong rather than missing. Refuse instead.
        print("git gave no short hash, so the current pipeline_version is not known.")
        print("Run this from the repository root. Nothing was read.")
        return 1
    now = datetime.now(timezone.utc)
    stale_lock_cutoff = (now - timedelta(minutes=STALE_LOCK_MINUTES)).isoformat()
    age_cutoff = now - timedelta(days=AUTO_RETRY_MAX_AGE_DAYS)

    print(f"database       {db_path}")
    print(f"HEAD short     {version or '(git gave nothing)'}")
    print(f"clock now      {now.isoformat()}")
    print(f"age cutoff     {age_cutoff.isoformat()}  ({AUTO_RETRY_MAX_AGE_DAYS} days)")
    print()

    uri = "file:" + str(Path(db_path).as_posix()) + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row

    print("every receipt status in the database")
    total = 0
    for row in conn.execute(STATUS_COUNTS):
        print(f"  {row[0]:<20} {row[1]}")
        total += row[1]
    print(f"  {'TOTAL':<20} {total}")
    print()

    rows = [dict(r) for r in conn.execute(QUERY, (stale_lock_cutoff, version))]
    conn.close()

    would_retry = []
    would_exhaust = []
    for row in rows:
        created = parse_iso(row["created_at"])
        if created is not None and created < age_cutoff:
            would_exhaust.append(row)
        else:
            would_retry.append(row)

    print(f"SELECTED BY THE QUERY: {len(rows)}")
    print(f"  would be RE-EXTRACTED on the next start: {len(would_retry)}")
    print(f"  would be marked retry_exhausted instead: {len(would_exhaust)}")
    print()

    def show(title, items):
        print(f"--- {title}: {len(items)} ---")
        if not items:
            print("  (none)")
            print()
            return
        for row in items:
            created = parse_iso(row["created_at"])
            age = f"{(datetime.now(timezone.utc) - created).days}d" if created else "?"
            flag = "UNPARSABLE LAST REPLY" if looks_unparsable(row["latest_raw"]) else ""
            print(f"  {row['receipt_id']}")
            print(f"    client={row['client_id']}  status={row['status']}  source={row['source']}")
            created_london = london_time.stamp(row["created_at"])
            print(f"    created={created_london}  age={age}  attempts={row['attempts']}")
            print(f"    latest_version={row['latest_version']}  file={row['filename']}")
            if flag:
                head = (row["latest_raw"] or "")[:120].replace("\n", " ")
                print(f"    {flag}: {head!r}")
            print()

    show("WOULD BE RE-EXTRACTED", would_retry)
    show("WOULD BE MARKED retry_exhausted", would_exhaust)

    by_status = {}
    for row in would_retry:
        by_status[row["status"]] = by_status.get(row["status"], 0) + 1
    print("the re-extraction set by status")
    for status in sorted(by_status):
        print(f"  {status:<20} {by_status[status]}")
    if not by_status:
        print("  (none)")
    unparsable = sum(1 for row in would_retry if looks_unparsable(row["latest_raw"]))
    print(f"  of which the last reply was unparsable: {unparsable}")


if __name__ == "__main__":
    sys.exit(main() or 0)
