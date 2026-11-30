r"""A document attached from the Bank Transactions tab. Sub-step 10f.38.

**Paul's requirement of 2026-09-10 and his decisions of 2026-09-11, amendments
320 and 321.** He is looking at a bank line and has the document in his hand.
Today the only route in is the Receipts tab and the pipeline, so he has to send
it, wait, and come back. IntelliBooks now attaches it there and then, and hands
the document to Intellibills to archive and to file.

**Four conditions, all his.**

- **Not extracted and not validated.** The transaction already carries the
  date, the amount and the description, and a document that is not a receipt
  would otherwise fail into Review.
- **Never published back.**
- **Never in the receipts list**, which follows from the one above: that list
  is fed by IntelliBooks draining `IntelliBooks\Incoming\`, per 18.3.
- **The client folder copy happens at Post**, on the same trigger as 10f.37 and
  through the `attached` note that already exists.

## The handoff

`config.ATTACHED_DIR`, which is `Intellibills\Attached\`. Desktop writes two
files into it: the document, and a JSON message naming it. **Only the message
is scanned**, and it names the document, so there is no sidecar naming
convention to get the wrong way round. That matters because there are two in
this system and one was written for the other once: an inbox sidecar replaces
the extension and a filed receipt's appends to it, which is the defect Paul
found at sub-step 10d.12.

Both files move into `processed\` on success and the message moves into
`failed\` with an `.error.txt` beside it otherwise. **Nothing is ever deleted**,
which is `Resolutions\`'s rule and is what makes a handover auditable.

**The document has to move too, and not only for tidiness.** Left where it is,
the next poll would archive it again under a second receipt id, because the
message that connected the two has gone.

## What the message carries, and why each field is in it

`receipt_id`, `client_id`, `transaction_id`, `transaction_date`,
`transaction_description`, `transaction_amount`, `filename`, `attached_at`, plus
`schema` and `action`. ~~Nothing else is read.~~ **From 2026-11-30, D10 of
`2026-11-29_NOTE_client_folder_structure.md`, also `kind`, `platform` and
`week_ending`, all optional.** A message that carries a kind is an App
Statement, Bank Statement or Other Attachment, and is handed to
`record_attachment()` in `worker\\attachments.py` rather than written as a
`bank_attachment` receipt; see `_record_kinded_document()`. A message with no
kind takes the route below exactly as before. Nothing else is read.

**`receipt_id` is minted by Desktop, and that is what makes the handoff need no
reply channel.** Desktop has to send the 10f.37 `attached` note when the
transaction is posted, and that note is keyed on `receipt_id`. 18.3's handoff is
one way and the brief forbids anything reaching `IntelliBooks\Incoming\`, so the
pipeline has no way to tell Desktop an id it invented. Desktop invents it
instead, and it is held to being a uuid rather than to anything a keystroke
could produce. **It is also what makes a re-delivered message idempotent**: the
same attach names the same row.

**A Desktop-composed id is not a Desktop-composed path.** 12.2 already has
Desktop sending a `receipt_id` in every note, and 10f.37's rule is about names
and paths, because a collision's `-2` cannot be told from its original. An id
collides or it does not, and a collision here is simply a row that already
exists.

**The three transaction values are carried and the filename of the copy is
not.** 10f.37's rule again, and section 4 of the brief: the pipeline composes
the client folder name from the transaction date, the description normalised the
way a supplier name is, and the amount, so the folder reads the same way
whichever route a document took.

**They are recorded on arrival and used at Post**, because those are two
moments and the row has no column for any of them. The audit row's
`corrections_json` is where this project already puts what section 5.1 has no
column for: the note's own `resolved_at`, the path a discard cleared, the
document a discard deleted. See `transaction_values()` below.

## The marker

`config.BANK_ATTACHMENT_STATUS` on the row, and the reasoning is written where
the constant is. In short: a plain `ok` row would be offered by
`get_unpublished_ok_receipts()` on the next poll, published, drained by Desktop
and would appear in the receipts list, which Paul's third condition forbids.
"""

import json
import logging
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import config
from worker.attachments import (
    ACT_POINTED,
    POINTED_SAME_BYTES,
    point_document,
    record_attachment,
    resolve_document,
)
from worker.storage.store import compute_hash, is_supported, save_inbox_file
from worker.validation.rules import unreadable_year, unreadable_year_reason

