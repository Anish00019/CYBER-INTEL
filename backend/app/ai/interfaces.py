"""AI service interfaces for replaceable CYBER-INTEL components."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ClassificationResult:
    """Complaint classification output.

    `confidence` is the model-produced probability for the selected top class.
    If `is_confident` is false, category/subcategory are set to manual-review
    values while the confidence still reflects the actual top model probability.
    """

    category: str
    subcategory: str
    confidence: float
    is_confident: bool
    model_name: str
    threshold: float


class ComplaintClassifier(Protocol):
    """Interface implemented by complaint classification models."""

    model_name: str

    def predict(self, text: str) -> ClassificationResult:
        """Classify complaint text."""


@dataclass(frozen=True)
class ExtractedEntity:
    """One extracted potential cybercrime indicator."""

    type: str
    value: str
    normalized_value: str | None
    confidence: float
    source: str
    start_char: int | None = None
    end_char: int | None = None

    @property
    def span(self) -> tuple[int, int]:
        """Return a text span, using zero-length fallback for unknown positions."""

        return (self.start_char or 0, self.end_char or 0)


@dataclass(frozen=True)
class RiskAssessment:
    """Transparent risk scoring output."""

    score: int
    level: str
    factors: list[str]
    version: str
