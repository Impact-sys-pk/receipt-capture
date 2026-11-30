r"""The `client_folders` firm setting: its keys, its tokens, and how a value is
read and filled. D6 of `2026-11-29_NOTE_client_folder_structure.md`, Paul's
decision of 2026-11-29.

**This module imports nothing from this repository, `config` included, and that
is why it exists.** `config.py` reads the setting through it at import, and
`migrate_2026_11_29_client_folders.py` reads it through it as well, from a
`firms.json` that does not carry the block yet, where `import config` would
refuse. One copy of the rules serves both, so they cannot disagree.

**Fixed in code, D6: the keys, the token names and the paths being relative.**
The folder names and the depth are the firm's. `IntelliBooks-Desktop-v3.html`'s
Firm Settings card writes the block and must use these exact keys and tokens.
"""

from __future__ import annotations

import pathlib
import re

# The keys inside `client_folders`.
FOLDER_RECEIPTS = "receipts"
FOLDER_APP_STATEMENTS = "app_statements"
FOLDER_BANK_STATEMENTS = "bank_statements"
FOLDER_OTHER_ATTACHMENTS = "other_attachments"
FOLDER_CAPTURE_REPORTS = "capture_reports"
FOLDER_HMRC_SUMMARIES = "hmrc_summaries"
FOLDER_HANDOVER_PACK = "handover_pack"

TOKEN_TAX_YEAR = "{tax_year}"
TOKEN_PLATFORM = "{platform}"
TOKEN_PACK_DATE = "{pack_date}"
CLIENT_FOLDER_TOKENS = (TOKEN_TAX_YEAR, TOKEN_PLATFORM, TOKEN_PACK_DATE)

#: Per key, (tokens it MUST carry, tokens it MAY carry). A token outside the
#: second set is refused, because nothing could fill it: the pipeline holds no
#: date for a Bank Statement or an Other Attachment when it files one (D3 as
#: amended 2026-11-29), and a capture report's scope can belong to no tax year
#: (D7). **Where `{tax_year}` sits is not checked, only that it is there**: D6,
#: Paul's decision, "that should be left to the user".
#:
#: `{pack_date}` is not in the brief's list of tokens. It is in D5's own table,
#: `Handover Pack\{pack date}\`, and the pack is Desktop's, so it is accepted
#: there and nowhere else, and the pipeline never fills it.
CLIENT_FOLDER_TOKEN_RULES = {
    FOLDER_RECEIPTS: ({TOKEN_TAX_YEAR}, {TOKEN_TAX_YEAR}),
    FOLDER_APP_STATEMENTS: ({TOKEN_TAX_YEAR, TOKEN_PLATFORM},
                            {TOKEN_TAX_YEAR, TOKEN_PLATFORM}),
    FOLDER_BANK_STATEMENTS: (set(), set()),
    FOLDER_OTHER_ATTACHMENTS: (set(), set()),
    FOLDER_CAPTURE_REPORTS: (set(), set()),
    FOLDER_HMRC_SUMMARIES: ({TOKEN_TAX_YEAR}, {TOKEN_TAX_YEAR}),
    FOLDER_HANDOVER_PACK: ({TOKEN_PACK_DATE}, {TOKEN_PACK_DATE}),
}
CLIENT_FOLDER_KEYS = tuple(CLIENT_FOLDER_TOKEN_RULES)

#: **The two guard classes, D6.** The pipeline wrote these four and holds a
#: stored path to each, in receipts.filed_path, statements.filed_path and
#: attachments.filed_path, so a changed template breaks stored paths and the
#: pipeline refuses to start. `worker/client_folders_guard.py` holds that check.
#:
#: **Capture Reports is NOT in this set.** `capture_report.py` writes the file
#: and stores its path nowhere: `main()` opens the database read-only, and its
#: only output is the file and the screen. A changed template strands old
#: reports in the old folder and breaks nothing. Found by reading that file on
#: 2026-11-29. HMRC Summaries and Handover Pack are Desktop's and the pipeline
#: holds no path to either.
PIPELINE_OWNED_CLIENT_FOLDERS = (FOLDER_RECEIPTS, FOLDER_APP_STATEMENTS,
                                 FOLDER_BANK_STATEMENTS, FOLDER_OTHER_ATTACHMENTS)

#: How a platform is written wherever it names something in a client folder,
#: the folder and the filename alike. D13 and D14, Paul's decision of
#: 2026-11-29: "Uber", not "uber". **The stored value does not change**:
#: statements.platform stays lowercase.
#:
#: The same map as IntelliBooks Desktop's `ATTACHMENT_PLATFORM_LABEL`, read in
#: IntelliBooks-Desktop-v3.html on 2026-11-29: {uber:"Uber", bolt:"Bolt",
#: freenow:"FreeNow"}.
PLATFORM_LABELS = {"uber": "Uber", "bolt": "Bolt", "freenow": "FreeNow"}

# Characters Windows refuses in a folder name. The braces are checked
# separately, because they are legal on disk and meaningful here.
_BAD_FOLDER_CHARS = set('<>:"|?*')


