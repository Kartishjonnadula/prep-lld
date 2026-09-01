# Day 51 — Pub/Sub + Event Bus

> Week 8 · System-Level / Infrastructure OOD
> We take **Observer** (Week 3) and scale it into a real messaging component: topics, async delivery, delivery guarantees, and backpressure. This is "Observer at scale, made honest about concurrency."

---

## Learning Objective

By the end of this lesson you can:

- Extract requirements for an in-process messaging component and distinguish an **Event Bus** from a **Pub/Sub broker**.
- Model **topics, publishers, subscribers, subscriptions** as first-class entities rather than a raw callback list.
- Choose **synchronous vs asynchronous delivery** deliberately and explain the failure and coupling implications of each.
- Implement **thread-safe subscribe/unsubscribe** while a publish is in flight (the copy-on-iterate problem).
- Reason about **delivery guarantees** (at-most-once vs at-least-once), **ordering**, and **backpressure** with `queue.Queue` and a thread pool.
- Defend the boundary between this in-process design and a distributed broker (Kafka/SNS/SQS).

---

## Mental Model

The naive Observer is `subject.observers.append(cb)` and `for cb in observers: cb(event)`. That works until three real forces hit it:

1. **A slow or failing subscriber blocks everyone.** Synchronous fan-out means the slowest subscriber sets the publish latency, and a raised exception can abort delivery to the rest.
2. **Subscriptions change during delivery.** A subscriber unsubscribes (or a callback subscribes a new one) *while you are iterating the list* → `RuntimeError: dict changed size during iteration`, or worse, silent skips.
3. **Producers outrun consumers.** If publish is fire-and-forget into an unbounded queue, memory grows without limit — the classic backpressure failure.

The mental model: **a pub/sub is a router plus a set of per-subscriber mailboxes.** Publishing *routes* an event to interested mailboxes; delivery *drains* each mailbox on its own worker. Decoupling routing from delivery is what buys you async, isolation, and backpressure control.

**Event Bus vs Pub/Sub:** an *event bus* is typically an in-process, often synchronous, decoupling mechanism between components of one application (domain events). *Pub/Sub* emphasizes topic-based routing with independent, often asynchronous, subscribers and delivery guarantees. Same core shape; different emphasis on durability and async.

---

## Why This Matters

- Every event-driven system has this at its core. Interviewers use it to test whether you can take a textbook pattern (Observer) and make it *production-grade* — the exact senior/staff distinction.
- It is the cleanest place to demonstrate **async delivery, thread pools, and bounded queues** together, and to talk about **delivery guarantees** without hand-waving.
- The subscribe-during-publish race is a subtle, real concurrency bug that separates candidates who *say* "thread-safe" from those who can name the exact interleaving and fix it correctly (copy-on-write / snapshot iteration).
- The distributed-broker boundary lets you show you know *when not to build it yourself*.

---

## Concept

### Step 1 — Requirements

**Functional:**
- `subscribe(topic, handler) -> Subscription` and `subscription.cancel()`.
- `publish(topic, event)` — routes to all current subscribers of the topic.
- **Topic-based routing** (exact match; optionally wildcard/prefix).
- **Sync and async** delivery modes.
- Per-subscriber **error isolation** — one bad handler must not stop delivery to others.

**Non-functional:**
- **Thread-safe** subscribe/unsubscribe/publish from many threads.
- **At-least-once** delivery option (retry on handler failure).
- **Backpressure** — bounded per-subscriber queues; a policy when full (block / drop / reject-publish).
- **Ordering** — per-topic (or per-subscriber) FIFO for a single publisher.
- **Graceful shutdown** — drain in-flight events, stop workers cleanly.

**Boundary:** cross-process/cross-machine durability, persistence, exactly-once — out of scope; that is a broker (Kafka/SNS). We build the in-process component with a clean seam.

### Step 2 — Entities

