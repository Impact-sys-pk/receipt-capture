"""Shared extraction processing pipeline used by email intake, folder intake, and auto-retry.

Processes: extract → validate → duplicate-check → categorise → file → mark-filed.
All three call sites (email, folder, Part 1 retry) use this function to avoid code duplication.
"""

import json
import logging
import uuid
from pathlib import Path
from datetime import datetime, timezone

import config
from worker.database.repository import Repository
from worker.categorisation.engine import CategorisationEngine
from worker.capital import note_for, referral_for
from worker.categorisation.fallback import resolve_against_chart
from worker.client_copy import copy_for_published_receipt
from worker.filing import file_review, make_enriched_sidecar
from worker.publish import extra_for, publish_receipt
from worker.validation.rules import ValidationResult, validate

logger = logging.getLogger(__name__)


def report_validation_outcome(receipt_id, client_id, status, notes):
    """One `run.log` line for a receipt that did not reach `ok`. Returns the reason.

    **Paul's instruction, 2026-09-09: "I need a reason in the log."** An emailed
    receipt failed that morning and everything the two logs held about it said
    that it had failed and not one word said why: `run.log` had the OpenAI
    request and `Moved email uid=26 to INBOX.Failed Processing`, the event log
    had `extraction_status: failed`, and the reason, `missing gross_amount`,
    existed only in `extractions.validation_notes`. Reading it meant opening
    SQLite.

    **It returns the reason as well as logging it, deliberately.** The event log
    below wants the same string, and two builders of one string eventually
    disagree. Built once, so a search for `missing gross_amount` finds the
    process log, the event log and the database row.

    **The notes go in verbatim, joined the way `save_extraction()` joins them**,
    `", "`. `validate()`'s note strings are already written for a person and are
    the strings the row carries, and two wordings for one condition is how a
    search for the reason stops finding it.

    **`WARNING`, not `ERROR`.** A receipt that fails validation is an outcome
    this pipeline is designed to produce. `ERROR` is what `publish_receipt()`
    uses, and that is the pipeline failing to do its job.

    **`ok` logs nothing and returns None.** A warning on the ordinary case is
    noise and stops the line being read; None then leaves `review_reason` out of
    the event log entry altogether.

    Nothing reaching here has an empty `notes` today: `validate()` leaves the
    status `ok` unless it wrote a note, and both overrides in
    `process_extraction_result()` write one. The fallback string is there
    because a line reading `failed:` with nothing after the colon would be read
    as the reason.
    """
    if status == "ok":
        return None
    reason = ", ".join(notes or []) or "no reason recorded"
    logger.warning("receipt %s for client %s is %s: %s",
                   receipt_id, client_id, status, reason)
    return reason


def _comparable_ref(value):
    """One reading's reference number as it is compared against another's.

    **Surrounding whitespace stripped and lower-cased, and nothing else.**
    Paul's decision of 2026-09-10, option 1 of three: the wider option also
    ignored punctuation and internal spacing, and he ruled that out on the
    grounds that it starts guessing at what a supplier meant. So a hyphen, a
    space in the middle and a run of repeated characters are all still part of
    the reference number.

    **`.strip().lower()` is the treatment the supplier already gets**, in
    `find_by_transaction_loose()`, which is called with
    `case_insensitive=True`. Two readings of one document reaching this
    function have already matched on a case-insensitive supplier, so comparing
    the reference number case-sensitively was the inconsistency that let the
    duplicate through. `.lower()` rather than `.casefold()` for the same
    reason: it is what the supplier comparison does, and casefold changes a
    few characters beyond their case, which is the guessing Paul ruled out.

    **Returns the empty string wherever there is nothing to compare**: None, an
    empty string, and whitespace alone. ~~`_signals_differ()` reads this value
    for truth in an `and` guard, so all three cannot veto a match~~
    `_differing_refs()` reads this value for truth in an `and` guard, so none
    of the three is called a difference in the note, and a
    reference number that is three spaces is a reading that found none rather
    than one that distinguishes two transactions. **`_signals_differ()` was
    deleted on 2026-12-01, item 87**; see `_differing_times()` below.

    ~~`if not value: return None` and `or None` on the way out.~~ **Both
    dropped 2026-09-10 after a mutation survived.** `"   ".strip()` is already
    the empty string and already falsy, so `or None` could be removed with the
    whole suite still green, and a clause no test can distinguish is one this
    project does not keep. `(value or "")` is what handles None, so the
    early return went with it.

    **`str()` because the value need not be one.** `openai_vision.py` passes
    `parsed.get("receipt_ref_number")` straight out of the model's JSON, and
    the schema it asks for says "string or null" without enforcing it, so a
    receipt numbered `01303` can come back as the JSON number 1303. `.strip()`
    on an int raises `AttributeError`, and nothing between here and the intake
    loop catches one: ~~the `try` below covers the time parse only~~ nothing
    here is inside a `try`. The bare
    `!=` this replaced compared an int without complaint, so the coercion is
    what stops the fix introducing a crash the fault did not have. It changes
    type and not content, which is not the normalising Paul ruled out.

    **`value or ""` rather than a test against None**, so a falsy value keeps
    the behaviour the two `and` guards below already gave it.

    One normaliser, applied to both sides. Two builders of one comparable form
    eventually disagree, which is the reasoning
    `report_validation_outcome()` above carries for its reason string.
    """
    return str(value or "").strip().lower()


