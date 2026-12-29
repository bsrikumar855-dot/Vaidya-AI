"""JobState transitions, read from the canonical state machine."""

import json
from importlib.resources import files

from vaidya_contracts.models import JobState

_MACHINE = json.loads(files("vaidya_contracts").joinpath("job-state.json").read_text("utf-8"))

INITIAL_STATE = JobState(_MACHINE["initial"])
TERMINAL_STATES = frozenset(JobState(s) for s in _MACHINE["terminal"])
TRANSITIONS: dict[JobState, frozenset[JobState]] = {
    JobState(src): frozenset(JobState(d) for d in dst)
    for src, dst in _MACHINE["transitions"].items()
}


class InvalidTransitionError(ValueError):
    pass


def can_transition(current: JobState, target: JobState) -> bool:
    return target in TRANSITIONS[current]


def assert_transition(current: JobState, target: JobState) -> None:
    if not can_transition(current, target):
        raise InvalidTransitionError(f"{current.value} -> {target.value} is not allowed")
