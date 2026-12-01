r"""Attachments: recording, filing, publishing and changing the kind. Step 10br.

**Attachments means App Statements, Bank Statements and Other Attachments
together.** Paul's definition of 2026-10-21, and never the third on its own.

## Where each document is kept

Four places, named separately, and the word "store" is not used:

- **The archive**, `Intellibills\Documents\{client_id}\{year}\{month}\`. Written
  once on arrival by `save_file()` or `save_inbox_file()`, filed by arrival
  month, never moved. **Nothing here writes to it**: every document reaches
  this module already archived, and a change of kind moves no archived file.
- **The database table**: `statements` for a complete App Statement, and the
  new `attachments` for everything else, an incomplete App Statement included.
- **The record file**, `Intellibills\Attachments\{client_id}-attachments.json`.
  **Written by IntelliBooks Desktop and never by the pipeline**, the correction
  of 2026-10-21. This module's half ends at publishing the item.
- **The client folder copy**, `Clients\{client_folder_name}\` and the firm's
  `app_statements`, `bank_statements` or `other_attachments` folder from its
  `client_folders` setting, made on arrival where the client is known.
  ~~`Clients\{client_folder_name}\IntelliBooks\` and one of `App Statements\`,
  `Bank Statements\` or `Other Attachments\`~~ until 2026-11-29, D5 and D6.

## The item, a contract with IntelliBooks Desktop

One JSON file per document, `Intellibills\Incoming\Attachments\{document_id}.json`,
Paul's answer of 2026-11-26. **Republished whenever the document changes**, so
Desktop upserts by `document_id`. **The keys are `item_for()`'s**, plus
`archive_path` and `image_media_type` from `publish.build_item()`. ~~Keys are in
`ITEM_KEYS`~~, deleted 2026-11-30: a hand-kept copy nothing read. They were
written out field by field in `2026-11-27_REPORT_claude_code_attachments_stage_one.md`,
and `removed` was added on 2026-11-30.

## Review is a state and not a kind

Decision seven. Any row of any kind may carry it, and an Attachment marked for
review is published like any other, decision thirteen: "We cannot have files
languishing forever in a purgatory folder." **Nothing is written only to
`Intellibills\Review\`, and nothing here writes there at all.**
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional

import config
from worker import app_statement_period, london_time, note_fields
from worker.filing import (
    attachment_destination,
    determine_tax_year,
    get_client_directory,
    platform_label,
    statement_destination,
)
from worker.publish import (
    REPUBLISH_FILE_REPLACED,
    REPUBLISH_KIND_CHANGED,
    REPUBLISH_REMOVED,
    publish_receipt,
)

logger = logging.getLogger(__name__)

# ~~ITEM_KEYS~~ deleted 2026-11-30, Paul's decision. It was a second copy of
# `item_for()`'s keys kept by hand, and nothing read it. The item contract is
# `item_for()` itself, plus the two keys `publish.build_item()` adds.
ITEM_SCHEMA = 1

# Review reasons, worded for the person reading the Documents tab.
NO_CLIENT = "no client could be resolved for this document"
NO_PLATFORM = "the platform of this App Statement is not known"
NOT_UBER_WEEK = ("the week ending is read only from Uber statements until a Bolt or "
                 "FreeNow sample exists, so it needs supplying by hand")
NO_WEEK = "the week ending of this App Statement is not known"

# attachment_events acts.
ACT_CLASSIFIED = "classified"
ACT_RECORDED = "recorded"
ACT_KIND_CHANGED = "kind_changed"
#: D21a. On the kept row: its file was replaced by a newer one for the same
#: week. The detail is shaped as `recorded`'s, plus `before` and `replaced_by`,
#: so `find_document()` reads the newer file's name and arrival off it.
ACT_REPLACED = "replaced"
#: D21a and D21c. On an id that has no row of its own: which document it now
#: means. Written where a second document for a week replaced the first, and
#: where the same bytes were attached again, so an id IntelliBooks Desktop
#: already put on a bank line still finds the document. `resolve_document()`.
ACT_POINTED = "pointed"
POINTED_REPLACED = "replaced"
POINTED_SAME_BYTES = "same_bytes"

_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def client_folder_name(client_id: Optional[str]) -> Optional[str]:
    """The folder under Clients, or None. `app._client_folder_name()`'s rule:
    an unresolved client files nothing into `Clients\\`."""
    if not client_id or client_id == config.UNKNOWN_CLIENT_ID:
        return None
    return (config.CLIENTS_BY_ID.get(client_id) or {}).get("client_folder_name") or None


def exchange_dir() -> Path:
    """`Intellibills\\Incoming\\Attachments\\`, composed at call time."""
    return Path(config.INTELLIBOOKS_PUBLISH_DIR) / config.ATTACHMENTS_EXCHANGE_FOLDER_NAME


def record_classification(repo, document_id: str, classification, filename: str) -> None:
    """The `classified` event, for every classification, receipts included.

    **This is where the cost per document is read from**: the token counts are
    in its detail. Logged rather than raised on failure, because an audit row
    that cannot be written must not lose the document it describes.
    """
    try:
        repo.save_attachment_event(document_id, ACT_CLASSIFIED,
                                   dict(classification.detail(), filename=filename))
    except Exception as exc:
        logger.error(f"could not record the classification of {document_id}: {exc}")


@dataclass
class Recorded:
    """What became of one Attachment. `outcome` feeds the email ranking.

    **`marked_for_review` and not `needs_review`**, deliberately.
    `categorisation.needs_review` is a flag nothing may branch on, held by
    `tests/test_fallback_accounts.py` on the attribute name, and one word for
    two things is the trap `CLAUDE.md` records about `postTxn()`. Found by that
    test on 2026-11-27, when this field first carried the other name.
    """

    document_id: str
    table: str
    kind: str
    marked_for_review: bool
    #: D21a. The id that arrived, where it replaced the file of `document_id`
    #: rather than becoming a row of its own. None otherwise.
    replaced_by: Optional[str] = None

    @property
    def outcome(self) -> str:
        return "needs_review" if self.marked_for_review else "attachment"


def _app_statement_reasons(client_folder: Optional[str], platform: Optional[str],
                           week_ending: Optional[str], file_path: Path) -> tuple[list, Optional[str]]:
    """Why an App Statement cannot be a `statements` row yet, and its week ending.

    An Uber PDF has its week ending read off it, Paul's instruction to use the
    Uber parser. Bolt and FreeNow are marked for review, his answer of
    2026-11-26.
    """
    reasons = []
    if not client_folder:
        reasons.append(NO_CLIENT)
    # Presence only, as the statement branch always tested. A platform the
    # capture app's sidecar names is trusted as it comes; the classifier's is
    # already one of APP_STATEMENT_PLATFORMS or None, by parse_reply().
    if not platform:
        reasons.append(NO_PLATFORM)
    elif not week_ending:
        if platform.lower() == "uber":
            week_ending, why = app_statement_period.uber_week_ending(file_path)
            if why:
                reasons.append(why)
        else:
            reasons.append(NOT_UBER_WEEK)
    return reasons, week_ending


def received_on(record: dict) -> str:
    """The London day a document was received, `YYYY-MM-DD`. Item 85.

    For `attachment_filename()` in `worker\\filing.py`, which names a document
    the WhatsApp router sent without a file name of its own by its kind and
    this day.

    **`email_received_at` first, then `created_at`**, the same choice
    `item_for()` below makes for the item's `received_at`, so the client folder
    name and IntelliBooks Desktop's Received column give the same day. Every
    arrival route writes `email_received_at` except the attach route in
    `worker\\attached.py`, where `created_at` is when the pipeline recorded it.
    A change of kind reads the row as it stands, so the day is the arrival's
    and not the day of the change.

    In Europe/London through `london_time.day()`: a document received at
    23:30 UTC on 30 June arrived on 1 July for anybody in Britain. The empty
    string where neither reads as a timestamp.
    """
    return (london_time.day(record.get("email_received_at"))
            or london_time.day(record.get("created_at")))


def record_attachment(repo, *, document_id: str, kind: str, client_id: str,
                      firm_id: str, source: str, message_id: str, filename: str,
                      file_hash: str, file_path, email_subject=None, email_from=None,
                      email_received_at=None, platform=None, week_ending=None,
                      review_reasons=(), replaces_receipt: bool = False,
                      existing_copy=None, replace_same_week: bool = False,
                      republish_reason: Optional[str] = None) -> Recorded:
    """Record one arriving Attachment, copy it into the client folder, publish it.

    The document is already in the archive at `file_path`. **The client folder
    copy is made from the archive copy**, never from an inbox file that is about
    to move.

    `existing_copy` is a client folder copy the document already has, a
    receipt's in `Receipts\\`. **It is moved rather than a second one made**,
    Paul's decision of 2026-11-27 for a receipt turned into an Attachment.

    `replace_same_week`, D21a, Paul's decision of 2026-11-30: a complete App
    Statement for a client, platform and week that already has a `statements`
    row replaces that row's file rather than filing beside it as `-2`. See
    `_replace_statement()`. ~~**True from the four arrival routes only**, the
    email and inbox routes in `app.py` and the attach route in
    `worker\\attached.py`. The two routes that turn an existing receipt into a
    document leave it False, because IntelliBooks Desktop holds that receipt
    under the arriving id and an item published under the kept id would not
    tell it to drop the receipt.~~ **True from every caller from 2026-11-30,
    D28, Paul's decision that D21a covers a change of kind**: the four arrival
    routes and the two that turn an existing receipt into a document,
    `reclassify_failed_receipt()` and `_receipt_to_attachment()`. The row
    already filed survives. A change of kind on a document already recorded
    goes through `_change_into_a_week_already_filed()` instead.

    `republish_reason`, D26 extended: passed by the two receipt conversions,
    whose id has usually landed already as a receipt, so the document's item
    is a republish. Not used where the week is replaced, which says so itself.
    """
    def place(dest: Path) -> None:
        if existing_copy and Path(existing_copy).is_file():
            shutil.move(str(existing_copy), str(dest))
        else:
            shutil.copy2(file_path, dest)

    if kind not in config.ATTACHMENT_KINDS:
        raise ValueError(f"{kind!r} is not an Attachment kind")
    file_path = Path(file_path)
    folder = client_folder_name(client_id)
    reasons = list(review_reasons)
    now = _now()
    record = dict(
        attachment_id=document_id, firm_id=firm_id, client_id=client_id, kind=kind,
        platform=platform, week_ending=week_ending, source=source,
        message_id=message_id, email_subject=email_subject, email_from=email_from,
        email_received_at=email_received_at, filename=filename, file_hash=file_hash,
        file_path=str(file_path), filed_path=None, created_at=now, updated_at=now,
    )

    if kind == config.KIND_APP_STATEMENT:
        more, week_ending = _app_statement_reasons(folder, platform, week_ending, file_path)
        reasons.extend(more)
        record["week_ending"] = week_ending
        if not reasons and replace_same_week:
            kept = repo.find_statements_for_week(client_id, platform, week_ending)
            if kept:
                return _replace_statement(repo, kept, record, file_path, folder, place,
                                          replaces_receipt)
        if not reasons:
            dest = statement_destination(folder, determine_tax_year(week_ending),
                                         platform, week_ending, file_path.suffix)
            place(dest)
            repo.save_statement(
                statement_id=document_id, client_id=client_id, platform=platform,
                week_ending=week_ending, source=source, file_hash=file_hash,
                file_path=file_path, filed_path=dest)
            record.update(filed_path=str(dest), needs_review=0, review_reasons="[]")
            repo.save_attachment_event(document_id, ACT_RECORDED,
                                       dict(record, table="statements"))
            logger.info(f"App Statement filed: {document_id} {dest}")
            publish_document(repo, document_id, replaces_receipt=replaces_receipt,
                             republish_reason=republish_reason)
            return Recorded(document_id, "statements", kind, False)
    elif folder:
        dest = attachment_destination(folder, kind, filename, received_on(record))
        place(dest)
        record["filed_path"] = str(dest)
    else:
        reasons.append(NO_CLIENT)

    record.update(needs_review=1 if reasons else 0, review_reasons=json.dumps(reasons))
    repo.save_attachment(record)
    repo.save_attachment_event(document_id, ACT_RECORDED, dict(record, table="attachments"))
    logger.info(f"Attachment recorded: {document_id} {kind}"
                f"{' marked for review: ' + '; '.join(reasons) if reasons else ''}")
    publish_document(repo, document_id, replaces_receipt=replaces_receipt,
                     republish_reason=republish_reason)
    return Recorded(document_id, "attachments", kind, bool(reasons))


def _replace_statement(repo, kept_ids: list, record: dict, file_path: Path,
                       folder: str, place, replaces_receipt: bool) -> Recorded:
    """A newer file for a week already filed replaces the first. D21a.

    Paul's decision of 2026-11-30, `2026-11-29_NOTE_client_folder_structure.md`:
    "If I had sent the same one in error, having one replace the other would
    not be a problem. So we still only have one file."

    **What happens, in this order, and why the order.**

    1. The new file is copied into the client folder first, under a free name,
       so a failure here leaves the old copy where it was and nothing changed.
    2. The old client folder copy is deleted, as `remove_attachment_client_copy()`
       deletes one. **The archive keeps both**: the old archive copy is never
       touched, and the `replaced` event names it.
    3. The new copy takes the plain `{Platform}_{week}` name if it is now free,
       so the week reads as one file and not as a `-2` beside a gap.
    4. The kept row is pointed at the new file, with the `replaced` event, in
       one transaction. **It keeps its id**, which a bank line's `docId` names.
    5. The arriving id is pointed at the kept row, so an id IntelliBooks
       Desktop has already put on a bank line still finds the document.
    6. The kept row's item is published again, so the Documents tab shows the
       newer file under the same document.

    **Logged at INFO, and nothing is marked for review**: a replacement is the
    decided outcome and not a failure.
    """
    keep_id = kept_ids[0]
    if len(kept_ids) > 1:
        logger.warning(
            f"{len(kept_ids)} App Statements already exist for {record['client_id']} "
            f"{record['platform']} week ending {record['week_ending']}: {kept_ids}. "
            f"The oldest, {keep_id}, is the one replaced")
    old = repo.get_statement(keep_id)
    # The row and the detail it was read through, without that detail's own
    # `before`, so a week replaced many times does not nest every earlier one.
    before = dict(old, recorded={k: v for k, v in _recorded_detail(repo, keep_id).items()
                                 if k != "before"})
    platform, week_ending = record["platform"], record["week_ending"]

    def destination() -> Path:
        return statement_destination(folder, determine_tax_year(week_ending),
                                     platform, week_ending, file_path.suffix)

    dest = destination()
    place(dest)
    old_copy = old.get("filed_path")
    removed = None
    if old_copy and Path(old_copy).is_file() and Path(old_copy) != dest:
        os.remove(old_copy)
        removed = old_copy
    plain = dest.with_name(f"{platform_label(platform)}_{week_ending}{dest.suffix}")
    if plain != dest and not plain.exists():
        os.replace(dest, plain)
        dest = plain

    arriving_id = record["attachment_id"]
    detail = dict(record, attachment_id=keep_id, filed_path=str(dest), needs_review=0,
                  review_reasons="[]", table="statements", before=before,
                  replaced_by=arriving_id, client_copy_deleted=removed)
    repo.replace_statement_file(keep_id, source=record["source"],
                                file_hash=record["file_hash"], file_path=file_path,
                                filed_path=dest, event_detail=detail)
    point_document(repo, arriving_id, keep_id, POINTED_REPLACED, record)
    logger.info(
        f"App Statement replaced: {record['client_id']} {platform} week ending "
        f"{week_ending}. Document {keep_id} now holds {file_path.name}, filed at "
        f"{dest}; the earlier copy {removed or '(none in the client folder)'} was "
        f"removed and its archive copy {old['file_path']} is kept. Id {arriving_id} "
        f"now points at {keep_id}")
    publish_document(repo, keep_id, replaces_receipt=replaces_receipt,
                     republish_reason=REPUBLISH_FILE_REPLACED)
    return Recorded(keep_id, "statements", config.KIND_APP_STATEMENT, False,
                    replaced_by=arriving_id)


def point_document(repo, from_id: str, to_id: str, reason: str, detail: dict) -> None:
    """Record that `from_id` now means document `to_id`. D21a and D21c.

    An `attachment_events` row under `from_id`, which has no row of its own.
    Append-only like every event, so the newest one is what it means.
    """
    repo.save_attachment_event(from_id, ACT_POINTED, {
        "document_id": to_id, "reason": reason,
        "message_id": detail.get("message_id"), "source": detail.get("source"),
        "filename": detail.get("filename"), "file_hash": detail.get("file_hash"),
        "file_path": None if detail.get("file_path") is None else str(detail["file_path"]),
    })


def resolve_document(repo, document_id: str) -> Optional[dict]:
    """`find_document()`, or the document `document_id` was pointed at. D21c.

    **One step and no further**: a pointer names a document with a row, so a
    chain would mean a row that was later moved or deleted, and None is the
    honest answer then. **Used where an id IntelliBooks Desktop minted is
    looked up**: the attach route's idempotency and the `attached` note at
    Post. `find_document()` itself does not follow pointers, so a delete or a
    change of kind can only ever reach a document by its own id.
    """
    found = find_document(repo, document_id)
    if found is not None:
        return found
    pointers = repo.list_attachment_events(document_id, ACT_POINTED)
    if not pointers:
        return None
    try:
        target = json.loads(pointers[-1]["detail_json"]).get("document_id")
    except (ValueError, AttributeError):
        return None
    return find_document(repo, target) if target else None


# --- Reading a document back, whichever table it is in ------------------------


def _recorded_detail(repo, document_id: str) -> dict:
    """The newest `recorded` or `replaced` event's detail, or {}.

    ~~The `recorded` event's detail~~ `replaced` from D21a, because a replaced
    row's filename, message and arrival are the newer file's.
    """
    events = [e for e in repo.list_attachment_events(document_id)
              if e["act"] in (ACT_RECORDED, ACT_REPLACED)]
    if not events:
        return {}
    try:
        return json.loads(events[-1]["detail_json"])
    except ValueError:
        return {}


def _original_filename(file_path: str, document_id: str) -> str:
    """`{id}_{name}` in the archive is the name the document arrived with."""
    name = Path(file_path).name
    prefix = f"{document_id}_"
    return name[len(prefix):] if name.startswith(prefix) else name


def find_document(repo, document_id: str) -> Optional[dict]:
    """The document as one dict with the `attachments` columns plus `table`.

    A `statements` row has fewer columns, so the email details, the filename and
    the firm come off its `recorded` event where there is one. A phone app
    statement filed before step 10br has none, and those are derived.
    """
    row = repo.get_attachment(document_id)
    if row:
        return dict(row, table="attachments")
    row = repo.get_statement(document_id)
    if not row:
        return None
    detail = _recorded_detail(repo, document_id)
    client = config.CLIENTS_BY_ID.get(row["client_id"]) or {}
    filename = detail.get("filename") or _original_filename(row["file_path"], document_id)
    return {
        "table": "statements",
        "attachment_id": document_id,
        "firm_id": detail.get("firm_id") or client.get("firm_id") or config.UNATTRIBUTED_FIRM_ID,
        "client_id": row["client_id"],
        "kind": config.KIND_APP_STATEMENT,
        "platform": row["platform"],
        "week_ending": row["week_ending"],
        "source": row["source"],
        "message_id": detail.get("message_id") or f"{row['source']}:{filename}",
        "email_subject": detail.get("email_subject"),
        "email_from": detail.get("email_from"),
        "email_received_at": detail.get("email_received_at"),
        "filename": filename,
        "file_hash": row["file_hash"],
        "file_path": row["file_path"],
        "filed_path": row["filed_path"],
        "needs_review": 0,
        "review_reasons": "[]",
        "created_at": row["created_at"],
        "updated_at": row["created_at"],
    }


# --- Publishing ---------------------------------------------------------------


def _client_copy(record: dict) -> Optional[str]:
    """The copy's place inside the client's folder, backslashed.

    Relative rather than absolute, because `Clients\\` is the firm's own folder
    and need not sit under the practice root.

    ~~inside the client's `IntelliBooks\\` folder~~ **Relative to the client
    folder itself from 2026-11-29**, because `get_client_directory()` no longer
    returns the `IntelliBooks\\` level, D5. So the value now starts with the
    firm's own folder names, `Source Docs\\2026-27\\Platform statements\\Uber\\...`,
    where it started `App Statements\\...`. **This is a change to the item
    IntelliBooks Desktop reads**: anything there that joins `client_copy` onto
    `Clients\\{name}\\IntelliBooks\\` has to join it onto `Clients\\{name}\\`.
    """
    filed = record.get("filed_path")
    folder = client_folder_name(record.get("client_id"))
    if not filed or not folder:
        return None
    try:
        relative = Path(filed).relative_to(get_client_directory(folder))
    except ValueError:
        return None
    return "\\".join(relative.parts)


def item_for(record: dict, replaces_receipt: bool = False, removed: bool = False) -> dict:
    """The item's own keys, before `build_item()` adds the address and type."""
    try:
        reasons = json.loads(record.get("review_reasons") or "[]")
    except ValueError:
        reasons = [record.get("review_reasons")]
    return {
        "schema": ITEM_SCHEMA,
        "document_id": record["attachment_id"],
        "kind": record["kind"],
        "client_id": record["client_id"],
        "firm_id": record["firm_id"],
        "source": record["source"],
        "original_filename": record["filename"],
        "received_at": record.get("email_received_at") or record["created_at"],
        "platform": record.get("platform"),
        "week_ending": record.get("week_ending"),
        "needs_review": bool(record.get("needs_review")),
        "review_reasons": list(reasons),
        "client_copy": _client_copy(record),
        "email_from": record.get("email_from"),
        "email_subject": record.get("email_subject"),
        "replaces_receipt": bool(replaces_receipt),
        "published_at": _now(),
        "removed": bool(removed),
    }


