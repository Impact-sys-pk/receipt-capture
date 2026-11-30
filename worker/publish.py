"""Publishing a receipt to IntelliBooks: one JSON file per receipt.

**Stage 1 piece 3 of step 10f. Sub-steps 10f.2, 10f.4 to 10f.7 and 10f.36.**

Until now IntelliBooks pulled a receipt out of the client folder, scanning
`Clients\\{client}\\IntelliBooks\\Receipts\\` for a filed document and its
sidecar. Design document 18.3 reverses that: Intellibills pushes, into one
folder that IntelliBooks owns, and the client identity travels inside the item
rather than in the path to it, per 10f.4 and 10f.5.

**Stage 1 is additive.** The write into `Clients\\` continues unchanged and is
still what IntelliBooks reads. Desktop does not drain this folder until stage 2,
so for now the folder fills and nothing reads it, and the worst outcome of a
defect here is a file nobody opens.

**The item's shape is the enriched sidecar's, plus the document.** Amendment
283, confirmed by 285: `parseSidecar()` in `IntelliBooks-Desktop-v3.html` takes
`out.id` from `data.receipt_id` and `books.receipts` is keyed on it, so an item
carrying the sidecar's keys produces the same id as the same receipt arriving
the old way, and Desktop already skips a receipt it holds. A new shape would
have made one receipt into two.

**`make_enriched_sidecar()` is frozen by 18.2b and is not touched here.** This
module takes the payload it built and adds to a copy of it.
"""

import json
import logging
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import config
from worker import london_time

logger = logging.getLogger(__name__)


class PublishError(Exception):
    """Publishing this receipt cannot proceed, and the receipt is unaffected.

    Raised for a condition that is about the item rather than about the file
    system, so it can be told apart from an OSError when the outcome is
    recorded. Either way the receipt keeps its status: the filing route is
    still live and is what IntelliBooks reads today.
    """


#: Where the document is, and what it is. **Two keys added to the sidecar's
#: own, and their names are part of the contract with Intellibills' front end**,
#: which is written by a session that cannot see this file. They are constants
#: here for `CLIENT_TOP_FOLDER_FIELD`'s reason: a rename that goes half done
#: makes two products that silently stop meeting.
#:
#: ~~`IMAGE_KEY = "image_base64"`, the document base64-encoded.~~ **Removed
#: 2026-09-15, section 20.6 items 1 and 2.** The item carried the picture and
#: now carries the document's address in the archive; the front end reads the
#: file itself. `Intellibills\\Documents\\` sits under the practice root and the
#: front end already holds a folder handle there, so no new permission is
#: involved. Superseded name kept rather than deleted, because the other end of
#: this contract is a separate product and somebody will look for it.
ARCHIVE_PATH_KEY = "archive_path"

#: **Stays, and that is a decision rather than an oversight.** Section 20.6
#: item 4: the front end uses it to tell a picture from a PDF, which it has to
#: do before it decides how to render. Only the bytes go.
MEDIA_TYPE_KEY = "image_media_type"

#: What each accepted document is, keyed by extension.
#:
#: **Deliberately not `mimetypes.guess_type()`**, which reads the registry on
#: Windows, so the answer would depend on what is installed on the machine and
#: two installations could publish one receipt with two different media types.
#:
#: The keys are `worker.storage.store.SUPPORTED_EXTENSIONS`, which is what the
#: pipeline lets in, and `tests/test_publish_item.py` compares the two sets so
#: neither can gain a member the other lacks. Note `.tiff` and no `.tif`, which
#: is `store.py`'s list rather than a choice made here.
MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".tiff": "image/tiff",
    ".bmp": "image/bmp",
}

