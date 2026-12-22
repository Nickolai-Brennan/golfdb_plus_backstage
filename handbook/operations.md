# Platform operations

Open **Operations** in the sidebar after signing in. All requests are GET-only, initiated when a section loads or when the user refreshes. Checks expire after 30 seconds; failed requests are not displayed as successful historical results.

| Check | Source | Interpretation / action |
| --- | --- | --- |
| Current API | legacy /health through authenticated proxy | Valid response means process liveness only. Inspect Render service if missing. |
| Independent API | independent /health through authenticated proxy | Liveness only; not deployment parity. |
| Neon readiness | legacy /api/v1/data-ops/readiness | Requires expected database and read-only transaction. If denied or unavailable, inspect token configuration and DB role/TLS. |
| Data dictionary | /schema | Lists allowed tables, columns, constraints and estimates, never exact counts. |
| Source and dataset registry | /sources, /datasets | Review expected source and grain registrations. Enabled is configuration, not proof of ingestion. |
| Runs and quality | /runs, /quality | Review recent records and issue codes. A blank result is not proof of complete data. |
| Lineage and models | /lineage, /models | Trace asset references and model registration, not model validity. |
| Mapping and schedule drafts | /mappings, /schedules | Disabled proposals only. Activation is not supported by this portal. |

Every result includes a fetch timestamp, not source freshness. Filter searches loaded records only. Paginated lists use 50-record pages; a previous/next page is a separate query. The schema drawer lists columns and constraints, while mapping details expose only allowlisted candidate fields and blockers. Results remain in memory, not local storage.

A request failure or rejected identity is not an outage diagnosis: check platform logs, OAuth session, and configured environment first. On Render Free, a cold service can exceed the request deadline. Use deliberate refresh; do not automatically queue retries.

## Data operations safety

Source intake, approvals, permanent archive writes, migrations and scheduling remain separate. The Operations page cannot execute these actions. Validate freshness, coverage, source authority and archive checksums before declaring a dataset ready.
