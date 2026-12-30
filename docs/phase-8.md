# Phase 8: HR Audit Activity View

## Goal

Make the existing local audit trail useful for review while preserving its privacy boundary. Provide recent event metadata through a bounded, HR-authorized API and show it in the existing frontend.

## API behavior

`GET /audit/events?limit=50` requires the configured HR bearer token. The `limit` parameter accepts 1–100 and defaults to 50. The API reads at most the final 256 KiB of the configured JSONL file and returns the newest valid events first.

Each response event contains only `timestamp`, `action`, `role`, `outcome`, and `result_count`. The reader checks those values against the event schema, skips malformed or unknown records, and does not forward extra JSON fields. Missing log files return an empty event list. The raw log path and contents are never returned.

## Frontend behavior

The Audit trail page fetches events using the current in-memory bearer token. It offers 25, 50, or 100 entries, a refresh action, and explicit empty, denied, loading, and error states. A display preference does not authorize access; the backend token controls the result. React renders event values as text.

## Privacy and security boundaries

- The log schema contains no question text, document content, or bearer token.
- The API exposes an allowlist of event fields rather than raw JSON Lines.
- The endpoint is restricted to the HR role using the same backend token validation as other protected routes.
- The read size and event count are bounded. This reduces work for each request but does not make the log tamper-proof.
- The endpoint does not log its own reads, avoiding recursive audit entries.

## Review status

The December 31 review added regression coverage for authorization, limits, ordering, malformed records, field filtering, and retrieval cutoffs. The backend suite passed 31 tests, the dataset validator passed, the frontend suite passed 10 tests, and the production build passed. Browser accessibility checks remain outstanding.
