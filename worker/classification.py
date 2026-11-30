r"""What a document is, asked before the receipt extractor. Step 10br.

**A separate call, before extraction, and not a field on the extraction call.**
Paul's decision one of 2026-10-21, and the reason is stage two's: a bank
statement should never reach the receipt extractor at all.

**Four outcomes**: receipt, App Statement, Bank Statement, Other Attachment.
A receipt takes the existing path unchanged. Bank Statement covers credit card
statements. **A document the call looked at and could not place is an Other
Attachment marked for review**, decision eight, so there is no fifth kind.

**Claude Haiku 4.5**, decision sixteen, through the `anthropic` SDK, approved
2026-10-21. `classify_attachment()` in
`C:\LastingImpact\whatsapp-message-router\handler.py` does the two-answer
version of this question in Paul's own production code and was read before this
was written, 2026-11-27. What is taken from it: the model id, the SDK call, a
PDF sent as a `document` block and a picture as an `image` block, base64, and a
short `max_tokens`. What differs: four answers rather than two, asked for as
JSON so the platform can travel with them, and **no default answer on a
failure**, which is the next section.

## When the call cannot answer. Paul's decision of 2026-11-27, split by cause

- **No key, or Anthropic still failing after retries**: `ClassifierUnavailable`
  is raised and the caller leaves the document where it is, the email in INBOX
  and the file in the Receipt Inbox, and says so in `pipeline-status.json`.
  **Nothing reaches the receipt extractor unclassified.** The router defaults
  to an answer instead; this does not.
- **A TIFF or a BMP**, which the API does not read, is converted to PNG first,
  with PyMuPDF, which is already installed, and then classified as normal.

**Where the cause is the document and not the service, it is an Other
Attachment marked for review**, which is decision eight. That is a reply that
is not one of the four, and a request the API refused for its content: a 400,
413 or 422. **Read from Paul's split rather than stated by it**, and said so in
the report of 2026-11-27: a refusal about one document is neither a missing key
nor Anthropic failing, and waiting would hold that document, and every other
document in its email, in INBOX for ever. **A 401, 403 or 404 is the key or the
model and not the document**, so it waits.

## What is sent

**A PDF is cut to its first page.** Page one says what a document is, and a
bank statement can run to many pages each billed as input. Stage two will want
more than page one and is a separate call. **A picture over the size the API
takes is shrunk to a JPEG first**, with PyMuPDF. The limits used, 5 MB per
picture and 8,000 pixels a side, are Anthropic's published ones as recalled on
2026-11-27 and were NOT checked against the documentation in this session.
"""

from __future__ import annotations

import base64
import json
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

import config
from worker.extraction.retry_helper import REFUSED_STATUS_CODES

logger = logging.getLogger(__name__)

#: Statuses where the request was refused because of the document it carried.
#: See the module docstring: the document becomes an Other Attachment for
#: review rather than waiting.
DOCUMENT_REFUSED_STATUS_CODES = frozenset({400, 413, 422})

#: The rest of the retry rule's refusals, which are about the key or the model.
SERVICE_REFUSED_STATUS_CODES = frozenset(REFUSED_STATUS_CODES) - DOCUMENT_REFUSED_STATUS_CODES

#: Picture formats the API reads as they are, by extension, and their media type.
IMAGE_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
}
#: Picture formats the API does not read, converted to PNG first. Paul's
#: decision of 2026-11-27. These are the two in `SUPPORTED_EXTENSIONS` that
#: are in neither the table above nor `.pdf`.
CONVERTED_TO_PNG = (".tiff", ".bmp")

#: The largest picture sent as it is. 3.75 MB of bytes is 5 MB once base64
#: encoded. See the module docstring on where the limit comes from.
MAX_IMAGE_BYTES = 3_750_000
MAX_IMAGE_SIDE = 8000
#: The longest side a shrunk picture is given.
SHRUNK_SIDE = 1568

MAX_TOKENS = 60
ATTEMPTS = 3

PROMPT = (
    "You sort documents for a UK accountant. Decide which ONE of these this "
    "document is:\n"
    "- receipt: a receipt, invoice or bill for a purchase or payment, for "
    "example a till receipt, fuel receipt, parking ticket, utility bill or "
    "subscription invoice.\n"
    "- app_statement: a weekly earnings statement issued to a driver by a "
    "ride-hailing platform: Uber, Bolt or FreeNow.\n"
    "- bank_statement: a statement of account from a bank, building society or "
    "credit card provider, listing transactions over a period.\n"
    "- other_attachment: anything else, for example a mileage log, a letter, a "
    "tax account summary, a contract, an identity document or a screenshot.\n"
    "Reply with JSON only, in exactly this form: "
    '{"kind": "<one of the four>", "platform": "<uber, bolt or freenow when '
    'kind is app_statement, otherwise null>"}'
)