- **`Event`** — immutable payload + metadata (topic, id, timestamp). `@dataclass(frozen=True)`.
- **`Subscriber` / handler** — a `Callable[[Event], None]` or a `Subscriber` protocol with `on_event`.
- **`Subscription`** — a handle returned to the caller; `cancel()` removes the handler. Owning the handle (not the callback) makes unsubscribe O(1) and unambiguous.
- **`Topic`** — holds its subscriber set; the routing unit.
- **`EventBus`** — the facade: `subscribe`, `publish`, lifecycle. Owns the delivery strategy.
- **Delivery strategy** — `SyncDelivery` vs `AsyncDelivery` (thread pool + per-subscriber bounded queues).

### Step 3 — Sync vs Async delivery

**Sync:** `publish` calls each handler inline. Simple, ordered, no extra threads. But publish latency = sum of handler latencies, and a slow handler blocks the publisher. Error isolation via try/except per handler. Good for lightweight in-process domain events.

**Async:** `publish` enqueues the event to each subscriber's bounded mailbox; worker threads drain and invoke. Publisher returns immediately (bounded by enqueue). Isolation is natural (each subscriber has its own worker/queue). Enables retry (at-least-once) and backpressure. This is the "at scale" answer.

### Step 4 — The subscribe-during-publish race

`publish` iterates a topic's subscriber set; `subscribe`/`cancel` mutate it. Concurrent → iteration error or missed/duplicated delivery. Two correct fixes:

- **Snapshot under lock:** hold the topic lock only long enough to copy the subscriber list, release, then iterate the copy. Delivery happens outside the lock (never invoke handlers under a lock — that risks deadlock and long lock holds).
- **Copy-on-write set:** subscribe/cancel replace the set with a new one atomically; publish reads the current reference. Readers never block.

Both keep the critical section tiny and never run user code under a lock.

### Step 5 — Delivery guarantees

- **At-most-once:** enqueue-and-forget; on handler failure, drop. Simplest.
- **At-least-once:** on handler failure, retry (bounded, with backoff); may deliver twice → handlers must be **idempotent**. Requires an ack or exception signal from the worker.
- **Exactly-once:** effectively impossible in general; approximated by at-least-once + idempotency keys. State this honestly.

### Step 6 — Backpressure

Bounded `queue.Queue(maxsize=N)` per subscriber. When full, choose a policy:
- **Block** the publisher (`put()` blocks) — propagates pressure upstream; can deadlock if publisher is also a consumer.
- **Drop** newest/oldest (`put_nowait` + catch `Full`) — lossy but keeps producers fast.
- **Reject publish** — return a failure to the caller.

The choice is a product decision; the *design* must expose it, not bury it.

---

## Guided Reasoning

Answer before opening the solution.