def _differing_refs(extraction, dup_extraction):
    """The two reference numbers as read, where both are present and differ.

    `(this reading's, the earlier receipt's)`, or None. **Item 35, Paul's
    decision of 2026-11-14: they go into the validation note** of a receipt
    flagged `possible_duplicate`, so a flagged row says why. They no longer
    decide anything.

    **`_comparable_ref()` still decides what counts as different**, Paul's
    ruling of 2026-09-10, so a difference of case or surrounding whitespace is
    not reported as one. The values themselves are given as read, because the
    note is for a person comparing them against the paper.
    """
    if not dup_extraction:
        return None
    new = getattr(extraction, 'receipt_ref_number', None)
    old = dup_extraction.get('receipt_ref_number')
    if _comparable_ref(new) and _comparable_ref(old) \
            and _comparable_ref(new) != _comparable_ref(old):
        return str(new).strip(), str(old).strip()
    return None


def _comparable_time(value):
    """One reading's receipt time as it is compared against another's. Item 87.

    `(hours, minutes)` where the value parses as `H:MM` or `HH:MM`, so `2:11`
    and ` 02:11 ` are one time; otherwise the stripped text, so a reading the
    model wrote another way is still compared as written. **The empty string
    wherever there is nothing to compare**, None, empty and whitespace alone,
    the same contract as `_comparable_ref()` above. `str()` for the same reason
    as there: the model's JSON is not enforced.
    """
    text = str(value if value is not None else "").strip()
    try:
        hours, minutes = text.split(":")
        return int(hours), int(minutes)
    except ValueError:
        return text


def _differing_times(extraction, dup_extraction):
    """The two receipt times as read, where both are present and differ.

    `(this reading's, the earlier receipt's)`, or None. **Item 87, Paul's
    decision of 2026-12-01: they go into the validation note** of a receipt
    flagged `possible_duplicate`, beside `_differing_refs()`'s reference
    numbers. They decide nothing.

    **No five-minute tolerance.** It existed to decide whether two purchases
    were one, and nothing is decided here any more, so a person comparing the
    readings against the paper is told of any difference.
    """
    if not dup_extraction:
        return None
    new = getattr(extraction, 'receipt_time', None)
    old = dup_extraction.get('receipt_time')
    if _comparable_time(new) != "" and _comparable_time(old) != "" \
            and _comparable_time(new) != _comparable_time(old):
        return str(new).strip(), str(old).strip()
    return None


# ## `_signals_differ()` is DELETED. Item 87, Paul's decision of 2026-12-01
#
# It was the last "distinguishing signal" between a receipt and an earlier one
# that matched on supplier, date and amount within the client, and it compared
# the receipt time alone after item 35: more than five minutes apart and the
# match was cleared, the receipt stayed `ok` and published, and nothing was
# logged. **On 2026-12-01 it cleared `3068602d` against `dc16f1ef`**, one Shell
# Recharge receipt with one reference number, `GB202600269248`, read once as
# 02:11 and once as 18:31. An overnight charging receipt prints a session
# start, a session end and a third time, and the model chose different fields.
# `2026-12-01_REPORT_claude_code_missed_possible_duplicate.md`.
#
# **The third duplicate a signal let through**: the RingGo reference by case
# on 2026-09-10, the Shell Co-op reference by field on 2026-11-14, item 35, and
# this. **The decision is item 35's, applied to the field it kept**: nothing
# vetoes, and both times go into the note through `_differing_times()` above.
# **The trade is the one Paul accepted then**: two genuine purchases matching on
# supplier, date and amount, two identical parking sessions say, now both reach
# review, and dismissing one costs a row, where a missed duplicate costs a
# double-counted expense in a client's books.
#
# Its docstring follows as it stood, struck, because the reasoning in it is the
# history of this check.
#
# ~~def _signals_differ(extraction, dup_receipt_id, repo) -> bool:~~
# ~~Check if extraction has distinguishing signals from a potential duplicate.~~
#
# ~~Compares receipt_ref_number and receipt_time.~~ ~~**Compares receipt_time
# only, from 2026-11-14.** Returns True if the times differ, allowing the
# same-amount receipt to be filed separately (not flagged as duplicate).~~
#
# ~~Returns True if:~~
# - ~~Both have different ref_numbers (both non-empty and differ, compared
#   through `_comparable_ref()` above)~~
# - ~~Both have different receipt times (both non-empty and differ by >5 min)~~
#
# ~~Returns False if:~~
# - ~~Neither field differs, or fields are missing, or signals match~~
#
# ## The reference-number veto is removed. Item 35, 2026-11-14
#
# **Paul's decision: remove the veto, ~~keep the receipt-time comparison~~
# (removed in its turn by item 87, 2026-12-01), and
# carry both reference numbers into the validation note**, which
# `_differing_refs()` above supplies. It returned True as soon as both
# readings carried a reference number and they differed, before this
# function reached the time. On 2026-11-14 two readings of one Shell receipt
# gave `16871102102` and `000013`, both real fields on it, the footer line
# and `Receipt no.`: the model chose different fields rather than disagreeing
# about one. The times were both 06:23 and the duplicate reached the books.
#
# **The second time this comparison let one through**, the RingGo receipt
# below being the first, and that fix narrowed the comparison without asking
# whether the field should veto at all. **The trade, accepted by Paul**: a
# `possible_duplicate` routes to review rather than refusing, so a false
# positive costs one row to dismiss and a false negative is a double-counted
# expense in a client's books.
#
# **The reference numbers were compared with a bare `!=` until 2026-09-10**,
# and a RingGo receipt sent twice, once as the PDF and once as a screen
# capture of that PDF, read as `LBCAMRL-2021-09-04-01303` and
# `LBcAMRL-2021-09-04-01303`. One character of case vetoed the match, so a
# real duplicate validated `ok`, published, reached the books and was copied
# into the client folder beside the first. Found by sub-step 10f.30's check 5
# on Paul's machine, and it is the first thing that check produced.
#
# ~~Its body read the earlier receipt's latest extraction, returned False where
# there was none, and then parsed both `receipt_time` values as HH:MM and
# returned True where they were more than 5 minutes apart. A missing or
# unparseable time returned False, so it flagged.~~


