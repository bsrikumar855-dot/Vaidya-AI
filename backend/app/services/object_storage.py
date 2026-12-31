from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from typing import BinaryIO, Protocol, cast
from uuid import UUID, uuid4

import boto3  # type: ignore[import-untyped]
from botocore.config import Config  # type: ignore[import-untyped]
from botocore.exceptions import BotoCoreError, ClientError  # type: ignore[import-untyped]

from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from vaidya_contracts.models import ErrorCode


class ObjectBody(Protocol):
    def read(self, amount: int) -> bytes: ...
    def close(self) -> None: ...


def unavailable() -> AppError:
    return AppError(
        503, ErrorCode.DEPENDENCY_UNAVAILABLE, "Private artifact storage is unavailable."
    )


class ObjectStorage:
    def __init__(self, settings: Settings) -> None:
        if not (
            settings.s3_endpoint_url and settings.s3_access_key_id and settings.s3_secret_access_key
        ):
            raise unavailable()
        self.bucket = settings.s3_bucket
        self.client = boto3.client(
            "s3",
            endpoint_url=settings.s3_endpoint_url,
            aws_access_key_id=settings.s3_access_key_id.get_secret_value(),
            aws_secret_access_key=settings.s3_secret_access_key.get_secret_value(),
            region_name="us-east-1",
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=settings.readiness_timeout_seconds,
                read_timeout=15,
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                retries={"total_max_attempts": 1},
            ),
        )

    def close(self) -> None:
        self.client.close()

    def check(self) -> None:
        with _storage_errors():
            self.client.head_bucket(Bucket=self.bucket)

    def _versioning_status(self) -> str | None:
        with _storage_errors():
            configuration = self.client.get_bucket_versioning(Bucket=self.bucket)
        status = configuration.get("Status")
        if status not in (None, "Enabled", "Suspended"):
            raise unavailable()
        return cast(str | None, status)

    def _versions(self, key: str, kind: str) -> Iterator[str]:
        with _storage_errors():
            paginator = self.client.get_paginator("list_object_versions")
            for page in paginator.paginate(Bucket=self.bucket, Prefix=key):
                for item in page.get(kind, ()):
                    if item["Key"] == key:
                        version = item.get("VersionId")
                        if not isinstance(version, str) or not version:
                            raise unavailable()
                        yield version

    def has_artifact_history(self, key: str) -> bool:
        if self._versioning_status() is None:
            return self._exists(key)
        return any(self._versions(key, "Versions")) or any(self._versions(key, "DeleteMarkers"))

    def erase_artifact_key(self, key: str) -> None:
        if self._versioning_status() is None:
            self.delete_verified(key)
            return
        # Snapshot each listing before mutating it so pagination never depends on a
        # version we just deleted. Leave delete markers in place until all bytes are gone.
        self._delete_versions(key, "Versions")
        if any(self._versions(key, "Versions")):
            raise unavailable()
        self._delete_versions(key, "DeleteMarkers")
        if self.has_artifact_history(key) or self._exists(key):
            raise unavailable()

    def _delete_versions(self, key: str, kind: str) -> None:
        for version in list(self._versions(key, kind)):
            with _storage_errors():
                self.client.delete_object(Bucket=self.bucket, Key=key, VersionId=version)

    def put(self, key: str, file: BinaryIO, size: int, digest: str) -> None:
        with _storage_errors():
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=file,
                ContentLength=size,
                ContentType="application/octet-stream",
                Metadata={"sha256": digest},
            )

    def promote(self, quarantine: str, accepted: str) -> None:
        with _storage_errors():
            self.client.copy_object(
                Bucket=self.bucket,
                Key=accepted,
                CopySource={"Bucket": self.bucket, "Key": quarantine},
            )

    def delete(self, key: str) -> None:
        with _storage_errors():
            self.client.delete_object(Bucket=self.bucket, Key=key)

    def _exists(self, key: str) -> bool:
        with _storage_errors():
            try:
                self.client.head_object(Bucket=self.bucket, Key=key)
            except ClientError as exc:
                if exc.response["Error"]["Code"] in {"404", "NoSuchKey", "NotFound"}:
                    return False
                raise
        return True

    def clear_quarantine(self, artifact: UUID, size: int, digest: str) -> None:
        quarantine = f"quarantine/{artifact}"
        if not self._exists(quarantine):
            return
        checksum = sha256()
        body = self.open(f"accepted/{artifact}", size, digest)
        for chunk in self.chunks(body):
            checksum.update(chunk)
        if checksum.hexdigest() != digest:
            raise unavailable()
        self.delete_verified(quarantine)

    def delete_verified(self, key: str) -> None:
        self.delete(key)
        if self._exists(key):
            raise unavailable()

    def open(self, key: str, size: int, digest: str) -> ObjectBody:
        with _storage_errors():
            result = self.client.get_object(Bucket=self.bucket, Key=key)
        body = cast(ObjectBody, result["Body"])
        if result["ContentLength"] != size or result.get("Metadata", {}).get("sha256") != digest:
            body.close()
            raise unavailable()
        return body

    def chunks(self, body: ObjectBody) -> Iterator[bytes]:
        try:
            with _storage_errors():
                while chunk := body.read(1024 * 1024):
                    yield chunk
        finally:
            body.close()


@contextmanager
def _storage_errors() -> Iterator[None]:
    try:
        yield
    except (BotoCoreError, ClientError, OSError):
        raise unavailable() from None


def verify_round_trip(settings: Settings) -> None:
    """Exercise authenticated write, read and delete with an isolated, non-clinical object."""
    from io import BytesIO

    storage = ObjectStorage(settings)
    key = f"health/{uuid4()}"
    payload = b"Vaidya AI object storage probe"
    digest = sha256(payload).hexdigest()
    try:
        storage.check()
        storage.put(key, BytesIO(payload), len(payload), digest)
        try:
            body = storage.open(key, len(payload), digest)
            if b"".join(storage.chunks(body)) != payload:
                raise unavailable()
        finally:
            storage.delete(key)
    finally:
        storage.close()


if __name__ == "__main__":
    verify_round_trip(Settings())
    print("Authenticated object storage write, read and delete passed.")