logger = logging.getLogger(__name__)

#: Bump only when both halves of the handoff change. The same rule
#: `NOTE_SCHEMA` carries for section 12.2's notes.
ATTACHED_SCHEMA = 1

#: What the message says it is. **A different word from the resolution note's
#: `attached`**, and deliberately: that one says a receipt is now attached to a
#: transaction, this one says a document is being handed over to be recorded.
#: One word apart would be the `postTxn()` and `postReceiptToCashbook()` trap,
#: and a note dropped into the wrong folder has to fail loudly rather than be
#: half-read, which `parse_attached_message()` below is what makes happen.
ATTACH_ACTION = "attach_document"

#: The action recorded on the arrival audit row, and the outcome beside it.
#: Its own word rather than a reuse of the resolution vocabulary: nothing was
#: resolved, a document was recorded.
ARRIVAL_ACTION = "attach_document"
ARRIVAL_OUTCOME = "attached_document"

#: Who and what. `actor` is the operator and `source` the tool, per 12.3 step 4,
#: and both are `desktop` because Desktop has no user accounts. A person did
#: press Attach, which is why this is not `pipeline` the way
#: `worker\categorisation\fallback.py`'s row is.
ATTACHED_ACTOR = "desktop"
ATTACHED_SOURCE = "desktop"

#: The keys the arrival row's `corrections_json` carries, so the reader at Post
#: and the writer at arrival cannot disagree about a spelling.
ARRIVAL_TRANSACTION_ID_KEY = "transaction_id"
ARRIVAL_DATE_KEY = "transaction_date"
ARRIVAL_DESCRIPTION_KEY = "transaction_description"
ARRIVAL_AMOUNT_KEY = "amount"

#: `receipts.source`. 10d.40 gives the column four values and no others, and
#: IntelliBooks Desktop is what `desktop` already means: this is a fifth route
#: into the product and not a fifth word for the column.
ATTACHED_ROW_SOURCE = "desktop"

#: `receipts.message_id` is NOT NULL and already holds "a synthesised id for an
#: inbox file". This is where the transaction the document belongs to lives on
#: the row. **Two documents attached to one transaction share it**, which is
#: correct and harmless: nothing keys on `message_id` for a row off the email
#: path, no `processed_attachments` row is written and no `email_alerts` row
#: either.
MESSAGE_ID_PREFIX = "bank-attachment"

# YYYY-MM-DD, zero-padded. The same expression the resolution service applies to
# a note's `invoice_date`, and for a sharper reason here: this date names the
# tax year folder as well as the file, so `2026-4-1`, which `strptime` accepts,
# would file a document into a folder nobody would look in.
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class AttachedMessageError(Exception):
    """The message does not match the handoff contract.

    Raised rather than returned, and the caller puts the message in `failed\\`
    with the reason beside it. Strict for `parse_resolution_note()`'s reason:
    the other half of this contract is built by a session that cannot see this
    one, so a message that does not match is worth surfacing rather than half
    applying.
    """


@dataclass
class AttachedMessage:
    """One handed-over document, validated."""

    receipt_id: str
    client_id: str
    transaction_id: str
    transaction_date: str
    transaction_description: str
    amount: float
    filename: str
    attached_at: str
    attached_by: Optional[str] = None
    # D10 of `2026-11-29_NOTE_client_folder_structure.md`, 2026-11-30. All
    # three None on a message with no kind, which is every message the route
    # carried before D10 and keeps today's receipt-shaped route exactly.
    kind: Optional[str] = None
    platform: Optional[str] = None
    week_ending: Optional[str] = None


def _text(raw: Dict[str, Any], key: str) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise AttachedMessageError(
            f"{key!r} is required and must be a non-empty string")
    return value.strip()


