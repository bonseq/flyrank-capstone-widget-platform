# Build log and AI assistance record

## 2026-12-13 — Stages 1 and 2

The owner requested a Python implementation through persistence, authentication and
tenant-isolated widget CRUD in a new folder. They planned to initialise Git later.
The original Node.js plan was adapted to FastAPI at their request.

Codex drafted the design and plan, implemented the backend, prepared Docker, generated
and reviewed the Alembic migration, and wrote PostgreSQL integration tests. It also
prepared the required documentation and reproducible setup. No work was delegated.

Decisions the author should be able to explain:

- Resolve the tenant from the authenticated user, never from a widget request body.
- Combine tenant-scoped queries with composite foreign keys.
- Return the same 404 for missing and foreign records.
- Use Argon2id passwords and JWT signature, expiry, issuer and audience checks.
- Preserve lead history by preventing deletion of widgets that contain leads.
- Test with PostgreSQL and reversible migrations.
- Separate durable job storage from its later worker implementation.

A power outage left the initial virtual environment incomplete. It was recreated,
dependencies were reinstalled, and installation was verified by imports. Restricted
database/Docker access was handled through the authorised tool flow. Ruff identified
formatting/import issues, which were corrected.

The first completed stage-2 suite passed 47 tests. An HTTPX deprecation warning was
resolved by adopting HTTPX2, as supported by Starlette. Optional pytest caching was
disabled so the container can run as a non-root user. The project was not initialised
as a Git repository by Codex at that stage.

## 2026-12-13 — Stages 3–6

The owner moved the project into `flyrank_capstone_widget_platform.egg-info` and
initialised Git. That location and their initial commit were preserved. No commits
or publications were made by Codex.

Codex implemented public capture, streamed-body limits, CORS, shared rate limiting,
a honeypot and concurrent idempotency. It added real/simulated A/B geolocation,
a persistent outbox worker with leases and ownership tokens, retries, failure alerts,
and tenant-isolated dashboard endpoints.

The JavaScript widget, second-origin demo, migration, configuration and documentation
were added. The `frontend-design` skill informed the fictional property agency page.
The integrated browser verified form rendering and submission using fictional data.

Key corrections and checks:

- Preserve the existing PostgreSQL volume and apply migration 0002.
- Stabilise widget configuration during capture to avoid modification/deactivation races.
- Roll back the lead if its outbox job cannot be inserted.
- Verify concurrent identical requests using independent committed database connections.
- The first expanded run passed 88 cases and failed one alert-logging check because
  Alembic fileConfig disabled existing loggers. This was corrected with
  `disable_existing_loggers=False`.
- The resulting suite passed 94 tests. Ruff and Alembic consistency checks passed.
- The service smoke test confirmed capture, replay, lead access and notification success.
- The second-origin browser form showed its success message after submitting.

Notifications are simulated and no external messages were sent. The product itself
does not call AI models, so runtime AI cost tracking does not apply.

## 2026-12-13 — English presentation and README

The owner requested an English README and interface for an English-speaking audience,
with a presentation similar to their supplied EcoSys Vitales README.

Codex used that file as a visual reference: technology badges, an introductory
illustration, capability and stack tables, a Mermaid architecture diagram, setup
instructions, test coverage and explicit limitations. Only tools actually used by this
project are listed; no CI or licence badge was invented.

The active demo, widget messages, API documentation/errors, seed defaults, CLI output,
configuration comments and supporting documents were translated. The Casa Sur brand,
Córdoba place name and historical submitted data remain unchanged as proper names
or stored user data.

The immutable v1 widget bundle was preserved. English copy was published as v2, and
new snippets and the demo now use its URL. Validation feedback is explicitly English,
independent of the browser's native validation message language.

Migration 0003 updates recognised demo defaults without resetting passwords, changing
public/private IDs, replacing customer-authored copy or modifying historical leads.
Three additional checks bring the suite to 97 passing tests, including migration
preservation and English API/default behaviour.

The running-service smoke test passed with English output. The browser showed
“Please complete this field.” for an empty form and “Thank you. We have received your
enquiry.” after submitting fictional presentation details.

Browser screenshot export was attempted through the documented screenshot APIs but
was unavailable in this session. The README therefore uses an original SVG of the
capture flow, clearly described as an illustration. Its XML and relative links were
checked. No screenshot was fabricated.

## Review responsibilities

The author should be able to explain per-IP/widget limiting, outbox transactions,
idempotency locking, SKIP LOCKED, lease fencing, the at-least-once delivery window,
and the migration's preservation rules.

## 2026-12-13 — Stage 7 review and architecture

Codex cloned the public revision without credentials and started a separate Compose
project on a fresh database. The clean checkout passed the 97-test suite and seven
focused cases covering all six acceptance probes. The review found hard-coded ports
in the demo-link helper and smoke script. Both now use the configured demo port.
The smoke script also checks preflight and requires successful background processing
in the default console mode. The updated checkout passed a second isolated run.

The English reviewer guide and Archify walkthrough were prepared for the public
repository. The diagram cites the verified revision and shows the browser, API,
database, location lookup, worker and private tenant boundary. The SVG in the README
provides a static view. Publication and portal submission are still pending.
