import socket
import struct
from enum import StrEnum
from time import monotonic
from typing import BinaryIO

from app.config.settings import Settings


class ScanVerdict(StrEnum):
    CLEAN = "clean"
    REJECTED = "rejected"
    UNAVAILABLE = "unavailable"


def _remaining(deadline: float) -> float:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise TimeoutError
    return remaining


def scan_file(settings: Settings, file: BinaryIO) -> ScanVerdict:
    """Consult a configured private ClamAV daemon using its bounded INSTREAM protocol."""
    if not settings.clamd_host:
        return ScanVerdict.UNAVAILABLE
    deadline = monotonic() + settings.clamd_timeout_seconds
    file.seek(0)
    try:
        with socket.create_connection(
            (settings.clamd_host, settings.clamd_port), timeout=5
        ) as server:
            server.settimeout(_remaining(deadline))
            server.sendall(b"zINSTREAM\0")
            while block := file.read(64 * 1024):
                server.settimeout(_remaining(deadline))
                server.sendall(struct.pack("!I", len(block)) + block)
            server.settimeout(_remaining(deadline))
            server.sendall(struct.pack("!I", 0))
            reply = bytearray()
            while len(reply) < 1024 and not reply.endswith(b"\0"):
                server.settimeout(_remaining(deadline))
                block = server.recv(1024 - len(reply))
                if not block:
                    break
                reply.extend(block)
    except OSError:
        return ScanVerdict.UNAVAILABLE
    if reply == b"stream: OK\0":
        return ScanVerdict.CLEAN
    if reply.startswith(b"stream: ") and reply.endswith(b" FOUND\0"):
        return ScanVerdict.REJECTED
    return ScanVerdict.UNAVAILABLE
