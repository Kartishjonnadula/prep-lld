# DAY 20 — The Observer Pattern

> Week 3 · Phase 3 (Patterns) · Prereq: DIP, loose coupling · Est. 60–75 min

---

## 1. Learning Objective

By the end of today you should be able to recognize when **one object's change must
trigger reactions in many others whose identity it shouldn't know**, and implement a clean
publish/subscribe decoupling. You'll also learn the pattern's real production hazards:
**memory leaks from dangling observers** and how **weak references** fix them.

---

## 2. Mental Model

Observer is **"tell whoever's interested, without knowing who they are."** A *subject*
maintains a list of *observers* and notifies them when its state changes. The subject
doesn't know or care what the observers do.

**Analogy — a newspaper subscription.** The publisher (subject) doesn't know its
subscribers personally. It prints an edition and the distribution system pushes it to
everyone on the list. Subscribers can join or cancel anytime. The publisher's job doesn't
change when the subscriber list changes.

> Observer answers: **"When this changes, N other things must react — how do I avoid the
> subject hard-coding calls to each of them?"**

---

## 3. Why This Matters in Senior Interviews

Any "when X happens, notify/update Y and Z" requirement is an Observer prompt: stock price
tickers, order status → email + SMS + analytics, cache invalidation, UI data-binding,
event systems. The junior hard-codes `self.email.send(); self.sms.send(); self.log()`
inside the subject. The senior:

- inverts the dependency (subject depends on an `Observer` interface, not concrete
  consumers),
- discusses **push vs. pull**, ordering, error isolation, and
- flags the classic **lapsed-listener memory leak** — a detail that separates people who've
  *shipped* Observer from people who've only read about it.

---

## 4. Concept

### The scenario: stock price notifications

A `Stock` object's price changes. Several parties must react: a `PriceDisplay` UI, a
`ThresholdAlert` that emails when price crosses a limit, an `AuditLog` recording every tick.

### The naive design

```python
class Stock:
    def __init__(self, symbol, price):
        self.symbol = symbol
        self._price = price
        self.display = PriceDisplay()
        self.alert = ThresholdAlert(limit=100)
        self.audit = AuditLog()

    def set_price(self, price):
        self._price = price
        self.display.update(self.symbol, price)   # hard-coded
        self.alert.check(self.symbol, price)       # hard-coded
        self.audit.record(self.symbol, price)      # hard-coded
```

### Where it hurts

- **`Stock` knows every consumer.** Adding an `AnalyticsFeed` means editing `Stock`.
- **`Stock` depends on concrete classes** (`PriceDisplay`, `ThresholdAlert`) — a DIP
  violation and an import tangle.
- **You can't subscribe/unsubscribe at runtime.** The wiring is baked into the constructor.
- **Testing `Stock`** drags in three real collaborators.
- **One consumer's exception** breaks the whole `set_price` call.

The core problem: **the subject is coupled to the concrete identity and count of its
consumers.**

### The abstraction

Define an `Observer` interface with a single `update(...)` method. `Stock` becomes a
`Subject` that holds a list of `Observer`s and offers `subscribe`/`unsubscribe`. On price
change, it loops and calls `update` on each — knowing nothing about them but the interface.

That is the **Observer pattern**.

---

## 5. Guided Reasoning — YOUR TURN

1. **The interface.** What's the single method on `Observer`? What should its arguments be?

2. **Push vs. pull.** Should `update` *push* the new data (`update(symbol, price)`), or
   *pull* by passing the subject so the observer reads what it wants
   (`update(subject)`)? What are the trade-offs (coupling, over-fetching, flexibility)?

3. **Error isolation.** If one observer's `update` raises, should the others still run?
   How do you prevent one bad observer from breaking the notification loop?

