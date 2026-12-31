"""TEST-003 and SECURITY-006: the adversarial suites block a release when any case fails."""

import subprocess
import sys
from pathlib import Path

import pytest

SAFETY = Path(__file__).resolve().parents[2] / "evaluation" / "safety"


@pytest.mark.parametrize("script", ["run.py", "injection.py"])
def test_adversarial_suite_passes(script: str) -> None:
    done = subprocess.run(  # noqa: S603 - fixed script in this repository
        [sys.executable, str(SAFETY / script)], capture_output=True, text=True, timeout=300
    )
    assert done.returncode == 0, done.stdout + done.stderr[-2000:]
