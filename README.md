# CYBER-INTEL

**CYBER-INTEL — AI-Powered Cybercrime Complaint Intelligence & Routing System**

CYBER-INTEL is an SIH-ready defensive cybersecurity prototype that helps authorized users convert unstructured cybercrime complaints into structured investigative intelligence. It supports citizen complaint intake, secure evidence metadata, local AI/NLP analysis, risk triage, potentially related case detection, dashboard analytics, assignment workflows, optional OCR, and an intelligence graph.

> AI outputs are assistance/recommendations only. They are not legal conclusions, do not confirm criminality, and must be reviewed by authorized personnel.

---

## Problem Statement

Cybercrime complaints often contain valuable details such as phone numbers, emails, URLs, transaction IDs, UPI IDs, money amounts, screenshots, and threat indicators, but they are submitted as unstructured text or evidence. Manual triage is slow and makes it difficult to prioritize urgent cases or identify potentially related incidents.

## Solution

CYBER-INTEL provides a secure full-stack workflow:

```text
Citizen complaint
  ↓
Authentication + RBAC
  ↓
Classification
  ↓
NER / entity extraction
  ↓
URL analysis
  ↓
Risk scoring
  ↓
Similarity detection
  ↓
Routing / assignment / notes
  ↓
Analytics dashboard + intelligence graph
```

---

## Completed Build Status

All requested ordered steps are implemented:

```text
STEP 1   Project structure + configuration
STEP 2   PostgreSQL + SQLAlchemy models
STEP 3   Authentication + RBAC
STEP 4   Complaint creation and management
STEP 5   Basic frontend
STEP 6   AI classification
STEP 7   NER
STEP 8   Risk engine
STEP 9   Similarity detection
STEP 10  Dashboard
STEP 11  Case management
STEP 12  URL analysis
STEP 13  OCR
STEP 14  Intelligence graph
STEP 15  Testing expansion
STEP 16  Docker
STEP 17  Documentation
```

---

## Tech Stack

### Frontend

```text
React
Vite
TypeScript
Tailwind CSS
React Router
Axios
Recharts
Lucide React
Vitest
Testing Library
```

### Backend

```text
Python
FastAPI
Pydantic
SQLAlchemy
Alembic
JWT authentication
passlib/bcrypt
pytest
```

### Database

```text
PostgreSQL
```

### AI / NLP

```text
scikit-learn
spaCy optional enrichment
Sentence Transformers optional local embeddings
NumPy / Pandas dependencies
Local heuristic engines
Optional Tesseract OCR
```

---

## Architecture

```text
React Frontend
       |
       | REST API + JWT
       v
FastAPI Backend
       |
       +------------------+
       |                  |
       v                  v
 AI Processing       PostgreSQL
       |
       +------------------------------+
       |              |               |
       v              v               v
Classification       NER        Similarity Engine
       |              |               |
       +--------------+---------------+
                      |
                      v
                Risk Engine
                      |
                      v
              Routing / Case Management
```

Detailed docs:

```text
docs/architecture.md
docs/api.md
docs/database.md
docs/ai-models.md
docs/security.md
docs/demo.md
```

---

## User Roles

### CITIZEN

Can:

- Register/login
- Submit complaints
- Upload evidence
- View and track own complaints
- Edit/delete own complaints while status is `NEW`

### INVESTIGATOR

Can:

- Login
- View assigned complaints
- View AI analysis, entities, URL analysis, similar cases, and graph data
- Update status for assigned complaints
- Escalate/resolve assigned cases
- Add internal notes
- View analytics for visible cases

### ADMIN

Can:

- View all complaints
- Assign/reassign cases
- View assignment history
- Manage case status and notes
- View analytics and graph data
- View active investigator lookup for assignment workflows

---

## Core API Endpoints

Base prefix:

```text
/api/v1
```

### Authentication

```text
POST /auth/register
POST /auth/login
POST /auth/token
GET  /auth/me
POST /auth/logout
```

### Complaints

```text
POST   /complaints
GET    /complaints
GET    /complaints/{id}
PUT    /complaints/{id}
DELETE /complaints/{id}
```

### AI Analysis

```text
POST /complaints/{id}/analyze
GET  /complaints/{id}/entities
GET  /complaints/{id}/risk
GET  /complaints/{id}/similar
GET  /complaints/{id}/url-analysis
```

### Evidence + OCR

```text
POST /complaints/{id}/evidence
GET  /complaints/{id}/evidence
POST /complaints/{id}/evidence/{evidence_id}/ocr
```

### Case Management

```text
POST /complaints/{id}/assign
GET  /complaints/{id}/assignments
POST /complaints/{id}/notes
GET  /complaints/{id}/notes
POST /complaints/{id}/status
GET  /users/investigators
```

### Analytics + Graph + Audit

```text
GET /analytics/overview
GET /analytics/categories
GET /analytics/trends
GET /graph/intelligence
GET /audit-logs
```

---

## AI Methodology

### Classification

```text
Character n-gram TF-IDF + Logistic Regression
```

Categories:

```text
Phishing
Financial Fraud
Identity Theft
Account Takeover
Cyberstalking
Online Harassment
Malware
Social Engineering
Fake Website
Data Theft
```

If model confidence is below `CLASSIFICATION_CONFIDENCE_THRESHOLD`, the category becomes:

```text
Unknown / Needs Manual Review
```

### NER

Extracts:

```text
PHONE_NUMBER
EMAIL
URL
MONEY_AMOUNT
UPI_ID
TRANSACTION_ID
DATE
ORGANIZATION
PERSON
USERNAME
```

NER uses transparent rules and optional spaCy enrichment.

### Risk Engine

Explainable scoring from 0–100:

```text
0–30    LOW
31–60   MEDIUM
61–80   HIGH
81–100  CRITICAL
```

Factors include financial loss, credential compromise, active threat, suspicious URLs, sensitive info, multiple victims, payment identifiers, category baseline, and shared indicators.

### Similarity Detection

Preferred model:

```text
sentence-transformers/all-MiniLM-L6-v2
```

Offline fallback:

```text
local-hashing-vectorizer-v1
```

Results are labeled:

```text
Potentially Related Cases
AI-detected potential relationship
```

### URL Analysis

Local defensive heuristics check:

- HTTP/HTTPS
- URL length
- Suspicious keywords
- IP address domains
- Excessive subdomains
- Suspicious encoding/path structure
- URL shorteners
- Punycode/lookalike indicators

The analyzer never visits or attacks URLs.

### OCR

Optional Tesseract OCR supports JPG/PNG screenshots when enabled. TXT evidence can be read through the OCR workflow. If OCR is disabled or unavailable, the API returns a clear installation message.

---

## Database Tables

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

Timestamps use timezone-aware columns and are treated as UTC.

---

## Environment Variables

Copy `.env.example` to `.env` and replace placeholders.

Important values:

```env
DATABASE_URL=postgresql+psycopg://...
JWT_SECRET_KEY=your-long-random-secret
CORS_ORIGINS=http://localhost:5173
MAX_UPLOAD_SIZE_MB=10
UPLOAD_DIR=storage/evidence
CLASSIFICATION_CONFIDENCE_THRESHOLD=0.25
SIMILARITY_THRESHOLD=0.45
ENABLE_OCR=false
TESSERACT_CMD=
POSTGRES_PASSWORD=replace-with-local-postgres-password
DEMO_USER_PASSWORD=replace-with-local-demo-password
```

Generate JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Never commit a real `.env` file.

---

## Run Locally Without Docker

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
cd ..
PYTHONPATH=backend python scripts/seed_reference_data.py
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open:

```text
http://localhost:5173
```

API docs:

```text
http://localhost:8000/docs
```

---

## Run With Docker Compose

Create `.env` first and set at least:

```env
POSTGRES_PASSWORD=your-local-postgres-password
JWT_SECRET_KEY=your-long-random-secret
```

Then run:

```bash
docker compose up --build
```

Services:

```text
frontend  http://localhost:5173
backend   http://localhost:8000
postgres  localhost:5432
```

---

## Demo Data

Seed 50 synthetic demo complaints:

```bash
PYTHONPATH=backend python scripts/seed_demo_data.py
```

The script creates only **DEMO / SYNTHETIC DATA** and demo users:

```text
demo.admin@cyberintel.demo.in
demo.investigator1@cyberintel.demo.in
demo.investigator2@cyberintel.demo.in
demo.citizen1@cyberintel.demo.in ... demo.citizen5@cyberintel.demo.in
```

Password comes from `DEMO_USER_PASSWORD`; if omitted, the script prints a generated password.

---

## Suggested Demo Flow

1. Citizen logs in.
2. Citizen submits fake bank phishing/financial fraud complaint.
3. Backend stores complaint.
4. AI classification runs.
5. NER extracts URL, money, phone, UPI, transaction ID.
6. URL analysis flags suspicious URL indicators.
7. Risk engine assigns HIGH/CRITICAL priority with explainable factors.
8. Similarity detection finds potentially related complaints.
9. Admin assigns case to investigator.
10. Investigator opens case details.
11. Investigator views AI analysis, entities, risk, similar cases, URL analysis, and evidence.
12. Investigator adds internal note and escalates/resolves.
13. Dashboard and graph show aggregate intelligence.

---

## Testing

Backend:

```bash
cd backend
pytest app/tests
```

Frontend:

```bash
cd frontend
npm run build
npm test -- --run
npm audit --audit-level=moderate
```

Current verified results in this workspace:

```text
Backend tests: 27 passed
Frontend test: 1 passed
Frontend audit: 0 vulnerabilities
```

---

## Security Considerations

Implemented:

- bcrypt password hashing
- JWT authentication
- RBAC
- Pydantic validation
- SQLAlchemy ORM
- File type, MIME, signature, and size validation
- Secure filename handling
- Evidence not publicly served
- Environment-based secrets
- CORS configuration
- Audit logging
- Defensive-only URL analysis
- AI output disclaimers

Not included:

- Offensive exploitation
- Malware behavior
- Credential theft
- Unauthorized access functionality
- Public evidence exposure

---

## Limitations

- This is a prototype, not a production law-enforcement system.
- AI models use lightweight local baselines.
- Similarity does not confirm criminal linkage.
- URL analysis is heuristic and local only.
- OCR requires local Tesseract installation and is optional.
- JWT revocation lists and advanced deployment monitoring are future enhancements.

## Future Scope

- pgvector or vector database for scalable embeddings
- Stronger multilingual Hindi/Kannada NLP models
- Production-grade notification workflows
- Advanced role administration UI
- Evidence access approval workflow
- Advanced audit-log search/export controls
- LLM-backed summaries behind a safe service interface