#: What validation said about this receipt, and the id it duplicates. **Two more
#: keys whose names are part of the contract with IntelliBooks Desktop**, added
#: 2026-09-09 by amendment 293, which widened publishing from `ok` to every
#: validation status. Desktop routes on `validation_status`, which the sidecar
#: already carried; these two are what a review-queue entry needs beyond it.
#:
#: **`validation_notes` carries the LIST, not the joined string.** The database
#: joins the notes with `", "` in `save_extraction()`, and the gross-mismatch
#: note contains `", "` itself, so a joined string cannot be split back into
#: notes. JSON has lists; the item uses one. `ok` carries an empty list rather
#: than no key, so a reader never has to tell "no notes" from "an old item".
#:
#: **`duplicate_of` is present only where there is one**, which is the same
#: shape `_log_receipt()` uses for its optional keys and keeps a null out of
#: every other item.
NOTES_KEY = "validation_notes"
DUPLICATE_OF_KEY = "duplicate_of"

#: Whether the category on this item is a machine's answer nobody has
#: confirmed. **Step 10l, amendments 237, 330 and 331.** A fifth key whose name
#: is part of the contract with IntelliBooks Desktop, and the one amendment 330
#: deliberately left unnamed because the session that wrote it had not read this
#: file.
#:
#: **Why not `category_needs_review`.** Desktop already compares a string
#: against `"needs_review"` as a **validation status**, at line 3184 of
#: `IntelliBooks-Desktop-v3.html`. Two keys one word apart meaning two different
#: things is the `postTxn()` and `postReceiptToCashbook()` trap `CLAUDE.md`
#: names. This wording also matches amendment 330's screen pill exactly,
#: `Category unconfirmed`, so the key, the pill and the reason line are one
#: phrase.
#:
#: **Why the positive sense rather than `category_confirmed`.** A missing key
#: must not hold a receipt that is fine, which is the rule `drainInbox()`
#: already follows for a blank `validation_status`. In JavaScript `undefined`
#: is falsy, so an absent `category_unconfirmed` reads as "not held" with no
#: special case in the reader. An absent `category_confirmed` would read as
#: "not confirmed" and would hold every item written before the key existed.
#:
#: **It travels on every item**, for `NOTES_KEY`'s reason rather than
#: `DUPLICATE_OF_KEY`'s: a reader must never have to tell "not held" from "an
#: item written before this key existed". Both read as not held, so an absent
#: key is safe either way, and a stated `false` is a positive answer.
#:
#: **The value is a JSON boolean and that matters.** `1 === true` is false in
#: JavaScript, so a reader testing identity would never hold an item carrying a
#: number. ~~The database column is 0 or 1 ... `category_is_unconfirmed()` below
#: coerces.~~ **Corrected 2026-09-12 with amendment 333**, which stopped that
#: function reading the column at all: it now tests membership of a frozenset,
#: which already yields a `bool`, so there is nothing left to coerce and the
#: sentence described code that no longer exists.
CATEGORY_UNCONFIRMED_KEY = "category_unconfirmed"