def _publish(repo, record: dict, replaces_receipt: bool = False,
             republish_reason: Optional[str] = None, removed: bool = False) -> bool:
    """Write the item and record the attempt. **Never raises.**

    **Through `publish_receipt()`, the one function that writes an item**, held
    so by `tests/test_publish_trigger.py`: it records every attempt in
    `publish_events`, which is what lets `publish_missing()` find a failure. It
    already takes a folder and a destination, so it needs nothing new; the name
    says receipt and the function does not care. The folder is made here
    because that function does not make one.
    """
    document_id = record["attachment_id"]
    directory = exchange_dir()
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        logger.error(f"cannot make {directory} to publish {document_id}: {error}")
    return publish_receipt(repo, document_id, item_for(record, replaces_receipt, removed),
                           Path(record["file_path"]), directory=directory,
                           destination=config.ATTACHMENTS_DESTINATION,
                           republish_reason=republish_reason)


def publish_document(repo, document_id: str, replaces_receipt: bool = False,
                     republish_reason: Optional[str] = None) -> bool:
    """`republish_reason`, D26: passed by `_replace_statement()` only, so its
    republish logs that the file was replaced rather than the auto-retry
    WARNING. Every other republish of a document keeps that WARNING."""
    record = find_document(repo, document_id)
    if record is None:
        logger.error(f"no App Statement or Attachment {document_id} to publish")
        return False
    return _publish(repo, record, replaces_receipt, republish_reason=republish_reason)


