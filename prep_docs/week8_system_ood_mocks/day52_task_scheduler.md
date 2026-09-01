# Day 52 — Task Scheduler

> Week 8 · System-Level / Infrastructure OOD
> A scheduler is where **Command**, a **priority queue**, a **worker pool**, and **`Condition`-based waiting** all meet. We build one that runs one-time and recurring tasks, delayed, retried, and concurrent.

---

## Learning Objective

By the end of this lesson you can:

- Separate the four responsibilities that beginners fuse: **what to run (Task/Command)**, **when to run (Schedule)**, **the decision of what's next (Scheduler/priority queue)**, and **who runs it (Worker pool)**.
- Model one-time, delayed, and recurring (fixed-interval / cron-like) schedules behind one interface.
- Use a **min-heap keyed by next-run-time** and a `Condition` so the dispatcher sleeps exactly until the next task is due (no busy-wait).
- Implement a **thread pool of workers** pulling from a ready queue, with **retry + backoff** and **graceful shutdown**.
- Justify **Command** for tasks and reason about idempotency, at-least-once execution, and clock/skew concerns.

---

## Mental Model

A scheduler has two clocks and two queues in disguise:

1. **The "not yet due" set** — tasks waiting for their time. The right structure is a **min-heap keyed by `next_run_at`**: peeking the earliest is O(1), popping is O(log n). A dispatcher thread sleeps until `heap[0].next_run_at`, then moves due tasks to...
2. **The "ready to run" queue** — tasks whose time has come. A pool of worker threads blocks on this queue and executes.

The elegance is the **dispatcher's wait**: it must sleep until the *next* task is due, but wake *early* if a sooner task is scheduled meanwhile. That is exactly what `Condition.wait(timeout)` gives you — sleep with a timeout, but be woken by `notify()` when a new, earlier task arrives. Busy-waiting (`while True: check; sleep(0.1)`) is the amateur version — wasteful and imprecise.

**Command** enters because a "task" is *a bundle of behavior + its arguments, invoked later by someone who doesn't know what it does*. `task.run()` is the command's `execute()`. This decouples the scheduler (timing, retries, threading) from the work (business logic), which is the whole point.

---

## Why This Matters

- Schedulers are everywhere: cron, cloud task queues (Celery, SQS delay queues, cloud schedulers), retry systems, cache TTL sweepers. It is a top-tier infrastructure OOD prompt.
- It is the canonical justification for **Command**: the scheduler must invoke arbitrary work without knowing its type — that is Command's exact purpose. It also composes with Strategy (the schedule) cleanly.
- The `Condition`-based dispatcher is a *precise* concurrency artifact — knowing why `wait(timeout)` beats polling, and why the predicate must be re-checked in a loop, is a strong senior signal.
- Retry, at-least-once, and idempotency force you to reason about *failure*, which distinguishes a toy scheduler from one you'd trust in production.

---

## Concept

### Step 1 — Requirements

**Functional:**
- `schedule(command, schedule) -> task_id` — submit work with a timing policy.
- **One-time** ("run at T" / "run after delay D").
- **Recurring** — fixed interval ("every 30s") and cron-like ("at minute 0 of every hour").
- **Priority** among tasks due at the same time.
- `cancel(task_id)`.
- **Retry** failed tasks with bounded attempts + backoff.

**Non-functional:**
- **Concurrent execution** via a worker pool (configurable size).
- **No busy-wait** — dispatcher sleeps precisely until the next due time.
- **Thread-safe** submit/cancel while the dispatcher runs.
- **Graceful shutdown** — stop accepting, finish or drain in-flight.
- **At-least-once** execution semantics (retries can double-run → commands should be idempotent).

**Boundary:** distributed scheduling (multiple nodes, leader election, persistence across restarts) is out of scope; we design single-process with a persistence seam.

### Step 2 — Entities