class ClientFoldersError(RuntimeError):
    """The setting is missing or malformed. A RuntimeError, as config's are."""


def platform_label(platform: str) -> str:
    """How a platform is written in a client folder path. D13 and D14.

    Matched without regard to case. **A platform outside the map is written as
    it comes**, which is what it always was in a path, and what Desktop does
    with `ATTACHMENT_PLATFORM_LABEL`: the capture app's sidecar platform is
    trusted as it comes, so refusing an unknown one here would stop a statement
    being filed that is filed today.
    """
    return PLATFORM_LABELS.get(str(platform).lower(), platform)


def parse_template(key: str, value, where: str) -> tuple:
    r"""One value, checked and split into its folder segments.

    A path relative to the client folder, `\` or `/` between segments. Refused
    when it is not a string, is empty, carries a drive or a leading separator,
    has an empty, `.`, `..` or padded segment, holds a character Windows refuses
    or a token this key may not carry, or misses one it must. Both PurePath
    flavours are asked about the anchor, `config._is_single_folder_name()`'s
    reasoning: refused on Windows means refused on Linux too.
    """
    if not isinstance(value, str) or not value.strip():
        raise ClientFoldersError(f"{where} is required and must be a folder path "
                                 f"relative to the client folder. It read {value!r}.")
    value = value.strip()
    if pathlib.PureWindowsPath(value).anchor or pathlib.PurePosixPath(value).anchor:
        raise ClientFoldersError(f"{where} must be relative to the client folder, "
                                 f"with no drive and no leading separator. It read "
                                 f"{value!r}.")
    segments = tuple(value.replace("\\", "/").split("/"))
    required, allowed = CLIENT_FOLDER_TOKEN_RULES[key]
    found = set()
    for segment in segments:
        if (segment != segment.strip() or segment in ("", ".", "..")
                or segment.endswith(".")):
            raise ClientFoldersError(
                f"{where} has an empty, '.', '..', padded or dot-ended folder name "
                f"in it, so it could climb out of the client folder or name a "
                f"folder Windows cannot make. It read {value!r}.")
        bare = segment
        for token in CLIENT_FOLDER_TOKENS:
            if token in bare:
                found.add(token)
                bare = bare.replace(token, "")
        if bare != segment and segment not in CLIENT_FOLDER_TOKENS:
            # D17a, Paul's decision of 2026-11-29. IntelliBooks Desktop finds a
            # token only as a whole folder name, so a template like
            # `YE {tax_year}` would file into a folder it can never read back.
            # One rule here rather than reverse matching in two codebases.
            raise ClientFoldersError(
                f"{where} puts a token inside a folder name with other text, "
                f"{segment!r}. Each of {', '.join(CLIENT_FOLDER_TOKENS)} must be a "
                f"whole folder name: where it sits is the firm's choice, but it "
                f"stands alone. For `YE 2027` set tax_year_format to 'ye' instead. "
                f"It read {value!r}.")
        if "{" in bare or "}" in bare:
            raise ClientFoldersError(f"{where} names a token that is not one of "
                                     f"{', '.join(CLIENT_FOLDER_TOKENS)}. It read "
                                     f"{value!r}.")
        if _BAD_FOLDER_CHARS & set(bare):
            raise ClientFoldersError(f"{where} holds a character Windows refuses in "
                                     f"a folder name. It read {value!r}.")
    if found - allowed:
        raise ClientFoldersError(
            f"{where} carries {', '.join(sorted(found - allowed))}, which this "
            f"folder cannot have: nothing can fill it when the pipeline files "
            f"there. It read {value!r}. D3 and D7 of "
            f"2026-11-29_NOTE_client_folder_structure.md say why.")
    if required - found:
        raise ClientFoldersError(
            f"{where} must carry {', '.join(sorted(required - found))}, anywhere in "
            f"the path: where it sits is the firm's choice, but it must be there. "
            f"It read {value!r}.")
    return segments


def parse_block(block, firm_id: str, field: str, firms_json, where: str) -> dict:
    """The whole block, `{key: (segment, ...)}` for every key.

    **A key outside the seven is refused, as is a missing one.** A key the
    pipeline does not know is a setting somebody expected to do something.
    Every key is checked, Desktop's two included, because it is one setting with
    one shape; what differs between the two classes is the start guard.
    """
    if not isinstance(block, dict):
        raise ClientFoldersError(
            f"{field} on firm {firm_id} in {firms_json} is required and must be "
            f"an object holding {', '.join(CLIENT_FOLDER_KEYS)}, each a folder path "
            f"relative to the client folder. It read {block!r}. There is no "
            f"default: the folders inside a client folder are the firm's setting, "
            f"D6 of 2026-11-29_NOTE_client_folder_structure.md. {where}")
    missing = [k for k in CLIENT_FOLDER_KEYS if k not in block]
    unknown = sorted(k for k in block if k not in CLIENT_FOLDER_TOKEN_RULES)
    if missing or unknown:
        raise ClientFoldersError(
            f"{field} on firm {firm_id} in {firms_json} must hold exactly "
            f"{', '.join(CLIENT_FOLDER_KEYS)}. Missing: {', '.join(missing) or 'none'}. "
            f"Not known: {', '.join(unknown) or 'none'}. {where}")
    return {key: parse_template(key, block[key],
                                f"{field}[{key!r}] on firm {firm_id} in {firms_json}")
            for key in CLIENT_FOLDER_KEYS}


