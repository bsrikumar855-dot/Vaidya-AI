"""Snapshot the served OpenAPI schema and generate client types."""

import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from app.config.settings import Settings
from app.main import create_app

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / "packages/api-client"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    npm = shutil.which("npm")
    if npm is None:
        raise SystemExit("npm is required to generate API client types.")
    schema = (
        json.dumps(
            create_app(Settings(app_env="test", database_url=None)).openapi(),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
    with TemporaryDirectory() as directory:
        source = Path(directory) / "openapi.json"
        output = Path(directory) / "schema.ts"
        source.write_text(schema, encoding="utf-8")
        subprocess.run(
            [
                npm,
                "run",
                "generate",
                "-w",
                "@vaidya/api-codegen",
                "--",
                str(source),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            check=True,
        )
        types = output.read_text(encoding="utf-8")
    for path, expected in ((PACKAGE / "openapi.json", schema), (PACKAGE / "src/schema.ts", types)):
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != expected:
                raise SystemExit(f"{path.name} is stale. Run python scripts/dev.py generate.")
        else:
            path.write_text(expected, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