- **`Command`** (Protocol): `execute() -> None`. The unit of work.
- **`Schedule`** (Protocol): `next_run_after(prev: float) -> Optional[float]` — returns the next fire time, or `None` when finished. Implementations: `OnceSchedule`, `FixedIntervalSchedule`, `CronSchedule`.
- **`ScheduledTask`** — binds a `Command` + `Schedule` + state: `next_run_at`, `attempts`, `max_retries`, `priority`, `task_id`. Comparable by `(next_run_at, -priority, seq)` for the heap.
- **`Scheduler`** — owns the min-heap, the `Condition`, the dispatcher thread, and cancellation. Decides *what's next*.
- **`WorkerPool`** — N worker threads draining a ready `queue.Queue`, executing commands, reporting success/failure back for reschedule/retry.

### Step 3 — The dispatcher loop (heart of the design)

```
loop:
  with cond:
    while heap empty and running: cond.wait()          # nothing to do
    if not running: break
    task = heap[0]                                      # peek earliest
    delay = task.next_run_at - now()
    if delay > 0:
      cond.wait(timeout=delay)                          # sleep until due OR woken by new task
      continue                                          # re-check (task may have changed)
    heappop(heap)
  ready_queue.put(task)                                 # hand to workers (outside lock)
```

- `cond.wait()` with **no timeout** when the heap is empty — sleep until something is scheduled.
- `cond.wait(timeout=delay)` when the next task is in the future — wake either when the delay elapses or when `schedule()` calls `notify()` because it pushed an earlier task.
- The `while` loop and re-check are mandatory: after waking, the earliest task may differ (a sooner one arrived, or the current was cancelled).

### Step 4 — Retry & reschedule

A worker executes `command.execute()`. On success: if the schedule is recurring, compute `next_run_after` and re-insert. On failure: if `attempts < max_retries`, re-insert with a backoff delay; else mark failed (dead-letter). Both paths go back through the scheduler's `_add` under the lock + `notify()`.

### Step 5 — Concurrency map

- **Heap + task table** — shared mutable state → guarded by the `Condition`'s lock. `schedule`, `cancel`, dispatcher pop all touch it.
- **Ready queue** — thread-safe `queue.Queue`; workers block on `get()`.
- **Cancellation** — lazy: mark a task cancelled in a set; the dispatcher/worker skips it when popped (removing from the middle of a heap is O(n); tombstoning is cleaner).
- **Shutdown** — set `running=False`, `notify_all()` to wake the dispatcher, send poison pills to workers, join.

---

## Guided Reasoning

Answer before opening the solution.

1. Why a min-heap keyed by `next_run_at` rather than a sorted list or a plain queue? Give the complexity of "submit," "find next," and "pop next" for each.
2. Why does the dispatcher use `Condition.wait(timeout)` instead of `sleep(0.1)` in a loop? Name two concrete failures of the polling version.
3. A task is due in 60s. While the dispatcher sleeps, a new task due in 2s is scheduled. Walk the exact sequence that makes the dispatcher wake early and run the 2s task on time.
4. Why must the dispatcher re-check `heap[0]` in a `while` loop after waking, rather than trusting the task it peeked before sleeping?
5. Justify **Command** for tasks. What breaks if the scheduler instead had a giant `if task_type == ...`?
6. Cancellation: removing an arbitrary element from a heap is O(n). Design the O(log n)-friendly alternative and state its cost (memory / stale entries).
7. Retries make execution **at-least-once**. Give a scenario where a task runs twice, and state the property a command needs to be safe.
8. Two tasks are due at the exact same timestamp; one is priority 10, one priority 1. What must the heap key be so priority breaks the tie, and why include a monotonic sequence number?
9. Graceful shutdown: the dispatcher is asleep in `wait(timeout=60)` and 3 tasks are queued for workers. Describe a shutdown that (a) wakes the dispatcher immediately and (b) lets workers finish in-flight work.
10. Sketch the persistence/distribution seam. What must be durable to survive a restart, and why is idempotency now mandatory?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Command {
        <<protocol>>
        +execute() None
    }
    class Schedule {
        <<protocol>>
        +next_run_after(prev: float) Optional~float~
    }
    class OnceSchedule
    class FixedIntervalSchedule {
        -interval: float
    }
    class CronSchedule {
        -minute: int
    }
    class ScheduledTask {
        +task_id: str
        +command: Command
        +schedule: Schedule
        +next_run_at: float
        +attempts: int
        +max_retries: int
        +priority: int
        +seq: int
        +__lt__(other) bool
    }
    class Scheduler {
        -heap: list~ScheduledTask~
        -cond: Condition
        -cancelled: set~str~
        -ready: Queue
        -running: bool
        +schedule(cmd, sched, ...) str
        +cancel(task_id) None
        +start() None
        +shutdown() None
        -_dispatch_loop() None
    }
    class WorkerPool {
        -workers: list~Thread~
        -ready: Queue
        +start(n) None
        +shutdown() None
        -_run() None
    }

    Command <|.. EmailCommand
    Schedule <|.. OnceSchedule
    Schedule <|.. FixedIntervalSchedule
    Schedule <|.. CronSchedule
    ScheduledTask o-- Command
    ScheduledTask o-- Schedule
    Scheduler o-- "N" ScheduledTask : heap
    Scheduler o-- WorkerPool
    WorkerPool ..> Command : execute()