def parse_attached_message(raw: Any) -> AttachedMessage:
    """Validate and normalise one handoff message. Never returns junk.

    The one deliberate leniency is the same as 12.2's: extra keys are ignored,
    so the contract can gain a field without every message failing.
    """
    if not isinstance(raw, dict):
        raise AttachedMessageError(
            f"a handoff message must be a JSON object, got {type(raw).__name__}")

    schema = raw.get("schema")
    if schema != ATTACHED_SCHEMA:
        raise AttachedMessageError(
            f"unsupported message schema {schema!r}; this pipeline understands "
            f"{ATTACHED_SCHEMA}")

    action = raw.get("action")
    if action != ATTACH_ACTION:
        raise AttachedMessageError(
            f"'action' must be {ATTACH_ACTION!r}, got {action!r}. A resolution "
            f"note belongs in {config.RESOLUTIONS_DIR.name}\\, not here")

    receipt_id = _text(raw, "receipt_id")
    try:
        # `uuid.UUID` accepts a braced or unhyphenated spelling, so the round
        # trip is what holds the id to the form every other receipt_id in the
        # database has. A row whose key is spelled differently from its
        # siblings is one that a hand-written query misses.
        if str(uuid.UUID(receipt_id)) != receipt_id.lower():
            raise ValueError("not the canonical spelling")
    except (ValueError, AttributeError, TypeError) as error:
        raise AttachedMessageError(
            f"'receipt_id' must be a uuid, got {receipt_id!r}: {error}") from None

    filename = _text(raw, "filename")
    if Path(filename).name != filename or filename in (".", ".."):
        raise AttachedMessageError(
            f"'filename' must name one file beside the message and cannot be a "
            f"path, got {filename!r}")
    if not is_supported(filename):
        raise AttachedMessageError(
            f"'filename' {filename!r} is not a document type this pipeline "
            "handles")

    transaction_date = _text(raw, "transaction_date")
    if not _ISO_DATE_RE.match(transaction_date):
        raise AttachedMessageError(
            f"'transaction_date' must be YYYY-MM-DD, got {transaction_date!r}")
    try:
        datetime.fromisoformat(transaction_date)
    except ValueError as error:
        raise AttachedMessageError(
            f"'transaction_date' {transaction_date!r} is not a date: {error}") from None
    # The implausible year guard, flag 8.2, Paul's decision of 2026-09-14.
    # `0026-08-30` is a real calendar date and passed everything above it, which
    # is exactly how a receipt came to be filed under a tax year of `26-27`.
    #
    # **A fourth door on a different field, and the same rule**, because the
    # point of one rule is that nobody has to ask which fields it covers. The
    # bound lives in `worker\\validation\\rules.py` and this door asks rather
    # than restates it, as the three receipt doors do.
    #
    # **What is at stake here is a record rather than a tax year.**
    # `transaction_date` reaches a `resolution_events` audit row through
    # `record_attached_document()`, as `corrections_json`. It composes no filed
    # path and it does not reach `determine_tax_year()`. That makes it worth
    # four lines rather than worth skipping.
    #
    # The two checks are mutually exclusive: `unreadable_year()` answers None
    # for anything that did not parse above, so one fault never gets two
    # messages.
    implausible = unreadable_year(transaction_date)
    if implausible is not None:
        raise AttachedMessageError(
            f"'transaction_date' {unreadable_year_reason(implausible)}: "
            f"{transaction_date!r}")

    amount = raw.get("transaction_amount")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise AttachedMessageError(
            f"'transaction_amount' must be a number, got {amount!r}")
    # Absolute, because a bank payment is negative in the books and a receipt's
    # gross is not, and the filename convention this composes is the receipt
    # one. The same `Math.abs()` Desktop applies to a note's amounts per 12.2.
    # Two decimal places, per Paul's ruling of 2026-07-28: an amount is a money
    # value and must read as one.
    amount = round(abs(float(amount)), 2)

    kind, platform, week_ending = _document_kind(raw)

    return AttachedMessage(
        receipt_id=receipt_id,
        client_id=_text(raw, "client_id"),
        transaction_id=_text(raw, "transaction_id"),
        transaction_date=transaction_date,
        transaction_description=_text(raw, "transaction_description"),
        amount=amount,
        filename=filename,
        attached_at=_text(raw, "attached_at"),
        attached_by=raw.get("attached_by"),
        kind=kind,
        platform=platform,
        week_ending=week_ending,
    )


