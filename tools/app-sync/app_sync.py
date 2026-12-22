"""Validate a public app change bundle and stage only designated repository files.

This receiver never executes supplied content, modifies workflows, deletes
files, publishes customer data, or directly writes main. It fails closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re

APP = "golfdb-plus-backstage"
PREFIXES = ("docs/app-generated/", "catalog/app-generated/")
RECEIPTS = "docs/app-generated/receipts/"
MAX_BYTES = 50_000
SECRET = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9_-]{20,})\b|"
    r"(?i:postgres(?:ql)?://[^\s/:@]+:[^\s/@]+@)|"
    r"(?i:\b(?:api[_-]?key|password|client[_-]?secret|access[_-]?token)\s*[:=]\s*[\"']?[^\s\"']{12,})"
)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def path_allowed(value: str) -> bool:
    if not isinstance(value, str) or len(value) > 200 or "\\" in value:
        return False
    parts = value.split("/")
    return (
        any(value.startswith(p) for p in PREFIXES)
        and not value.casefold().startswith(RECEIPTS)
        and all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", p) and p not in {".", ".."} for p in parts)
        and PurePosixPath(value).suffix.lower() in {".md", ".json"}
    )

def validate(bundle: dict) -> dict:
    """Fail before any file writes. Public classification must be explicit."""
    if not isinstance(bundle, dict) or set(bundle) != {"app", "change_id", "public", "files"}:
        raise ValueError("Invalid bundle shape")
    if bundle["app"] != APP or bundle["public"] is not True:
        raise ValueError("App or public repository classification not approved")
    cid = bundle["change_id"]
    if not isinstance(cid, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}", cid):
        raise ValueError("Invalid change ID")
    if len(canonical(bundle)) > MAX_BYTES:
        raise ValueError("Bundle exceeds size limit")
    files = bundle["files"]
    if not isinstance(files, list) or not 1 <= len(files) <= 20:
        raise ValueError("Provide 1-20 files")
    seen = set()
    for f in files:
        if not isinstance(f, dict) or set(f) != {"path", "content", "expected_sha256"}:
            raise ValueError("Invalid file entry")
        path, content, expected = f["path"], f["content"], f["expected_sha256"]
        if not path_allowed(path) or path.casefold() in seen:
            raise ValueError("Disallowed or duplicate destination")
        seen.add(path.casefold())
        if not isinstance(content, str) or "\x00" in content or not content or len(content.encode("utf-8")) > 20_000:
            raise ValueError("Invalid text file size or content")
        if SECRET.search(content):
            raise ValueError("Potential secret; inspect before sending")
        if path.lower().endswith(".json"):
            try:
                json.loads(content, parse_constant=lambda x: (_ for _ in ()).throw(ValueError("Nonfinite JSON")))
            except (ValueError, TypeError):
                raise ValueError("Invalid JSON content") from None
        if expected is not None and (not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected)):
            raise ValueError("Expected hash must be null or SHA-256")
    change_key = sha(canonical([APP, cid]))
    return {"app": APP, "change_id": cid, "bundle_sha256": sha(canonical(bundle)),
            "branch": f"app-sync/{change_key}", "receipt": f"{RECEIPTS}{change_key}.json",
            "files": [{"path": f["path"], "sha256": sha(f["content"].encode("utf-8"))} for f in files]}

def safe_target(root: Path, relative: str) -> Path:
    """Reject symlinks anywhere below checkout, including target."""
    target = root / relative
    for p in (target, *target.parents):
        if p == root:
            break
        if p.is_symlink():
            raise ValueError("Symlink destination denied")
        if p != target and p.exists() and not p.is_dir():
            raise ValueError("Destination parent is not a directory")
    if not target.resolve().is_relative_to(root):
        raise ValueError("Destination outside checkout")
    if target.exists() and not target.is_file():
        raise ValueError("Destination is not a regular file")
    return target

def apply_bundle(bundle: dict, root: Path) -> dict:
    """Require matching previous hashes for edits and never overwrite the receipt."""
    root = root.resolve()
    result = validate(bundle)
    receipt = safe_target(root, result["receipt"])
    if receipt.exists():
        stored = json.loads(receipt.read_text(encoding="utf-8"))
        if stored != result:
            raise ValueError("Change ID already used with different bundle")
        return {**result, "status": "already_applied"}
    staged = []
    for f in bundle["files"]:
        target = safe_target(root, f["path"])
        new = f["content"].encode("utf-8")
        previous = sha(target.read_bytes()) if target.exists() else None
        # Idempotent same text may already exist, but stale updates never win.
        if previous != sha(new) and previous != f["expected_sha256"]:
            raise ValueError("Destination changed or overwrite not explicitly authorized")
        if previous != sha(new):
            staged.append((target, new))
    # All entries are validated, then write to an isolated CI checkout only.
    for target, content in staged:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_bytes(canonical(result) + b"\n")
    return {**result, "status": "staged"}

def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--event", type=Path, help="GitHub event file")
    g.add_argument("--bundle", type=Path, help="Local JSON fixture; validation only unless --apply")
    p.add_argument("--apply", action="store_true")
    p.add_argument("--root", type=Path, default=Path.cwd())
    args = p.parse_args()
    try:
        raw = json.loads((args.event or args.bundle).read_text(encoding="utf-8"))
        bundle = raw.get("client_payload") if args.event and isinstance(raw, dict) else raw
        result = apply_bundle(bundle, args.root) if args.apply else {**validate(bundle), "status": "validated"}
    except (ValueError, OSError, TypeError, UnicodeError):
        p.exit(2, "Bundle rejected; inspect scope, hashes, permissions and file classification. No PR created.\n")
    # Log only digest, safe generated branch and status; never raw changes.
    print(json.dumps({k: result[k] for k in ("branch", "receipt", "bundle_sha256", "status")}))
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            for k in ("branch", "receipt", "bundle_sha256", "status"):
                out.write(f"{k}={result[k]}\n")

if __name__ == "__main__":
    main()