def publish_missing(repo) -> int:
    """Publish every App Statement and Attachment with no landed item.

    The recovery sweep, on every poll. **It is also what makes the App
    Statements already in the `statements` table visible**, which reach no
    screen today: the original brief's section 4. Returns how many landed.
    """
    landed = 0
    for _table, document_id in repo.documents_not_published(config.ATTACHMENTS_DESTINATION):
        if publish_document(repo, document_id):
            landed += 1
    return landed


def publish_removed(repo, record: dict) -> bool:
    """The item for a document whose row has just been removed: `removed`
    true, so IntelliBooks Desktop takes its row off the Documents tab.
    2026-11-30, `PROMPT_claude_code_2026-11-30_deleted_document_item.md`.

    **Through `item_for()`, not beside it**, so a removal has the same shape
    as every other item and the contract stays in one function. `record` is the
    row as it was, read before it was removed, which is the only place its
    values still exist.

    **What it carries honestly and what it cannot.** `document_id` and
    `client_id`, which are what Desktop finds the row by and checks the client
    with, and every other value as the row last held it. `client_copy` is
    null, because that copy has been deleted or is no longer the document's:
    `filed_path` is cleared before the item is built. `archive_path` is still
    true, because the archive copy is never deleted. **It cannot carry a
    current state**: there is no row any more, so nothing it says can be read
    back afterwards except from the event that removed it.

    **Called wherever a document row is removed without the id living on**:
    Delete on the Documents tab, a `discarded` note for a document, D29, and
    the converted id in a change of kind into a week already filed, D28. Not a
    document made a receipt, which publishes `kind` `receipt` through
    `publish_receipt_moved()` below, **and from Paul's decision of 2026-11-30
    that item says `removed` true as well**, so `removed` is the one signal
    that a row leaves the tab and `kind` only ever names a kind.

    Never raises, as `_publish()` never does. If the archive copy were
    missing, `build_item()` refuses and a `failed` row says why; nothing
    retries it, because `publish_missing()` sweeps rows that exist.
    """
    return _publish(repo, dict(record, filed_path=None),
                    republish_reason=REPUBLISH_REMOVED, removed=True)