def _document_kind(raw: Dict[str, Any]):
    """`kind`, `platform` and `week_ending`, validated together. D10.

    **All three optional, so every message in flight today still parses.** A
    message with none of them is today's route and returns three Nones.

    **What is refused, and why each.**

    - A `kind` that is not one of `config.ATTACHMENT_KINDS`. **`receipt` is
      refused too**, although `config.DOCUMENT_KINDS` holds it: the receipt
      route is the message with no kind, so `receipt` would be a second way of
      saying the same thing, and `record_attachment()` raises on it.
    - An App Statement with no platform or no week ending. Both name the
      folder, so the message does not match the contract without them.
    - A platform outside `config.APP_STATEMENT_PLATFORMS`, exactly as spelled
      there. Lowercase, because `statements.platform` stores lowercase and
      `platform_label()` makes `Uber` only where a path is composed, D13.
    - A week ending that is not zero-padded `YYYY-MM-DD`, not a real date, or
      outside the implausible year bound: `transaction_date`'s three checks
      above, and for a sharper reason here, because this date DOES name a tax
      year folder through `determine_tax_year()`.
    - **A platform or a week ending on anything but an App Statement**,
      including on a message with no kind. A platform with no kind is a Desktop
      half that meant a statement and did not say so; taken as it came, it
      would file as a receipt, which is the fault D10 removes.
      `parse_change_kind_note()` drops the two for the other kinds instead;
      this function refuses, because it is the stricter of the two by its
      own docstring and a mismatched message is worth surfacing.
    """
    kind = raw.get("kind")
    platform = raw.get("platform")
    week_ending = raw.get("week_ending")

    if kind is None:
        if platform is not None or week_ending is not None:
            raise AttachedMessageError(
                "'platform' and 'week_ending' belong to an App Statement, and "
                "this message carries no 'kind'")
        return None, None, None

    if kind not in config.ATTACHMENT_KINDS:
        raise AttachedMessageError(
            f"'kind' must be one of {config.ATTACHMENT_KINDS} or absent, got "
            f"{kind!r}. A message with no kind is the receipt route")

    if kind != config.KIND_APP_STATEMENT:
        if platform is not None or week_ending is not None:
            raise AttachedMessageError(
                f"'platform' and 'week_ending' belong to an App Statement, and "
                f"this message's kind is {kind!r}")
        return kind, None, None

    if platform not in config.APP_STATEMENT_PLATFORMS:
        raise AttachedMessageError(
            f"an App Statement needs 'platform', one of "
            f"{config.APP_STATEMENT_PLATFORMS}, got {platform!r}")
    if not isinstance(week_ending, str) or not _ISO_DATE_RE.match(week_ending):
        raise AttachedMessageError(
            f"an App Statement needs 'week_ending' as YYYY-MM-DD, got "
            f"{week_ending!r}")
    try:
        datetime.fromisoformat(week_ending)
    except ValueError as error:
        raise AttachedMessageError(
            f"'week_ending' {week_ending!r} is not a date: {error}") from None
    implausible = unreadable_year(week_ending)
    if implausible is not None:
        raise AttachedMessageError(
            f"'week_ending' {unreadable_year_reason(implausible)}: {week_ending!r}")
    return kind, platform, week_ending


@dataclass
class AttachedOutcome:
    """What `record_attached_document()` did.

    `recorded` is what decides `processed\\` from `failed\\`, so the caller has
    one thing to read. `already_recorded` is a success: the row is there and
    this delivery changed nothing.
    """

    recorded: bool
    receipt_id: str
    reason: Optional[str] = None
    stored_path: Optional[Path] = None
    already_recorded: bool = False


