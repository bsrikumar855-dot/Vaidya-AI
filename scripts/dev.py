#!/usr/bin/env python3
"""Vaidya AI developer commands. Standard library only, works on Linux, macOS and Windows."""

import argparse
import os
import re
import secrets
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
CONTRACTS = "packages/shared-contracts/generate.py"
API_CLIENT = "scripts/validation/generate_api_client.py"
GENERATORS = (
    CONTRACTS,
    API_CLIENT,
    "scripts/validation/generate_registry_docs.py",
    "scripts/validation/generate_backlog_docs.py",
)
SCAN_EXCLUDE = re.compile(r"(^|/)(package-lock\.json|uv\.lock|\.secrets\.baseline)$")


def run(*cmd: str, cwd: Path = ROOT, env: dict[str, str] | None = None) -> None:
    exe = shutil.which(cmd[0])
    if exe is None:
        raise SystemExit(f"{cmd[0]} is not installed or not on PATH")
    print("$", " ".join(cmd), flush=True)
    subprocess.run([exe, *cmd[1:]], cwd=cwd, env={**os.environ, **(env or {})}, check=True)


def py(*args: str, cwd: Path = ROOT) -> None:
    run("uv", "run", "--frozen", "--project", str(ROOT), *args, cwd=cwd)


def attempt(steps: list[Callable[[], None]]) -> None:
    """Run every step, then fail if any failed, so one run shows all problems."""
    failed = 0
    for step in steps:
        try:
            step()
        except subprocess.CalledProcessError as exc:
            print(f"FAILED (exit {exc.returncode})", file=sys.stderr, flush=True)
            failed += 1
    if failed:
        raise SystemExit(f"{failed} of {len(steps)} checks failed")


def compose(*args: str, host_ports: bool = False, env: dict[str, str] | None = None) -> None:
    files = ["-f", "docker-compose.yml"]
    if host_ports:
        files += ["-f", "infrastructure/docker/compose.host-ports.yml"]
    run("docker", "compose", *files, *args, env=env)


def write_env() -> None:
    if ENV_FILE.exists():
        current = ENV_FILE.read_text("utf-8")
        if not re.search(r"^POSTGRES_APP_PASSWORD=", current, flags=re.M):
            with ENV_FILE.open("a", encoding="utf-8") as stream:
                stream.write(f"\nPOSTGRES_APP_PASSWORD={secrets.token_hex(24)}\n")
            print("Added a random PostgreSQL application login password to .env")
            return
        print(".env already exists, left unchanged")
        return
    text = (ROOT / ".env.example").read_text("utf-8")
    text = re.sub(r"=__GENERATE__$", lambda _: "=" + secrets.token_hex(24), text, flags=re.M)
    ENV_FILE.write_text(text, "utf-8")
    ENV_FILE.chmod(0o600)
    print("Created .env with random local secrets")


def setup(_: argparse.Namespace) -> None:
    write_env()
    run("uv", "sync", "--frozen")
    run("npm", "ci")


def dev(args: argparse.Namespace) -> None:
    if not ENV_FILE.exists():
        raise SystemExit("No .env file. Run setup first.")
    profiles = [x for p in args.profile for x in ("--profile", p)]
    detach = [] if args.attach else ["--detach", "--wait"]
    env = {"MODEL_SERVICE_URL": "http://model-service:8001"} if "inference" in args.profile else {}
    if "identity" in args.profile:
        env.update(
            OIDC_ISSUER="http://localhost:8080/realms/vaidya",
            OIDC_DISCOVERY_BASE_URL="http://keycloak:8080/realms/vaidya",
            OIDC_CLIENT_ID="vaidya-web",
            OIDC_REDIRECT_URI="http://localhost:3000/api/v1/auth/callback",
            OIDC_RETURN_URL="http://localhost:3000/onboarding",
        )
    compose(*profiles, "up", "--build", *detach, host_ports=args.host_ports, env=env)


def down(_: argparse.Namespace) -> None:
    # Named volumes are kept on purpose.
    compose("--profile", "*", "down", "--remove-orphans", host_ports=True)


def build(_: argparse.Namespace) -> None:
    compose("--profile", "inference", "build")


def migrate(_: argparse.Namespace) -> None:
    compose("run", "--build", "--rm", "migrate")


def health(args: argparse.Namespace) -> None:
    failed = False
    for path in ("health/live", "health/ready", "capabilities"):
        url = f"{args.url.rstrip('/')}/api/v1/{path}"
        try:
            with urllib.request.urlopen(url, timeout=10) as res:  # noqa: S310
                code = res.status
        except urllib.error.HTTPError as exc:
            code = exc.code
        except OSError as exc:
            code = 0
            print(f"unreachable  {url}  ({exc})")
        if code:
            print(f"HTTP {code}  {url}")
        failed |= code != 200
    if failed:
        raise SystemExit(1)


def lint(_: argparse.Namespace) -> None:
    attempt([
        lambda: py("ruff", "check", "."),
        lambda: py("ruff", "format", "--check", "."),
        lambda: run("npm", "run", "lint"),
    ])  # fmt: skip


