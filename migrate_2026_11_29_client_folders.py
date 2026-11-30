r"""Move each client folder to the firm's `client_folders` layout. D5 and D6.

`2026-11-29_NOTE_client_folder_structure.md` and
`PROMPT_claude_code_2026-11-29_client_folders_and_migration.md`. **The shape of
`migrate_2026_11_27_app_statements_folder.py`**: three things move together or a
stored path points at nothing.

1. **The folders on disk**, under every client folder in the client top folder.
2. **Every stored path**: `receipts.filed_path`, `statements.filed_path` and
   `attachments.filed_path`, which hold absolute paths.
3. **The names in code and in the setting.** The code reads the `client_folders`
   block of firms.json from the same commit as this script. The block itself is
   written by IntelliBooks Desktop's Firm Settings card, or by hand, and **must be
   there before this script will plan anything**: it is where the new layout
   comes from.

**Where things move FROM.** If the start guard's record exists beside the
database, `client_folders_filed_under.json`, the four pipeline-owned folders move
from the templates it names. If it does not, they move from the layout before
2026-11-29, everything under `Clients\{name}\IntelliBooks\`, and so do that
folder's other children, `Reports\`, `HMRC Summaries\` and `Handover Pack\`, so
that nothing is left under it. `IntelliBooks\Statements\`, the name before step
10br, is read as App Statements too, so this script supersedes the 27 November
one rather than needing it to run first.

**A dry run is the default and `--write` is required to change anything.** Run
it with the pipeline stopped. `--write` takes its own copy of the database
first, beside it, named for this script, and writes the guard's record last,
after reading everything back.

**It refuses rather than guesses, and prints why:**

- a destination folder that already exists where it would move into;
- a stored `filed_path` that names no file, before or after the move, **except**
  the `bank_attachment` receipts whose file was in
  `Clients\Shaun Brzyski\IntelliBooks\Receipts\2026-27\`, the Uber statement PDFs
  Paul removed on 2026-11-29, and the 24 test-client rows named in
  `CLEARED_BY_DECISION`, all of which are cleared rather than moved;
- anything under a client's `IntelliBooks\` this script does not account for,
  including an HMRC summary whose name does not say its tax year;
- a client folder where a stored path points that this script would not move.

Usage, from the repository root:

    .\.venv\Scripts\python.exe migrate_2026_11_29_client_folders.py
    .\.venv\Scripts\python.exe migrate_2026_11_29_client_folders.py --write
    ... --db C:\copy\receipts.db --clients-root C:\copy\Clients --firms C:\copy\firms.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from worker import client_folder_template as tpl

# The layout before 2026-11-29. Literals, because the constants that held them
# were deleted from config.py by the same change: this script is the one place
# that has to know where things were.
OLD_PARENT = "IntelliBooks"
LEGACY_PIPELINE = {
    tpl.FOLDER_RECEIPTS: [("IntelliBooks", "Receipts", "{tax_year}")],
    tpl.FOLDER_APP_STATEMENTS: [("IntelliBooks", "App Statements", "{tax_year}", "{platform}"),
                                ("IntelliBooks", "Statements", "{tax_year}", "{platform}")],
    tpl.FOLDER_BANK_STATEMENTS: [("IntelliBooks", "Bank Statements")],
    tpl.FOLDER_OTHER_ATTACHMENTS: [("IntelliBooks", "Other Attachments")],
}
LEGACY_REPORTS = ("IntelliBooks", "Reports")
LEGACY_HMRC = ("IntelliBooks", "HMRC Summaries")
LEGACY_HANDOVER = ("IntelliBooks", "Handover Pack")
#: The folders the old layout had under IntelliBooks\, so an empty one is
#: removed rather than reported as unaccounted for.
LEGACY_CHILDREN = {"Receipts", "App Statements", "Statements", "Bank Statements",
                   "Other Attachments", "Reports", "HMRC Summaries", "Handover Pack"}

#: The rows to clear rather than move, the brief's own exception: receipts with
#: status `bank_attachment` whose file was in this folder, relative to the
#: client top folder, and is not there now. Paul removed them on 2026-11-29.
STALE_STATUS = "bank_attachment"
STALE_FOLDER = ("Shaun Brzyski", "IntelliBooks", "Receipts", "2026-27")

#: **Cleared by Paul's decision of 2026-11-29, named row by row.** The 23
#: test-client receipts and the one statement whose files had gone before this
#: migration was written, found by its first dry run: every one sits under a
#: test client's `IntelliBooks\` folder that no longer exists. Same treatment as
#: the 14 above: the stored path is set to NULL.
#:
#: **Named by id rather than by a wider rule, on purpose.** A rule such as "any
#: missing file is cleared" would remove the brief's refusal for a path that
#: goes missing tomorrow. These 24 are the ones Paul decided on, and only while
#: their file is missing: if one is there, it is moved like any other.
CLEARED_BY_DECISION = frozenset({
    ("receipts", "12ed5fd5-9bd3-49fb-a5c6-0ef7c27308c1"),  # Client_001
    ("receipts", "2fe89f01-3262-457c-aa57-b637059ee4fe"),  # Client_001
    ("receipts", "51882649-7bce-4704-aa15-ebc497802517"),  # Client_001
    ("receipts", "5d9537c8-7da7-43f2-83bf-3b95b242c99b"),  # Client_001
    ("receipts", "71cee1bc-1c1b-40f4-bb41-25c8dd1671e0"),  # Client_001
    ("receipts", "7606d170-919d-4d95-bc27-f2fff332e67b"),  # Client_001
    ("receipts", "abe4a034-878b-43cd-965d-e4096b5a6bcd"),  # Client_001
    ("receipts", "ad870481-4e81-477e-8ac0-1d8ab1281355"),  # Client_001
    ("receipts", "b63a5ca2-701d-433d-a75c-15612c43989c"),  # Client_001
    ("receipts", "fe831986-a22f-4e06-8bd9-e2543f9e6dac"),  # Client_001
    ("receipts", "4135d788-deeb-4649-b73e-cb69873d17ee"),  # Client_002
    ("receipts", "0845355d-cd77-49c6-8e32-ac31f99a481a"),  # Client_004
    ("receipts", "22993314-17c3-480c-87c4-28b31e214439"),  # Client_004
    ("receipts", "23821d2e-90de-4da5-9de2-72fb56c18b3f"),  # Client_004
    ("receipts", "64bd03c7-9b95-4ed3-9a40-f21736fd36ec"),  # Client_004
    ("receipts", "6a3b0214-b960-48e2-9f5c-f242a757e06a"),  # Client_004
    ("receipts", "86ea018a-1777-4d96-a567-935bce16d2d8"),  # Client_004
    ("receipts", "8819e8e5-843b-41ab-a7fd-d360616db6f7"),  # Client_004
    ("receipts", "8f3a6535-28ad-4f06-96cb-b526f6c926c7"),  # Client_004, bank_attachment
    ("receipts", "a96ab8f7-3af1-42e7-bd98-dee8be2529b8"),  # Client_004, discarded
    ("receipts", "aff2d279-fc61-4f5d-9dba-c42245176dfe"),  # Client_004
    ("receipts", "faaabe75-107f-4205-a7ba-77027ae0d405"),  # Client_004
    ("receipts", "50ea3d64-f128-40d3-9c5e-e149a1d23183"),  # Client_005
    ("statements", "8a517f4f-2581-4baf-a435-af81a2c844fc"),  # Client_004
})

TABLES = (("receipts", "receipt_id"), ("statements", "statement_id"),
          ("attachments", "attachment_id"))
RECORD_NAME = "client_folders_filed_under.json"
TAX_YEAR_RE = r"\d{4}-\d{2}"
DATE_RE = r"\d{4}-\d{2}-\d{2}"
HMRC_RANGE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})-to-(\d{4}-\d{2}-\d{2})")


def tax_year(date_str: str) -> str:
    """`worker.filing.determine_tax_year()`, which this script may not import
    because `worker.filing` imports config. Held equal by a test."""
    dt = datetime.fromisoformat(date_str)
    start = dt.year if (dt.month > 4 or (dt.month == 4 and dt.day >= 6)) else dt.year - 1
    return f"{start}-{str(start + 1)[-2:]}"


def norm(path) -> str:
    return os.path.normcase(os.path.normpath(str(path)))


def is_within(path, folder) -> bool:
    p, f = norm(path), norm(folder)
    return p == f or p.startswith(f.rstrip("\\/") + os.sep)


@dataclass
class Move:
    key: str
    source: Path
    target: Path
    raw_platform: str | None = None   # the platform as the source folder spells it
    files: list = field(default_factory=list)   # (old file, new file) inside


@dataclass
class Plan:
    moves: list = field(default_factory=list)          # folder moves
    file_moves: list = field(default_factory=list)     # (key, old, new) single files
    rows: list = field(default_factory=list)           # (table, id, old, new)
    cleared: list = field(default_factory=list)        # (table, id, old)
    deliveries: list = field(default_factory=list)     # (log file, line dict), D16
    refusals: list = field(default_factory=list)
    outside: list = field(default_factory=list)        # noted, never touched
    counts: dict = field(default_factory=dict)
    legacy: bool = True
    source_format: str = tpl.DEFAULT_TAX_YEAR_FORMAT   # D17b
    target_format: str = tpl.DEFAULT_TAX_YEAR_FORMAT
    targets: dict = field(default_factory=dict)        # parsed target templates
    clients_root: Path = Path(".")
    target_templates: dict = field(default_factory=dict)

    @property
    def safe(self) -> bool:
        return not self.refusals


def _segment_regex(segment: str) -> re.Pattern:
    """A segment as a pattern. `{tax_year}` takes any folder name here and is
    read back in the source format by `find_instances()`, D17b."""
    pattern = re.escape(segment)
    pattern = pattern.replace(re.escape("{tax_year}"), r"(?P<tax_year>[^\\/]+)")
    pattern = pattern.replace(re.escape("{pack_date}"), f"(?P<pack_date>{DATE_RE})")
    pattern = pattern.replace(re.escape("{platform}"), r"(?P<platform>[^\\/]+)")
    return re.compile(f"^{pattern}$", re.IGNORECASE)


def find_instances(client: Path, segments, tax_year_format: str = tpl.DEFAULT_TAX_YEAR_FORMAT) -> list:
    """Every folder under `client` matching the template, with its token values.

    **A year folder counts only if it reads back in `tax_year_format`**, D17b,
    and its value is then the canonical `2026-27` whatever the folder is
    called. A folder that does not read back is skipped here; in the old
    layout the sweep of the IntelliBooks folder then refuses it as unaccounted for.
    """
    found = [(client, {})]
    for segment in segments:
        regex = _segment_regex(segment)
        nxt = []
        for folder, values in found:
            if not folder.is_dir():
                continue
            for child in sorted(folder.iterdir()):
                match = regex.match(child.name) if child.is_dir() else None
                if not match:
                    continue
                found_values = {k: v for k, v in match.groupdict().items() if v is not None}
                if "tax_year" in found_values:
                    canonical = tpl.canonical_tax_year(found_values["tax_year"], tax_year_format)
                    if canonical is None:
                        continue
                    found_values["tax_year"] = canonical
                nxt.append((child, dict(values, **found_values)))
        found = nxt
    return found


def target_for(client: Path, segments, values: dict,
               tax_year_format: str = tpl.DEFAULT_TAX_YEAR_FORMAT) -> Path:
    """Where a folder goes. `values["tax_year"]` is canonical and is written in
    the target's `tax_year_format`, D17b."""
    segments = [s.replace("{pack_date}", values.get("pack_date") or "{pack_date}")
                for s in segments]
    return client.joinpath(*tpl.render(segments, tax_year=values.get("tax_year"),
                                       platform=values.get("platform"),
                                       tax_year_format=tax_year_format))