def record_attached_document(repo, message: AttachedMessage,
                             document: Path) -> AttachedOutcome:
    """Archive one handed-over document and write its row. **Marked.**

    Three things happen and no others: the document goes into the archive of
    record, a `receipts` row is written carrying the marker, and an audit row
    records the transaction it was attached to.

    **No extraction row, no categorisation row, no `publish_events` row, and
    nothing reaches `IntelliBooks\\Incoming\\`.** Paul's first two conditions,
    and they are satisfied by this function not doing those things rather than
    by a guard. `tests/test_attached_document.py` asserts each absence.

    **No client folder copy here.** That is due at Post, through the `attached`
    note, on the firm's trigger. Writing it here would be the arrival write
    amendment 73 cancelled, arriving through a different door.

    **The client must be in the registry.** A bank line lives in a client's
    books, so Desktop knows the client, and an id the registry does not hold is
    a registry disagreement rather than a receipt with no client. **Not
    `UNKNOWN_CLIENT_ID`**, which is what an unattributable arrival gets: this
    document cannot be filed for a client nobody can name, so recording it and
    leaving it unfilable would be a row nothing would ever finish.
    """
    existing = repo.get_receipt(message.receipt_id)
    if existing:
        logger.info(
            "the document for transaction %s is already recorded as receipt "
            "%s, so nothing is archived and no second row is written",
            message.transaction_id, message.receipt_id)
        return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                               already_recorded=True,
                               stored_path=Path(existing["file_path"]))

    if not message.kind:
        # D25. The same idempotency for an id pointed at a record already held:
        # a message delivered again writes no second pointer and no row.
        target = pointer_target(repo, message.receipt_id)
        if target:
            logger.info(
                "the document for transaction %s is already recorded: id %s "
                "points at receipt %s, so nothing is archived and no second "
                "row is written",
                message.transaction_id, message.receipt_id, target)
            held = repo.get_receipt(target)
            return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                                   already_recorded=True,
                                   stored_path=Path(held["file_path"]) if held else None)

    if message.kind:
        # D10. The same idempotency for a document that filed as an App
        # Statement or an Attachment: the id Desktop minted is the row's id,
        # or from D21a and D21c the id was pointed at the document it became.
        recorded = resolve_document(repo, message.receipt_id)
        if recorded:
            logger.info(
                "the document for transaction %s is already recorded as %s %s, "
                "so nothing is archived and no second row is written",
                message.transaction_id, recorded["table"], message.receipt_id)
            return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                                   already_recorded=True,
                                   stored_path=Path(recorded["file_path"]))

    client = config.CLIENTS_BY_ID.get(message.client_id)
    if not client:
        return AttachedOutcome(
            recorded=False, receipt_id=message.receipt_id,
            reason=(f"client_id {message.client_id!r} is not in "
                    f"{config.CLIENTS_JSON.name}, so this document cannot be "
                    "attributed or filed"))

    if not document.exists():
        return AttachedOutcome(
            recorded=False, receipt_id=message.receipt_id,
            reason=f"the document named by this message is not at {document}")

    # The same writer into the document store every folder-intake file goes
    # through, so the archive of record has one shape and one owner. 10d.53:
    # keyed on client_id, and the year and month are the arrival date, so no
    # file in the store ever has to move.
    data = document.read_bytes()

    if message.kind:
        return _record_kinded_document(repo, message, client, document, data)

    # D25, Paul, 2026-11-30. One document attached to several bank lines, the
    # instalment schedule on twelve direct debits, or one receipt on both
    # halves of a split. Bytes this client already has as a document attached
    # to a bank line are not filed again: the arriving id is pointed at that
    # record, and its `attached` note at Post is answered through the pointer.
    file_hash = compute_hash(data)
    held = repo.find_blocker_by_hash(file_hash, message.client_id)
    if held and held.status == config.BANK_ATTACHMENT_STATUS:
        first = repo.get_receipt(held.receipt_id)
        point_document(repo, message.receipt_id, held.receipt_id, POINTED_SAME_BYTES, {
            "message_id": f"{MESSAGE_ID_PREFIX}:{message.transaction_id}",
            "source": ATTACHED_ROW_SOURCE, "filename": message.filename,
            "file_hash": file_hash, "file_path": None})
        logger.info(
            "document %s attached to transaction %s for client %s has the same "
            "bytes as document %s, already attached to another transaction, so "
            "nothing is filed again. Id %s now points at %s, and the note at "
            "Post for either transaction is answered by that one record",
            message.receipt_id, message.transaction_id, message.client_id,
            held.receipt_id, message.receipt_id, held.receipt_id)
        return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                               stored_path=Path(first["file_path"]))

    stored = save_inbox_file(message.receipt_id, message.client_id, document)

    repo.save_receipt(
        receipt_id=message.receipt_id,
        message_id=f"{MESSAGE_ID_PREFIX}:{message.transaction_id}",
        email_subject=None,
        email_from=None,
        email_received_at=None,
        filename=message.filename,
        file_path=stored,
        file_hash=file_hash,
        firm_id=client["firm_id"],
        client_id=message.client_id,
        source=ATTACHED_ROW_SOURCE,
    )
    # `save_receipt()` writes `pending` as a SQL literal, which is right for
    # every other caller: a receipt is pending until it has been read.
    # **This one is never going to be read**, so the marker goes on
    # immediately. Done in two statements rather than by giving
    # `save_receipt()` a `status` parameter: 10d.17 removed that function's
    # four keyword defaults precisely so no caller could leave a value unstated,
    # and a defaulted fifth would put one back. A required fifth would touch
    # twenty-six call sites for one row shape, and a second `INSERT INTO
    # receipts` would make two writers of the table where there is one.
    #
    # A crash between the two leaves a `pending` row with no extraction, which
    # is inert: `find_failed_by_version()` asks for `failed` or `needs_review`
    # AND joins `extractions`, and nothing else selects `pending` at all. That
    # is the same residue a crash part way through any intake leaves.
    repo.update_receipt_status(message.receipt_id, config.BANK_ATTACHMENT_STATUS)

    repo.save_resolution_event(
        event_id=str(uuid.uuid4()),
        receipt_id=message.receipt_id,
        actor=ATTACHED_ACTOR,
        source=ATTACHED_SOURCE,
        action=ARRIVAL_ACTION,
        outcome=ARRIVAL_OUTCOME,
        created_at=datetime.now(timezone.utc).isoformat(),
        corrections_json=json.dumps({
            ARRIVAL_TRANSACTION_ID_KEY: message.transaction_id,
            ARRIVAL_DATE_KEY: message.transaction_date,
            ARRIVAL_DESCRIPTION_KEY: message.transaction_description,
            ARRIVAL_AMOUNT_KEY: message.amount,
            "attached_at": message.attached_at,
        }, sort_keys=True),
        reason=None,
    )

    logger.info(
        "receipt %s recorded from a document attached to transaction %s for "
        "client %s, archived at %s. It carries %r, so it is never extracted, "
        "never validated and never published",
        message.receipt_id, message.transaction_id, message.client_id, stored,
        config.BANK_ATTACHMENT_STATUS)
    return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                           stored_path=stored)


