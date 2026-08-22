# Demo Guide

## Start Locally

```bash
cp .env.example .env
# edit DATABASE_URL, POSTGRES_PASSWORD, JWT_SECRET_KEY, DEMO_USER_PASSWORD
```

```bash
cd backend
alembic upgrade head
cd ..
PYTHONPATH=backend python scripts/seed_reference_data.py
PYTHONPATH=backend python scripts/seed_demo_data.py
```

Run backend and frontend in separate terminals:

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

```bash
cd frontend
npm run dev
```

## Demo Accounts

The seed script creates these DEMO / SYNTHETIC DATA accounts:

```text
demo.admin@cyberintel.demo.in
demo.investigator1@cyberintel.demo.in
demo.investigator2@cyberintel.demo.in
demo.citizen1@cyberintel.demo.in ... demo.citizen5@cyberintel.demo.in
```

Password is from `DEMO_USER_PASSWORD` or generated and printed once.

## Suggested SIH Flow

1. Login as citizen.
2. Submit a fake bank phishing/financial fraud complaint.
3. Open complaint details.
4. Show classification, entities, risk factors, URL analysis, similar cases.
5. Login as admin.
6. Assign the complaint to an investigator.
7. Login as investigator.
8. Add internal note, escalate or resolve.
9. Open dashboard and intelligence graph.

All demo data is synthetic and labeled accordingly.
