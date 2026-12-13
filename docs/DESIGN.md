# Design: embeddable widgets and lead capture

## Scope and explicit non-goal

A customer configures a form, pastes one script into their website, and reviews the
leads it captures. The implementation covers stages 1–6: protected capture, delivery,
background processing and statistics. Building a visual form editor is an explicit
non-goal. Everything runs locally without a domain, hosting account or CDN.

## Layers and interaction paths

- **Administration:** JWT authentication, widget CRUD, embed snippets, lead queries
  and statistics. Every private query scopes records by tenant and widget.
- **Delivery:** the English v2 JavaScript bundle has a long immutable cache; the
  minimal public configuration uses a short cache and ETag. The previous v1 bundle
  remains frozen for existing snippets.
- **Capture:** bounded bodies, credential-free CORS, dynamic field validation,
  per-IP/widget rate limiting, a honeypot, idempotency and A/B geo enrichment.
- **Worker:** a PostgreSQL outbox, SKIP LOCKED claims, recoverable leases, ownership
  tokens, bounded retries with backoff, durable failure state and console alerts.

HTTP routes and Pydantic models live in `app/api` and `app/schemas.py`, business logic
in `app/services`, queries in `app/repositories`, and persistence in `app/models.py`.
Alembic controls schema changes. The widget uses Shadow DOM and safe DOM APIs.

## Data and integrity

```text
Tenant 1 ---- N User
Tenant 1 ---- N Widget 1 ---- N Submission 1 ---- N Job
RateBucket: HMAC(IP + widget), window, counter and expiration
```

Tenant and User define ownership. Widget stores configuration and a public UUID.
Submission stores submitted data, optional geo, an idempotency key and a request hash.
Job stores status, attempts, availability, lease ownership, error type and alert time.

Composite foreign keys prevent cross-tenant relationships. Idempotency keys are
unique per widget. Widgets that already have leads are deactivated rather than deleted.

## Transactions and failure boundaries

The rate-limit charge commits before dynamic field validation. A transaction-level
advisory lock serialises duplicate submissions. A shared row lock stabilises widget
configuration while capture validates and stores the lead. Lead and job commit together.

Geo requests have timeouts and response validation. If both providers fail, the lead
is stored without geo. Notifications run outside the request transaction and are
acknowledged using the current lease token. An expired worker cannot confirm a newer
worker's claim.

Future external delivery has at-least-once semantics. The current transport writes
console events without sending messages. Simulated geo is explicitly marked.

## Language and demo data

The demo page, active widget bundle, API messages, schema descriptions and seed copy
are English. Migration 0003 translates recognised demo defaults while preserving IDs,
leads and customer-authored widget copy. Proper names and historical submitted data
retain their original values.

## Verification

Tests use real PostgreSQL in an isolated database. They cover CORS, oversized streamed
bodies, spam, bursts and recovery, tenant isolation, concurrent idempotency, atomic
rollback, provider failures, retries, expired leases and filtered statistics.
The browser demo runs on a second origin to verify real cross-origin capture.
