# Capstone reviewer guide

The public implementation was verified at revision `f6e2a7f29c62dcece58d7597f65025c807645d61`. A credential-free clone booted against a fresh PostgreSQL volume. The service smoke test and all 97 tests passed. See [the verified revision](https://github.com/bonseq/flyrank-capstone-widget-platform/tree/f6e2a7f29c62dcece58d7597f65025c807645d61) and [the recorded evidence](../EVIDENCE.md).

[Open the interactive architecture walkthrough](../.archify/architecture-flyrank-20261213-150645/flyrank-walkthrough.html) to trace the capture flow against the verified source revision.

## Demo walkthrough

1. Follow the [README startup steps](../README.md#run-locally) and open the URL printed by `scripts/demo_url.py`.
2. Submit a fictional enquiry from the customer page. The form confirms acceptance after the lead and job commit to PostgreSQL.
3. In Swagger UI, log in as the first demo user and inspect `GET /api/widgets/{id}/submissions`, then `/stats` and `/jobs` for the same widget. Use the private ID from `GET /api/widgets`.
4. Repeat the lead query as the second demo user. The first user's widget ID returns 404.
5. Run the smoke script for a repeatable demonstration of preflight, capture, idempotent replay, dashboard access and background completion.

## Design decisions to explain

| Question | Answer |
|---|---|
| When can the form show success? | After PostgreSQL commits the lead and its outbox job in one transaction. |
| What happens when the visitor retries? | The widget reuses the request key and the API compares the normalised content. Concurrent identical requests create one lead. |
| What happens if location or notification fails? | A location failure tries the fallback and can leave the lead without geo. Notification processing runs separately with retries and a durable failure record. |
| What prevents another customer from reading the lead? | Private routes resolve an active user from the JWT and scope queries to the user's tenant. Composite foreign keys also enforce tenant consistency in stored relationships. |
| Why are there two local ports? | They exercise the browser's cross-origin flow from a customer site to the API. |

## Portal submission

Submit the [public repository URL](https://github.com/bonseq/flyrank-capstone-widget-platform) in the capstone portal after publishing the Stage 7 files.
