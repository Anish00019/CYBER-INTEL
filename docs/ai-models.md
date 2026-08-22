# AI Models and Methodology

All AI/NLP modules are local and defensive.

## Classification

Baseline:

```text
Character n-gram TF-IDF + Logistic Regression
```

Categories:

```text
Phishing, Financial Fraud, Identity Theft, Account Takeover, Cyberstalking,
Online Harassment, Malware, Social Engineering, Fake Website, Data Theft
```

If confidence is below `CLASSIFICATION_CONFIDENCE_THRESHOLD`, the complaint is labeled:

```text
Unknown / Needs Manual Review
```

## NER

Rule-based extraction plus optional spaCy enrichment for:

```text
PHONE_NUMBER, EMAIL, URL, MONEY_AMOUNT, UPI_ID, TRANSACTION_ID,
DATE, ORGANIZATION, PERSON, USERNAME
```

## Risk Engine

Transparent weighted rules produce 0-100:

```text
LOW, MEDIUM, HIGH, CRITICAL
```

Every score includes human-readable factors.

## Similarity

Preferred provider:

```text
Sentence Transformers all-MiniLM-L6-v2
```

Offline fallback:

```text
local-hashing-vectorizer-v1
```

Results are labeled only as potentially related.

## URL Analysis

Local heuristics check structure, keywords, scheme, IP-address domains, subdomains, encodings, and shorteners. The analyzer does not visit URLs.

## OCR

Optional Tesseract OCR supports JPG/PNG screenshots when enabled. TXT evidence can be read through the same OCR workflow. PDF OCR is documented as future work unless a local PDF renderer is added.
