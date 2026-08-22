"""Transparent risk scoring for cybercrime complaints.

This module is intentionally rule-based and explainable. It does not make legal
conclusions; it prioritizes complaints for authorized human review.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from functools import lru_cache
from typing import Any, Sequence
import re

from app.ai.interfaces import RiskAssessment

RISK_ENGINE_VERSION = "transparent-risk-rules-v1"

CREDENTIAL_KEYWORDS = {
    "password",
    "otp",
    "one time password",
    "pin",
    "cvv",
    "credential",
    "credentials",
    "login",
    "verify account",
    "verify my account",
    "account verification",
    "kyc",
    "net banking",
    "recovery code",
    "two factor",
    "2fa",
}

ACTIVE_THREAT_KEYWORDS = {
    "threat",
    "threatened",
    "blackmail",
    "extort",
    "extortion",
    "stalking",
    "following me",
    "tracking",
    "harass",
    "harassment",
    "abusive",
    "still contacting",
    "ongoing",
    "repeatedly",
    "locked files",
    "ransomware",
    "demanding payment",
}

SENSITIVE_INFO_KEYWORDS = {
    "aadhaar",
    "aadhar",
    "pan",
    "passport",
    "identity document",
    "identity proof",
    "personal data",
    "customer records",
    "confidential",
    "bank account",
    "card details",
    "debit card",
    "credit card",
    "cvv",
    "data leak",
    "leaked",
}

MULTIPLE_VICTIM_KEYWORDS = {
    "multiple victims",
    "many people",
    "several people",
    "group of people",
    "customers",
    "employees",
    "users affected",
    "citizens affected",
    "company-wide",
}

SUSPICIOUS_URL_KEYWORDS = {
    "login",
    "verify",
    "verification",
    "kyc",
    "secure",
    "bank",
    "refund",
    "free",
    "update",
    "support",
    "wallet",
}

CATEGORY_BASE_POINTS = {
    "Financial Fraud": 10,
    "Phishing": 8,
    "Identity Theft": 10,
    "Account Takeover": 10,
    "Cyberstalking": 8,
    "Online Harassment": 6,
    "Malware": 12,
    "Social Engineering": 8,
    "Fake Website": 8,
    "Data Theft": 12,
}


class TransparentRiskEngine:
    """Explainable 0-100 risk scoring engine."""

    version = RISK_ENGINE_VERSION

    def assess(
        self,
        *,
        complaint: Any,
        entities: Sequence[Any],
        related_indicator_count: int = 0,
    ) -> RiskAssessment:
        """Calculate a transparent risk score.

        Args:
            complaint: Complaint-like object with title, description, category,
                amount_lost, url, and optional metadata fields.
            entities: Extracted entity-like objects with entity_type/type and value.
            related_indicator_count: Count of other complaints sharing strong
                indicators such as phone, email, URL, UPI ID, or transaction ID.
        """

        factors: list[str] = []
        score = 0
        text = _combined_text(complaint)
        lowered_text = text.lower()
        entity_types = {_entity_type(entity) for entity in entities}
        urls = [_entity_value(entity) for entity in entities if _entity_type(entity) == "URL"]
        if getattr(complaint, "url", None):
            urls.append(str(getattr(complaint, "url")))

        amount = _max_reported_amount(complaint, entities)
        if amount is not None and amount > 0:
            points = _financial_loss_points(amount)
            score += points
            factors.append(f"Financial loss reported ({_format_inr(amount)}): +{points}")
        elif "MONEY_AMOUNT" in entity_types:
            score += 8
            factors.append("Money amount mentioned but exact value could not be normalized: +8")

        if _contains_any(lowered_text, CREDENTIAL_KEYWORDS):
            score += 15
            factors.append("Credential or account verification compromise indicators reported: +15")

        if _contains_any(lowered_text, ACTIVE_THREAT_KEYWORDS):
            score += 15
            factors.append("Active threat, coercion, harassment, or ongoing harm indicators reported: +15")

        url_points = _url_presence_points(urls)
        if url_points:
            score += url_points
            factors.append(f"Suspicious URL indicator present from local heuristic context: +{url_points}")

        if _contains_any(lowered_text, SENSITIVE_INFO_KEYWORDS) or getattr(complaint, "category", None) in {
            "Identity Theft",
            "Data Theft",
        }:
            score += 12
            factors.append("Sensitive personal, financial, or organizational information exposure indicated: +12")

        if _contains_any(lowered_text, MULTIPLE_VICTIM_KEYWORDS):
            score += 8
            factors.append("Multiple victims or affected-user language reported: +8")

        if {"UPI_ID", "TRANSACTION_ID"}.intersection(entity_types):
            score += 8
            factors.append("Payment rail or transaction identifier detected: +8")

        category = getattr(complaint, "category", None)
        category_points = CATEGORY_BASE_POINTS.get(str(category), 0)
        if category_points:
            score += category_points
            factors.append(f"Category baseline priority for {category}: +{category_points}")

        if related_indicator_count > 0:
            points = min(15, 6 + related_indicator_count * 3)
            score += points
            factors.append(
                f"Potential shared indicator appears in {related_indicator_count} other complaint(s): +{points}"
            )

        if not factors:
            factors.append("No high-risk indicators detected by the transparent rules: +0")

        final_score = max(0, min(100, int(round(score))))
        return RiskAssessment(
            score=final_score,
            level=risk_level_for_score(final_score),
            factors=factors,
            version=self.version,
        )


def risk_level_for_score(score: int) -> str:
    """Map a numeric risk score to a risk level."""

    if score <= 30:
        return "LOW"
    if score <= 60:
        return "MEDIUM"
    if score <= 80:
        return "HIGH"
    return "CRITICAL"


def _combined_text(complaint: Any) -> str:
    parts = [
        getattr(complaint, "title", "") or "",
        getattr(complaint, "description", "") or "",
        getattr(complaint, "incident_type", "") or "",
        getattr(complaint, "contact_info", "") or "",
        getattr(complaint, "category", "") or "",
        getattr(complaint, "subcategory", "") or "",
        getattr(complaint, "url", "") or "",
        getattr(complaint, "upi_id", "") or "",
        getattr(complaint, "transaction_id", "") or "",
    ]
    return "\n".join(str(part) for part in parts if part)


def _entity_type(entity: Any) -> str:
    return str(getattr(entity, "entity_type", getattr(entity, "type", "")))


def _entity_value(entity: Any) -> str:
    return str(getattr(entity, "value", ""))


def _max_reported_amount(complaint: Any, entities: Sequence[Any]) -> Decimal | None:
    amounts: list[Decimal] = []
    complaint_amount = getattr(complaint, "amount_lost", None)
    if complaint_amount is not None:
        try:
            amounts.append(Decimal(str(complaint_amount)))
        except InvalidOperation:
            pass

    for entity in entities:
        if _entity_type(entity) == "MONEY_AMOUNT":
            parsed = _parse_amount(_entity_value(entity))
            if parsed is not None:
                amounts.append(parsed)

    return max(amounts) if amounts else None


def _parse_amount(value: str) -> Decimal | None:
    cleaned = value.lower()
    cleaned = cleaned.replace("₹", " ").replace(",", " ")
    cleaned = re.sub(r"\b(?:rs\.?|inr|rupees)\b", " ", cleaned)
    match = re.search(r"\d+(?:\.\d{1,2})?", cleaned.replace(" ", ""))
    if not match:
        return None
    try:
        return Decimal(match.group(0))
    except InvalidOperation:
        return None


def _financial_loss_points(amount: Decimal) -> int:
    if amount >= Decimal("100000"):
        return 30
    if amount >= Decimal("25000"):
        return 25
    if amount >= Decimal("10000"):
        return 20
    return 15


def _format_inr(amount: Decimal) -> str:
    return f"₹{amount:,.2f}"


def _contains_any(text: str, keywords: set[str]) -> bool:
    return any(keyword in text for keyword in keywords)


def _url_presence_points(urls: Sequence[str]) -> int:
    if not urls:
        return 0
    joined = " ".join(urls).lower()
    suspicious = False
    if "http://" in joined:
        suspicious = True
    if any(keyword in joined for keyword in SUSPICIOUS_URL_KEYWORDS):
        suspicious = True
    if re.search(r"https?://\d{1,3}(?:\.\d{1,3}){3}\b", joined):
        suspicious = True
    if suspicious:
        return 10
    return 5


@lru_cache(maxsize=1)
def get_risk_engine() -> TransparentRiskEngine:
    """Return a singleton transparent risk engine."""

    return TransparentRiskEngine()
