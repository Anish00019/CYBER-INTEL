"""Baseline complaint classification tests."""

from app.ai.classifier import UNKNOWN_CATEGORY, BaselineComplaintClassifier
from app.ai.training_data import INITIAL_CATEGORIES


def test_classifier_detects_financial_fraud_from_fake_bank_transfer() -> None:
    classifier = BaselineComplaintClassifier(threshold=0.25)
    result = classifier.predict(
        "I received a fake bank message asking me to verify my account. "
        "I clicked the URL and transferred ₹25,000."
    )

    assert result.category in {"Financial Fraud", "Phishing"}
    assert result.category in INITIAL_CATEGORIES
    assert result.confidence >= result.threshold
    assert result.is_confident
    assert result.model_name == "tfidf-logistic-regression-v1"


def test_classifier_routes_unclear_text_to_manual_review() -> None:
    classifier = BaselineComplaintClassifier(threshold=0.25)
    result = classifier.predict("hello good morning general feedback about internet speed")

    assert result.category == UNKNOWN_CATEGORY
    assert result.subcategory == "Manual Review"
    assert 0 <= result.confidence <= 1
    assert not result.is_confident


def test_classifier_confidence_is_probability_range() -> None:
    classifier = BaselineComplaintClassifier(threshold=0.25)
    result = classifier.predict("My email account was hacked and the attacker changed my recovery phone number.")

    assert 0 <= result.confidence <= 1
    assert result.category in {*INITIAL_CATEGORIES, UNKNOWN_CATEGORY}
