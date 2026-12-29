"""Check that every file and directory named by the Phase 0 master brief exists.

The list is read from the brief (sections 16-18), so it cannot drift from it.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRIEF = ROOT / "docs/product/source/PHASE_0_MASTER_BRIEF.md"

# Path -> documented reason why it is intentionally absent.
DEVIATIONS: dict[str, str] = {}


def tree_paths(text: str) -> set[str]:
    paths: set[str] = set()
    stack: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^((?:│   |    )*)(?:├──|└──) (\S+)", line)
        if m:
            depth = len(m[1]) // 4
            stack = [*stack[:depth], m[2].rstrip("/")]
            paths.add("/".join(stack))
    return paths


def present() -> set[str]:
    """Files git would keep, plus their directories. Git drops empty directories, so they do not count."""
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines()  # fmt: skip
    found: set[str] = set()
    for file in listed:
        if (ROOT / file).exists():
            found.add(file)
            found.update(parent.as_posix() for parent in Path(file).parents)
    return found


def main() -> int:
    text = BRIEF.read_text("utf-8")
    documents = set(re.findall(r"`((?:docs|frontend|backend|intelligence|model-service|knowledge|"
                               r"evaluation|infrastructure|tests)/[\w./-]+\.(?:md|yaml))`", text))  # fmt: skip
    required = tree_paths(text) | documents
    if len(required) < 200:
        print(f"Only {len(required)} paths parsed from the brief; the parser or brief is broken")
        return 1
    missing = sorted(required - present())
    accepted = [p for p in missing if p in DEVIATIONS]
    problems = [p for p in missing if p not in DEVIATIONS]
    print(
        f"{len(required)} required paths, {len(problems)} missing, {len(accepted)} accepted deviations"
    )
    for p in accepted:
        print(f"  accepted: {p} ({DEVIATIONS[p]})")
    for p in problems:
        print(f"  MISSING: {p}")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
