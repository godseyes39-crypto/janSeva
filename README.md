# JanSeva AI — Multilingual Citizen Grievance Management

AI-assisted grievance intake, classification, routing, SLA tracking and escalation for city
administrations. Citizens report civic issues in **English, Hindi or Marathi** (typed, spoken or
with photos/documents); the system detects the language, translates to a canonical English form,
classifies the complaint, scores its priority objectively, detects duplicates, routes it to the
right department/ward officer, tracks the SLA and escalates automatically when it is breached.

```
React + TypeScript SPA  ──►  FastAPI  ──►  AI layer (heuristic | OpenAI)
                                │
                                ├── SQLAlchemy  ──►  SQLite (dev) / PostgreSQL (prod)
                                ├── routing + SLA + escalation engines
                                └── local object storage (/media)
```

## What is implemented

| Area | Details |
| --- | --- |
| Intake | Text, browser speech-to-text, image / document / audio attachments, GPS + address |
| Language | Detection for `en`/`hi`/`mr`, translation to canonical English before analysis |
| AI analysis | Category, subcategory, department hint, summary, sentiment, severity, urgency, affected population, location risk, confidence |
| Priority | `0.40·severity + 0.30·urgency + 0.20·affected + 0.10·location_risk` → LOW/MEDIUM/HIGH/CRITICAL. Sentiment is recorded but never drives priority on its own |
| Routing | Deterministic routing rules first (category / subcategory / ward / priority), AI as a hint, least-loaded available officer preferring the complaint's ward, human override recorded as routing feedback |
| Duplicates | Embedding similarity + recency + category + geographic proximity; duplicates are merged into a master grievance |
| Lifecycle | SUBMITTED → ANALYZING → ASSIGNED → ACKNOWLEDGED → IN_PROGRESS → WAITING_FOR_INFORMATION → RESOLVED / REJECTED → REOPENED / ESCALATED → CLOSED, with full status history |
| SLA | Per category+priority rules, deadlines computed on assignment, background sweep escalates breaches to the next officer level |
| Notifications | In-app notification records for every lifecycle event (email/SMS/WhatsApp adapters are the next step) |
| Explainability | Every grievance stores a human-readable routing reason and the numeric factors behind its priority |
| Analytics | Volume/status/priority/department/category breakdowns, overdue counts, resolution rate, average resolution time, geographic hotspots, satisfaction, AI override accuracy |
| Security | JWT access/refresh tokens, bcrypt passwords, role-based authorization (citizen / officer / department admin / super admin), upload type + size validation, audit log |

## Quick start

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # optional, defaults work out of the box
python -m app.seed              # reference data, officers, demo accounts, sample grievances
uvicorn app.main:app --reload   # http://localhost:8000  (docs at /docs)
```

### Frontend

```bash
cd frontend
npm install
npm run dev                     # http://localhost:5173 (proxies /api to :8000)
```

### Demo accounts

Password for every seeded account: `Password@123`

| Role | Login |
| --- | --- |
| Citizen | `9333333333` |
| Officer (water, ward 12) | `9000000001` |
| Officer (roads/PWD) | `9000000004` |
| Department admin | `9111111111` |
| Super admin | `9222222222` |

Mobile OTP login is also available; in this build `POST /api/v1/auth/send-otp` returns the OTP in the
response (`demo_otp`) instead of sending an SMS.

## AI providers

`AI_PROVIDER=heuristic` (default) runs completely offline and deterministically: keyword//taxonomy
based classification, glossary translation, hashed lexical embeddings for duplicate detection. No API
key and no network access are required, which keeps tests and demos reproducible.

`AI_PROVIDER=openai` with `OPENAI_API_KEY` set swaps in GPT for analysis/translation, Whisper for
audio transcription and vision for image description, with automatic fallback to the heuristic
provider if a call fails. Priority is always recomputed from the objective factors, and the
deterministic routing rules still have the final say on the department — the model only advises.

## Tests and linting

```bash
cd backend && .venv/bin/python -m pytest -q && .venv/bin/ruff check app tests
cd frontend && npm run build
```

`backend/scripts/smoke.sh` exercises the full flow (submit → analyse → route → officer queue →
analytics) against a running server.

## Notable API endpoints

```
POST /api/v1/auth/register | /auth/login | /auth/send-otp | /auth/verify-otp | /auth/refresh
POST /api/v1/grievances                      # submit (analysis runs in the background)
POST /api/v1/grievances/{id}/attachments     # image / audio / document, OCR + transcription
GET  /api/v1/citizens/grievances             # citizen list
GET  /api/v1/grievances/{id} | /by-number/{n} | /{id}/timeline
POST /api/v1/grievances/{id}/feedback | /{id}/reopen
GET  /api/v1/officer/grievances              # filters: status, priority, overdue, search, only_mine
PUT  /api/v1/officer/grievances/{id}/status | /reassign
GET  /api/v1/admin/departments | /categories | /wards | /officers | /routing-rules | /sla-rules
POST /api/v1/admin/sla/run-sweep             # manual SLA sweep
GET  /api/v1/analytics/overview | /hotspots | /satisfaction
GET  /api/v1/notifications
```

## Production notes

The MVP intentionally substitutes lighter equivalents for infrastructure that a deployment would
provide, and each is isolated behind a small module:

| MVP | Production |
| --- | --- |
| SQLite | PostgreSQL (`DATABASE_URL` is the only change) |
| Ward bounding boxes (`app/services/routing.py`) | PostGIS polygons + `ST_Contains` |
| JSON-stored hashed embeddings (`app/services/duplicates.py`) | pgvector + semantic embeddings |
| FastAPI `BackgroundTasks` + asyncio SLA worker (`app/main.py`) | Celery + Redis beat |
| Local filesystem storage (`app/services/media.py`) | S3 / MinIO with signed URLs |
| In-app notifications (`app/services/notifications.py`) | Email/SMS/push/WhatsApp adapters |
