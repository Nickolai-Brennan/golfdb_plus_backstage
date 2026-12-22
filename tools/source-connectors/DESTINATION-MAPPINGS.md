# GolfDB+ source worker and destination contract (2026-12-21.2)

**Read-only validation only. No automatic ingestion.** This contract covers the
registered operations of the five connectors; the previous GraphQL/file
register remains unchanged. Every operation has a defined destination or
archive/quarantine route. A mapped column is not an approval to publish records.

## Isolated R worker

GitHub Actions `R source validation` runs R 4.5.2 on separate Ubuntu runners;
the two packages are installed independently at their exact reviewed commits.
Manual dispatch is available after merge. The initial review-branch run is
[50968083910](https://github.com/Nickolai-Brennan/golfdb_plus_backstage/actions/runs/50968083910).
No Neon credentials, production tokens, job scheduling, or raw uploads.
The initial run validated both package versions, exact installed Git SHA,
2026 schedule identity, data frame shape, unique IDs and dates (ESPN).
Both returned 49 unique events. Count equality does not imply ID equality.
R dependencies use the current R package mirror rather than a full lockfile.
Only the schedule operations were executed in R. Other operations remain
unverified runtime contracts.

## Canonical request ownership

- PGA reference, scheduling, leaderboard, scorecards, statistics, tee times,
  course stats: pgatourPY. pgatouR calls the same upstream; R replay/parity
  consumes the saved response, not a second scheduled poll. An explicitly
  authorized fallback may take ownership only after the original lease has
  expired or failed. Do not run both concurrently.
- TOURCAST competition strokes: one identity-verified raw decoder.
  Both package wrappers refer to that operation rather than making
  separate requests.
- golfastr ESPN calls are independent reconciliation, never a second
  writer of the primary PGA score. The hosted ShotLink records are
  historical backfill only; they share PGA source lineage.
- TOURCAST Range: separate practice index/session requests and tables.

`destination_contracts.py` computes a canonical hash across the adapter
aliases, normalizes common parameter spellings and checks one logical
network owner. It is a **planning helper**, not a deployed distributed
dispatcher. A production collector must atomically claim that key in a durable
queue/ledger, use bounded retries/backoff, expire leases, checkpoint, and
reuse immutable raw responses for both R and Python. Do not use an in-memory
lock for distributed deduplication. Multi-ID/batched requests must be split
into deterministic atomic scopes before claiming. Archive once and perform
all normalization from the immutable snapshot.

## Validation evidence and blockers

| Evidence | Result | Remaining gate |
|---|---|---|
| pgatouR schedule | 49 unique events | reconcile with canonical event identities, explicit dates |
| golfastr ESPN schedule | 49 unique events | review crosswalk, no name-only matches |
| pgatourPY tournament | one verified tournament identity | broader event/course coverage |
| TOURCAST competition | 18 holes, 69 records / 68 scoring strokes; all 68 distances parsed | non-scoring record entity, course, radar and coordinate units, full scorecard reconciliation |
| TOURCAST Range | 32 unique shot numbers and provider IDs, verified composite session | compare index count, units, immutable archive and replay |
| Destination mapping | 32 routes, 19 existing destination tables | 100% column names resolve; mapping semantics still require validation |

A DROP has the same provider stroke number as a scoring stroke in the
competition sample. `UNIQUE(hole_id,shot_number)` cannot represent both.
Preserve it in raw storage rather than discarding it or renumbering the
scoring stroke. A separate action entity (raw ordinal plus provider stroke
number/type) needs an additive migration and reconciliation across penalty,
drop, replay and playoff cases before load. Radar zero values may denote
missing measurements. Coordinate frame and trajectory polynomial semantics
are not confirmed; do not populate `shot_trajectory` from coefficients.

Known target gaps: authoritative schedule start/end for PGA display dates;
event-course associations; leaderboard and final result snapshots; round
totals; tee-time groups; season/event metrics; non-scoring shot actions;
course aggregate statistics. Propose those destinations and keys in a
subsequent reviewed migration; none are silently redirected to a mismatched
grain. No normalized golf data or target table definitions are changed by this register.

## Run locally

```bash
cd tools/source-connectors
python -m unittest -v test_destination_contracts
# Manual R checks; exactly one schedule endpoint per chosen source.
Rscript validate-r.R pgatouR
Rscript validate-r.R golfastr
```

The JSON register maps existing physical columns with explicit transformations
and documents every unresolved gate. Test synthetic data, recorded full
and partial rounds, multi-course cases, penalty/drop occurrences, scorecard
coverage, repeated ingestion and source corrections on a safe Neon branch.
Before enabling any job, verify the target database, raw storage, identity
resolution, units, reconciliation counts, data lineage, and durable canonical
request ownership; separately approve the schedule. No code here enables
a source or registers a scheduled trigger.
