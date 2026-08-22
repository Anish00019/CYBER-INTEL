"""Train/evaluate the local baseline complaint classifier.

This script uses only DEMO / SYNTHETIC DATA from backend/app/ai/training_data.py.
It does not download external models or call paid APIs.

Run from repository root after installing backend requirements:

    PYTHONPATH=backend python scripts/train_classifier.py
"""

from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline

from app.ai.training_data import TRAINING_EXAMPLES


def main() -> None:
    texts = [example.text for example in TRAINING_EXAMPLES]
    labels = [example.category for example in TRAINING_EXAMPLES]

    model = Pipeline(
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
                LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42, C=4.0),
            ),
        ]
    )

    print("CYBER-INTEL baseline classifier evaluation")
    print("Dataset: DEMO / SYNTHETIC DATA")
    print(f"Examples: {len(texts)}")
    print(f"Categories: {len(Counter(labels))}")
    print()

    predictions = cross_val_predict(model, texts, labels, cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42))
    print(classification_report(labels, predictions, zero_division=0))

    model.fit(texts, labels)
    print("Baseline model trained in memory successfully.")
    print("Runtime API trains lazily from the same synthetic data; no artifact is written in Step 6.")


if __name__ == "__main__":
    main()