#: The vendor key the engine computed for this receipt's supplier name. **Sub-step
#: 10bs.10, amendment 555, Paul's decision of 2026-11-13.** A sixth key whose name
#: is part of the contract with IntelliBooks Desktop, and the one that lets the
#: reader of `Intellibills\\Supplier Mappings\\{client_id}-mappings.json` say,
#: at the Remember tick, which other names already sit on this receipt's key.
#: Desktop does not compute the key itself: that would put
#: `normalise_description()` and `extract_vendor_key()` in two products in two
#: languages, which is the option Paul refused.
#:
#: **Spelt as `config.MAPPING_VENDOR_KEY_FIELD` is**, so the item and the
#: mappings file use one word for one thing. The join is on the values; the
#: matching names are for the person writing the reader.
#:
#: **Three states, and the reader can tell all three apart.** A string is the
#: key. `null` is the pipeline saying there is none: the receipt has no
#: supplier name, or its name normalised to nothing. ~~the receipt was never
#: categorised, which is every receipt that is not `ok`~~ **Struck the same
#: day, Paul's decision of 2026-11-13: a receipt that arrives for review is the
#: one the operator is most likely to be editing at the tick, so it carries the
#: key its name is on.** `process_extraction_result()` works that out with
#: `vendor_key_for()` on its non-`ok` branch, which categorises nothing and
#: writes nothing. **Absent** is an item written before this key
#: existed. So this travels on every item, for `NOTES_KEY`'s reason, and "no
#: key" is a stated `null` rather than a missing key, which is
#: `DUPLICATE_OF_KEY`'s shape and the wrong one here: `=== null` and
#: `=== undefined` are different questions in JavaScript and the reader may
#: need both.
#:
#: **An empty string is never published.** It is falsy like `null` but is a
#: string, so a reader testing `typeof` would take it for a key. The engine
#: does not produce one today, `vendor_key_for()` returns None instead; the
#: coercion in `extra_for()` makes that a property of the item rather than of
#: the engine. This is the care `CATEGORY_UNCONFIRMED_KEY`'s comment asks for
#: where a truthiness test meets another language.
#:
#: **It is the key at the moment of publishing.** Nothing republishes an item
#: when the operator corrects the supplier name, so after a correction the key
#: the pipeline would now compute can differ from the one on the item.
VENDOR_KEY_KEY = "vendor_key"

#: How many line items the extraction that produced this item holds. Paul's
#: decision of 2026-11-14. **A count only: the lines themselves are not
#: published.**
#:
#: **A number, or `null` where there are none.** Never `0`: `worker\\line_items.py`
#: gives "no item lines" one representation, `None`, in the column and in
#: `ExtractionResult.line_items`, and the item keeps that rather than adding a
#: second. On every item, the review branch included, for `VENDOR_KEY_KEY`'s
#: reason: a stated `null` is a different answer from an absent key, which is
#: an item written before this existed.
#:
#: **Taken from the extraction the publisher already has**, never re-read from
#: the document. The poll holds the `ExtractionResult` that produced the item;
#: the recovery sweep reads the stored `extractions.line_items` back.
LINE_ITEM_COUNT_KEY = "line_item_count"

#: A capital item referred to Paul. Outstanding item 55, his decisions of
#: 2026-11-16, and the field the Receipts screen in IntelliBooks Desktop is
#: built against, so its name and shape are stated here once.
#:
#: **An object where the receipt was referred, and `null` on every other
#: item**, for `VENDOR_KEY_KEY`'s reason: a stated null is a different answer
#: from an absent key, which is an item written before this existed.
#:
#: The object is `{"gross": <number or null>, "threshold": <number or
#: null>}`: what was compared, and with what. `threshold` is null where no
#: threshold was set for the client or the firm, which refers too. A referred
#: item is also `validation_status` `needs_review`, so Desktop holds it, and
#: its notes carry one beginning "capital item". See `worker/capital.py`.
CAPITAL_ITEM_KEY = "capital_item"

#: Every key a published item carries that the sidecar does not, in one place.
#:
#: **Added 2026-09-11 because adding the fifth broke a test that had the four
#: written out by hand.** `tests/test_sidecar_category_keys.py` compares the
#: sidecar's own keys across four call sites and reads two of them out of a
#: published item, so it has to subtract the item's own keys first. It listed
#: them, and a list in a test of what a module adds goes stale the moment the
#: module adds one.
#:
#: It is a statement about this module's own output, so it belongs here, and a
#: sixth key added below without joining it fails that comparison rather than
#: passing it.
ITEM_ONLY_KEYS = (
    ARCHIVE_PATH_KEY,
    MEDIA_TYPE_KEY,
    NOTES_KEY,
    DUPLICATE_OF_KEY,
    CATEGORY_UNCONFIRMED_KEY,
    VENDOR_KEY_KEY,
    LINE_ITEM_COUNT_KEY,
    CAPITAL_ITEM_KEY,
)

