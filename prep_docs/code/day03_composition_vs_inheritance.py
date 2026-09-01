"""Auto-extracted runnable code from day03_composition_vs_inheritance.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import List, Protocol, runtime_checkable


class DeliveryStatus(Enum):
    SUCCESS = auto()
    FAILURE = auto()


@dataclass(frozen=True)
class Message:
    recipient: str
    subject: str
    body: str


@dataclass(frozen=True)
class DeliveryResult:
    channel: str
    status: DeliveryStatus
    attempts: int
    detail: str = ""


@runtime_checkable
class Channel(Protocol):
    """Pure interface: how to deliver a single message once."""

    def send(self, message: Message) -> DeliveryResult: ...
    def name(self) -> str: ...


class EmailChannel:
    def __init__(self, smtp_host: str) -> None:
        self._smtp_host = smtp_host

    def name(self) -> str:
        return "email"

    def send(self, message: Message) -> DeliveryResult:
        # real impl would talk to SMTP; here we simulate success
        return DeliveryResult(self.name(), DeliveryStatus.SUCCESS, attempts=1)


class SmsChannel:
    def __init__(self, gateway_url: str) -> None:
        self._gateway_url = gateway_url

    def name(self) -> str:
        return "sms"

    def send(self, message: Message) -> DeliveryResult:
        return DeliveryResult(self.name(), DeliveryStatus.SUCCESS, attempts=1)


class PushChannel:
    def name(self) -> str:
        return "push"

    def send(self, message: Message) -> DeliveryResult:
        return DeliveryResult(self.name(), DeliveryStatus.SUCCESS, attempts=1)


@dataclass(frozen=True)
class RetryPolicy:
    """A separate axis of variation, composed into the sender."""
    max_attempts: int = 3

    def should_retry(self, attempt: int, result: DeliveryResult) -> bool:
        return (
            result.status is DeliveryStatus.FAILURE
            and attempt < self.max_attempts
        )


class NotificationService:
    """Orchestrates delivery. Channels and retry are injected (DI)."""

    def __init__(self, retry: RetryPolicy | None = None) -> None:
        self._retry = retry or RetryPolicy()

    def notify(self, message: Message, channels: List[Channel]) -> List[DeliveryResult]:
        results: List[DeliveryResult] = []
        for channel in channels:
            results.append(self._send_with_retry(message, channel))
        return results

    def _send_with_retry(self, message: Message, channel: Channel) -> DeliveryResult:
        attempt = 0
        result = DeliveryResult(channel.name(), DeliveryStatus.FAILURE, attempts=0)
        while True:
            attempt += 1
            result = channel.send(message)
            result = DeliveryResult(
                result.channel, result.status, attempts=attempt, detail=result.detail
            )
            if not self._retry.should_retry(attempt, result):
                return result

svc = NotificationService(RetryPolicy(max_attempts=2))
msg = Message("a@b.com", "Hi", "Your order is ready")
results = svc.notify(msg, [EmailChannel("smtp.local"), SmsChannel("http://sms")])
for r in results:
    print(r.channel, r.status.name, r.attempts)

class Notification:
    def send(self): ...
    def format(self): return self.body

class EmailNotification(Notification):
    def send(self): print("email:", self.format())

class UrgentEmailNotification(EmailNotification):
    def format(self): return "URGENT " + super().format()
    def send(self):
        for _ in range(3):  # retry baked in
            super().send()
