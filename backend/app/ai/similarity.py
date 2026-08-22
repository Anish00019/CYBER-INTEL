"""Semantic similarity detection for cybercrime complaints.

The preferred provider is Sentence Transformers with a lightweight MiniLM model
when it is already available locally. To keep CYBER-INTEL runnable without
network access or paid APIs, the module falls back to a deterministic local
HashingVectorizer embedding provider and clearly labels the method used.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Protocol, Sequence
import math
import re

from sklearn.feature_extraction.text import HashingVectorizer

from app.core.config import get_settings


class EmbeddingProvider(Protocol):
    """Interface for replaceable text embedding providers."""

    model_name: str
    provider_name: str

    def encode(self, text: str) -> list[float]:
        """Encode text into a numeric embedding vector."""


class LocalHashingEmbeddingProvider:
    """Offline fallback embedding provider.

    This is not a transformer model. It is used only when Sentence Transformers
    is unavailable locally, so the prototype remains fully runnable on a normal
    laptop without downloading model files at runtime.
    """

    model_name = "local-hashing-vectorizer-v1"
    provider_name = "local-hashing-vectorizer"

    def __init__(self) -> None:
        self.vectorizer = HashingVectorizer(
            n_features=512,
            alternate_sign=False,
            norm="l2",
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
        )

    def encode(self, text: str) -> list[float]:
        normalized = normalize_similarity_text(text)
        if not normalized:
            return [0.0] * 512
        vector = self.vectorizer.transform([normalized]).toarray()[0]
        return [float(value) for value in vector]


class SentenceTransformerEmbeddingProvider:
    """Sentence Transformer embedding provider.

    It loads with `local_files_only=True` to avoid network calls during normal
    application startup. Users can pre-download the model if they want transformer
    embeddings locally.
    """

    provider_name = "sentence-transformer"

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self.model_name = model_name
        self.model = SentenceTransformer(model_name, local_files_only=True)

    def encode(self, text: str) -> list[float]:
        normalized = normalize_similarity_text(text)
        if not normalized:
            # all-MiniLM-L6-v2 uses 384 dimensions; this fallback is used only
            # for empty text and is not persisted for normal complaints.
            return [0.0] * 384
        vector = self.model.encode(normalized, normalize_embeddings=True)
        return [float(value) for value in vector]


class SimilarityEngine:
    """Complaint embedding and cosine-similarity engine."""

    def __init__(self, provider: EmbeddingProvider) -> None:
        self.provider = provider

    @property
    def method_name(self) -> str:
        return f"{self.provider.provider_name}-cosine"

    @property
    def model_name(self) -> str:
        return self.provider.model_name

    def embed(self, text: str) -> list[float]:
        """Return embedding for text."""

        return self.provider.encode(text)

    def similarity(self, left: Sequence[float], right: Sequence[float]) -> float:
        """Return cosine similarity in range 0..1 for non-negative embeddings."""

        if not left or not right or len(left) != len(right):
            return 0.0
        dot = sum(float(a) * float(b) for a, b in zip(left, right))
        left_norm = math.sqrt(sum(float(value) ** 2 for value in left))
        right_norm = math.sqrt(sum(float(value) ** 2 for value in right))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return max(0.0, min(1.0, dot / (left_norm * right_norm)))


def normalize_similarity_text(text: str) -> str:
    """Normalize text before embedding."""

    text = text or ""
    text = re.sub(r"https?://\S+", " URL ", text, flags=re.IGNORECASE)
    text = re.sub(r"www\.\S+", " URL ", text, flags=re.IGNORECASE)
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", " EMAIL ", text)
    text = re.sub(r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b", " PHONE ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def build_similarity_text(complaint: Any) -> str:
    """Build semantic comparison text from complaint fields."""

    parts = [
        getattr(complaint, "title", "") or "",
        getattr(complaint, "description", "") or "",
        getattr(complaint, "incident_type", "") or "",
        getattr(complaint, "category", "") or "",
        getattr(complaint, "subcategory", "") or "",
    ]
    amount_lost = getattr(complaint, "amount_lost", None)
    if amount_lost is not None:
        parts.append("financial loss reported")
    if getattr(complaint, "url", None):
        parts.append("url involved")
    if getattr(complaint, "upi_id", None):
        parts.append("upi payment identifier involved")
    if getattr(complaint, "transaction_id", None):
        parts.append("transaction identifier involved")
    for item in (getattr(complaint, "extra_metadata", None) or {}).get("ocr_texts", []):
        text = item.get("text") if isinstance(item, dict) else None
        if text:
            parts.append(f"ocr evidence text {text}")
    return "\n".join(str(part) for part in parts if part)


def _load_sentence_transformer_provider() -> EmbeddingProvider | None:
    settings = get_settings()
    if not settings.enable_sentence_transformer:
        return None
    try:
        return SentenceTransformerEmbeddingProvider(settings.embedding_model_name)
    except Exception:
        return None


@lru_cache(maxsize=1)
def get_similarity_engine() -> SimilarityEngine:
    """Return configured similarity engine.

    The function attempts to use Sentence Transformers first, then falls back to
    an offline local embedding provider.
    """

    provider = _load_sentence_transformer_provider() or LocalHashingEmbeddingProvider()
    return SimilarityEngine(provider)