#: The two outcomes a `publish_events` row can carry, sub-step 10f.36. The
#: third state is no row at all, which is why neither word is "not attempted".
PUBLISHED = "published"
FAILED = "failed"

#: The suffix a part-written item carries. **It must not end in `.json`**: the
#: whole point of renaming into place is that a reader globbing the folder
#: cannot see a half-written file, and a temporary name ending in `.json` would
#: hand it one.
PARTIAL_SUFFIX = ".part"


def media_type_for(filename) -> str:
    """What this document is, off its extension.

    Raises `PublishError` for anything not in the table rather than guessing.
    A wrong media type is worse than a refusal: Desktop would render it and
    show a broken document with no explanation, while a refusal is recorded as
    a failed publish that somebody can read.
    """
    extension = Path(str(filename)).suffix.lower()
    try:
        return MEDIA_TYPES[extension]
    except KeyError:
        raise PublishError(
            f"no media type for {extension!r} (from {filename!r}), so the item "
            f"cannot say what it carries. Known: {', '.join(sorted(MEDIA_TYPES))}. "
            f"worker/storage/store.py's SUPPORTED_EXTENSIONS is what the "
            f"pipeline accepts, and the two lists are compared by "
            f"tests/test_publish_item.py, so a document reaching here with "
            f"another extension got in somewhere else."
        ) from None


def archive_address(document: Path) -> str:
    """The document's address, relative to the practice root, with backslashes.

    **Section 20.6 item 3, and the reason is that these records outlive this
    machine.** `save_file()` in `worker/storage/store.py` returns an absolute
    path and `receipts.file_path` stores it absolute, so the conversion belongs
    here, where the address is written. The stored form is
    `Intellibills\\Documents\\{client_id}\\{year}\\{month}\\{receipt_id}_{filename}`
    and carries no drive letter and no user profile, which is what lets the same
    record work on Paul's machine and on a subcontractor's Azure Virtual
    Desktop.

    **Backslashes, joined rather than taken from `str()`.** `str(Path)` gives
    backslashes on Windows and forward slashes anywhere else, and the form is
    part of a contract with another product rather than a property of the host.
    `resolve_practice_path()` in `worker/resolution/service.py` is what turns
    the value back into a file, and it states the same rule.

    **A document outside the practice root is refused rather than written
    absolute.** It has no address that would work on another machine, and
    falling back to the absolute path would put the drive letter and the user
    profile into the record silently, which is the one thing item 3 forbids.
    **This is a guard rather than a behaviour change**: the single production
    call site is handed `receipts.file_path`, which `save_file()` wrote under
    `config.FILES_DIR`, itself under the practice root.

    `config.PRACTICE_ROOT` is read at call time rather than bound at import, so
    a test that points it somewhere is followed.
    """
    document = Path(document)
    try:
        relative = document.relative_to(config.PRACTICE_ROOT)
    except ValueError:
        raise PublishError(
            f"the document at {document} is not under the practice root "
            f"{config.PRACTICE_ROOT}, so it has no address that would work on "
            f"another machine. Every document the pipeline archives is under "
            f"config.FILES_DIR; one that is not got there another way."
        ) from None
    return "\\".join(relative.parts)