def _record_kinded_document(repo, message: AttachedMessage, client: Dict[str, Any],
                            document: Path, data: bytes) -> AttachedOutcome:
    """A document that says what kind it is goes to `record_attachment()`. D10.

    **Routed, not reimplemented.** `record_attachment()`'s App Statement branch
    works out `statement_destination()` from `determine_tax_year(week_ending)`,
    places the copy and writes the `statements` row with `filed_path` set. The
    other two kinds go to `attachments` and their own folders. **The copy is
    therefore written now, on arrival, and on every trigger**: D10's accepted
    consequences, because `worker\\attachments.py` never reads F16.

    **No `receipts` row and no arrival `resolution_events` row.** That row
    exists to carry the transaction's three values to Post, where a receipt's
    copy is named from them; a statement's copy is named from its platform and
    week and is already written. The transaction id survives on the
    `recorded` event's `message_id`.

    **The same bytes already recorded for this client are not filed twice**, by
    the two checks every other caller of `record_attachment()` makes first, in
    `_plan_email_attachments()`'s order: a receipt whose status is in
    `config.HASH_DUPLICATE_STATUSES`, then an App Statement or Attachment.

    - **Bytes that are a receipt are refused**, and the message lands in
      `failed\\` with the reason. D21c does not reach them: it is about the
      document already filed, and pointing a document id at a receipt would put
      a receipt where a document is expected.
    - ~~Bytes that are already a document are refused the same way~~ **Bytes
      that are already an App Statement or Attachment: logged at WARNING, and
      the arriving id is pointed at that document.** D21c, Paul, 2026-11-30.
      IntelliBooks Desktop minted the id and put it on the bank line before
      this pipeline saw the message, so a refusal left the line naming an id
      with no record and the `attached` note at Post then failed as well: one
      mistake, two files in failed folders. **Nothing is archived** for the
      second copy, because the archive already holds those bytes, and the
      message and the document go to `processed\\` as any recorded one does.

    **A different file for a week already filed replaces the first**, D21a,
    which is `record_attachment()`'s, with `replace_same_week`.
    """
    file_hash = compute_hash(data)
    blocker = repo.find_blocker_by_hash(file_hash, message.client_id)
    if blocker:
        return AttachedOutcome(
            recorded=False, receipt_id=message.receipt_id,
            reason=(f"these bytes are already receipt {blocker.receipt_id}, "
                    f"status {blocker.status}, for client {message.client_id}, "
                    "so no second copy is filed"))
    already = repo.find_document_by_hash(file_hash, message.client_id)
    if already:
        point_document(repo, message.receipt_id, already, POINTED_SAME_BYTES, {
            "message_id": f"{MESSAGE_ID_PREFIX}:{message.transaction_id}",
            "source": ATTACHED_ROW_SOURCE, "filename": message.filename,
            "file_hash": file_hash, "file_path": None})
        target = resolve_document(repo, already) or {}
        logger.warning(
            "document %s attached to transaction %s for client %s has the same "
            "bytes as document %s, already filed at %s, so no second copy is "
            "filed. Id %s now points at %s, so the bank line finds it",
            message.receipt_id, message.transaction_id, message.client_id,
            already, target.get("filed_path") or "no client folder copy",
            message.receipt_id, already)
        return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                               stored_path=Path(target["file_path"])
                               if target.get("file_path") else None)

    stored = save_inbox_file(message.receipt_id, message.client_id, document)
    recorded = record_attachment(
        repo, document_id=message.receipt_id, kind=message.kind,
        client_id=message.client_id, firm_id=client["firm_id"],
        source=ATTACHED_ROW_SOURCE,
        message_id=f"{MESSAGE_ID_PREFIX}:{message.transaction_id}",
        filename=message.filename, file_hash=file_hash, file_path=stored,
        platform=message.platform, week_ending=message.week_ending,
        replace_same_week=True)
    logger.info(
        "document %s attached to transaction %s for client %s recorded as %s "
        "in %s, archived at %s%s",
        message.receipt_id, message.transaction_id, message.client_id,
        message.kind, recorded.table, stored,
        f", replacing the file of document {recorded.document_id}"
        if recorded.replaced_by else "")
    return AttachedOutcome(recorded=True, receipt_id=message.receipt_id,
                           stored_path=stored)


