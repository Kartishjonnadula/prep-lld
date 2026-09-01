"""Auto-extracted runnable code from day52_task_scheduler.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
import heapq
import itertools
import queue
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Protocol


# ---------- Command (unit of work) ----------
class Command(Protocol):
    def execute(self) -> None: ...


@dataclass
class FunctionCommand:
    fn: Callable[[], None]
    def execute(self) -> None:
        self.fn()


# ---------- Schedule (Strategy: computes next fire time) ----------
class Schedule(Protocol):
    def next_run_after(self, prev: float) -> Optional[float]: ...


@dataclass
class OnceSchedule:
    at: float
    _fired: bool = False
    def next_run_after(self, prev: float) -> Optional[float]:
        if self._fired:
            return None
        self._fired = True
        return self.at


@dataclass
class FixedIntervalSchedule:
    interval: float
    start: float
    _first: bool = True
    def next_run_after(self, prev: float) -> Optional[float]:
        if self._first:
            self._first = False
            return self.start
        return prev + self.interval


@dataclass
class CronSchedule:
    """Minimal cron: fire at a given minute of each hour (illustrative)."""
    minute: int
    def next_run_after(self, prev: float) -> Optional[float]:
        lt = time.localtime(prev)
        base = prev - lt.tm_sec - lt.tm_min * 60      # top of this hour
        candidate = base + self.minute * 60
        if candidate <= prev:
            candidate += 3600
        return candidate


# ---------- ScheduledTask (heap element) ----------
_seq = itertools.count()

@dataclass(order=False)
class ScheduledTask:
    command: Command
    schedule: Schedule
    next_run_at: float
    priority: int = 0
    max_retries: int = 3
    attempts: int = 0
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    seq: int = field(default_factory=lambda: next(_seq))

    def __lt__(self, other: "ScheduledTask") -> bool:
        return (self.next_run_at, -self.priority, self.seq) < \
               (other.next_run_at, -other.priority, other.seq)


# ---------- WorkerPool ----------
class WorkerPool:
    def __init__(self, scheduler: "Scheduler", size: int = 4) -> None:
        self._scheduler = scheduler
        self._ready: "queue.Queue" = queue.Queue()
        self._size = size
        self._workers: List[threading.Thread] = []
        self._POISON = object()

    def submit(self, task: ScheduledTask) -> None:
        self._ready.put(task)

    def start(self) -> None:
        for _ in range(self._size):
            t = threading.Thread(target=self._run, daemon=True)
            t.start()
            self._workers.append(t)

    def _run(self) -> None:
        while True:
            item = self._ready.get()
            if item is self._POISON:
                self._ready.task_done()
                return
            task: ScheduledTask = item
            try:
                task.command.execute()
                self._scheduler.on_success(task)
            except Exception:
                self._scheduler.on_failure(task)
            finally:
                self._ready.task_done()

    def shutdown(self) -> None:
        for _ in self._workers:
            self._ready.put(self._POISON)
        for t in self._workers:
            t.join(timeout=5)


# ---------- Scheduler (dispatcher + heap + condition) ----------
class Scheduler:
    def __init__(self, pool_size: int = 4, clock: Callable[[], float] = time.time) -> None:
        self._heap: List[ScheduledTask] = []
        self._cancelled: set[str] = set()
        self._cond = threading.Condition()
        self._running = False
        self._clock = clock
        self._pool = WorkerPool(self, pool_size)
        self._dispatcher: Optional[threading.Thread] = None

    # ---- public API ----
    def schedule(self, command: Command, schedule: Schedule,
                 priority: int = 0, max_retries: int = 3) -> str:
        first = schedule.next_run_after(self._clock())
        task = ScheduledTask(command, schedule, first or self._clock(),
                             priority=priority, max_retries=max_retries)
        self._add(task)
        return task.task_id

    def cancel(self, task_id: str) -> None:
        with self._cond:
            self._cancelled.add(task_id)
            self._cond.notify_all()

    def start(self) -> None:
        self._running = True
        self._pool.start()
        self._dispatcher = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._dispatcher.start()

    def shutdown(self) -> None:
        with self._cond:
            self._running = False
            self._cond.notify_all()          # wake dispatcher out of wait()
        if self._dispatcher:
            self._dispatcher.join(timeout=5)
        self._pool.shutdown()

    # ---- internals ----
    def _add(self, task: ScheduledTask) -> None:
        with self._cond:
            heapq.heappush(self._heap, task)
            self._cond.notify_all()          # a possibly-earlier task arrived

    def _dispatch_loop(self) -> None:
        while True:
            with self._cond:
                while self._running and not self._heap:
                    self._cond.wait()        # nothing scheduled
                if not self._running:
                    return
                task = self._heap[0]         # peek earliest
                if task.task_id in self._cancelled:
                    heapq.heappop(self._heap)
                    self._cancelled.discard(task.task_id)
                    continue
                delay = task.next_run_at - self._clock()
                if delay > 0:
                    self._cond.wait(timeout=delay)   # sleep until due OR notified
                    continue                          # RE-CHECK: heap may have changed
                heapq.heappop(self._heap)
            self._pool.submit(task)          # hand off OUTSIDE the lock

    def on_success(self, task: ScheduledTask) -> None:
        nxt = task.schedule.next_run_after(task.next_run_at)
        if nxt is not None:
            task.next_run_at = nxt
            task.attempts = 0
            self._add(task)                  # recurring: reschedule

    def on_failure(self, task: ScheduledTask) -> None:
        task.attempts += 1
        if task.attempts <= task.max_retries:
            backoff = 0.05 * (2 ** (task.attempts - 1))
            task.next_run_at = self._clock() + backoff
            self._add(task)                  # retry with backoff
        # else: exhausted -> dead-letter (log/metric in real system)

import threading
import time


def test_runs_one_time_task_after_delay():
    sch = Scheduler(pool_size=2)
    sch.start()
    done = threading.Event()
    now = time.time()
    sch.schedule(FunctionCommand(done.set), OnceSchedule(at=now + 0.2))
    assert done.wait(timeout=1.0)
    sch.shutdown()


def test_early_wake_when_sooner_task_added():
    sch = Scheduler(pool_size=2)
    sch.start()
    order = []
    now = time.time()
    sch.schedule(FunctionCommand(lambda: order.append("late")), OnceSchedule(now + 5))
    time.sleep(0.05)   # dispatcher now sleeping ~5s
    sch.schedule(FunctionCommand(lambda: order.append("soon")), OnceSchedule(now + 0.2))
    time.sleep(0.5)
    assert order == ["soon"]      # woke early, ran the sooner task on time
    sch.shutdown()


def test_priority_breaks_tie_at_same_time():
    sch = Scheduler(pool_size=1)   # single worker -> execution order observable
    order = []
    lock = threading.Lock()
    def mk(name):
        return FunctionCommand(lambda: (order.append(name), time.sleep(0.02)))
    at = time.time() + 0.2
    sch.schedule(mk("low"), OnceSchedule(at), priority=1)
    sch.schedule(mk("high"), OnceSchedule(at), priority=10)
    sch.start()
    time.sleep(0.6)
    assert order[0] == "high"     # higher priority dispatched first
    sch.shutdown()


def test_recurring_fires_multiple_times():
    sch = Scheduler(pool_size=2)
    sch.start()
    count = []
    lock = threading.Lock()
    def tick():
        with lock: count.append(1)
    sch.schedule(FunctionCommand(tick),
                 FixedIntervalSchedule(interval=0.1, start=time.time() + 0.05))
    time.sleep(0.55)
    sch.shutdown()
    assert len(count) >= 4        # fired repeatedly at ~0.1s cadence


def test_retry_on_failure_then_success():
    sch = Scheduler(pool_size=2)
    sch.start()
    attempts = []
    def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise RuntimeError("transient")
    sch.schedule(FunctionCommand(flaky), OnceSchedule(time.time()), max_retries=5)
    time.sleep(0.8)
    sch.shutdown()
    assert len(attempts) == 3     # failed twice, retried with backoff, succeeded


def test_cancel_prevents_execution():
    sch = Scheduler(pool_size=2)
    sch.start()
    ran = threading.Event()
    tid = sch.schedule(FunctionCommand(ran.set), OnceSchedule(time.time() + 0.3))
    sch.cancel(tid)
    assert not ran.wait(timeout=0.6)   # tombstoned -> skipped
    sch.shutdown()
