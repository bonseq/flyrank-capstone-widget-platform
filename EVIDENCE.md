# Verification evidence — stages 1–6

English-presentation verification: 2026-12-13, Python 3.12, PostgreSQL 16 and
Docker Compose. These are recorded results from commands and browser checks, not
expected outputs. The previous implementation had 94 tests; the current suite has 97.

## PostgreSQL test suite

```text
$ docker compose --profile test run --rm test
........................................................................ [ 74%]
.........................                                                [100%]
97 passed in 13.46s
```

The image was built first with `docker compose build api`. To rebuild and run in one
command: `docker compose --profile test run --build --rm test`.

The suite exclusively uses `widget_platform_test`, a disposable database. It applies,
reverts and reapplies Alembic migrations and checks model/schema consistency.
Concurrency checks use independent database connections and real commits.

## Running-service smoke test

```text
$ docker compose exec -T api python -m app.seed
Seed complete: two tenants, two users and example widgets.
Users: admin.a@example.com and admin.b@example.com
Passwords: DEMO_PASSWORD_A and DEMO_PASSWORD_B in your local .env file.

$ docker compose exec -T api python scripts/smoke.py
health=200; no token=401; login A/B=200; create=201; read/update=200
cross-tenant GET/PATCH/DELETE=404; delete=204; deleted=404
Stage 2 smoke test: OK
capture=2xx; replay=200; same lead; dashboard=200; total=2
notification=succeeded; attempts=1
Stages 3–6 smoke test: OK
```

The existing integration widget retained its historical lead. The English smoke
payload uses its own fixed idempotency key, so the first English run added one lead
and the replay reused it. Repeating that run does not add another lead.

## English interface and second-origin browser check

The customer website was opened at `http://localhost:5500`. It loaded the English v2
script and public configuration from `http://localhost:8000`.

Observed page copy included:

```text
Casa Sur — Property in Córdoba
A place for what comes next.
Find your next home
Name
Email
Send enquiry
```

Submitting an empty form displayed:

```text
Please complete this field.
```

Submitting fictional details (`English presentation test`,
`presentation@example.com`) displayed:

```text
Thank you. We have received your enquiry.
```

This checks browser rendering and real cross-origin capture, alongside the automated
CORS/preflight tests. Browser screenshot export was unavailable in this session.
The README illustration is a repository-authored SVG of the capture flow, not a
claimed screenshot of the application.

## Schema, formatting and working tree

The previous stage-6 checks returned:

```text
$ docker compose exec -T api alembic check
No new upgrade operations detected.
```

Latest source checks:

```text
$ .venv/bin/python -m ruff check .
All checks passed!

$ .venv/bin/python -m ruff format --check .
51 files already formatted

$ git diff --check
(no errors)
```

Migration 0003 also ran against the existing development database. It translated
known demo defaults without replacing IDs, submitted data or customer-authored
widget copy. The English migration test verifies those preservation rules.

## Requirement-to-test mapping

| Requirement | Evidence |
|---|---|
| Authenticated widget CRUD | `test_private_endpoints_require_authentication`, `test_widget_crud_persists_and_deletes` and the service smoke test. |
| Tenant isolation | `test_tenant_cannot_read_update_delete_or_list_foreign_widget` and `test_other_tenant_cannot_access_lead_stats_jobs_or_snippet`. |
| Embed snippet | `test_config_is_minimal_cached_and_conditional_and_script_versioned` checks the current v2 snippet. |
| Minimal, cached public configuration | Same test checks omitted private data, max-age=30, ETag, 304 and changed configuration. |
| Versioned JavaScript | Current v2 bundle returns immutable and max-age=31536000; legacy v1 remains available. |
| Widget on a different origin | Browser check above, from port 5500 to port 8000. |
| CORS and preflight | `test_cors_preflight_including_idempotency_header`; private routes omit public CORS headers. |
| Invalid and oversized bodies | `test_invalid_submission_is_rejected_without_lead_or_job`, `test_malformed_and_oversized_payloads_have_json_errors_and_cors` and `test_chunked_body_limit_without_content_length`. |
| Valid capture | `test_cross_origin_submission_is_persisted_with_one_job` and the running-service smoke test. |
| Rate limiting | `test_rate_limit_ignores_spoofed_forwarded_ip_and_spares_other_widget`, `test_other_ip_can_submit_to_same_widget_after_abusive_ip_is_limited` and `test_fixed_window_rate_limit_recovers_after_window_expires`. |
| Spam prevention | `test_honeypot_blocks_spam_without_storing_it`. |
| Geo fallback | `test_geo_failure_degrades_without_losing_lead` and `test_real_providers_are_parsed_and_fallback_uses_fixed_urls`. |
| Both providers failing | Same failure test, timeout tests and invalid-response cases. |
| Notification failure preserves capture | `test_notification_failure_never_runs_on_request_path`, `test_failed_notification_retries_with_backoff_and_alerts_without_losing_lead` and `test_worker_processes_sender_error_outside_the_capture_transaction`. |
| Required documentation | README, design, plan, manifest, evidence, build log and .env.example are present. |