def _statement_file_target(move: Move, name: str) -> str:
    """`uber_2026-10-05.pdf` becomes `Uber_2026-10-05.pdf`, D14. Other names stay."""
    if move.key != tpl.FOLDER_APP_STATEMENTS or not move.raw_platform:
        return name
    prefix = f"{move.raw_platform}_"
    if name.lower().startswith(prefix.lower()):
        return f"{tpl.platform_label(move.raw_platform)}_{name[len(prefix):]}"
    return name


def read_firm_templates(firms_json: Path) -> tuple:
    """The firm's templates and its tax year format, D6 and D17b."""
    payload = json.loads(Path(firms_json).read_text(encoding="utf-8"))
    firms = [f for f in payload.get("firms", []) if isinstance(f, dict)]
    if len(firms) != 1:
        raise SystemExit(f"{firms_json} must name exactly one firm; it names {len(firms)}")
    firm = firms[0]
    templates = tpl.parse_block(firm.get("client_folders"), firm.get("firm_id"),
                                "client_folders", firms_json,
                                "Write it on the Firm Settings page in IntelliBooks Desktop, "
                                "or by hand, before running this script.")
    fmt = tpl.parse_tax_year_format(firm.get(tpl.TAX_YEAR_FORMAT_FIELD),
                                    f"{tpl.TAX_YEAR_FORMAT_FIELD} in {firms_json}")
    return templates, fmt


