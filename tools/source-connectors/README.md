# PGA source connectors: manual validation gates

Five sources are registered in GolfDB+ with ingestion disabled. Source wrappers
are not independent data sources when they call the same upstream. pgatourPY
is our primary general PGA connector; pgatouR is for parity; golfastr is an
independent ESPN scoring reference and historical hosted-data adapter; TOURCAST
on-course and TOURCAST Range practice use separate tracking domains.

The Python runner reports response shape and identity, never prints payloads or
credentials. These are bounded, manual smoke probes; do not schedule them yet.
The R runner must run on a separate worker (do not install R on the free Render
FastAPI container). Review source licenses and upstream terms before processing.
Use the package's documented authentication configuration; never put a key in
Git. The public/unofficial PGA endpoint can change; a package's default public
frontend credential is not a production access guarantee.

```bash
python -m pip install -r requirements-pgatourpy.txt
python probe.py pgatourpy --tournament R2026011
python probe.py pga_tourcast --tournament R2026011 --player 57366 --round 1
python probe.py pga_range_tracker --tournament R2026011
python probe.py pga_range_tracker --tournament R2026011 --player 57366 --session 2026-03-09
Rscript install-r.R
Rscript probe.R pgatourR 2026
Rscript probe.R golfastr 2026
```

Before activating collection, verify keys and identity, actual payload grain,
source coverage, units, raw archival, deduplication, exact mappings and
reconciliation. Do not treat PGA and ESPN player/event identifiers as interchangeable.
Practice shots never enter competition shot_tracking tables.