def publish_receipt_moved(repo, record: dict) -> bool:
    """The item for a document that has become a receipt: `kind` `receipt`, so
    Desktop drops it from the Documents tab. The receipt publishes itself."""
    return _publish(repo, dict(record, kind=config.KIND_RECEIPT, needs_review=0,
                               review_reasons="[]", filed_path=None),
                    republish_reason=REPUBLISH_KIND_CHANGED,
                    # Paul, 2026-11-30: one signal. The row leaves the tab,
                    # so `removed` says so; `kind` records what it became.
                    removed=True)


# --- The automatic retry ------------------------------------------------------


def reclassify_failed_receipt(repo, receipt: dict, classification) -> Recorded | None:
    """An older failed receipt that is not a receipt becomes an Attachment.

    Paul's answer of 2026-11-26, and his decision of 2026-11-27 on the status:
    the `receipts` row becomes `reclassified` and the document lives as an
    Attachment under the same id, so it is never extracted as a receipt again.
    **Where the same bytes are already an App Statement or Attachment for this
    client, no second row is written**: the receipt is still marked, so the
    retry stops asking.
    """
    receipt_id = receipt["receipt_id"]
    existing = repo.find_document_by_hash(receipt["file_hash"], receipt["client_id"])
    recorded = None
    if existing:
        logger.info(f"receipt {receipt_id} is not a receipt and its bytes are already "
                    f"recorded as {existing}; marking it {config.RECLASSIFIED_STATUS}")
    else:
        recorded = record_attachment(
            repo, document_id=receipt_id, kind=classification.kind,
            client_id=receipt["client_id"], firm_id=receipt["firm_id"],
            source=receipt["source"], message_id=receipt["message_id"],
            filename=receipt["filename"], file_hash=receipt["file_hash"],
            file_path=receipt["file_path"], email_subject=receipt.get("email_subject"),
            email_from=receipt.get("email_from"),
            email_received_at=receipt.get("email_received_at"),
            platform=classification.platform,
            review_reasons=classification.review_reasons, replaces_receipt=True,
            replace_same_week=True, republish_reason=REPUBLISH_KIND_CHANGED)
    repo.update_receipt_status(receipt_id, config.RECLASSIFIED_STATUS)
    return recorded