def build_item(sidecar: dict, document: Path, extra: dict = None) -> dict:
    """The published item: the sidecar's keys, plus `extra`, plus the document.

    `sidecar` is exactly what `make_enriched_sidecar()` returned and is copied
    rather than added to. ~~It is the same dict the filing route writes into the
    client folder, so putting two keys into it in place would change that file
    as well.~~ **Corrected 2026-09-09 by stage 4: the filing route no longer
    writes a sidecar into the client folder at all, per 18.2b's image-only
    rule.** The copy is still the right thing to do, for the reason below it:
    `process_extraction_result()` hands the same dict to `file_review()` as its
    `extracted_values`, so adding keys in place would change the Review file.

    `extra` is merged **before** the address and the media type, so those two
    always win. A caller passing `archive_path` would otherwise point the front
    end at a file of its choosing while the item said it carried a PDF.

    ## The item carries the address and not the picture. 2026-09-15

    **Section 20.6 items 1 to 5, Paul's decisions of 2026-09-15.** It read the
    document's bytes and put them on the item base64-encoded. It now puts the
    document's address in the archive, and Intellibills' front end reads the
    file itself: `Intellibills\\Documents\\` sits under the practice root and the
    front end already holds a folder handle there, so no new permission is
    involved.

    **The existence check is explicit because the byte read was doing it.** A
    missing document raised here, `publish_receipt()` swallowed it and wrote a
    `publish_events` row naming the reason, and that behaviour does not change.
    Without a check of its own there would be nothing stopping an item
    publishing an address that points at nothing, which is worse than the
    failure it replaced: a failed publish is recorded and a dangling address is
    not noticed until somebody clicks it.
    """
    document = Path(document)
    if not document.is_file():
        raise PublishError(
            f"the document for this receipt is not in the archive at "
            f"{document}, so the item would carry an address pointing at "
            f"nothing. The receipt itself is unaffected."
        )
    item = dict(sidecar)
    if extra:
        item.update(extra)
    item[MEDIA_TYPE_KEY] = media_type_for(document.name)
    item[ARCHIVE_PATH_KEY] = archive_address(document)
    return item


