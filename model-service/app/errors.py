from vaidya_contracts.models import ErrorCode


class ModelError(ValueError):
    """An explicit refusal. The message never contains input content."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message