class ClassifierUnavailable(Exception):
    """The call could not answer, and the document must wait where it is."""


@dataclass
class Classification:
    """The call's answer. `review_reasons` non-empty means marked for review."""

    kind: str
    platform: Optional[str] = None
    review_reasons: list = field(default_factory=list)
    reply: Optional[str] = None
    model: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None

    @property
    def is_receipt(self) -> bool:
        return self.kind == config.KIND_RECEIPT

    def detail(self) -> dict:
        """What the `classified` event records, token counts included."""
        return {
            "kind": self.kind,
            "platform": self.platform,
            "review_reasons": list(self.review_reasons),
            "reply": self.reply,
            "model": self.model,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
        }


def unplaced(reason: str, reply: Optional[str] = None, **usage) -> Classification:
    """Decision eight: an Other Attachment marked for review."""
    return Classification(kind=config.KIND_OTHER_ATTACHMENT,
                          review_reasons=[reason], reply=reply, **usage)


def parse_reply(text: Optional[str]) -> Classification:
    """The model's reply as a Classification. Anything not one of the four is
    an Other Attachment for review, and the reply is kept."""
    raw = text or ""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
    try:
        parsed = json.loads(cleaned.strip())
    except (json.JSONDecodeError, ValueError):
        return unplaced("the classifier's reply could not be read, so what this "
                        "document is was not decided", raw)
    if not isinstance(parsed, dict) or parsed.get("kind") not in config.DOCUMENT_KINDS:
        return unplaced("the classifier did not place this document as one of the "
                        "four kinds", raw)
    kind = parsed["kind"]
    platform = parsed.get("platform")
    if kind != config.KIND_APP_STATEMENT:
        return Classification(kind=kind, reply=raw)
    platform = platform.strip().lower() if isinstance(platform, str) else None
    if platform not in config.APP_STATEMENT_PLATFORMS:
        return Classification(kind=kind, reply=raw, review_reasons=[
            "the classifier called this an App Statement and did not say which "
            "platform it is from"])
    return Classification(kind=kind, platform=platform, reply=raw)


# --- What is sent -----------------------------------------------------------


def _first_page(data: bytes) -> bytes:
    """A PDF cut to its first page, or the PDF as it was if it cannot be cut."""
    import pymupdf

    try:
        with pymupdf.open(stream=data, filetype="pdf") as source:
            if source.page_count <= 1:
                return data
            out = pymupdf.open()
            out.insert_pdf(source, from_page=0, to_page=0)
            return out.tobytes()
    except Exception as exc:
        logger.info(f"could not cut a PDF to its first page, sending it whole: {exc}")
        return data


def _to_png(data: bytes) -> bytes:
    """A TIFF or BMP as PNG. Raises where PyMuPDF cannot read it."""
    import pymupdf

    return pymupdf.Pixmap(data).tobytes("png")


def _shrunk(data: bytes) -> tuple[bytes, str]:
    """A picture the API would refuse for its size, as a smaller JPEG."""
    import pymupdf

    pixmap = pymupdf.Pixmap(data)
    if pixmap.alpha:
        pixmap = pymupdf.Pixmap(pixmap, 0)
    scale = min(1.0, SHRUNK_SIDE / max(pixmap.width, pixmap.height))
    small = pymupdf.Pixmap(pixmap, max(1, int(pixmap.width * scale)),
                           max(1, int(pixmap.height * scale)), None)
    return small.tobytes("jpeg", jpg_quality=85), "image/jpeg"


def _too_big(data: bytes) -> bool:
    if len(data) > MAX_IMAGE_BYTES:
        return True
    try:
        import pymupdf
        pixmap = pymupdf.Pixmap(data)
        return max(pixmap.width, pixmap.height) > MAX_IMAGE_SIDE
    except Exception:
        return False


def content_block(data: bytes, filename: str) -> dict:
    """The document as the API takes it. Raises ValueError for a format it
    cannot be made to take, which the caller treats as unplaced."""
    extension = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension == ".pdf":
        payload, media_type, block_type = _first_page(data), "application/pdf", "document"
    elif extension in CONVERTED_TO_PNG:
        try:
            payload, media_type, block_type = _to_png(data), "image/png", "image"
        except Exception as exc:
            raise ValueError(f"this {extension} picture could not be converted to "
                             f"PNG to be classified: {exc}") from None
    elif extension in IMAGE_MEDIA_TYPES:
        payload, media_type, block_type = data, IMAGE_MEDIA_TYPES[extension], "image"
    else:
        raise ValueError(f"a {extension or 'nameless'} file cannot be classified")
    if block_type == "image" and _too_big(payload):
        try:
            payload, media_type = _shrunk(payload)
        except Exception as exc:
            raise ValueError(f"this picture is too large to classify and could not "
                             f"be made smaller: {exc}") from None
    return {
        "type": block_type,
        "source": {"type": "base64", "media_type": media_type,
                   "data": base64.standard_b64encode(payload).decode()},
    }


