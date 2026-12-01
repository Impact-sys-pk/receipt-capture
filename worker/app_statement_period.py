r"""The week ending of an Uber weekly statement, read off the document. Step 10br.

**Taken from the Uber statement parser, not written again.** Paul's instruction
of 2026-10-21: "it will be worth looking at our Uber Statement parser as to how
to extract that info instead of reinventing the wheel". The four period helpers
below are copied from
`C:\LastingImpact\uber-phase1-ingestion-worker\worker\pipelines\uber\parser.py`
at that repository's commit `5fef3a4` of 2026-11-22, read 2026-11-27, with their
logic unchanged:

- `_MONTHS`, the month pattern, `Sept` included.
- `_normalise_pdf_text_for_dates()`, for `(cid:NNN)`, `Ħ` and a NUL standing in
  for a colon in a printed PDF.
- `_try_extract_period_from_header()`, the `Weekly Statement {date} 4 am -
  {date} 4 am` headline an original Uber PDF carries.
- `_extract_balance_day_month()` and `_infer_period_year_from_text()`, the
  fallback for a printed PDF with no headline, which takes the starting and
  ending balance lines and accepts only a single seven-day candidate.

**Two things differ from that repository, and both are about the input rather
than the logic.** The text comes from PyMuPDF, which this repository already
installs, rather than `pdfplumber`, which it does not. And the parser there is
not imported: it is a separate repository with its own project, and importing
across the two would make this pipeline depend on a checkout it does not own.

**What is written here and not taken**: `uber_week_ending()` at the bottom,
which joins the two routes and turns a period into a week ending.

## The week ending is the Monday. D35, Paul's decision of 2026-12-01

Uber's week runs from Monday 4am to the next Monday 4am, so the period it
prints ends on a Monday. **The pipeline stores that printed period end, the
Monday**, D35 of `2026-11-29_NOTE_client_folder_structure.md`. It is the date
on the statement, the Uber parser's `period_end`, the date IntelliBooks Desktop's
Import Uber Weeks sends as `week_ending` and posts the week's transactions on,
and the date on the 14 weeks the backfill of 2026-11-30 filed. **The pipeline
replaces a week's file only on an exact `week_ending` match**, D21a, so a
second label for one week files it twice. The seven-day check on the two
printed dates is unchanged.

~~## The week ending is the Sunday. Paul's decision of 2026-11-27~~

~~Uber's week runs from Monday 4am to the next Monday 4am, so the period it
prints ends on a Monday. **The pipeline stores the last full day, the Sunday:
period end minus one day.** That is what the one live `statements` row holds,
written by the capture app: period 6 to 13 April 2026, stored as `2026-04-12`.
The files in `Clients\Shaun Brzyski\Statements\2026-27\uber\` are named by the
Monday instead, and differ from this by a day. Put to Paul with both on
2026-11-27, and he chose the Sunday.~~ **Reversed by D35 on 2026-12-01.** The
`2026-04-12` row is still in the live database and is left as it is.

**Uber only.** Paul's decision of 2026-11-26: a Bolt or FreeNow statement is
marked for review until a real sample exists, and the week ending is supplied
by hand. Nothing here reads either layout.
"""

from __future__ import annotations

import logging
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# --- Copied from uber-phase1-ingestion-worker, commit 5fef3a4. Unchanged. ---

_MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)"


def _normalise_pdf_text_for_dates(text: str) -> str:
    """
    Normalise common print-to-PDF artefacts so date regexes can match:
    - (cid:294) often represents ':'
    - 'Ħ' often substitutes for ':'
    - a NUL character between two digits (e.g. '09<NUL>33') stands for ':'
    """
    t = text or ""
    t = re.sub(r"\(cid:\d+\)", ":", t)
    t = t.replace("Ħ", ":")
    t = re.sub(r"(?<=\d)\x00(?=\d)", ":", t)
    return t


def _try_extract_period_from_header(text: str) -> Optional[Tuple[str, str]]:
    """
    Original Uber PDFs contain a headline period line, e.g.
      Weekly Statement
      22 Dec 2025 4 am - 29 Dec 2025 4 am
    """
    header_patterns = [
        rf"Weekly Statement\s+(\d{{1,2}}\s+{_MONTHS}\s+\d{{4}})\s+\d+\s*(?:am|a\.m\.|AM)\s*-\s*(\d{{1,2}}\s+{_MONTHS}\s+\d{{4}})",
        rf"Weekly Statement\s+(\d{{1,2}}\s+{_MONTHS}\s+\d{{4}}).*?\-\s*(\d{{1,2}}\s+{_MONTHS}\s+\d{{4}})",
    ]

    m = None
    for p in header_patterns:
        m = re.search(p, text, flags=re.IGNORECASE)
        if m:
            break
    if not m:
        return None

    def _norm_month(d: str) -> str:
        s = (d or "").strip()
        s = re.sub(r"\bSept\b", "Sep", s, flags=re.IGNORECASE)
        return s

    start_str = _norm_month(m.group(1))
    end_str = _norm_month(m.group(2))
    start = datetime.strptime(start_str, "%d %b %Y").date()
    end = datetime.strptime(end_str, "%d %b %Y").date()
    return (start.isoformat(), end.isoformat())