# --- The change_kind note -----------------------------------------------------


class ChangeKindError(Exception):
    """The note does not match the contract, or cannot be applied."""


@dataclass
class ChangeKindOutcome:
    """Shaped like `ResolutionOutcome` where app.py reads it."""

    outcome: str
    receipt_id: str
    message: str
    error_detail: Optional[str] = None


def is_change_kind_note(note) -> bool:
    return isinstance(note, dict) and note.get("action") == config.CHANGE_KIND_ACTION


@dataclass
class ChangeKindNote:
    document_id: str
    kind: str
    platform: Optional[str]
    week_ending: Optional[str]
    resolved_at: str
    when: datetime


def parse_change_kind_note(note: dict) -> ChangeKindNote:
    """The contract, field by field. Raises `ChangeKindError`."""
    if note.get("schema") != 1:
        raise ChangeKindError(f"unsupported note schema {note.get('schema')!r}; "
                              "this pipeline understands 1")
    resolved_at, when = note_fields.note_time(note, "resolved_at", error=ChangeKindError)
    document_id = note_fields.required_text(note, "document_id", error=ChangeKindError)
    kind = note_fields.required_text(note, "kind", error=ChangeKindError)
    if kind not in config.DOCUMENT_KINDS:
        raise ChangeKindError(f"'kind' must be one of {config.DOCUMENT_KINDS}, got {kind!r}")
    platform = note_fields.optional_text(note, "platform", error=ChangeKindError)
    week_ending = note_fields.optional_text(note, "week_ending", error=ChangeKindError)
    if kind == config.KIND_APP_STATEMENT:
        if platform not in config.APP_STATEMENT_PLATFORMS:
            raise ChangeKindError(f"an App Statement needs 'platform', one of "
                                  f"{config.APP_STATEMENT_PLATFORMS}, got {platform!r}")
        if not week_ending or not _ISO_DATE_RE.match(week_ending):
            raise ChangeKindError(f"an App Statement needs 'week_ending' as "
                                  f"YYYY-MM-DD, got {week_ending!r}")
        try:
            date.fromisoformat(week_ending)
        except ValueError:
            raise ChangeKindError(f"'week_ending' {week_ending!r} is not a date") from None
    else:
        platform = week_ending = None
    return ChangeKindNote(document_id, kind, platform, week_ending, resolved_at, when)


