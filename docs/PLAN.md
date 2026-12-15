# Build plan and current status

The initial estimate of 35–46 hours is indicative, not a record of time spent.
**Stages 1–6 are implemented. The technical review for Stage 7 is complete.**

## 1. Design and environment — implemented

- [x] Scope, non-goal, architecture, models and API contracts.
- [x] FastAPI, PostgreSQL, Docker Compose and pinned dependencies.
- [x] Local secrets, README, manifest, evidence and AI assistance log.
- [x] The owner initialised Git and selected the current project directory.

## 2. Persistence and authentication — implemented

- [x] Tenants, users, widgets, submissions and jobs with migrations and indexes.
- [x] Argon2id, JWT, active-user checks and tenant-scoped widget CRUD.
- [x] Repeatable seed, validation and cross-tenant access tests.

## 3. Public capture — implemented

- [x] Dynamic widget validation and inactive-widget rejection.
- [x] Public CORS/preflight and body limits, including streamed bodies.
- [x] Shared per-IP/widget rate limiting, Retry-After and window recovery.
- [x] Honeypot rejection without storing the spam submission.
- [x] Idempotency hash, conflict handling and concurrent serialisation.
- [x] Atomic persistence of a lead and its job.

## 4. Enrichment and jobs — implemented

- [x] Real and simulated A/B providers, timeouts and response validation.
- [x] Both providers failing still preserves the lead.
- [x] Independent worker with SKIP LOCKED, leases and ownership tokens.
- [x] Bounded retries with backoff, permanent failure and durable alert.
- [x] Successful/failing console notification simulation without external delivery.
- [x] Lease expiry and stale-worker acknowledgement tests.

## 5. Widget delivery — implemented

- [x] Per-widget snippets, versioned JavaScript and minimal public configuration.
- [x] Long bundle caching, short configuration caching and ETag.
- [x] Shadow DOM, safe rendering, validation and submission feedback.
- [x] Inline/popover placement and light/dark themes.
- [x] Customer HTML demonstration on a second origin.
- [x] English v2 bundle, accessible English messages and translated demo defaults.

## 6. Queries and statistics — implemented

- [x] Paginated leads, detail and timezone-aware date filters.
- [x] Totals, countries, UTC days and notification states.
- [x] Private job, attempt and alert inspection.
- [x] Tenant isolation throughout the dashboard API.

## 7. Review and submission

- [x] Extend tests and documentation during implementation.
- [x] Update the manifest and requirement evidence.
- [x] Prepare the English-language presentation README and interface.
- [x] Prepare an English walkthrough for the author and reviewer.
- [x] Verify the public repository, revision and tracked configuration.
- [x] Run the full suite and acceptance checks from a clean public clone.
- [ ] Publish the Stage 7 documentation and architecture artifacts.
- [ ] Submit the repository link through the portal.

WebSockets, targeting and double opt-in remain stretch goals after this review.
