"""Launch and verify GolfDB+ without merging its three Git repositories."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPOS = {name: f"golfdb_plus_{name}" for name in ("backend", "frontend", "backstage")}
YARN = ["corepack", "yarn@4.13.0"]
LOCAL_API = "http://127.0.0.1:8000"
LOCAL_WEB = "http://127.0.0.1:5173"
LOCAL_PORTAL = "http://localhost:3000"
LOCAL_STAGE_API = "http://localhost:7007"
HEALTH = {"status": "ok", "service": "golfdb-developer-api"}
READINESS = {"status": "ok", "database": "golfdb_plus", "read_only": True}
PROTECTED = "/api/v1/data-ops/readiness"
LIVE = {
    "frontend": "https://golfdb-plus-frontend.vercel.app",
    "backstage": "https://golfdb-plus-backstage.vercel.app",
    "backstage_api": "https://golfdb-plus-backstage-backend-7vak.onrender.com",
    "legacy": "https://golfdb-plus-fastapi-7vak.onrender.com",
    "independent": "https://golfdb-plus-backend.onrender.com",
}
STAGE_HEALTH = "/.backstage/health/v1/readiness"


class StackError(RuntimeError):
    """An integration check failed, without exposing credentials."""


class NoRedirect(HTTPRedirectHandler):
    """Never forward an authorization header to a redirect destination."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = build_opener(NoRedirect())


def request(url: str, token: str | None = None):
    headers = {"Accept": "application/json, text/html", "Cache-Control": "no-cache"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url, headers=headers, method="GET")
    try:
        with OPENER.open(req, timeout=10) as response:
            return response.status, response.headers.get_content_type(), response.read(1_048_577)
    except HTTPError as exc:
        # Do not print the response body; it may contain internal information.
        with exc:
            return exc.code, exc.headers.get_content_type(), b""
    except (URLError, TimeoutError, OSError):
        return 0, "", b""


def exact_json(result, expected: dict) -> bool:
    status, content_type, body = result
    if status != 200 or content_type != "application/json":
        return False
    try:
        return len(body) <= 1_048_576 and json.loads(body) == expected
    except (ValueError, UnicodeError):
        return False


def html_root(result) -> bool:
    status, content_type, body = result
    return status == 200 and content_type == "text/html" and b'id="root"' in body


def readiness_status(result) -> bool:
    # Backstage version-specific readiness payload may differ; reject HTML.
    status, content_type, _ = result
    return status == 200 and content_type == "application/json"


def denied(result) -> bool:
    return result[0] in (401, 403)


def wait_check(name, url, predicate, *, token=None, timeout=240, children=()):
    deadline = time.monotonic() + timeout
    while True:
        for child_name, child in children:
            if child.poll() is not None:
                raise StackError(f"{child_name} exited before stack was ready")
        result = request(url, token)
        if predicate(result):
            print(f"PASS {name}", flush=True)
            return
        if time.monotonic() >= deadline:
            raise StackError(f"{name} failed (last HTTP status: {result[0] or 'unreachable'})")
        time.sleep(2)


def repos(root: Path) -> dict[str, Path]:
    paths = {name: root / dirname for name, dirname in REPOS.items()}
    for name, path in paths.items():
        if not path.is_dir() or not (path / ".git").exists():
            raise StackError(f"Missing independent Git checkout: {path}")
        actual = subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=path, text=True).strip()
        if Path(actual).resolve() != path.resolve():
            raise StackError(f"{name} is not its own repository")
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=path, text=True).strip()
        print(f"{name}: {sha}", flush=True)
    return paths


def run(cmd, cwd, env=None):
    # Commands contain no secret argument values.
    print(f"RUN {cwd.name}: {' '.join(map(str, cmd))}", flush=True)
    subprocess.run(cmd, cwd=cwd, env=env, check=True)


def python_in(path: Path) -> str:
    return str(path / ".venv" / "bin" / "python")


def environment():
    env = os.environ.copy()
    env.update({
        "GOLFDB_API_ORIGIN": LOCAL_API,
        "VITE_BACKSTAGE_URL": LOCAL_PORTAL,
        "BACKSTAGE_FRONTEND_URL": LOCAL_PORTAL,
        "BACKSTAGE_BACKEND_URL": LOCAL_STAGE_API,
        "BROWSER": "none",
        "NODE_OPTIONS": env.get("NODE_OPTIONS", "--max-old-space-size=4096"),
    })
    return env


def check_versions():
    if sys.version_info[:2] != (3, 12):
        raise StackError("Use Python 3.12")
    version = subprocess.check_output(["node", "--version"], text=True).strip()
    parts = tuple(int(x) for x in version.lstrip("v").split("."))
    if parts[0] != 24 or parts < (24, 15, 0):
        raise StackError("Use Node 24.15+ (24.x)")
    subprocess.run(["corepack", "--version"], check=True, stdout=subprocess.DEVNULL)