1. Define Event Bus vs Pub/Sub in one sentence each. Give one system where you'd call it a "bus" and one where you'd call it "pub/sub," and why.
2. Why return a `Subscription` handle instead of unsubscribing by passing the same callback back? What problem does the handle solve for lambdas and bound methods?
3. Construct the precise interleaving where a concurrent `subscribe` during `publish` raises or silently skips a subscriber. Then give the snapshot fix and prove it closes the race.
4. Why must you *never* invoke a subscriber's handler while holding the topic lock? Give the deadlock scenario.
5. Sync delivery: a subscriber sleeps 5s. What is the publisher's latency, and who else is affected? Async: same subscriber sleeps 5s — what is the publisher's latency now, and what grows instead?
6. At-least-once requires idempotent handlers. Why? Give a concrete double-delivery scenario in the async design (worker crashes after invoke, before ack).
7. Bounded queue is full. Compare block / drop / reject-publish for (a) a metrics pipeline and (b) a payment-events pipeline. Which for each and why?
8. Ordering: with a thread pool of N workers draining one shared queue, is per-topic FIFO preserved? What partitioning restores it?
9. Graceful shutdown: a publisher is mid-publish and workers have queued events. Describe a shutdown that loses nothing.
10. Sketch the seam to Kafka/SNS. Which class implements the seam? What guarantee changes?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Event {
        +topic: str
        +payload: Any
        +event_id: str
        +ts: float
    }
    class Subscriber {
        <<protocol>>
        +on_event(event) None
    }
    class Subscription {
        +topic: str
        +id: str
        -bus: EventBus
        +cancel() None
    }
    class DeliveryStrategy {
        <<protocol>>
        +deliver(subscribers, event) None
        +shutdown() None
    }
    class SyncDelivery
    class AsyncDelivery {
        -mailboxes: dict~str, Queue~
        -pool: list~Thread~
        -policy: BackpressurePolicy
        -max_retries: int
    }
    class EventBus {
        -topics: dict~str, dict~str, Subscriber~~
        -lock: RLock
        -delivery: DeliveryStrategy
        +subscribe(topic, handler) Subscription
        +publish(topic, payload) None
        +shutdown() None
    }

    Subscriber <|.. FunctionSubscriber
    DeliveryStrategy <|.. SyncDelivery
    DeliveryStrategy <|.. AsyncDelivery
    EventBus o-- DeliveryStrategy
    EventBus ..> Subscription : returns
    Subscription --> EventBus : cancel()
    AsyncDelivery ..> Event : enqueues
```

### Interaction Modeling (Mermaid sequence)

**Async publish with per-subscriber mailboxes + snapshot iteration:**

```mermaid
sequenceDiagram
    participant P as Publisher
    participant B as EventBus
    participant L as topic lock
    participant D as AsyncDelivery
    participant Q1 as mailbox(sub A)
    participant W1 as worker A
    participant HA as handler A

    P->>B: publish("orders", e)
    B->>L: acquire (brief)
    B->>B: snapshot = list(subscribers["orders"])
    B->>L: release
    B->>D: deliver(snapshot, e)
    D->>Q1: put(e)  %% bounded; backpressure policy applies
    Note over P: publish returns (does NOT wait for handler)
    W1->>Q1: get(e)
    W1->>HA: on_event(e)  %% outside any lock; errors isolated
    HA-->>W1: ok / raises -> retry (at-least-once)
```

**The subscribe-during-publish race (unlocked, wrong):**

```mermaid
sequenceDiagram
    participant P as publish iterating set
    participant S as subscribe mutating set
    P->>P: for sub in subscribers["t"]:  (iterator open)
    S->>S: subscribers["t"][id] = new_sub  (mutates during iteration)
    P->>P: RuntimeError: set changed size during iteration
    Note over P,S: fix = snapshot copy under lock, iterate the copy
```

### Design Decisions

1. **`Subscription` handle for unsubscribe.** Cancel is O(1) and unambiguous even for lambdas/bound methods (which have no stable identity for removal). The handle owns an id.
2. **Delivery is a Strategy.** `SyncDelivery` vs `AsyncDelivery` are swappable; `EventBus` is unchanged. Sync for lightweight domain events, async for isolation/backpressure.
3. **Snapshot-under-lock iteration.** `publish` copies the subscriber list under a short lock, then delivers outside the lock. Handlers *never* run under the lock → no deadlock, no long lock holds, no iterate-during-mutate race.
4. **Per-subscriber bounded mailbox + dedicated worker** in async mode. Gives natural error isolation (one slow subscriber can't block others) and a place to apply backpressure and retries.
5. **At-least-once via bounded retry** on handler exception; documented that handlers must be idempotent.
6. **Backpressure policy is injected**, not hardcoded — block / drop / reject are product choices.

### Python Implementation

```python
from __future__ import annotations
import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Protocol


@dataclass(frozen=True)
class Event:
    topic: str
    payload: Any
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    ts: float = field(default_factory=time.time)


class Subscriber(Protocol):
    def on_event(self, event: Event) -> None: ...


Handler = Callable[[Event], None]


