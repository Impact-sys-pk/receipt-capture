"""
Intellitax Auto-Categorisation Engine
A lightweight, local-only categorisation system with no third-party LLM calls.

Architecture. One numbering, and it is the one in categorise()'s own docstring.
Corrected 2026-09-03 under step 10h: this file numbered its layers three
different ways, here, in categorise() and in the inline comments, so a log line
or a report saying "layer 4" named a different step depending on which set the
reader had in front of them. Rules were missing here altogether.

  Layer 0 - Rules (client-specific overrides, highest priority)
  Layer 1 - Client-level lookup (vendor -> nominal code for one client)
  Layer 2 - Firm-level lookup (vendor -> nominal code by business type)
  Layer 3 - Fuzzy matching against the client's vendor keys
  Layer 4 - Fuzzy matching against the firm's vendor keys
  Layer 5 - AI suggestion (only when enable_ai_fallback is True)

Unmatched is not a layer. It is what is recorded when no layer answered:
match_source "unmatched", confidence "none", needs_review 1, and no code.
"""

import re
import logging
from datetime import datetime
from difflib import SequenceMatcher
from dataclasses import dataclass
from typing import List, Optional
from pathlib import Path

import config
try:
    from openai import OpenAI
except ImportError:
    OpenAI = None
from pydantic import BaseModel, Field
from worker.line_items import LineItem, for_prompt
from . import receipt_accounts
from .receipt_accounts import load_receipt_accounts

logger = logging.getLogger(__name__)


class AiAccountSuggestion(BaseModel):
    """The shape of layer 5's answer, as a class rather than as a schema dict.

    Fixed 2026-09-05, and layer 5 had never once returned an answer before it.
    `client.beta.chat.completions.parse()` parses the reply for the caller ONLY
    when `response_format` is a model class. `openai/lib/_parsing/_completions.py`
    decides that in `has_rich_response_format()`, which returns False for a dict,
    so `maybe_parse_content()` returned None and `message.parsed` was always None.
    The old code passed a dict holding a JSON schema, tested `message.parsed`,
    found nothing every time, and logged "AI response invalid" while the model's
    answer sat unread in `message.content`. Every call was paid for.

    The two descriptions are carried across unchanged from that schema, including
    the deliberate absence of an example code: amendment 198 removed "e.g., 103,
    281" because it contradicted the four-digit list in the same prompt, and an
    example taken from one chart is absent from another client's. The list of
    valid codes in the prompt is the only thing that names a code.
    """

    code: str = Field(description="The account code, taken exactly from the list of valid codes above")
    name: str = Field(description="The account name shown beside that code in the list above")
    # Item 55, Paul's decisions of 2026-11-16. The first of his three
    # questions, asked in the same call as the account rather than in a
    # second one. **Required, with no default**: a default makes the field
    # optional in the schema, and a reply that left it out would then read
    # as "not capital", which is the answer that posts.
    looks_capital: bool = Field(description="True if the purchase looks like a capital item: equipment or tools bought to be kept and used in the business for more than a year, rather than a running cost or something used up. False otherwise. Answer it whatever code you choose.")


# The vendor key rule: NOISE_WORDS, LOCATION_WORDS, DEFAULT_ALIASES,
# normalise_description() and extract_vendor_key(). Moved to normalise.py
# on 2026-11-13 so a script can use it without importing this module, which
# brings config and the openai client. Imported here so every existing
# `from worker.categorisation.engine import ...` gets the same objects.
from .normalise import (  # noqa: E402,F401
    DEFAULT_ALIASES,
    LOCATION_WORDS,
    NOISE_WORDS,
    extract_vendor_key,
    normalise_description,
)