def plan(conn, clients_root: Path, targets: dict, recorded: dict | None,
         delivery_dir: Path | None = None,
         target_format: str = tpl.DEFAULT_TAX_YEAR_FORMAT) -> Plan:
    # D17b. The old layout, and a record written before D17b, are short.
    source_format = ((recorded or {}).get(tpl.TAX_YEAR_FORMAT_FIELD)
                     or tpl.DEFAULT_TAX_YEAR_FORMAT)
    result = Plan(legacy=recorded is None, clients_root=Path(clients_root),
                  target_templates={k: tpl.as_text(v) for k, v in targets.items()},
                  source_format=source_format, target_format=target_format,
                  targets=dict(targets))
    clients_root = Path(clients_root)
    if recorded is None:
        sources = LEGACY_PIPELINE
    else:
        sources = {k: [tuple(recorded[k].split("/"))] for k in tpl.PIPELINE_OWNED_CLIENT_FOLDERS}

    for client in sorted(p for p in clients_root.iterdir() if p.is_dir()):
        accounted = []   # folders whose whole content is accounted for
        for key, templates in sources.items():
            # Nothing to move for a key whose template is unchanged and whose
            # year folders, if it has any, are already in the target format.
            if (recorded is not None and recorded.get(key) == tpl.as_text(targets[key])
                    and (source_format == target_format
                         or tpl.TOKEN_TAX_YEAR not in targets[key])):
                continue
            for segments in templates:
                for folder, values in find_instances(client, segments, source_format):
                    target = target_for(client, targets[key], values, target_format)
                    move = Move(key, folder, target, values.get("platform"))
                    accounted.append(folder)
                    if is_within(target, folder) or is_within(folder, target):
                        result.refusals.append(f"{folder} and its target {target} "
                                               f"contain one another")
                        continue
                    if target.exists():
                        result.refusals.append(f"{target} already exists, and {folder} "
                                               f"would move into it")
                        continue
                    for item in sorted(folder.rglob("*")):
                        if item.is_file():
                            rel = item.relative_to(folder)
                            new_rel = rel.with_name(_statement_file_target(move, rel.name))
                            move.files.append((item, target / new_rel))
                    result.moves.append(move)

        if recorded is None:
            ib = client / OLD_PARENT
            # Reports, the capture reports folder before D7.
            reports = client.joinpath(*LEGACY_REPORTS)
            if reports.is_dir():
                target = target_for(client, targets[tpl.FOLDER_CAPTURE_REPORTS], {})
                accounted.append(reports)
                if target.exists():
                    result.refusals.append(f"{target} already exists, and {reports} "
                                           f"would move into it")
                else:
                    move = Move(tpl.FOLDER_CAPTURE_REPORTS, reports, target)
                    move.files = [(f, target / f.relative_to(reports))
                                  for f in sorted(reports.rglob("*")) if f.is_file()]
                    result.moves.append(move)
            # HMRC Summaries, flat before D5; each file goes to its own year.
            hmrc = client.joinpath(*LEGACY_HMRC)
            if hmrc.is_dir():
                accounted.append(hmrc)
                for item in sorted(hmrc.iterdir()):
                    match = HMRC_RANGE_RE.search(item.name) if item.is_file() else None
                    if not match:
                        result.refusals.append(f"{item} does not name a date range, so "
                                               f"its tax year cannot be read")
                        continue
                    years = {tax_year(match.group(1)), tax_year(match.group(2))}
                    if len(years) != 1:
                        result.refusals.append(f"{item} spans {sorted(years)}, so which "
                                               f"year folder it belongs in is a decision")
                        continue
                    folder = target_for(client, targets[tpl.FOLDER_HMRC_SUMMARIES],
                                        {"tax_year": years.pop()}, target_format)
                    if folder.exists():
                        result.refusals.append(f"{folder} already exists, and {item} "
                                               f"would move into it")
                        continue
                    new = folder / item.name
                    result.file_moves.append((tpl.FOLDER_HMRC_SUMMARIES, item, new))
            # Handover Pack, one folder per pack date.
            handover = client.joinpath(*LEGACY_HANDOVER)
            if handover.is_dir():
                accounted.append(handover)
                for item in sorted(handover.iterdir()):
                    if not (item.is_dir() and re.fullmatch(DATE_RE, item.name)):
                        result.refusals.append(f"{item} is not a pack date folder")
                        continue
                    target = target_for(client, targets[tpl.FOLDER_HANDOVER_PACK],
                                        {"pack_date": item.name})
                    if target.exists():
                        result.refusals.append(f"{target} already exists, and {item} "
                                               f"would move into it")
                        continue
                    move = Move(tpl.FOLDER_HANDOVER_PACK, item, target)
                    move.files = [(f, target / f.relative_to(item))
                                  for f in sorted(item.rglob("*")) if f.is_file()]
                    result.moves.append(move)
            # Anything else under IntelliBooks\ is not accounted for.
            if ib.is_dir():
                for item in sorted(ib.rglob("*")):
                    if any(is_within(item, a) for a in accounted):
                        continue
                    if item.is_dir() and item.parent == ib and item.name in LEGACY_CHILDREN:
                        continue   # an old kind folder: emptied and removed
                    if item.is_dir() and any(is_within(a, item) for a in accounted):
                        continue   # an ancestor of something accounted for
                    if item.is_dir() and not any(item.iterdir()):
                        result.refusals.append(f"{item} is an empty folder the old "
                                               f"layout did not have")
                        continue
                    result.refusals.append(f"{item} is under {ib} and this migration "
                                           f"does not account for it")
            # Noted and left alone: a Statements\ at the client root, as the
            # 27 November script reported it.
            if (client / "Statements").is_dir():
                result.outside.append(client / "Statements")

    _plan_rows(conn, clients_root, result)
    if delivery_dir is not None:
        _plan_deliveries(conn, clients_root, Path(delivery_dir), result)
    return result