def _log_receipt(receipt_id, message_id, filename, action, firm_id, client_id=None, extraction_status=None,
                supplier_name=None, invoice_date=None, gross_amount=None, review_reason=None,
                duplicate_of=None, duplicate_reason=None, run_id=None, chart_outcome=None):
    """Log receipt processing event to audit trail.

    `chart_outcome` is what resolve_against_chart() did with the suggested code:
    "substituted" where the published fallback was used, "unusable" where the
    receipt lost its code, and omitted for the ordinary "in_chart". It is written
    only here and not in app.py's near-identical copy of this function, because
    app.py has no _log_receipt() call in scope of a categorisation. **The two
    copies are a pre-existing duplication and they already differ**: this one
    writes client_id whenever it has one, app.py's writes it only when the action
    is "created". Flagged 2026-09-05 and deliberately not repaired here.
    """
    entry = {
        "receipt_id": receipt_id,
        "message_id": message_id,
        "filename": filename,
        "action": action,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
    }
    if client_id:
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
    if chart_outcome:
        entry["chart_outcome"] = chart_outcome

    log_path = config.LOGS_DIR / f"receipt_events_{firm_id or config.UNATTRIBUTED_FIRM_ID}.ndjson"
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def raised_extraction(exc, engine: str):
    """The failed result and its note for an extraction that raised. 2026-11-15.

    Returns `(ExtractionResult, note)` for `process_extraction_result(...,
    raised_note=note)`. Every figure is None, because nothing was read.

    **`raw_response` is the provider's reply when the exception carries one**,
    an `ExtractionReplyError`, and the exception's message only when there was
    no reply. A stored message still reads as not usable to
    `stored_reply.reply_is_usable()`, and so does a reply the extractor could
    not use, so either way auto-retry leaves the receipt for review, Paul's
    decision of 2026-11-14.

    `note` is the exception's own `note` where it names the failure better, and
    otherwise `extraction error: <message>`, the wording these rows have
    always carried.
    """
    from worker.extraction.base import ExtractionResult

    reply = getattr(exc, "raw_response", None)
    note = getattr(exc, "note", None) or f"extraction error: {exc}"
    result = ExtractionResult(
        supplier_name=None, invoice_date=None,
        net_amount=None, vat_amount=None, gross_amount=None,
        currency=config.DEFAULT_CURRENCY,
        raw_response=reply if reply else str(exc),
        engine=engine,
    )
    return result, note


