"""Baseline AI complaint classification module.

The first implementation uses TF-IDF features with Logistic Regression. It is
kept behind a small service class so a transformer-based classifier can replace
it later without changing API endpoints.
"""

from functools import lru_cache
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from app.ai.interfaces import ClassificationResult
from app.ai.training_data import INITIAL_CATEGORIES, TRAINING_EXAMPLES
from app.core.config import get_settings

UNKNOWN_CATEGORY = "Unknown / Needs Manual Review"
UNKNOWN_SUBCATEGORY = "Manual Review"

SUBCATEGORY_RULES: dict[str, list[tuple[str, list[str]]]] = {
    "Phishing": [
        ("Banking Phishing", ["bank", "kyc", "debit", "credit", "net banking", "account verify"]),
        ("Credential Phishing", ["password", "login", "credential", "otp", "verify"]),
        ("Delivery or Refund Phishing", ["parcel", "courier", "refund", "delivery"]),
    ],
    "Financial Fraud": [
        ("Banking Phishing-Linked Fraud", ["bank", "verification", "verify", "otp", "account"]),
        ("UPI / Payment Fraud", ["upi", "qr", "transfer", "payment", "transaction"]),
        ("Investment or Loan Fraud", ["investment", "loan", "return", "profit", "processing fee"]),
        ("Online Marketplace Fraud", ["seller", "product", "rental", "advance", "shopping"]),
    ],
    "Identity Theft": [
        ("Document Misuse", ["aadhaar", "pan", "identity proof", "documents"]),
        ("Profile Impersonation", ["fake profile", "photo", "impersonate"]),
    ],
    "Account Takeover": [
        ("Social Media Account Takeover", ["social media", "contacts", "profile"]),
        ("Email Account Takeover", ["email", "mailbox"]),
        ("Banking Account Takeover", ["banking", "recovery", "login"]),
    ],
    "Cyberstalking": [
        ("Repeated Digital Stalking", ["repeated", "tracking", "monitoring", "following"]),
        ("Threatening Cyberstalking", ["threat", "unsafe", "location"]),
    ],
    "Online Harassment": [
        ("Abusive Messaging", ["abusive", "insult", "direct messages"]),
        ("Defamation or Bullying", ["rumors", "defamatory", "bullying", "hateful"]),
        ("Image-Based Harassment", ["morphed", "images", "humiliating"]),
    ],
    "Malware": [
        ("Ransomware", ["ransomware", "encrypted", "locked files"]),
        ("Trojan or Suspicious Application", ["trojan", "unknown apps", "installer", "attachment"]),
    ],
    "Social Engineering": [
        ("Impersonation Call", ["caller", "posed", "pretended", "impersonated"]),
        ("Remote Access Manipulation", ["remote access", "screen sharing"]),
        ("OTP Manipulation", ["otp", "urgency", "fear"]),
    ],
    "Fake Website": [
        ("Cloned Brand Website", ["copies", "cloned", "logo", "brand"]),
        ("Fake Government Portal", ["government", "portal", "application fee"]),
        ("Fake Ecommerce Website", ["ecommerce", "shopping", "discount", "orders"]),
    ],
    "Data Theft": [
        ("Customer Data Exfiltration", ["customer", "records", "database", "export"]),
        ("Confidential File Leak", ["confidential", "company files", "cloud", "documents"]),
        ("Personal Data Breach", ["personal data", "breach", "leaked", "emails"]),
    ],
}


class BaselineComplaintClassifier:
    """TF-IDF + Logistic Regression complaint classifier."""

    model_name = "tfidf-logistic-regression-v1"

    def __init__(self, threshold: float | None = None) -> None:
        settings = get_settings()
        self.threshold = threshold if threshold is not None else settings.classification_confidence_threshold
        self.categories = INITIAL_CATEGORIES
        self.pipeline: Pipeline = Pipeline(
            steps=[
                (
                    "tfidf",
                    TfidfVectorizer(
                        analyzer="char_wb",
                        lowercase=True,
                        strip_accents="unicode",
                        ngram_range=(3, 5),
                        min_df=1,
                        max_features=12000,
                        sublinear_tf=True,
                    ),
                ),
                (
                    "classifier",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                        C=4.0,
                    ),
                ),
            ]
        )
        texts = [example.text for example in TRAINING_EXAMPLES]
        labels = [example.category for example in TRAINING_EXAMPLES]
        self.pipeline.fit(texts, labels)

    def predict(self, text: str) -> ClassificationResult:
        """Classify complaint text and return actual model confidence."""

        normalized_text = normalize_complaint_text(text)
        if not normalized_text:
            return ClassificationResult(
                category=UNKNOWN_CATEGORY,
                subcategory=UNKNOWN_SUBCATEGORY,
                confidence=0.0,
                is_confident=False,
                model_name=self.model_name,
                threshold=self.threshold,
            )

        probabilities = self.pipeline.predict_proba([normalized_text])[0]
        classifier = self.pipeline.named_steps["classifier"]
        classes = list(classifier.classes_)
        top_index = int(probabilities.argmax())
        top_category = str(classes[top_index])
        confidence = float(probabilities[top_index])
        is_confident = confidence >= self.threshold

        if not is_confident:
            return ClassificationResult(
                category=UNKNOWN_CATEGORY,
                subcategory=UNKNOWN_SUBCATEGORY,
                confidence=round(confidence, 4),
                is_confident=False,
                model_name=self.model_name,
                threshold=self.threshold,
            )

        return ClassificationResult(
            category=top_category,
            subcategory=infer_subcategory(top_category, normalized_text),
            confidence=round(confidence, 4),
            is_confident=True,
            model_name=self.model_name,
            threshold=self.threshold,
        )


def normalize_complaint_text(text: str) -> str:
    """Normalize raw complaint text for the classifier."""

    text = text or ""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def infer_subcategory(category: str, text: str) -> str:
    """Infer a transparent keyword-based subcategory for the predicted category."""

    lowered = text.lower()
    for subcategory, keywords in SUBCATEGORY_RULES.get(category, []):
        if any(keyword in lowered for keyword in keywords):
            return subcategory
    return f"General {category}"


@lru_cache(maxsize=1)
def get_complaint_classifier() -> BaselineComplaintClassifier:
    """Return a lazily trained singleton baseline classifier."""

    return BaselineComplaintClassifier()
