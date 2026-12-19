import base64
import json
import logging
import re
from pathlib import Path
from typing import List, Optional, Tuple

from openai import OpenAI

import config
from worker import vat_rates
from worker.line_items import MAX_LINE_ITEMS, LineItem
from .base import (EMPTY_REPLY_NOTE, BaseExtractor, ExtractionReplyError,
                   ExtractionResult, SeveralReceipts)
from .postprocess import establish_gross_from_vat, resolve_invoice_date

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a receipt data extractor. Extract the following fields and return JSON only, no other text:
{
    "supplier_name": "string or null",
    "invoice_date": "YYYY-MM-DD or null",
    "invoice_date_raw": "original matched string (e.g. 09/05/26) or null",
    "net_amount": number or null,
    "vat_amount": number or null,
    "gross_amount": number or null,
    "receipt_ref_number": "string or null (a visible transaction, ticket, or reference number on the receipt)",
    "receipt_time": "string or null (HH:MM time of day shown on the receipt, if any, 24-hour format)",
    "details": "string or null",
    "line_items": [{"description": "string, the item line as printed, without its amount", "amount": number or null}],
    "currency": "GBP"
}
For amounts use numbers only, no currency symbols. Use null for any field that cannot be determined.
For line_items, give one object per item line: "description" is the line as printed WITHOUT its amount, and "amount" is the line amount as a number. For "MILK SEMI SKIMMED 2L 1.45" that is {"description": "MILK SEMI SKIMMED 2L", "amount": 1.45}. Where a line shows no amount, use null for the amount rather than 0. Do not include subtotal, VAT, total, change or payment lines. Where the document has no itemised lines, use null for line_items. List at most 40 lines; if there are more, list the first 40."""

#: Amendment 660's wording, measured there on Paul's 69 receipts and the photo
#: of four, and added to the prompt by the brief of 2026-12-19 exactly as
#: written. **Do not reword it**: a different sentence is an unmeasured one.
#: ~~Until item 92 is built, a reply that obeys it with two or more objects still
#: fails below with `MULTIPLE_RECEIPTS_NOTE`.~~ Item 92 is built, 2026-12-19: a
#: reply of two or more objects raises `SeveralReceipts` below, and the arrival
#: routes record one receipt per object.
MULTIPLE_RECEIPTS_INSTRUCTION = "An image may show more than one separate receipt. If it does, return a JSON array holding one object per receipt, in the format above, in the order the receipts appear, and include every receipt you can see. If the image shows one receipt, return one JSON object on its own, with no array around it."

_SYSTEM_PROMPT = _SYSTEM_PROMPT + "\n" + MULTIPLE_RECEIPTS_INSTRUCTION

#: No thinking. Paul's decision of 2026-12-19, amendment 660: the call sends
#: `reasoning_effort="none"`. Leaving it out is "thinking", the model's default.
EXTRACTION_REASONING_EFFORT = "none"

#: The reply ceiling, sent as `max_completion_tokens`. Paul confirmed 25,000 on
#: 2026-12-19, amendment 661.
#:
#: **Why so far above any reply.** On gpt-6-luna the cap covers the hidden
#: reasoning as well as the answer, and a reply that hits it comes back empty
#: and is still billed. Amendment 659 reran the five receipts that had gone past
#: 1,500 with the cap at 1,500: two shrank their reasoning and answered, three
#: spent all 1,500 reasoning and returned nothing. **An unused ceiling is not
#: billed**, since the reply is charged at the tokens actually generated, so a
#: high one costs nothing on an ordinary receipt and a tight one loses whole
#: receipts. Amendment 659 records 25,000 as OpenAI's own starting reserve. With no thinking
#: nothing across the 69 receipts came near 1,500.
#:
#: ~~`max_tokens=1500`~~, raised from 500 on 2026-09-05 when `line_items` was
#: added to the prompt, so a supermarket receipt was not cut off mid-JSON.
#: gpt-6-luna rejects `max_tokens`; `max_completion_tokens` replaces it.
EXTRACTION_MAX_COMPLETION_TOKENS = 25000

_IMAGE_MIME = {
    ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".png": "image/png", ".gif": "image/gif",
    ".webp": "image/webp", ".bmp": "image/bmp",
    ".tiff": "image/tiff",
}


def _normalise_line_items(value) -> Optional[List[LineItem]]:
    """Whatever the model returned for line_items, as `LineItem`s or None.

    **The prompt asks for an array of objects from 2026-09-12**, step 10p part
    one, and this reads that. It also still reads the two shapes the old prompt
    produced, because a model answers the prompt it was given and this one has
    changed: a list of bare strings, and one newline-separated string. **Those
    are not legacy tolerance for stored data**, since nothing stored is read
    through here; they are tolerance for a model that ignores the schema.

    Normalising here rather than at the reader keeps the shape promised by
    `ExtractionResult.line_items` true for every caller, and keeps
    provider-shaped parsing inside the provider's own module. An empty result is
    None rather than [], so "no item lines" has one representation.

    **A bare string is split into a description and an amount** where it ends in
    one, so a model answering in the old shape still yields a usable amount
    rather than a description with the number stuck on the end. Where it does
    not, the whole string is the description and the amount is None, which is
    the honest answer: not read, rather than nought.

    The cap is applied here, not only asked for in the prompt. See
    `line_items.MAX_LINE_ITEMS`.
    """
    if value is None:
        return None
    if isinstance(value, str):
        entries = [line.strip() for line in value.splitlines()]
    elif isinstance(value, list):
        entries = value
    else:
        return None

    items: List[LineItem] = []
    for entry in entries:
        if isinstance(entry, dict):
            item = LineItem.from_dict(entry)
        else:
            item = _line_item_from_text(str(entry))
        if item is not None:
            items.append(item)
    return items[:MAX_LINE_ITEMS] or None


#: A trailing amount on a printed line: `MILK SEMI SKIMMED 2L 1.45`.
#: Anchored at the end, so a quantity or a size inside the description is not
#: mistaken for the amount. A leading currency symbol and thousands separators
#: are allowed because receipts print both.
_TRAILING_AMOUNT = re.compile(r"^(?P<description>.*?)[\s]+[£$]?(?P<amount>-?\d[\d,]*\.\d{2})$")


def _line_item_from_text(text: str) -> Optional[LineItem]:
    """One printed line as a `LineItem`, splitting a trailing amount off it."""
    text = text.strip()
    if not text:
        return None
    match = _TRAILING_AMOUNT.match(text)
    if match and match.group("description").strip():
        return LineItem(
            description=match.group("description").strip(),
            amount=float(match.group("amount").replace(",", "")),
        )
    return LineItem(description=text, amount=None)


def _image_to_base64(path: Path) -> Tuple[str, str]:
    mime = _IMAGE_MIME.get(path.suffix.lower(), "image/jpeg")
    return base64.standard_b64encode(path.read_bytes()).decode(), mime


def _pdf_first_page_to_base64(path: Path) -> Tuple[str, str]:
    import fitz
    doc = fitz.open(str(path))
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2, 2))
    data = base64.standard_b64encode(pix.tobytes("jpeg")).decode()
    doc.close()
    return data, "image/jpeg"


class OpenAIVisionExtractor(BaseExtractor):
    def __init__(self):
        self._client = OpenAI(api_key=config.OPENAI_API_KEY)
        self._model = config.OPENAI_MODEL

    @property
    def name(self) -> str:
        return "openai_vision"

    def extract(self, file_path: str, filename: str) -> ExtractionResult:
        path = Path(file_path)

        if path.suffix.lower() == ".pdf":
            image_data, mime = _pdf_first_page_to_base64(path)
        else:
            image_data, mime = _image_to_base64(path)

        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": f"data:{mime};base64,{image_data}"},
                        }
                    ],
                },
            ],
            # No thinking, and a ceiling of 25,000 that covers hidden reasoning
            # as well as the answer. Why each, at the two constants above.
            reasoning_effort=EXTRACTION_REASONING_EFFORT,
            max_completion_tokens=EXTRACTION_MAX_COMPLETION_TOKENS,
        )

        raw = response.choices[0].message.content

        # From here on there is a reply, and it is the only evidence of what the
        # model read. Any failure past this point is raised as an
        # ExtractionReplyError carrying it, so the caller can store the reply
        # rather than the exception's message. 2026-11-15, part 1 of
        # PROMPT_claude_code_2026-11-15_a_raised_extraction_must_not_vanish.md.
        try:
            try:
                # Strip markdown code block wrapper if present
                text = raw.strip()
                if text.startswith("```json"):
                    text = text[7:]  # Remove ```json
                if text.startswith("```"):
                    text = text[3:]  # Remove ```
                if text.endswith("```"):
                    text = text[:-3]  # Remove trailing ```
                parsed = json.loads(text.strip())
            except json.JSONDecodeError:
                logger.warning(f"Non-JSON response for {filename}: {raw}")
                parsed = {}
            # A list holding exactly one object is that object. Amendment 662,
            # Paul's "yes", 2026-12-19: before this it fell past the guard below
            # into the .get() calls, raised, and the receipt failed with a
            # "missing supplier_name" note that was untrue. More likely since
            # MULTIPLE_RECEIPTS_INSTRUCTION, which talks about arrays.
            # `raw` is untouched, so the stored reply is still the list and the
            # retry sweep still reads it as not usable. An empty list, and a
            # list of one thing that is not an object, are left as they were.
            if isinstance(parsed, list) and len(parsed) == 1 and isinstance(parsed[0], dict):
                parsed = parsed[0]
            # An empty list is the reader saying it found no receipt. Paul's
            # "Yes, do that", 2026-12-19: the note says so in plain words
            # rather than the `'list' object has no attribute 'get'` the field
            # reads below would raise. `raw` is untouched, and the status is
            # still `failed`.
            if parsed == []:
                raise ExtractionReplyError("the reply is an empty list",
                                           raw_response=raw, note=EMPTY_REPLY_NOTE)
            # A list of several entries is a photo of more than one receipt.
            # ~~It fails here with a note the operator can act on~~ **Item 92,
            # amendment 662, 2026-12-19: each entry is read on its own and the
            # list is raised as `SeveralReceipts`, which the arrival routes
            # turn into one record per entry.** It is still an
            # `ExtractionReplyError` carrying `MULTIPLE_RECEIPTS_NOTE`, so the
            # automatic sweep, which does not catch it, fails the one receipt
            # exactly as it did before and never splits an existing receipt.
            # An entry that cannot be read is kept as its exception, carrying
            # the whole reply, so it becomes its own failed record without
            # taking the others down.
            if isinstance(parsed, list) and len(parsed) > 1:
                readings = []
                for entry in parsed:
                    try:
                        if not isinstance(entry, dict):
                            raise ValueError(
                                f"an entry in the list is {type(entry).__name__}, "
                                f"not a receipt's fields")
                        readings.append(self._result_from(entry, raw))
                    except Exception as exc:
                        readings.append(ExtractionReplyError(str(exc), raw_response=raw))
                raise SeveralReceipts(raw, readings)
            return self._result_from(parsed, raw)
        except ExtractionReplyError:
            raise
        except Exception as exc:
            raise ExtractionReplyError(str(exc), raw_response=raw) from exc

    def _result_from(self, parsed: dict, raw: str) -> ExtractionResult:
        """One receipt's fields, post-processed, as an `ExtractionResult`.

        Moved out of `extract()` unchanged on 2026-12-19 so that each entry of a
        list reply is read exactly as a single receipt is, item 92. `raw` is the
        whole reply in both cases.
        """
        # Post-process extraction for common patterns, e.g. VAT-inclusive totals
        net = parsed.get("net_amount")
        vat = parsed.get("vat_amount")
        gross = parsed.get("gross_amount")
        details = parsed.get("details")
        invoice_date = parsed.get("invoice_date")
        invoice_date_raw = parsed.get("invoice_date_raw")

        # Post-processing is provider-independent and lives in postprocess.py, so
        # a second provider inherits it rather than silently losing it.
        # config.PREFER_DAYFIRST is read here, at call time, as it was before, and
        # so are the rates: vat_rates.impliable_rates() reads the table
        # IntelliCharts publishes into CHARTS_DIR, item 163.
        net, vat, gross, details = establish_gross_from_vat(
            net, vat, gross, details,
            vat_rates.impliable_rates(), config.VAT_RATE_ROUNDING_ALLOWANCE,
        )
        invoice_date, details = resolve_invoice_date(
            invoice_date, invoice_date_raw, details, config.PREFER_DAYFIRST
        )

        return ExtractionResult(
            supplier_name=parsed.get("supplier_name"),
            invoice_date=invoice_date or parsed.get("invoice_date"),
            net_amount=net,
            vat_amount=vat,
            gross_amount=gross,
            details=details,
            currency=parsed.get("currency", config.DEFAULT_CURRENCY),
            raw_response=raw,
            engine="openai_vision",
            receipt_ref_number=parsed.get("receipt_ref_number"),
            receipt_time=parsed.get("receipt_time"),
            line_items=_normalise_line_items(parsed.get("line_items")),
        )