```

### Interaction Modeling (Mermaid sequence)

**Early-wake: a sooner task arrives while the dispatcher sleeps:**

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Scheduler(dispatcher)
    participant Co as Condition
    participant W as WorkerPool

    Note over S: peek heap[0] due in 60s -> cond.wait(timeout=60)
    C->>S: schedule(cmd, after=2s)
    S->>Co: lock: heappush(new task)
    S->>Co: notify()   %% wakes the sleeping dispatcher
    Note over S: dispatcher wakes, re-checks heap[0] -> now the 2s task
    S->>Co: cond.wait(timeout=2)
    Note over S: 2s elapses -> heappop -> ready.put(task)
    W->>W: get() -> command.execute()
    W-->>S: success -> (recurring? reschedule)
```

**Retry with backoff on failure:**

```mermaid
sequenceDiagram
    participant W as Worker
    participant Cmd as Command
    participant S as Scheduler
    W->>Cmd: execute()
    Cmd-->>W: raises Exception
    alt attempts < max_retries
        W->>S: reschedule(task, delay=backoff(attempts))
        S->>S: heappush + notify()
    else exhausted
        W->>S: mark failed -> dead-letter
    end
```

### Design Decisions

1. **Command for the unit of work.** The scheduler invokes `execute()` without knowing the work's type. New task types = new `Command` classes, zero scheduler edits (Open/Closed).
2. **Schedule as a Strategy** returning the *next* fire time. One-time returns `None` after firing; recurring returns `prev + interval`; cron computes the next matching instant. The scheduler treats them uniformly.
3. **Min-heap keyed by `(next_run_at, -priority, seq)`.** Earliest-due wins; priority breaks ties; a monotonic `seq` makes the order total and stable (and avoids comparing `Command`s).
4. **`Condition`-based dispatcher, no polling.** Sleep exactly until the next due time; wake early on `notify()` when an earlier task is added. Re-check in a `while` loop for correctness.
5. **Tombstone cancellation.** Cancel marks an id in a set (O(1)); the dispatcher/worker skips tombstoned tasks when popped. Avoids O(n) heap removal.
6. **Worker pool draining a `queue.Queue`.** Decouples timing from execution and gives parallelism. Poison pills for clean shutdown.
7. **At-least-once + retries.** Documented that commands must be idempotent.

### Python Implementation

```python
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
```

### Concurrent Tests

```python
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
```

### Code Walkthrough

