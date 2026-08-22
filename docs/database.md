# Database Design

CYBER-INTEL uses PostgreSQL through SQLAlchemy ORM and Alembic migrations.

## Core Tables

```text
roles
users
categories
complaints
entities
evidence
similar_cases
case_assignments
investigator_notes
audit_logs
url_analysis
routing_rules
```

## Key Relationships

- `users.role_id -> roles.id`
- `complaints.citizen_id -> users.id`
- `entities.complaint_id -> complaints.id`
- `evidence.complaint_id -> complaints.id`
- `similar_cases.source_complaint_id -> complaints.id`
- `similar_cases.related_complaint_id -> complaints.id`
- `case_assignments.complaint_id -> complaints.id`
- `case_assignments.investigator_id -> users.id`
- `investigator_notes.complaint_id -> complaints.id`
- `audit_logs.complaint_id -> complaints.id`
- `url_analysis.complaint_id -> complaints.id`

## Stored AI Fields

The `complaints` table stores:

```text
category
subcategory
classification_confidence
risk_score
risk_level
risk_factors
embedding
embedding_model
analysis_version
ai_summary
extra_metadata
```

Embeddings are stored as JSON for prototype portability. A production deployment may use pgvector.