class BackpressurePolicy(Enum):
    BLOCK = auto()          # publisher blocks until space
    DROP_NEWEST = auto()    # drop the event being published
    REJECT = auto()         # raise to caller


# ---------- Delivery strategies ----------
class DeliveryStrategy(Protocol):
    def deliver(self, handlers: List[Handler], event: Event) -> None: ...
    def shutdown(self) -> None: ...


class SyncDelivery:
    """Inline fan-out with per-handler error isolation. Ordered, no threads."""

    def deliver(self, handlers: List[Handler], event: Event) -> None:
        for h in handlers:
            try:
                h(event)
            except Exception:            # isolate: one bad handler != stop all
                pass                     # real code: log with event_id

    def shutdown(self) -> None:
        pass


class AsyncDelivery:
    """One bounded mailbox + worker per handler. Isolation + backpressure + retry."""

    def __init__(self, policy: BackpressurePolicy = BackpressurePolicy.BLOCK,
                 max_queue: int = 1000, max_retries: int = 3) -> None:
        self._policy = policy
        self._max_queue = max_queue
        self._max_retries = max_retries
        self._mailboxes: Dict[int, "queue.Queue[Event]"] = {}
        self._workers: Dict[int, threading.Thread] = {}
        self._lock = threading.Lock()
        self._stopping = threading.Event()
        self._SENTINEL = object()

    def _ensure_worker(self, handler: Handler) -> "queue.Queue[Event]":
        hid = id(handler)
        with self._lock:
            mb = self._mailboxes.get(hid)
            if mb is None:
                mb = queue.Queue(maxsize=self._max_queue)
                self._mailboxes[hid] = mb
                t = threading.Thread(target=self._run, args=(handler, mb), daemon=True)
                self._workers[hid] = t
                t.start()
            return mb

    def _run(self, handler: Handler, mb: "queue.Queue[Event]") -> None:
        while True:
            item = mb.get()
            if item is self._SENTINEL:
                mb.task_done()
                return
            self._invoke_with_retry(handler, item)  # at-least-once
            mb.task_done()

    def _invoke_with_retry(self, handler: Handler, event: Event) -> None:
        for attempt in range(self._max_retries + 1):
            try:
                handler(event)
                return
            except Exception:
                if attempt == self._max_retries:
                    return              # give up -> dead-letter in real system
                time.sleep(0.01 * (2 ** attempt))   # backoff

    def deliver(self, handlers: List[Handler], event: Event) -> None:
        for h in handlers:
            mb = self._ensure_worker(h)
            self._enqueue(mb, event)

    def _enqueue(self, mb: "queue.Queue[Event]", event: Event) -> None:
        if self._policy is BackpressurePolicy.BLOCK:
            mb.put(event)
        else:
            try:
                mb.put_nowait(event)
            except queue.Full:
                if self._policy is BackpressurePolicy.REJECT:
                    raise RuntimeError("mailbox full")
                # DROP_NEWEST: silently drop

    def shutdown(self) -> None:
        with self._lock:
            mbs = list(self._mailboxes.values())
            workers = list(self._workers.values())
        for mb in mbs:
            mb.put(self._SENTINEL)       # drain then stop
        for t in workers:
            t.join(timeout=5)


# ---------- Subscription handle ----------
class Subscription:
    def __init__(self, bus: "EventBus", topic: str, sub_id: str) -> None:
        self._bus = bus
        self.topic = topic
        self.id = sub_id
        self._active = True

    def cancel(self) -> None:
        if self._active:
            self._bus._unsubscribe(self.topic, self.id)
            self._active = False