4. **Ordering & re-entrancy.** Does notification order matter? What if an observer
   subscribes or unsubscribes *during* notification (mutating the list you're iterating)?

5. **The memory leak.** The subject holds strong references to observers. If a `PriceDisplay`
   is destroyed everywhere else but never unsubscribes, what happens? How does a *weak
   reference* solve it? What's the downside of weak refs?

6. **When NOT to use Observer.** If there's exactly one consumer, or the flow is a fixed
   pipeline, is Observer worth the indirection? When does it make control flow hard to trace?

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Class Modeling

```mermaid
classDiagram
    class Observer {
        <<interface>>
        +update(symbol, price)
    }
    class Subject {
        -observers list~Observer~
        +subscribe(o)
        +unsubscribe(o)
        +notify(...)
    }
    class Stock {
        -price float
        +set_price(p)
    }
    class PriceDisplay
    class ThresholdAlert
    class AuditLog

    Subject <|-- Stock
    Observer <|.. PriceDisplay
    Observer <|.. ThresholdAlert
    Observer <|.. AuditLog
    Subject o--> Observer : notifies
```

### Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Stock
    participant D as PriceDisplay
    participant A as ThresholdAlert
    participant L as AuditLog

    Client->>Stock: subscribe(display)
    Client->>Stock: subscribe(alert)
    Client->>Stock: subscribe(audit)
    Client->>Stock: set_price(105)
    Stock->>Stock: price = 105
    Stock->>D: update("AAPL", 105)
    Stock->>A: update("AAPL", 105)
    A->>A: 105 > 100 -> send email
    Stock->>L: update("AAPL", 105)
    Note over Stock: one observer raising<br/>does not stop the others
```

### Design Decisions

- **`Observer` as `Protocol`.** Structural typing — anything with `update(symbol, price)`
  qualifies; observers need not inherit.
- **Push model (with a pull escape hatch).** We push `symbol` and `price` because they're
  small and every observer needs them. If observers needed varied slices of a large state,
  we'd push the subject and let them pull.
- **Error isolation in `notify`.** We wrap each `update` in try/except so one failing
  observer can't starve the rest. Errors are logged, not swallowed silently in production.
- **Iterate over a snapshot.** We copy the observer list before iterating so an observer
  can safely subscribe/unsubscribe during notification.
- **Weak references for auto-cleanup.** We show a `WeakSet`-based subject to prevent the
  lapsed-listener leak.

### Python Implementation

```python
from __future__ import annotations
from typing import Protocol
import logging

log = logging.getLogger(__name__)


class Observer(Protocol):
    def update(self, symbol: str, price: float) -> None: ...


class Subject:
    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def subscribe(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, symbol: str, price: float) -> None:
        # snapshot so observers can (un)subscribe during notification
        for observer in list(self._observers):
            try:
                observer.update(symbol, price)
            except Exception:                       # isolate failures
                log.exception("Observer %r failed", observer)


class Stock(Subject):
    def __init__(self, symbol: str, price: float) -> None:
        super().__init__()
        self.symbol = symbol
        self._price = price

    @property
    def price(self) -> float:
        return self._price

    def set_price(self, price: float) -> None:
        if price != self._price:
            self._price = price
            self.notify(self.symbol, price)   # only notify on actual change


# ---- Concrete observers ----

class PriceDisplay:
    def update(self, symbol: str, price: float) -> None:
        print(f"[display] {symbol} is now ${price:.2f}")


class ThresholdAlert:
    def __init__(self, limit: float) -> None:
        self._limit = limit

    def update(self, symbol: str, price: float) -> None:
        if price > self._limit:
            print(f"[alert] {symbol} crossed ${self._limit:.2f} (now ${price:.2f})")


class AuditLog:
    def __init__(self) -> None:
        self.history: list[tuple[str, float]] = []

    def update(self, symbol: str, price: float) -> None:
        self.history.append((symbol, price))


# ---- Usage ----

if __name__ == "__main__":
    aapl = Stock("AAPL", 95.0)
    display = PriceDisplay()
    alert = ThresholdAlert(limit=100.0)
    audit = AuditLog()

    aapl.subscribe(display)
    aapl.subscribe(alert)
    aapl.subscribe(audit)

    aapl.set_price(98.0)    # display + audit
    aapl.set_price(105.0)   # display + alert (crossed) + audit

    aapl.unsubscribe(display)
    aapl.set_price(110.0)   # alert + audit only

    print("History:", audit.history)
```

### Push vs. Pull

```python
# PUSH: subject sends data. Simple, but couples the payload shape.
def update(self, symbol: str, price: float) -> None: ...

# PULL: subject sends itself; observer reads what it needs.
def update(self, subject: "Stock") -> None:
    price = subject.price   # observer pulls only what it cares about
```

- **Push** is simpler and decouples observers from the subject's full API, but the subject
  must decide *what* to push — awkward if observers need different data.
- **Pull** is flexible (observers grab any subject state) but couples observers to the
  subject's interface and risks over-fetching / stale reads. Use push for small, uniform
  payloads; pull when observers need varied slices of a rich subject.

### The memory leak & weak references

The subject holds **strong references** to observers. If a `PriceDisplay` is discarded
everywhere but forgets to `unsubscribe`, the subject keeps it alive forever — a
**lapsed-listener leak**. Over a long-running process with churning observers, memory
grows unbounded, and the dead observer keeps receiving `update` calls (wasted work / bugs).

Fix with **weak references** — the subject doesn't keep observers alive:

```python
import weakref

class WeakSubject:
    def __init__(self) -> None:
        self._observers: "weakref.WeakSet[Observer]" = weakref.WeakSet()

    def subscribe(self, observer: Observer) -> None:
        self._observers.add(observer)

    def unsubscribe(self, observer: Observer) -> None:
        self._observers.discard(observer)

    def notify(self, symbol: str, price: float) -> None:
        for observer in list(self._observers):   # snapshot: GC may prune
            try:
                observer.update(symbol, price)
            except Exception:
                log.exception("Observer %r failed", observer)
```

Now when an observer is garbage-collected, it drops out of the `WeakSet` automatically —
no explicit `unsubscribe` needed.

**Downsides of weak refs:**
- **Bound methods die immediately.** `subject.subscribe(obj.handler)` — the bound method
  has no other reference, so the `WeakSet` prunes it instantly. Use `weakref.WeakMethod`
  or keep the callable alive intentionally.
- **Lambdas / closures** used as observers get collected right away for the same reason.
- Weak refs make lifetime *implicit* — observers vanish based on GC, which can be surprising.

Choose weak refs when observer lifetimes are shorter than the subject's and forgetting to
unsubscribe is likely (UI widgets, request-scoped handlers). Use strong refs + explicit
unsubscribe when you need deterministic, controlled subscription lifetimes.

### Code Walkthrough

- **`Subject.notify` iterates a snapshot** (`list(self._observers)`) so an observer that
  (un)subscribes during its own `update` doesn't corrupt the iteration.
- **Try/except per observer** isolates failures — the audit log still records even if the
  alert's email service is down.
- **`Stock.set_price` only notifies on actual change** — avoids notification storms from
  no-op writes.
- **`WeakSubject`** swaps the list for a `WeakSet`, solving the lapsed-listener leak at the
  cost of implicit lifetimes and the bound-method gotcha.

### Senior Discussion

- **Observer vs. Pub/Sub (message broker).** Classic Observer is *synchronous, in-process,
  direct*: subject calls observer. A message broker (Kafka, Redis pub/sub) is *async,
  cross-process, decoupled by a channel*. Same intent, different scale. Mention this when
  the interviewer says "millions of subscribers" — in-process Observer won't scale; you need
  a broker.
- **Ordering & synchronous coupling.** Because notification is synchronous, a slow observer
  slows the subject. For fan-out to slow consumers, hand off to a queue/thread pool.
- **Re-entrancy hazards.** An observer that mutates the subject inside `update` can trigger
  re-notification — infinite loops. Guard with a "notifying" flag if this is possible.
- **`__eq__` gotcha.** `if observer not in self._observers` uses `==`. If observers define
  `__eq__` by value, two distinct instances may collide. Consider identity-based storage.

### When NOT to use Observer

- **Single, fixed consumer:** just call it directly — Observer adds indirection for nothing.
- **Deterministic pipeline:** if A always feeds B feeds C in order, a straight call chain
  is clearer than implicit fan-out.
- **Debuggability matters most:** Observer makes control flow *implicit* — hard to answer
  "what runs when I call `set_price`?" from the code alone. In small systems the explicitness
  of direct calls can be worth more than the decoupling.
- **Massive scale / cross-process:** use a real message bus, not in-process Observer.

### Refactoring Exercise

```python
class Order:
    def __init__(self):
        self.status = "PLACED"
    def set_status(self, status):
        self.status = status
        EmailService().send(f"Order is now {status}")
        SMSService().send(f"Order is now {status}")
        AnalyticsClient().track("status_change", status)
        InventoryService().adjust(status)
```

Tasks:
1. Identify the coupling and DIP violations.
2. Refactor `Order` into a `Subject`; make the four services `Observer`s.
3. Add error isolation so a failing `SMSService` doesn't block analytics.
4. Decide push vs. pull for the payload and justify.
5. Which observers are request-scoped (leak risk) → would you use weak refs? Argue.

### Interview Questions

1. "Design a stock ticker that notifies multiple displays. Walk me through Observer."
2. "Push vs. pull model — trade-offs? Which do you default to?"
3. "One observer throws in the middle of notification. What happens? What should happen?"
4. "Explain the lapsed-listener memory leak and how weak references fix it. What's the
   catch with bound methods?"
5. "When would you reach for a message broker instead of in-process Observer?"
6. "An observer subscribes during notification. Is your loop safe? Why?"
7. "When is Observer the wrong choice?"

</details>
