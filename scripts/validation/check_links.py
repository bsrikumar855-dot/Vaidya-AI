"""Check relative links and heading anchors in every Markdown file. External URLs are not fetched."""

import re
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")


def prose(path: Path) -> list[str]:
    """Lines with fenced blocks blanked."""
    out, fenced = [], False
    for line in path.read_text("utf-8").splitlines():
        if FENCE.match(line):
            fenced = not fenced
            out.append("")
        else:
            out.append("" if fenced else line)
    return out


@lru_cache
def anchors(path: Path) -> frozenset[str]:
    found: set[str] = set()
    for line in prose(path):
        found.update(re.findall(r"<a\s+(?:id|name)=\"([^\"]+)\"", line))
        if m := re.match(r"#{1,6}\s+(.+?)\s*#*$", line):
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m[1])
            slug = re.sub(r"[^\w\- ]", "", text.lower()).replace(" ", "-")
            candidate, n = slug, 0
            while candidate in found:
                n += 1
                candidate = f"{slug}-{n}"
            found.add(candidate)
    return frozenset(found)


def main() -> int:
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "*.md"],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.splitlines()  # fmt: skip
    problems, count = [], 0
    files = [ROOT / f for f in listed if (ROOT / f).is_file()]
    for path in files:
        for number, line in enumerate(prose(path), 1):
            for target in LINK.findall(re.sub(r"`[^`]*`", "``", line)):
                if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
                    continue
                count += 1
                file, _, anchor = unquote(target).partition("#")
                dest = (path.parent / file).resolve() if file else path
                where = f"{path.relative_to(ROOT)}:{number}: {target}"
                if not dest.is_relative_to(ROOT) or not dest.exists():
                    problems.append(f"{where} (missing file)")
                elif anchor and dest.suffix == ".md" and anchor.lower() not in anchors(dest):
                    problems.append(f"{where} (missing heading)")
    print(f"Checked {count} relative links in {len(files)} Markdown files: {len(problems)} broken")
    print(*problems, sep="\n")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
