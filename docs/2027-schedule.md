# 2027 PGA TOUR schedule

**Status:** Imported to Neon `golfdb_plus.reference.season_schedule` on 2026-12-22.

- 42 official tournament-week entries: 36 January-August, six September-November.
- Official dates are event-week windows, not independently confirmed first and final competitive rounds.
- Event source IDs are **NULL until verified**; `PGA.2027.###` is an internal, provisional schedule identifier, not a PGA TOUR ID.
- One February opposite-field event is TBD.
- Dates and names may change; use idempotent reconciliation and retain official source URLs.
- Authenticated API: `GET /api/v1/schedule?season=2027&limit=100&offset=0`.
- API requires the existing server token. Do not embed it in a public browser. Use an authenticated server-side proxy and least-privileged data reader.
- The Backstage app link currently leads to the documented API; frontend visualization needs a secure backend proxy and deployment verification.

Sources:
- https://www.pgatour.com/article/news/latest/2026/08/26/pga-tour-announces-2027-schedule-through-tour-championship
- https://www.pgatour.com/article/news/latest/2026/12/21/2027-fedexcup-fall-schedule-revealed

Implementation notes: preserve 2026 schedule; promote rows to canonical `reference.event` only after official PGA TOUR IDs have been verified.