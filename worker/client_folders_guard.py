r"""The start guard for the `client_folders` setting. D6, 2026-11-29.

**The pipeline records the templates it last filed under and compares them at
start.** Four of the seven are the pipeline's, `PIPELINE_OWNED_CLIENT_FOLDERS`:
it wrote those files and holds a stored path to each in `receipts.filed_path`,
`statements.filed_path` and `attachments.filed_path`. **A changed template
breaks those paths, so the pipeline refuses to start and names the migration.**
That is `client_top_folder`'s own rule: refuse rather than guess.

**The other three never refuse.** HMRC Summaries and Handover Pack are
IntelliBooks Desktop's and the pipeline holds no path to either, and Capture
Reports stores no path anywhere. They are not recorded here, so a change to
them cannot trip this check. The warning D6 puts on Desktop's Settings page is
Desktop's to raise.

## The record

`{config.DB_PATH.parent}\client_folders_filed_under.json`, beside the
database, because it describes the database's stored paths and goes wherever
the database goes. **Composed at call time from `config.DB_PATH`** rather than a
Path constant, `config.DELIVERY_FOLDER_NAME`'s reason: it inherits the test
redirect with nothing added to any list.

Written by two things and no others:

- `migrate_2026_11_29_client_folders.py --write`, after it has moved the files
  and read the paths back, which is how the record comes to say the new
  templates;
- this module, at start, **only when there is no record and no stored path in
  any of the three tables**. A fresh installation has nothing a template change
  could break, so it records what it is about to file under and carries on.

**No record and a stored path somewhere refuses.** Every path filed before
2026-11-29 sits under the old `IntelliBooks\` layout, and with no record there
is no saying what any of them was filed under, so the migration has to run.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import config
from worker.client_folder_template import (DEFAULT_TAX_YEAR_FORMAT, TAX_YEAR_FORMAT_FIELD,
                                           as_text)

logger = logging.getLogger(__name__)

RECORD_NAME = "client_folders_filed_under.json"
RECORD_SCHEMA = 1
MIGRATION_SCRIPT = "migrate_2026_11_29_client_folders.py"

#: The three columns a template change can break. Every table that stores a
#: path into a client folder. Enumerated from `schema.py`'s CREATE TABLE
#: statements on 2026-11-29: `filed_path` is on these three and no others.
FILED_PATH_TABLES = ("receipts", "statements", "attachments")


def record_path(db_path=None) -> Path:
    return Path(db_path or config.DB_PATH).parent / RECORD_NAME


def current_templates(folders=None, tax_year_format=None) -> dict:
    """The pipeline-owned templates in force now, as text, and the tax year
    format beside them under `tax_year_format`.

    **The format is recorded and compared like a template**, D17b: it names
    every year folder the four templates file into, so changing it breaks every
    stored path under one just as changing a template does.
    """
    folders = folders if folders is not None else config.CLIENT_FOLDERS
    state = {key: as_text(folders[key]) for key in config.PIPELINE_OWNED_CLIENT_FOLDERS}
    state[TAX_YEAR_FORMAT_FIELD] = tax_year_format or config.TAX_YEAR_FORMAT
    return state


def read_record(path: Path):
    """The recorded templates, or None when there is no record. Raises
    `ValueError` on a record that cannot be read: an unreadable record is not an
    absent one, and treating it as absent could write over it."""
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    templates = payload.get("templates") if isinstance(payload, dict) else None
    if not isinstance(templates, dict):
        raise ValueError(f"{path} holds no 'templates' object")
    return templates


def write_record(templates: dict, path: Path, written_by: str) -> None:
    payload = {
        "schema": RECORD_SCHEMA,
        "templates": dict(templates),
        "written_by": written_by,
        "written_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def stored_path_count(db_path) -> int:
    """Rows carrying a `filed_path` across the three tables. Read-only."""
    conn = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
    try:
        total = 0
        for table in FILED_PATH_TABLES:
            try:
                (count,) = conn.execute(
                    f"SELECT COUNT(*) FROM {table} WHERE filed_path IS NOT NULL "
                    f"AND filed_path != ''").fetchone()
            except sqlite3.OperationalError:
                count = 0  # A table init_db() has not made yet stores nothing.
            total += count
        return total
    finally:
        conn.close()


def check(db_path=None, folders=None, tax_year_format=None):
    """None when the pipeline may start, else the message saying why not.

    Writes the record only on a fresh installation, as the module says.
    """
    db_path = Path(db_path or config.DB_PATH)
    path = record_path(db_path)
    now = current_templates(folders, tax_year_format)
    try:
        recorded = read_record(path)
        if recorded is not None:
            # A record written before D17b has no format, and every folder
            # then was the short form.
            recorded = dict(recorded)
            recorded.setdefault(TAX_YEAR_FORMAT_FIELD, DEFAULT_TAX_YEAR_FORMAT)
    except (OSError, ValueError) as error:
        return (f"{path} cannot be read ({error}), so the client folder templates "
                f"the stored paths were filed under are not known. Nothing has "
                f"been changed. Restore the file, or run {MIGRATION_SCRIPT}.")

    if recorded is None:
        count = stored_path_count(db_path) if db_path.is_file() else 0
        if count == 0:
            write_record(now, path, "pipeline start, no stored paths")
            logger.info(f"no client folder paths are stored yet, so the templates "
                        f"in force were recorded in {path}")
            return None
        return (f"{count} stored client folder paths were filed before the "
                f"{config.CLIENT_FOLDERS_FIELD} setting existed, under the old "
                f"Clients\\{{name}}\\IntelliBooks\\ layout, and there is no record "
                f"of the templates in {path}. The pipeline will not start until "
                f"they are moved: run {MIGRATION_SCRIPT}, which moves the folders, "
                f"repoints the stored paths and writes that record.")

    changed = [key for key in now if recorded.get(key) != now[key]]
    if not changed:
        return None
    lines = "; ".join(f"{key}: {recorded.get(key)!r} is now {now[key]!r}"
                      for key in changed)
    return (f"The {config.CLIENT_FOLDERS_FIELD} or {TAX_YEAR_FORMAT_FIELD} setting in "
            f"{config.FIRMS_JSON} no longer matches what the stored client folder paths were "
            f"filed under, recorded in {path}. Changed: {lines}. These are the "
            f"pipeline's own folders and every stored path under them would point "
            f"at nothing, so the pipeline will not start. Put the setting back, or "
            f"move the files to match it with {MIGRATION_SCRIPT}.")