#: D17b, Paul's decision of 2026-11-29: how `{tax_year}` is written as a folder
#: name. **The folder name only.** `determine_tax_year()` keeps returning the
#: short form, which stays canonical in the database, in the books and on
#: screen; these are applied where a tax year is written into or read out of a
#: path, and nowhere else. Each entry: (render from start and end year, the
#: pattern that reads a folder name back, giving the start year or end year).
TAX_YEAR_FORMAT_FIELD = "tax_year_format"
TAX_YEAR_SHORT, TAX_YEAR_LONG, TAX_YEAR_YE = "short", "long", "ye"
TAX_YEAR_FORMATS = (TAX_YEAR_SHORT, TAX_YEAR_LONG, TAX_YEAR_YE)
#: What every client folder holds today, and what an absent key means. D17b.
DEFAULT_TAX_YEAR_FORMAT = TAX_YEAR_SHORT
_CANONICAL_RE = re.compile(r"^(\d{4})-(\d{2})$")
_READ_BACK = {
    TAX_YEAR_SHORT: re.compile(r"^(\d{4})-(\d{2})$"),
    TAX_YEAR_LONG: re.compile(r"^(\d{4})-(\d{4})$"),
    TAX_YEAR_YE: re.compile(r"^YE (\d{4})$"),
}


def parse_tax_year_format(value, where: str) -> str:
    """The firm's `tax_year_format`. **Absent is `short`**, D17b: it is what
    every folder holds today. A value present and not one of the three is
    refused, exactly, case included: a format the pipeline does not understand,
    read as one it does, files into folders nothing reads back."""
    if value is None:
        return DEFAULT_TAX_YEAR_FORMAT
    if value not in TAX_YEAR_FORMATS or not isinstance(value, str):
        raise ClientFoldersError(
            f"{where} must be one of {', '.join(repr(f) for f in TAX_YEAR_FORMATS)}, "
            f"or absent for 'short'. It read {value!r}. For a tax year beginning "
            f"6 April 2026 they give 2026-27, 2026-2027 and YE 2027.")
    return value


def format_tax_year(canonical: str, fmt: str) -> str:
    """`2026-27` written as the folder name `fmt` gives. Raises `ValueError` for
    anything not in `determine_tax_year()`'s form, so a value already formatted
    cannot be formatted twice."""
    match = _CANONICAL_RE.match(str(canonical))
    if not match or (int(match.group(1)) + 1) % 100 != int(match.group(2)):
        raise ValueError(f"{canonical!r} is not a tax year in the form 2026-27")
    start = int(match.group(1))
    if fmt == TAX_YEAR_SHORT:
        return canonical
    if fmt == TAX_YEAR_LONG:
        return f"{start}-{start + 1}"
    if fmt == TAX_YEAR_YE:
        return f"YE {start + 1}"
    raise ValueError(f"{fmt!r} is not a tax year format")


def canonical_tax_year(folder_name: str, fmt: str) -> str | None:
    """A year folder's name read back to `2026-27`, or None when it is not a
    tax year written in `fmt`. D17b's reverse-match patterns."""
    match = _READ_BACK[fmt].match(str(folder_name))
    if not match:
        return None
    if fmt == TAX_YEAR_YE:
        end = int(match.group(1))
        start = end - 1
    else:
        start = int(match.group(1))
        end = int(match.group(2))
        if fmt == TAX_YEAR_SHORT and (start + 1) % 100 != end:
            return None
        if fmt == TAX_YEAR_LONG and start + 1 != end:
            return None
    return f"{start}-{str(start + 1)[-2:]}"


def render(segments, *, tax_year: str | None = None,
           platform: str | None = None,
           tax_year_format: str = DEFAULT_TAX_YEAR_FORMAT) -> tuple:
    """Fill a template's `{tax_year}` and `{platform}`. Returns the segments.

    Raises `ValueError` when a token the template carries has no value, or when
    it carries one the pipeline never fills. The platform goes through
    `platform_label()`. **`tax_year` is the canonical `2026-27`** and is written
    in `tax_year_format`, D17b.
    """
    values = {TOKEN_TAX_YEAR: (format_tax_year(tax_year, tax_year_format)
                               if tax_year else None),
              TOKEN_PLATFORM: platform_label(platform) if platform else None}
    rendered = []
    for segment in segments:
        for token, value in values.items():
            if token in segment:
                if not value:
                    raise ValueError(f"the folder template {'/'.join(segments)!r} "
                                     f"needs {token} and none was given")
                segment = segment.replace(token, value)
        if "{" in segment:
            raise ValueError(f"the folder template {'/'.join(segments)!r} holds a "
                             f"token the pipeline does not fill")
        rendered.append(segment)
    return tuple(rendered)


def as_text(segments) -> str:
    """A template as one string, `/` between segments. What the guard records."""
    return "/".join(segments)
