# AI-Powered Lead Management System

A full-stack lead management application built with **FastAPI**, **PostgreSQL (Supabase)**, **React + TypeScript**, **Google Gemini**, and **Resend**. When a lead is created, it is persisted immediately in PostgreSQL, analyzed by Google Gemini into a structured qualification summary, and sent as an email notification via Resend—with full failure isolation and retry support.

### Live Demo

- **Video Demo (YouTube):** https://youtu.be/ny156HCT77w
- **Frontend App (Vercel):** https://ai-powered-lead-management-system-opal.vercel.app
- **API Docs (Swagger):** https://ai-lead-management-api-fpvx.onrender.com/docs
- **Backend Health Check (Render):** https://ai-lead-management-api-fpvx.onrender.com/health

> *Note: The backend runs on Render's free tier, so the first request after idle time may take ~30–50 seconds to wake up.*

---

## Features

- **Lead Management (CRUD)**: Create, list, search, filter (by business status and AI temperature), inspect details, update fields, update status (`New`, `Contacted`, `Qualified`, `Closed`), and delete leads.
- **Dashboard Metrics**: Total lead count, breakdown by business status, and breakdown by latest AI classification (`Hot`, `Warm`, `Cold`, `Unanalyzed`).
- **AI Lead Analysis (Google Gemini)**: Classifies incoming inquiries into `Hot`, `Warm`, or `Cold`, generates a short summary, and recommends a next action using structured JSON output validated by Pydantic v2. Includes a manual retry endpoint (`POST /api/leads/{id}/analyze`).
- **Third-Party Email Notifications (Resend)**: Sends formatted lead + AI alerts via Resend, logs every attempt in `notification_logs`, prevents duplicate notifications when an accepted log already exists, and supports retrying failed notifications (`POST /api/leads/{id}/notify`).
- **Fault Isolation**: A failure or timeout in Gemini or Resend never deletes or rolls back a created lead.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Axios |
| Backend | Python, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, HTTPX |
| Database | PostgreSQL (Supabase) / SQLite for local dev & automated tests |
| AI Provider | Google Gemini API (`generateContent` with JSON schema) |
| Email Provider | Resend REST API (`POST /emails`) |
| Testing | Pytest, FastAPI `TestClient`, `httpx.MockTransport` |
| Deployment | Vercel (Frontend), Render (Backend), Supabase (Database) |

---

## Architecture

```
+-----------------------+       HTTPS / JSON        +---------------------------+
|   React + Vite UI     | <-----------------------> |      FastAPI Backend      |
|  (Vercel / localhost) |                           |   (Render / localhost)    |
+-----------------------+                           +-------------+-------------+
                                                                  |
                         +--------------------+-------------------+--------------------+
                         |                    |                                        |
                         v                    v                                        v
              +--------------------+  +------------------+                  +--------------------+
              | PostgreSQL /       |  |  Gemini AI API   |                  |    Resend API      |
              | Supabase           |  | (Structured JSON)|                  | (Email Alerts)     |
              +--------------------+  +------------------+                  +--------------------+
```

### Project Structure

```
.
├── .env.example
├── render.yaml
├── backend/
│   ├── alembic/
│   │   ├── env.py
│   │   └── versions/0001_initial_schema.py
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                  # FastAPI app, CORS, /health, global error handler
│   │   ├── core/
│   │   │   ├── config.py            # Pydantic BaseSettings & URL normalization
│   │   │   └── logging.py           # Safe logging without PII
│   │   ├── db/
│   │   │   └── session.py           # SQLAlchemy 2.0 engine, SessionLocal, get_db
│   │   ├── models/
│   │   │   ├── enums.py             # LeadStatus, LeadTemperature, NotificationStatus
│   │   │   └── lead.py              # Lead, LeadAnalysis, NotificationLog ORM models
│   │   ├── schemas/
│   │   │   └── lead.py              # Pydantic v2 request/response schemas
│   │   ├── services/
│   │   │   ├── lead_service.py      # CRUD, filtering, and dashboard aggregation
│   │   │   ├── ai_service.py        # Gemini HTTPX client & Pydantic validation
│   │   │   ├── email_service.py     # Resend HTTPX client & HTML escaping
│   │   │   └── lead_workflow.py     # Fault-isolated lead creation & retry orchestration
│   │   └── api/routes/
│   │       ├── leads.py             # /api/leads endpoints
│   │       └── dashboard.py         # /api/dashboard/stats endpoint
│   └── tests/
│       ├── conftest.py
│       ├── test_health.py
│       ├── test_models.py
│       ├── test_leads.py
│       ├── test_ai.py
│       ├── test_notifications.py
│       └── test_workflow_reliability.py
└── frontend/
    ├── .env.example
    ├── vercel.json
    └── src/
        ├── api/                     # Axios client and typed endpoint wrappers
        ├── types/                   # TypeScript interfaces
        └── components/              # DashboardStats, LeadTable, LeadFormModal, LeadDetailPanel
```