def _under_old_parent(filed, clients_root: Path) -> bool:
    """True for `{clients_root}\\{client}\\IntelliBooks\\...`."""
    try:
        parts = Path(filed).relative_to(clients_root).parts
    except ValueError:
        return False
    return len(parts) > 2 and parts[1].lower() == OLD_PARENT.lower()


def _client_of(path: Path, clients_root: Path) -> Path:
    return clients_root / path.relative_to(clients_root).parts[0]


def _remove_emptied(start: Path, client: Path, warnings: list) -> list:
    """Remove `start` and its parents while they are empty, stopping below
    `client`. Returns what was removed. Never removes a client folder.

    **A folder that will not go is a warning, not a failure**, added after the
    live run of 2026-11-29 21:46:53 stopped on an `os.rmdir()` refused with
    WinError 5: OneDrive had set the read-only attribute on the emptied
    folders. An empty folder left behind is harmless, so it is named in
    `warnings` and the climb stops there.
    """
    removed = []
    folder = start
    while is_within(folder, client) and norm(folder) != norm(client):
        if folder.is_dir():
            if any(folder.iterdir()):
                break
            try:
                folder.rmdir()
            except OSError as error:
                warnings.append(f"could not remove {folder}: {error}")
                break
            removed.append(folder)
        folder = folder.parent
    return removed