def _applied_times(repo, document_id) -> list:
    return [e["requested_at"] for e in repo.list_attachment_events(document_id, ACT_KIND_CHANGED)
            if e.get("requested_at")]


def _move_copy(old: Optional[str], new_destination, archive: Path) -> Optional[Path]:
    """Move the client folder copy to `new_destination()`, or copy from the
    archive where there was none. `new_destination` is a callable, so the
    folder is made only when it is used."""
    dest = new_destination()
    if old and Path(old).is_file():
        shutil.move(str(old), str(dest))
    else:
        shutil.copy2(archive, dest)
    return dest


def apply_change_kind_note(repo, note: dict, *, to_receipt=None) -> ChangeKindOutcome:
    """Apply one `change_kind` note. **Never raises.**

    `to_receipt` is the callable that turns a document into a receipt and
    extracts it, supplied by `app.py`, which holds the extractor and the engine.
    """
    hint = str(note.get("document_id") or "") if isinstance(note, dict) else ""
    try:
        parsed = parse_change_kind_note(note)
        return _apply(repo, parsed, to_receipt)
    except ChangeKindError as exc:
        logger.error(f"change_kind note for {hint or 'an unnamed document'} not applied: {exc}")
        return ChangeKindOutcome("error", hint, f"This change_kind note was not applied: {exc}",
                                 str(exc))
    except Exception as exc:
        logger.error(f"change_kind note for {hint} failed: {exc}", exc_info=True)
        return ChangeKindOutcome("error", hint, f"The change of kind failed: {exc}", str(exc))