def _extract_balance_day_month(
    text: str,
) -> Optional[Tuple[Tuple[int, str], Tuple[int, str]]]:
    """
    Printed PDFs often omit the headline period line, but include:
      Starting balance at Mon 22 Dec, 04:00 ...
      Ending balance at Mon 29 Dec, 04:00 ...
    These do not contain a year.
    """
    sm = re.search(
        rf"Starting balance.*?\b[A-Za-z]{{3}}\s+(\d{{1,2}})\s+({_MONTHS})\s*,\s*\d{{1,2}}:\d{{2}}",
        text,
        flags=re.IGNORECASE,
    )
    em = re.search(
        rf"Ending balance.*?\b[A-Za-z]{{3}}\s+(\d{{1,2}})\s+({_MONTHS})\s*,\s*\d{{1,2}}:\d{{2}}",
        text,
        flags=re.IGNORECASE,
    )
    if not sm or not em:
        return None

    return ((int(sm.group(1)), sm.group(2)), (int(em.group(1)), em.group(2)))


def _infer_period_year_from_text(
    text: str,
    start_dm: Tuple[int, str],
    end_dm: Tuple[int, str],
) -> Optional[Tuple[str, str]]:
    """
    Deterministic inference:
    - Collect all 20xx years appearing anywhere in the statement text.
    - Try candidate end years = {y, y-1, y+1} for each observed year.
    - Build end_date from end day+month + end_year.
    - Build start_date from start day+month + (end_year or end_year-1).
    - Accept only if end_date - start_date == 7 days.
    - Succeed only if exactly one valid candidate exists.
    """
    years = sorted({int(y) for y in re.findall(r"\b(20\d{2})\b", text)})
    if not years:
        return None

    sd, smon = start_dm
    ed, emon = end_dm

    candidates = set()
    for y in years:
        candidates.add(y)
        candidates.add(y - 1)
        candidates.add(y + 1)

    valid: list[tuple[date, date]] = []
    for end_year in sorted(candidates):
        try:
            end_date = datetime.strptime(
                f"{ed:02d} {emon} {end_year}", "%d %b %Y"
            ).date()
        except ValueError:
            continue

        for start_year in (end_year, end_year - 1):
            try:
                start_date = datetime.strptime(
                    f"{sd:02d} {smon} {start_year}", "%d %b %Y"
                ).date()
            except ValueError:
                continue

            if (end_date - start_date) == timedelta(days=7):
                valid.append((start_date, end_date))

    if not valid:
        return None

    # Deterministic tie-break:
    # If multiple 7-day candidates exist, prefer the one whose end year matches
    # the latest year explicitly mentioned anywhere in the PDF text.
    max_year = max(years)
    preferred = [pair for pair in valid if pair[1].year == max_year]

    if len(preferred) == 1:
        start_date, end_date = preferred[0]
        return (start_date.isoformat(), end_date.isoformat())

    # Still ambiguous (or no preferred match) -> hard fail
    return None


# --- Written here. ---------------------------------------------------------

#: How long an Uber week is, start to end. A period of any other length is not
#: a weekly statement and is not given a week ending.
_UBER_WEEK = timedelta(days=7)


def uber_period(text: str) -> Optional[Tuple[str, str]]:
    """(start, end) as ISO dates, by the headline first and the balances second.

    The order is the parser's own: `parse_uber_statement()` tries the headline
    and falls back to the balance lines.
    """
    text = _normalise_pdf_text_for_dates(text)
    period = _try_extract_period_from_header(text)
    if period:
        return period
    balances = _extract_balance_day_month(text)
    if balances:
        return _infer_period_year_from_text(text, *balances)
    return None


def week_ending_for(period: Tuple[str, str]) -> Optional[str]:
    """The Monday, the printed period end, or None for a period not one week.

    D35, Paul's decision of 2026-12-01. ~~The Sunday, period end minus one day,
    his decision of 2026-11-27.~~ See the module docstring for why the Monday.
    """
    start, end = (date.fromisoformat(value) for value in period)
    if end - start != _UBER_WEEK:
        return None
    return end.isoformat()


def pdf_text(path: Path) -> str:
    """Every page's text, joined. Empty where PyMuPDF cannot open the file."""
    import pymupdf

    try:
        with pymupdf.open(path) as document:
            return "\n".join(page.get_text() for page in document)
    except Exception as exc:
        logger.warning(f"could not read the text of {path}: {exc}")
        return ""


def uber_week_ending(path: Path) -> Tuple[Optional[str], Optional[str]]:
    """(week_ending, None), or (None, the reason it could not be read).

    The reason is written for the person reading the Documents tab, because it
    is what goes on the row's review flag.
    """
    path = Path(path)
    if path.suffix.lower() != ".pdf":
        return None, ("the week ending is read only from an Uber PDF, and this is "
                      "a picture, so it needs supplying by hand")
    period = uber_period(pdf_text(path))
    if not period:
        return None, "the statement's period could not be read off the document"
    week_ending = week_ending_for(period)
    if not week_ending:
        return None, (f"the statement's period, {period[0]} to {period[1]}, is not "
                      f"one week, so no week ending was taken from it")
    return week_ending, None