def _pipeline_version() -> str:
    """HEAD's short hash, as `config.get_pipeline_version()` gives it, read
    without importing config. "unknown" when git is not there."""
    import subprocess
    try:
        done = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, cwd=Path(__file__).parent, timeout=10)
        return done.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _plan_deliveries(conn, clients_root: Path, delivery_dir: Path, result: Plan) -> None:
    r"""D16, Paul's decision of 2026-11-29: a moved document gets a line giving
    its new path.

    **Decided from the end state, not from what this run moves.** Rewritten
    after the live run of 2026-11-29 21:46:53 moved the files and committed the
    database, then failed before appending: the first version planned lines
    only from paths repointed in the same run, so a resumed run would have
    repointed none and appended none, and the 47 lines would never have been
    written. Now, for every `receipts` row whose path survives this run (its
    new path if this run repoints it, else the stored one, and not a row this
    run clears):

    1. **Never delivered, no line.** If the client's log holds no line for the
       receipt, it gets none. The log records what `worker/client_copy.py`
       delivered, and a move does not make a delivery.
    2. **Its current line.** The receipt's lines, less any whose
       `document_path` some line names as `moved_from`. That is Desktop's
       `deliveryCheckReport()` rule, so the two read the log the same way.
       Paths are compared as Desktop compares them: `/` and lower case.
    3. **Already right, no line.** If the current line's path is the receipt's
       path now, nothing is appended. That is how a second run, or a run after
       a normal one, does not add a second line.
    4. **Otherwise one line**, `moved_from` naming the current line's path.
       More than one current line refuses: which one moved is not knowable.

    **The shape is a delivery line plus two keys**, unchanged: `client_id`,
    `receipt_id`, `document_path`, `timestamp`, `pipeline_version` as
    `_record_delivery()` writes them, then `moved_from` and `moved_by`.

    Nothing is read or written when the folder is not there.
    """
    if not delivery_dir.is_dir():
        return
    cleared = {row_id for table, row_id, _old in result.cleared if table == "receipts"}
    repointed = {row_id: new for table, row_id, _old, new in result.rows if table == "receipts"}
    try:
        stored = conn.execute("SELECT receipt_id, client_id, filed_path FROM receipts "
                              "WHERE filed_path IS NOT NULL AND filed_path != '' "
                              "ORDER BY receipt_id").fetchall()
    except sqlite3.OperationalError:
        return
    by_client = {}
    for receipt_id, client_id, filed in stored:
        if receipt_id in cleared or not client_id or Path(client_id).name != client_id:
            continue
        path = Path(repointed.get(receipt_id, filed))
        if not is_within(path, clients_root) or norm(path) == norm(clients_root):
            continue
        by_client.setdefault(client_id, []).append((receipt_id, path))

    def key(p):
        return str(p).replace("\\", "/").lstrip("/").lower()

    version = _pipeline_version()
    now = datetime.now(timezone.utc).isoformat()
    for client_id, receipts in sorted(by_client.items()):
        log = delivery_dir / f"{client_id}.log"
        if not log.is_file():
            continue
        entries = []
        for text in log.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(text)
            except ValueError:
                continue
            if isinstance(entry, dict):
                entries.append(entry)
        superseded = {key(e.get("moved_from")) for e in entries if e.get("moved_from")}
        for receipt_id, path in receipts:
            mine = [str(e.get("document_path") or "") for e in entries
                    if e.get("receipt_id") == receipt_id]
            if not mine:
                continue
            current = sorted({p for p in mine if key(p) not in superseded}, key=key)
            rel = path.relative_to(_client_of(path, clients_root)).as_posix()
            if any(key(p) == key(rel) for p in current):
                continue
            if len(current) != 1:
                result.refusals.append(
                    f"{log.name} holds {len(current)} current lines for receipt "
                    f"{receipt_id}, {current}, so which one moved to {rel} cannot be told")
                continue
            result.deliveries.append((log, {
                "client_id": client_id,
                "receipt_id": receipt_id,
                "document_path": rel,
                "timestamp": now,
                "pipeline_version": version,
                "moved_from": current[0],
                "moved_by": Path(__file__).name,
            }))


