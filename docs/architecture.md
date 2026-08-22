# CYBER-INTEL Architecture

CYBER-INTEL is a defensive cybersecurity prototype that converts unstructured cybercrime complaints into structured investigative intelligence.

```text
React Frontend
      |
      | REST + JWT
      v
FastAPI Backend
      |
      +--------------------+
      |                    |
      v                    v
PostgreSQL           Local AI Pipeline
      |                    |
      |                    +--> Classification
      |                    +--> Named Entity Extraction
      |                    +--> Risk Scoring
      |                    +--> Similarity Detection
      |                    +--> URL Analysis
      |                    +--> Optional OCR
      |
      +--> Audit Logs
      +--> Evidence Metadata
      +--> Case Assignments
      +--> Investigator Notes
      +--> Intelligence Graph
```

## Backend Layers

```text
API endpoint
  -> FastAPI dependency auth/RBAC
  -> Pydantic validation
  -> Service layer
  -> SQLAlchemy ORM
  -> PostgreSQL
```

## Frontend Layers

```text
React Router
  -> AuthProvider
  -> ProtectedRoute
  -> API client with JWT interceptor
  -> Pages and reusable UI components
```

## Security Boundary

Uploaded evidence is stored in a non-public storage directory. The API returns metadata only. AI outputs are assistance recommendations and never legal determinations.
