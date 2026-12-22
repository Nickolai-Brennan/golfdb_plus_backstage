# GolfDB+ Repository Sync

Event-driven bridge for approved, public generated documentation and catalog metadata in the Backstage repository. This is not a filesystem watcher, database replication tool, ingestion job, or deployment mechanism. Normal application code changes still use ordinary Git commits and PRs.

## Lifecycle

1. An authorized backend publish handler generates an approved public bundle from a durable app revision (see example-bundle.json).
2. The handler sends the bundle with the server-side dispatch client. Store the event ID and its exact payload until its receipt or review pull request is verified.
3. GitHub Actions validates the contract and runs tests; the receiver verifies existing file hashes and permits only Markdown and JSON in docs/app-generated/ and catalog/app-generated/.
4. A deterministic branch and change receipt are created. A PR is opened against main for manual review. No auto-merge and no direct push to main.
5. The operator reviews classification and correctness (including links), then merges or rejects. A repeated identical event reuses its receipt/branch; a different payload with the same revision ID is rejected. A distinct revision may add a receipt even when file contents are identical.

## First-time configuration

- Merge the workflow into main; repository_dispatch is resolved from the default branch.
- In GitHub repository Settings > Actions > General > Workflow permissions, permit GitHub Actions to create pull requests if allowed by policy. The workflow grants write access only to its proposing job. Do not grant automatic approval.
- Store a fine-grained token limited to Nickolai-Brennan/golfdb_plus_backstage with Contents: write (required for repository dispatch), or use a scoped GitHub App installation token, as APP_SYNC_GITHUB_TOKEN on the server. Never expose it to Vercel browser code or commit it.
- Connect the dispatch client to the actual app's approved-publication event; do not attach it to arbitrary saves, incoming data, or user-submitted text. This repository installation does not activate a runtime event producer.
- Never publish customer data, raw datasets, credentials, private mapping specs, copyrighted/restricted content, or personal information. Public approval must occur server-side; the basic secret-pattern scan is not a complete DLP classifier.
- Other repositories require their own explicit scope, permissions and destination configuration; this v1 does not write across repositories.

## Validate without writing

Run from the repository root:

```bash
python -m unittest discover -s tools/app-sync -v
python tools/app-sync/dispatch.py tools/app-sync/example-bundle.json
python tools/app-sync/app_sync.py --bundle tools/app-sync/example-bundle.json
```

In Actions > GolfDB+ Repository Sync > Run workflow, manually run validation only.

## Publish an approved bundle

Once the server-side token and approved event handler are configured, the application can call dispatch_bundle(bundle, dry_run=False), or run the following on the server with a real, reviewed bundle (never send the example just to test):

```bash
python tools/app-sync/dispatch.py /secure/path/approved-change-bundle.json --send
```

Do not interpret HTTP 204 as proof of a created PR. Inspect the Actions run and receipt. Keep events in a durable sender-side outbox; GitHub concurrency can replace a pending run, so serialize sends and retry the same event ID after reconciling the outcome. If the remote branch exists and matches its immutable receipt, a retry can recover a failed PR creation. A closed PR will not automatically reopen.

For a new path use expected_sha256: null. For an intentional update supply the SHA-256 of the exact prior UTF-8 bytes in main; a stale conflicting update fails safely. Use a stable unique revision ID per event. Limits: 20 files, 20 KB each, 50 KB canonical bundle, no deletion, executable code, workflow files or symlinks. 