# ---------- The bus ----------
class EventBus:
    def __init__(self, delivery: DeliveryStrategy | None = None) -> None:
        self._delivery = delivery or SyncDelivery()
        self._topics: Dict[str, Dict[str, Handler]] = {}
        self._lock = threading.RLock()

    def subscribe(self, topic: str, handler: Handler) -> Subscription:
        sub_id = str(uuid.uuid4())
        with self._lock:
            self._topics.setdefault(topic, {})[sub_id] = handler
        return Subscription(self, topic, sub_id)

    def _unsubscribe(self, topic: str, sub_id: str) -> None:
        with self._lock:
            subs = self._topics.get(topic)
            if subs:
                subs.pop(sub_id, None)

    def publish(self, topic: str, payload: Any) -> None:
        event = Event(topic=topic, payload=payload)
        with self._lock:                         # brief: snapshot only
            handlers = list(self._topics.get(topic, {}).values())
        self._delivery.deliver(handlers, event)  # OUTSIDE the lock

    def shutdown(self) -> None:
        self._delivery.shutdown()
```

### Concurrent Tests

```python
import threading
import time


def test_fanout_reaches_all_subscribers_sync():
    bus = EventBus(SyncDelivery())
    got = []
    bus.subscribe("t", lambda e: got.append(("a", e.payload)))
    bus.subscribe("t", lambda e: got.append(("b", e.payload)))
    bus.publish("t", 42)
    assert sorted(got) == [("a", 42), ("b", 42)]


def test_bad_handler_does_not_block_others():
    bus = EventBus(SyncDelivery())
    got = []
    bus.subscribe("t", lambda e: (_ for _ in ()).throw(ValueError("boom")))
    bus.subscribe("t", lambda e: got.append(e.payload))
    bus.publish("t", 1)
    assert got == [1]        # second handler still received it


def test_subscribe_during_publish_is_safe():
    """Hammer subscribe/cancel while publishing; must never raise."""
    bus = EventBus(SyncDelivery())
    stop = threading.Event()
    errors = []

    def churn():
        while not stop.is_set():
            s = bus.subscribe("t", lambda e: None)
            s.cancel()

    def pub():
        try:
            for _ in range(5000):
                bus.publish("t", 1)
        except Exception as ex:
            errors.append(ex)

    churners = [threading.Thread(target=churn) for _ in range(4)]
    for t in churners: t.start()
    p = threading.Thread(target=pub); p.start(); p.join()
    stop.set()
    for t in churners: t.join()
    assert errors == []      # snapshot iteration -> no "changed size" error


def test_async_delivery_isolates_slow_subscriber():
    bus = EventBus(AsyncDelivery(max_queue=100))
    fast = []
    bus.subscribe("t", lambda e: time.sleep(0.5))       # slow
    bus.subscribe("t", lambda e: fast.append(e.payload))
    start = time.time()
    bus.publish("t", 1)                                  # returns fast
    assert time.time() - start < 0.1                     # publish not blocked
    time.sleep(0.1)
    assert fast == [1]                                   # fast one delivered
    bus.shutdown()


def test_async_at_least_once_retries_on_failure():
    bus = EventBus(AsyncDelivery(max_retries=3))
    attempts = []
    def flaky(e):
        attempts.append(1)
        if len(attempts) < 3:
            raise RuntimeError("transient")
    bus.subscribe("t", flaky)
    bus.publish("t", 1)
    time.sleep(0.2)
    assert len(attempts) == 3       # failed twice, succeeded on 3rd
    bus.shutdown()


def test_shutdown_drains_queued_events():
    bus = EventBus(AsyncDelivery(max_queue=1000))
    got = []
    bus.subscribe("t", lambda e: got.append(e.payload))
    for i in range(100):
        bus.publish("t", i)
    bus.shutdown()                  # must drain before returning
    assert len(got) == 100