def fmt(_: argparse.Namespace) -> None:
    py("ruff", "check", "--fix", ".")
    py("ruff", "format", ".")


def typecheck(_: argparse.Namespace) -> None:
    attempt([
        lambda: py("mypy"),
        lambda: py("mypy", "--config-file", str(ROOT / "pyproject.toml"),
                   "--explicit-package-bases", "app", cwd=ROOT / "model-service"),
        lambda: run("npm", "run", "typecheck"),
    ])  # fmt: skip


def test(_: argparse.Namespace) -> None:
    attempt([lambda: py("pytest"), lambda: run("npm", "test")])


def test_contracts(_: argparse.Namespace) -> None:
    paths = ["packages/shared-contracts/tests"]
    if any((ROOT / "tests/contract").glob("test_*.py")):
        paths.append("tests/contract")
    attempt([
        lambda: py("python", CONTRACTS, "--check"),
        lambda: py("python", API_CLIENT, "--check"),
        lambda: py("pytest", *paths),
        lambda: run("npm", "test", "-w", "@vaidya/shared-contracts"),
    ])  # fmt: skip


def contracts(_: argparse.Namespace) -> None:
    py("python", CONTRACTS)


def generate(_: argparse.Namespace) -> None:
    for script in GENERATORS:
        py("python", script)


def compose_config() -> None:
    example = (ROOT / ".env.example").read_text("utf-8")
    env = dict(re.findall(r"^([A-Z0-9_]+)=(.*)$", example, flags=re.M))
    every = ["--profile", "*", "config", "--quiet"]
    compose(*every, host_ports=True, env=env)
    run(
        "docker",
        "compose",
        "-f",
        "docker-compose.yml",
        "-f",
        "docker-compose.gpu.yml",
        *every,
        env=env,
    )


def scan_secrets() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines()  # fmt: skip
    files = [f for f in listed if not SCAN_EXCLUDE.search(f) and (ROOT / f).is_file()]
    print(f"Scanning {len(files)} files for secrets")
    for i in range(0, len(files), 200):  # stay below Windows command-line limits
        subprocess.run(
            ["uv", "run", "--frozen", "detect-secrets-hook", "--baseline", ".secrets.baseline",
             *files[i : i + 200]],
            cwd=ROOT, check=True,
        )  # fmt: skip


def validate(args: argparse.Namespace) -> None:
    steps: list[Callable[[], None]] = [
        *[lambda s=s: py("python", s, "--check") for s in GENERATORS],
        lambda: py("python", "scripts/validation/check_links.py"),
        lambda: py("python", "scripts/validation/check_structure.py"),
        scan_secrets,
    ]
    if args.skip_compose:
        print("SKIPPED: compose configuration (--skip-compose)")
    else:
        steps.append(compose_config)
    attempt(steps)


def check(args: argparse.Namespace) -> None:
    failed = []
    for step in (lint, typecheck, test, test_contracts, build_js, validate):
        try:
            step(args)
        except (SystemExit, subprocess.CalledProcessError) as exc:
            print(f"{step.__name__}: {exc}", file=sys.stderr, flush=True)
            failed.append(step.__name__)
    if failed:
        raise SystemExit(f"failed: {', '.join(failed)}")


def build_js(_: argparse.Namespace) -> None:
    run("npm", "run", "build")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(
        name: str, func: Callable[[argparse.Namespace], None], text: str
    ) -> argparse.ArgumentParser:
        p = sub.add_parser(name, help=text)
        p.set_defaults(func=func)
        return p

    add("setup", setup, "create .env with random secrets and install locked dependencies")
    p = add("dev", dev, "build and start the stack with Docker Compose")
    p.add_argument("--profile", action="append", default=[], choices=["identity", "inference"])
    p.add_argument("--host-ports", action="store_true", help="publish data stores on 127.0.0.1")
    p.add_argument("--attach", action="store_true", help="stay attached and stream logs")
    add("down", down, "stop the stack and keep volumes")
    add("build", build, "build container images")
    add("migrate", migrate, "apply database migrations in the stack")
    p = add("health", health, "query the running backend")
    p.add_argument("--url", default=os.environ.get("BACKEND_URL", "http://127.0.0.1:8000"))
    add("lint", lint, "ruff check, ruff format check, eslint")
    add("format", fmt, "ruff fixes and formatting")
    add("typecheck", typecheck, "mypy and tsc")
    add("test", test, "all Python and JavaScript unit tests")
    add("test-contracts", test_contracts, "contract drift and compatibility tests")
    add("contracts", contracts, "regenerate shared contracts")
    add("generate", generate, "regenerate contracts and generated documents")
    p = add(
        "validate", validate, "generated files, links, structure, secrets, compose configuration"
    )
    p.add_argument("--skip-compose", action="store_true")
    p = add("check", check, "lint, types, tests, contracts, frontend build and validate")
    p.add_argument("--skip-compose", action="store_true")

    args = parser.parse_args()
    try:
        args.func(args)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(exc.returncode) from None


if __name__ == "__main__":
    main()
