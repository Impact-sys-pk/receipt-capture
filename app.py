import base64
import ctypes
import ctypes.wintypes
import json
import logging
import logging.handlers
import os
import shutil
import sqlite3
import sys
import time
import uuid
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import config
from worker.categorisation.engine import CategorisationEngine
from worker.categorisation.fallback import resolve_against_chart
from worker.database.repository import Repository
from worker.database.schema import (
    init_db,
    schema_drift_message,
    undeclared_columns,
)
from worker.email.reader import fetch_attachments, fetch_new_messages, move_email_to_folder, fetch_emails_without_attachments, extract_embedded_images
from worker.email.reader import MailFolderError, ensure_mail_folders
from worker.email.alerts import send_no_attachment_alert, send_unknown_sender_alert
from worker.extraction.factory import get_extractor
from worker.extraction.base import SeveralReceipts
from worker.extraction.retry_helper import extract_with_transient_retry
from worker.extraction.stored_reply import reply_is_usable
from worker.client_copy import copy_for_published_receipt
from worker.extraction_pipeline import (process_extraction_result,
                                        process_several_receipts,
                                        raised_extraction)
from worker.capital import note_for, referral_for
from worker.intake.folder_reader import EMAIL_SOURCE, scan_inbox
from worker.logging_setup import LOG_FORMAT, attach_log_handler, console_handler
from worker import ledger_check, line_items, london_time, receipt_rules, supplier_mappings
from worker.resolution.service import NOTE_APPLIED_OUTCOMES, apply_resolution_note
from worker.attached import (
    AttachedMessageError,
    parse_attached_message,
    record_attached_document,
)
from worker.filing import (
    determine_tax_year,
    # ~~file_statement,~~ Imported and never called from step 10br, and deleted
    # from worker/filing.py on 2026-12-01, Paul's decision: "Delete it if it
    # has no use."
    file_review,
    make_enriched_sidecar,
)
from worker.publish import REPUBLISH_KIND_CHANGED, extra_for, publish_receipt
from worker import attachments, classification, client_folders_guard
from worker.classification import ClassifierUnavailable
from worker.storage.store import compute_hash, is_supported, save_file, save_inbox_file
from worker.validation.rules import validate

_LOG_FORMAT = LOG_FORMAT  # one definition, in worker/logging_setup.py