def _apply(repo, parsed: ChangeKindNote, to_receipt) -> ChangeKindOutcome:
    document_id = parsed.document_id
    # **Asked first, before the id is looked up**, D28, 2026-11-30. A change of
    # kind that replaced a week already filed leaves the converted id with no
    # row of its own, so a note delivered again would find nothing and fail.
    # Its `kind_changed` event is still there under the id, with this note's
    # `resolved_at`. Asked here it answers every path the same way.
    if parsed.resolved_at in _applied_times(repo, document_id):
        return ChangeKindOutcome(config.CHANGE_KIND_ACTION, document_id,
                                 "Already applied. Nothing was changed.")
    record = find_document(repo, document_id)
    if record is None:
        receipt = repo.get_receipt(document_id)
        if receipt and parsed.kind == config.KIND_RECEIPT:
            return ChangeKindOutcome(config.CHANGE_KIND_ACTION, document_id,
                                     "Already a receipt. Nothing was changed.")
        if receipt:
            return _receipt_to_attachment(repo, receipt, parsed)
        raise ChangeKindError("no receipt, App Statement or Attachment has this document_id")

    # Already-applied is answered at the top of this function.
    applied = _applied_times(repo, document_id)
    stale = note_fields.stale_reason(parsed.resolved_at, parsed.when, applied)
    if stale:
        raise ChangeKindError(stale)

    before = dict(record)
    archive = Path(record["file_path"])
    folder = client_folder_name(record["client_id"])

    if parsed.kind == config.KIND_RECEIPT:
        if to_receipt is None:
            raise ChangeKindError("this pipeline cannot extract a receipt here")
        return to_receipt(record, parsed)

    detail = {"before": before, "kind": parsed.kind, "platform": parsed.platform,
              "week_ending": parsed.week_ending}

    if parsed.kind == config.KIND_APP_STATEMENT:
        if not folder:
            # Still no client to file under, so it stays in `attachments`.
            repo.update_attachment(document_id, kind=parsed.kind, platform=parsed.platform,
                                   week_ending=parsed.week_ending, needs_review=1,
                                   review_reasons=json.dumps([NO_CLIENT]))
            repo.save_attachment_event(document_id, ACT_KIND_CHANGED, detail, parsed.resolved_at)
        else:
            kept = [k for k in repo.find_statements_for_week(
                        record["client_id"], parsed.platform, parsed.week_ending)
                    if k != document_id]
            if kept:
                return _change_into_a_week_already_filed(
                    repo, record, parsed, kept, folder, archive, detail)
            old = record.get("filed_path")
            if _already_at_the_plain_name(old, folder, parsed.platform,
                                          parsed.week_ending, archive.suffix):
                # Already where it belongs, under the plain name. Moved, it
                # would go to `unique_path()`'s `-2` beside where it was, which
                # is what a change of kind keeping a statement in its own week
                # did until 2026-11-30.
                dest = Path(old)
            else:
                dest = _move_copy(
                    old,
                    lambda: statement_destination(
                        folder, determine_tax_year(parsed.week_ending), parsed.platform,
                        parsed.week_ending, archive.suffix),
                    archive)
            if record["table"] == "statements":
                repo.update_statement_period(document_id, parsed.platform,
                                             parsed.week_ending, dest)
                repo.save_attachment_event(document_id, ACT_KIND_CHANGED,
                                           dict(detail, filed_path=str(dest)),
                                           parsed.resolved_at)
            else:
                repo.move_attachment_to_statement(document_id, {
                    "client_id": record["client_id"], "platform": parsed.platform,
                    "week_ending": parsed.week_ending, "source": record["source"],
                    "file_hash": record["file_hash"], "file_path": record["file_path"],
                    "filed_path": dest, "created_at": record["created_at"],
                }, dict(detail, filed_path=str(dest)), parsed.resolved_at)
    else:
        dest = None
        if folder:
            dest = _move_copy(record.get("filed_path"),
                              lambda: attachment_destination(folder, parsed.kind,
                                                             record["filename"],
                                                             received_on(record)),
                              archive)
        reasons = [] if folder else [NO_CLIENT]
        if record["table"] == "statements":
            now = _now()
            row = {c: record.get(c) for c in repo.ATTACHMENT_COLUMNS}
            row.update(kind=parsed.kind, platform=None, week_ending=None,
                       filed_path=None if dest is None else str(dest),
                       needs_review=1 if reasons else 0,
                       review_reasons=json.dumps(reasons), updated_at=now)
            repo.move_statement_to_attachment(document_id, row,
                                              dict(detail, filed_path=row["filed_path"]),
                                              parsed.resolved_at)
        else:
            repo.update_attachment(document_id, kind=parsed.kind, platform=None,
                                   week_ending=None, filed_path=dest,
                                   needs_review=1 if reasons else 0,
                                   review_reasons=json.dumps(reasons))
            repo.save_attachment_event(document_id, ACT_KIND_CHANGED,
                                       dict(detail, filed_path=None if dest is None else str(dest)),
                                       parsed.resolved_at)

    publish_document(repo, document_id, republish_reason=REPUBLISH_KIND_CHANGED)
    return ChangeKindOutcome(config.CHANGE_KIND_ACTION, document_id,
                             f"Changed to {parsed.kind}.")


def _already_at_the_plain_name(old: Optional[str], folder: str, platform: str,
                               week_ending: str, suffix: str) -> bool:
    """Whether the client folder copy `old` is already the week's file under
    the plain `{Platform}_{week}` name. Asked through `statement_destination()`,
    the one route into that folder, for its folder; the name it returns is
    not used, because with `old` there it is the `-2` beside it."""
    if not old or not Path(old).is_file():
        return False
    dest = statement_destination(folder, determine_tax_year(week_ending), platform,
                                 week_ending, suffix)
    return Path(old) == dest.with_name(f"{platform_label(platform)}_{week_ending}{dest.suffix}")


def _change_into_a_week_already_filed(repo, record: dict, parsed: ChangeKindNote,
                                      kept: list, folder: str, archive: Path,
                                      detail: dict) -> ChangeKindOutcome:
    """A change of kind into an App Statement for a week that already has a
    `statements` row. D28, Paul, 2026-11-30: D21a unchanged.

    **The row already filed survives**, Paul's answer: it holds the
    `statements` row and the client folder copy, and its id is the one bank
    lines already use. `_replace_statement()` does what D21a does: the
    converted file replaces the filed one, the earlier client folder copy
    goes, the new copy takes the plain name, the archive keeps both, and the
    converted id is pointed at the kept row.

    **The converted document's own client folder copy is what becomes the
    week's file**, moved rather than copied again, so nothing is left in the
    folder it was in. Then its own row goes, with a `kind_changed` event
    carrying this note's `resolved_at`, which is what `_apply()` reads to
    answer the same note delivered again.

    **No item is published under the converted id**, because it has no row
    to publish. The kept row's item is published by `_replace_statement()`.
    """
    document_id = record["attachment_id"]
    old_copy = record.get("filed_path")

    def place(dest: Path) -> None:
        if old_copy and Path(old_copy).is_file():
            shutil.move(str(old_copy), str(dest))
        else:
            shutil.copy2(archive, dest)

    arriving = dict(record, kind=config.KIND_APP_STATEMENT, platform=parsed.platform,
                    week_ending=parsed.week_ending)
    arriving.pop("table", None)
    recorded = _replace_statement(repo, kept, arriving, archive, folder, place, False)
    repo.remove_document_row(record["table"], document_id,
                             dict(detail, replaced_into=recorded.document_id,
                                  filed_path=None),
                             parsed.resolved_at, act=ACT_KIND_CHANGED)
    # Desktop holds a row under the converted id, and the kept row's item does
    # not name it, so without this it would stay on the Documents tab for ever.
    publish_removed(repo, record)
    return ChangeKindOutcome(
        config.CHANGE_KIND_ACTION, document_id,
        f"Changed to {parsed.kind}. The week was already filed as document "
        f"{recorded.document_id}, so this file replaced that one and this id "
        f"now points at it.")


#: Receipt statuses a change_kind from the Receipts tab refuses. `discarded`
#: has been deleted, and `pending` is still being read. Every other status is
#: let through, `ok` and `bank_attachment` included: Paul's decision of
#: 2026-11-27 says a receipt can be turned into an Attachment and names none.
RECEIPT_STATUSES_NOT_CONVERTED = ("discarded", "pending")


