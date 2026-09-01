# Day 47 — Notification System: Full LLD

> Week 7 · Day 47 · Estimated 150 min
> Prereq: Days 43–46, Week 3 (Strategy, Factory, Observer, Decorator), Week 4 (queue, thread pool, locks).
> The pattern finale of the week. This one problem *justifiably* uses **five** patterns — and the discipline is showing each earns its place (Day 48 attacks the anti-pattern of using them when they don't).

---

## Learning Objective

By the end of this lesson you will be able to:

- Design a **pluggable multi-channel** notification pipeline (Email/SMS/Push) using **Strategy** for channel selection and **Adapter** to wrap heterogeneous third-party SDKs behind one interface.
- Add **retry with backoff** transparently via a **Decorator** that wraps any channel — without editing the channel.
- Fall back across channels with **Chain of Responsibility** (try Push → SMS → Email until one succeeds).
- Enforce **per-user rate limiting** and **priority** delivery (priority queue).
- Trigger notifications from domain events via **Observer**, and process them asynchronously with a **queue + thread pool**.

---

## Mental Model

> **A notification system is a pipeline: an event produces a notification, it's prioritized and rate-limited on the way in, then routed through a chain of channels — each channel a pluggable adapter, optionally wrapped in retry — until one succeeds. Workers pull from a priority queue.**

Read that sentence again; each clause is a pattern:
- "event produces a notification" → **Observer**
- "prioritized on the way in" → **priority queue**
- "rate-limited" → a **rate limiter** guard
- "chain of channels until one succeeds" → **Chain of Responsibility**
- "each channel a pluggable adapter" → **Adapter** behind a common interface (**Strategy** to pick)
- "wrapped in retry" → **Decorator**
- "workers pull" → **thread pool**

The senior skill isn't knowing these patterns — it's seeing that this specific problem's requirements *demand each one* and being able to defend removing any that don't.

---

## Why This Matters

**In interviews.** Notification System is the canonical "show me you know patterns *and* restraint" problem. The trap is pattern soup — using Builder, Singleton, Visitor because you can. The win is: each pattern maps to a stated requirement (retry → Decorator, fallback → Chain, heterogeneous SDKs → Adapter). If a requirement is absent, you *don't* add the pattern. That judgment is the senior signal.

**In real systems.** Every product has one of these. The seams here — pluggable channels, per-channel retry policy, fallback order, rate limits, async workers — are exactly what lets a notification platform onboard a new channel (WhatsApp, Slack) or a new provider (Twilio → MessageBird) without a rewrite.

---

## Concept — the pipeline

### Stage 0: Clarify

- Channels: Email, SMS, Push — extensible to more? (Yes; new channel = new adapter, no core change.)
- Fallback: if push fails, try SMS, then email? (Yes — Chain of Responsibility over an ordered channel list.)
- Retries: per channel, with backoff? (Yes — Decorator, so retry policy is orthogonal to the channel.)
- Rate limits: per user? per channel? (Per user, token-bucket, thread-safe.)
- Priority: are some notifications urgent (OTP) vs bulk (marketing)? (Yes — priority queue.)
- Templates: reusable content with variables? (Yes — a `TemplateRegistry`.)
- Sync or async? (Async — producers enqueue; a worker pool delivers.)

> **Bounded scope:** Domain events (via Observer) create `Notification`s from templates. Each is enqueued into a **priority queue**. A **thread pool** of workers dequeues; a per-user **rate limiter** may defer/drop. Delivery runs a **Chain of Responsibility** over the user's preferred channels; each channel is an **Adapter** over a (stubbed) provider SDK, optionally wrapped by a **retry Decorator**. In-memory; providers stubbed with configurable failure.

### Stage 1: Use Cases

1. A domain event (e.g., "order shipped") fires → observer builds a `Notification` from a template → enqueues it.
2. Worker dequeues highest-priority notification → checks rate limit → delivers via channel chain.
3. Push fails → chain falls back to SMS → falls back to Email.
4. A channel transiently fails → retry Decorator retries with exponential backoff, then gives up (chain continues).
5. A user exceeds their rate limit → notification is deferred or dropped per policy.
6. Add a new channel (Slack) → register an adapter; no core code changes.

### Stage 2: Entities

- **Notification** (id, user, `Priority`, rendered content, channel prefs, attempts)
- **Priority** (enum: URGENT, HIGH, NORMAL, LOW)
- **NotificationTemplate** (name, body-with-placeholders, render(context))
- **TemplateRegistry** (name → template)
- **Channel** (interface: `send(notification) -> bool`) — the Strategy/Adapter seam
- **EmailAdapter / SmsAdapter / PushAdapter** — Adapters over provider SDKs
- **RetryingChannel** (Decorator wrapping a `Channel`)
- **ChannelChain** (Chain of Responsibility over ordered channels)
- **RateLimiter** (per-user token bucket)
- **NotificationQueue** (priority queue)
- **NotificationDispatcher** (thread pool of workers)
- **EventObserver** (Observer bridging domain events → notifications)

### Stage 3: Responsibilities

| Responsibility | Owner | Rationale |
|---|---|---|
| Render content from template + data | `NotificationTemplate.render` | Content generation isolated. |
| Send via one provider | `EmailAdapter/SmsAdapter/PushAdapter` | Adapter hides SDK differences. |
| Retry a flaky send | `RetryingChannel` (Decorator) | Retry is orthogonal to channel. |
| Fall back across channels | `ChannelChain` (CoR) | Ordered try-until-success. |
| Throttle per user | `RateLimiter` | Cross-cutting guard. |
| Order by urgency | `NotificationQueue` (priority queue) | Urgent before bulk. |
| Run workers | `NotificationDispatcher` (thread pool) | Async throughput. |
| Turn events into notifications | `EventObserver` | Decouple domain from delivery. |

### Stage 4: Relationships

- `NotificationDispatcher` **association** `NotificationQueue`, `RateLimiter`, `ChannelChain`.
- `ChannelChain` **aggregation** ordered `Channel`s.
- `RetryingChannel` **decorates** a `Channel` (holds one, is one).
- Adapters **implement** `Channel`, **wrap** provider SDKs.
- `EventObserver` **association** `TemplateRegistry` + `NotificationQueue`.

### Stage 5: Patterns justified (each mapped to a requirement)

| Pattern | Requirement it satisfies | Why not simpler |
|---|---|---|
| **Adapter** | Email/SMS/Push SDKs have different APIs | Unify under `Channel` so callers are SDK-agnostic |
| **Strategy** | Pick which channel(s) per user/notification | Runtime-selectable behavior, OCP |
| **Decorator** | Retry with backoff, per channel | Wrap any channel without editing it; compose retry + logging |
| **Chain of Responsibility** | Fallback order Push→SMS→Email | Each channel decides to handle or pass; add/reorder without touching others |
| **Observer** | Domain events trigger notifications | Domain code shouldn't import notification code |
| **Priority queue + thread pool** | Urgent-first, async throughput | Concurrency requirement, not a GoF pattern but a design choice |

**Restraint:** No Singleton (inject the dispatcher), no Builder (dataclass is enough), no Visitor. Day 48 drills why adding those would be pattern soup.

---

## Guided Reasoning (answer before opening the solution)

1. Map each of the five patterns to the *one requirement* that justifies it. If you deleted the "fallback" requirement, which pattern disappears?
2. Why is retry a **Decorator** and not baked into each adapter? What does the Decorator let you compose?
3. Chain of Responsibility vs a simple `for channel in channels: if channel.send(): break`. When is the explicit chain worth it, and when is the loop fine? (Be honest — this is a restraint question.)
4. Where does rate limiting sit in the pipeline — before or after priority ordering? Before or after the channel chain? Why?
5. Two worker threads deliver to the same user simultaneously. What must the `RateLimiter` guarantee, and how?
6. Why a priority queue rather than FIFO? Give the OTP-vs-marketing scenario.
7. Adding a Slack channel: exactly what do you write and what do you *not* touch? (Tests your seams.)

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Priority {
        <<enum>>
        URGENT
        HIGH
        NORMAL
        LOW
    }
    class Notification {
        +str id
        +str user_id
        +Priority priority
        +str subject
        +str body
        +int attempts
    }
    class NotificationTemplate {
        +str name
        +str template
        +render(context) tuple
    }
    class Channel {
        <<interface>>
        +send(notification) bool
        +name() str
    }
    class EmailAdapter {
        -EmailSDK sdk
        +send(n) bool
    }
    class SmsAdapter {
        -SmsSDK sdk
        +send(n) bool
    }
    class PushAdapter {
        -PushSDK sdk
        +send(n) bool
    }
    class RetryingChannel {
        -Channel inner
        -int max_attempts
        -float base_delay
        +send(n) bool
    }
    class ChannelChain {
        -list channels
        +deliver(n) bool
    }
    class RateLimiter {
        -dict buckets
        -Lock lock
        +allow(user_id) bool
    }
    class NotificationQueue {
        -PriorityQueue pq
        +put(n)
        +get() Notification
    }
    class NotificationDispatcher {
        -NotificationQueue queue
        -RateLimiter limiter
        -ChannelChain chain
        -ThreadPool workers
        +submit(n)
        +start()
    }
    class EventObserver {
        <<interface>>
        +on_event(event, context)
    }

    Channel <|.. EmailAdapter
    Channel <|.. SmsAdapter
    Channel <|.. PushAdapter
    Channel <|.. RetryingChannel
    RetryingChannel o-- Channel
    ChannelChain o-- Channel
    NotificationDispatcher --> NotificationQueue
    NotificationDispatcher --> RateLimiter
    NotificationDispatcher --> ChannelChain
    EventObserver --> NotificationQueue
    EventObserver --> NotificationTemplate
```

### Interaction Modeling (Mermaid sequence) — event → deliver with fallback + retry

```mermaid
sequenceDiagram
    participant Domain
    participant Obs as EventObserver
    participant Q as PriorityQueue
    participant W as Worker (pool)
    participant RL as RateLimiter
    participant Chain as ChannelChain
    participant Push as RetryingChannel(Push)
    participant Sms as SmsAdapter

    Domain->>Obs: on_event("order_shipped", ctx)
    Obs->>Obs: render template -> Notification(HIGH)
    Obs->>Q: put(notification)
    W->>Q: get() (highest priority first)
    W->>RL: allow(user_id)?
    RL-->>W: True
    W->>Chain: deliver(notification)
    Chain->>Push: send()
    Push->>Push: attempt1 fail -> backoff -> attempt2 fail
    Push-->>Chain: False (gave up)
    Chain->>Sms: send()
    Sms-->>Chain: True
    Chain-->>W: delivered via SMS
```

### Design Decisions

1. **`Channel` is one interface; adapters hide SDK differences.** Callers never see `smtp.send()` vs `twilio.messages.create()`. Adding a provider = new adapter.
2. **Retry is a Decorator, not adapter code.** `RetryingChannel` wraps *any* `Channel`, retrying with exponential backoff. You can wrap Push but not Email, or wrap with different policies — composition, not duplication. It *is-a* `Channel`, so the chain treats it uniformly.
3. **Fallback via Chain of Responsibility.** `ChannelChain.deliver` tries channels in order until one returns `True`. Reordering fallback = reordering the list. Each channel is independent.
4. **Rate limit *after* dequeue, *before* the chain.** Priority ordering decides *what's next*; the limiter decides *whether to send now*. Placing it before the chain avoids burning retries on throttled users.
5. **Priority queue + thread pool.** URGENT (OTP) jumps ahead of LOW (marketing). Workers pull concurrently for throughput. The queue is thread-safe; the rate limiter is lock-guarded.
6. **Observer bridges domain → notifications.** Domain code fires an event; the observer renders and enqueues. The order service never imports the email SDK.

### Python Implementation

```python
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
```

### Code Walkthrough

- **`Priority` is an `IntEnum`** so the `PriorityQueue` (a min-heap) naturally orders URGENT(0) first. The `NotificationQueue` adds a monotonic sequence number as a tie-breaker so same-priority items stay FIFO.
- **Adapters** each wrap a different stub SDK with a different method signature (`send_email` vs `text` vs `notify`) and normalize to `send(n) -> bool`. That normalization *is* the Adapter pattern's job.
- **`RetryingChannel`** is both an `is-a Channel` (so the chain treats it uniformly) and a `has-a Channel` (the wrapped inner). It retries with exponential backoff, then returns `False` so the chain can fall back. Retry policy is per-wrap, not baked into adapters.
- **`ChannelChain.deliver`** iterates channels, returning the name of the first that succeeds, or `None` if all fail. Fallback order = list order.
- **`RateLimiter`** is a per-user token bucket guarded by a lock so concurrent workers can't both spend the last token. Refill is time-based.
- **`NotificationDispatcher`** runs a fixed worker pool; each worker dequeues, checks the limiter, then runs the chain, recording results under a lock.
- **`NotificationEventObserver`** maps a domain event to a template + priority, renders, and submits — the domain never touches channels.

### Tests

```python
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
```

### Senior Discussion

- **Why Decorator for retry, not a base-class method?** A base method forces every channel to inherit retry; a Decorator lets you choose *per channel* and *compose* (retry + rate-log + circuit-breaker as separate wraps). It also keeps adapters single-responsibility.
- **CoR vs a for-loop — the honest take.** For fixed, simple fallback, a `for` loop is fine and *less* code — say so in an interview. The explicit chain earns its keep when channels need to *decide* whether to handle (e.g., "SMS only for URGENT," "email suppressed at night"), or when the chain is configured dynamically. Choosing the loop when the chain isn't needed is itself the restraint signal.
- **Rate limiter placement.** After dequeue, before the chain: priority decides order; the limiter decides admission; the chain does delivery. If a user is throttled we drop/defer *before* spending retries.
- **Backoff + thundering herd.** Real systems add jitter to backoff so retries don't synchronize. Note it; `base_delay * 2**attempt * random` is the fix.
- **Dead-letter & idempotency.** Failed-after-all-channels notifications should go to a dead-letter store for inspection, and delivery should be idempotent per notification id so a re-run doesn't double-notify.
- **Pattern count is a red flag *unless* justified.** Five patterns here is defensible because each maps to a requirement. Day 48 shows the same problem with two requirements removed — and two patterns should vanish with them.

### Refactoring Exercise

Start from a procedural `notify(user, message)`:

```python
def notify(user, message):
    try:
        push_sdk.notify(user.token, message)
    except Exception:
        try:
            sms_sdk.text(user.phone, message)   # fallback hardcoded
        except Exception:
            email_sdk.send_email(user.email, "Notice", message)
```

1. Extract each provider call behind a `Channel` adapter.
2. Replace the nested try/except fallback with a `ChannelChain`.
3. Add retry to push via a `RetryingChannel` decorator (don't touch `PushAdapter`).
4. Add a per-user `RateLimiter` guard.
5. Make it async with a priority queue + worker pool.
6. Trigger it from an event via an Observer instead of a direct call.

For each step, name the pattern and the requirement it satisfies. Then **delete the retry and fallback requirements** and show which code you'd remove — proving you add patterns only for stated needs.

### Interview Questions

1. Map each pattern to its requirement. Remove "fallback" — what goes away?
2. Why is retry a Decorator? Show me two retry policies composed on different channels.
3. When would you *not* use Chain of Responsibility here and just write a loop?
4. Where does rate limiting sit and why? What happens to a throttled notification?
5. Two workers deliver to the same user at once. How does the token bucket stay correct?
6. Add a Slack channel. Show the diff. What did you not touch?
7. How do you prevent double-notifying on a worker retry after a crash?
8. Your priority queue starves LOW notifications under constant URGENT load. How do you fix fairness?

</details>

---

## Definition of Done (Day 47)

- [ ] Adapters unify Email/SMS/Push behind `Channel`; adding a channel needs no core change.
- [ ] Retry is a Decorator wrapping any channel; backoff verified by test.
- [ ] Chain of Responsibility does Push→SMS→Email fallback; all-fail returns None.
- [ ] Per-user token-bucket rate limiter is thread-safe; blocks after capacity.
- [ ] Priority queue orders URGENT first; thread pool delivers concurrently (end-to-end test passes).
- [ ] Observer bridges a domain event to a notification without coupling.
- [ ] You can defend each pattern *and* name what to remove if a requirement disappears.
- [ ] Weak area logged in `DESIGN_JOURNAL.md`.

Next: **Day 48 — Cross-Cutting Pattern Review**, where we step back and attack pattern soup head-on.