def prepare(paths):
    check_versions()
    run([sys.executable, "-m", "venv", ".venv"], paths["backend"])
    run([python_in(paths["backend"]), "-m", "pip", "install", "-r", "requirements-dev.txt"], paths["backend"])
    run(["npm", "ci"], paths["frontend"])
    run([*YARN, "install", "--immutable"], paths["backstage"])


def test(paths):
    env = environment()
    run([python_in(paths["backend"]), "-m", "unittest", "discover", "-s", "tests", "-v"], paths["backend"])
    # Compare generated OpenAPI logically, without overwriting a tracked file.
    run([python_in(paths["backend"]), "-c",
         "import json; from app.main import app; from pathlib import Path; "
         "assert json.loads(Path('catalog/fastapi-openapi.json').read_text()) == app.openapi(), 'OpenAPI drift'"],
        paths["backend"])
    # The Backstage catalog must not describe a different API than the
    # independent backend checkout. Fail before launching either client.
    backend_contract = json.loads((paths["backend"] / "catalog/fastapi-openapi.json").read_text())
    portal_contract = json.loads((paths["backstage"] / "catalog/fastapi-openapi.json").read_text())
    if backend_contract != portal_contract:
        raise StackError("Backstage and independent backend OpenAPI snapshots differ")
    print("PASS cross-repository OpenAPI parity", flush=True)
    run(["npm", "test"], paths["frontend"], env)
    # Verify production defaults without embedding a local navigation override.
    frontend_build_env = env.copy()
    frontend_build_env.pop("VITE_BACKSTAGE_URL", None)
    run(["npm", "run", "build"], paths["frontend"], frontend_build_env)
    run([*YARN, "tsc"], paths["backstage"], env)
    run([*YARN, "build:backend"], paths["backstage"], env)
    run([*YARN, "build:frontend"], paths["backstage"], env)


def check_free_ports():
    for port in (8000, 5173, 7007, 3000):
        # Fail rather than accidentally testing another developer's process.
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                raise StackError(f"Port {port} is already occupied; stop its owner first") from None