- **`_dispatch_loop` never polls.** When the heap is empty it blocks in `cond.wait()`; when the next task is in the future it blocks in `cond.wait(timeout=delay)`. It wakes on exactly two events: the delay elapsed, or `_add`/`cancel` called `notify_all()`. `test_early_wake_when_sooner_task_added` proves the early wake — a 5s task is queued, then a 0.2s task is added, and the 0.2s task runs on time.
- **The mandatory `continue` after `wait(timeout)`** re-enters the loop and re-peeks `heap[0]`. This is why the design is correct when a sooner or cancelling event arrives mid-sleep — it never trusts a stale peek.
- **`ScheduledTask.__lt__` keys on `(next_run_at, -priority, seq)`.** `seq` makes ordering total so the heap never tries to compare two `Command`s, and it makes same-time same-priority order FIFO. `test_priority_breaks_tie_at_same_time` shows `high` before `low` at the same timestamp.
- **Handoff happens outside the lock** (`self._pool.submit(task)` after the `with` block) so worker execution never runs under the scheduler lock.
- **`on_success`/`on_failure`** route back through `_add`, so recurring reschedule and retry-with-backoff both re-arm the dispatcher via `notify_all()`. `test_retry_on_failure_then_success` proves exponential backoff retries.
- **Cancellation is a tombstone** checked at pop time — `test_cancel_prevents_execution` shows a cancelled task never runs, without paying O(n) to remove it from the heap.

### Senior Discussion

- **Why `Condition` over polling?** Polling with `sleep(0.1)` either wastes CPU (tight loop) or adds up to 0.1s latency to every task, and it cannot wake early when a sooner task arrives. `wait(timeout)` sleeps precisely and is interruptible. This is the single most important concurrency decision here.
- **Why the `while` predicate loop?** After `wait()` returns, the world may have changed (new earlier task, cancellation, shutdown). Re-checking `heap[0]` under the lock is the only correct thing to do; trusting the pre-sleep peek is a classic bug.
- **Command justification.** The scheduler is pure infrastructure — timing, threading, retries. It must run arbitrary work it knows nothing about. Command gives it `execute()` as the only coupling point; a type switch would force the scheduler to change every time a new job type appears.
- **At-least-once & idempotency.** A worker can execute a command, then crash before recording success → on restart (with persistence) it runs again. Retries also re-run. So commands must be idempotent (dedup key, upsert, "already done?" check).
- **Heap cancellation trade-off.** Tombstoning trades a little memory (stale ids linger until popped) for O(1) cancel and no heap re-heapify. A lazy sweep can bound the tombstone set.
- **Clock & skew.** Inject the clock (I use `clock=time.time` but tests can inject a fake). For real deadlines prefer monotonic time so NTP jumps don't misfire; for wall-clock cron you need real time and must handle DST/skew.
- **Distributed seam.** To survive restarts, persist the heap (task id, next_run_at, schedule state, attempts) to a durable store; on multi-node, add leader election or a shared queue (SQS delay, DB `SELECT ... FOR UPDATE SKIP LOCKED`). Idempotency becomes mandatory because two nodes may pick the same task.

### Refactoring Exercise

1. **Full cron.** Replace the toy `CronSchedule` with a real 5-field parser (`* * * * *`). Keep the `Schedule` protocol unchanged — prove only one class changes.
2. **Persistence port.** Add a `TaskStore` protocol (`save`, `load_due`, `mark_done`) so the scheduler can recover after restart. Which methods call it, and where does idempotency now matter?
3. **Backpressure on the ready queue.** Bound the worker `queue.Queue` and decide what happens when workers fall behind (delay dispatch vs drop vs grow). Reuse the Day 51 policy vocabulary.
4. **Rate-limited execution.** Combine with Day 50: a task class limited to N executions/sec. Where does the limiter plug in — dispatcher or worker — and why?

### Interview Questions

1. Why a min-heap keyed by next-run-time? Complexities for submit / peek / pop vs a sorted list.
2. Why `Condition.wait(timeout)` instead of `sleep` polling? Two concrete failures of polling.
3. Trace the early-wake: 60s task sleeping, 2s task arrives — how does it run on time?
4. Why re-check `heap[0]` in a loop after waking?
5. Justify Command. What breaks with a `task_type` switch instead?
6. How do you cancel in O(1) given heap removal is O(n)? What does it cost?
7. Give a double-execution scenario. What property must a command have to be safe?
8. What must the heap key be so priority breaks a same-time tie? Why the `seq` field?
9. Describe a graceful shutdown while the dispatcher sleeps and workers have queued tasks.
10. Sketch the persistence/distribution seam. What must be durable, and why is idempotency mandatory then?

</details>
