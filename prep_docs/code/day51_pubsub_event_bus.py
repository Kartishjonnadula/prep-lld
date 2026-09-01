"""Auto-extracted runnable code from day51_pubsub_event_bus.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