@dataclass
class CategorisationResult:
    """Result of attempting to categorise a transaction.

    The last four fields are filled by `fallback.resolve_against_chart()` after
    categorise() has returned, not by any layer. They carry what the chart check
    did, so a caller can see a substitution without querying the audit row.
    """
    receipt_id: str
    extraction_id: str
    client_id: str
    sector: str
    # The normalised merchant key that the layers look up, "imo" or "apcoa".
    # Always set once a supplier name normalises to anything. Renamed from
    # vendor_code on 2026-09-06: "code" means a four-digit account code
    # everywhere else in this project, and this has never been one.
    vendor_key: Optional[str] = None
    # The row id of the learned mapping a layer matched, and None when nothing
    # matched. Renamed from vendor_key on the same day, which is the half of
    # that correction that matters: the two names were the wrong way round.
    mapping_id: Optional[str] = None
    suggested_code: Optional[str] = None
    suggested_name: Optional[str] = None
    confidence: str = "none"
    match_source: str = "unmatched"
    matched_vendor: Optional[str] = None
    needs_review: bool = True
    # "not_checked" until resolve_against_chart() has run, then one of
    # "no_code", "unreadable_chart", "in_chart", "substituted", "unusable".
    chart_outcome: str = "not_checked"
    # What the layer said, kept only where suggested_code no longer says it.
    original_code: Optional[str] = None
    original_name: Optional[str] = None
    chart_note: Optional[str] = None
    # Item 55. Layer 5's answer to "does it look capital?", and False on
    # every other layer: nothing else asks, which is how every receipt
    # behaved before. `worker.capital.referral_for()` reads it.
    looks_capital: bool = False


def fuzzy_match(query: str, candidates: list[str], threshold: float = 0.70) -> list[tuple[str, float]]:
    """Find candidates that fuzzy-match the query above threshold."""
    matches = []
    for candidate in candidates:
        score = SequenceMatcher(None, query, candidate).ratio()
        if score >= threshold:
            matches.append((candidate, score))
    return sorted(matches, key=lambda x: x[1], reverse=True)


#: Step 10p part two. Nought, so the classifier returns its most likely answer
#: rather than sampling from the distribution.
#:
#: **Not a promise of correctness.** It is a promise that the same receipt
#: produces the same account twice, which is the property step 10m's
#: confirmation rule needs and the one the live probe showed missing.
CLASSIFIER_TEMPERATURE = 0

#: The seed sent with every classifier call. **Named rather than written as a
#: literal at the call site**, per the brief, so it is one value that can be
#: moved deliberately and a reader can see that it never moves by accident.
#:
#: **The number itself carries no meaning and must not be read as though it
#: does.** Any fixed integer would do; what matters is that it is fixed. It is
#: the date this was decided, which is the least mysterious constant available.
#:
#: **A seed is best-effort on OpenAI's side**, which documents it as making
#: sampling deterministic "for the most part" and pairs it with a
#: `system_fingerprint` that can change under the caller. So `temperature=0` is
#: the load-bearing half and this is belt and braces. Said here rather than
#: discovered later from two answers that should have matched.
CLASSIFIER_SEED = 20260912

#: No thinking, always. **Its own constant and not the extractor's**, so the
#: receipt reader's setting can change without reaching this call. Amendment 659:
#: the two settings above are only safe to send at no thinking, because OpenAI's
#: deployment checklist says to remove `temperature` when reasoning effort is
#: not `none`, and without them this call does not answer the same twice, which
#: is Paul's decision of 2026-09-12, amendment 340. Moved to gpt-6-luna on
#: 2026-12-19; gpt-4o took no reasoning setting at all.
CLASSIFIER_REASONING_EFFORT = "none"


