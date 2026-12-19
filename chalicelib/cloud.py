"""Which AWS services are switched on, and shared helpers for them.

On AWS, template.yaml sets the environment variables below and every feature uses the
real service. Under `chalice local` (nothing set), each feature falls back to a local
stand-in so the whole app can be tried on a laptop with no AWS account.
"""

from __future__ import annotations

import os
import threading
from functools import lru_cache


def env(name: str) -> str | None:
    value = os.environ.get(name, "").strip()
    return value or None


def flag(name: str) -> bool:
    return (env(name) or "").lower() in ("1", "true", "yes")


@lru_cache(maxsize=None)
def client(service: str):
    import boto3

    return boto3.client(service)


def reset_clients() -> None:
    client.cache_clear()


class Outbox:
    """Local stand-in for Amazon SNS: keeps the messages that would have been sent, so
    they can be shown on screen when running without AWS."""

    def __init__(self) -> None:
        self.messages: list[dict] = []
        self._lock = threading.Lock()

    def add(self, channel: str, to: str, subject: str, body: str) -> None:
        with self._lock:
            self.messages.append({"channel": channel, "to": to, "subject": subject, "body": body})
            del self.messages[:-50]


OUTBOX = Outbox()
