import base64
import hmac
from datetime import datetime
from uuid import UUID

from app.core.exceptions.errors import AppError
from vaidya_contracts.models import ErrorCode


def encode_cursor(key: bytes, scope: bytes, position: tuple[datetime, UUID]) -> str:
    created_at, item_id = position
    payload = f"{created_at.isoformat()}/{item_id}".encode()
    signature = hmac.digest(key, scope + b":" + payload, "sha256")
    return base64.urlsafe_b64encode(signature + payload).decode()


def decode_cursor(key: bytes, scope: bytes, cursor: str | None) -> tuple[datetime, UUID] | None:
    if cursor is None:
        return None
    try:
        decoded = base64.b64decode(cursor, altchars=b"-_", validate=True)
        signature, payload = decoded[:32], decoded[32:]
        if not hmac.compare_digest(signature, hmac.digest(key, scope + b":" + payload, "sha256")):
            raise ValueError("invalid signature")
        created_at, item_id = payload.decode().split("/")
        return datetime.fromisoformat(created_at), UUID(item_id)
    except ValueError as exc:
        raise AppError(422, ErrorCode.VALIDATION_FAILED, "Invalid pagination cursor.") from exc
