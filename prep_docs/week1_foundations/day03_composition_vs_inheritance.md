# DAY 3 — Composition vs Inheritance

> Week 1 · Phase 1 (Foundations) · Prereq: Day 2 · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should reach for **composition by default**, know the *specific*
conditions under which inheritance is the right tool (true behavioral substitutability),
and be able to explain the fragile base class problem and the diamond problem when an
interviewer probes.

---

## 2. Mental Model

Two relationships:

- **IS-A (inheritance):** "A `SavingsAccount` *is an* `Account`." The subtype can stand in
  for the supertype **everywhere**, with no surprises (Liskov — Day 4 in SOLID terms).
- **HAS-A (composition):** "A `Car` *has an* `Engine`." The car delegates to the engine but
  isn't one.

**The trap:** inheritance looks like code reuse, so beginners use it *for reuse* rather
than for *substitutability*. Reuse is a side effect; **substitutability is the contract.**
If you inherit only to grab some methods, you've coupled two classes for the wrong reason.

> Litmus test: *"Can I hand a subclass instance to any code expecting the base and have it
> behave correctly, forever, as the base evolves?"* If not sure — compose.

---

## 3. Why This Matters in Senior Interviews

The notification-system question is a classic trap. Candidates draw
`Notification → EmailNotification / SMSNotification / PushNotification` and feel good.
Then the interviewer says: *"Now a notification can go to email AND SMS. And we're adding
Slack. And the retry policy differs per channel."* The inheritance tree collapses — you
can't be two subclasses at once, and every new channel or cross-cutting rule forces base
class edits.

- **Junior signal:** deep inheritance hierarchies; "abstract base" with half-abstract,
  half-concrete methods that subclasses must remember to override.
- **Senior signal:** small composable parts (a `Channel` strategy, a `RetryPolicy`), each
  varying independently.

---

## 4. Concept

### 4.1 Favor composition over inheritance

Composition gives you **runtime flexibility** (swap parts), **independent variation**
(channel and retry vary separately), and **testability** (inject a fake). Inheritance is
**static** — fixed at class-definition time.

### 4.2 The fragile base class problem

When many subclasses depend on a base, a well-meaning change to the base (e.g., calling a
new helper inside a template method) can silently break subclasses that overrode part of
it. The base and subclasses are tightly coupled across a boundary you can't see locally.

### 4.3 The diamond problem

With multiple inheritance, if `D` inherits from `B` and `C`, which both inherit from `A`,
which `A.method` does `D` get? Python resolves this with the **MRO** (C3 linearization),
but the ambiguity of *state* (whose `__init__` ran, whose fields) remains a design smell.
`super()` cooperation is fragile in real hierarchies. This is a reason to prefer
composition or *interface* inheritance (Protocols/ABCs with no state) over concrete
multiple inheritance.

### 4.4 When inheritance IS right

Use inheritance when **all** hold:

1. Genuine IS-A with **behavioral** substitutability (Liskov), not just shared fields.
2. The subclass **strengthens or specializes** without violating the base's contract.
3. The hierarchy is **shallow and stable**.
4. You're inheriting an **interface** (ABC/Protocol) more than concrete state.

`abstractmethod`-only base classes (pure interfaces) are almost always safe. Deep concrete
inheritance for reuse is almost always regretted.

---

## 5. Guided Reasoning — YOUR TURN

Requirement:

> **"Build a notification system. Today we support Email, SMS, and Push. A single
> notification may need to be delivered over more than one channel. Each channel has its
> own delivery mechanism and its own retry policy. More channels are coming."**

Answer in `exercises/day03_notification.md` or in chat:

1. Draw the inheritance design (`EmailNotification`, etc.). List **three** concrete
   requirements above that break it.
2. Redesign with composition. What is the *thing* that varies, and what object should
   `Notification` **have** rather than **be**?
3. Where does **retry policy** live? Is it part of the channel, or a separate composed
   part? Argue it.
4. Give one place in this system where inheritance *is* still appropriate.

I'll critique before revealing the model.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

The thing that **varies** is *how a message is physically delivered* — that's a
`Channel`. `Notification` **has** one or more channels; it is not any particular channel.
`RetryPolicy` is a *separate* axis of variation, composed into the sender, so retry and
channel evolve independently. `Channel` is a **pure interface** (Protocol) — the one place
"inheritance" is appropriate is interface implementation, which carries no shared state.

