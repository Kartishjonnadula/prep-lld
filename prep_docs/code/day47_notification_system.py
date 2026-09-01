"""Auto-extracted runnable code from day47_notification_system.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import IntEnum
import threading
import queue
import time
import itertools


class Priority(IntEnum):
    # lower value = higher priority (PriorityQueue is a min-heap)
    URGENT = 0
    HIGH = 1
    NORMAL = 2
    LOW = 3


@dataclass
class Notification:
    id: str
    user_id: str
    priority: Priority
    subject: str
    body: str
    channels: list[str] = field(default_factory=lambda: ["push", "sms", "email"])
    attempts: int = 0


# ---------- Templates ----------

class NotificationTemplate:
    def __init__(self, name: str, subject: str, body: str):
        self.name = name
        self.subject = subject
        self.body = body

    def render(self, context: dict) -> tuple[str, str]:
        return (self.subject.format(**context), self.body.format(**context))


class TemplateRegistry:
    def __init__(self):
        self._templates: dict[str, NotificationTemplate] = {}

    def register(self, template: NotificationTemplate) -> None:
        self._templates[template.name] = template

    def get(self, name: str) -> NotificationTemplate:
        return self._templates[name]


# ---------- Channel interface + Adapters ----------

class Channel(ABC):
    @abstractmethod
    def send(self, notification: Notification) -> bool: ...
    @abstractmethod
    def name(self) -> str: ...


# Stub provider SDKs with heterogeneous APIs + configurable failure
class EmailSDK:
    def __init__(self, fail_times: int = 0): self.fail_times = fail_times
    def send_email(self, to, subject, body) -> dict:
        if self.fail_times > 0:
            self.fail_times -= 1
            raise ConnectionError("smtp down")
        return {"status": "ok"}


class SmsSDK:
    def __init__(self, fail_times: int = 0): self.fail_times = fail_times
    def text(self, number, message) -> bool:
        if self.fail_times > 0:
            self.fail_times -= 1
            return False
        return True


class PushSDK:
    def __init__(self, fail_times: int = 0): self.fail_times = fail_times
    def notify(self, device_token, payload) -> bool:
        if self.fail_times > 0:
            self.fail_times -= 1
            raise TimeoutError("push gateway timeout")
        return True


class EmailAdapter(Channel):
    def __init__(self, sdk: EmailSDK): self.sdk = sdk
    def name(self) -> str: return "email"
    def send(self, n: Notification) -> bool:
        try:
            r = self.sdk.send_email(n.user_id, n.subject, n.body)
            return r.get("status") == "ok"
        except Exception:
            return False


class SmsAdapter(Channel):
    def __init__(self, sdk: SmsSDK): self.sdk = sdk
    def name(self) -> str: return "sms"
    def send(self, n: Notification) -> bool:
        try:
            return self.sdk.text(n.user_id, n.body)
        except Exception:
            return False


class PushAdapter(Channel):
    def __init__(self, sdk: PushSDK): self.sdk = sdk
    def name(self) -> str: return "push"
    def send(self, n: Notification) -> bool:
        try:
            return self.sdk.notify(n.user_id, {"t": n.subject, "b": n.body})
        except Exception:
            return False


# ---------- Retry Decorator (is-a Channel, has-a Channel) ----------

class RetryingChannel(Channel):
    def __init__(self, inner: Channel, max_attempts: int = 3,
                 base_delay: float = 0.01):
        self._inner = inner
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def name(self) -> str: return f"retry({self._inner.name()})"

    def send(self, n: Notification) -> bool:
        for attempt in range(self.max_attempts):
            if self._inner.send(n):
                return True
            n.attempts += 1
            time.sleep(self.base_delay * (2 ** attempt))  # exp backoff
        return False


# ---------- Chain of Responsibility (fallback) ----------

class ChannelChain:
    def __init__(self, channels: list[Channel]):
        self._channels = channels     # ordered: try first to last

    def deliver(self, n: Notification) -> str | None:
        for ch in self._channels:
            if ch.name().split("(")[-1].rstrip(")") in n.channels or True:
                if ch.send(n):
                    return ch.name()
        return None                   # all channels exhausted


# ---------- Rate Limiter (per-user token bucket, thread-safe) ----------

class RateLimiter:
    def __init__(self, capacity: int, refill_per_sec: float):
        self.capacity = capacity
        self.refill = refill_per_sec
        self._buckets: dict[str, tuple[float, float]] = {}  # user -> (tokens, ts)
        self._lock = threading.Lock()

    def allow(self, user_id: str) -> bool:
        now = time.monotonic()
        with self._lock:
            tokens, last = self._buckets.get(user_id, (self.capacity, now))
            tokens = min(self.capacity, tokens + (now - last) * self.refill)
            if tokens >= 1.0:
                self._buckets[user_id] = (tokens - 1.0, now)
                return True
            self._buckets[user_id] = (tokens, now)
            return False


# ---------- Priority queue wrapper ----------

class NotificationQueue:
    def __init__(self):
        self._pq: "queue.PriorityQueue" = queue.PriorityQueue()
        self._seq = itertools.count()   # tie-breaker keeps FIFO within a priority

    def put(self, n: Notification) -> None:
        self._pq.put((int(n.priority), next(self._seq), n))

    def get(self, timeout: float | None = None) -> Notification:
        _, _, n = self._pq.get(timeout=timeout)
        return n

    def empty(self) -> bool:
        return self._pq.empty()


# ---------- Dispatcher: thread pool of workers ----------

class NotificationDispatcher:
    def __init__(self, chain: ChannelChain, limiter: RateLimiter,
                 num_workers: int = 4):
        self.queue = NotificationQueue()
        self.chain = chain
        self.limiter = limiter
        self.num_workers = num_workers
        self._threads: list[threading.Thread] = []
        self._stop = threading.Event()
        self.delivered: list[tuple[str, str]] = []   # (notif_id, channel)
        self.dropped: list[str] = []
        self._result_lock = threading.Lock()

    def submit(self, n: Notification) -> None:
        self.queue.put(n)

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                n = self.queue.get(timeout=0.05)
            except queue.Empty:
                continue
            if not self.limiter.allow(n.user_id):
                with self._result_lock:
                    self.dropped.append(n.id)     # policy: drop when throttled
                continue
            channel = self.chain.deliver(n)
            with self._result_lock:
                if channel:
                    self.delivered.append((n.id, channel))
                else:
                    self.dropped.append(n.id)

    def start(self) -> None:
        for _ in range(self.num_workers):
            t = threading.Thread(target=self._worker, daemon=True)
            t.start()
            self._threads.append(t)

    def stop(self) -> None:
        self._stop.set()
        for t in self._threads:
            t.join(timeout=1.0)


# ---------- Observer: domain event -> notification ----------

class EventObserver(ABC):
    @abstractmethod
    def on_event(self, event: str, context: dict) -> None: ...


class NotificationEventObserver(EventObserver):
    _ids = itertools.count(1)

    def __init__(self, dispatcher: NotificationDispatcher,
                 registry: TemplateRegistry,
                 event_config: dict[str, tuple[str, Priority]]):
        self.dispatcher = dispatcher
        self.registry = registry
        self.event_config = event_config   # event -> (template_name, priority)

    def on_event(self, event: str, context: dict) -> None:
        template_name, priority = self.event_config[event]
        subject, body = self.registry.get(template_name).render(context)
        n = Notification(
            id=f"n-{next(self._ids)}",
            user_id=context["user_id"],
            priority=priority,
            subject=subject,
            body=body,
        )
        self.dispatcher.submit(n)

import time


def _chain(email_fail=0, sms_fail=0, push_fail=0, retry=True):
    email = EmailAdapter(EmailSDK(email_fail))
    sms = SmsAdapter(SmsSDK(sms_fail))
    push = PushAdapter(PushSDK(push_fail))
    if retry:
        push = RetryingChannel(push, max_attempts=2, base_delay=0.001)
        sms = RetryingChannel(sms, max_attempts=2, base_delay=0.001)
    return ChannelChain([push, sms, email])


def _notif(uid="u1", pri=Priority.NORMAL):
    return Notification("n1", uid, pri, "subj", "body")


def test_adapter_normalizes_channels():
    assert EmailAdapter(EmailSDK()).send(_notif()) is True
    assert SmsAdapter(SmsSDK()).send(_notif()) is True
    assert PushAdapter(PushSDK()).send(_notif()) is True


def test_retry_decorator_recovers_after_transient_failure():
    push = RetryingChannel(PushAdapter(PushSDK(fail_times=1)),
                           max_attempts=3, base_delay=0.001)
    assert push.send(_notif()) is True     # first attempt fails, second succeeds


def test_chain_falls_back_push_to_sms():
    chain = _chain(push_fail=5)             # push always fails
    used = chain.deliver(_notif())
    assert used is not None and "sms" in used


def test_chain_all_fail_returns_none():
    chain = _chain(push_fail=9, sms_fail=9, email_fail=9)
    assert chain.deliver(_notif()) is None


def test_rate_limiter_blocks_after_capacity():
    rl = RateLimiter(capacity=2, refill_per_sec=0.0)
    assert rl.allow("u1") and rl.allow("u1")
    assert rl.allow("u1") is False          # third blocked


def test_priority_queue_orders_urgent_first():
    q = NotificationQueue()
    q.put(_notif(pri=Priority.LOW))
    q.put(_notif(pri=Priority.URGENT))
    q.put(_notif(pri=Priority.NORMAL))
    assert q.get().priority == Priority.URGENT
    assert q.get().priority == Priority.NORMAL
    assert q.get().priority == Priority.LOW


def test_dispatcher_end_to_end():
    chain = _chain(push_fail=0)
    rl = RateLimiter(capacity=100, refill_per_sec=100)
    disp = NotificationDispatcher(chain, rl, num_workers=4)
    disp.start()
    for i in range(20):
        disp.submit(Notification(f"n{i}", "u1", Priority.NORMAL, "s", "b"))
    time.sleep(0.3)
    disp.stop()
    assert len(disp.delivered) == 20
    assert all(ch == "retry(push)" for _, ch in disp.delivered)


def test_observer_event_to_notification():
    chain = _chain()
    rl = RateLimiter(capacity=100, refill_per_sec=100)
    disp = NotificationDispatcher(chain, rl, num_workers=2)
    reg = TemplateRegistry()
    reg.register(NotificationTemplate("shipped",
                 "Order {order_id} shipped", "Hi {name}, it's on the way"))
    obs = NotificationEventObserver(disp, reg,
            {"order_shipped": ("shipped", Priority.HIGH)})
    disp.start()
    obs.on_event("order_shipped",
                 {"user_id": "u1", "order_id": "42", "name": "Alice"})
    time.sleep(0.2)
    disp.stop()
    assert len(disp.delivered) == 1

def notify(user, message):
    try:
        push_sdk.notify(user.token, message)
    except Exception:
        try:
            sms_sdk.text(user.phone, message)   # fallback hardcoded
        except Exception:
            email_sdk.send_email(user.email, "Notice", message)