## Shared engineering requirements

| Requirement | Evidence |
|---|---|
| Layered architecture | Separate HTTP/schemas, services, repositories, models and migrations. |
| Boundary validation | Configuration, login, submission, date-range and pagination checks. |
| Background processing | Independent worker with successful completion, retries, permanent alerts and crash recovery. |
| Real persistence | PostgreSQL migrations, indexes and composite foreign keys. |
| Idempotency | `test_idempotent_retry_reuses_lead_and_job_but_changed_data_conflicts` and `test_concurrent_same_key_creates_exactly_one_lead_and_job`. |
| Atomic outbox | `test_outbox_constraint_failure_rolls_back_the_lead`. |
| Concurrent workers | `test_worker_skips_a_row_locked_by_another_process` and `test_expired_lease_is_reclaimed_and_old_worker_cannot_acknowledge`. |
| Secret handling | Ignored/excluded .env, Argon2id hashes and password-safe error/log handling. |
| Runtime AI cost tracking | Not applicable: the product does not call AI models. Assistance is recorded in BUILDLOG. |
| English presentation | `test_default_widget_copy_and_openapi_are_english`, `test_api_errors_shown_by_the_widget_are_english` and `test_english_demo_migration_preserves_ids_custom_copy_and_lead_history`. |

## Evidence boundaries

Local geo data is simulated and labelled accordingly. Real-provider parsers and
failure paths are tested with deterministic HTTP transports, not live external calls.
Notifications are local console events; no emails or external webhooks were sent.

The six acceptance behaviours have corresponding checks: visible capture, clean
4xx responses, 429 while legitimate traffic continues, geo fallback, notification
failure and honeypot rejection.

## Stage 7 clean-clone verification

On 2026-12-13 the public repository was cloned without credentials. The checkout had
no local environment file. A separate Compose project booted PostgreSQL on a fresh
volume, applied migrations and started the API, worker and demo. The development
services and volume were kept separate.

```text
f6e2a7f29c62dcece58d7597f65025c807645d61
97 passed in 14.60s
7 passed, 90 deselected in 1.76s
0003 (head)
No new upgrade operations detected.
All checks passed!
51 files already formatted
```

The seven focused cases cover the six acceptance probes. Location fallback uses two
cases for provider B succeeding and both providers failing.

| Probe | Passing check |
|---|---|
| Cross-origin capture persists a lead | `test_cross_origin_submission_is_persisted_with_one_job` and the running dashboard smoke check. |
| Malformed and oversized input returns JSON 4xx | `test_malformed_and_oversized_payloads_have_json_errors_and_cors`. |
| Throttling allows another visitor | `test_other_ip_can_submit_to_same_widget_after_abusive_ip_is_limited`. |
| Provider fallback preserves capture | Both cases of `test_geo_failure_degrades_without_losing_lead`. |
| Notification failure preserves the lead | `test_failed_notification_retries_with_backoff_and_alerts_without_losing_lead`. |
| Honeypot prevents storage | `test_honeypot_blocks_spam_without_storing_it`. |

The clean run exposed a hard-coded demo port in the link helper and smoke script.
After applying the fix to the clean checkout, a second fresh Compose project used
demo port 15500 and API port 18000. The generated demo link responded, and the smoke
test exercised the configured origin against the running API.

```text
CORS preflight=200; public response allows the demo origin
capture=2xx; replay=200; same lead; dashboard=200; total=1
notification=succeeded; attempts=1
Stages 3–6 smoke test: OK
<title>Casa Sur | Find your next home
97 passed in 14.19s
All checks passed!
51 files already formatted
```

The Archify architecture passed structural, source-reference and automated Chromium
checks. The [reviewer guide](docs/REVIEW.md) links to the walkthrough and lists the
portal handoff.