def _in_target_layout(filed: Path, clients_root: Path, result: Plan) -> bool:
    """True when the file's folder is one a pipeline-owned target template
    names, with any year folder written in the target format. Paths outside
    the client top folder are not this script's and count as in."""
    try:
        parts = filed.relative_to(clients_root).parts[1:-1]
    except ValueError:
        return True
    for key in tpl.PIPELINE_OWNED_CLIENT_FOLDERS:
        segments = result.targets.get(key, ())
        if len(segments) != len(parts):
            continue
        if all(_segment_fits(seg, part, result.target_format)
               for seg, part in zip(segments, parts)):
            return True
    return False


def _segment_fits(segment: str, name: str, fmt: str) -> bool:
    if segment == tpl.TOKEN_TAX_YEAR:
        return tpl.canonical_tax_year(name, fmt) is not None
    if segment == tpl.TOKEN_PLATFORM:
        return True
    return segment.lower() == name.lower()


def _plan_rows(conn, clients_root: Path, result: Plan) -> None:
    moved = {}
    for move in result.moves:
        for old, new in move.files:
            moved[norm(old)] = new
    for _key, old, new in result.file_moves:
        moved[norm(old)] = new
    stale_folder = clients_root.joinpath(*STALE_FOLDER)

    for table, id_col in TABLES:
        try:
            rows = conn.execute(
                f"SELECT {id_col}, client_id, filed_path, "
                f"{'status' if table == 'receipts' else 'NULL'} FROM {table}").fetchall()
        except sqlite3.OperationalError:
            rows = []
        with_path = [r for r in rows if r[2]]
        present = [r for r in with_path if Path(r[2]).is_file()]
        result.counts[table] = {
            "rows": len(rows), "with_filed_path": len(with_path),
            "file_exists": len(present), "file_missing": len(with_path) - len(present),
            "clients": sorted({r[1] for r in with_path}),
            "clients_missing": sorted({r[1] for r in with_path if not Path(r[2]).is_file()}),
        }
        for row_id, client_id, filed, status in with_path:
            exists = Path(filed).is_file()
            if (table == "receipts" and status == STALE_STATUS and not exists
                    and norm(Path(filed).parent) == norm(stale_folder)):
                result.cleared.append((table, row_id, filed))
                continue
            if not exists and (table, row_id) in CLEARED_BY_DECISION:
                result.cleared.append((table, row_id, filed))
                continue
            if not exists:
                result.refusals.append(
                    f"{table} {row_id} ({client_id}, {status or 'n/a'}): filed_path "
                    f"{filed} names no file")
                continue
            new = moved.get(norm(filed))
            if new is not None:
                result.rows.append((table, row_id, filed, str(new)))
            elif not _in_target_layout(Path(filed), clients_root, result):
                # The backstop, whatever the reason nothing above matched it:
                # a stored path left in a folder the new layout does not have
                # would be recorded as filed under templates it is not under.
                result.refusals.append(
                    f"{table} {row_id}: {filed} is in no folder of the new layout "
                    f"and nothing here moves it")
            elif result.legacy and _under_old_parent(filed, clients_root):
                # On disk, under a client's IntelliBooks\, and nothing above
                # moves it: it would be left behind with the folder going.
                result.refusals.append(f"{table} {row_id}: {filed} is under an "
                                       f"IntelliBooks folder and nothing here moves it")


