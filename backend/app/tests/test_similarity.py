"""Similarity detection tests."""

from decimal import Decimal
from types import SimpleNamespace

from app.ai.similarity import LocalHashingEmbeddingProvider, SimilarityEngine, build_similarity_text


def make_complaint(**overrides):
    data = {
        "title": "Fake bank phishing message",
        "description": "I received a fake bank message asking me to verify my account and transfer money.",
        "incident_type": "Online banking fraud",
        "category": "Financial Fraud",
        "subcategory": "Banking Phishing-Linked Fraud",
        "amount_lost": Decimal("25000.00"),
        "url": "http://fake-bank-login.example",
        "upi_id": "demo@upi",
        "transaction_id": "TXN123456789",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_local_similarity_engine_scores_related_complaints_higher_than_unrelated() -> None:
    engine = SimilarityEngine(LocalHashingEmbeddingProvider())
    source = make_complaint()
    related = make_complaint(
        title="Bank account verification fraud",
        description="A fake bank SMS asked me to verify my account through a URL and I lost money.",
    )
    unrelated = make_complaint(
        title="Online harassment on social media",
        description="A user is posting abusive comments and bullying messages on my profile.",
        incident_type="Online harassment",
        category="Online Harassment",
        subcategory="Abusive Messaging",
        amount_lost=None,
        url=None,
        upi_id=None,
        transaction_id=None,
    )

    source_embedding = engine.embed(build_similarity_text(source))
    related_score = engine.similarity(source_embedding, engine.embed(build_similarity_text(related)))
    unrelated_score = engine.similarity(source_embedding, engine.embed(build_similarity_text(unrelated)))

    assert related_score > unrelated_score
    assert 0 <= unrelated_score <= 1
    assert 0 <= related_score <= 1


def test_similarity_text_includes_contextual_fields() -> None:
    complaint = make_complaint()
    text = build_similarity_text(complaint)

    assert "Fake bank phishing message" in text
    assert "Financial Fraud" in text
    assert "financial loss reported" in text
    assert "url involved" in text