# --- The call ---------------------------------------------------------------


class HaikuClassifier:
    """Classifies one document per call. `client` is for tests: never real."""

    name = "claude_haiku"

    def __init__(self, api_key: Optional[str], model: str = config.CLASSIFIER_MODEL,
                 client=None, sleep=time.sleep):
        self.api_key = api_key
        self.model = model
        self._client = client
        self._sleep = sleep

    def _get_client(self):
        if self._client is None:
            if not self.api_key:
                raise ClassifierUnavailable(
                    "ANTHROPIC_API_KEY is not set in .env, so no document can be "
                    "classified")
            from anthropic import Anthropic
            self._client = Anthropic(api_key=self.api_key)
        return self._client

    def classify(self, data: bytes, filename: str) -> Classification:
        client = self._get_client()
        try:
            block = content_block(data, filename)
        except ValueError as exc:
            return unplaced(str(exc))
        last = None
        for attempt in range(1, ATTEMPTS + 1):
            try:
                # `temperature=0` was here from 2026-09-12 until 2026-11-30 and
                # **the real SDK has never accepted it**: `anthropic` 2.14.0's
                # `messages.create()` has no `temperature` and no `top_p`, read
                # from `inspect.signature` on Paul's machine on 2026-11-30, so
                # every real call raised TypeError and every document waited.
                # It was carried here from amendment 340, which gave
                # `temperature=0` and a fixed seed to the LAYER 5 OpenAI call
                # that suggests an account code, for a real reason that stands:
                # that call sampled at the API default and the probe returned
                # two different codes for one supplier. **Two different things
                # are called the classifier**, and the parameter does not cross
                # between them. What constrains this answer is MAX_TOKENS and a
                # prompt demanding JSON in one of four values.
                message = client.messages.create(
                    model=self.model,
                    max_tokens=MAX_TOKENS,
                    messages=[{"role": "user", "content": [
                        block, {"type": "text", "text": PROMPT}]}],
                )
            except Exception as exc:
                status = getattr(exc, "status_code", None)
                if status in DOCUMENT_REFUSED_STATUS_CODES:
                    return unplaced(f"the classifier refused this document "
                                    f"({status}): {exc}")
                if status in SERVICE_REFUSED_STATUS_CODES:
                    raise ClassifierUnavailable(
                        f"the classifier refused the request ({status}), which "
                        f"is the key or the model and not the document: {exc}") from exc
                last = exc
                if attempt < ATTEMPTS:
                    delay = 2 ** attempt
                    logger.info(f"classification attempt {attempt} failed, retrying "
                                f"after {delay}s: {exc}")
                    self._sleep(delay)
                    continue
                raise ClassifierUnavailable(
                    f"the classifier failed after {ATTEMPTS} attempts: {last}") from exc
            text = "".join(getattr(part, "text", "") or ""
                           for part in (message.content or []))
            usage = getattr(message, "usage", None)
            result = parse_reply(text)
            result.model = self.model
            result.input_tokens = getattr(usage, "input_tokens", None)
            result.output_tokens = getattr(usage, "output_tokens", None)
            return result
        raise ClassifierUnavailable(f"the classifier did not answer: {last}")


class PollClassifier:
    """One poll's classifier. Once it is unavailable, it stays so for the poll.

    **So an outage costs one set of retries per poll, not one per document.**
    Every later document in the same poll is told at once, and waits with the
    first. `waiting` counts them for `pipeline-status.json`.
    """

    def __init__(self, inner):
        self.inner = inner
        self.unavailable: Optional[str] = None
        self.waiting = 0
        self.calls = 0
        self.input_tokens = 0
        self.output_tokens = 0

    def classify(self, data: bytes, filename: str) -> Classification:
        if self.unavailable:
            raise ClassifierUnavailable(self.unavailable)
        try:
            result = self.inner.classify(data, filename)
        except ClassifierUnavailable as exc:
            self.unavailable = str(exc)
            logger.error(f"classifier unavailable, documents will wait: {exc}")
            raise
        self.calls += 1
        self.input_tokens += result.input_tokens or 0
        self.output_tokens += result.output_tokens or 0
        return result

    def wait(self, count: int = 1) -> None:
        """Count documents left where they are for want of an answer."""
        self.waiting += count


def get_classifier():
    """The classifier the poll uses. Tests replace this; see tests/conftest.py."""
    return HaikuClassifier(config.ANTHROPIC_API_KEY)
