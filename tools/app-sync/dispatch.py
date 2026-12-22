"""Server-side GolfDB+ app change sender. A dry run never invokes GitHub."""
import argparse
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app_sync import validate

ENDPOINT = "https://api.github.com/repos/Nickolai-Brennan/golfdb_plus_backstage/dispatches"

def dispatch_bundle(bundle: dict, dry_run: bool = True):
    """Call only after the backend has verified the change is public/approved."""
    result = validate(bundle)
    if dry_run:
        return {"status": "validated_only", "branch": result["branch"]}
    token = os.environ.get("APP_SYNC_GITHUB_TOKEN")
    if not token:
        raise ValueError("APP_SYNC_GITHUB_TOKEN must be configured server-side")
    request = Request(ENDPOINT, method="POST",
                      data=json.dumps({"event_type": "golfdb-app-change-v1", "client_payload": bundle},
                                      ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
                      headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                               "Content-Type": "application/json", "User-Agent": "GolfDB-app-sync"})
    try:
        with urlopen(request, timeout=15) as response:
            if response.status not in (200, 204):
                raise RuntimeError("GitHub dispatch not accepted")
    except HTTPError as exc:
        raise RuntimeError(f"GitHub dispatch HTTP {exc.code}") from None
    except URLError:
        # Do not retry blindly: a request may have been accepted before timeout.
        raise RuntimeError("Dispatch outcome uncertain; check the workflow before retrying") from None
    return {"status": "dispatch_accepted_not_pr_verified", "branch": result["branch"]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("--send", action="store_true", help="Explicitly dispatch; default is dry run")
    a = p.parse_args()
    try:
        print(json.dumps(dispatch_bundle(json.loads(a.bundle.read_text(encoding="utf-8")), dry_run=not a.send)))
    except (ValueError, OSError, RuntimeError):
        p.exit(1, "Dispatch failed or rejected; verify source, credential scope and workflow history.\n")

if __name__ == "__main__":
    main()