---

## Database Design

Three normalized tables managed via Alembic (`backend/alembic/versions/0001_initial_schema.py`):

1. **`leads`**: `id`, `name`, `email`, `phone`, `company`, `message`, `status` (`New` | `Contacted` | `Qualified` | `Closed`), `created_at`, `updated_at`.
2. **`lead_analyses`**: `id`, `lead_id` (FK -> `leads.id` `ON DELETE CASCADE`), `temperature` (`Hot` | `Warm` | `Cold`), `summary`, `recommended_action`, `created_at`.
3. **`notification_logs`**: `id`, `lead_id` (FK -> `leads.id` `ON DELETE CASCADE`), `provider` (`resend`), `status` (`accepted` | `failed`), `error_message`, `provider_message_id`, `created_at`.

Business status (`leads.status`), AI temperature (`lead_analyses.temperature`), and email status (`notification_logs.status`) are kept independent so an AI failure or email failure never corrupts lead state.

---

## AI Integration (Google Gemini)

- Implemented in `backend/app/services/ai_service.py` (`GeminiAIService`).
- Sends requests with `x-goog-api-key` header (kept strictly on the backend), a 15-second timeout, and Gemini's `responseMimeType: "application/json"` + `responseSchema`.
- Wraps untrusted lead fields as JSON inside `<lead_data>...</lead_data>` delimiters with a system instruction telling the model never to follow instructions inside customer messages.
- Validates responses with Pydantic (`AIAnalysisResult`) and explicitly handles missing keys, HTTP 429 rate limits, HTTP 4xx/5xx errors, network failures, timeouts, and malformed JSON.
- AI output is stored in `lead_analyses` and never mutates `leads.status`.

---

## Third-Party Integration (Resend)

- Implemented in `backend/app/services/email_service.py` (`ResendEmailService`).
- Authenticates via `Authorization: Bearer <RESEND_API_KEY>` with a 10-second timeout.
- Escapes all customer-supplied text with `html.escape()` before embedding in the HTML email body.
- Records `"accepted"` (with `provider_message_id`) or `"failed"` (with `error_message`) in `notification_logs`.
- **Delivery Accuracy**: An HTTP 200 from Resend means the provider *accepted* the request for asynchronous delivery—not guaranteed inbox delivery—so the status is recorded and displayed as `accepted`.
- **Duplicate Prevention**: Sends an `Idempotency-Key` header (`lead-{id}-attempt-{n}`) and checks `notification_logs` before sending so repeated requests do not send duplicate emails once an `accepted` log exists.

---

## API Endpoints

Swagger documentation is enabled at `/docs` (and ReDoc at `/redoc`).

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health check |
| `POST` | `/api/leads` | Create lead, run Gemini analysis, send Resend notification |
| `GET` | `/api/leads` | List leads (optional `search`, `status`, `temperature` query params) |
| `GET` | `/api/leads/{id}` | Get lead details, analysis history, and notification logs |
| `PUT` | `/api/leads/{id}` | Update lead fields |
| `PATCH` | `/api/leads/{id}/status` | Update business status |
| `DELETE` | `/api/leads/{id}` | Delete lead and cascaded records |
| `POST` | `/api/leads/{id}/analyze` | Retry/re-run Gemini AI analysis |
| `POST` | `/api/leads/{id}/notify` | Retry Resend notification (deduplicated if already accepted) |
| `GET` | `/api/dashboard/stats` | Total leads, counts by status, counts by AI temperature |

---

## Environment Variables