```mermaid
classDiagram
    class Channel {
        <<interface>>
        +send(Message) DeliveryResult
        +name() str
    }
    class EmailChannel {
        +send(Message) DeliveryResult
        +name() str
    }
    class SmsChannel {
        +send(Message) DeliveryResult
        +name() str
    }
    class PushChannel {
        +send(Message) DeliveryResult
        +name() str
    }
    class RetryPolicy {
        +max_attempts int
        +should_retry(attempt, result) bool
    }
    class Message {
        +str recipient
        +str subject
        +str body
    }
    class NotificationService {
        -RetryPolicy retry
        +notify(Message, list~Channel~) list~DeliveryResult~
    }

    Channel <|.. EmailChannel : implements
    Channel <|.. SmsChannel : implements
    Channel <|.. PushChannel : implements
    NotificationService o-- RetryPolicy : composes
    NotificationService ..> Channel : uses
    NotificationService ..> Message : sends
```

Multi-channel delivery is now trivial: pass a *list* of channels. A new channel is a new
class implementing `Channel` — **no existing code changes** (Open/Closed, Day 6).

---

## 7. Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Service as NotificationService
    participant Retry as RetryPolicy
    participant Email as EmailChannel
    participant SMS as SmsChannel

    Client->>Service: notify(msg, [Email, SMS])
    loop each channel
        Service->>Email: send(msg)
        Email-->>Service: FAILURE
        Service->>Retry: should_retry(1, FAILURE)
        Retry-->>Service: true
        Service->>Email: send(msg)
        Email-->>Service: SUCCESS
    end
    Service-->>Client: [SUCCESS(email), SUCCESS(sms)]
```

Retry is orthogonal: the same `RetryPolicy` wraps *any* channel. If retry were baked into
each channel subclass, you'd duplicate the loop everywhere and couple two independent
concerns.

---

## 8. Design Decisions

1. **`Channel` is a Protocol, not a base class with logic.** Channels share *nothing* but
   a contract. There is no meaningful concrete behavior to inherit, so a pure interface
   avoids the fragile-base-class trap.

2. **`Notification`/`Message` HAS channels; it is not a channel.** This lets one message
   fan out to many channels — impossible with `EmailNotification extends Notification`.

3. **`RetryPolicy` is a separate composed object.** Channel = *how to deliver once*; retry
   = *how to react to failure*. Different axes → different objects → independent variation
   and independent testing.

4. **`NotificationService` uses dependency injection.** The retry policy (and channels) are
   passed in, so tests inject fakes and prod injects real ones.

5. **No multiple inheritance anywhere** → no diamond problem. Composition sidesteps it.

---

## 9. Python Implementation

```python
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
```

Demo:

```python
svc = NotificationService(RetryPolicy(max_attempts=2))
msg = Message("a@b.com", "Hi", "Your order is ready")
results = svc.notify(msg, [EmailChannel("smtp.local"), SmsChannel("http://sms")])
for r in results:
    print(r.channel, r.status.name, r.attempts)
```

---

## 10. Code Walkthrough

- **`Channel` is a `Protocol`.** `EmailChannel`/`SmsChannel`/`PushChannel` don't inherit
  from it — they *structurally* satisfy it (duck typing with a checkable contract). Adding
  Slack means writing `SlackChannel` with `send`/`name`. Nothing else changes.
- **`RetryPolicy` is frozen and injected.** Testing retry logic doesn't require a real
  channel; testing a channel doesn't require retry.
- **`NotificationService.notify` composes** the two concerns: it iterates channels
  (multi-channel) and applies the injected policy (retry). The loop lives once.
- **No inheritance tree of notifications exists**, so "email AND SMS" is just a list.

---

## 11. Senior-Level Discussion

1. Where would you add per-recipient channel *preferences* (user X wants push only)?
   Which object owns that decision?
2. `RetryPolicy` is currently count-based. How would you evolve it to exponential backoff
   without touching `NotificationService`? (Preview: Strategy, Day 15+.)
3. Suppose emails need templating and SMS needs 160-char truncation. Is that channel
   behavior, or a separate `Formatter` composed in?
4. When *would* you introduce an abstract base class with shared concrete code for
   channels? What shared behavior would justify it, and what's the risk?

---

## 12. Refactoring Exercise

Given this fragile inheritance code:

```python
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
```

- Identify the fragile-base-class risk in `UrgentEmailNotification`.
- Explain why "urgent" and "retry 3x" are the wrong things to model with subclasses.
- Rewrite using `Channel` + `RetryPolicy` + a priority/formatter part.

Put your answer in `exercises/day03_notification.md`.

---

## 13. Interview Questions

1. "Design a multi-channel notification system." (Expect the multi-channel + new-channel
   curveballs.)
2. "When is inheritance the right call over composition? Give concrete criteria."
3. "Explain the fragile base class problem with an example."
4. "What is the diamond problem, and how does Python's MRO handle it? Is MRO a solution or
   a warning sign?"
5. "You have `EmailNotification` and `SMSNotification`. A message must go to both. What do
   you change?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