def _receipt_to_attachment(repo, receipt: dict, parsed: ChangeKindNote) -> ChangeKindOutcome:
    """A receipt becomes an Attachment. Paul's decision of 2026-11-27.

    Its `receipts` row takes the status `reclassified`, the document becomes an
    Attachment under the same id, **its client folder copy moves** from
    `Receipts\\` to the right Attachments folder, and an item is published into
    `Intellibills\\Incoming\\Attachments\\` carrying `replaces_receipt` true.
    The archive copy is not touched. The receipt's extraction rows stay, as
    every extraction row does.

    **`receipts.filed_path` is cleared**, for `clear_receipt_filed_path()`'s
    reason: the file it names has moved, and a stored value that outlives what
    it described has caught this project before.
    """
    document_id = receipt["receipt_id"]
    if receipt["status"] in RECEIPT_STATUSES_NOT_CONVERTED:
        raise ChangeKindError(f"this receipt is {receipt['status']}, so it is not "
                              f"turned into an Attachment")
    existing_copy = receipt.get("filed_path")
    recorded = record_attachment(
        repo, document_id=document_id, kind=parsed.kind,
        client_id=receipt["client_id"], firm_id=receipt["firm_id"],
        source=receipt["source"], message_id=receipt["message_id"],
        filename=receipt["filename"], file_hash=receipt["file_hash"],
        file_path=receipt["file_path"], email_subject=receipt.get("email_subject"),
        email_from=receipt.get("email_from"),
        email_received_at=receipt.get("email_received_at"),
        platform=parsed.platform, week_ending=parsed.week_ending,
        replaces_receipt=True, existing_copy=existing_copy, replace_same_week=True,
        republish_reason=REPUBLISH_KIND_CHANGED)
    repo.update_receipt_status(document_id, config.RECLASSIFIED_STATUS)
    if existing_copy:
        repo.clear_receipt_filed_path(document_id)
    repo.save_attachment_event(document_id, ACT_KIND_CHANGED, {
        "before": {"table": "receipts", "status": receipt["status"],
                   "filed_path": existing_copy},
        "kind": parsed.kind, "platform": parsed.platform,
        "week_ending": parsed.week_ending, "table": recorded.table,
        # D28. The document this receipt became: its own id, or the week
        # already filed whose file it replaced.
        "document_id": recorded.document_id,
    }, parsed.resolved_at)
    return ChangeKindOutcome(config.CHANGE_KIND_ACTION, document_id,
                             f"Changed from a receipt to {parsed.kind}.")


# --- The attachment_deleted note ------------------------------------------------

ACT_DELETED = "deleted"


def is_delete_note(note) -> bool:
    return isinstance(note, dict) and note.get("action") == config.ATTACHMENT_DELETED_ACTION


def apply_delete_note(repo, note: dict) -> ChangeKindOutcome:
    """Delete on the Documents tab. Paul's decision of 2026-11-27. **Never raises.**

    **The database row goes, and so does the client folder copy. The archive
    copy stays**, never moved or deleted, which is 20.1's rule. The `deleted`
    event holds the row as it was and the path of the copy removed, so the
    delete loses nothing but the row.

    **A resend of the same bytes is then let in**, because the hash check reads
    the two tables and the row has gone: a deleted receipt stopped blocking a
    resend on Paul's decision of 2026-09-10, and this follows it.

    Applied once: a note delivered again with the same `resolved_at` is
    reported applied and changes nothing.
    """
    hint = str(note.get("document_id") or "") if isinstance(note, dict) else ""
    try:
        if note.get("schema") != 1:
            raise ChangeKindError(f"unsupported note schema {note.get('schema')!r}; "
                                  "this pipeline understands 1")
        resolved_at, _when = note_fields.note_time(note, "resolved_at", error=ChangeKindError)
        document_id = note_fields.required_text(note, "document_id", error=ChangeKindError)
        if any(e.get("requested_at") == resolved_at
               for e in repo.list_attachment_events(document_id, ACT_DELETED)):
            return ChangeKindOutcome(config.ATTACHMENT_DELETED_ACTION, document_id,
                                     "Already deleted. Nothing was changed.")
        record = find_document(repo, document_id)
        if record is None:
            raise ChangeKindError("no App Statement or Attachment has this document_id")
        removed = remove_attachment_client_copy(record)
        repo.remove_document_row(record["table"], document_id,
                                 {"before": record, "client_copy_deleted": removed},
                                 resolved_at, act=ACT_DELETED)
        publish_removed(repo, record)
        logger.info(f"Attachment {document_id} deleted; archive copy kept at "
                    f"{record['file_path']}")
        return ChangeKindOutcome(config.ATTACHMENT_DELETED_ACTION, document_id,
                                 "Deleted. The archive copy is kept.")
    except ChangeKindError as exc:
        logger.error(f"attachment_deleted note for {hint or 'an unnamed document'} "
                     f"not applied: {exc}")
        return ChangeKindOutcome("error", hint, f"This delete note was not applied: {exc}",
                                 str(exc))
    except Exception as exc:
        logger.error(f"attachment_deleted note for {hint} failed: {exc}", exc_info=True)
        return ChangeKindOutcome("error", hint, f"The delete failed: {exc}", str(exc))


def remove_attachment_client_copy(record: dict) -> Optional[str]:
    """Delete the Attachment's client folder copy when it becomes a receipt.

    The receipt's own copy is written by `worker/client_copy.py` on the firm's
    trigger, so the old one would sit in the wrong folder for good. **The
    archive copy is untouched**, and the path deleted is returned so the event
    records it.
    """
    filed = record.get("filed_path")
    if filed and Path(filed).is_file():
        os.remove(filed)
        return filed
    return None