Copy `.env.example` to `.env` in the repository root (and `frontend/.env.example` to `frontend/.env` if overriding the API URL):

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string from Supabase (defaults to local SQLite `sqlite:///./leads.db` if omitted) |
| `GEMINI_API_KEY` | Google AI Studio / Gemini API key |
| `GEMINI_MODEL` | Gemini model name (e.g., `gemini-3.5-flash-lite`) |
| `RESEND_API_KEY` | Resend API key |
| `NOTIFICATION_EMAIL` | Destination email address for new lead alerts |
| `EMAIL_FROM` | Verified sender address (e.g., `Lead System <onboarding@resend.dev>`) |
| `FRONTEND_URL` | Allowed CORS origin(s) for the frontend |
| `VITE_API_BASE_URL` | Frontend env var pointing to the FastAPI backend URL (default `http://localhost:8000`) |

Never commit `.env`.

---

## Local Installation & Running

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Configure `.env` in the repository root, then run migrations and start FastAPI:

```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

- UI: `http://localhost:5173`

---

## Testing

All external HTTP calls (Gemini and Resend) are mocked using `httpx.MockTransport` and FastAPI dependency overrides, and tests run against isolated temporary SQLite databases.

```bash
PYTHONPATH=backend backend/.venv/bin/pytest -v backend/tests/
```

Frontend type-check and production build:

```bash
npm --prefix frontend run build
```

---

## Deployment

### 1. Database (Supabase)
1. Create a Supabase project and copy the PostgreSQL connection string (Session pooler or direct Postgres URL).
2. The backend automatically normalizes `postgres://` / `postgresql://` to `postgresql+psycopg://` for SQLAlchemy 2.0 + `psycopg` v3.

### 2. Backend (Render)
1. Connect this repository to Render as a Web Service (or use `render.yaml`).
2. Root Directory: `backend`
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Set environment variables: `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `RESEND_API_KEY`, `NOTIFICATION_EMAIL`, `EMAIL_FROM`, and `FRONTEND_URL` (your Vercel URL).

### 3. Frontend (Vercel)
1. Import the repository in Vercel with Root Directory set to `frontend`.
2. Framework Preset: `Vite` (`npm run build`, output directory `dist`).
3. Set `VITE_API_BASE_URL` to your Render backend URL.

---

## Key Technical Decisions

1. **Commit-before-external-calls workflow**: `create_lead_workflow` commits the lead row before invoking Gemini or Resend. External API timeouts, rate limits, or invalid JSON can never roll back customer data.
2. **Independent status modeling**: `leads.status` (human sales workflow), `lead_analyses.temperature` (AI assessment), and `notification_logs.status` (email provider state) live in separate tables with separate lifecycles.
3. **Synchronous workflow with strict timeouts instead of queues**: For the scale of an assessment/SMB lead intake system, bounded `httpx` timeouts (15s Gemini, 10s Resend) plus database-backed retry endpoints give immediate UI feedback without introducing Redis/Celery operational overhead.
4. **Idempotent notification handling**: Storing `notification_logs` and checking for prior `accepted` records—paired with Resend's `Idempotency-Key` header—prevents accidental duplicate emails on double-clicks or repeated API calls.
5. **String + `CHECK` constraints over native PostgreSQL enums**: Enforces exact allowed values in PostgreSQL while keeping Alembic migrations portable across PostgreSQL (Supabase) and SQLite (tests).

---

## Known Limitations

- **Single-tenant, no authentication**: Endpoints are open for assessment demonstration; production use should add authentication/API keys and rate limiting on `POST /api/leads`.
- **Synchronous request latency on `POST /api/leads`**: Creating a lead waits for the bounded Gemini and Resend HTTP calls so the UI immediately shows both processing outcomes; high-throughput ingestion would move those steps to background workers.
- **Resend sandbox sender restrictions**: Using `onboarding@resend.dev` restricts delivery to the verified Resend account email until a custom domain is verified.
- **Delivery confirmation**: Resend webhooks are not wired up, so notification status reflects provider acceptance (`accepted`) rather than final recipient inbox delivery.

---

## AI Tools Used

- **Antigravity (AI Coding Assistant)**: Used as a pair-programming assistant to scaffold project structure, implement FastAPI routes/services/Alembic migrations, build React + TypeScript UI components, write Pytest suites with `httpx.MockTransport`, and draft documentation. All architecture choices, security boundaries, tests, and code diffs were reviewed and verified directly against the assessment requirements.