logging.basicConfig(
    level=logging.INFO,
    format=_LOG_FORMAT,
    # Store UTC, show London, Paul's decision of 2026-09-11. The console is
    # read by a person and by nothing else, so it converts, and it takes the
    # same formatter as run.log rather than a second one that would differ
    # from it by an hour for seven months of the year.
    handlers=[console_handler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def attach_run_log_handler():
    """Attach the pipeline's data/run.log handler.

    Kept as a named wrapper because it is this entry point's own step, and because
    the one-line body documents which log file the pipeline owns. The shared
    implementation is in worker/logging_setup.py, per design document 6.5, so the
    CLIs and later the console attach their own files the same way.
    """
    return attach_log_handler("run")


# Wall-clock cutoff for auto-retry, measured from receipts.created_at. A count-based
# cap would be unfair to bursty commit sessions (several pipeline_version bumps in
# an hour would exhaust it almost instantly); wall-clock time isn't affected by that.
AUTO_RETRY_MAX_AGE_DAYS = 7


def _log_run(run_id, started_at, finished_at, stats, errors=None):
    entry = {
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "mailbox": config.IMAP_USERNAME,
        **stats,
    }
    if errors:
        entry["errors"] = errors
    with config.RUNS_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def _log_receipt(receipt_id, message_id, filename, action, firm_id, extraction_status=None, supplier_name=None, invoice_date=None, gross_amount=None, review_reason=None, duplicate_of=None, duplicate_reason=None, client_id=None, run_id=None):
    entry = {
        "receipt_id": receipt_id,
        "message_id": message_id,
        "filename": filename,
        "action": action,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
    }
    if action == "created" and client_id:
        entry["client_id"] = client_id
    if extraction_status:
        entry["extraction_status"] = extraction_status
    if supplier_name:
        entry["supplier_name"] = supplier_name
    if invoice_date:
        entry["invoice_date"] = invoice_date
    if gross_amount is not None:
        entry["gross_amount"] = gross_amount
    if review_reason:
        entry["review_reason"] = review_reason
    if duplicate_of:
        entry["duplicate_of"] = duplicate_of
    if duplicate_reason:
        entry["duplicate_reason"] = duplicate_reason

    log_path = config.LOGS_DIR / f"receipt_events_{firm_id or config.UNATTRIBUTED_FIRM_ID}.ndjson"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


REVIEW_STATUSES = ("needs_review", "possible_duplicate")

# Where an email goes for each extraction outcome, worst first. The order is the
# tie-break when one email carries several images whose outcomes differ, which is
# Paul's decision of 2026-09-07: the worst outcome wins, because a person looking
# in INBOX.Failed Processing wants to see every email that needs them, and an
# email holding one good image and one failure needs them.
#
# The four folders and the four statuses are the attachment path's, unchanged.
# That path routes one email on one outcome and never faces a tie, so it keeps
# its own if/elif chain and this table is not imposed on it; the two are held in
# step by tests/test_embedded_email_routing.py, which drives both paths over each
# outcome and compares.
#
# An extraction that RAISED is "failed" here, because that is the
# validation_status the exception branch writes and because the attachment path
# sends both to the same folder. To the person opening the mailbox they are one
# thing: the document could not be read.
#
# `possible_duplicate` cannot arise on the embedded-image path today, because
# that path does not call process_extraction_result() and so never runs the
# semantic duplicate check. It is in the table because the ranking is a decision
# about outcomes rather than about which path can currently produce them.
#
# **`attachment` is step 10br's**, Paul's answer of 2026-11-26 to question 5:
# one folder for an email whose documents are Attachments, not one per kind,
# because a mail folder is per email and an email can hold several kinds. It
# ranks just above `ok`, so an email holding a receipt and a Bank Statement
# goes to INBOX.Attachments. **An Attachment marked for review is
# `needs_review`**, his answer the same day, and ranks there.
#
# **INBOX.Attachments did not exist on capture@ on 2026-11-27**, read with a
# folder listing. ~~A move to a folder that is not there fails, is counted in
# `email_moves_failed`, and leaves the email in INBOX.~~ It still did not on
# 2026-12-01, when ten moves to it failed and the retry filed all ten as
# duplicates. **From item 84 the first move of a poll creates any folder in
# MAIL_DESTINATION_FOLDERS that is missing**, and only a folder the server
# will not create leaves an email in INBOX.
EMAIL_OUTCOME_FOLDERS = (
    ("unsupported", "INBOX.Unsupported Files"),
    ("failed", "INBOX.Failed Processing"),
    ("needs_review", "INBOX.Needs Review"),
    ("possible_duplicate", "INBOX.Possible Duplicate"),
    ("attachment", "INBOX.Attachments"),
    ("ok", "INBOX.Processed Receipts"),
    ("duplicate", "INBOX.Duplicates"),
)

#: The two folders an email goes to without being ranked: it carried nothing,
#: or its sender is not a client. Named here so the folder check below holds
#: every destination the pipeline has, and the call sites use these names.
NO_ATTACHMENTS_FOLDER = "INBOX.No Attachments"
UNKNOWN_SENDER_FOLDER = "INBOX.Unknown Sender"

#: Every folder the pipeline moves an email to. Item 84, 2026-12-01: each is
#: checked, and created if missing, before the first move of a poll.
MAIL_DESTINATION_FOLDERS = tuple(folder for _status, folder in EMAIL_OUTCOME_FOLDERS) + (
    NO_ATTACHMENTS_FOLDER, UNKNOWN_SENDER_FOLDER)


class _MailFolderCheck:
    """Whether this poll has checked the mail folders, and what went wrong.

    Reset by `process_once()` at the start of every poll. **Checked lazily, on
    the first move**, so a poll with nothing to move opens no connection.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.checked = False
        #: Folders the server would not create. A move to one is not tried.
        self.uncreatable: dict[str, str] = {}
        #: What `pipeline-status.json`'s `last_error` says, or None.
        self.error: str | None = None

    def before_first_move(self):
        if self.checked:
            return
        self.checked = True
        try:
            created, failed = ensure_mail_folders(MAIL_DESTINATION_FOLDERS)
        except MailFolderError as exc:
            # The moves are still tried: a check that could not run says
            # nothing about whether a folder is there.
            self.error = f"the mail folders could not be checked: {exc}"
            logger.error(self.error)
            return
        for folder in created:
            logger.info(f"created mail folder {folder}")
        if failed:
            self.uncreatable = dict(failed)
            names = ", ".join(sorted(failed))
            self.error = (f"mail folder missing and could not be created: {names}. "
                          f"Emails for it stay in INBOX until it exists")
            for folder, answer in sorted(failed.items()):
                logger.error(f"mail folder {folder} is missing and the server would "
                             f"not create it: {answer}. Emails for it stay in INBOX")


_mail_folder_check = _MailFolderCheck()


#: A receipt status `EMAIL_OUTCOME_FOLDERS` does not name, and the outcome it
#: stands for. Each is a status a receipt reaches AFTER its first processing,
#: so the folder that processing chose is the one these give.
_LATER_RECEIPT_STATUS_OUTCOME = {
    config.BANK_ATTACHMENT_STATUS: "ok",
    "retry_exhausted": "failed",
    config.RECLASSIFIED_STATUS: "attachment",
}

_RANKED_OUTCOMES = {status for status, _folder in EMAIL_OUTCOME_FOLDERS}


def _receipt_outcome(repo, receipt: dict) -> str:
    """The mail outcome of a receipt already recorded from this email."""
    status = receipt["status"]
    if status in _RANKED_OUTCOMES:
        return status
    if status in _LATER_RECEIPT_STATUS_OUTCOME:
        return _LATER_RECEIPT_STATUS_OUTCOME[status]
    # `discarded`, or `pending` where a poll stopped part-way: what the
    # extraction said, or Needs Review, so the email is never left in INBOX.
    extraction = repo.get_extraction_for_receipt(receipt["receipt_id"])
    if extraction and extraction.get("validation_status") in _RANKED_OUTCOMES:
        return extraction["validation_status"]
    return "needs_review"


def _recorded_outcome(repo, message_id: str, att_id: str) -> tuple[str, bool]:
    """(outcome, from this email) for an attachment already recorded. Item 84.

    Paul's decision of 2026-12-01, of ten emails filed in `INBOX.Duplicates`
    because their first move failed: "it should be changed because they're
    not duplicates".

    **The same email again.** The recorded document came from this email, by
    its `message_id`. The outcome is that document's, as the first poll ranked
    it, and the email goes where the first poll would have put it. A move that
    failed is the usual reason. The same Message-ID delivered again after a
    good move is the same email by definition, and goes to the same place.

    **A genuine second copy.** The recorded document came from a different
    email or route: the hash checks recorded this attachment against an earlier
    document with the same bytes. `duplicate`, as before.

    Where the document is a receipt or an Attachment its own row names the
    message. **An App Statement's row does not**, so its `recorded` event, or
    the `pointed` event D21a leaves on a replacing id, is read instead; a
    deleted Attachment is found the same way.
    """
    document_id = repo.get_processed_document_id(message_id, att_id)
    if document_id is None:
        return "duplicate", False
    receipt = repo.get_receipt(document_id)
    if receipt is not None:
        if receipt["message_id"] != message_id:
            return "duplicate", False
        return _receipt_outcome(repo, receipt), True
    attachment = repo.get_attachment(document_id)
    if attachment is not None:
        if attachment["message_id"] != message_id:
            return "duplicate", False
        return ("needs_review" if attachment["needs_review"] else "attachment"), True
    for event in repo.list_attachment_events(document_id):
        try:
            detail = json.loads(event["detail_json"] or "{}")
        except ValueError:
            continue
        if isinstance(detail, dict) and detail.get("message_id") == message_id:
            return "attachment", True
    return "duplicate", False


def _already_recorded(repo, stats, run_id, *, message_id, att_id, filename,
                      firm_id) -> str:
    """The outcome of an attachment this email has already had recorded.

    A genuine second copy is logged, counted and evented exactly as before.
    **The same email again is none of those**, because it is not a duplicate:
    one INFO line, so the log still shows the email was seen again.
    """
    outcome, own = _recorded_outcome(repo, message_id, att_id)
    if own:
        logger.info(f"already recorded: {message_id}/{att_id}, {outcome}")
        return outcome
    logger.info(f"skip duplicate: {message_id}/{att_id}")
    stats["duplicates_skipped"] += 1
    _log_receipt(
        str(uuid.uuid4()), message_id, filename, "duplicate_skipped",
        firm_id=firm_id, duplicate_reason="message_id_match", run_id=run_id
    )
    return "duplicate"


def _worst_outcome_folder(outcomes) -> str | None:
    """The folder for the worst outcome in `outcomes`, or None for no move.

    None has two meanings and both are deliberate:

    - **Nothing to rank.** ~~Every image took the duplicate branch, which moved the
      email itself and continued, so the email is already in INBOX.Duplicates and
      must not be moved again.~~ **Struck 2026-12-01, item 84: no branch has
      moved the email itself since 10f.33**, which made every duplicate branch
      record `duplicate` instead. Nothing to rank now means the email carried
      no document either loop looked at, or, on the attachment path, an
      unknown sender, whose branch moves the email and continues.
    - **An outcome this table does not name.** The email stays in INBOX and is
      offered again on the next poll, which is what the attachment path's
      if/elif chain does with an unrecognised status, having no else.
    """
    for status, folder in EMAIL_OUTCOME_FOLDERS:
        if status in outcomes:
            return folder
    return None


def _move_email(uid, folder: str, stats: dict) -> bool:
    r"""Move one email out of INBOX, and count it when it does not go.

    **The one caller of `move_email_to_folder()`.** Paul's decision of
    2026-09-16. That function returns True or False and logs a warning rather
    than raising, which is honest; **all five call sites discarded the answer as
    a bare expression statement**, so a failed move was silent and the only
    trace was one warning in `run.log` that nothing counted.

    **What a failed move now causes:** the email stays in INBOX, this run's
    `email_moves_failed` goes up by one and reaches `runs.ndjson` through
    `_log_run()`, and the next run tries the move again.

    **One helper rather than five treatments**, which is the rule
    `extract_with_transient_retry()` already follows and which
    `tests/test_email_move_failures.py` asserts on the source: no unwrapped call
    remains and the number of wrapped ones is stated, so a sixth call site is a
    decision rather than an accident. Five explicit treatments would be correct
    today and silently wrong at the sixth.

    **It does not log the failure again.** `move_email_to_folder()` already logs
    each one with the uid and the folder; what was missing is the run's own
    account of itself, and a second line per failure would only double the
    noise.

    The bool is returned for a caller that wants it. **No current caller does**,
    and that is deliberate: every one of the five either continues or ends its
    branch, and there is nothing useful to do differently in the moment. The
    counting is the response.

    **Item 84, 2026-12-01: the first move of a poll checks every mail folder
    first**, and creates any that is missing. A move to a folder the server
    would not create is not tried, and counts as a failed move, so the email
    stays in INBOX as it did before.
    """
    _mail_folder_check.before_first_move()
    if folder in _mail_folder_check.uncreatable:
        stats["email_moves_failed"] = stats.get("email_moves_failed", 0) + 1
        return False
    moved = move_email_to_folder(uid, folder)
    if not moved:
        stats["email_moves_failed"] = stats.get("email_moves_failed", 0) + 1
    return moved


def _count_review_items(repo: Repository | None) -> int:
    """Count receipts a human has to make a decision about.

    This used to walk CLIENTS_ROOT.rglob("Review/*") and count every file, so it
    counted each pair twice (image plus sidecar) and, because nothing removed the
    pairs, only ever grew. The database is the stated source of truth.

    needs_review and possible_duplicate only. failed and retry_exhausted are not
    review items, they are receipts the system could not read, and counting them
    here would send an operator to look at something there is nothing to look at
    yet. The status page reports them as their own counts.

    repo is None when Repository() itself failed. The only call site is inside
    process_once()'s finally block, so raising here would mask the real error.
    """
    if repo is None:
        return 0
    return repo.count_receipts_by_status(REVIEW_STATUSES)


def _write_pipeline_status(last_run: str, processed_today: int, review_count: int, last_error: str | None):
    """The status file IntelliBooks Desktop reads. Five keys, and the shape is a contract.

    `practice_root` is sub-step 10e.10, named by amendment 241 of
    `2026-07-25_CONSOLE_DESIGN.md`. **The browser hands IntelliBooks a folder
    handle and a folder name and no path**, so until this field existed
    IntelliBooks could not say which folder it was working in, nor tell the right
    folder from a similarly-named wrong one. 10e.9 settles that the pipeline's
    configuration is the single authority, because the pipeline cannot read a
    file inside the practice root to learn where the practice root is.
    **IntelliBooks verifies; it does not decide.**

    **The value is `str(config.PRACTICE_ROOT)` as configured, and is deliberately
    not resolved, normalised or case-folded.** The point of the field is that a
    person can reconcile what IntelliBooks shows against `.env`, which is where
    `config.py`'s `_required_root()` reads it from, and see the same
    characters. `.resolve()` collapses `..` and case-folds an existing path, so
    it can differ from the configured string through a junction, a symlink or
    the case somebody typed, and the two products would then disagree over a
    difference that does not exist.

    **Written on every cycle including a failed one**, because the call site at
    the `finally:` block below already guarantees that and the field is not
    conditional. The case where IntelliBooks most needs to know which folder it
    is looking at is the case where the pipeline is unhealthy.

    Backslashes are escaped by `json.dumps()`. That is correct JSON and is not
    worked around.
    """
    payload = {
        "last_run": last_run,
        "processed_today": processed_today,
        "review_count": review_count,
        "last_error": last_error,
        "practice_root": str(config.PRACTICE_ROOT),
    }
    config.PIPELINE_STATUS_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


#: What the ledger check has seen in this process. Item 69. One for the life of
#: the process, so a client is checked again only when its books file changes,
#: by time or bytes, or anything in the charts folder changes.
_LEDGER_STATE = ledger_check.State()


def _check_ledgers():
    r"""Generate and check each changed client's ledger, if the firm allows it.

    F21, amendments 627 and 628. **Off returns before composing a single path
    under the practice root's IntelliBooks folder**, which is point 5 of
    section 0 of 2026-08-18_BOUNDARY_two_products.md. The caller guards it, so
    nothing here can abandon a run or cost a receipt.

    The charts are IntelliBooks' own, `IntelliBooks\Charts\`, and not
    `config.CHARTS_DIR`: the job is to check what IntelliBooks shows, Paul's
    decision of 2026-11-20.
    """
    if not config.LEDGER_CHECK:
        return
    ledger_check.run(
        _LEDGER_STATE,
        books_dir=config.INTELLIBOOKS_ROOT / config.LEDGER_BOOKS_FOLDER_NAME,
        charts_dir=config.INTELLIBOOKS_ROOT / config.LEDGER_CHARTS_FOLDER_NAME,
        ledger_dir=config.LEDGER_DIR,
        result_path=config.INTELLIBILLS_ROOT / config.LEDGER_CHECK_FILENAME,
    )


def _client_folder_name(client_id: str) -> str | None:
    """The folder under Clients for this client, or None if it cannot be resolved.

    Sub-step 10d.13 deletes the fallback that used to sit here, which was
    `CLIENTS_BY_CODE.get(client_code, {}).get("client_name", client_code)`: it
    silently substituted the code for the name whenever the lookup missed, and on
    2026-09-01 that filed four TESTST receipts into a TESTST folder while
    IntelliBooks looked under Test Sole Trader and found nothing, with no message
    on screen.

    Returning None is the whole point. A caller that cannot name the folder must
    not file into Clients at all: the item goes to Review, per 10d.18.
    """
    if not client_id or client_id == config.UNKNOWN_CLIENT_ID:
        return None
    folder = (config.CLIENTS_BY_ID.get(client_id) or {}).get("client_folder_name")
    return folder or None


def _review_key(client_id: str | None) -> str:
    """The Review subfolder name for a client, or for one that could not be resolved.

    Sub-step 10d.54: Intellibills\\Review\\ is keyed on client_id. An item with
    no client still needs somewhere to go, per 10d.18, and it goes under the
    reserved UNKNOWN id rather than being dropped or guessed at. scanReview() in
    IntelliBooks-Desktop-v3.html reads one folder per client, so this is a real
    folder a person can be pointed at.
    """
    return client_id or config.UNKNOWN_CLIENT_ID


def _classify_email_documents(repo, classifier, client_id, message_id, items,
                              check_message_duplicate=True, check_supported=True):
    """Classify every document of one email before anything of it is written.

    Step 10br. Returns `{attachment id: (document id, Classification)}` for
    each document the loop below will create, or **None when the classifier
    could not answer, and then the whole email waits in INBOX** untouched.
    Paul's decision of 2026-11-27: nothing goes to the receipt extractor
    unclassified.

    **Why the whole email and not the documents it could not classify.** The
    email moves once, on the worst outcome of all its documents. Half an email
    processed would leave it in INBOX to be offered again, and on that second
    poll its finished documents ~~read as duplicates, so it would be ranked on
    the duplicates and filed in the wrong folder~~ read back as their recorded
    outcomes, from item 84 of 2026-12-01, so the folder would be right but the
    email would wait a poll for no reason.

    `items` is `(attachment id, filename, bytes)`. The checks are the loop's
    own, in the loop's order, and read-only, so a document skipped here is
    skipped there for the same reason. **Nothing here writes**: no event, no
    row, no log line a waiting email would repeat on every poll. ~~The two
    switches are off for the embedded-image loop, which checks neither.~~
    `check_supported` is off for the embedded-image loop, which does not check
    the file type; `check_message_duplicate` is on for both, from item 84.
    """
    candidates = []
    for att_id, filename, data in items:
        if check_supported and not is_supported(filename):
            continue
        if check_message_duplicate and repo.is_duplicate(message_id, att_id):
            continue
        file_hash = compute_hash(data)
        # The shape the other three call sites use, an assignment and then the
        # `if` that acts on it, which tests/test_step10f_duplicates.py holds.
        blocker = repo.find_blocker_by_hash(file_hash, client_id)
        if blocker:
            continue
        if repo.find_document_by_hash(file_hash, client_id):
            continue
        candidates.append((att_id, filename, data))

    plans = {}
    for att_id, filename, data in candidates:
        try:
            plans[att_id] = (str(uuid.uuid4()), classifier.classify(data, filename))
        except ClassifierUnavailable:
            classifier.wait(len(candidates))
            return None
    return plans


def _record_email_attachment(repo, stats, run_id, *, document_id, result, client_id,
                             firm_id, message_id, att_id, filename, file_data,
                             file_hash, subject, email_from, received_at):
    """Archive and record one emailed Attachment. Returns its mail outcome."""
    file_path = save_file(document_id, client_id, filename, file_data)
    recorded = attachments.record_attachment(
        repo, document_id=document_id, kind=result.kind, client_id=client_id,
        firm_id=firm_id, source=EMAIL_SOURCE, message_id=message_id,
        filename=filename, file_hash=file_hash, file_path=file_path,
        email_subject=subject, email_from=email_from,
        email_received_at=_iso_utc(received_at), platform=result.platform,
        review_reasons=result.review_reasons, replace_same_week=True)
    _log_receipt(document_id, message_id, filename, "attachment_recorded",
                 firm_id=firm_id, run_id=run_id)
    repo.mark_processed(message_id, att_id, file_hash, document_id, firm_id)
    stats["attachments_recorded"] += 1
    if recorded.marked_for_review:
        stats["review_flags_issued"] += 1
    return recorded.outcome


def _classifier_waiting_message(classifier) -> str | None:
    """What `pipeline-status.json`'s `last_error` and `run.log` say when
    documents are waiting for the classifier. Paul's decision of 2026-11-27."""
    if classifier is None or not classifier.waiting:
        return None
    return (f"classifier unavailable: {classifier.waiting} document(s) waiting to "
            f"be classified, left where they arrived. {classifier.unavailable}")


def _change_to_receipt(repo, engine, extractor, stats, run_id, pipeline_version):
    """The callable a `change_kind` note to `receipt` runs. Step 10br.

    Paul's decision of 2026-11-27: an Attachment the classifier wrongly called
    one can be made a receipt. **The archived document becomes a `receipts`
    row under the same id and is extracted on this poll**, one OpenAI call,
    through the shared pipeline, which publishes it to the Receipts tab.
    """
    def to_receipt(record, parsed):
        document_id = record["attachment_id"]
        file_path = Path(record["file_path"])
        if extractor is None:
            raise attachments.ChangeKindError("no extractor to read it as a receipt")
        if repo.get_receipt(document_id) is None:
            repo.save_receipt(
                receipt_id=document_id, message_id=record["message_id"],
                email_subject=record.get("email_subject"),
                email_from=record.get("email_from"),
                email_received_at=record.get("email_received_at"),
                filename=record["filename"], file_path=file_path,
                file_hash=record["file_hash"], firm_id=record["firm_id"],
                client_id=record["client_id"], source=record["source"])
        removed = attachments.remove_attachment_client_copy(record)
        repo.remove_document_row(record["table"], document_id, {
            "before": record, "kind": config.KIND_RECEIPT,
            "client_copy_deleted": removed}, parsed.resolved_at)
        attachments.publish_receipt_moved(repo, record)
        arguments = dict(
            receipt_id=document_id, file_path=file_path, filename=record["filename"],
            firm_id=record["firm_id"], client_id=record["client_id"],
            source=record["source"], message_id=record["message_id"],
            attachment_id=None, file_hash=None, asserted_values=None, repo=repo,
            categorisation_engine=engine, stats=stats, run_id=run_id,
            pipeline_version=pipeline_version,
            # D26 extended, 2026-11-30: this id was published as a document,
            # so the receipt's item is a republish and says why.
            republish_reason=REPUBLISH_KIND_CHANGED)
        try:
            extraction = extract_with_transient_retry(extractor, file_path, record["filename"])
            status, _filed = process_extraction_result(extraction=extraction, **arguments)
        except SeveralReceipts as several:
            # Item 92, amendment 662: several receipts off one image, one
            # record each, all for Review. Before the catch-all, which would
            # otherwise fail the photograph whole, as the sweep still does.
            per_image = {k: v for k, v in arguments.items()
                         if k not in ("receipt_id", "repo")}
            statuses = process_several_receipts(
                several, receipt_id=document_id, engine_name=extractor.name,
                repo=repo, **per_image)
            return attachments.ChangeKindOutcome(
                config.CHANGE_KIND_ACTION, document_id,
                f"Changed to a receipt and read as {len(statuses)} receipts "
                f"off one image, each for Review.")
        except Exception as exc:
            if repo.get_extraction_for_receipt(document_id) is not None:
                # F3's rule: the row written before the raise is the record of
                # the attempt, and the kind change itself has happened.
                logger.error(f"error after {document_id}'s extraction row was "
                             f"written: {exc}", exc_info=True)
                return attachments.ChangeKindOutcome(
                    config.CHANGE_KIND_ACTION, document_id,
                    f"Changed to a receipt, read as "
                    f"{repo.get_receipt(document_id)['status']}; an error followed: {exc}")
            failed, note = raised_extraction(exc, extractor.name)
            status, _filed = process_extraction_result(
                extraction=failed, raised_note=note, **arguments)
        return attachments.ChangeKindOutcome(
            config.CHANGE_KIND_ACTION, document_id,
            f"Changed to a receipt and read as {status}.")
    return to_receipt


def _iso_utc(value) -> str | None:
    """One timestamp format for receipts.email_received_at: ISO 8601 UTC. 10d.27.

    The column used to take whatever each path had: an RFC-shaped string from the
    mail server on one, an integer mtime on the other, into the same TEXT column,
    so the two could not be compared or sorted against each other.

    A value that cannot be read is returned as None rather than as a guess. A
    NULL says the arrival time is not known; a plausible wrong timestamp does not.
    """
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, (int, float)):
        dt = datetime.fromtimestamp(value, tz=timezone.utc)
    else:
        text = str(value).strip()
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            try:
                dt = parsedate_to_datetime(text)
            except (TypeError, ValueError):
                logger.warning(f"could not read an arrival timestamp from {text!r}; recording NULL")
                return None
        if dt is None:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _iso_utc_from_mtime(path: Path) -> str | None:
    """The arrival time of a folder-intake file, as ISO 8601 UTC. 10d.27."""
    try:
        return _iso_utc(path.stat().st_mtime)
    except OSError as exc:
        logger.warning(f"could not read the modification time of {path}: {exc}; recording NULL")
        return None


def _mailbox_firm_name() -> str:
    """The firm whose capture mailbox this pipeline polls, for an unknown sender.

    Sub-step 10d.36. send_unknown_sender_alert() is the only automatic email that
    reaches somebody who is not a known client, so it is the first thing an
    unregistered sender sees, and it named the wrong company.

    There is no client to take a firm from, by definition, so the firm is the one
    that owns the mailbox. One pipeline instance polls one mailbox, so where the
    registry holds exactly one firm that is the answer. Where it holds none or
    several, this returns an empty string and the alert falls back to wording that
    names nobody, which is better than naming the wrong firm. Row F7 of
    2026-08-20_LIST_settings_firm_and_client.md records the multi-firm case as a
    wall: a single local mailbox cannot tell which firm an unknown sender meant.
    """
    firms = list(config.FIRMS.values())
    if len(firms) == 1:
        return firms[0].get("name", "") or ""
    logger.warning(
        f"{len(firms)} firms in {config.FIRMS_JSON.name}, so the firm behind the capture mailbox "
        "cannot be identified for an unknown-sender alert; sending it without a firm name "
        "or a reply address"
    )
    return ""


def _mailbox_firm_reply_address() -> str:
    """The reply address for an unknown sender's alert. Step 10bq.

    The firm record's `email` field, taken by exactly the rule
    _mailbox_firm_name() uses for the name: one firm in the registry is the
    answer, none or several is no answer. Paul's decision of 2026-10-20 gives
    that field its first reader, because nobody reads the mailbox the alert is
    sent from. No answer means no Reply-To header, which is better than one
    pointing at the wrong firm.

    Silent where _mailbox_firm_name() warns, because the two are always called
    together and one warning per alert is enough.
    """
    firms = list(config.FIRMS.values())
    if len(firms) == 1:
        return firms[0].get("email", "") or ""
    return ""


# _remove_inbox_pair() was here until 2026-09-07. Sub-step 10f.21, amendment 137,
# closing outstanding item 144. It unlinked the inbox original and its sidecar,
# and its two callers were the only places left where something a client sent was
# deleted: step 9c had already moved the `ok` path from a delete to a move on
# CLAUDE.md's no-data-loss rule, and left the two duplicate paths behind. So an
# identical resend through the phone or Add Receipts removed the file from disk
# with one log line and no receipt row. Both callers now use
# _move_inbox_pair_to_processed() below, which is what every other outcome uses.

INBOX_PROCESSED_DIRNAME = "Processed"


def _unique_processed_stem(directory: Path, name: str) -> str:
    """A stem in `directory` that neither an image nor a sidecar already uses.

    Same `-2`, `-3` convention as `unique_path()` in worker/filing.py. The stem
    is chosen for the pair rather than the image alone, because the inbox scanner
    finds a sidecar with `Path.with_suffix('.json')`: an image landing as
    `x-2.png` needs its sidecar at `x-2.json` or the two stop being a pair.
    """
    stem = Path(name).stem
    ext = Path(name).suffix
    index = 1
    while True:
        candidate = stem if index == 1 else f"{stem}-{index}"
        if not (directory / f"{candidate}{ext}").exists() and not (
            directory / f"{candidate}.json"
        ).exists():
            return candidate
        index += 1


def _move_inbox_pair_to_processed(intake) -> None:
    """Move a folder-intake original, and any sidecar, out of the client's inbox.

    Design document 3.13. This runs on **every** outcome, not only `ok`. Anything
    left behind is found by the hash check on the next poll and, ~~is not
    `is_recorded_and_filed()` because `filed_path` is NULL,~~ **unless its
    receipt is `ok` or `bank_attachment`, which `find_blocker_by_hash()` refuses
    from 2026-11-14,** is then deliberately reprocessed: a new receipt row, a
    new extraction row, a new Review pair and one OpenAI call, every five
    minutes, indefinitely.

    A move rather than a delete, per CLAUDE.md's no-data-loss rule, and that
    applies to the `ok` path too, which used to delete. The reprocessing rule this
    makes unreachable is deliberately left alone: it still guards the genuine
    resend of a file an operator puts back by hand.
    """
    source = intake.source_path
    sidecar = intake.sidecar_path
    if not source.exists() and not (sidecar and sidecar.exists()):
        return

    processed_dir = source.parent / INBOX_PROCESSED_DIRNAME
    try:
        processed_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.error(
            f"could not create {processed_dir}: {exc}; leaving {source.name} in the inbox, "
            "where it will be reprocessed on the next poll"
        )
        return

    stem = _unique_processed_stem(processed_dir, source.name)

    if source.exists():
        destination = processed_dir / f"{stem}{source.suffix}"
        try:
            shutil.move(str(source), str(destination))
            logger.info(f"inbox original moved out of the inbox: {destination}")
        except OSError as exc:
            logger.error(
                f"could not move {source} to {destination}: {exc}; it will be reprocessed "
                "on the next poll"
            )
            return

    if sidecar and sidecar.exists():
        destination = processed_dir / f"{stem}.json"
        try:
            shutil.move(str(sidecar), str(destination))
        except OSError as exc:
            # An orphaned sidecar is re-read by scan_inbox() on every poll, but it
            # produces no receipt and costs nothing, so this is a warning.
            logger.warning(f"could not move inbox sidecar {sidecar} to {destination}: {exc}")


NOTE_PROCESSED_DIRNAME = "processed"
NOTE_FAILED_DIRNAME = "failed"


def _unique_note_destination(directory: Path, name: str) -> Path:
    """Where to put a note in `directory` without overwriting one already there.

    Nothing in Resolutions\\ is ever deleted, and that includes being deleted by
    being written over. Two notes can share a name: the same note re-delivered, or
    a note the operator copied back to be retried.
    """
    stem = Path(name).stem
    suffix = Path(name).suffix
    index = 1
    while True:
        candidate = directory / (name if index == 1 else f"{stem}-{index}{suffix}")
        if not candidate.exists():
            return candidate
        index += 1


def _move_note(note_path: Path, directory_name: str, error_text: str | None = None) -> None:
    """Move a note into processed\\ or failed\\, never delete it.

    An error writes a `.error.txt` beside it, named after the note as it landed, so
    a human reading failed\\ can see which note the reason belongs to.
    """
    target_dir = note_path.parent / directory_name
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        destination = _unique_note_destination(target_dir, note_path.name)
        shutil.move(str(note_path), str(destination))
    except OSError as exc:
        # The note stays in the queue and is tried again next poll. Idempotency in
        # 12.3 step 3 is what makes that safe.
        logger.error(f"could not move resolution note {note_path} to {directory_name}\\: {exc}")
        return

    if error_text is not None:
        try:
            destination.with_name(destination.name + ".error.txt").write_text(
                error_text, encoding="utf-8"
            )
        except OSError as exc:
            logger.error(f"could not write the error file for {destination}: {exc}")


def _consume_resolution_notes(
    repo: Repository, categorisation_engine: CategorisationEngine, stats: dict[str, int],
    extractor=None, run_id: str | None = None, pipeline_version: str | None = None,
) -> None:
    """Apply the resolution notes IntelliBooks Desktop has written. Design document 12.3.

    Runs at the start of process_once(), before _retry_failed_receipts(), so a
    receipt resolved by note is never re-extracted in the cycle it was resolved.
    That ordering is the whole reason this runs first and it is worth a comment at
    the call site too.

    Every failure moves the note to failed\\ with the reason beside it and logs at
    ERROR: a note sitting in failed\\ means the database and the books disagree,
    which is the one thing this contract exists to prevent. Nothing is ever deleted.
    """
    resolutions_dir = config.RESOLUTIONS_DIR
    try:
        resolutions_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.error(f"cannot reach the resolutions folder {resolutions_dir}: {exc}")
        return

    # Oldest first by filename. The name is {receipt_id}_{unix_ms}.json, so this is
    # time order per receipt, which is the order that matters: two notes for one
    # receipt must be applied in the order they were made.
    notes = sorted(
        (path for path in resolutions_dir.glob("*.json") if path.is_file()),
        key=lambda path: path.name,
    )
    if not notes:
        return

    logger.info(f"resolution notes to apply: {len(notes)}")

    for note_path in notes:
        try:
            payload = json.loads(note_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.error(f"unreadable resolution note {note_path.name}: {exc}")
            stats["notes_failed"] = stats.get("notes_failed", 0) + 1
            _move_note(note_path, NOTE_FAILED_DIRNAME, f"could not read this note: {exc}\n")
            continue

        if attachments.is_change_kind_note(payload):
            # Step 10br, Paul's answer of 2026-11-26 to question 7. Not about a
            # receipt, so handed over before the receipt parser, as a rule note
            # is. Here rather than inside apply_resolution_note() because a
            # change to `receipt` extracts, and this is where the extractor is.
            outcome = attachments.apply_change_kind_note(
                repo, payload, to_receipt=_change_to_receipt(
                    repo, categorisation_engine, extractor, stats, run_id,
                    pipeline_version))
        elif attachments.is_delete_note(payload):
            # Delete on the Documents tab, Paul's decision of 2026-11-27, by
            # the same route.
            outcome = attachments.apply_delete_note(repo, payload)
        else:
            outcome = apply_resolution_note(repo, categorisation_engine, payload)

        if outcome.outcome in NOTE_APPLIED_OUTCOMES:
            logger.info(
                f"resolution note {note_path.name} applied: {outcome.outcome}, {outcome.message}"
            )
            stats["notes_applied"] = stats.get("notes_applied", 0) + 1
            _move_note(note_path, NOTE_PROCESSED_DIRNAME)
        else:
            logger.error(
                f"resolution note {note_path.name} not applied ({outcome.outcome}): "
                f"{outcome.error_detail or outcome.message}"
            )
            stats["notes_failed"] = stats.get("notes_failed", 0) + 1
            _move_note(
                note_path, NOTE_FAILED_DIRNAME,
                f"outcome: {outcome.outcome}\n"
                f"receipt_id: {outcome.receipt_id}\n"
                f"reason: {outcome.error_detail or outcome.message}\n",
            )


def _consume_attached_documents(repo: Repository, stats: dict[str, int]) -> None:
    """Record the documents IntelliBooks Desktop attached to bank lines. 10f.38.

    **Paul's requirement of 2026-09-10.** He is looking at a bank line, he has
    the document in his hand, and IntelliBooks attaches it there and then and
    hands it here to be archived and filed. `worker\\attached.py` holds the
    contract and the reasoning.

    **It runs before `_consume_resolution_notes()`, and that ordering is
    load-bearing rather than tidy.** A document attached and then posted between
    two polls leaves a message in `Attached\\` and an `attached` note in
    `Resolutions\\`. Consumed in this order, one poll records the row and then
    writes the client folder copy. The other way round, the note names a receipt
    that does not exist yet, `_receipt_for_note()` finds nothing, and it goes to
    `failed\\` with an ERROR and nothing retries it.
    `tests/test_attached_document.py` drives both messages through a single
    poll, which is what holds this.

    **It moves the document as well as the message**, which is the one thing
    here that is not `_consume_resolution_notes()`'s shape. A message names a
    file beside it; left behind, that file would be archived again on the next
    poll under a second receipt id, because the message connecting them has
    gone.

    Every failure moves the message to `failed\\` with the reason beside it and
    logs at ERROR, and nothing is ever deleted. `_move_note()` and
    `_unique_note_destination()` are reused rather than copied: two movers would
    drift, and the half that drifted first would decide whether a handover can
    be re-read.
    """
    attached_dir = config.ATTACHED_DIR
    try:
        attached_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.error(f"cannot reach the attached documents folder {attached_dir}: {exc}")
        return

    # Oldest first by filename, for the reason 12.3 gives about notes: the name
    # is {transaction_id}_{unix_ms}.json, so this is time order per transaction,
    # which is the order that matters. Nothing parses meaning out of the name.
    messages = sorted(
        (path for path in attached_dir.glob("*.json") if path.is_file()),
        key=lambda path: path.name,
    )
    if not messages:
        return

    logger.info(f"attached documents to record: {len(messages)}")

    for message_path in messages:
        try:
            payload = json.loads(message_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            logger.error(f"unreadable attached document message {message_path.name}: {exc}")
            stats["attached_failed"] = stats.get("attached_failed", 0) + 1
            _move_note(message_path, NOTE_FAILED_DIRNAME,
                       f"could not read this message: {exc}\n")
            continue

        try:
            message = parse_attached_message(payload)
        except AttachedMessageError as exc:
            logger.error(f"attached document message {message_path.name} does not match "
                         f"the handoff contract: {exc}")
            stats["attached_failed"] = stats.get("attached_failed", 0) + 1
            _move_note(message_path, NOTE_FAILED_DIRNAME,
                       f"this message does not match the handoff contract: {exc}\n")
            continue

        document = message_path.parent / message.filename

        try:
            outcome = record_attached_document(repo, message, document)
        except Exception as exc:
            # One message must not take the poll down, which is every other
            # per-item loop in this function's neighbourhood. The message stays
            # in failed\ with the reason, so the state is readable rather than
            # inferred from an absence.
            logger.error(f"failed to record the attached document named by "
                         f"{message_path.name}: {exc}", exc_info=True)
            stats["attached_failed"] = stats.get("attached_failed", 0) + 1
            _move_note(message_path, NOTE_FAILED_DIRNAME,
                       f"{type(exc).__name__}: {exc}\n")
            continue

        if not outcome.recorded:
            logger.error(f"attached document message {message_path.name} not recorded: "
                         f"{outcome.reason}")
            stats["attached_failed"] = stats.get("attached_failed", 0) + 1
            _move_note(
                message_path, NOTE_FAILED_DIRNAME,
                f"receipt_id: {outcome.receipt_id}\nreason: {outcome.reason}\n")
            continue

        stats["attached_recorded"] = stats.get("attached_recorded", 0) + 1
        _move_note(message_path, NOTE_PROCESSED_DIRNAME)
        if document.exists():
            # After the message, so a crash between the two leaves the document
            # with no message naming it rather than a message naming nothing.
            # The first is inert; the second would fail on every poll for ever.
            _move_note(document, NOTE_PROCESSED_DIRNAME)


def _publish_unpublished_receipts(repo: Repository, categorisation_engine: CategorisationEngine, stats: dict[str, int]) -> None:
    """Publish anything that was read and never published. Sub-step 10f.13.

    **This is the recovery sweep, repointed rather than deleted.** Paul's
    decision of 2026-09-08, option B of three: what it protects against is a
    receipt that got read and then had nothing happen to it, and that risk moves
    when filing becomes publishing rather than disappearing.

    It used to file into the client folder and was the third of the three writers
    amendment 278 counted. It now publishes, and the client folder copy that
    follows a successful publish is written by the same gated function every
    other route uses.

    `get_unpublished_ok_receipts()` carries the cutover that keeps this from
    backfilling every historical receipt, and the reasoning is in its docstring.
    """
    unfiled = repo.get_unpublished_ok_receipts()
    if not unfiled:
        return

    logger.info(f"recovering {len(unfiled)} validated receipts that were never published")
    for receipt in unfiled:
        receipt_id = receipt["receipt_id"]
        try:
            extraction = repo.get_extraction_for_receipt(receipt_id)
            if not extraction:
                logger.warning(f"receipt {receipt_id} is marked ok but has no extraction record")
                continue

            source_path = Path(receipt["file_path"])
            if not source_path.exists():
                logger.warning(f"source file missing for receipt {receipt_id}: {source_path}")
                continue

            client_folder_name = _client_folder_name(receipt["client_id"])
            if not client_folder_name:
                # 10d.18. An unresolved client files nothing into Clients. This
                # receipt is already ok and already has its document store copy;
                # leaving it unfiled is the honest outcome and it is reported.
                logger.warning(
                    f"receipt {receipt_id} is ok but its client {receipt['client_id']} has no "
                    "client_folder_name in the registry, so it is not filed into Clients"
                )
                continue
            # Step 10aq, 2026-09-14. Paul's decision at amendment 405, closing
            # outstanding item 112.
            #
            # **These four values are this function's own, not the extraction's,
            # whenever the row it re-read is missing one.** Until this step they
            # were supplied silently and the receipt published as `ok`. The
            # invented `invoice_date` is today's date, and the invoice date
            # decides the tax year subfolder the client folder copy lands in, so
            # a receipt whose date was never read reached a live client folder
            # filed under whichever year the sweep happened to run in. 18.2b
            # says a copy there is never withdrawn.
            #
            # **A fallback now sends the receipt to Review**, which is the gate
            # the normal validation path already applies to a missing supplier,
            # date or gross in `worker/validation/rules.py`.
            #
            # **Routing to Review means publishing it, and that is the opposite
            # of how amendment 405 words it.** Since sub-step 10f.15 the Review
            # queue in `IntelliBooks-Desktop-v3.html` reads the published inbox
            # rather than `Intellibills\Review\`: `scanReview()` calls
            # `inboxItems()`, and what keeps an item in that queue rather than
            # letting the drain take it into the books is `itemIsHeld()`, which
            # is true when the item's validation is anything but `ok`. A receipt
            # that is not published reaches the operator nowhere at all. So the
            # receipt publishes carrying `needs_review`, exactly as one that
            # fails validation on the poll does.
            #
            # Nothing new is built for the client folder: `validation_status` is
            # passed down to `copy_for_published_receipt()` below, which already
            # refuses every status but `ok` and `bank_attachment`.
            fallbacks: list[str] = []

            invoice_date = extraction.get("invoice_date")
            if not invoice_date:
                fallbacks.append("invoice_date")
                invoice_date = datetime.now(timezone.utc).date().isoformat()
            # No tax year is computed here. `tax_year = determine_tax_year(...)`
            # sat on this line, assigned and never read, until flag 1 of
            # `2026-09-14_REPORT_claude_code_recovery_sweep_review_fallback.md`.
            # The tax year that decides the client folder subfolder is worked
            # out inside `copy_for_published_receipt()` from the `invoice_date`
            # passed to it below, so there is nothing for this to feed.
            supplier = extraction.get("supplier_name")
            if not supplier:
                fallbacks.append("supplier")
                supplier = "unknown"

            gross = extraction.get("gross_amount")
            if gross is None:
                fallbacks.append("gross")
                gross = 0.0

            currency = extraction.get("currency")
            if not currency:
                fallbacks.append("currency")
                currency = config.DEFAULT_CURRENCY

            # One line per field rather than one per receipt: the operator needs
            # to know WHICH value is invented, and a receipt can fall back on
            # more than one.
            for field in fallbacks:
                logger.warning(
                    f"receipt {receipt_id}: its extraction row has no {field}, so the "
                    f"recovery sweep used a fallback value; the receipt goes to Review "
                    f"rather than publishing as ok"
                )

            validation_status = "needs_review" if fallbacks else "ok"
            validation_notes = [
                f"recovery sweep supplied a fallback {field}" for field in fallbacks
            ]

            # Categorise the receipt (reuse the real extraction_id, don't generate a new one)
            sector = (config.CLIENTS_BY_ID.get(receipt["client_id"]) or {}).get("sector", config.UNSPECIFIED_SECTOR)
            extraction_id = extraction["extraction_id"]
            # Read once, for the classifier below and for the published item's
            # line item count. Paul's decision of 2026-11-14 for the count.
            stored_lines = line_items.from_json(extraction.get("line_items"))
            categorisation = categorisation_engine.categorise(
                receipt_id=receipt_id,
                extraction_id=extraction_id,
                supplier_name=supplier,
                client_id=receipt["client_id"],
                sector=sector,
                # extraction.get("gross_amount"), not the `gross` local above it:
                # that one is coerced to 0.0 for the sidecar, and 0.0 would tell
                # layer 5 the receipt was free.
                gross_amount=extraction.get("gross_amount"),
                # ~~No line_items: this reads the extraction back out of the
                # database and they are not stored.~~ **Struck 2026-09-12 by
                # step 10p part one: they ARE stored**, so this path now sends
                # the classifier the same lines the first read saw. That
                # asymmetry is the defect the step exists to fix.
                line_items=stored_lines,
            )
            # Item 55, Paul's decisions of 2026-11-16: the sweep publishes, so it
            # refers a capital item exactly as the poll does, or a receipt the
            # poll would hold could be posted from here. A referral is a review
            # item: its expense account is not checked, saved or published,
            # and it is never copied into Clients.
            capital_item = referral_for(
                categorisation, extraction.get("gross_amount"), receipt["client_id"])
            referred_vendor_key = None
            if capital_item is not None:
                validation_status = "needs_review"
                validation_notes = validation_notes + [note_for(capital_item)]
                referred_vendor_key = categorisation.vendor_key
                categorisation = None

            if categorisation is not None:
                # The suggested code has to be one the client's chart holds, whichever
                # layer produced it. Runs before the code reaches either the
                # categorisations row or the sidecar, both of which are below. See
                # resolve_against_chart() in worker/categorisation/fallback.py.
                categorisation = resolve_against_chart(categorisation, repo=repo)

                # Save categorisation
                cat_id = str(uuid.uuid4())
                repo.save_categorisation(
                    categorisation_id=cat_id,
                    receipt_id=receipt_id,
                    extraction_id=extraction_id,
                    client_id=receipt["client_id"],
                    sector=categorisation.sector,
                    mapping_id=categorisation.mapping_id,
                    suggested_code=categorisation.suggested_code,
                    suggested_name=categorisation.suggested_name,
                    confidence=categorisation.confidence,
                    match_source=categorisation.match_source,
                    matched_vendor=categorisation.matched_vendor,
                    needs_review=categorisation.needs_review,
                    categorised_at=datetime.now(timezone.utc).isoformat()
                )

            sidecar_payload = make_enriched_sidecar(
                receipt_id=receipt_id,
                source=receipt["source"],
                client_id=receipt["client_id"],
                client_name=(config.CLIENTS_BY_ID.get(receipt["client_id"]) or {}).get("client_name", ""),
                capture_date=datetime.now(timezone.utc).isoformat(),
                invoice_date=invoice_date,
                supplier=supplier,
                net=extraction.get("net_amount"),
                vat=extraction.get("vat_amount"),
                gross=gross,
                currency=currency,
                category_code=(categorisation.suggested_code if categorisation else None),
                category_name=(categorisation.suggested_name if categorisation else None),
                confidence=(categorisation.confidence if categorisation else "none"),
                # Step 10aq: `"ok"` until 2026-09-14. This is what Desktop
                # routes on, so it is what sends a fallback to the Review queue
                # rather than into the drain.
                validation_status=validation_status,
                asserted=None,
                original_filename=receipt["filename"],
            )
            published = publish_receipt(
                repo, receipt_id, sidecar_payload, source_path,
                # An `ok` receipt has no notes and no duplicate, and the empty
                # list is stated rather than left out so every item carries the
                # key. extra_for() is the one builder, shared with the poll.
                #
                # Step 10aq: the notes are empty on the `ok` path and name the
                # fallback fields on the Review one, so the operator sees which
                # value was invented on the row itself rather than only in
                # run.log.
                #
                # Step 10l: the categorisation this sweep has just produced,
                # twenty lines above, so a receipt recovered here carries the
                # same `category_unconfirmed` answer as one arriving on the
                # poll. It is the reason `extra_for()` takes the object rather
                # than a boolean: two call sites, one expression deciding.
                #
                # Item 55: a referral publishes no categorisation, so its
                # vendor key comes in beside it, as on the poll's review branch.
                extra=extra_for(validation_notes, categorisation=categorisation,
                                vendor_key=referred_vendor_key,
                                line_items=stored_lines,
                                capital_item=capital_item),
            )
            if not published:
                # publish_receipt() has already recorded why and logged it. The
                # receipt is untouched and the next poll offers it again.
                stats["recovery_failed"] = stats.get("recovery_failed", 0) + 1
                continue

            dest_path = copy_for_published_receipt(
                repo,
                receipt_id=receipt_id,
                client_id=receipt["client_id"],
                source_file=source_path,
                invoice_date=invoice_date,
                supplier=supplier,
                gross=gross,
                # Step 10aq: `"ok"` until 2026-09-14. This function already
                # refuses every status but `ok` and `bank_attachment`, so a
                # receipt carrying an invented invoice date no longer reaches a
                # live client folder under a tax year nobody chose. The gate is
                # its own and is not duplicated here.
                validation_status=validation_status,
                filed_path=receipt.get("filed_path"),
            )
            stats["recovery_published"] = stats.get("recovery_published", 0) + 1
            # Item 55: a referral is a review item too.
            if fallbacks or capital_item is not None:
                # Step 10aq. The same counter the normal validation path uses
                # for a receipt it sends to Review, so the run summary counts
                # all of them together rather than hiding the sweep's in a name
                # of its own.
                repo.update_receipt_status(receipt_id, validation_status)
                stats["review_flags_issued"] = stats.get("review_flags_issued", 0) + 1
            logger.info(
                f"receipt {receipt_id} recovered, "
                + (f"categorised as {categorisation.suggested_code}" if categorisation
                   else "referred as a capital item")
                + ", and published"
                + (f" for review ({', '.join(fallbacks)} fell back)" if fallbacks else "")
                + (f"; copied to {dest_path}" if dest_path else ""))
        except Exception as exc:
            logger.error(f"failed to publish recovered receipt {receipt_id}: {exc}", exc_info=True)


def _copy_missing_client_copies(repo: Repository) -> None:
    """Retry the client folder copy for anything that published without one.

    **Claude Code's flag 6 of `2026-09-09_REPORT_claude_code_stage4_pipeline.md`,
    briefed once stage 4 was complete and 18.2b's freeze closed by amendment
    298.** `copy_for_published_receipt()` swallows its own failures, and the
    repointed sweep above asks "was this published", so a receipt whose publish
    succeeded and whose copy failed was never offered again. The document never
    reached the client folder and the only trace was an ERROR in `run.log`.

    **The trigger is asked here, above the query, and that is the deliverable
    rather than a detail.** On `never` and on `post` no receipt ever gets a
    `filed_path`, so the query would answer with every `ok` receipt in the
    database every five minutes. `copy_for_published_receipt()` would no-op on
    each, so nothing would be written; the cost would be a pointless query and a
    sweep line that means nothing.

    **It publishes nothing and categorises nothing.** Both already happened for
    every receipt it can see. Republishing would overwrite an item Desktop may
    have drained, and a second `categorisations` row for one receipt would be a
    duplicate nobody asked for. Held on the syntax tree by
    `tests/test_client_copy_retry.py`.

    **It takes no `stats` and that is deliberate.** `stats` goes into
    `runs.ndjson`, which is the run summary, and the brief says nothing goes
    into the run summary. Taking no parameter makes that structural rather than
    a thing to remember. What a reader sees instead is the line below and
    `copy_for_published_receipt()`'s own INFO line per receipt.
    """
    if config.CLIENT_COPY_TRIGGER != config.CLIENT_COPY_ON_PUBLISH:
        return

    waiting = repo.get_published_receipts_without_client_copy()
    if not waiting:
        return

    logger.info(
        f"retrying the client folder copy for {len(waiting)} published receipt(s) "
        f"that have none")
    for receipt in waiting:
        receipt_id = receipt["receipt_id"]
        try:
            extraction = repo.get_extraction_for_receipt(receipt_id)
            if not extraction:
                logger.warning(
                    f"receipt {receipt_id} published but has no extraction "
                    "record, so there is nothing to name the copy from")
                continue

            source_path = Path(receipt["file_path"])
            if not source_path.exists():
                logger.warning(
                    f"source file missing for receipt {receipt_id}: "
                    f"{source_path}, so its client folder copy cannot be made")
                continue

            # The same gated function every other route reaches. It holds the
            # trigger, the one-copy rule and the missing-folder-name refusal,
            # and it records filed_path itself when it writes.
            copy_for_published_receipt(
                repo,
                receipt_id=receipt_id,
                client_id=receipt["client_id"],
                source_file=source_path,
                invoice_date=(extraction.get("invoice_date")
                              or datetime.now(timezone.utc).date().isoformat()),
                supplier=extraction.get("supplier_name") or "unknown",
                gross=(extraction.get("gross_amount")
                       if extraction.get("gross_amount") is not None else 0.0),
                validation_status="ok",
                # The row's own value rather than None. The query guarantees it
                # is NULL, and passing the row means the one-copy gate still
                # holds if that query ever changes.
                filed_path=receipt["filed_path"],
            )
        except Exception as exc:
            # copy_for_published_receipt() swallows a failing copy already, so
            # reaching here means something above it went wrong. One receipt
            # must not take the poll down either way.
            logger.error(
                f"could not retry the client folder copy for {receipt_id}: "
                f"{exc}", exc_info=True)


def _cleanup_old_backups():
    backups = sorted(config.BACKUPS_ROOT.glob("receipts-*.db"))
    if len(backups) <= 14:
        return
    for old in backups[:-14]:
        try:
            old.unlink()
        except OSError:
            logger.warning(f"Could not remove old backup: {old}")


def _create_daily_backup(repo: Repository):
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    backup_path = config.BACKUPS_ROOT / f"receipts-{today}.db"
    if backup_path.exists():
        return
    config.BACKUPS_ROOT.mkdir(parents=True, exist_ok=True)
    repo.backup_db(backup_path)
    _cleanup_old_backups()


# Windows constants for the two process queries below, named rather than inlined.
# PROCESS_QUERY_LIMITED_INFORMATION is granted more widely than
# PROCESS_QUERY_INFORMATION and is all GetProcessTimes and GetExitCodeProcess need.
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_ERROR_ACCESS_DENIED = 5
_ERROR_INVALID_PARAMETER = 87
_STILL_ACTIVE = 259
# FILETIME counts 100-nanosecond intervals from this instant, UTC.
_FILETIME_EPOCH = datetime(1601, 1, 1, tzinfo=timezone.utc)

_KERNEL32 = None


def _kernel32():
    """kernel32 with the three calls this module makes declared, loaded once.

    Declared rather than left to ctypes' defaults, and this is not tidiness.
    OpenProcess returns a HANDLE and ctypes' default restype is a signed int, so
    a handle above 2**31 comes back negative and is sign-extended when passed
    back to GetProcessTimes and CloseHandle, which would then be operating on a
    handle nobody holds. Handles are small in practice, which is exactly the kind
    of thing that works until it does not.

    Loaded lazily so that importing this module on a machine with no kernel32
    still works; every caller is behind a sys.platform check in any case.
    """
    global _KERNEL32
    if _KERNEL32 is None:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.restype = ctypes.wintypes.HANDLE
        k.OpenProcess.argtypes = [ctypes.wintypes.DWORD, ctypes.wintypes.BOOL,
                                  ctypes.wintypes.DWORD]
        k.GetExitCodeProcess.restype = ctypes.wintypes.BOOL
        k.GetExitCodeProcess.argtypes = [ctypes.wintypes.HANDLE,
                                         ctypes.POINTER(ctypes.wintypes.DWORD)]
        k.GetProcessTimes.restype = ctypes.wintypes.BOOL
        k.GetProcessTimes.argtypes = [ctypes.wintypes.HANDLE] + [
            ctypes.POINTER(ctypes.wintypes.FILETIME)] * 4
        k.CloseHandle.restype = ctypes.wintypes.BOOL
        k.CloseHandle.argtypes = [ctypes.wintypes.HANDLE]
        _KERNEL32 = k
    return _KERNEL32

# How far after the lock's own started_at a process may have been created and
# still be accepted as the process that wrote it. Zero would be correct on a
# clock that never moves: a process must exist before it can write a lock, so
# the genuine gap is negative. The allowance is for a clock adjustment between
# the two readings, and it is small because every second of it is a second in
# which Windows could have recycled the pid onto something unrelated.
_LOCK_START_TOLERANCE_SECONDS = 5.0


def _is_process_running(pid: int) -> bool:
    """Does a process with this pid exist right now.

    **os.kill(pid, 0) cannot answer this on Windows and used to be what answered
    it.** signal.CTRL_C_EVENT is 0, so os.kill(pid, 0) takes the console control
    event branch rather than the TerminateProcess branch: for a pid that is not
    reachable as a process group in the caller's own console it raises
    OSError [WinError 87], which the old body caught and reported as "not
    running". Every pipeline started from another window read as dead, so
    acquire_lock() refused nothing in 67 starts across five weeks. See
    2026-09-07_REPORT_claude_code_lock_out_of_onedrive.md sections 5 and 7.

    OpenProcess answers it. A pid that does not exist fails with
    ERROR_INVALID_PARAMETER; a process this account may not open fails with
    ERROR_ACCESS_DENIED, **which means the process exists** and must read as
    alive, per case F of 2026-09-06_REPORT_claude_code_lock_diagnostic.md. Any
    other failure is treated as existence too, because the cost of a wrong
    "alive" is a start that has to be unblocked by hand and the cost of a wrong
    "dead" is two pipelines against one WAL database.

    A handle can outlive its process, so an opened process is asked for its exit
    code as well.
    """
    if sys.platform != "win32":
        # POSIX, where os.kill(pid, 0) genuinely is an existence check. Kept for
        # the cloud build; unexercised on this machine.
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        except OSError:
            return False
        return True

    kernel32 = _kernel32()
    handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        err = ctypes.get_last_error()
        if err == _ERROR_INVALID_PARAMETER:
            return False
        if err != _ERROR_ACCESS_DENIED:
            logger.warning(
                f"OpenProcess on pid {pid} failed with error {err}; treating the "
                "process as alive, which blocks a start rather than allowing two"
            )
        return True

    try:
        exit_code = ctypes.wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
            return True
        return exit_code.value == _STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def _process_started_at(pid: int):
    """When this process was created, as an aware UTC datetime, or None.

    None means the question could not be answered, not that the process is
    young: a process this account cannot open has no readable creation time, and
    on POSIX this returns None because nothing here needs it yet.

    This is what tells a live pipeline from a recycled pid. A pid on its own
    cannot: Windows reissues pids, a stale lock file is the normal state here
    because closing the console window does not run release_lock(), and a lock
    naming a pid that now belongs to something unrelated would otherwise refuse
    a start with no pipeline running at all.
    """
    if sys.platform != "win32":
        return None

    kernel32 = _kernel32()
    handle = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return None
    try:
        creation = ctypes.wintypes.FILETIME()
        exited = ctypes.wintypes.FILETIME()
        kernel_time = ctypes.wintypes.FILETIME()
        user_time = ctypes.wintypes.FILETIME()
        ok = kernel32.GetProcessTimes(
            handle,
            ctypes.byref(creation),
            ctypes.byref(exited),
            ctypes.byref(kernel_time),
            ctypes.byref(user_time),
        )
        if not ok:
            return None
        ticks = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
        return _FILETIME_EPOCH + timedelta(microseconds=ticks // 10)
    finally:
        kernel32.CloseHandle(handle)


def _parse_lock(content: str):
    """The pid and the started_at string a lock file names, or None for either.

    A value outside the pid range comes back as None rather than reaching
    OpenProcess. os.kill raised OverflowError on 4294967295, which nothing
    caught, so a lock holding a number that large stopped the pipeline at
    startup with a traceback: case G of
    2026-09-06_REPORT_claude_code_lock_diagnostic.md, recorded there and not
    fixed at the time.
    """
    pid = None
    started_at = None
    for line in content.splitlines():
        if line.startswith("pid="):
            raw = line.split("=", 1)[1].strip()
            if raw.isdigit() and 0 < int(raw) <= 0xFFFFFFFF:
                pid = int(raw)
        elif line.startswith("started_at="):
            started_at = line.split("=", 1)[1].strip() or None
    return pid, started_at


def _lock_describes_process(lock_started_at, process_started_at) -> bool:
    """Is the live process at that pid the one this lock was written for.

    True when it cannot be told apart, and that is deliberate in both
    directions. An unrecorded or unparseable started_at, or a process whose
    creation time this account may not read, falls back to the pid being alive,
    which blocks a start. Blocking a start that did not need blocking leaves a
    file to delete; not blocking one leaves two pipelines writing one database.
    """
    if lock_started_at is None or process_started_at is None:
        return True
    try:
        recorded = datetime.fromisoformat(lock_started_at)
    except ValueError:
        return True
    if recorded.tzinfo is None:
        recorded = recorded.replace(tzinfo=timezone.utc)
    tolerance = timedelta(seconds=_LOCK_START_TOLERANCE_SECONDS)
    return process_started_at <= recorded + tolerance


def acquire_lock() -> bool:
    lock_path = config.PIPELINE_LOCKFILE
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if lock_path.exists():
        # Why the lock was judged stale, so that the log distinguishes the four
        # ways it can happen. All four logged one sentence until 2026-09-07,
        # which is why the two-instance runs of 2026-09-06 cannot be
        # reconstructed from run.log.
        stale_reason = None
        try:
            content = lock_path.read_text(encoding="utf-8")
        except OSError as exc:
            content = None
            stale_reason = f"the lock file could not be read ({exc})"

        if content is not None:
            existing_pid, existing_started_at = _parse_lock(content)
            if existing_pid is None:
                stale_reason = "the lock file names no usable pid"
            elif not _is_process_running(existing_pid):
                stale_reason = f"pid {existing_pid} is not running"
            else:
                holder_started_at = _process_started_at(existing_pid)
                if _lock_describes_process(existing_started_at, holder_started_at):
                    # Store UTC, show London, 2026-09-11. The lock file keeps
                    # UTC, because `_lock_describes_process()` compares it against
                    # the process creation time; only what is said out loud here
                    # converts, and the log line's own timestamp is in the same
                    # zone, so the two cannot be read as an hour apart.
                    started = (london_time.stamp(existing_started_at)
                               or "a time the lock did not record")
                    logger.error(
                        f"Another pipeline process is already running: pid {existing_pid}, "
                        f"started at {started}"
                    )
                    return False
                stale_reason = (
                    f"pid {existing_pid} is alive but was created at "
                    f"{london_time.stamp(holder_started_at)}, so it is not the "
                    f"process this lock describes "
                    f"({london_time.stamp(existing_started_at)}); "
                    "the pid has been reused"
                )

        logger.warning(f"Stale pipeline lock detected, removing: {stale_reason}")
        try:
            lock_path.unlink()
        except OSError:
            logger.error("Unable to remove stale pipeline lock")
            return False

    try:
        with lock_path.open("x", encoding="utf-8") as f:
            f.write(f"pid={os.getpid()}\n")
            f.write(f"started_at={datetime.now(timezone.utc).isoformat()}\n")
        return True
    except FileExistsError:
        logger.error("Failed to acquire pipeline lock")
        return False


def release_lock() -> None:
    """Delete the lock only if it names this process.

    It deleted whatever was there until 2026-09-07, so one pipeline could unlock
    another: observed at 10:05:36 that day, when a second pipeline's stop removed
    a lock the first had created. Doing nothing is the right answer when the file
    names somebody else, because that somebody is still holding it.
    """
    lock_path = config.PIPELINE_LOCKFILE
    try:
        content = lock_path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return
    except OSError as exc:
        logger.warning(f"Could not read the pipeline lock to release it: {exc}")
        return

    existing_pid, _ = _parse_lock(content)
    if existing_pid != os.getpid():
        logger.warning(
            f"Not releasing the pipeline lock: it names pid {existing_pid} and this "
            f"process is {os.getpid()}"
        )
        return

    try:
        lock_path.unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        logger.error(f"Unable to remove the pipeline lock: {exc}")


def _retry_failed_receipts(repo: Repository, extractor, categorisation_engine, stats: dict, run_id: str, pipeline_version: str, classifier=None) -> None:
    """Part 1: Auto-retry receipts with failed/needs_review status and older pipeline_version.

    Finds receipts that might succeed with the current code, retries them exactly once per version change.
    Uses the same extraction → validation → filing pipeline as normal processing.
    Includes receipts with stale locks (abandoned by crashed resolve_receipt.py), which acquire_receipt_lock()
    will recover and claim atomically.

    Receipts stuck in failed/needs_review for more than AUTO_RETRY_MAX_AGE_DAYS (measured from
    created_at) are transitioned to retry_exhausted instead of being retried again. This is
    evaluated lazily here, not by a separate background job. Manual resolve_receipt.py runs are
    unaffected: they don't touch created_at, and resolve_receipt.py has no status guard, so it can
    still resolve a retry_exhausted receipt directly.
    """
    from datetime import timedelta
    stale_lock_cutoff = (datetime.now(timezone.utc) - timedelta(minutes=60)).isoformat()
    retry_age_cutoff = datetime.now(timezone.utc) - timedelta(days=AUTO_RETRY_MAX_AGE_DAYS)
    failed = repo.find_failed_by_version(pipeline_version, stale_lock_cutoff)
    if not failed:
        return
    if classifier is None:
        classifier = classification.PollClassifier(classification.get_classifier())

    logger.info(f"retrying {len(failed)} receipt(s) with older pipeline_version")

    for receipt in failed:
        receipt_id = receipt['receipt_id']
        file_path = Path(receipt['file_path'])

        # Flag H4, Paul's decision of 2026-11-14: a receipt the extractor
        # declined is not auto-retried, "Not until it is reviewed". Decided by
        # the stored reply and not by the status, so `failed` and
        # `needs_review` alike. A stored exception message counts as not
        # usable too, his decision the same day: the rule is literal.
        #
        # **Here, in the loop, rather than in find_failed_by_version()**,
        # because "usable" has to be decided by the same Python parsing
        # extract() does, and SQLite's json_valid() is not that parser.
        #
        # **Before the lock and before the seven-day check**, so the skip
        # writes nothing at all: no locked_at, no extraction row, and no move
        # to retry_exhausted. The receipt stays exactly where it is and waits
        # for the operator. It is still selected on every poll, because its
        # latest row keeps its old version, so this is logged at DEBUG.
        latest = repo.get_extraction_for_receipt(receipt_id)
        if latest is not None and not reply_is_usable(latest.get('raw_response')):
            logger.debug(f"not auto-retrying {receipt_id}: its last reply could not be "
                         f"used, so it waits for review")
            stats['auto_retry_skipped_declined'] = stats.get('auto_retry_skipped_declined', 0) + 1
            continue

        # Try to acquire lock (handles stale-lock recovery automatically)
        acquired = repo.acquire_receipt_lock(receipt_id, allow_stale_after_minutes=60)
        if not acquired:
            logger.debug(f"skipping locked receipt {receipt_id} (held by another process)")
            continue

        try:
            created_at = datetime.fromisoformat(receipt['created_at'])
            if created_at < retry_age_cutoff:
                logger.info(f"retry window exceeded ({AUTO_RETRY_MAX_AGE_DAYS}d) for {receipt_id}, marking retry_exhausted")
                repo.update_receipt_status(receipt_id, 'retry_exhausted')
                stats['retry_exhausted_count'] = stats.get('retry_exhausted_count', 0) + 1
                continue

            # Defensive: check file exists
            if not file_path.exists():
                logger.warning(f"source file missing for {receipt_id}: {file_path}")
                # Record the attempt against the current pipeline_version.
                # Without a row carrying this version, find_failed_by_version()
                # keeps selecting the receipt on every poll, warning and
                # appending another note each time, forever.
                repo.save_extraction(
                    extraction_id=str(uuid.uuid4()),
                    receipt_id=receipt_id,
                    engine=extractor.name,
                    supplier_name=None, invoice_date=None,
                    net_amount=None, vat_amount=None, gross_amount=None,
                    currency=config.DEFAULT_CURRENCY,
                    raw_response=f"original file missing, cannot retry: {file_path}",
                    validation_status="failed",
                    validation_notes=[f"original file missing, cannot retry: {file_path}"],
                    pipeline_version=pipeline_version,
                    update_status=False,
                )
                continue

            # Step 10br, Paul's answer of 2026-11-26: the automatic retry runs
            # the classifier first, so an older non-receipt recorded as a failed
            # receipt becomes an Attachment and is never extracted as a receipt
            # again. **"First" is read as before the extractor, and after the
            # two skips above**, deliberately: the declined-reply skip writes
            # nothing and is selected on every poll, so classifying ahead of it
            # would be a paid call every five minutes for each such receipt, and
            # the seven-day check ends the retrying of the rest.
            try:
                result = classifier.classify(file_path.read_bytes(), receipt['filename'])
            except ClassifierUnavailable:
                # Nothing written: the receipt waits, selected again next poll.
                classifier.wait()
                continue
            attachments.record_classification(repo, receipt_id, result, receipt['filename'])
            if not result.is_receipt:
                logger.info(f"auto-retry: {receipt_id} is not a receipt but "
                            f"{result.kind}; recording it as an Attachment")
                attachments.reclassify_failed_receipt(repo, repo.get_receipt(receipt_id), result)
                stats['auto_retry_reclassified'] = stats.get('auto_retry_reclassified', 0) + 1
                continue

            # Re-extract with transient retry
            logger.info(f"auto-retrying {receipt_id}")
            extraction = extract_with_transient_retry(extractor, file_path, receipt['filename'])

            # Process through shared pipeline
            status, filed_path = process_extraction_result(
                receipt_id=receipt_id,
                extraction=extraction,
                file_path=file_path,
                filename=receipt['filename'],
                firm_id=receipt['firm_id'],
                client_id=receipt['client_id'],
                source=receipt['source'],
                message_id=receipt.get('message_id'),
                attachment_id=None,  # Email dedup already done
                file_hash=None,
                asserted_values=None,
                repo=repo,
                categorisation_engine=categorisation_engine,
                stats=stats,
                run_id=run_id,
                pipeline_version=pipeline_version
            )

            if status == "ok":
                logger.info(f"auto-retry succeeded: {receipt_id}")
                stats['auto_retried_ok'] = stats.get('auto_retried_ok', 0) + 1
            elif status == "possible_duplicate":
                logger.info(f"auto-retry detected possible duplicate: {receipt_id}")
                stats['possible_duplicates_found'] = stats.get('possible_duplicates_found', 0) + 1
            else:
                logger.info(f"auto-retry failed: {receipt_id} (status={status})")
                stats['auto_retried_failed'] = stats.get('auto_retried_failed', 0) + 1

        except Exception as exc:
            logger.error(f"auto-retry error for {receipt_id}: {exc}", exc_info=True)
            stats['auto_retry_errors'] = stats.get('auto_retry_errors', 0) + 1
            # Record the failed attempt against the current pipeline_version,
            # UNLESS this attempt already wrote one.
            #
            # Why a row is written at all: without one carrying the current
            # version, the latest row still carries the OLD version and
            # find_failed_by_version() would re-select this receipt on every
            # poll. Via extract_with_transient_retry that is three real OpenAI
            # calls every five minutes, indefinitely.
            #
            # Why it is now conditional. Sub-step 10ay, 2026-09-13. This comment
            # used to say "process_extraction_result() never ran, so no
            # extraction row was written", and that is only true of a failure
            # raised BEFORE that function's own repo.save_extraction(), which
            # runs near the top of it, ahead of categorisation, the publish step
            # and the client-folder copy. Anything raising after that point
            # arrives here with a row for this attempt already on the table,
            # carrying this pipeline_version and the status the document
            # genuinely earned, and the write below put a `failed` row on top of
            # it: a failure recorded that did not happen, and the real reading
            # buried under it. Found verifying step 10ax's report, where
            # copy_for_published_receipt() could raise past every guard between
            # there and here.
            #
            # The version comparison is what tells the two apart, and it is
            # sound because of how this receipt was selected:
            # find_failed_by_version() returns only receipts whose LATEST
            # extraction carries a version other than the current one. So on
            # entry the latest row cannot match, and if it matches now, this
            # attempt is what wrote it.
            #
            # update_status=False: the API crashed, the document did not, so
            # a needs_review receipt must not be flipped to failed.
            latest = repo.get_extraction_for_receipt(receipt_id)
            if latest is not None and latest.get('pipeline_version') == pipeline_version:
                logger.info(
                    f"auto-retry error for {receipt_id} came after its extraction "
                    f"row was written; leaving that row as the record of the attempt"
                )
            else:
                repo.save_extraction(
                    extraction_id=str(uuid.uuid4()),
                    receipt_id=receipt_id,
                    engine=extractor.name,
                    supplier_name=None, invoice_date=None,
                    net_amount=None, vat_amount=None, gross_amount=None,
                    currency=config.DEFAULT_CURRENCY,
                    # The reply where the extractor received one, 2026-11-15:
                    # it is the only record of what the model read.
                    # reply_is_usable() then judges the reply itself: one that
                    # is not a JSON object waits for review, as the stored
                    # message did, and one that is an object is retried on the
                    # next version, because then the fault was in our code.
                    raw_response=getattr(exc, "raw_response", None) or str(exc),
                    validation_status="failed",
                    validation_notes=[f"auto-retry extraction error: {exc}"],
                    pipeline_version=pipeline_version,
                    update_status=False,
                )
        finally:
            # Release the lock repo.acquire_receipt_lock() took at the top of
            # this iteration. Named rather than numbered: this comment said
            # "acquired at line 282" and the file had grown past it, so the
            # number pointed at unrelated code. Amendment 247.
            repo.release_receipt_lock(receipt_id)


def process_once():
    run_id = str(uuid.uuid4())
    started_at = datetime.now(timezone.utc).isoformat()
    pipeline_version = config.get_pipeline_version()
    logger.info(f"--- run {run_id[:8]}... start (pipeline_version={pipeline_version}) ---")
    # Item 84: every poll checks the mail folders again, before its first move.
    _mail_folder_check.reset()
    repo = None
    errors = None
    stats = {
        "messages_found": 0,
        "attachments_processed": 0,
        "receipts_created": 0,
        "duplicates_skipped": 0,
        "extraction_failures": 0,
        # F3b, Paul's decision of 2026-11-15: a raise on an arrival route
        # AFTER the receipt's extraction row was written. The extraction
        # did not fail, so it is not an extraction_failures, and a new key
        # rather than a redefinition keeps every older runs.ndjson line
        # meaning what it meant.
        "post_extraction_errors": 0,
        "extractions_succeeded": 0,
        "review_flags_issued": 0,
        "auto_retried_ok": 0,
        "auto_retried_failed": 0,
        "auto_retry_errors": 0,
        "possible_duplicates_found": 0,
        "retry_exhausted_count": 0,
        # Flag H4, 2026-11-14: receipts the auto-retry passed over because the
        # extractor's last reply could not be used. Counted on every poll they
        # are selected, so this is a per-poll figure and not a total.
        "auto_retry_skipped_declined": 0,
        "notes_applied": 0,
        "notes_failed": 0,
        # Sub-step 10f.38. Stated here for the reason every key above is: the
        # run summary in runs.ndjson carries a fixed shape, so a run with no
        # attached documents reports nought rather than omitting the field and
        # making a reader guess whether the count was nought or the code old.
        "attached_recorded": 0,
        "attached_failed": 0,
        # Paul's decision of 2026-09-16. Counted by `_move_email()`, which is
        # the one caller of `move_email_to_folder()`. Stated here for the same
        # reason as every key above: a run with no failed moves reports nought
        # rather than omitting the field and leaving a reader to guess whether
        # the count was nought or the code too old to have one.
        "email_moves_failed": 0,
        # Step 10br, stated for the reason every key above is. Attachments
        # recorded on arrival; older failed receipts the retry found were not
        # receipts; documents left where they arrived because the classifier
        # could not answer; and the classifier's calls and tokens this poll,
        # which is the running cost.
        "attachments_recorded": 0,
        "auto_retry_reclassified": 0,
        "documents_waiting": 0,
        "classifier_calls": 0,
        "classifier_input_tokens": 0,
        "classifier_output_tokens": 0,
    }
    classifier = None

    try:
        # 10d.35. Before anything reads the registry. A client registered while
        # the pipeline runs used to be invisible to it until a restart, because
        # config read clients.json once at import and main() polls until the
        # process ends. A failed parse keeps what is already in memory and never
        # ends the poll; config.reload_clients_if_changed() carries that rule.
        config.reload_clients_if_changed()

        repo = Repository()
        extractor = get_extractor()
        engine = CategorisationEngine(
            repo=repo,
            # **Step 10p part three, amendment 340, Paul's decision of
            # 2026-09-12.** ~~enable_ai_fallback=False~~ hard off until now.
            #
            # **This is the one construction site that is the live poll**, and
            # the only one that reads the setting. The other five are named in
            # the report: `resolve_receipt.py` and `retroactive_categorise.py`
            # stay hard off, and the two probes choose for themselves because
            # measuring layer 5 is what they are for.
            #
            # `config.CLASSIFIER_ENABLED` is read at import, so a value the
            # pipeline cannot understand stops it at startup rather than being
            # met one receipt at a time. Absent means off.
            enable_ai_fallback=config.CLASSIFIER_ENABLED,
        )
        # Step 10br. One per poll, so an outage costs one set of retries per
        # poll and every document behind it waits at once. Not the layer-5
        # classifier above, which chooses an account and is a separate thing.
        classifier = classification.PollClassifier(classification.get_classifier())

        # Sub-step 10f.38, and it runs before the back-feed deliberately. A
        # document attached to a bank line and then posted between two polls
        # leaves a message in Attached\ and an `attached` note in Resolutions\,
        # and this order records the row before the note asks for it. The other
        # way round the note lands in failed\ naming a receipt that did not
        # exist yet, and nothing retries a failed note.
        _consume_attached_documents(repo, stats)

        # Part 0: the resolution back-feed, design document 12.3. Before the retry
        # pass, so a receipt a human resolved in IntelliBooks Desktop is never
        # re-extracted in the same cycle it was resolved. Reordering these two lines
        # costs an OpenAI call per resolved receipt and overwrites the decision.
        _consume_resolution_notes(repo, engine, stats, extractor=extractor,
                                  run_id=run_id, pipeline_version=pipeline_version)

        # Sub-step 10bs.10, amendment 554. Each client's taught supplier
        # mappings, published for IntelliBooks Desktop. Straight after the notes,
        # because a note with the Remember tick is the only place a poll teaches.
        # A file is written only where it is missing or differs from the
        # database, and a failure is logged without stopping the poll.
        supplier_mappings.publish_all(repo)
        # Step 10bu. Each client's receipt rules, by the same method and for the
        # same reason: a rule note is the only place a poll writes a rule.
        receipt_rules.publish_all(repo)

        # Part 1: Auto-retry failed receipts with older pipeline_version
        _retry_failed_receipts(repo, extractor, engine, stats, run_id, pipeline_version,
                               classifier=classifier)

        _publish_unpublished_receipts(repo, engine, stats)
        # Immediately after, so the two recovery clauses read together here and
        # in run.log. A receipt this poll publishes gets its copy in the clause
        # above; this one is for the copies that failed on an earlier poll.
        _copy_missing_client_copies(repo)
        # Step 10br. Every App Statement and Attachment with no landed item, a
        # failure on an earlier poll or a statement filed before this step,
        # which reached no screen. Its own guard, for the ledger check's
        # reason: a fault here must not abandon the intake below.
        try:
            attachments.publish_missing(repo)
        except Exception as publish_exc:
            logger.error(f"publishing missing Attachments failed: {publish_exc}",
                         exc_info=True)

        intake_records = scan_inbox()
        logger.info(f"capture inbox files found: {len(intake_records)}")

        # Check for emails without attachments
        no_attachment_emails = fetch_emails_without_attachments()
        logger.info(f"emails without attachments: {len(no_attachment_emails)}")
        for email_msg in no_attachment_emails:
            message_id = email_msg["id"]
            uid = email_msg["uid"]
            email_from = email_msg["from"]

            # Try to extract embedded images from the email
            embedded_images = extract_embedded_images(email_msg["msg"])
            logger.info(f"extracted {len(embedded_images)} embedded images from {message_id}")

            # If embedded images found, treat them as attachments and process normally
            if embedded_images:
                # Resolve client
                client_id, firm_id, _client_folder = repo.resolve_client_info(email_from)

                # Check for unknown sender
                if client_id == config.UNKNOWN_CLIENT_ID:
                    logger.info(f"unknown sender: {email_from}")
                    stats["review_flags_issued"] = stats.get("review_flags_issued", 0) + 1

                    if not repo.has_alert_been_sent(message_id, "unknown_sender"):
                        recipient_email = email_from
                        if "<" in email_from and ">" in email_from:
                            recipient_email = email_from.split("<")[1].split(">")[0].strip()

                        firm_name = _mailbox_firm_name()
                        reply_address = _mailbox_firm_reply_address()
                        if send_unknown_sender_alert(recipient_email, firm_name,
                                                     reply_address=reply_address):
                            repo.record_alert_sent(message_id, "unknown_sender", recipient_email, firm_name)

                    # This path wrote no event at all until 2026-09-08, so a stranger
                    # sending a photo from a share button left no trace where one
                    # attaching a file left a row. Same shape as the attachment
                    # path's: one per email, a null filename because there is no one
                    # image it is about, and a synthetic receipt id.
                    #
                    # UNATTRIBUTED is named here rather than passing `firm_id`, and
                    # the difference is not cosmetic: resolve_client_info() returns
                    # the DEFAULT_FIRM_ID constant when it cannot place the sender,
                    # so `firm_id` is FIRM001 on this branch and the event lands in
                    # a real firm's log. The attachment path never had that problem
                    # because it derives msg_firm_id, which folds the unresolved case
                    # into UNATTRIBUTED; this path derives no such thing. Amendment
                    # 128 created receipt_events_UNATTRIBUTED.ndjson for exactly this.
                    _log_receipt(str(uuid.uuid4()), message_id, None, "unknown_sender",
                                 firm_id=config.UNATTRIBUTED_FIRM_ID, run_id=run_id)
                    _move_email(uid, UNKNOWN_SENDER_FOLDER, stats)
                    continue

                # Step 10br. Every image classified before any is written; None
                # means the classifier could not answer and the email waits in
                # INBOX, Paul's decision of 2026-11-27.
                plans = _classify_email_documents(
                    repo, classifier, client_id, message_id,
                    [(img["id"], img["name"], base64.b64decode(img.get("contentBytes", "")))
                     for img in embedded_images],
                    # Item 84: ~~False~~. An image already recorded for this
                    # email is not classified again, which is a paid call.
                    check_message_duplicate=True, check_supported=False)
                if plans is None:
                    logger.error(f"email {message_id} waits in INBOX: the classifier "
                                 f"could not answer")
                    continue

                # Process embedded images like normal attachments
                # One email can carry several, with different outcomes. The worst
                # wins, and _worst_outcome_folder() below is where that is decided.
                email_outcomes = []
                for embedded_img in embedded_images:
                    att_id = embedded_img["id"]
                    filename = embedded_img["name"]
                    stats["attachments_processed"] += 1

                    # Item 84, 2026-12-01. **This loop never asked whether the
                    # image was already recorded for this email**, so a retry
                    # after a failed move read it again: an `ok` receipt matched
                    # its own hash and went to INBOX.Duplicates, and one that was
                    # not `ok` was extracted a second time. The attachment loop's
                    # check, and its answer.
                    if repo.is_duplicate(message_id, att_id):
                        email_outcomes.append(_already_recorded(
                            repo, stats, run_id, message_id=message_id, att_id=att_id,
                            filename=filename, firm_id=firm_id))
                        continue

                    file_data = base64.b64decode(embedded_img.get("contentBytes", ""))
                    file_hash = compute_hash(file_data)

                    # ~~Part 2A: Only block if genuinely filed (filed_path IS NOT NULL)~~
                    # Item 34, amendment 571: block only where this client
                    # already has an `ok` or `bank_attachment` receipt with these bytes. See
                    # Repository.find_blocker_by_hash() for why `filed_path` stopped
                    # being the question and why every other status is allowed.
                    # 10f.18. Scoped to this client: another client's identical
                    # PDF is not a duplicate of this one.
                    # 10f.20. ~~And only a FILED match is a duplicate~~, which is the
                    # guard the attachment and folder-intake paths already had.
                    # A hash matching a receipt that failed extraction
                    # is the operator's second attempt rather than
                    # a duplicate, and this path used to swallow it. It cannot
                    # loop: mark_processed() runs for every image below and the
                    # email moves to INBOX.Processed Receipts afterwards.
                    blocker = repo.find_blocker_by_hash(file_hash, client_id)
                    if blocker:
                        existing = blocker.receipt_id
                        logger.info(f"hash duplicate of {existing}, skipping embedded image {filename}")
                        stats["duplicates_skipped"] += 1
                        # 2026-11-14, Paul's decision: every refusal leaves the
                        # attachment route's event. This route has the email's
                        # own message_id and the image's name, so every field
                        # is filled exactly as the attachment route fills it.
                        _log_receipt(
                            str(uuid.uuid4()), message_id, filename, "duplicate_skipped",
                            firm_id=firm_id, duplicate_of=existing,
                            duplicate_reason="file_hash_match",
                            run_id=run_id
                        )
                        repo.mark_processed(message_id, att_id, file_hash, existing, firm_id)
                        # 10f.33. Recorded rather than moved on. It used to move
                        # the email the moment it decided, so a duplicate won by
                        # arriving first; `duplicate` now ranks below `ok`,
                        # because an email holding one duplicate and one filed
                        # receipt has both accounted for.
                        email_outcomes.append("duplicate")
                        continue

                    # Step 10br. The same bytes already an App Statement or an
                    # Attachment for this client: one row, Paul's decision.
                    existing_document = repo.find_document_by_hash(file_hash, client_id)
                    if existing_document:
                        logger.info(f"hash duplicate of document {existing_document}, "
                                    f"skipping embedded image {filename}")
                        stats["duplicates_skipped"] += 1
                        _log_receipt(
                            str(uuid.uuid4()), message_id, filename, "duplicate_skipped",
                            firm_id=firm_id, duplicate_of=existing_document,
                            duplicate_reason="file_hash_match", run_id=run_id)
                        repo.mark_processed(message_id, att_id, file_hash,
                                            existing_document, firm_id)
                        email_outcomes.append("duplicate")
                        continue

                    document_id, result = plans[att_id]
                    attachments.record_classification(repo, document_id, result, filename)
                    if not result.is_receipt:
                        email_outcomes.append(_record_email_attachment(
                            repo, stats, run_id, document_id=document_id, result=result,
                            client_id=client_id, firm_id=firm_id, message_id=message_id,
                            att_id=att_id, filename=filename, file_data=file_data,
                            file_hash=file_hash, subject=email_msg.get("subject", ""),
                            email_from=email_from,
                            received_at=email_msg.get("receivedDateTime")))
                        continue

                    receipt_id = document_id
                    file_path = save_file(receipt_id, client_id, filename, file_data)
                    stats["receipts_created"] += 1

                    repo.save_receipt(
                        receipt_id=receipt_id,
                        message_id=message_id,
                        email_subject=email_msg.get("subject", ""),
                        email_from=email_from,
                        email_received_at=_iso_utc(email_msg.get("receivedDateTime")),
                        filename=filename,
                        file_path=file_path,
                        file_hash=file_hash,
                        firm_id=firm_id,
                        client_id=client_id,
                        source=EMAIL_SOURCE,
                    )
                    _log_receipt(receipt_id, message_id, filename, "created", firm_id=firm_id, client_id=client_id, run_id=run_id)

                    # Extract and process
                    try:
                        # The same transient-error retry the other three
                        # paths use. This was a bare extractor.extract()
                        # until 2026-09-08, so a transient OpenAI error on
                        # an emailed photo failed at the first attempt
                        # where the identical error on an attachment was
                        # retried with backoff.
                        extraction = extract_with_transient_retry(
                            extractor, file_path, filename)

                        # Sub-step 10f.32. Through the shared pipeline, like the
                        # other three intake paths: validate, duplicate-check,
                        # categorise, file.
                        #
                        # This loop used to validate and save an extraction for
                        # itself and stop there, so a receipt arriving as a photo
                        # in an email body was written to the database as `ok`
                        # with filed_path NULL: never categorised, never copied
                        # into the client folder, never seen by IntelliBooks, and
                        # reported nowhere. Amendment 269.
                        #
                        # Nothing here is new behaviour. Everything the call adds
                        # is what the other three paths already do, including
                        # filing a review item into Intellibills\Review\ and
                        # sending an unresolved client there rather than filing
                        # into a guessed folder, per 10d.18.
                        status, _filed_path = process_extraction_result(
                            receipt_id=receipt_id,
                            extraction=extraction,
                            file_path=file_path,
                            filename=filename,
                            firm_id=firm_id,
                            client_id=client_id,
                            source=EMAIL_SOURCE,
                            message_id=message_id,
                            attachment_id=att_id,
                            file_hash=file_hash,
                            asserted_values=None,
                            repo=repo,
                            categorisation_engine=engine,
                            stats=stats,
                            run_id=run_id,
                            pipeline_version=pipeline_version
                        )

                        # Amendment 268's ranked move reads this list. The status
                        # is the shared function's answer now rather than one this
                        # path worked out for itself, which is the point: there
                        # was no reason for two answers to the same question.
                        email_outcomes.append(status)
                    except SeveralReceipts as several:
                        # Item 92, amendment 662: several receipts off one image, one
                        # record each, all for Review. Before the catch-all, which would
                        # otherwise fail the photograph whole, as the sweep still does.
                        email_outcomes.extend(process_several_receipts(
                            several, receipt_id=receipt_id,
                            engine_name=extractor.name, repo=repo,
                            file_path=file_path, filename=filename,
                            firm_id=firm_id, client_id=client_id,
                            source=EMAIL_SOURCE, message_id=message_id,
                            attachment_id=att_id, file_hash=file_hash,
                            asserted_values=None,
                            categorisation_engine=engine, stats=stats,
                            run_id=run_id,
                            pipeline_version=pipeline_version))
                    except Exception as exc:
                        logger.error(f"extraction failed {receipt_id[:8]}... [{filename}]: {exc}", exc_info=True)
                        # 2026-11-15, the same as the capture route: a raise
                        # before any row was written goes through the shared
                        # pipeline as `failed`, so it is published. Its status
                        # is `failed`, the word this list has always been given.
                        if repo.get_extraction_for_receipt(receipt_id) is None:
                            failed, note = raised_extraction(exc, extractor.name)
                            status, _filed_path = process_extraction_result(
                                receipt_id=receipt_id,
                                extraction=failed,
                                file_path=file_path,
                                filename=filename,
                                firm_id=firm_id,
                                client_id=client_id,
                                source=EMAIL_SOURCE,
                                message_id=message_id,
                                attachment_id=att_id,
                                file_hash=file_hash,
                                asserted_values=None,
                                repo=repo,
                                categorisation_engine=engine,
                                stats=stats,
                                run_id=run_id,
                                pipeline_version=pipeline_version,
                                raised_note=note,
                            )
                            email_outcomes.append(status)
                            repo.mark_processed(message_id, att_id, file_hash, receipt_id, firm_id)
                            continue
                        stats["post_extraction_errors"] += 1
                        # ~~The same word the row below records, and~~ ~~The same
                        # folder the attachment path sends a raised extraction to.~~
                        # F3a, 2026-11-15: the receipt's own status, which the row
                        # written before the raise set. The literal "failed" sent
                        # an email whose receipt is ok to Failed Processing.
                        email_outcomes.append(repo.get_receipt(receipt_id)["status"])
                        # F3, Paul's decision of 2026-11-15: a row for this
                        # attempt already exists, written by
                        # process_extraction_result() before it raised. Write
                        # nothing over it, as _retry_failed_receipts() does.
                        # ~~A failed row and an extraction_failed event were
                        # written here~~, flipping an ok receipt to failed.
                        logger.info(
                            f"extraction error for {receipt_id} came after its extraction "
                            f"row was written; leaving that row as the record of the attempt")

                    repo.mark_processed(message_id, att_id, file_hash, receipt_id, firm_id)

                # Route the email on the worst outcome across its images, the way
                # the attachment path routes on its one outcome. This line used to
                # be an unconditional move to INBOX.Processed Receipts with a
                # comment claiming "if all ok", so an extraction that raised, one
                # that validated as failed and one that needs a person all
                # reported themselves in the mailbox as processed. Nothing was
                # lost, because the receipt row and its validation_status are
                # written either way; what was wrong is the one place Paul looks
                # to see what became of each email.
                #
                # None means do not move: either every image was a duplicate, in
                # which case the duplicate branch has already put the email in
                # INBOX.Duplicates, or the outcome is one the table does not name.
                outcome_folder = _worst_outcome_folder(email_outcomes)
                if outcome_folder:
                    _move_email(uid, outcome_folder, stats)
                continue

            # No attachments and no embedded images - send alert, then move.
            #
            # **The alert happens once and the move happens every time.** Paul's
            # decision of 2026-09-16.
            #
            # ~~`if repo.has_alert_been_sent(...): continue`~~ **That `continue`
            # was above the move**, so an email whose move failed was passed
            # over before the move was reached on every run afterwards: never
            # re-alerted, which is right, and never re-moved, which is not. It
            # sat in INBOX with one log line a poll and nothing counted it.
            # `move_email_to_folder()` returns False and logs rather than
            # raising, so nothing upstream noticed either.
            #
            # **The retry cannot misfire.** That function copies, flags
            # `\Deleted` and expunges, so a second move of a uid that has gone
            # has nothing to copy and returns False; and an email that moved is
            # not in INBOX, so `fetch_emails_without_attachments()` never offers
            # it again. **Only an email still in INBOX can be retried**, which is
            # exactly the failed case.
            #
            # **The cost, accepted rather than discovered**: a move that keeps
            # failing, say because the folder has been renamed, now retries every
            # run and logs every time. Noisier than silence, and silence is what
            # produced an email nobody knew about.
            #
            # **Written as if/else rather than a second move call**, so there is
            # one call site here and not two. The guard in
            # `tests/test_email_move_failures.py` states how many there are.
            if repo.has_alert_been_sent(message_id, "no_attachment"):
                logger.info(
                    f"alert already sent for {message_id}, retrying the move")
            else:
                # Resolve sender to firm
                client_id, firm_id, _client_folder = repo.resolve_client_info(email_from)

                # Firm name and reply address, both off the firm record. Step
                # 10bq: the sign-off is the firm name and nothing else, so a
                # missing record signs nobody rather than signing with the id.
                firm = config.FIRMS.get(firm_id, {})
                firm_name = firm.get("name", "") or ""
                reply_address = firm.get("email", "") or ""

                # Extract email address (handle "Name <email>" format)
                recipient_email = email_from
                if "<" in email_from and ">" in email_from:
                    recipient_email = email_from.split("<")[1].split(">")[0].strip()

                # Send alert
                if send_no_attachment_alert(recipient_email, firm_name,
                                            reply_address=reply_address):
                    repo.record_alert_sent(message_id, "no_attachment", recipient_email, firm_name)
                    stats["review_flags_issued"] = stats.get("review_flags_issued", 0) + 1

            # Move email to "No Attachments" folder. Reached on both branches.
            _move_email(uid, NO_ATTACHMENTS_FOLDER, stats)

        messages = fetch_new_messages()
        stats["messages_found"] = len(messages)
        logger.info(f"messages with attachments: {len(messages)}")

        for intake in intake_records:
            if intake.is_statement:
                # Amendment 1 to the step 10f duplicates brief. Scoped to this
                # client, and UNKNOWN where the sidecar names none, which is the
                # same recorded conclusion the receipt path reaches at 10d.16.
                # No statement row is ever written under UNKNOWN, because the
                # branch below routes an unresolvable client to Review before
                # save_statement(), so an unresolved statement now goes to Review
                # rather than being taken for some other client's duplicate.
                statement_client_id = intake.client_id or config.UNKNOWN_CLIENT_ID
                # Step 10br: both tables, `statements` and `attachments`, since
                # one document id lives in one or the other.
                if repo.find_document_by_hash(intake.file_hash, statement_client_id):
                    logger.info(
                        f"capture duplicate statement by hash, moving inbox pair to "
                        f"{INBOX_PROCESSED_DIRNAME}: {intake.filename}")
                    # 10f.21. Kept rather than deleted.
                    _move_inbox_pair_to_processed(intake)
                    stats["duplicates_skipped"] += 1
                    stats["inbox_duplicates_removed"] = stats.get("inbox_duplicates_removed", 0) + 1
                    continue

                # **Every exit from this branch moves the inbox pair out.** Paul's
                # decision of 2026-09-16, from the finding in
                # `2026-09-16_REPORT_claude_code_statement_end_to_end.md`.
                #
                # ~~Three `continue`s below left the document and its sidecar in
                # the Receipt Inbox.~~ The two Review branches and the success
                # path. The duplicate branch above was the only one that moved
                # it, and the receipt path's own `try/finally` is far below and
                # is never entered from here.
                #
                # **Two of the three never corrected themselves.**
                # `file_review()` uses `unique_path()`, so a statement whose
                # client cannot be resolved, or whose sidecar carries no platform
                # or no week ending, wrote a FRESH copy into Review on every
                # poll: `-2`, `-3` and onwards, 288 a day on the five-minute
                # default, with `review_flags_issued` climbing beside them.
                #
                # **The third self-corrected and is in scope anyway.** The
                # success path left the pair behind, and the next poll matched
                # its own hash and took the duplicate branch, which does move it.
                # That cost one wasted poll and counted every statement the
                # system ever filed as its own duplicate.
                #
                # **A `finally` rather than three calls**, which is the receipt
                # path's shape and the second half of its comment's reasoning: a
                # fourth branch added here is covered without anybody
                # remembering it. That is the class of defect this is fixing.
                #
                # **It opens AFTER the duplicate check**, which already moves the
                # pair explicitly. A `try` around the whole statement branch
                # would move it twice, and nothing on disk would show that,
                # because `_move_inbox_pair_to_processed()` returns early when
                # neither file is left. `tests/test_statement_inbox_pair.py`
                # counts the calls rather than looking at the folder.
                try:
                    # Step 10br. ~~Two branches above this point copied the
                    # document into Intellibills\Review\ and nothing else: one
                    # for a client that could not be resolved, one for a
                    # sidecar with no platform or no week ending.~~ **Review is
                    # read by nothing on screen**, so those statements were
                    # invisible. Paul's answers: an App Statement missing its
                    # platform or week ending goes in the new table marked for
                    # review (2026-10-21), and one with no resolvable client is
                    # recorded under UNKNOWN and marked for review, "the same as
                    # a receipt" and "never written only to Review" (2026-11-26).
                    # Both are now `record_attachment()`'s, which also files a
                    # complete one exactly as this branch did and publishes all
                    # three into Intellibills\Incoming\Attachments\.
                    #
                    # **The sidecar's own platform is trusted as it comes**, as
                    # it always was: the capture app chose it on screen.
                    #
                    # 10d.55 and 10d.56 hold unchanged: the archive copy is made
                    # first, and the client folder copy is made from it.
                    statement_id = str(uuid.uuid4())
                    store_path = save_inbox_file(statement_id, statement_client_id,
                                                 intake.source_path)
                    recorded = attachments.record_attachment(
                        repo, document_id=statement_id, kind=config.KIND_APP_STATEMENT,
                        client_id=statement_client_id,
                        firm_id=intake.firm_id or config.UNATTRIBUTED_FIRM_ID,
                        source=intake.source,
                        message_id=f"{intake.source}:{intake.original_name}",
                        filename=intake.filename, file_hash=intake.file_hash,
                        file_path=store_path,
                        email_received_at=_iso_utc_from_mtime(intake.source_path),
                        platform=intake.statement_metadata.get("platform") or None,
                        week_ending=intake.statement_metadata.get("week_ending") or None,
                        replace_same_week=True)
                    if recorded.marked_for_review:
                        logger.warning(f"App Statement marked for review: {intake.filename}")
                        stats["review_flags_issued"] += 1
                    else:
                        stats["receipts_created"] += 1
                    continue
                finally:
                    # Every exit, an exception included, which is the same
                    # guarantee the receipt path's `finally` gives. Last, so the
                    # two Review branches above copy the original before it
                    # moves.
                    _move_inbox_pair_to_processed(intake)

            # 10d.16 and 10d.18. An unresolved client is a recorded conclusion,
            # not a fallback. Worked out here rather than after the hash check,
            # because 10f.18 scopes that check to the client and it has to be the
            # same client the receipt row will name.
            receipt_client_id = intake.client_id or config.UNKNOWN_CLIENT_ID
            receipt_firm_id = intake.firm_id or config.UNATTRIBUTED_FIRM_ID

            # ~~Part 2A: Only block if genuinely filed (filed_path IS NOT NULL)~~
            # Item 34, amendment 571: block only where this client already has
            # an `ok` or `bank_attachment` receipt with these bytes. Repository.find_blocker_by_hash().
            blocker = repo.find_blocker_by_hash(intake.file_hash, receipt_client_id)
            if blocker:
                existing = blocker.receipt_id
                # ~~"by hash of ok receipt"~~: the status the lookup read, not
                # one this line asserts. Paul's decision, 2026-11-14.
                logger.info(
                    f"capture duplicate by hash of {blocker.status} receipt {existing}, "
                    f"moving inbox pair to {INBOX_PROCESSED_DIRNAME}: {intake.filename}")
                # 2026-11-14, Paul's decision: every refusal leaves the
                # attachment route's event. There is no email, so message_id is
                # `{source}:{original_name}`, the value this route already
                # writes into receipts.message_id and its own `created` event,
                # so the refusal can be found beside the intake it belongs to.
                # The first argument is a fresh id, as on the attachment route:
                # no receipt is created, and `duplicate_of` names the one that
                # was matched.
                _log_receipt(
                    str(uuid.uuid4()), f"{intake.source}:{intake.original_name}",
                    intake.filename, "duplicate_skipped",
                    firm_id=receipt_firm_id, duplicate_of=existing,
                    duplicate_reason="file_hash_match",
                    run_id=run_id
                )
                # 10f.21. Kept rather than deleted.
                _move_inbox_pair_to_processed(intake)
                stats["duplicates_skipped"] += 1
                stats["inbox_duplicates_removed"] = stats.get("inbox_duplicates_removed", 0) + 1
                continue
            # ~~If hash matches a failed/needs_review receipt, allow reprocessing~~
            # The hash matches a receipt, and none of them is `ok` or `bank_attachment`: every other
            # status, discarded included, is allowed. The line used to say
            # "of failed receipt" whatever the status, and tested `filed_path`.
            earlier = repo.find_by_hash(intake.file_hash, receipt_client_id)
            if earlier:
                # ~~"but no ok receipt"~~: it matched nothing in the blocking
                # set, so it names no status. Paul's decision, 2026-11-14.
                logger.info(
                    f"capture hash matches {earlier} but nothing that blocks a "
                    f"resend, allowing reprocessing {intake.filename}")

            # Step 10br. The same bytes already an App Statement or an
            # Attachment for this client: one row, Paul's decision.
            existing_document = repo.find_document_by_hash(intake.file_hash, receipt_client_id)
            if existing_document:
                logger.info(f"capture duplicate of document {existing_document}, moving "
                            f"inbox pair to {INBOX_PROCESSED_DIRNAME}: {intake.filename}")
                _log_receipt(
                    str(uuid.uuid4()), f"{intake.source}:{intake.original_name}",
                    intake.filename, "duplicate_skipped", firm_id=receipt_firm_id,
                    duplicate_of=existing_document, duplicate_reason="file_hash_match",
                    run_id=run_id)
                _move_inbox_pair_to_processed(intake)
                stats["duplicates_skipped"] += 1
                stats["inbox_duplicates_removed"] = stats.get("inbox_duplicates_removed", 0) + 1
                continue

            # Step 10br. What the document is, before anything is written.
            # **Where the classifier cannot answer the pair stays in the Receipt
            # Inbox**, untouched, and is offered again next poll, Paul's
            # decision of 2026-11-27.
            try:
                result = classifier.classify(intake.source_path.read_bytes(), intake.filename)
            except ClassifierUnavailable:
                classifier.wait()
                continue

            receipt_id = str(uuid.uuid4())
            attachments.record_classification(repo, receipt_id, result, intake.filename)
            if not result.is_receipt:
                # Q8, Paul's answer of 2026-11-26: with no resolvable client it
                # is recorded under UNKNOWN and marked for review, the same as a
                # receipt. record_attachment() adds the reason.
                try:
                    store_path = save_inbox_file(receipt_id, receipt_client_id,
                                                 intake.source_path)
                    recorded = attachments.record_attachment(
                        repo, document_id=receipt_id, kind=result.kind,
                        client_id=receipt_client_id, firm_id=receipt_firm_id,
                        source=intake.source,
                        message_id=f"{intake.source}:{intake.original_name}",
                        filename=intake.filename, file_hash=intake.file_hash,
                        file_path=store_path,
                        email_received_at=_iso_utc_from_mtime(intake.source_path),
                        platform=result.platform, review_reasons=result.review_reasons,
                        replace_same_week=True)
                    _log_receipt(receipt_id, f"{intake.source}:{intake.original_name}",
                                 intake.filename, "attachment_recorded",
                                 firm_id=receipt_firm_id, run_id=run_id)
                    stats["attachments_recorded"] += 1
                    if recorded.marked_for_review:
                        stats["review_flags_issued"] += 1
                finally:
                    _move_inbox_pair_to_processed(intake)
                continue

            # receipt_client_id and receipt_firm_id are computed above the hash
            # check. The row is written with UNKNOWN rather than guessing, and
            # UNATTRIBUTED is the firm, because there is no client to take a firm
            # from and DEFAULT_FIRM_ID stopped being that answer at 10d.19.
            file_path = save_inbox_file(receipt_id, receipt_client_id, intake.source_path)
            stats["receipts_created"] += 1

            repo.save_receipt(
                receipt_id=receipt_id,
                message_id=f"{intake.source}:{intake.original_name}",
                email_subject=None,
                email_from=None,
                # 10d.27. One format, ISO 8601 UTC. This used to pass an integer
                # mtime into the same column the email path fills with a string.
                email_received_at=_iso_utc_from_mtime(intake.source_path),
                filename=intake.filename,
                file_path=file_path,
                file_hash=intake.file_hash,
                firm_id=receipt_firm_id,
                client_id=receipt_client_id,
                source=intake.source,
            )
            _log_receipt(receipt_id, f"{intake.source}:{intake.original_name}", intake.filename, "created", firm_id=receipt_firm_id, client_id=receipt_client_id, run_id=run_id)

            # Build sidecar assertion values (folder-specific)
            asserted_values = None
            if intake.sidecar:
                asserted = {k: intake.sidecar.get(k) for k in ("supplier_name", "invoice_date", "net_amount", "vat_amount", "gross_amount", "client_id") if k in intake.sidecar}
                if asserted:
                    # ~~Will be used in shared function to detect mismatches~~
                    # Corrected 2026-12-19: nothing compares a reading against
                    # these. process_extraction_result() writes them into the
                    # published item as `asserted`, through
                    # make_enriched_sidecar(). On a photo that splits they are
                    # a note instead, process_several_receipts(). Read from the
                    # sidecar's top level only; the phone app's nested
                    # `asserted` key is not read here.
                    asserted_values = asserted

            try:
                # Extract with transient-error retry
                extraction = extract_with_transient_retry(extractor, file_path, intake.filename)

                # Process through shared pipeline (validate → duplicate-check → categorise → file)
                status, filed_path = process_extraction_result(
                    receipt_id=receipt_id,
                    extraction=extraction,
                    file_path=file_path,
                    filename=intake.filename,
                    firm_id=receipt_firm_id,
                    client_id=receipt_client_id,
                    source=intake.source,
                    message_id=None,  # Folder intake, not email
                    attachment_id=None,
                    file_hash=None,
                    asserted_values=asserted_values,
                    repo=repo,
                    categorisation_engine=engine,
                    stats=stats,
                    run_id=run_id,
                    pipeline_version=pipeline_version
                )

            except SeveralReceipts as several:
                # Item 92, amendment 662: several receipts off one image, one
                # record each, all for Review. Before the catch-all, which would
                # otherwise fail the photograph whole, as the sweep still does.
                process_several_receipts(
                    several, receipt_id=receipt_id,
                    engine_name=extractor.name, repo=repo,
                    file_path=file_path, filename=intake.filename,
                    firm_id=receipt_firm_id, client_id=receipt_client_id,
                    source=intake.source, message_id=None,
                    attachment_id=None, file_hash=None,
                    asserted_values=asserted_values,
                    categorisation_engine=engine, stats=stats,
                    run_id=run_id, pipeline_version=pipeline_version)
            except Exception as exc:
                logger.error(f"capture extraction failed {receipt_id[:8]}... [{intake.filename}]: {exc}", exc_info=True)
                # 2026-11-15. A raise BEFORE process_extraction_result() wrote a
                # row is an extraction that never produced a result, and it goes
                # through that function as `failed` so it is published and
                # reaches the operator. It used to stop here, so Paul's photo of
                # four receipts reached no screen. A raise AFTER the row was
                # written came from inside that function, which has already
                # published, ~~and keeps the handling below unchanged.~~ and
                # the handling below writes nothing over that row and logs the
                # raise. Changed by F3, commit a7dfcaa, 2026-11-15.
                if repo.get_extraction_for_receipt(receipt_id) is None:
                    failed, note = raised_extraction(exc, extractor.name)
                    process_extraction_result(
                        receipt_id=receipt_id,
                        extraction=failed,
                        file_path=file_path,
                        filename=intake.filename,
                        firm_id=receipt_firm_id,
                        client_id=receipt_client_id,
                        source=intake.source,
                        message_id=None,
                        attachment_id=None,
                        file_hash=None,
                        asserted_values=asserted_values,
                        repo=repo,
                        categorisation_engine=engine,
                        stats=stats,
                        run_id=run_id,
                        pipeline_version=pipeline_version,
                        raised_note=note,
                    )
                    continue
                stats["post_extraction_errors"] += 1
                # F3, Paul's decision of 2026-11-15: a row for this attempt
                # already exists, so process_extraction_result() wrote it, filed
                # any Review copy and logged the true outcome before raising.
                # Write nothing over it, as _retry_failed_receipts() has done
                # since sub-step 10ay. ~~A failed row, a Review copy and an
                # extraction_failed event were written here~~, which flipped an
                # ok receipt to failed and recorded a failure that did not happen.
                logger.info(
                    f"capture error for {receipt_id} came after its extraction row "
                    f"was written; leaving that row as the record of the attempt")

            finally:
                # Every outcome, per design document 3.13, ~~and last: the failure
                # branch above copies the original into the Review folder, so the
                # move has to happen after it,~~ and a `finally` is the only place
                # that covers both branches without repeating the call.
                # F3c, 2026-11-15: the Review copy is made in one place on this
                # route, `file_review()` inside process_extraction_result(), on
                # either branch above. It copies `file_path`, the document-store
                # copy save_inbox_file() made before the `try`, so it no longer
                # reads the inbox original and the move does not have to wait for
                # it. Last is still where the move belongs: after everything that
                # could fail.
                _move_inbox_pair_to_processed(intake)

        for msg in messages:
            message_id = msg["id"]
            uid = msg["uid"]
            subject = msg.get("subject", "")
            email_from = msg.get("from", {}).get("emailAddress", {}).get("address", "")
            received_at = msg.get("receivedDateTime", "")

            # 10d.19. Resolved once per message rather than once per attachment.
            # It was inside the loop below, so a message with four attachments
            # resolved the same sender four times and could in principle have
            # resolved it differently each time if the registry were re-read
            # between attachments, which 10d.35 now makes possible.
            client_id, firm_id, _client_folder = repo.resolve_client_info(email_from)

            # The firm to log an event against when the event is about the
            # message rather than about a receipt: an unsupported attachment, a
            # duplicate skipped before anything was written. UNATTRIBUTED where
            # the sender is not a client, because DEFAULT_FIRM_ID stopped being
            # the answer to an unattributable event at 10d.19.
            msg_firm_id = firm_id if client_id != config.UNKNOWN_CLIENT_ID else config.UNATTRIBUTED_FIRM_ID

            # Sub-step 10f.35. Whose email this is, is a question about the email
            # rather than about an attachment, and resolve_client_info() has just
            # answered it. This check sat INSIDE the loop below until 2026-09-08,
            # beneath is_supported() and the two duplicate checks, each of which
            # `continue`s: so a stranger who sent only an unsupported file was
            # never reached by it and heard nothing at all, while their email was
            # filed as a format problem. The registration alert is the only thing
            # an unregistered sender ever gets back.
            #
            # The embedded-image path above already had it here, so this makes
            # the two agree rather than moving both. Amendment 274.
            if client_id == config.UNKNOWN_CLIENT_ID:
                logger.info(f"unknown sender: {email_from}")
                stats["review_flags_issued"] = stats.get("review_flags_issued", 0) + 1

                # One alert per email, whatever it carried.
                if not repo.has_alert_been_sent(message_id, "unknown_sender"):
                    # Extract email address (handle "Name <email>" format)
                    recipient_email = email_from
                    if "<" in email_from and ">" in email_from:
                        recipient_email = email_from.split("<")[1].split(">")[0].strip()

                    firm_name = _mailbox_firm_name()
                    reply_address = _mailbox_firm_reply_address()
                    if send_unknown_sender_alert(recipient_email, firm_name,
                                                 reply_address=reply_address):
                        repo.record_alert_sent(message_id, "unknown_sender", recipient_email, firm_name)

                # One event for the email, with no filename, because there is no
                # one attachment this is about. The key is written as null rather
                # than omitted, and the receipt id is synthetic, which is the
                # shape the other two message-level events already use:
                # unsupported_file_type and duplicate_skipped both pass a fresh
                # uuid because no receipt exists for them either.
                _log_receipt(str(uuid.uuid4()), message_id, None, "unknown_sender",
                             firm_id=config.UNATTRIBUTED_FIRM_ID, run_id=run_id)
                _move_email(uid, UNKNOWN_SENDER_FOLDER, stats)
                continue

            # Sub-step 10f.33. One email, one outcome, decided after the loop
            # by the same ranking the embedded-image path uses. This loop used to
            # move the email from inside itself, and move_email_to_folder()
            # expunges, so the FIRST attachment's outcome won while the embedded
            # path's worst one did.
            email_outcomes = []

            # Step 10br. Fetched once into a list, because it is now walked
            # twice: every document is classified before any is written, and
            # None means the classifier could not answer and the email waits in
            # INBOX untouched, Paul's decision of 2026-11-27.
            fetched = list(fetch_attachments(message_id, msg.get("msg")))
            plans = _classify_email_documents(
                repo, classifier, client_id, message_id,
                [(att["id"], att.get("name", "unknown"),
                  base64.b64decode(att.get("contentBytes", ""))) for att in fetched])
            if plans is None:
                logger.error(f"email {message_id} waits in INBOX: the classifier "
                             f"could not answer")
                continue

            for att in fetched:
                att_id = att["id"]
                filename = att.get("name", "unknown")
                stats["attachments_processed"] += 1

                if not is_supported(filename):
                    logger.info(f"skip unsupported: {filename}")
                    _log_receipt(
                        str(uuid.uuid4()), message_id, filename, "unsupported_file_type",
                        firm_id=msg_firm_id, run_id=run_id
                    )
                    email_outcomes.append("unsupported")
                    continue

                # Item 84, 2026-12-01. ~~Always `duplicate`~~, which sent an
                # email whose move had failed to INBOX.Duplicates on its retry.
                # `_recorded_outcome()` tells the same email from a second copy.
                if repo.is_duplicate(message_id, att_id):
                    email_outcomes.append(_already_recorded(
                        repo, stats, run_id, message_id=message_id, att_id=att_id,
                        filename=filename, firm_id=msg_firm_id))
                    continue

                file_data = base64.b64decode(att.get("contentBytes", ""))
                file_hash = compute_hash(file_data)

                # ~~Part 2A: Only block if genuinely filed (filed_path IS NOT NULL)~~
                # Item 34, amendment 571: block only where this client already
                # has an `ok` or `bank_attachment` receipt with these bytes.
                # Repository.find_blocker_by_hash(). 10f.18. Scoped to this client.
                blocker = repo.find_blocker_by_hash(file_hash, client_id)
                if blocker:
                    existing = blocker.receipt_id
                    logger.warning(f"hash duplicate of {existing}, skipping {filename}")
                    stats["duplicates_skipped"] += 1
                    _log_receipt(
                        str(uuid.uuid4()), message_id, filename, "duplicate_skipped",
                        firm_id=msg_firm_id, duplicate_of=existing,
                        duplicate_reason="file_hash_match",
                        run_id=run_id
                    )
                    repo.mark_processed(message_id, att_id, file_hash, existing, msg_firm_id)
                    email_outcomes.append("duplicate")
                    continue
                # A hash matching a receipt that is not `ok` or `bank_attachment`, discarded
                # included, is allowed. Item 34.

                # Step 10br. The same bytes already an App Statement or an
                # Attachment for this client: one row, Paul's decision.
                existing_document = repo.find_document_by_hash(file_hash, client_id)
                if existing_document:
                    logger.info(f"hash duplicate of document {existing_document}, "
                                f"skipping {filename}")
                    stats["duplicates_skipped"] += 1
                    _log_receipt(
                        str(uuid.uuid4()), message_id, filename, "duplicate_skipped",
                        firm_id=msg_firm_id, duplicate_of=existing_document,
                        duplicate_reason="file_hash_match", run_id=run_id)
                    repo.mark_processed(message_id, att_id, file_hash, existing_document,
                                        msg_firm_id)
                    email_outcomes.append("duplicate")
                    continue

                document_id, result = plans[att_id]
                attachments.record_classification(repo, document_id, result, filename)
                if not result.is_receipt:
                    email_outcomes.append(_record_email_attachment(
                        repo, stats, run_id, document_id=document_id, result=result,
                        client_id=client_id, firm_id=firm_id, message_id=message_id,
                        att_id=att_id, filename=filename, file_data=file_data,
                        file_hash=file_hash, subject=subject, email_from=email_from,
                        received_at=received_at))
                    continue

                receipt_id = document_id

                file_path = save_file(receipt_id, client_id, filename, file_data)
                stats["receipts_created"] += 1

                repo.save_receipt(
                    receipt_id=receipt_id,
                    message_id=message_id,
                    email_subject=subject,
                    email_from=email_from,
                    email_received_at=_iso_utc(received_at),
                    filename=filename,
                    file_path=file_path,
                    file_hash=file_hash,
                    firm_id=firm_id,
                    client_id=client_id,
                    source=EMAIL_SOURCE,
                )
                _log_receipt(receipt_id, message_id, filename, "created", firm_id=firm_id, client_id=client_id, run_id=run_id)

                try:
                    # Extract with transient-error retry
                    extraction = extract_with_transient_retry(extractor, file_path, filename)

                    # Process through shared pipeline (validate → duplicate-check → categorise → file)
                    status, filed_path = process_extraction_result(
                        receipt_id=receipt_id,
                        extraction=extraction,
                        file_path=file_path,
                        filename=filename,
                        firm_id=firm_id,
                        client_id=client_id,
                        source=EMAIL_SOURCE,
                        message_id=message_id,
                        attachment_id=att_id,
                        file_hash=file_hash,
                        asserted_values=None,
                        repo=repo,
                        categorisation_engine=engine,
                        stats=stats,
                        run_id=run_id,
                        pipeline_version=pipeline_version
                    )

                    # 10f.33. Recorded rather than acted on, and ranked after
                    # the loop. This was a four-branch move inside the loop.
                    email_outcomes.append(status)

                except SeveralReceipts as several:
                    # Item 92, amendment 662: several receipts off one image, one
                    # record each, all for Review. Before the catch-all, which would
                    # otherwise fail the photograph whole, as the sweep still does.
                    email_outcomes.extend(process_several_receipts(
                        several, receipt_id=receipt_id,
                        engine_name=extractor.name, repo=repo,
                        file_path=file_path, filename=filename,
                        firm_id=firm_id, client_id=client_id,
                        source=EMAIL_SOURCE, message_id=message_id,
                        attachment_id=att_id, file_hash=file_hash,
                        asserted_values=None,
                        categorisation_engine=engine, stats=stats,
                        run_id=run_id,
                        pipeline_version=pipeline_version))
                except Exception as exc:
                    logger.error(f"extraction failed {receipt_id[:8]}... [{filename}]: {exc}", exc_info=True)
                    # 2026-11-15, the same as the capture route: a raise before
                    # any row was written goes through the shared pipeline as
                    # `failed`, so it is published.
                    if repo.get_extraction_for_receipt(receipt_id) is None:
                        failed, note = raised_extraction(exc, extractor.name)
                        status, filed_path = process_extraction_result(
                            receipt_id=receipt_id,
                            extraction=failed,
                            file_path=file_path,
                            filename=filename,
                            firm_id=firm_id,
                            client_id=client_id,
                            source=EMAIL_SOURCE,
                            message_id=message_id,
                            attachment_id=att_id,
                            file_hash=file_hash,
                            asserted_values=None,
                            repo=repo,
                            categorisation_engine=engine,
                            stats=stats,
                            run_id=run_id,
                            pipeline_version=pipeline_version,
                            raised_note=note,
                        )
                        email_outcomes.append(status)
                        # Unconditional, as the branch below has always been:
                        # the shared pipeline marks only when all three ids are
                        # present. INSERT OR IGNORE, so twice is harmless.
                        repo.mark_processed(message_id, att_id, file_hash, receipt_id, firm_id)
                        continue
                    stats["post_extraction_errors"] += 1
                    # F3, Paul's decision of 2026-11-15: a row for this attempt
                    # already exists, written by process_extraction_result()
                    # before it raised. Write nothing over it, as
                    # _retry_failed_receipts() does. ~~A failed row and an
                    # extraction_failed event were written here~~, flipping an
                    # ok receipt to failed.
                    logger.info(
                        f"extraction error for {receipt_id} came after its extraction "
                        f"row was written; leaving that row as the record of the attempt")
                    # F3a, 2026-11-15: the receipt's own status, which the row
                    # written before the raise set. ~~"failed"~~ sent an email
                    # whose receipt is ok to Failed Processing.
                    email_outcomes.append(repo.get_receipt(receipt_id)["status"])
                    # Mark processed even on failure (extraction error)
                    repo.mark_processed(message_id, att_id, file_hash, receipt_id, firm_id)

            # 10f.33. One move for the email, on the worst outcome across its
            # attachments. None means nothing to rank, which on this path is an
            # unknown sender: that branch is deliberately unranked and moves the
            # email itself, because resolve_client_info() runs once per message
            # so every attachment reaches the same answer.
            outcome_folder = _worst_outcome_folder(email_outcomes)
            if outcome_folder:
                _move_email(uid, outcome_folder, stats)

    except Exception as exc:
        errors = exc
        logger.error(f"process_once failed: {exc}", exc_info=True)
        raise
    finally:
        # processed_today means today, not this run. stats["receipts_created"]
        # counts what this five-minute poll happened to create, which is not
        # what the field is called. ~~or what IntelliBooks shows~~ **Struck
        # 2026-09-12 by amendment 345: IntelliBooks shows nothing from this
        # field.** `processed_today` appears nought times in
        # `IntelliBooks-Desktop-v3.html`, counted by reading that file on
        # 2026-09-12; `renderPipeStatus()` reads `last_run`, `last_error` and
        # `practice_root` and nothing else. **The intended reader is the
        # console's intake panel at 8.6, which is not built**, which is why the
        # field is corrected rather than deleted and why now was the cheapest
        # moment: no reader has to be migrated.
        #
        # **And from 2026-09-12 the figure counts what the pipeline READ**, on
        # the LONDON day. See `Repository.PROCESSED_STATUSES`.
        processed_today = repo.count_processed_today() if repo is not None else 0
        review_count = _count_review_items(repo)
        last_error = None if errors is None else str(errors)
        # Step 10br, Paul's decision of 2026-11-27: documents waiting for the
        # classifier are an error he can see, with the count, in the status
        # file IntelliBooks shows and in run.log.
        if classifier is not None:
            stats["documents_waiting"] = classifier.waiting
            stats["classifier_calls"] = classifier.calls
            stats["classifier_input_tokens"] = classifier.input_tokens
            stats["classifier_output_tokens"] = classifier.output_tokens
        waiting = _classifier_waiting_message(classifier)
        if waiting:
            logger.error(waiting)
            last_error = waiting if last_error is None else f"{last_error}; {waiting}"
        # Item 84, Paul's decision of 2026-12-01: a mail folder the pipeline
        # could not check or create is shown where he looks, as the classifier
        # waiting is. Already logged at ERROR where it happened.
        if _mail_folder_check.error:
            folders = _mail_folder_check.error
            last_error = folders if last_error is None else f"{last_error}; {folders}"
        _write_pipeline_status(datetime.now(timezone.utc).isoformat(), processed_today, review_count, last_error)
        # Item 69. After the status file and before run complete, with its own
        # guard: the ledger is IntelliBooks' and a fault in checking it must not
        # abandon this run.
        try:
            _check_ledgers()
        except Exception as ledger_exc:
            logger.error(f"ledger check failed: {ledger_exc}", exc_info=True)
        if repo is not None:
            try:
                _create_daily_backup(repo)
            except Exception as backup_exc:
                logger.warning(f"Daily backup failed: {backup_exc}")
            repo.close()
        finished_at = datetime.now(timezone.utc).isoformat()
        duration = (datetime.fromisoformat(finished_at) - datetime.fromisoformat(started_at)).total_seconds()
        stats["duration_seconds"] = round(duration, 2)
        _log_run(run_id, started_at, finished_at, stats)
        logger.info(f"--- run complete ({duration:.1f}s) ---")


def main():
    attach_run_log_handler()
    logger.info(f"receipt capture started — poll every {config.POLL_INTERVAL_SECONDS}s")
    # Part 1: Check for uncommitted changes that might invalidate pipeline_version
    config.check_git_status_on_startup()

    # Part 1a: does the live database hold every column the schema declares?
    #
    # **After `init_db()` and before anything else, which is why both calls are
    # here rather than behind a helper.** `init_db()` creates a missing table
    # and never alters one that exists, and sub-step 10d.34 removed the nine
    # `ALTER TABLE ADD COLUMN` migrations, so a column added to `schema.py`
    # never reaches a database that already has its table. `Repository()`
    # inside `process_once()` calls `init_db()` anyway; calling it here just
    # brings it forward so the check reads a database with its tables made.
    #
    # **It refuses rather than warns**, Paul's decision of 2026-09-14. A
    # pipeline that cannot write an extraction does nothing useful, and a
    # start-up warning is a line nobody reads: `check_git_status_on_startup()`
    # above has warned about a dirty tree on every start for weeks.
    #
    # Amendment 466, and the fault is written up in `schema.py` beside the
    # check itself.
    init_db()
    drift = schema_drift_message()
    if drift:
        logger.error(drift)
        return
    undeclared = undeclared_columns()
    if undeclared:
        # Never a refusal: nothing writes a column the schema does not declare.
        # Said out loud because it is what a hand-applied fix leaves behind
        # when the name typed at the prompt was not quite the declared one.
        logger.info(f"the database has columns the schema does not declare, "
                    f"which nothing writes and nothing reads: {undeclared}")

    # Part 1b: were the stored client folder paths filed under the templates the
    # firm's `client_folders` setting names now? D6 of
    # `2026-11-29_NOTE_client_folder_structure.md`. Refuses for Part 1a's reason
    # and in its shape: a pipeline whose stored paths point at nothing would
    # file new documents into one layout while every old path names another.
    # Only the four pipeline-owned folders are compared;
    # `worker/client_folders_guard.py` says why the other three never refuse.
    folders_refusal = client_folders_guard.check()
    if folders_refusal:
        logger.error(folders_refusal)
        return

    if not acquire_lock():
        logger.error("Exiting because another pipeline instance is active")
        return
    try:
        while True:
            try:
                process_once()
            except Exception as exc:
                logger.error(f"run failed: {exc}", exc_info=True)
            logger.info(f"sleeping {config.POLL_INTERVAL_SECONDS}s")
            time.sleep(config.POLL_INTERVAL_SECONDS)
    finally:
        release_lock()


if __name__ == "__main__":
    main()
