from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional

from worker.line_items import LineItem


@dataclass
class ExtractionResult:
    supplier_name: Optional[str]
    invoice_date: Optional[str]
    net_amount: Optional[float]
    vat_amount: Optional[float]
    gross_amount: Optional[float]
    currency: str
    raw_response: str
    engine: str
    details: Optional[str] = None
    receipt_ref_number: Optional[str] = None  # Transaction/ticket/reference number on receipt
    receipt_time: Optional[str] = None  # Time of day (HH:MM format) shown on receipt
    line_items: Optional[List[LineItem]] = None
    """The item lines off the receipt, or None where there are none.

    Added 2026-09-05. It exists so layer 5 can read what was bought rather than
    guessing from the supplier: "Asda Wallington" alone was categorised as
    stationery.

    **A list of `LineItem`, description and amount separate, from 2026-09-12.
    Step 10p part one, amendment 340.** ~~a list of strings, description and
    amount run together~~ Strings were enough for the classifier, which only
    reads them, and useless for 18.4's split, which needs an amount per line as
    a number.

    ~~It is carried in memory and NOT stored: there is no column on
    `extractions` and nothing goes into the sidecar or to IntelliBooks, so it
    reaches layer 5 only on the live pipeline path, where the extraction object
    is still in hand. The two call sites that read an extraction back out of the
    database cannot supply it and pass None.~~ **Struck 2026-09-12: it IS stored
    now**, on `extractions.line_items` as JSON, so every path that re-runs the
    engine reads the same lines the first read saw. That paragraph was the
    defect step 10p exists to fix, and it is kept because it describes what was
    wrong.

    **Nothing is backfilled.** Paul's instruction: the receipts already in the
    database never had their lines captured and they cannot be recovered.
    """


#: What the operator reads on a receipt whose reply was a list of several
#: entries, which is what a photo of more than one receipt produced on
#: 2026-11-15. Worded to be told apart from an unreadable image, which gets
#: `validate()`'s `missing supplier_name` and the rest, because the two need
#: different actions. **No count**: nothing establishes that one entry is one
#: receipt. Part 3 of the raised-extraction brief.
#:
#: **From 2026-12-19, item 92, the fallback only.** It is the note
#: `SeveralReceipts` carries, so a caller that does not split meets it; the
#: arrival routes split instead and each record carries `split_note()`.
MULTIPLE_RECEIPTS_NOTE = (
    "this image appears to hold more than one receipt: the reader returned "
    "several entries where it reads one receipt. Send each receipt as its own image"
)


#: The note on a receipt whose reply was an empty JSON array. Paul's "Yes, do
#: that", 2026-12-19, brief `PROMPT_claude_code_2026-12-19_empty_reply_note.md`
#: part 1. Before it the note was the exception's own text, `extraction error:
#: 'list' object has no attribute 'get'`, which was true and unreadable.
#: **The empty array only.** Any other unusable reply keeps the exception's
#: text, because a plain sentence over an unknown cause hides the cause.
EMPTY_REPLY_NOTE = "the reader returned no receipt for this image"


class ExtractionReplyError(Exception):
    """A reply came back from the provider and could not be used. 2026-11-15.

    Brief `PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md`.
    Raised by an extractor for any failure AFTER it holds the provider's reply,
    so the caller can store what the model actually said. Until this existed a
    raise left only `str(exc)` in `extractions.raw_response`, and Paul's live
    test of a photo of four receipts lost the reply that explained it.

    `raw_response` is the reply exactly as received. `note` is optional: what
    the operator reads on the receipt when the failure has a better name than
    the exception's message. Absent, callers say `extraction error: <message>`.
    """

    def __init__(self, message, raw_response, note=None):
        super().__init__(message)
        self.raw_response = raw_response
        self.note = note


class SeveralReceipts(ExtractionReplyError):
    """The reply was a list of two or more receipts off one image. Item 92.

    Paul, 2026-12-19: "I want 4 records from a 4 receipt photograph, 3 records
    from a 3 receipt photograph, 2 records from a 2 receipt photograph, 8
    records from an 8 receipt photograph". Amendment 662.

    **A subclass of `ExtractionReplyError`, carrying `MULTIPLE_RECEIPTS_NOTE`,
    on purpose.** A caller that does not know about item 92 meets exactly what
    it met before: a permanent reply error, not retried, failing the one
    receipt with that note. **That caller is the automatic sweep**, and it must
    never split a receipt that already exists (requirement 9 of the brief), so
    it is left not knowing. The arrival routes catch this first and make one
    record per entry, through `process_several_receipts()` in
    `worker/extraction_pipeline.py`.

    `readings` holds one entry per object, in the order the reader gave them:
    an `ExtractionResult`, or the exception that object raised when it was
    read. One unreadable object does not take the others down. Every reading's
    `raw_response` is the whole reply, so each record's stored reply is the
    list, which the sweep reads as not usable.
    """

    def __init__(self, raw_response, readings):
        super().__init__(
            f"the reply is a list of {len(readings)} receipts off one image",
            raw_response=raw_response, note=MULTIPLE_RECEIPTS_NOTE)
        self.readings = list(readings)


def split_note(position: int, count: int) -> str:
    """The note every record split off one image carries. Item 92, option R.

    **It states the count, where `MULTIPLE_RECEIPTS_NOTE` does not.** That
    note's reason, that nothing establishes one entry is one receipt, is
    exactly the claim this item now makes, and Paul checks it against the
    photograph: amendment 660's Bearwood tyre invoice and card slip are one
    purchase that a splitting reader returns as two.
    """
    return (f"receipt {position} of {count} read off one image: check it "
            f"against the photograph before it is posted")


class BaseExtractor(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Engine identity, e.g. "openai_vision".

        Needed on failure paths, which have no ExtractionResult to read
        .engine from because the call raised before producing one. Reading it
        from the extractor keeps the recorded engine correct after a provider
        change, where a hardcoded string would silently misreport.
        """

    @abstractmethod
    def extract(self, file_path: str, filename: str) -> ExtractionResult:
        pass
