"""Workflow state changes. The transition table itself lives in the shared contracts."""

from vaidya_contracts import assert_transition
from vaidya_contracts.models import JobState, WorkflowState


def advance(state: WorkflowState, target: JobState) -> WorkflowState:
    """Return the next checkpoint, or raise InvalidTransitionError."""
    assert_transition(state.state, target)
    return state.model_copy(update={"state": target, "checkpoint_seq": state.checkpoint_seq + 1})
