# FlyRank Widget Platform

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00?logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Alembic](https://img.shields.io/badge/Alembic-1.20-405B73)](https://alembic.sqlalchemy.org/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://docs.docker.com/compose/)

[![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-F7DF1E?logo=javascript&logoColor=black)](app/static/widget.v2.js)
[![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)](demo/index.html)
[![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css&logoColor=white)](demo/style.css)
[![JWT](https://img.shields.io/badge/Auth-JWT-7348A9?logo=jsonwebtokens&logoColor=white)](app/core/security.py)
[![pytest](https://img.shields.io/badge/Tests-pytest-0A9EDC?logo=pytest&logoColor=white)](tests/)
[![Ruff](https://img.shields.io/badge/Code_style-Ruff-D7FF64?logo=ruff&logoColor=black)](pyproject.toml)

A platform that lets customers create a form, embed it on another website with **one script tag**, and collect leads through a protected public API. Every accepted enquiry is validated, enriched where possible, stored, and made available to its owner through tenant-isolated dashboard endpoints.

Built for the **FlyRank Backend Track capstone**. Stages **1–6 are implemented**: widget management, public capture, abuse protection, provider fallback, background notifications, embeddable delivery and reporting.

> **Local demonstration.** Casa Sur is a fictional property agency. Demo contact details are invented, location data is simulated by default, and notifications are written to the console rather than sent to real recipients.

![From widget configuration and one script tag to protected capture and background processing](docs/assets/lead-capture-flow.svg)

---

## What the platform does

| User | What they can do |
|---|---|
| **Widget owner** | Sign in, create and configure widgets, retrieve an embed snippet, manage their own forms and deactivate them. |
| **Website visitor** | Complete the embedded form and receive a clear confirmation or an actionable error. No platform account is needed. |
| **Widget owner reviewing leads** | Browse submissions, filter by date, inspect individual leads, view country/day statistics and check notification status. |
| **Background worker** | Process stored notification jobs, retry temporary failures and record a permanent failure alert when attempts are exhausted. |

The backend guarantees that each customer can only access their own widgets, leads, statistics and jobs. The public configuration contains only the information required to render the form.

**Implementation details worth exploring:**

- **Retries without duplicate leads.** An idempotency key and a content hash distinguish a repeated submission from a conflicting request. A PostgreSQL advisory lock serialises concurrent retries; the database also enforces uniqueness.
- **Lead and notification stored together.** A transactional outbox commits the submission and its notification job atomically. If inserting the job fails, the lead is rolled back too.
- **Dependencies that can fail safely.** Geolocation tries provider A, then B. If both fail, the enquiry is still saved without location data. Notification delivery never runs in the submission request.
- **Recoverable background processing.** Workers claim jobs with `FOR UPDATE SKIP LOCKED`. Expiring leases allow recovery after a crash; ownership tokens prevent an old worker from acknowledging a newly claimed job.
- **Tenant isolation in queries and schema.** Private queries always scope by customer. Composite foreign keys prevent submissions or jobs from being assigned to another customer's records.
- **Abuse controls shared across processes.** Rate-limit counters live in PostgreSQL, not application memory. A honeypot blocks basic spam, and request size is checked even for chunked uploads.

## Technology stack

The badges above highlight the main technologies. The complete application stack is below; exact installed versions are recorded in [requirements.lock](requirements.lock) and [requirements-dev.lock](requirements-dev.lock).

| Area | Technology | Role |
|---|---|---|
| Language | **Python 3.12** | Backend, worker, seed and tooling. |
| HTTP API | **FastAPI**, **Starlette** | Routes, dependency injection, middleware, CORS and OpenAPI documentation. |
| ASGI server | **Uvicorn** | Serves the API. Proxy headers are disabled for the local setup. |
| Validation | **Pydantic 2**, **email-validator** | Request schemas, widget configuration and email validation. |
| Configuration | **pydantic-settings**, **python-dotenv** | Environment-based configuration and local settings. |
| Database | **PostgreSQL 16** | Persistent records, JSONB, locks, constraints, outbox and rate-limit state. |
| Data access | **SQLAlchemy 2**, **Psycopg 3** | ORM, transactions and PostgreSQL driver. |
| Migrations | **Alembic** | Versioned schema and demo-data migrations. |
| Authentication | **PyJWT**, **pwdlib**, **Argon2id** | Signed access tokens and password hashing. |
| Outbound HTTP | **HTTPX2** | Geolocation requests and integration smoke checks. |
| Geolocation | **ip-api.com**, **ipapi.co** | Primary and fallback providers, with deterministic local substitutes. |
| Embed runtime | **Vanilla JavaScript**, **Shadow DOM**, **Fetch API**, **Web Crypto** | Isolated form rendering, cross-origin submission and secure request keys. |
| Demo website | **HTML5**, **CSS3** | Responsive, dependency-free customer website. |
| Containers | **Docker**, **Docker Compose** | API, worker, migrations, demo and database services. |
| Testing | **pytest**, **FastAPI TestClient**, **HTTPX2 MockTransport** | PostgreSQL integration, concurrency and provider-failure tests. |
| Quality and packaging | **Ruff**, **pip**, **setuptools** | Linting, formatting, dependency installation and Python packaging. |

No JavaScript framework, external queue or real CDN is required. PostgreSQL provides the durable job queue and shared rate-limit storage.

## Architecture

One Python image is reused for the API, worker, migrations and demo server. PostgreSQL is a separate service, and the customer website runs on a different origin to exercise real browser CORS behaviour.

```mermaid
flowchart LR
    V["Visitor<br/>customer website :5500"] --> W["Versioned JavaScript widget<br/>Shadow DOM"]
    W --> C["Public configuration<br/>short cache + ETag"]
    W -- "JSON + idempotency key" --> API
    O["Widget owner"] -- "Bearer JWT" --> PRIVATE["Private API<br/>widgets, leads, statistics"]
    subgraph APP["FastAPI :8000"]
        API["Public submission API"] --> CHECK["Validation, rate limit<br/>honeypot, idempotency"]
        CHECK --> GEO["Geolocation A → B<br/>continue without geo on failure"]
    end
    GEO --> DB[("PostgreSQL 16<br/>lead + job, one transaction")]
    PRIVATE --> DB
    DB --> WORKER["Worker<br/>leases, retries, final alert"]
    WORKER --> LOG["Local notification log"]
```

The code separates **HTTP and validation**, **business rules**, **queries**, and **persistence**. The authenticated user's tenant is loaded from PostgreSQL; a tenant ID supplied by a visitor never determines record ownership.

The browser widget renders customer text through DOM APIs rather than interpolating HTML. Its styles are contained in a Shadow DOM tree, with inline and popover layouts, light/dark themes, keyboard focus and English status messages.

## Run locally

### Docker Compose

You need **Docker with Compose** and **Python 3**. Run these commands from the directory containing this README.

```bash
# First run only. Skip this command if .env already exists.
python3 scripts/init_env.py

# Start PostgreSQL, apply migrations, and start the API, worker and demo.
docker compose up --build -d api worker demo

# Create the two demo customers, users and example widgets.
docker compose exec api python -m app.seed

# Print the demo link with its public widget ID already selected.
docker compose exec api python scripts/demo_url.py
```

| Service | Address |
|---|---|
| API documentation | [localhost:8000/docs](http://localhost:8000/docs) |
| OpenAPI schema | [localhost:8000/openapi.json](http://localhost:8000/openapi.json) |
| Customer demo website | [localhost:5500](http://localhost:5500) |
| API and database health | [localhost:8000/health](http://localhost:8000/health) |
| PostgreSQL for local tools | `localhost:55432` |

Open the HTTP demo link printed by `demo_url.py`. The two different ports are intentional: the widget makes cross-origin requests from the customer website to the API.

```bash
docker compose logs -f worker
docker compose stop
docker compose up -d api worker demo
```

Records survive restarts in the `postgres_data` volume. Changing a database password in `.env` does not update an existing PostgreSQL user; update the database credentials separately when needed.

### Demo accounts

| Email | Customer | Password source |
|---|---|---|
| `admin.a@example.com` | Property Agency A | `DEMO_PASSWORD_A` in your local `.env`. |
| `admin.b@example.com` | Academy B | `DEMO_PASSWORD_B` in your local `.env`. |

Passwords are generated randomly, stored as Argon2id hashes and never printed by the seed.

In Swagger UI, call `POST /api/auth/login` with an email and password, copy `access_token`, and use the **Authorize** button to set the Bearer token. Then create a widget or browse the example owner's data.

### Python development

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.lock
.venv/bin/python -m pip install --no-deps -e .
docker compose up -d db
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m app.seed
.venv/bin/python -m uvicorn app.main:app --reload --no-proxy-headers
# In another terminal:
.venv/bin/python -m app.worker
```

If you move the project, reinstall its editable package. Using `python -m` avoids relying on virtualenv console scripts that may still reference the previous path.

## Create and embed a widget

Example body for `POST /api/widgets`:

```json
{
  "kind": "contact",
  "title": "Find your next home",
  "description": "Tell us what you are looking for.",
  "button_text": "Send enquiry",
  "fields": [
    {"name": "name", "label": "Name", "type": "text", "max_length": 100},
    {"name": "email", "label": "Email", "type": "email"},
    {"name": "message", "label": "Message", "type": "textarea", "required": false, "max_length": 2000}
  ],
  "display_options": {"placement": "inline", "theme": "light"},
  "is_active": true
}
```

Retrieve `GET /api/widgets/{id}/snippet` and paste the returned line into the customer website:

```html
<script async src="http://localhost:8000/assets/widget.v2.js?id=PUBLIC_WIDGET_UUID"></script>
```

The script loads the configuration, renders the form and handles submission automatically. JavaScript has a one-year immutable cache; configuration has a 30-second cache and supports ETag/304 responses. New code uses a new bundle URL: **v2 is the English-language widget**. The previous v1 bundle remains available for existing snippets.

## API overview

### Owner endpoints

Except login, these routes require `Authorization: Bearer <token>`.

| Method | Route | Purpose |
|---|---|---|
| POST | `/api/auth/login` | Obtain a time-limited JWT. |
| GET | `/api/auth/me` | Read the current user and tenant. |
| POST / GET | `/api/widgets` | Create or list your widgets. |
| GET / PATCH / DELETE | `/api/widgets/{id}` | Read, update or delete your widget. |
| GET | `/api/widgets/{id}/snippet` | Get the embed snippet. |
| GET | `/api/widgets/{id}/submissions` | List leads with pagination and date filters. |
| GET | `/api/widgets/{id}/submissions/{lead_id}` | Read a lead belonging to the widget. |
| GET | `/api/widgets/{id}/stats` | View totals, countries, UTC days and notification states. |
| GET | `/api/widgets/{id}/jobs` | Inspect notification attempts and failure alerts. |

Lists accept `limit` (1–100) and a non-negative `offset`. Leads and statistics support `start` inclusive and `end` exclusive, using ISO 8601 timestamps with a time zone.

A widget containing leads cannot be deleted; deactivate it with `{"is_active":false}`. Foreign and missing resources return the same `404`. Private lead, statistics and job responses use `Cache-Control: no-store`.

### Public submission

```http
POST /public/widgets/PUBLIC_WIDGET_UUID/submissions
Content-Type: application/json
Idempotency-Key: 4de9d3b0-62e4-48b5-8e32-877a8039ef72

{"data":{"name":"Alex","email":"alex@example.com"},"honeypot":""}
```

| Status | Meaning |
|---|---|
| **201** | A new lead and notification job were stored. |
| **200** | The same operation was replayed without another lead or job. |
| **400 / 422** | Spam control or input validation rejected the request. |
| **404** | The widget is missing or inactive. |
| **409** | An existing idempotency key was reused with different data. |
| **413 / 415** | The body is too large or uses unsupported compression. |
| **429** | Rate limit exceeded; `Retry-After` indicates when to retry. |

Idempotency keys contain 8–128 characters from `a-zA-Z0-9._:-`. Data is validated against the widget's allowed fields, required flags, field lengths and email types.

The public widget endpoints accept CORS without cookies or credentials and handle preflights for `Content-Type` and `Idempotency-Key`. Private endpoints do not publish public CORS headers.

## Failure scenarios you can demonstrate

| Scenario | Result |
|---|---|
| Provider A is unavailable | Provider B can enrich the lead. |
| Both geo providers are unavailable | The lead is stored without geo data. |
| Notification transport fails | Capture succeeds; the worker retries independently. |
| Worker crashes after claiming a job | Another worker can recover it after its lease expires. |
| A visitor retries the same request | The stored lead is returned without duplication. |
| One visitor exceeds the limit | That IP/widget pair is throttled; another visitor can still submit. |

```bash
# Simulate A failing; B remains available.
GEO_MOCK_A_DOWN=true docker compose up -d --force-recreate api

# Simulate both providers failing.
GEO_MOCK_A_DOWN=true GEO_MOCK_B_DOWN=true docker compose up -d --force-recreate api

# Restore the configured API defaults.
docker compose up -d --force-recreate api

# Simulate notification failure, then submit a new enquiry.
NOTIFICATION_MODE=fail docker compose up -d --force-recreate worker
docker compose logs -f worker

# Restore successful notification simulation for future jobs.
docker compose up -d --force-recreate worker
```

Geo defaults to a deterministic substitute, explicitly marked `simulated` in stored data. Set `GEO_MODE=real` to use the two external providers for public IP addresses. Local/private IPs are not sent to providers; the free ip-api.com endpoint uses HTTP.

Notifications are local log events containing IDs only. A failed job receives exponential backoff, a bounded attempt count, and eventually `status=failed`, `alerted_at` and a `CRITICAL job_failed` log. Permanently failed jobs remain available for inspection.

## Tests and verification

```bash
docker compose --profile test run --build --rm test
docker compose exec api python scripts/smoke.py
docker compose exec api alembic check
docker compose exec api ruff check .
docker compose exec api ruff format --check .
```

**97 automated tests passed** in the latest verification. The suite runs against **real PostgreSQL** in a separate, disposable `*_test` database. It exercises migrations in both directions, not an SQLite approximation. Provider tests use deterministic HTTP transports and do not need external services.

| Test module | What it proves |
|---|---|
| [Authentication](tests/test_auth.py) | Protected routes, invalid/expired tokens, inactive users and password-safe errors. |
| [Widgets](tests/test_widgets.py) | CRUD, configuration validation, pagination and tenant isolation. |
| [Public capture](tests/test_public.py) | Preflights, body limits, honeypot, rate limits, idempotency and atomic persistence. |
| [Geolocation](tests/test_geo.py) | Provider fallback, invalid responses, timeouts and private-IP handling. |
| [Background jobs](tests/test_jobs.py) | Retries, final alerts, lease recovery and stale-worker fencing. |
| [Concurrency](tests/test_concurrency.py) | Concurrent duplicate submissions and workers skipping locked rows. |
| [Dashboard](tests/test_dashboard.py) | Lead access, date filters, statistics and cross-tenant rejection. |
| [Persistence](tests/test_persistence.py) | Referential integrity, seed repeatability and real database health. |
| [English presentation](tests/test_english_presentation.py) | English defaults and safe translation of existing demo records. |

The smoke script checks the running services, retains an inspectable integration widget and reuses an idempotency key on repeat runs. The browser demo is also checked from the second origin. Recorded results are in [EVIDENCE.md](EVIDENCE.md).

## Project structure

```text
.
├── app/
│   ├── api/                 HTTP endpoints and authentication dependencies
│   ├── core/                Settings, JWT/password utilities and middleware
│   ├── repositories/        Tenant-scoped queries
│   ├── services/            Capture, geo, rate limiting and job processing
│   ├── static/              Versioned widget bundles
│   ├── database.py          Sessions and engine
│   ├── models.py            Persistence model and constraints
│   ├── schemas.py           Boundary validation and response models
│   ├── seed.py              Repeatable demo data
│   └── worker.py            Independent background process
├── demo/                    Fictional customer website
├── migrations/              Alembic schema and data revisions
├── scripts/                 Environment setup, demo link and smoke test
├── tests/                   Integration, concurrency and boundary checks
├── docs/                    Design, plan, visual notes and assets
├── Dockerfile
├── compose.yaml
├── capstone.yaml
└── requirements*.lock
```

## Configuration

All settings are listed in [.env.example](.env.example). Generated local secrets are excluded from Git and the container image.

| Setting | Purpose | Default |
|---|---|---|
| `POSTGRES_USER`, `POSTGRES_DB`, `POSTGRES_PASSWORD` | Database credentials used by Compose. | Local account; password generated at setup. |
| `DATABASE_URL` | Database connection for Python outside Docker. | `localhost:55432`. |
| `JWT_SECRET`, `ACCESS_TOKEN_MINUTES` | Token signing and lifetime. | Generated secret; 30 minutes. |
| `DEMO_PASSWORD_A`, `DEMO_PASSWORD_B` | Passwords used when creating demo accounts. | Generated at setup. |
| `API_PORT`, `PUBLIC_BASE_URL`, `DEMO_PORT` | Local ports and the origin used in snippets. | `8000`, `http://localhost:8000`, `5500`. |
| `MAX_BODY_BYTES` | Maximum request size, including streamed bodies. | `32768`. |
| `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS` | Per-IP/widget fixed-window allowance. | 20 requests / 60 seconds. |
| `GEO_MODE`, `GEO_MOCK_A_DOWN`, `GEO_MOCK_B_DOWN` | Real or simulated geo, with controlled failures. | `mock`, `false`, `false`. |
| `GEO_TIMEOUT_SECONDS` | Geo request timeout. | `1.5`. |
| `NOTIFICATION_MODE` | Successful console simulation or forced failure. | `console`. |
| `JOB_MAX_ATTEMPTS`, `JOB_BACKOFF_SECONDS` | Retry limit and initial backoff. | `3`, `5`. |
| `JOB_LEASE_SECONDS`, `WORKER_POLL_SECONDS` | Lease recovery and idle polling. | `60`, `1`. |

When changing `API_PORT`, update `PUBLIC_BASE_URL` too. When changing `POSTGRES_PORT`, update `DATABASE_URL` for Python development. The demo-link helper assumes port 5500; adjust its printed URL if you change `DEMO_PORT`.

## Scope and limitations

- This is a local capstone demonstration, with fictional customer data.
- Administration is provided through the API and Swagger UI, without a separate dashboard frontend.
- Notifications are simulated; the product does not send real emails or webhooks.
- Future real notification delivery has **at-least-once** semantics. Provider-side idempotency would be needed to close the send/acknowledge failure window.
- A honeypot blocks basic spam; it is not comprehensive bot detection.
- Proxy headers are disabled. A deployment behind a real proxy needs an explicit trusted-proxy configuration.
- Public account registration, password recovery, refresh tokens, CAPTCHA, a CDN and public deployment are outside the current implementation.
- Stage 7 remains the final author review, clean-clone verification and portal submission.

## Supporting documents

| Document | Contents |
|---|---|
| [Design](docs/DESIGN.md) | Architecture, data boundaries and transaction decisions. |
| [Build plan](docs/PLAN.md) | Completed stages and remaining submission work. |
| [Evidence](EVIDENCE.md) | Reproducible checks and requirement-to-test mapping. |
| [Build log](BUILDLOG.md) | AI assistance, implementation decisions and corrections. |
| [Manifest](capstone.yaml) | Run, seed, test and probe entry points. |
| [Visual design](docs/WIDGET_DESIGN.md) | Demo identity, layout and accessibility choices. |