def write_item(directory: Path, receipt_id: str, item: dict) -> Path:
    """Write `{receipt_id}.json` into `directory`, temporary name first.

    Sub-step 10f.7. The item is written under a name in the same folder, forced
    to disk, and then renamed. **Same folder** because a rename is only atomic
    within one volume, and the destination is in OneDrive while the temporary
    directory is not.

    `os.replace()` rather than `Path.rename()`: on Windows a rename over an
    existing file raises, and republishing one receipt has to land on one file
    rather than fail.

    The temporary name carries a uuid, so two attempts at one receipt cannot
    write over each other's part file. Nothing today makes two at once; it
    costs one call to make that true rather than to rely on it.
    """
    directory = Path(directory)
    final = directory / f"{receipt_id}.json"
    partial = directory / f"{receipt_id}.{uuid.uuid4().hex}{PARTIAL_SUFFIX}"
    try:
        # `ensure_ascii=True`, so the file on disk is pure ASCII and cannot be
        # mangled by a reader that guesses the encoding. It crosses to a product
        # written by a session that cannot see this one, and a supplier name
        # coming out wrong there is a defect nobody would report. It costs a few
        # bytes per accented character, against an item that is now a few
        # hundred bytes rather than a base64 document. ~~against a base64
        # document~~ **Struck 2026-09-15: the picture left the item, so the
        # comparison it made no longer exists. The reasoning above is
        # unaffected and is why this stays.**
        text = json.dumps(item, ensure_ascii=True)
        with open(partial, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(partial, final)
    except BaseException:
        # The part file is the thing this function must not leave behind. It is
        # removed on any failure, including one that is not an Exception, and a
        # failure to remove it is not allowed to replace the real error.
        try:
            partial.unlink()
        except OSError:
            logger.warning("could not remove the part file %s", partial)
        raise
    return final


#: The `match_source` values where a MACHINE chose which account this is.
#: **Amendment 333, Paul's decision of 2026-09-12, which amends his own of
#: 2026-09-11.** These three hold; `rule`, `client`, `firm` and `unmatched` do
#: not.
#:
#: **`unmatched` is the one worth explaining, because it is not obvious and it
#: is what the amendment turns on.** An unmatched receipt carries no category at
#: all, so there is no guess for anybody to confirm; the empty field says so on
#: screen and it is already in the uncategorised count. Holding it would also do
#: more than add a pill: it would stop the receipt draining into the books,
#: which moves where nearly all the work happens as a side effect of a decision
#: aimed at the classifier. Whether uncategorised receipts should be held at the
#: door is a separate decision and it has not been taken.
#:
#: **The other half of the partition is stated in
#: `tests/test_category_hold.py`**, which enumerates the engine's whole
#: vocabulary from its syntax tree and asserts these two sets cover it exactly.
#: A value added to the engine later therefore fails a test rather than falling
#: silently into the not-holding side.
MACHINE_MATCH_SOURCES = frozenset({"fuzzy_client", "fuzzy_firm", "ai"})


def category_is_unconfirmed(categorisation) -> bool:
    """Is this categorisation a machine's answer nobody has confirmed?

    **The whole trigger for step 10l's hold, in one expression, on purpose.**

    **It reads `match_source`. Amendment 333.** ~~Amendment 330 decided the hold
    lives in `categorisations.needs_review`, so that is what this reads.~~
    **Amendment 330's first point is superseded** and the column is untouched:
    it keeps its meaning and every one of its writers, and the hold simply stops
    reading it.

    **Why the column was the wrong reader, and it took driving the engine to
    see it.** `needs_review` is True for layers 3, 4 and 5, for all three
    `unmatched` sites, **and** at two points in `resolve_against_chart()` which
    force it whatever the layer. So reading it held every unmatched receipt, and
    held every receipt of any layer whenever the client's chart could not be
    read: 25 of 26 rows on the live database.
    `2026-09-11_REPORT_claude_code_category_hold.md` sections 1.3 and 2.

    **`resolve_against_chart()` leaves `match_source` alone in all five of its
    outcomes**, by its own docstring and asserted in
    `tests/test_category_hold.py`. That is what disposes of that report's flag 2
    without a second change: a missing or mid-sync chart bundle no longer holds
    a hand-taught mapping.

    **It takes the categorisation rather than a boolean** so no call site can
    pass the wrong answer. `extra_for()`'s two callers each have the object in
    hand at the point of the call.

    `None` means nothing was categorised, which is every receipt that is not
    `ok`: the receipt is not filed and no category was produced, so there is no
    category to be unconfirmed about. It returns False, and such an item is held
    by its `validation_status` instead, which is a different question.

    **Returns a real `bool` and that is load-bearing**, not tidiness: `in` on a
    frozenset already gives one, and the reader on the other side tests
    `=== true`, where `1 === true` is false in JavaScript.
    """
    if categorisation is None:
        return False
    # A plain attribute, 2026-11-13, Paul's decision. ~~`getattr(categorisation,
    # "match_source", None)`~~: with `None` handled above, the default could only
    # turn a rename of the field into False for every receipt, so no guess would
    # ever be held. Every caller passes `None` or a `CategorisationResult`,
    # enumerated from the syntax tree in
    # `2026-11-13_REPORT_claude_code_plain_attribute_reads.md`.
    return categorisation.match_source in MACHINE_MATCH_SOURCES


def extra_for(notes, duplicate_of=None, categorisation=None,
              vendor_key=None, line_items=None, capital_item=None) -> dict:
    """The keys amendment 293 adds to a published item, built in one place.

    Two callers, `process_extraction_result()` and the recovery sweep in
    `app.py`, and one builder, so a review-queue entry arriving by the sweep
    cannot carry a different shape from one arriving on the poll.
    `tests/test_category_hold.py` holds that set at two and asserts each one
    passes a categorisation.

    `notes` is coerced to a list rather than trusted, because `validate()`
    returns one and a caller reading `extractions.validation_notes` back out of
    the database has a joined string. A string would silently publish as itself
    and Desktop would render one note reading `missing supplier_name, gross
    mismatch: ...`.

    `categorisation` is step 10l's, and `None` is the honest value for a receipt
    that was never categorised rather than a missing argument: see
    `category_is_unconfirmed()`. It defaults to None so a caller that says
    nothing publishes `false`, because a key that said nothing must not hold a
    receipt that is fine.

    `VENDOR_KEY_KEY` comes off the same object, sub-step 10bs.10, so the two
    callers cannot publish different keys for one receipt. `or None` turns an
    empty string into `null`; see the constant for why.

    `vendor_key` is for a receipt that was not categorised, which is the
    non-`ok` branch of `process_extraction_result()`: there is no object to
    read the key off, so the caller passes the one `vendor_key_for()` gave.
    **Passing both is refused**, so no item can carry a key that the
    categorisation passed beside it disagrees with.

    `line_items` is the extraction's own list, or None, and only its length is
    published, as `LINE_ITEM_COUNT_KEY`. An empty list is `null`, as None is.

    `capital_item` is `worker.capital.referral_for()`'s answer, published as
    `CAPITAL_ITEM_KEY`, and None is `null` on every item that was not referred.
    """
    if categorisation is not None and vendor_key is not None:
        raise ValueError(
            "extra_for() takes the vendor key from the categorisation or from "
            "vendor_key, not both")
    if categorisation is not None:
        # A plain attribute, for `category_is_unconfirmed()`'s reason: a rename
        # must raise, not publish `null` on every `ok` item.
        vendor_key = categorisation.vendor_key
    if notes is None:
        notes = []
    elif isinstance(notes, str):
        notes = [part for part in notes.split(", ") if part]
    extra = {
        NOTES_KEY: list(notes),
        CATEGORY_UNCONFIRMED_KEY: category_is_unconfirmed(categorisation),
        VENDOR_KEY_KEY: vendor_key or None,
        LINE_ITEM_COUNT_KEY: len(line_items) if line_items else None,
        CAPITAL_ITEM_KEY: dict(capital_item) if capital_item else None,
    }
    if duplicate_of:
        extra[DUPLICATE_OF_KEY] = duplicate_of
    return extra


def _record(repo, receipt_id, destination, outcome, created_at,
            item_path=None, reason=None):
    """Write the `publish_events` row, and never let that be the thing that fails.

    The whole point of `publish_receipt()` is that a receipt is unaffected by
    publishing going wrong, and recording the outcome is part of publishing. A
    locked database here would otherwise take down a run that had already filed
    the receipt correctly.
    """
    try:
        repo.save_publish_event(
            event_id=str(uuid.uuid4()),
            receipt_id=receipt_id,
            destination=destination,
            outcome=outcome,
            created_at=created_at,
            item_path=item_path,
            reason=reason,
        )
    except Exception as error:
        logger.error(
            "could not record the %s publish of receipt %s to %s: %s",
            outcome, receipt_id, destination, error)


#: D26 of `2026-11-29_NOTE_client_folder_structure.md`, Paul, 2026-11-30. The
#: one reason a caller passes today: D21a replaced a week's file and the kept
#: document is published again so the item names the newer file.
REPUBLISH_FILE_REPLACED = "the file was replaced"
#: D26 extended, Paul, 2026-11-30, flag F3 of
#: `2026-11-30_REPORT_claude_code_attach_pointer_and_replace.md`. A change of
#: kind that does not replace republishes the document, or the receipt it
#: became, under the id it already had.
REPUBLISH_KIND_CHANGED = "the kind was changed"
#: 2026-11-30, `PROMPT_claude_code_2026-11-30_deleted_document_item.md`. A
#: document's row was removed and its item is published once more, saying so,
#: so IntelliBooks Desktop takes it off the Documents tab.
REPUBLISH_REMOVED = "the document was removed"


def _warn_if_already_published(repo, receipt_id, destination,
                               republish_reason=None) -> None:
    """Say so when this receipt has landed before. **It does not refuse.**

    **`republish_reason`, D26.** The WARNING below names one cause, an
    auto-retry, and a replacement under D21a is not that, so every replacement
    logged a reason that was false. With a reason the caller knows, one INFO
    line says it instead. **With none, the WARNING is word for word as it
    was**, and the call from `worker\\resolution\\service.py` passes none.

    Deliverable 4 of stage 4's pipeline brief, and flag 5 of
    `2026-09-09_REPORT_claude_code_stage1_piece3_publish.md`. With one status
    publishing once, an overwrite had nil consequence. Amendment 293 widened
    publishing to four statuses, and the auto-retry re-extracts a `failed` or
    `needs_review` receipt, so **one receipt publishing twice is now a normal
    event and it has to work**: a receipt published as `failed` and later
    re-extracted as `ok` must reach Desktop again or the books never see it.

    **So this makes the overwrite visible rather than preventing it**, which is
    what "must not silently overwrite" asks for. The second attempt writes its
    own `publish_events` row, so the history is in the database as well as the
    log.

    Reading the log must never be the thing that stops a publish, so a failure
    here is logged and swallowed, on `_record()`'s reasoning.
    """
    try:
        landed = [row for row in repo.list_publish_events(receipt_id)
                  if row.get("outcome") == PUBLISHED]
    except Exception as error:
        logger.warning(
            "could not read the publish history of receipt %s before "
            "republishing it: %s", receipt_id, error)
        return
    if not landed:
        return
    previous = landed[0]
    if republish_reason:
        logger.info(
            "receipt %s republished: %s. To %s, where %s item(s) landed "
            "before, the last at %s as %s",
            receipt_id, republish_reason, destination, len(landed),
            london_time.stamp(previous.get("created_at")),
            previous.get("item_path"))
        return
    logger.warning(
        "receipt %s is already published to %s: %s items(s) landed before, the "
        "last at %s as %s. Publishing again overwrites it, which is deliberate: "
        "an auto-retry that turns a failed receipt into an ok one has to reach "
        "IntelliBooks a second time.",
        # Store UTC, show London, 2026-09-11. `publish_events.created_at`
        # keeps UTC on the row; this is the reading of it a person sees.
        receipt_id, destination, len(landed),
        london_time.stamp(previous.get("created_at")),
        previous.get("item_path"))


def publish_receipt(repo, receipt_id, sidecar, document,
                    directory=None, destination=None, extra=None,
                    republish_reason=None) -> bool:
    """Publish one receipt and record the attempt. **This never raises.**

    Sub-step 10f.36. Returns True when the item landed.

    **A failure here must not fail the receipt.** The write into `Clients\\`
    has already happened and is still what IntelliBooks reads, so a receipt
    that files and does not publish is `ok`, filed, and carries a
    `publish_events` row saying why. The alternative would be a receipt marked
    bad because a folder in somebody else's tree was missing.

    **The swallowing lives here rather than at the call site**, so the
    guarantee does not depend on each caller remembering to wrap it. There is
    one call site today and four callers of the function it sits in.

    `KeyboardInterrupt` and `SystemExit` are deliberately not caught: they are
    a shutdown rather than a publishing failure, and swallowing them would make
    the pipeline hard to stop.

    `directory` and `destination` are read from `config` at call time rather
    than bound at import, so a test can point them somewhere without reloading
    this module.

    `republish_reason` is D26's: see `_warn_if_already_published()`.
    """
    directory = config.INTELLIBOOKS_PUBLISH_DIR if directory is None else Path(directory)
    destination = config.INTELLIBOOKS_DESTINATION if destination is None else destination
    now = datetime.now(timezone.utc).isoformat()
    _warn_if_already_published(repo, receipt_id, destination, republish_reason)
    try:
        item = build_item(sidecar, document, extra)
        written = write_item(directory, receipt_id, item)
    except Exception as error:
        logger.error("publishing receipt %s to %s failed: %s: %s",
                     receipt_id, destination, type(error).__name__, error)
        _record(repo, receipt_id, destination, FAILED, now,
                reason=f"{type(error).__name__}: {error}")
        return False
    logger.info("published receipt %s to %s at %s", receipt_id, destination, written)
    _record(repo, receipt_id, destination, PUBLISHED, now, item_path=str(written))
    return True