def report(result: Plan) -> None:
    print(f"moving from: {'the layout before 2026-11-29, under IntelliBooks' if result.legacy else 'the recorded templates'}")
    print(f"tax year format: {result.source_format} -> {result.target_format}")
    print("moving to:")
    for key, value in result.target_templates.items():
        print(f"  {key}: {value}")
    print("stored paths, enumerated:")
    for table, c in result.counts.items():
        print(f"  {table}: {c['rows']} rows, {c['with_filed_path']} with a filed_path, "
              f"{c['file_exists']} on disk, {c['file_missing']} not. Clients: "
              f"{', '.join(c['clients']) or 'none'}. Missing files for: "
              f"{', '.join(c['clients_missing']) or 'none'}")
    print(f"folders to move: {len(result.moves)}")
    for move in result.moves:
        renamed = sum(1 for o, n in move.files if o.name != n.name)
        print(f"  [{move.key}] {move.source}\n    -> {move.target}  "
              f"({len(move.files)} files{f', {renamed} renamed' if renamed else ''})")
    print(f"single files to move: {len(result.file_moves)}")
    for key, old, new in result.file_moves:
        print(f"  [{key}] {old}\n    -> {new}")
    print(f"delivery log lines to append: {len(result.deliveries)}")
    for log, line in result.deliveries:
        print(f"  {log.name} {line['receipt_id']}: {line['moved_from']}\n"
              f"    -> {line['document_path']}")
    print(f"stored paths to repoint: {len(result.rows)}")
    for table, row_id, _old, new in result.rows:
        print(f"  {table} {row_id} -> {new}")
    print(f"stale stored paths to clear: {len(result.cleared)}")
    for table, row_id, old in result.cleared:
        print(f"  {table} {row_id}: {old}")
    print(f"noted outside the migration, left alone: {len(result.outside)}")
    for path in result.outside:
        print(f"  {path}")
    print(f"refusals: {len(result.refusals)}")
    for reason in result.refusals:
        print(f"  {reason}")