```

### Code Walkthrough

- **`publish` copies the handler list under the lock, then delivers outside it.** This one decision closes the subscribe-during-publish race *and* guarantees no user handler ever runs while the lock is held (no deadlock, no long holds). `test_subscribe_during_publish_is_safe` hammers this with 4 churn threads and asserts zero exceptions.
- **`SyncDelivery` wraps each handler in try/except** so one throwing handler cannot abort delivery to the rest — proven by `test_bad_handler_does_not_block_others`.
- **`AsyncDelivery` gives each handler its own bounded mailbox and worker thread.** A 0.5s-sleeping subscriber does not delay the publisher or other subscribers (`test_async_delivery_isolates_slow_subscriber`) — publish latency is just the enqueue.
- **`_invoke_with_retry`** implements at-least-once with exponential backoff; `test_async_at_least_once_retries_on_failure` proves a handler failing twice is retried and eventually succeeds. Because retries can double-deliver, handlers must be idempotent.
- **`shutdown` enqueues a sentinel per worker and joins**, so queued events drain before return — `test_shutdown_drains_queued_events` asserts all 100 events land.
- **Backpressure policy is injected**: `BLOCK` propagates pressure to the publisher, `DROP_NEWEST`/`REJECT` protect producer throughput at the cost of loss/failure.

### Senior Discussion

- **Event Bus vs Pub/Sub.** A *bus* is an in-process decoupler (domain events between modules), usually synchronous, no durability. *Pub/Sub* emphasizes topic routing, independent async subscribers, and delivery guarantees; often backed by a durable broker. Same shape, different guarantees — I would call an in-app `EventBus` a bus and a Kafka topic pub/sub.
- **Why the handle, not the callback?** Lambdas and bound methods have no stable identity for list removal (`m.method != m.method` for bound methods created twice). A `Subscription` id makes cancel O(1) and unambiguous.
- **Never run handlers under a lock.** If a handler calls back into `subscribe`/`publish` while you hold the topic lock, you either deadlock (non-reentrant) or hold the lock across arbitrary user latency. Snapshot-then-release is the fix.
- **Ordering.** With N workers on one shared queue, order is lost. To keep per-topic FIFO, partition by topic (or key) to a fixed worker — the same idea as Kafka partitions. Per-subscriber mailboxes preserve per-subscriber order for a single publisher.
- **Guarantees.** At-least-once + idempotency is the realistic target; exactly-once is a marketing term approximated by dedup keys. I would surface an ack/nack from the worker if durability matters.
- **Distributed seam.** Implement `DeliveryStrategy` (or a `Broker` port) with SNS/SQS/Kafka. `EventBus` API is unchanged; what changes is durability, cross-process fan-out, and the guarantee (now the broker's at-least-once). Build in-process only when you don't need cross-machine durability — otherwise use a broker.

### Refactoring Exercise

1. **Wildcard topics.** Support `orders.*` prefix subscriptions. Where does routing change, and what is the lookup cost trade-off (trie vs scan)?
2. **Dead-letter queue.** When retries exhaust, route the event to a DLQ subscriber instead of dropping. Keep `AsyncDelivery` the only class that changes.
3. **Per-topic ordered delivery.** Partition async delivery so all events of one topic hit one worker in FIFO order, while different topics parallelize.
4. **Broker port.** Introduce a `Broker` protocol and a `KafkaBroker` stub so `EventBus` can run in-process or over Kafka with no API change. Identify exactly which methods move behind the port.

### Interview Questions

1. Event Bus vs Pub/Sub — define each and give a system for each.
2. Why return a `Subscription` handle instead of unsubscribing by callback identity?
3. Give the exact subscribe-during-publish interleaving that breaks; give the fix and prove it.
4. Why must handlers never run under the topic lock? Show the deadlock.
5. Sync vs async: for a 5s-slow subscriber, what is publish latency in each, and what grows?
6. Why does at-least-once force idempotent handlers? Give a double-delivery scenario.
7. Queue full: block vs drop vs reject for a metrics pipeline vs a payments pipeline.
8. With N workers on one queue, is per-topic order preserved? How do you restore it?
9. Describe a graceful shutdown that loses no queued events.
10. Sketch the seam to Kafka/SNS. Which class changes, and what guarantee changes with it?

</details>