def launch(paths, *, ci=False, browser=False):
    check_versions()
    check_free_ports()
    env = environment()
    if ci:
        # Isolated smoke only: never let CI use production Neon/OAuth secrets.
        for key in ("DATA_OPS_DATABASE_URL", "DATA_OPS_REGISTER_JSON", "POSTGRES_HOST", "POSTGRES_USER", "POSTGRES_PASSWORD"):
            env.pop(key, None)
        env.update({
            "DATA_OPS_API_TOKEN": "stack-ci-not-a-production-credential-000000",
            "AUTH_GITHUB_CLIENT_ID": "stack-ci-placeholder",
            "AUTH_GITHUB_CLIENT_SECRET": "stack-ci-placeholder-not-real",
            "GITHUB_TOKEN": "stack-ci-placeholder-not-real",
            "GOLFDB_CATALOG_FILE": str(paths["backstage"] / "catalog-info.yaml"),
            "CI": "true",
            "PLAYWRIGHT_URL": LOCAL_PORTAL,
            "GOLFDB_STACK_SMOKE": "1",
        })
    else:
        if len(env.get("DATA_OPS_API_TOKEN", "")) < 32:
            raise StackError("Export a local DATA_OPS_API_TOKEN of at least 32 characters")
        required = ("GITHUB_TOKEN", "AUTH_GITHUB_CLIENT_ID", "AUTH_GITHUB_CLIENT_SECRET")
        missing = [key for key in required if not env.get(key)]
        if missing:
            raise StackError("Export local Backstage credentials: " + ", ".join(missing))

    children = []
    logs = Path(tempfile.mkdtemp(prefix="golfdb-stack-"))
    print(f"Private process logs: {logs}", flush=True)

    def start(name, cmd, cwd):
        with (logs / f"{name}.log").open("wb") as out:
            process = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=out,
                                       stderr=subprocess.STDOUT, start_new_session=True)
        children.append((name, process))

    def verify(name, url, predicate, token=None, timeout=240):
        wait_check(name, url, predicate, token=token, timeout=timeout, children=children)

    config = paths["backstage"]
    configs = ["--config", str(config / "app-config.yaml"),
               "--config", str(config / "app-config.stack.yaml")]
    if ci:
        configs.extend(["--config", str(config / "app-config.stack-ci.yaml")])
    try:
        start("api", [python_in(paths["backend"]), "-m", "uvicorn", "app.main:app",
                      "--host", "127.0.0.1", "--port", "8000"], paths["backend"])
        verify("independent FastAPI liveness", LOCAL_API + "/health", lambda r: exact_json(r, HEALTH))
        verify("FastAPI denies anonymous readiness", LOCAL_API + PROTECTED, denied, timeout=15)
        if not ci and env.get("DATA_OPS_DATABASE_URL"):
            verify("authenticated read-only database readiness", LOCAL_API + PROTECTED,
                   lambda r: exact_json(r, READINESS), token=env["DATA_OPS_API_TOKEN"], timeout=60)
        else:
            print("SKIP Neon readiness: no live database in this isolated startup", flush=True)

        start("backstage-api", [*YARN, "workspace", "backend", "start", *configs], config)
        verify("Backstage API readiness", LOCAL_STAGE_API + STAGE_HEALTH, readiness_status)
        verify("Backstage proxy denies anonymous requests", LOCAL_STAGE_API + "/api/proxy/data-ops/readiness", denied, timeout=20)

        start("frontend", ["npm", "run", "dev", "--", "--host", "127.0.0.1",
                           "--port", "5173", "--strictPort"], paths["frontend"])
        verify("customer frontend root", LOCAL_WEB, html_root)
        verify("frontend -> independent API", LOCAL_WEB + "/api/health", lambda r: exact_json(r, HEALTH))

        if ci:
            # Reuse the built portal artifact from the earlier test phase.
            dist = config / "packages" / "app" / "dist"
            if not (dist / "index.html").is_file():
                raise StackError("Backstage frontend build missing; run test first")
            start("backstage-portal", [sys.executable, "-m", "http.server", "3000",
                                       "--bind", "127.0.0.1", "--directory", str(dist)], config)
        else:
            start("backstage-portal", [*YARN, "workspace", "app", "start", *configs], config)
        verify("Backstage portal root", LOCAL_PORTAL, html_root)
        if browser:
            run([*YARN, "test:e2e"], config, env)
        print("PASS all four local services launched; three repositories remain separate.", flush=True)
        if not ci:
            print("Frontend: http://localhost:5173 | Backstage: http://localhost:3000 | API: http://localhost:8000/docs", flush=True)
            print("Ctrl+C stops only services started by this launcher.", flush=True)
            while True:
                for name, proc in children:
                    if proc.poll() is not None:
                        raise StackError(f"{name} stopped unexpectedly")
                time.sleep(2)
    except (StackError, subprocess.CalledProcessError):
        if ci:
            # CI uses only disposable settings. Redact credentials defensively
            # before publishing the last lines; never dump full local logs.
            for log in logs.glob("*.log"):
                tail = "\n".join(log.read_text(errors="replace").splitlines()[-25:])
                for key in ("GITHUB_TOKEN", "AUTH_GITHUB_CLIENT_SECRET", "DATA_OPS_API_TOKEN"):
                    if env.get(key):
                        tail = tail.replace(env[key], "[redacted]")
                print(f"--- {log.name} (last 25 lines) ---\n{tail}", file=sys.stderr)
        raise
    finally:
        # POSIX process groups also stop npm/yarn's children, not unrelated apps.
        for _, proc in reversed(children):
            try:
                os.killpg(proc.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        for _, proc in children:
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()


def live(require_authenticated=False):
    # Fixed origins only. A token is never written to output or forwarded.
    for name in ("legacy", "independent"):
        url = LIVE[name]
        wait_check(f"{name} API liveness", url + "/health", lambda r: exact_json(r, HEALTH), timeout=90)
        wait_check(f"{name} anonymous authorization", url + PROTECTED, denied, timeout=20)
        key = "DATA_OPS_API_TOKEN" if name == "legacy" else "INDEPENDENT_DATA_OPS_API_TOKEN"
        token = os.environ.get(key)
        if token:
            wait_check(f"{name} authenticated database readiness", url + PROTECTED,
                       lambda r: exact_json(r, READINESS), token=token, timeout=60)
        elif require_authenticated:
            raise StackError(f"Missing {key}; authenticated release gate cannot pass")
        else:
            print(f"SKIP {name} authenticated readiness: {key} not configured", flush=True)
    wait_check("hosted Backstage API readiness", LIVE["backstage_api"] + STAGE_HEALTH,
               readiness_status, timeout=120)
    wait_check("hosted Backstage portal", LIVE["backstage"], html_root, timeout=30)
    wait_check("hosted customer frontend", LIVE["frontend"], html_root, timeout=30)
    wait_check("hosted customer health proxy", LIVE["frontend"] + "/api/health",
               lambda r: exact_json(r, HEALTH), timeout=90)
    print("PASS hosted HTTP checks; interactive OAuth/catalog login remains a separate manual gate.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "test", "up", "live"))
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3],
                        help="Parent directory containing the three independent checkouts")
    parser.add_argument("--ci", action="store_true", help="Isolated CI startup; exit after smoke checks")
    parser.add_argument("--browser", action="store_true", help="Run Backstage Playwright smoke tests (CI only)")
    parser.add_argument("--require-authenticated", action="store_true", help="Require both hosted read-only readiness tokens")
    args = parser.parse_args()
    try:
        if args.command == "live":
            live(args.require_authenticated)
            return 0
        if os.name != "posix":
            raise StackError("Use Linux/macOS or Windows WSL for the stack launcher")
        if args.browser and not args.ci:
            raise StackError("--browser requires --ci")
        paths = repos(args.root.resolve())
        if args.command == "prepare":
            prepare(paths)
        elif args.command == "test":
            test(paths)
        else:
            launch(paths, ci=args.ci, browser=args.browser)
        return 0
    except KeyboardInterrupt:
        print("Stack stopped.", flush=True)
        return 130
    except (StackError, subprocess.CalledProcessError, FileNotFoundError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr, flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