def pointer_target(repo, document_id: str) -> Optional[str]:
    """The id the newest `pointed` event under `document_id` names, or None.

    Whatever it names, a receipt or a document. `receipt_pointed_at()` below
    is the one that asks whether the record is still there to answer a note.
    """
    pointers = repo.list_attachment_events(document_id, ACT_POINTED)
    if not pointers:
        return None
    try:
        return json.loads(pointers[-1]["detail_json"]).get("document_id") or None
    except (ValueError, AttributeError):
        return None


def receipt_pointed_at(repo, document_id: str) -> Optional[Dict[str, Any]]:
    """The receipt D25 pointed `document_id` at, or None. **One step.**

    Only a receipt still attached to a bank line, status
    `config.BANK_ATTACHMENT_STATUS`. **A record since discarded is not
    followed**, because the line that held it was detached and the note for
    the other line has nothing to stand on: it fails into `failed\\` where it
    can be seen, rather than writing a copy of a document somebody removed.

    **Used for an `attached` note and for nothing else.** A `discarded` note
    on a pointed line must not reach the record the other lines rely on, D25.
    """
    target = pointer_target(repo, document_id)
    if not target:
        return None
    receipt = repo.get_receipt(target)
    if not receipt or receipt.get("status") != config.BANK_ATTACHMENT_STATUS:
        return None
    return receipt


def transaction_values(repo, receipt_id: str) -> Optional[Dict[str, Any]]:
    """The transaction one attached document was attached to, or None.

    **The three values the client folder copy is named from**, recorded at
    Attach by `record_attached_document()` above and read here at Post, because
    those are two moments and `receipts` has no column for any of them.

    Returns None for a receipt that is not an attached document, which is what
    lets the caller tell the two apart without reading the status twice.

    **The oldest arrival row wins**, by taking the last of
    `list_resolution_events()`, which is newest first. There is only ever one:
    `record_attached_document()` returns before writing a second row for a
    receipt_id it has already seen. Stated because a reader should not have to
    work out that a list of one is a list of one.
    """
    arrivals = [event for event in repo.list_resolution_events(receipt_id)
                if event.get("action") == ARRIVAL_ACTION
                and event.get("outcome") == ARRIVAL_OUTCOME]
    if not arrivals:
        return None
    try:
        payload = json.loads(arrivals[-1].get("corrections_json") or "{}")
    except ValueError as error:
        logger.error(
            "the arrival row for receipt %s does not hold readable JSON, so "
            "its client folder copy cannot be named from the transaction: %s",
            receipt_id, error)
        return None
    if not isinstance(payload, dict):
        return None
    return payload
