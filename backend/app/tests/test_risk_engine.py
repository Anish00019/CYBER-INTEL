"""Transparent risk engine tests."""

from decimal import Decimal
from types import SimpleNamespace

from app.ai.risk_engine import TransparentRiskEngine, risk_level_for_score


def make_entity(entity_type: str, value: str) -> SimpleNamespace:
    return SimpleNamespace(entity_type=entity_type, value=value, normalized_value=value.lower())


def test_risk_level_mapping() -> None:
    assert risk_level_for_score(0) == "LOW"
    assert risk_level_for_score(30) == "LOW"
    assert risk_level_for_score(31) == "MEDIUM"
    assert risk_level_for_score(61) == "HIGH"
    assert risk_level_for_score(81) == "CRITICAL"


def test_risk_engine_scores_demo_financial_phishing_as_high() -> None:
    complaint = SimpleNamespace(
        title="Fake bank phishing message",
        description=(
            "I received a fake bank message asking me to verify my account. "
            "I clicked the URL and transferred ₹25,000."
        ),
        incident_type="Online banking fraud",
        amount_lost=Decimal("25000.00"),
        category="Financial Fraud",
        subcategory="Banking Phishing-Linked Fraud",
        contact_info=None,
        url="http://fake-bank-login.example",
        upi_id="demo@upi",
        transaction_id="TXN123456789",
    )
    entities = [
        make_entity("URL", "http://fake-bank-login.example"),
        make_entity("MONEY_AMOUNT", "₹25,000"),
        make_entity("UPI_ID", "demo@upi"),
        make_entity("TRANSACTION_ID", "TXN123456789"),
    ]

    result = TransparentRiskEngine().assess(complaint=complaint, entities=entities)

    assert result.score >= 61
    assert result.level == "HIGH"
    assert any("Financial loss" in factor for factor in result.factors)
    assert any("Credential" in factor for factor in result.factors)
    assert any("URL" in factor for factor in result.factors)


def test_low_signal_complaint_remains_low() -> None:
    complaint = SimpleNamespace(
        title="General online issue",
        description="I saw a confusing post online but no loss or account issue happened.",
        incident_type=None,
        amount_lost=None,
        category="Unknown / Needs Manual Review",
        subcategory=None,
        contact_info=None,
        url=None,
        upi_id=None,
        transaction_id=None,
    )

    result = TransparentRiskEngine().assess(complaint=complaint, entities=[])

    assert result.score <= 30
    assert result.level == "LOW"
    assert result.factors