def process_extraction_result(
    receipt_id: str,
    extraction,
    file_path: Path,
    filename: str,
    firm_id: str,
    client_id: str,
    source: str,
    message_id: str,
    attachment_id: str = None,
    file_hash: str = None,
    asserted_values: dict = None,
    repo: Repository = None,
    categorisation_engine: CategorisationEngine = None,
    stats: dict = None,
    run_id: str = None,
    pipeline_version: str = None,
    raised_note: str = None,
    republish_reason: str = None,
    split_note: str = None,
    stated_note: str = None,
) -> tuple:
    """
    Shared extraction processing pipeline: validate → duplicate-check → categorise → file.

    **`republish_reason` is set only by `_change_to_receipt()` in `app.py`**,
    D26 extended, 2026-11-30: that receipt's id was published before as a
    document, so its item here is a republish and says the kind was changed.
    Every other caller leaves it None and keeps `publish_receipt()`'s WARNING.

    **`raised_note` is set only for an extraction that raised.** 2026-11-15,
    brief `PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md`.
    The receipt is then `failed` with that one note, `validate()` is not asked,
    and the event log keeps the word it has always written for a raised
    extraction, `extraction_failed`. Everything else is this function's
    ordinary non-`ok` path, **and what matters is the publish**: an arrival route's
    `except` used to write its own row and publish nothing, so such a receipt
    reached no screen. Build the `extraction` with `raised_extraction()`.

    Used by ALL three call sites:
    - Email intake (normal processing)
    - Folder intake (normal processing)
    - Part 1 auto-retry

    Returns: (final_status, filed_path_if_ok_or_none)

    **`split_note` is set only by `process_several_receipts()`**, item 92: the
    receipt is one of several read off one image. The note is added to its
    notes, and a receipt that would have been `ok` is `needs_review` instead,
    Paul's option R of amendment 662, so it reaches the Review queue rather
    than draining silently to the Receipts tab. Every other status keeps its
    own word and gains the note.

    **`stated_note` goes with `split_note` and only with it**: what the sender
    stated about the whole image, from `stated_for_whole_image()`, added after
    the split note and not in its place. Paul, 2026-12-19: "Keep as a note."

    `source` is one of the four words of sub-step 10d.40 and is the receipt's own,
    passed in by whichever caller wrote the row. It used to be worked out here as
    "email" if there is a message_id else "folder", which is a fifth and sixth
    word that existed only in the sidecar, so one receipt read `capture` in the
    database and `folder` on disk.

    Sub-steps 10d.16 and 10d.18. A receipt whose client cannot be resolved to a
    folder under Clients is a review item, whatever the extraction says about it.
    That gate is below, before the ok branch, and it is the reason this function
    can no longer reach `ok` with client_id = UNKNOWN.
    """
    if stats is None:
        stats = {}

    # Validate extraction. A raised one is failed by what raised, not by what
    # validate() would say about an all-null result, which is three "missing"
    # notes that would hide the cause.
    if raised_note is not None:
        validation = ValidationResult(status="failed", notes=[raised_note])
    else:
        validation = validate(extraction)

    duplicate_of = None

    # Semantic duplicate check (Part 2B gate)
    if validation.status == "ok":
        # 10f.19. Scoped to this receipt's client, which is amendment 107's
        # "same client". `client_id` is already this function's parameter and is
        # the value the receipt row was written with, so the check asks about
        # the same client the receipt belongs to rather than about everybody.
        dup = repo.find_by_transaction_loose(
            extraction.supplier_name,
            extraction.invoice_date,
            extraction.gross_amount,
            client_id=client_id,
            case_insensitive=True,
            amount_tolerance=0.01
        )
        # 10f.24. **`is_published()`, not `is_recorded_and_filed()`.** That
        # helper reads `filed_path`, which stage 4 turned into a question about
        # the firm's `client_copy_trigger`: the client folder copy is written on
        # a successful publish and only when that setting says `publish`, so on
        # `never` and on `post` no receipt ever has one and this check stopped
        # flagging anything at all. A `published` row is written whatever the
        # trigger and whatever the validation status, per amendment 293.
        #
        # **The helper is not widened, it is replaced here.** ~~Its three other
        # callers are the file-hash dedup in `app.py`~~ Its three other callers
        # were the file-hash dedup in `app.py`, which item 34 moved to
        # `find_blocker_by_hash()`, and the helper was deleted on 2026-11-14. The
        # reasoning that follows is amendment 303 and still holds by status:
        # `_move_inbox_pair_to_processed()` depends in terms on a `needs_review`
        # receipt NOT counting as filed, so a widened helper would make a file
        # an operator puts back by hand look like a duplicate. Amendment 303.
        # **And `is_discarded()`, from 2026-09-10.** Paul's decision, the third
        # of four: a discarded receipt no longer blocks a resend of the same
        # document. `publish_events` is append-only, so a receipt the operator
        # deleted from the books keeps its `published` row for ever and this
        # guard went on treating it as something worth duplicating. His case is
        # that the operator deletes a receipt, decides it was a mistake, and
        # sends the document again. `Repository._NOT_DISCARDED` says the same
        # thing inside the query above, and both are needed: that query narrows
        # and then takes `LIMIT 1`, so it would otherwise hand back a discarded
        # row while a live one existed.
        if dup and repo.is_published(dup) and not repo.is_discarded(dup):
            # ~~Check if distinguishing signals differ. (ref_number,
            # receipt_time) The receipt time only, from item 35 of
            # 2026-11-14; the reference numbers go into the note instead.
            # Only flag as possible_duplicate if signals do NOT distinguish
            # them~~ **No signal distinguishes them any more, item 87, Paul's
            # decision of 2026-12-01**: a match on supplier, date and amount
            # within the client is flagged whatever the two readings' times
            # say, and both reference numbers and both times go into the note.
            # `_signals_differ()` is deleted; the comment above
            # `_differing_times()` carries why.
            dup_extraction = repo.get_extraction_for_receipt(dup)
            notes = [f"matches {dup[:8]}... (supplier, date, amount)"]
            refs = _differing_refs(extraction, dup_extraction)
            if refs:
                notes.append(f"reference numbers differ: {refs[0]} on this "
                             f"reading, {refs[1]} on {dup[:8]}...")
            times = _differing_times(extraction, dup_extraction)
            if times:
                notes.append(f"receipt times differ: {times[0]} on this "
                             f"reading, {times[1]} on {dup[:8]}...")
            # ~~`validation._replace(status=...) if hasattr(validation,
            # '_replace') else type(validation)(...)`~~ Built directly,
            # 2026-11-14, Paul's decision. `validate()` returns a
            # `ValidationResult`, a dataclass with no `_replace`, so the
            # first arm never ran, and it passed no notes: anything that
            # reached it would have dropped the reference-number note.
            validation = ValidationResult(status="possible_duplicate", notes=notes)
            duplicate_of = dup

    # Item 92, option R of amendment 662. After the duplicate check, so a
    # record off a photograph can still be called a duplicate of an earlier
    # one, and before the extraction row is written, so the row and the
    # published item carry the same status and the same note.
    if split_note is not None:
        validation = ValidationResult(
            status="needs_review" if validation.status == "ok" else validation.status,
            notes=list(validation.notes or []) + [split_note]
            + ([stated_note] if stated_note else []),
        )

    # Save extraction (append-only)
    extraction_id = str(uuid.uuid4())
    repo.save_extraction(
        extraction_id=extraction_id,
        receipt_id=receipt_id,
        engine=extraction.engine,
        supplier_name=extraction.supplier_name,
        invoice_date=extraction.invoice_date,
        net_amount=extraction.net_amount,
        vat_amount=extraction.vat_amount,
        gross_amount=extraction.gross_amount,
        currency=extraction.currency,
        raw_response=extraction.raw_response,
        validation_status=validation.status,
        validation_notes=validation.notes,
        receipt_ref_number=getattr(extraction, 'receipt_ref_number', None),
        receipt_time=getattr(extraction, 'receipt_time', None),
        pipeline_version=pipeline_version,
        # What post-processing changed and why, e.g. an amount read as net that
        # was really the gross. Unrecorded until now, see design document 3.11.
        details=getattr(extraction, 'details', None),
        # The lines the model read. Step 10p added the column on 2026-09-12 and
        # this call never passed them, so it was NULL on every row. Paul's
        # decision, 2026-11-14.
        line_items=extraction.line_items,
    )

    filed_path = None
    review_path = None
    # What the chart check did, for the event log at the end. None on every path
    # that never categorises, which is every path but the ok one.
    chart_outcome = None
    # Step 10l. The categorisation, for the published item's
    # `category_unconfirmed` key. **None on every path that never categorises**,
    # which is the same set as `chart_outcome` above and for the same reason:
    # only the `ok` branch categorises, and `extra_for()` is called below both
    # branches. Without this the name would be unbound on the other one.
    categorisation = None
    # Sub-step 10bs.10, Paul's decision of 2026-11-13. The vendor key for a
    # receipt that is NOT categorised, set on the non-`ok` branch below. The
    # `ok` branch's key travels on `categorisation` instead, and `extra_for()`
    # refuses both at once, so exactly one of the two is ever set.
    uncategorised_vendor_key = None

    # 10d.16 and 10d.18. An unresolved client files nothing into Clients and the
    # item goes to Review, so a clean extraction for a client nobody can name is
    # a review item rather than an ok receipt filed into a guessed folder. This
    # is the only part of step 10d that reports to the operator.
    client_folder_name = (config.CLIENTS_BY_ID.get(client_id) or {}).get("client_folder_name")
    if validation.status == "ok" and (client_id == config.UNKNOWN_CLIENT_ID or not client_folder_name):
        reason = (
            "client could not be resolved"
            if client_id == config.UNKNOWN_CLIENT_ID
            else f"client {client_id} has no client_folder_name in the registry"
        )
        # ~~`type(validation)(...)`~~ The class by name, 2026-11-14, Paul's
        # decision. This line was correct, but `type(x)(...)` reads as though
        # it handles any type, and that disguise is what hid the arm above that
        # dropped `notes` for months.
        validation = ValidationResult(
            status="needs_review",
            notes=list(validation.notes or []) + [reason],
        )

    # Item 55, Paul's decisions of 2026-11-16, in his order. The categorise
    # call that follows used to open the `ok` branch below; it is lifted out
    # of it, unchanged, so that a capital item can still turn the receipt
    # into a review item before the branch is chosen. Does it look capital?
    # Is the gross at or above the threshold? Only if not is the expense
    # account layer 5 named used. A referral takes the review branch like
    # any other `needs_review`: nothing is categorised or saved, nothing is
    # copied into Clients, and it is never posted by the system.
    capital_item = None
    if validation.status == "ok":
        # Categorise first, then build the sidecar once with the result. This
        # used to build the payload with category=None and confidence="high" and
        # overwrite both keys afterwards, which made this a second writer of the
        # same format in all but name.
        client = config.CLIENTS_BY_ID.get(client_id) or {}
        categorisation = categorisation_engine.categorise(
            receipt_id=receipt_id,
            extraction_id=extraction_id,
            supplier_name=extraction.supplier_name,
            client_id=client_id,
            sector=client.get('sector', config.UNSPECIFIED_SECTOR),
            # The live path, and the only one of the five that can supply
            # line_items: `extraction` is the ExtractionResult still in hand.
            # The other four read a row back out of `extractions`, which has no
            # column for them.
            gross_amount=extraction.gross_amount,
            line_items=extraction.line_items,
        )
        capital_item = referral_for(categorisation, extraction.gross_amount, client_id)
        if capital_item is not None:
            validation = ValidationResult(
                status="needs_review",
                notes=list(validation.notes or []) + [note_for(capital_item)],
            )
            # Its expense account is not used, so it is not saved, checked
            # against the chart or published.
            categorisation = None

    # File based on validation outcome
    if validation.status == "ok":
        # The suggested code has to be one the client's chart holds, whichever
        # layer produced it. Substitutes the published fallback where there is
        # one and the chart has it, and otherwise leaves no code and sends the
        # receipt to Review. Runs before the code reaches either the
        # categorisations row or the sidecar, both of which are below.
        categorisation = resolve_against_chart(categorisation, repo=repo)
        # "in_chart" is the ordinary case and is left out of the event log; the
        # other two are what a reader of the log is looking for.
        if categorisation.chart_outcome in ("substituted", "unusable"):
            chart_outcome = categorisation.chart_outcome

        # Save categorisation
        cat_id = str(uuid.uuid4())
        repo.save_categorisation(
            categorisation_id=cat_id,
            receipt_id=receipt_id,
            extraction_id=extraction_id,
            client_id=client_id,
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

        # 10d.40. The sidecar used its own vocabulary, "email" or "folder", while
        # the database said "capture", so one receipt was two different words in
        # two places. Both now use the receipt's own source, which is one of the
        # four and nothing else.
        sidecar_payload = make_enriched_sidecar(
            receipt_id=receipt_id,
            source=source,
            client_id=client_id,
            client_name=client.get('client_name', ''),
            capture_date=datetime.now(timezone.utc).isoformat(),
            invoice_date=extraction.invoice_date,
            supplier=extraction.supplier_name,
            net=extraction.net_amount,
            vat=extraction.vat_amount,
            gross=extraction.gross_amount,
            currency=extraction.currency,
            category_code=categorisation.suggested_code,
            category_name=categorisation.suggested_name,
            confidence=categorisation.confidence,
            validation_status="ok",
            asserted=asserted_values,
            original_filename=filename,
        )

        # **Nothing is written into `Clients\` here any more.** Sub-step
        # 10f.13, and amendment 73 decided it on 2026-07-30. The copy is
        # written on a successful publish, below and for every route, by
        # `worker\client_copy.py`. `client_folder_name` is still read above,
        # because the gate of 10d.16 and 10d.18 turns a receipt whose client
        # cannot be named into a review item and that is unchanged.
        repo.update_receipt_status(receipt_id, "ok")

        stats['extractions_succeeded'] = stats.get('extractions_succeeded', 0) + 1

    else:  # failed, needs_review, possible_duplicate
        # The key this receipt's supplier name is on, for the published item
        # only. Sub-step 10bs.10, flag 5.1 of
        # `2026-11-13_REPORT_claude_code_vendor_key_on_item.md`: a receipt that
        # arrived for review is the one the operator is editing when the
        # Remember tick is offered, and without this its item said `null`.
        # **Nothing is categorised and nothing is written**: `vendor_key_for()`
        # is a pure function of the name and the alias table. None for a
        # receipt with no supplier name, which publishes as `null`.
        uncategorised_vendor_key = categorisation_engine.vendor_key_for(
            extraction.supplier_name)

        # Build sidecar with confidence="none"
        sidecar_payload = make_enriched_sidecar(
            receipt_id=receipt_id,
            source=source,
            client_id=client_id,
            client_name=(config.CLIENTS_BY_ID.get(client_id) or {}).get('client_name', ''),
            capture_date=datetime.now(timezone.utc).isoformat(),
            invoice_date=extraction.invoice_date,
            supplier=extraction.supplier_name,
            net=extraction.net_amount,
            vat=extraction.vat_amount,
            gross=extraction.gross_amount,
            currency=extraction.currency,
            # Nothing is categorised on this path: the receipt is not filed.
            # `confidence` is "none" and not "low" because there is no category
            # to be confident about. "none" is what the engine itself writes
            # when it produces no code, at engine.py:268, :279 and :379.
            # Corrected 2026-09-06: this said "low", which is also what a fuzzy
            # match under 0.80 and every layer 5 answer say, so one word carried
            # three unrelated meanings.
            category_code=None,
            category_name=None,
            confidence="none",
            validation_status=validation.status,
            asserted=asserted_values,
            original_filename=filename,
        )

        # File to Review folder. 10d.54: keyed on client_id.
        review_path, sidecar_path = file_review(
            file_path,
            client_id,
            filename,
            validation.status,
            validation.notes,
            sidecar_payload
        )

        repo.update_receipt_status(receipt_id, validation.status)

        if validation.status == "possible_duplicate":
            repo.set_duplicate_of(receipt_id, duplicate_of)
            stats['possible_duplicates_found'] = stats.get('possible_duplicates_found', 0) + 1
        elif validation.status == "failed":
            stats['extraction_failures'] = stats.get('extraction_failures', 0) + 1
        else:  # needs_review
            stats['review_flags_issued'] = stats.get('review_flags_issued', 0) + 1

    # Publish to IntelliBooks. Sub-step 10f.36, widened by amendment 293.
    #
    # **One call site, here rather than at the four in app.py**, because every
    # arrival route ends in this function and the three that produce a receipt
    # should all publish the same way.
    #
    # **Every validation status, changed 2026-09-09.** ~~Only `ok` reaches this
    # line.~~ It sat inside the `ok` branch above, so nothing a review queue
    # cares about ever published, and sub-step 10f.15 stops Desktop reading
    # `Intellibills\Review\`. `failed`, `needs_review` and `possible_duplicate`
    # have to reach Desktop through the inbox or they reach it nowhere. The item
    # says which it is: `validation_status` was already one of the sidecar's
    # keys, and `extra_for()` adds the notes and the id it duplicates.
    #
    # **Not wrapped in a try, deliberately.** `publish_receipt()` swallows its
    # own failures and records them, so the guarantee lives in one place rather
    # than depending on each caller.
    #
    # `file_path` is the copy in the document store, which is the archive of
    # record per 18.2a, so the bytes in the item are the bytes that arrived.
    published = publish_receipt(
        repo, receipt_id, sidecar_payload, file_path,
        # `categorisation` is step 10l's, and it is None on every path but the
        # `ok` one: nothing else categorises, so nothing else has a category
        # that could be unconfirmed. Such an item is held by its
        # `validation_status` instead.
        extra=extra_for(validation.notes, duplicate_of,
                        categorisation=categorisation,
                        vendor_key=uncategorised_vendor_key,
                        # The ExtractionResult still in hand, on both branches.
                        # Only the count is published. Paul's decision,
                        # 2026-11-14.
                        line_items=extraction.line_items,
                        # Item 55. None, published as null, on every
                        # receipt that was not referred.
                        capital_item=capital_item),
        # D26 extended, 2026-11-30. None on every route but a document made a
        # receipt by a change of kind, so every other republish keeps the
        # auto-retry WARNING word for word.
        republish_reason=republish_reason,
    )

    # The copy into the firm's client folder, on a successful publish and on
    # nothing else. Sub-steps 10f.11 and 10f.12: this is what replaced the write
    # `file_receipt()` used to do on arrival, and the trigger, the one-copy rule
    # and the missing-folder-name refusal all live in the one function rather
    # than at each of its three call sites.
    #
    # **`filed_path` is read rather than assumed NULL.** The auto-retry path
    # calls this function again for a receipt that already exists, and a
    # receipt that has already been copied must not be copied twice.
    filed_path = None
    if published:
        filed_path = copy_for_published_receipt(
            repo,
            receipt_id=receipt_id,
            client_id=client_id,
            source_file=file_path,
            invoice_date=(extraction.invoice_date
                          or datetime.now(timezone.utc).date().isoformat()),
            supplier=extraction.supplier_name or "unknown",
            gross=extraction.gross_amount if extraction.gross_amount is not None else 0.0,
            validation_status=validation.status,
            filed_path=repo.get_filed_path(receipt_id),
        )

    # Mark email attachment as processed (email-only dedup, must happen for ALL outcomes)
    # Sub-step 10d.32, corrected 2026-09-03. firm_id was omitted here, so it took
    # mark_processed()'s None default on the one call site an emailed receipt takes
    # when extraction succeeds. The three call sites in app.py all pass it, and they
    # are the duplicate and failure paths, so the column was populated for everything
    # except the normal case. Found by reading the row after the first emailed receipt
    # of 2026-09-03: firm_id NULL against a receipt whose own row said FIRM001.
    # It is in scope here and _log_receipt() ten lines below already uses it.
    # It stays whatever the caller resolved, including None: a firm this path could not
    # resolve is recorded as unresolved rather than invented, per 10d.19.
    if message_id and attachment_id and file_hash:
        repo.mark_processed(message_id, attachment_id, file_hash, receipt_id, firm_id)

    # Why this receipt did not reach `ok`, in run.log as well as in the event
    # log and the database. Paul's instruction, 2026-09-09.
    #
    # **Here rather than in either filing branch above**, because the status is
    # overridden twice after `validate()` returns, by the semantic duplicate
    # check and by the unresolved-client gate of 10d.16 and 10d.18, so this is
    # the first point at which it is final. A line written from `validate()`'s
    # own answer would call a receipt the gate sent to Review `ok`.
    #
    # **One call, feeding both logs**, so the reason in `run.log` and the
    # reason in the event log cannot come to differ.
    review_reason = report_validation_outcome(
        receipt_id, client_id, validation.status, validation.notes)

    # Log
    _log_receipt(
        receipt_id,
        message_id or f"folder:{filename}",
        filename,
        # The word each kind of attempt has always written: the event log is
        # append-only, so a raised extraction keeps `extraction_failed`.
        "extraction_failed" if raised_note is not None else "extracted",
        firm_id=firm_id,
        client_id=client_id,
        extraction_status=validation.status,
        supplier_name=extraction.supplier_name,
        invoice_date=extraction.invoice_date,
        gross_amount=extraction.gross_amount,
        review_reason=review_reason,
        duplicate_of=duplicate_of,
        run_id=run_id,
        chart_outcome=chart_outcome,
    )

    return (validation.status, filed_path or review_path)


#: The figures a sidecar may state, and the word each is named by in the note.
#: `client_id` is deliberately absent: see `stated_for_whole_image()`.
_STATED_FIGURES = (
    ("supplier_name", "supplier"),
    ("invoice_date", "date"),
    ("net_amount", "net"),
    ("vat_amount", "VAT"),
    ("gross_amount", "gross"),
)


def stated_for_whole_image(asserted_values) -> str | None:
    """What the sender stated about a photograph that split, as a note. Or None.

    Paul, 2026-12-19, of one set of figures carried onto four records as data:
    "What the hell would I want with 4 different receipts having the same
    data?", then "Keep as a note." Brief
    `PROMPT_claude_code_2026-12-19_empty_reply_note.md` part 2.

    **`client_id` is not recited.** It is about the image rather than any one
    receipt, which is exactly why it is right on every record: each split
    record already carries the photograph's client, copied off record 1 by
    `process_several_receipts()`. Reciting it would state a fact the record
    already holds as data, and correctly.

    None when no figure was sent, which is usual: the Receipt Inbox route puts
    `client_id` into `asserted_values` whenever the sidecar has one, so the dict
    is rarely empty even when nothing was stated.
    """
    if not asserted_values:
        return None
    stated = []
    for key, word in _STATED_FIGURES:
        value = asserted_values.get(key)
        if value is None or value == "":
            continue
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            value = f"{value:.2f}"
        stated.append(f"{word} {value}")
    if not stated:
        return None
    return (f"the sender stated {', '.join(stated)} for the whole image, "
            f"not for this receipt")


def process_several_receipts(several, *, receipt_id: str, engine_name: str,
                             repo: Repository, **arguments) -> list:
    """One record per receipt read off one image. Item 92, amendment 662.

    Paul, 2026-12-19: "I want 4 records from a 4 receipt photograph, 3 records
    from a 3 receipt photograph, 2 records from a 2 receipt photograph, 8
    records from an 8 receipt photograph". `several` is the
    `SeveralReceipts` the extractor raised; `arguments` are the ones the
    route would have given `process_extraction_result()` for the one receipt,
    less `receipt_id`, `extraction` and `repo`.

    **Record 1 is the row the route already wrote before extracting.**
    Records 2 to N are new `receipts` rows, each with its own id, copying
    everything else off record 1: the same archive path, the same file hash,
    the same message, client, firm and source. Decision 2 of amendment 662,
    option (a): **one archive file, N rows.** No column links them, decision
    4: the shared `file_path` and `file_hash` are the link, and the note
    carries the count.

    **Each record is read, post-processed and validated on its own**, through
    `process_extraction_result()`, so one can pass while another fails. An
    entry the extractor could not read is its own `failed` record, through
    `raised_extraction()`, with the whole reply stored. **Every record carries
    `split_note()`, and none is `ok`**, option R.

    **Work belonging to the image is done once**, by record 1: the email's
    `attachment_id` and `file_hash` are passed on record 1 only, so the
    attachment is marked processed once and against record 1. The route
    moves the email or the inbox pair once, after this returns, as it always
    has.

    **One record that raises does not take the others down.** It is handled
    as the routes handle a raise: failed through `raised_extraction()` if it
    had not yet written its extraction row, and left as written otherwise.

    **Figures sent with the photograph are a note, not data, on every record,
    record 1 included.** Paul, 2026-12-19: "Keep as a note." They describe the
    image, not any one receipt on it, so `asserted_values` is passed to no
    record and `stated_for_whole_image()` puts them beside the split note.

    Returns the statuses, in order, for the route to rank.
    """
    from worker.extraction.base import split_note

    stated = stated_for_whole_image(arguments.get("asserted_values"))
    arguments = dict(arguments, asserted_values=None)

    first = repo.get_receipt(receipt_id)
    count = len(several.readings)
    logger.info(f"{receipt_id[:8]}... holds {count} receipts off one image; "
                f"recording one receipt each, all for Review")
    stats = arguments.get("stats")
    statuses = []
    for position, reading in enumerate(several.readings, start=1):
        if position == 1:
            record_id = receipt_id
            per_record = dict(arguments)
        else:
            record_id = str(uuid.uuid4())
            repo.save_receipt(
                receipt_id=record_id,
                message_id=first["message_id"],
                email_subject=first["email_subject"],
                email_from=first["email_from"],
                email_received_at=first["email_received_at"],
                filename=first["filename"],
                file_path=first["file_path"],
                file_hash=first["file_hash"],
                firm_id=first["firm_id"],
                client_id=first["client_id"],
                source=first["source"],
            )
            if stats is not None:
                stats["receipts_created"] = stats.get("receipts_created", 0) + 1
            _log_receipt(record_id, first["message_id"], first["filename"], "created",
                         firm_id=first["firm_id"], client_id=first["client_id"],
                         run_id=arguments.get("run_id"))
            # Once per image: record 1 marks the attachment processed.
            per_record = dict(arguments, attachment_id=None, file_hash=None)
        note = split_note(position, count)
        try:
            if isinstance(reading, Exception):
                failed, raised = raised_extraction(reading, engine_name)
                status, _filed = process_extraction_result(
                    receipt_id=record_id, extraction=failed, repo=repo,
                    raised_note=raised, split_note=note, stated_note=stated,
                    **per_record)
            else:
                status, _filed = process_extraction_result(
                    receipt_id=record_id, extraction=reading, repo=repo,
                    split_note=note, stated_note=stated,
                    **per_record)
        except Exception as exc:
            logger.error(f"receipt {position} of {count} off one image, "
                         f"{record_id[:8]}..., raised: {exc}", exc_info=True)
            if repo.get_extraction_for_receipt(record_id) is None:
                failed, raised = raised_extraction(exc, engine_name)
                status, _filed = process_extraction_result(
                    receipt_id=record_id, extraction=failed, repo=repo,
                    raised_note=raised, split_note=note, stated_note=stated,
                    **per_record)
            else:
                status = repo.get_receipt(record_id)["status"]
        statuses.append(status)
    return statuses
