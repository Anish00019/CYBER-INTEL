"""Named entity extraction for cybercrime complaints.

The extractor combines deterministic defensive rules with optional spaCy support.
It works without downloading external models; if `en_core_web_sm` is installed,
spaCy is used for PERSON, ORGANIZATION, and DATE enrichment.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable
import re

from app.ai.interfaces import ExtractedEntity

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_PATTERN = re.compile(r"\b(?:https?://|www\.)[^\s<>'\"()]+", re.IGNORECASE)
PHONE_PATTERN = re.compile(r"(?<!\d)(?:\+91[-\s]?)?[6-9]\d{9}(?!\d)")
MONEY_PATTERN = re.compile(
    r"(?i)(?:₹\s?\d[\d,]*(?:\.\d{1,2})?|(?:rs\.?|inr)\s?\d[\d,]*(?:\.\d{1,2})?|\d[\d,]*(?:\.\d{1,2})?\s?(?:rupees|rs\.?|inr))"
)
UPI_PATTERN = re.compile(r"\b[A-Za-z0-9._-]{2,128}@[A-Za-z][A-Za-z0-9]{2,64}\b")
TRANSACTION_PATTERN = re.compile(
    r"(?i)\b(?:transaction(?:\s*id)?|txn(?:\s*id)?|utr|reference(?:\s*(?:no|number|id))?|ref(?:\s*no)?)\s*[:#-]?\s*([A-Z0-9][A-Z0-9_/-]{5,})\b"
)
DATE_PATTERNS = [
    re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b"),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),
    re.compile(
        r"(?i)\b\d{1,2}\s+(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\s+\d{2,4}\b"
    ),
]
USERNAME_PATTERNS = [
    re.compile(r"(?<![\w.])@[A-Za-z0-9_][A-Za-z0-9_.]{2,30}\b"),
    re.compile(r"(?i)\b(?:username|user\s*id|handle|profile)\s*[:#-]?\s*([A-Za-z0-9_.-]{3,50})\b"),
]
ORG_PATTERN = re.compile(
    r"\b([A-Z][A-Za-z0-9&.-]*(?:\s+[A-Z][A-Za-z0-9&.-]*){0,4}\s+(?:Bank|Police|Company|Ltd|Limited|Pvt|Corporation|Corp|Finance|Wallet|Telecom|University|College|Portal))\b"
)
PERSON_PATTERN = re.compile(
    r"\b(?:(?i:mr\.?|mrs\.?|ms\.?|miss|person named|called|by|from))\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})\b"
)

SPACY_LABEL_MAP = {
    "PERSON": "PERSON",
    "ORG": "ORGANIZATION",
    "DATE": "DATE",
}

ENTITY_ORDER = {
    "EMAIL": 1,
    "URL": 2,
    "PHONE_NUMBER": 3,
    "MONEY_AMOUNT": 4,
    "UPI_ID": 5,
    "TRANSACTION_ID": 6,
    "DATE": 7,
    "ORGANIZATION": 8,
    "PERSON": 9,
    "USERNAME": 10,
}


class RuleBasedEntityExtractor:
    """Extract cybercrime-relevant entities with transparent rules."""

    model_name = "rules-spacy-optional-v1"

    def extract(self, text: str) -> list[ExtractedEntity]:
        """Extract entities from text.

        Returned entities are potential investigative indicators. They should be
        reviewed by authorized users before being treated as confirmed facts.
        """

        normalized_text = text or ""
        entities: list[ExtractedEntity] = []

        emails = self._extract_simple("EMAIL", EMAIL_PATTERN, normalized_text, 0.99)
        urls = self._extract_simple("URL", URL_PATTERN, normalized_text, 0.98)
        phones = self._extract_simple("PHONE_NUMBER", PHONE_PATTERN, normalized_text, 0.96)
        money = self._extract_simple("MONEY_AMOUNT", MONEY_PATTERN, normalized_text, 0.95)
        dates = self._extract_dates(normalized_text)
        transactions = self._extract_transaction_ids(normalized_text)

        protected_spans = [entity.span for entity in emails + urls]
        upi_ids = [
            entity
            for entity in self._extract_simple("UPI_ID", UPI_PATTERN, normalized_text, 0.96)
            if not _overlaps_any(entity.span, protected_spans)
        ]
        usernames = [
            entity
            for entity in self._extract_usernames(normalized_text)
            if not _overlaps_any(entity.span, protected_spans)
        ]

        entities.extend(emails)
        entities.extend(urls)
        entities.extend(phones)
        entities.extend(money)
        entities.extend(upi_ids)
        entities.extend(transactions)
        entities.extend(dates)
        entities.extend(self._extract_organizations(normalized_text))
        entities.extend(self._extract_persons(normalized_text))
        entities.extend(usernames)
        entities.extend(self._extract_spacy_entities(normalized_text, protected_spans=protected_spans))

        return _deduplicate_entities(entities)

    def _extract_simple(
        self,
        entity_type: str,
        pattern: re.Pattern[str],
        text: str,
        confidence: float,
    ) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in pattern.finditer(text):
            value = _strip_trailing_punctuation(match.group(0))
            start, end = match.span(0)
            end = start + len(value)
            entities.append(
                ExtractedEntity(
                    type=entity_type,
                    value=value,
                    normalized_value=normalize_entity_value(entity_type, value),
                    confidence=confidence,
                    source="RULES",
                    start_char=start,
                    end_char=end,
                )
            )
        return entities

    def _extract_dates(self, text: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for pattern in DATE_PATTERNS:
            entities.extend(self._extract_simple("DATE", pattern, text, 0.88))
        return entities

    def _extract_transaction_ids(self, text: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in TRANSACTION_PATTERN.finditer(text):
            value = _strip_trailing_punctuation(match.group(1))
            start, end = match.span(1)
            end = start + len(value)
            entities.append(
                ExtractedEntity(
                    type="TRANSACTION_ID",
                    value=value,
                    normalized_value=normalize_entity_value("TRANSACTION_ID", value),
                    confidence=0.94,
                    source="RULES",
                    start_char=start,
                    end_char=end,
                )
            )
        return entities

    def _extract_usernames(self, text: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for pattern in USERNAME_PATTERNS:
            for match in pattern.finditer(text):
                value = match.group(1) if match.lastindex else match.group(0)
                value = _strip_trailing_punctuation(value)
                start, end = match.span(1) if match.lastindex else match.span(0)
                end = start + len(value)
                entities.append(
                    ExtractedEntity(
                        type="USERNAME",
                        value=value,
                        normalized_value=normalize_entity_value("USERNAME", value),
                        confidence=0.86,
                        source="RULES",
                        start_char=start,
                        end_char=end,
                    )
                )
        return entities

    def _extract_organizations(self, text: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in ORG_PATTERN.finditer(text):
            value = _strip_trailing_punctuation(match.group(1))
            start, end = match.span(1)
            end = start + len(value)
            entities.append(
                ExtractedEntity(
                    type="ORGANIZATION",
                    value=value,
                    normalized_value=normalize_entity_value("ORGANIZATION", value),
                    confidence=0.78,
                    source="RULES",
                    start_char=start,
                    end_char=end,
                )
            )
        return entities

    def _extract_persons(self, text: str) -> list[ExtractedEntity]:
        entities: list[ExtractedEntity] = []
        for match in PERSON_PATTERN.finditer(text):
            value = _strip_trailing_punctuation(match.group(1))
            lowered_value = value.lower()
            if lowered_value in {"account", "bank", "police"} or lowered_value.endswith(
                (" bank", " police", " company", " ltd", " limited", " finance", " portal")
            ):
                continue
            start, end = match.span(1)
            end = start + len(value)
            entities.append(
                ExtractedEntity(
                    type="PERSON",
                    value=value,
                    normalized_value=normalize_entity_value("PERSON", value),
                    confidence=0.72,
                    source="RULES",
                    start_char=start,
                    end_char=end,
                )
            )
        return entities

    def _extract_spacy_entities(self, text: str, *, protected_spans: Iterable[tuple[int, int]]) -> list[ExtractedEntity]:
        nlp = _load_spacy_pipeline()
        if nlp is None or not text.strip():
            return []

        protected = list(protected_spans)
        entities: list[ExtractedEntity] = []
        doc = nlp(text)
        for ent in doc.ents:
            mapped_type = SPACY_LABEL_MAP.get(ent.label_)
            if mapped_type is None:
                continue
            if _overlaps_any((ent.start_char, ent.end_char), protected):
                continue
            value = _strip_trailing_punctuation(ent.text)
            if not value:
                continue
            entities.append(
                ExtractedEntity(
                    type=mapped_type,
                    value=value,
                    normalized_value=normalize_entity_value(mapped_type, value),
                    confidence=0.8,
                    source="SPACY",
                    start_char=ent.start_char,
                    end_char=ent.start_char + len(value),
                )
            )
        return entities


def normalize_entity_value(entity_type: str, value: str) -> str:
    """Return a normalized value used for deduplication and graphing."""

    value = _strip_trailing_punctuation(value).strip()
    if entity_type in {"EMAIL", "URL", "UPI_ID", "USERNAME"}:
        return value.lower()
    if entity_type == "PHONE_NUMBER":
        digits = re.sub(r"\D", "", value)
        if digits.startswith("91") and len(digits) == 12:
            digits = digits[2:]
        return digits
    if entity_type == "MONEY_AMOUNT":
        return re.sub(r"\s+", "", value).upper()
    if entity_type == "TRANSACTION_ID":
        return value.upper()
    return re.sub(r"\s+", " ", value).strip()


def _strip_trailing_punctuation(value: str) -> str:
    return value.strip().rstrip(".,;:!?)\"'")


def _overlaps_any(span: tuple[int, int], spans: Iterable[tuple[int, int]]) -> bool:
    start, end = span
    return any(start < other_end and end > other_start for other_start, other_end in spans)


def _deduplicate_entities(entities: list[ExtractedEntity]) -> list[ExtractedEntity]:
    """Deduplicate by type and normalized value while preserving useful order."""

    ordered = sorted(
        entities,
        key=lambda entity: (
            entity.start_char if entity.start_char is not None else 10**9,
            ENTITY_ORDER.get(entity.type, 99),
            -entity.confidence,
        ),
    )
    selected: list[ExtractedEntity] = []
    seen: set[tuple[str, str]] = set()
    for entity in ordered:
        key = (entity.type, entity.normalized_value or entity.value.lower())
        if key in seen:
            continue
        seen.add(key)
        selected.append(entity)
    return selected


@lru_cache(maxsize=1)
def _load_spacy_pipeline():  # type: ignore[no-untyped-def]
    """Load spaCy pipeline if available, otherwise return None.

    The project remains functional without an external spaCy model. Installing
    `en_core_web_sm` improves PERSON/ORGANIZATION/DATE extraction.
    """

    try:
        import spacy
    except Exception:
        return None

    try:
        return spacy.load("en_core_web_sm")
    except Exception:
        try:
            nlp = spacy.blank("en")
            ruler = nlp.add_pipe("entity_ruler")
            ruler.add_patterns(
                [
                    {"label": "ORG", "pattern": [{"IS_TITLE": True}, {"LOWER": "bank"}]},
                    {"label": "ORG", "pattern": [{"IS_TITLE": True}, {"LOWER": "police"}]},
                    {"label": "ORG", "pattern": [{"IS_TITLE": True}, {"LOWER": "company"}]},
                ]
            )
            return nlp
        except Exception:
            return None


@lru_cache(maxsize=1)
def get_entity_extractor() -> RuleBasedEntityExtractor:
    """Return a singleton entity extractor."""

    return RuleBasedEntityExtractor()