class CategorisationEngine:
    """
    Three-layer categorisation engine with optional AI fallback.
    Lookup priority:
      1. Exact match in client lookup → high confidence
      2. Exact match in firm lookup → high confidence
      3. Fuzzy match in client lookup → medium/low confidence
      4. Fuzzy match in firm lookup → medium/low confidence
      5. AI suggestion (if enabled) → low confidence
      6. Unmatched → no confidence
    """

    def __init__(self, repo=None, enable_ai_fallback: bool = False):
        """
        Initialize engine.
        repo: Repository instance for lookups
        enable_ai_fallback: If True, call LLM for unmatched transactions
        """
        self.repo = repo
        self.enable_ai_fallback = enable_ai_fallback
        self.aliases = dict(DEFAULT_ALIASES)

    def vendor_key_for(self, supplier_name: Optional[str]) -> Optional[str]:
        """The key the layers look up, with no lookup and no call. Sub-step 10bs.11.

        A correction no longer runs `categorise()`, but teaching a mapping still
        needs the key of the CORRECTED supplier name, so it has to be derived the
        same way. `categorise()` calls this too, so the two cannot drift.
        """
        if not supplier_name:
            return None
        return extract_vendor_key(normalise_description(supplier_name), self.aliases) or None

    def _first_matching_rule(self, client_id: str, sector: str,
                             vendor_key: str, supplier_name: str) -> Optional[dict]:
        """Layer 0. The first rule that answers for this client and matches.

        **Its parameters are the whole of what a rule can see**, and that is
        the point of it being a function of its own. Paul's decision 1 of
        amendment 559 is that a rule must not match the receipt's line items,
        and decision 5 of amendment 565 is that it matches on the supplier name
        and the vendor key and nothing else. `categorise()` holds the line items
        and the gross; this cannot be handed either.
        `tests/test_receipt_rules.py` holds that on the syntax tree.

        The client's firm comes from the registry, the way both production
        callers already take the sector. Step 10bu.
        """
        firm_id = (config.CLIENTS_BY_ID.get(client_id) or {}).get("firm_id")
        for rule in self.repo.get_client_rules(client_id, firm_id, sector):
            if self._rule_matches(rule, vendor_key, supplier_name):
                return rule
        return None

    def _rule_matches(self, rule: dict, vendor_key: str, detail: str) -> bool:
        """Check if a rule matches the given vendor and detail."""
        # Vendor key must match if specified in rule
        if rule.get("vendor_key") and rule["vendor_key"] != vendor_key:
            return False

        # Check condition
        condition_type = rule.get("condition_type", "contains")
        # ~~"detail"~~, renamed by flag F3, 2026-11-14.
        condition_field = rule.get("condition_field", config.RULE_FIELD_SUPPLIER_NAME)
        condition_value = rule.get("condition_value", "").lower()

        # Get the field to check. **The supplier name or the vendor key and
        # nothing else**, decision 5. ~~Anything other than `detail` was read as
        # the vendor key~~, so a rule on a field nobody can match on matched on
        # the key instead. Step 10bu.
        if condition_field == config.RULE_FIELD_SUPPLIER_NAME:
            field_value = detail.lower()
        elif condition_field == config.RULE_FIELD_VENDOR_KEY:
            field_value = vendor_key.lower()
        else:
            return False

        # Evaluate condition
        if condition_type == "contains":
            return condition_value in field_value
        elif condition_type == "exact_match":
            return condition_value == field_value
        elif condition_type == "startswith":
            return field_value.startswith(condition_value)
        elif condition_type == "regex":
            import re
            try:
                return bool(re.search(condition_value, field_value))
            except Exception:
                return False
        return False

    def categorise(self, receipt_id: str, extraction_id: str, supplier_name: str,
                   client_id: str, sector: str,
                   gross_amount: Optional[float] = None,
                   line_items: Optional[List[LineItem]] = None) -> CategorisationResult:
        """
        Categorise a single receipt through the rules-first engine.
        Returns CategorisationResult with suggested code and confidence.

        Layer 0: Rules (highest priority)
        Layer 1: Client vendor lookup
        Layer 2: Firm vendor lookup
        Layer 3: Fuzzy matching (client)
        Layer 4: Fuzzy matching (firm)
        Layer 5: AI suggestion (if enabled)

        gross_amount and line_items reach layer 5 and no other layer. Layers 0
        to 4 match on the vendor and are unchanged by either. Both default to
        None and both are allowed to be None: ~~a caller that reads an extraction
        back out of the database has the amount but cannot have the item lines,
        because line items are not stored.~~ **Corrected 2026-11-16: they are
        stored**, on `extractions.line_items` as JSON since step 10p on
        2026-09-12, and a caller reading the row back passes
        `line_items.from_json()` of that column, as the recovery sweep in
        `app.py` does. A row written before that date holds NULL, which reads
        back as None.
        """
        if not supplier_name:
            return CategorisationResult(
                receipt_id=receipt_id, extraction_id=extraction_id,
                client_id=client_id, sector=sector,
                confidence="none", match_source="unmatched", needs_review=True
            )

        # Normalise and extract the vendor key
        vendor_key = self.vendor_key_for(supplier_name)

        if not vendor_key:
            return CategorisationResult(
                receipt_id=receipt_id, extraction_id=extraction_id,
                client_id=client_id, sector=sector,
                confidence="none", match_source="unmatched", needs_review=True
            )

        # Layer 0: Check rules first (highest priority). A rule beats a taught
        # mapping because this returns before layer 1 is reached, which is
        # Paul's decision 6 of 2026-11-14 confirmed rather than changed.
        if self.repo:
            rule = self._first_matching_rule(client_id, sector,
                                             vendor_key, supplier_name)
            if rule:
                return CategorisationResult(
                    receipt_id=receipt_id, extraction_id=extraction_id,
                    client_id=client_id, sector=sector,
                    vendor_key=vendor_key, suggested_code=rule["nominal_code"],
                    suggested_name=rule["account_name"],
                    confidence="high", match_source="rule",
                    matched_vendor=rule.get("rule_name"), needs_review=False
                )

        # Layer 1: Exact match in client lookup. By supplier name first, then by
        # key only where every name on the key agrees on the code. Sub-step
        # 10bs.9; the rule is in the repository. `supplier_name` is the string
        # every teaching route stores as `vendor_name`.
        if self.repo:
            client_vendor = self.repo.get_client_vendor(client_id, vendor_key, supplier_name)
            if client_vendor:
                return CategorisationResult(
                    receipt_id=receipt_id, extraction_id=extraction_id,
                    client_id=client_id, sector=sector,
                    vendor_key=vendor_key, mapping_id=client_vendor["mapping_id"],
                    suggested_code=client_vendor["nominal_code"],
                    suggested_name=client_vendor["account_name"],
                    confidence="high", match_source="client",
                    # The variant that answered, not the key. Since 10bs.9 the
                    # name decides the code, so it is what the audit row has to
                    # say. Paul's decision of 2026-11-14, amendment 557.
                    matched_vendor=client_vendor["vendor_name"], needs_review=False
                )

            # Layer 2: Exact match in firm lookup (by business type)
            firm_vendor = self.repo.get_firm_vendor(sector, vendor_key, supplier_name)
            if firm_vendor:
                return CategorisationResult(
                    receipt_id=receipt_id, extraction_id=extraction_id,
                    client_id=client_id, sector=sector,
                    vendor_key=vendor_key, mapping_id=firm_vendor["mapping_id"],
                    suggested_code=firm_vendor["nominal_code"],
                    suggested_name=firm_vendor["account_name"],
                    confidence="high", match_source="firm",
                    # The variant that answered, as at layer 1.
                    matched_vendor=firm_vendor["vendor_name"], needs_review=False
                )

            # Layer 3: Fuzzy match in client lookup
            client_vendors = self.repo.list_client_vendors(client_id)
            if client_vendors:
                fuzzy_results = fuzzy_match(vendor_key, client_vendors, threshold=0.70)
                if fuzzy_results:
                    best_match, score = fuzzy_results[0]
                    # Unchanged by 10bs.9: the most-seen variant on the
                    # matched key. This can return the very mapping layer 1
                    # refused, as `fuzzy_client`; reported to Paul, not decided.
                    matched_vendor = self.repo.get_most_seen_client_vendor(client_id, best_match)
                    if matched_vendor:
                        conf = "medium" if score >= 0.80 else "low"
                        return CategorisationResult(
                            receipt_id=receipt_id, extraction_id=extraction_id,
                            client_id=client_id, sector=sector,
                            vendor_key=vendor_key, mapping_id=matched_vendor["mapping_id"],
                            suggested_code=matched_vendor["nominal_code"],
                            suggested_name=matched_vendor["account_name"],
                            confidence=conf, match_source="fuzzy_client",
                            # The variant that supplied the code, as at layers
                            # 1 and 2, not the key it was found on. Paul's
                            # decision of 2026-11-14, amendment 558.
                            matched_vendor=matched_vendor["vendor_name"],
                            needs_review=True
                        )

            # Layer 4: Fuzzy match in firm lookup
            firm_vendors = self.repo.list_firm_vendors(sector)
            if firm_vendors:
                fuzzy_results = fuzzy_match(vendor_key, firm_vendors, threshold=0.70)
                if fuzzy_results:
                    best_match, score = fuzzy_results[0]
                    matched_vendor = self.repo.get_most_seen_firm_vendor(sector, best_match)
                    if matched_vendor:
                        conf = "medium" if score >= 0.80 else "low"
                        return CategorisationResult(
                            receipt_id=receipt_id, extraction_id=extraction_id,
                            client_id=client_id, sector=sector,
                            vendor_key=vendor_key, mapping_id=matched_vendor["mapping_id"],
                            suggested_code=matched_vendor["nominal_code"],
                            suggested_name=matched_vendor["account_name"],
                            confidence=conf, match_source="fuzzy_firm",
                            # The variant, as at layer 3.
                            matched_vendor=matched_vendor["vendor_name"],
                            needs_review=True
                        )

        # Layer 5: AI suggestion (if enabled)
        if self.enable_ai_fallback:
            ai_result = self._ai_suggest(vendor_key, client_id, supplier_name,
                                         gross_amount, line_items)
            if ai_result:
                return CategorisationResult(
                    receipt_id=receipt_id, extraction_id=extraction_id,
                    client_id=client_id, sector=sector,
                    vendor_key=vendor_key, suggested_code=ai_result.get("code"),
                    suggested_name=ai_result.get("name"),
                    confidence="low", match_source="ai",
                    # No variant answered, so nothing is recorded, as on the
                    # unmatched branch. ~~matched_vendor=vendor_key~~ read as
                    # if a mapping had matched. Paul's decision, 2026-11-14.
                    # The key is on vendor_key above.
                    matched_vendor=None, needs_review=True,
                    looks_capital=ai_result.get("looks_capital") is True,
                )

        # No match
        return CategorisationResult(
            receipt_id=receipt_id, extraction_id=extraction_id,
            client_id=client_id, sector=sector,
            vendor_key=vendor_key, confidence="none", match_source="unmatched", needs_review=True
        )

    def _ai_suggest(self, vendor_key: str, client_id: str,
                    supplier_name: str = "",
                    gross_amount: Optional[float] = None,
                    line_items: Optional[List[LineItem]] = None) -> Optional[dict]:
        """
        Call OpenAI with constrained output to categorise unmatched vendor.

        Args:
            vendor_key: Normalised vendor name. It is a lookup key, built to be
                stable for the exact and fuzzy layers, and it is lossy: rule 8 of
                extract_vendor_key() keeps only the first word once more than two
                remain, so "Canary Hand Car Wash" arrives here as "canary".
            client_id: The client. **Not read here since sub-step 10j.10 on
                2026-09-05**, when layer 5 stopped choosing from this client's
                published chart and started choosing from the 66 accounts
                Intellibills owns and ships. Kept in the signature because it is
                what a later step keys learning on, and because removing it would
                churn five call sites for nothing.
                ~~The client, whose published chart bounds what may be
                suggested.~~ It was the client's sector until 2026-09-04, which
                selected one of three hardcoded lists in the deleted coa.py, and
                then the client id, because the chart a client is on is a
                property of the client and not of its sector. **The chart is now
                what the answer is checked against afterwards rather than what it
                is chosen from**, which is fallback.resolve_against_chart().
            supplier_name: The supplier as it appeared on the receipt. Added
                2026-09-05, on the first run of layer 5 this project has ever
                made. Given "canary" alone the model returned "Software and
                subscriptions", and given "berkeley" it returned "Consultancy
                fees"; both are reasonable readings of the input they were sent.
                The key is kept in the prompt as well, because it is what the
                learned tables are keyed on and what a later correction attaches
                to. Empty is allowed: a receipt can yield a key and no name.
            gross_amount: The total on the receipt, VAT included, where the
                extraction established one. Added 2026-09-05 because the first
                run of layer 5 answered "0081 Motor vehicles - cars - additions"
                for a Halfords receipt: nothing in the prompt said how much had
                been spent, so nothing stopped a small receipt becoming a
                capitalised car. It is named as the gross in the prompt so the
                model is not left to work out whether it is net or gross.
                **This passes the amount and does nothing with it.** There is no
                capitalisation threshold here and there must not be one: Paul's
                ruling of 2026-09-05 is that the five asset accounts are gated on
                amount, ~~and the figure is outstanding item 33 and is not
                decided.~~ **Corrected 2026-11-16.** The figure is decided: £50,
                ~~Paul's decision of 2026-11-16.~~ first decided by Paul on
                2026-09-12, amendment 349, and restated by him on 2026-11-16.
                It is the firm default on the firm
                record, and IntelliBooks Desktop has a Capitalisation threshold
                field per client on Client Settings and the default on Firm
                Settings. **There is still no gate, because nothing decides
                that a purchase is capital.** Paul's order, 2026-11-16: first
                something decides the purchase is an asset by its nature; only
                then is the amount compared with the threshold; and a potential
                capital item is referred to Paul and is never posted by the
                system. Nothing in this pipeline reads the threshold.
                None is allowed and the line is then left out of the prompt.
            line_items: The item lines as they appeared on the receipt. Added
                2026-09-05 for the same run, which answered "7520 Stationery and
                office supplies" for an Asda Wallington receipt: a supermarket
                receipt cannot be read from the supplier name, and what was
                bought is the only thing that distinguishes one from another.
                They come off the extraction call that was already made ~~and are
                not stored anywhere, so a caller reading an extraction back out
                of the database passes None and the line is left out~~.
                **Corrected 2026-11-16: they are stored**, on
                `extractions.line_items` since step 10p on 2026-09-12, and a
                caller reading the row back passes `line_items.from_json()` of
                that column. None or an empty list leaves the line out.

        Returns:
            {code: str, name: str} or None if API fails
        """
        if not OpenAI:
            logger.warning("OpenAI module not available")
            return None

        try:
            # **The accounts a receipt can be, which Intellibills owns and ships,
            # and not this client's published chart.** Sub-step 10j.10, Paul's
            # decision of 2026-09-05, item 152.
            #
            # It was get_eligible_accounts_for_client(client_id) until then, and
            # the reason it is not is one line: a learned vendor mapping is only
            # worth anything in a vocabulary its owner controls. "Halfords is
            # vehicle repairs and servicing" learned against one client's chart
            # is worth nothing to the next client, whose chart is numbered and
            # named differently.
            #
            # **chart.py is not deleted and is not unused.** Its consumer moved:
            # it is now what the chart check in fallback.py tests membership
            # against after this returns, rather than what layer 5 chooses from.
            # That check is what makes an account this client does not hold
            # resolve to its published fallback or reach Review, and until this
            # change it could never fire, because layer 5's answer was always
            # already in the client's chart.
            #
            # client_id is no longer read here and is kept in the signature: it
            # is what a later step keys learning on, and the callers all pass it.
            coa = load_receipt_accounts()
            if not coa:
                logger.warning(
                    "no receipt accounts to suggest from; "
                    f"{receipt_accounts.RECEIPT_ACCOUNTS_PATH.name} could not be read"
                )
                return None

            # What is known about the receipt, one line each, and a line is
            # absent rather than empty where the value is None. An absent line
            # says nothing; "Gross amount on the receipt: None" would be a
            # sentence the model has to interpret.
            facts = [
                f'Supplier as it appeared on the receipt: "{supplier_name or vendor_key}"',
                f'Normalised lookup key: "{vendor_key}"',
            ]
            if gross_amount is not None:
                # Named as the gross so the model does not have to guess. No
                # currency is stated because _ai_suggest() is not given one, and
                # naming the wrong one is worse than naming none.
                facts.append(
                    f"Gross amount on the receipt, VAT included: {gross_amount}"
                )
            if line_items:
                # **`for_prompt()` and not the objects themselves.** From
                # 2026-09-12 these are `LineItem`s with the description and the
                # amount separate, step 10p part one, and formatting them here
                # with an f-string would put a dataclass repr into the prompt.
                # The stored shape and the prompt's wording are two things now,
                # and `worker/line_items.py` is where they meet: the model is
                # shown the printed line it has always been shown, so this step
                # changes where the lines come from and not what the model is
                # looking at.
                rendered = for_prompt(line_items) or []
                lines = chr(10).join(f"  {item}" for item in rendered)
                facts.append(f"Item lines on the receipt:{chr(10)}{lines}")

            # Call OpenAI with constrained output
            client = OpenAI(api_key=config.OPENAI_API_KEY)
            response = client.beta.chat.completions.parse(
                model=config.OPENAI_MODEL,
                messages=[
                    {
                        "role": "user",
                        "content": f"""Categorise this supplier into the most appropriate GL code.

{chr(10).join(facts)}

Valid GL codes:
{chr(10).join(f"- {code}: {name}" for code, name in coa)}

Return the best matching GL code and name.

Also say whether the purchase looks like a capital item: equipment or tools
bought to be kept and used in the business for more than a year, rather than
a running cost or something used up. Choose the GL code from the list above
either way."""
                    }
                ],
                # A model class, not a schema dict. The library only parses the
                # reply when this is a class; a dict means "the caller will parse
                # it", and message.parsed is then always None. See
                # AiAccountSuggestion's docstring for the defect this fixed.
                response_format=AiAccountSuggestion,
                # **Step 10p part two, amendment 340, Paul's decision of
                # 2026-09-12 after running `probe_layer5.py` on live data.**
                #
                # The call passed `model`, `messages` and `response_format` and
                # nothing else, so it sampled at the API default. The probe
                # returned `7113 Business rates` on one receipt and `7110 Rates`
                # on another, for the same supplier, the same 3.80 and the same
                # client.
                #
                # **This does not make the answer right. It makes it the same
                # answer every time**, which is what step 10m needs before a
                # confirmation teaches a permanent firm-wide mapping: otherwise
                # the mapping is taught from whichever of two answers the
                # operator happened to see. Both of the probe's answers were
                # wrong on a parking payment.
                temperature=CLASSIFIER_TEMPERATURE,
                seed=CLASSIFIER_SEED,
                reasoning_effort=CLASSIFIER_REASONING_EFFORT,
            )

            # Parse and validate response
            if response.choices and response.choices[0].message.parsed:
                parsed = response.choices[0].message.parsed
                code = parsed.code
                name = parsed.name

                # Verify code exists in COA
                if any(c[0] == code for c in coa):
                    # Item 55: the capital answer travels beside the code.
                    # The code is still one of the 66 whatever it says.
                    looks_capital = parsed.looks_capital is True
                    logger.info(f"AI categorised {vendor_key} -> {code} {name}"
                                + (", looks capital" if looks_capital else ""))
                    return {"code": code, "name": name,
                            "looks_capital": looks_capital}

            logger.warning(f"AI response invalid for {vendor_key}")
            return None

        except Exception as e:
            logger.warning(f"AI categorisation failed for {vendor_key}: {e}")
            return None