def apply(conn, db_path: Path, result: Plan, targets: dict) -> Path:
    """Back up, move, repoint, read back, record. Raises on any mismatch."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup = db_path.with_name(f"{db_path.stem}-backup-{stamp}-before-client-folders.db")
    copy = sqlite3.connect(backup)
    conn.backup(copy)
    copy.close()

    for move in result.moves:
        move.target.parent.mkdir(parents=True, exist_ok=True)
        move.source.rename(move.target)
        for old, new in move.files:
            landed = move.target / old.relative_to(move.source)
            if landed.name != new.name:
                landed.rename(new)
    for _key, old, new in result.file_moves:
        new.parent.mkdir(parents=True, exist_ok=True)
        old.rename(new)

    with conn:
        for table, row_id, _old, new in result.rows:
            id_col = dict(TABLES)[table]
            conn.execute(f"UPDATE {table} SET filed_path = ? WHERE {id_col} = ?",
                         (new, row_id))
        for table, row_id, _old in result.cleared:
            id_col = dict(TABLES)[table]
            conn.execute(f"UPDATE {table} SET filed_path = NULL WHERE {id_col} = ?",
                         (row_id,))

    # Read back.
    for move in result.moves:
        if move.source.exists() or not move.target.is_dir():
            raise RuntimeError(f"read back: {move.source} -> {move.target} did not land")
        for _old, new in move.files:
            if not new.is_file():
                raise RuntimeError(f"read back: {new} is not there")
    for _key, old, new in result.file_moves:
        if old.exists() or not new.is_file():
            raise RuntimeError(f"read back: {old} -> {new} did not land")
    for table, row_id, _old, new in result.rows:
        id_col = dict(TABLES)[table]
        (stored,) = conn.execute(f"SELECT filed_path FROM {table} WHERE {id_col} = ?",
                                 (row_id,)).fetchone()
        if stored != new or not Path(stored).is_file():
            raise RuntimeError(f"read back: {table} {row_id} holds {stored}")
    for table, row_id, _old in result.cleared:
        id_col = dict(TABLES)[table]
        (stored,) = conn.execute(f"SELECT filed_path FROM {table} WHERE {id_col} = ?",
                                 (row_id,)).fetchone()
        if stored is not None:
            raise RuntimeError(f"read back: {table} {row_id} still holds {stored}")

    # D16: one line per moved delivered document, appended after everything
    # above has read back, so no line names a path that is not there. Append
    # only, never a rewrite: rule 1, and each old line was true on its date.
    for log, line in result.deliveries:
        with log.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(line) + "\n")
    for log, line in result.deliveries:
        if json.dumps(line) not in log.read_text(encoding="utf-8").splitlines():
            raise RuntimeError(f"read back: {log} has no line for {line['receipt_id']}")

    record = db_path.parent / RECORD_NAME
    record.write_text(json.dumps({
        "schema": 1,
        "templates": dict({k: tpl.as_text(targets[k]) for k in tpl.PIPELINE_OWNED_CLIENT_FOLDERS},
                          **{tpl.TAX_YEAR_FORMAT_FIELD: result.target_format}),
        "written_by": Path(__file__).name,
        "written_at": datetime.now(timezone.utc).isoformat(),
    }, indent=2) + "\n", encoding="utf-8")

    # LAST: remove what the moves emptied, upwards from each source, never a
    # client folder; in the old layout that ends with IntelliBooks\ itself, D5.
    # **Last, and a folder that will not go is a warning**, after the live run
    # of 2026-11-29 21:46:53 stopped here before the read-back, the delivery
    # lines and the record. An empty folder left behind is harmless; a missing
    # record stops the pipeline.
    warnings = []
    for start in ([m.source.parent for m in result.moves]
                  + [o.parent for _k, o, _n in result.file_moves]):
        _remove_emptied(start, _client_of(start, result.clients_root), warnings)
    if result.legacy:
        for client in sorted(p for p in result.clients_root.iterdir() if p.is_dir()):
            ib = client / OLD_PARENT
            if ib.is_dir():
                for kind in sorted(ib.iterdir()):
                    if kind.is_dir() and kind.name in LEGACY_CHILDREN:
                        _remove_emptied(kind, client, warnings)
                _remove_emptied(ib, client, warnings)
                if ib.exists() and not any(w.startswith(f"could not remove {ib}") for w in warnings):
                    warnings.append(f"{ib} is still there")
    return backup, warnings


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true",
                        help="actually move and repoint. Without it this is a dry run.")
    parser.add_argument("--db", help="a database other than config.DB_PATH, for rehearsing.")
    parser.add_argument("--clients-root",
                        help="a client top folder other than config.CLIENTS_ROOT.")
    parser.add_argument("--firms", help="a firms.json other than config.FIRMS_JSON.")
    parser.add_argument("--delivery-dir",
                        help=r"a delivery log folder other than IntelliBooks\Delivery.")
    args = parser.parse_args(argv)

    if args.db and args.clients_root and args.firms and args.delivery_dir:
        db_path, clients_root, firms_json = Path(args.db), Path(args.clients_root), Path(args.firms)
        delivery_dir = Path(args.delivery_dir)
    else:
        # config refuses at import when firms.json has no client_folders block,
        # and says so; that is the right answer here as well.
        import config
        db_path = Path(args.db) if args.db else config.DB_PATH
        clients_root = Path(args.clients_root) if args.clients_root else config.CLIENTS_ROOT
        firms_json = Path(args.firms) if args.firms else config.FIRMS_JSON
        delivery_dir = (Path(args.delivery_dir) if args.delivery_dir
                        else config.INTELLIBOOKS_ROOT / config.DELIVERY_FOLDER_NAME)

    print(f"database: {db_path}\nclient top folder: {clients_root}\nfirms: {firms_json}")
    if not db_path.is_file():
        print("no database there; nothing done")
        return 1
    if not clients_root.is_dir():
        print("no client top folder there; nothing done")
        return 1
    targets, target_format = read_firm_templates(firms_json)
    record = db_path.parent / RECORD_NAME
    recorded = None
    if record.is_file():
        recorded = json.loads(record.read_text(encoding="utf-8")).get("templates")
        print(f"record of the templates last filed under: {record}")
    # Read-only unless writing, so a dry run cannot change the database at all.
    conn = (sqlite3.connect(db_path) if args.write
            else sqlite3.connect(f"file:{db_path.as_posix()}?mode=ro", uri=True))
    try:
        print(f"delivery logs: {delivery_dir}")
        result = plan(conn, clients_root, targets, recorded, delivery_dir, target_format)
        report(result)
        if not result.safe:
            print("REFUSED: nothing changed. Resolve the refusals above first.")
            return 2
        if not args.write:
            print("dry run: nothing changed. Run again with --write to apply.")
            return 0
        backup, warnings = apply(conn, db_path, result, targets)
        print(f"applied and read back. Database copy taken first: {backup}")
        print(f"folders left behind: {len(warnings)}")
        for warning in warnings:
            print(f"  WARNING {warning}")
        print(f"recorded the templates now filed under: {record}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
