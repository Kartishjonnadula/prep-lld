# Day 27 — Python Concurrency Deep-Dive

> Week 4 · Intermediate + Concurrency
> This is a **fundamentals** day, not an LLD problem. We consolidate the primitives you've been using (Days 22–26) and build three canonical concurrent structures from scratch.

---

## Learning Objective

By the end you can:

- Explain the **GIL** precisely: what it serializes, what it does *not* protect, and why you still need locks.
- Choose correctly between `Lock`, `RLock`, `Condition`, `Semaphore`, `Event`, and `queue.Queue`.
- Build a **thread-safe counter**, a **bounded buffer** (producer/consumer), and a **read-write lock** from primitives.
- Use `concurrent.futures` thread pools idiomatically and know when threads help (I/O-bound) vs. hurt (CPU-bound).
- Recognize and fix common **anti-patterns**: check-then-act, holding locks across I/O, lock-ordering deadlocks, busy-waiting.

---

## Mental Model

Concurrency bugs come from **shared mutable state + non-atomic operations + a preempting scheduler**. Remove any one and the bug disappears:

- Remove **shared state** → message passing (`queue.Queue`), immutability, thread-local storage.
- Remove **non-atomicity** → locks make a region indivisible.
- You can't remove the scheduler, but you can make it irrelevant to correctness by controlling the other two.

The GIL is a common source of confusion. Picture it as **one microphone in a room**: only the thread holding it can execute Python bytecode. But the microphone is passed around constantly (every few milliseconds and on every I/O wait), and a thread can be interrupted *mid-sentence* (between bytecodes). So the GIL guarantees "one thread runs bytecode at a time" — it does **not** guarantee "my multi-step operation runs to completion." That gap is exactly where your locks live.

---

## Why This Matters

- Every LLD problem this week ends with "now make it thread-safe." Fluency with the primitives is what lets you answer confidently instead of hand-waving "add a lock somewhere."
- The GIL question is a **guaranteed interview question** for Python roles. The wrong answer ("Python is thread-safe because of the GIL") is an instant negative signal.
- Building an RW lock and a bounded buffer from scratch proves you understand `Condition` variables — the hardest primitive to use correctly.
- Knowing threads-for-I/O vs. processes-for-CPU is basic Python competence that many candidates get wrong.

---

## Concept

### The GIL, precisely

- The **Global Interpreter Lock** ensures only one thread executes Python bytecode at any instant (in CPython).
- It is **released**: on I/O (socket, file, `sleep`), between bytecode instructions periodically, and by many C extensions (NumPy) during heavy computation.
- Consequences:
  - **CPU-bound** pure-Python work gets **no speedup** from threads (they take turns). Use `multiprocessing` or `ProcessPoolExecutor`.
  - **I/O-bound** work benefits from threads — while one thread waits on I/O (GIL released), others run.
  - The GIL does **not** make `counter += 1` atomic. That's a `LOAD`, `ADD`, `STORE` — the thread can be preempted between them → lost updates. **You still need locks.**

### `Lock` vs `RLock`

- `Lock`: non-reentrant. Acquiring it twice from the same thread **deadlocks**. Cheapest.
- `RLock` (reentrant): the owning thread can acquire it multiple times (matched by releases). Use when a locked method calls another locked method on the same object.

```python
lock = threading.Lock()
lock.acquire(); lock.acquire()   # DEADLOCK — same thread, second acquire blocks forever

rlock = threading.RLock()
rlock.acquire(); rlock.acquire() # fine; must release twice
```

Rule of thumb: prefer `Lock`; reach for `RLock` only when re-entrancy is real. If you *need* `RLock`, ask whether your locked methods should call each other at all.

### `Condition` variables

A `Condition` couples a lock with a wait/notify mechanism. Use it when a thread must **wait until some predicate becomes true** (buffer non-empty, buffer non-full). Always wait in a `while` loop (guard against spurious/early wakeups):

```python
with cond:
    while not predicate():
        cond.wait()            # releases lock, sleeps, re-acquires on wake
    # predicate is now true; do work
    cond.notify()             # or notify_all()
```

### `Semaphore`, `Event`, `Barrier`

- `Semaphore(n)`: allow up to `n` concurrent holders (e.g., connection pool).
- `Event`: a one-shot/broadcast flag (`set()`, `wait()`) — signal "go" to many threads.
- `Barrier(n)`: block until `n` threads arrive, then release all (we used it in Day 23 tests).

### `queue.Queue` — the safe default

`queue.Queue` is a thread-safe FIFO with blocking `put`/`get`, optional `maxsize` (built-in bounded buffer), and `task_done`/`join`. **Prefer a queue over shared state + locks whenever the problem is producer/consumer** — it eliminates a whole class of bugs.

### `concurrent.futures` thread pools

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

with ThreadPoolExecutor(max_workers=8) as ex:
    futures = [ex.submit(fetch, url) for url in urls]
    for f in as_completed(futures):
        result = f.result()          # re-raises exceptions from the worker
```
`ThreadPoolExecutor` for I/O-bound, `ProcessPoolExecutor` for CPU-bound.

### Anti-patterns

1. **Check-then-act** without a lock (`if key not in d: d[key] = ...`) — TOCTOU race. Fix: lock around the whole check+act, or use atomic APIs.
2. **Holding a lock across I/O** — kills throughput; the lock is held for the entire network latency. Compute/fetch outside, mutate inside.
3. **Lock-ordering deadlock** — thread A locks L1 then L2; thread B locks L2 then L1. Fix: global lock ordering, or `acquire` with timeout, or avoid multiple locks.
4. **Busy-waiting** (`while not ready: pass`) — burns CPU. Use `Condition`/`Event`.
5. **Assuming the GIL protects you** — it doesn't for multi-step ops.
6. **Leaking locks on exception** — always use `with lock:` not manual acquire/release.

---

## Guided Reasoning

Answer before opening the solution.

1. Is `counter += 1` atomic in CPython? Justify using the bytecode steps. Why doesn't the GIL save you?
2. When do threads speed up a Python program and when do they not? Give one workload for each and the right executor.
3. `Lock` vs `RLock`: write a two-line snippet that deadlocks with `Lock` but works with `RLock`. What does that tell you to check in a code review?
4. Why must `cond.wait()` be inside a `while predicate` loop and not an `if`? What goes wrong with `if`?
5. Design a bounded buffer with two `Condition`s (or one) — what predicate does a producer wait on? A consumer? Who do they `notify`?
6. A reader-writer lock must allow many readers OR one writer. What state do you track, and how do you prevent writer starvation?
7. Give a concrete lock-ordering deadlock with two accounts (tie to Day 25's transfer). State the fix precisely.
8. Why is `queue.Queue` usually safer than rolling your own lock + list for producer/consumer?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Design Decisions

- **Counter:** a single `Lock` around the read-modify-write. Nothing fancier is needed or correct.
- **Bounded buffer:** one `Condition` guarding a `deque`, with `not_full`/`not_empty` predicates. (Or just use `queue.Queue(maxsize=n)` in production — we build it to learn `Condition`.)
- **RW lock:** track `readers` count + a writer flag under a `Condition`; readers wait while a writer is active/waiting (writer-preference to avoid starvation).

### Thread-safe counter

```python
import threading

class Counter:
    def __init__(self) -> None:
        self._value = 0
        self._lock = threading.Lock()

    def increment(self) -> None:
        with self._lock:            # LOAD/ADD/STORE now indivisible
            self._value += 1

    def value(self) -> int:
        with self._lock:
            return self._value


# Proof the lock matters:
def _demo():
    c = Counter()
    def work():
        for _ in range(100_000):
            c.increment()
    ts = [threading.Thread(target=work) for _ in range(8)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert c.value() == 800_000     # exact; without the lock this fails intermittently
```

### Bounded buffer (producer/consumer) with `Condition`

```python
import threading
from collections import deque
from typing import Deque, TypeVar, Generic

T = TypeVar("T")

class BoundedBuffer(Generic[T]):
    def __init__(self, capacity: int) -> None:
        self._buf: Deque[T] = deque()
        self._cap = capacity
        self._cond = threading.Condition()

    def put(self, item: T) -> None:
        with self._cond:
            while len(self._buf) >= self._cap:     # WHILE, not if
                self._cond.wait()
            self._buf.append(item)
            self._cond.notify()                    # wake a waiting consumer

    def get(self) -> T:
        with self._cond:
            while not self._buf:                   # WHILE, not if
                self._cond.wait()
            item = self._buf.popleft()
            self._cond.notify()                    # wake a waiting producer
            return item
```

`notify_all()` is safer (wakes everyone; each re-checks its `while`) at some efficiency cost. With a single `Condition` shared by producers and consumers, `notify_all` avoids the "wrong-waiter woken" edge case.

### Read-write lock (writer-preference)

```python
import threading

class ReadWriteLock:
    """Many readers OR one writer. Writer-preference prevents writer starvation."""
    def __init__(self) -> None:
        self._cond = threading.Condition()
        self._readers = 0
        self._writer = False
        self._writers_waiting = 0

    def acquire_read(self) -> None:
        with self._cond:
            # Wait while a writer holds it OR writers are queued (writer-preference).
            while self._writer or self._writers_waiting > 0:
                self._cond.wait()
            self._readers += 1

    def release_read(self) -> None:
        with self._cond:
            self._readers -= 1
            if self._readers == 0:
                self._cond.notify_all()

    def acquire_write(self) -> None:
        with self._cond:
            self._writers_waiting += 1
            while self._writer or self._readers > 0:
                self._cond.wait()
            self._writers_waiting -= 1
            self._writer = True

    def release_write(self) -> None:
        with self._cond:
            self._writer = False
            self._cond.notify_all()

    # Context-manager sugar
    class _ReadCtx:
        def __init__(self, rw): self._rw = rw
        def __enter__(self): self._rw.acquire_read()
        def __exit__(self, *a): self._rw.release_read()
    class _WriteCtx:
        def __init__(self, rw): self._rw = rw
        def __enter__(self): self._rw.acquire_write()
        def __exit__(self, *a): self._rw.release_write()

    def read_locked(self): return self._ReadCtx(self)
    def write_locked(self): return self._WriteCtx(self)
```

### Producer/consumer with `queue.Queue` + thread pool

```python
import queue, threading
from concurrent.futures import ThreadPoolExecutor

def pipeline(items, num_workers=4):
    q: "queue.Queue" = queue.Queue(maxsize=100)
    results = []
    results_lock = threading.Lock()
    SENTINEL = object()

    def producer():
        for it in items:
            q.put(it)                     # blocks if full — natural backpressure
        for _ in range(num_workers):
            q.put(SENTINEL)               # one poison pill per worker

    def consumer():
        while True:
            it = q.get()
            if it is SENTINEL:
                q.task_done(); return
            r = it * it                   # "work"
            with results_lock:
                results.append(r)
            q.task_done()

    with ThreadPoolExecutor(max_workers=num_workers + 1) as ex:
        ex.submit(producer)
        for _ in range(num_workers):
            ex.submit(consumer)
    return results
```

### Deadlock demo + fix (ties to Day 25 transfer)

```python
import threading

class Account:
    def __init__(self, name, bal):
        self.name, self.bal = name, bal
        self.lock = threading.Lock()

# DEADLOCK: A->B locks A then B; B->A locks B then A.
def transfer_bad(src, dst, amt):
    with src.lock:
        with dst.lock:                    # if two threads cross, they deadlock
            src.bal -= amt; dst.bal += amt

# FIX: acquire in a global order (by id) so no cycle can form.
def transfer_ok(src, dst, amt):
    first, second = sorted((src, dst), key=lambda a: id(a))
    with first.lock:
        with second.lock:
            src.bal -= amt; dst.bal += amt
```

### Code Walkthrough

- **Counter:** the `with self._lock` makes `_value += 1` atomic. The `assert c.value() == 800_000` is the *proof*; drop the lock and it fails intermittently — a live demonstration that the GIL is not a mutex.
- **BoundedBuffer:** `wait()` releases the lock and re-acquires on wake — the only way threads can make progress while one sleeps. The `while` re-checks the predicate because multiple waiters may wake and race for the same slot.
- **ReadWriteLock:** `_writers_waiting` implements writer-preference: new readers block if a writer is queued, so writers can't starve behind a stream of readers. Recall Day 23 — this RW lock is *correct for structures where reads don't mutate*, which LRU's `get` violates.
- **Pipeline:** `maxsize=100` gives backpressure; poison-pill sentinels (one per worker) shut consumers down cleanly; `results_lock` guards the shared list.
- **Deadlock fix:** sorting by `id()` imposes a total order on lock acquisition → no cycle → no deadlock. This is the general fix for multi-lock code.

### Senior Discussion

- **GIL summary line for interviews:** "The GIL serializes bytecode execution, so threads don't parallelize CPU-bound Python; but it's released on I/O and between bytecodes, so multi-step operations still race and still need locks. For CPU parallelism use processes."
- **`notify` vs `notify_all`:** `notify` is cheaper but risks waking the wrong kind of waiter when producers/consumers share one Condition; `notify_all` is safe by construction. Default to `notify_all` unless profiling says otherwise.
- **Prefer `queue.Queue`** over hand-rolled lock+list for producer/consumer — it's correct, bounded, and battle-tested.
- **Writer starvation** is the subtle RW-lock bug; always state your preference policy (reader/writer/fair).
- **Locks + exceptions:** always `with lock:`; a manual `acquire` without `try/finally` leaks the lock on exception and hangs the system.

### Refactoring Exercise

1. **Break the counter:** remove the lock, run the demo, observe the flaky failure, then explain the exact bytecode interleaving that lost updates.
2. **Fair RW lock:** change writer-preference to FIFO fairness (a ticket/queue of waiters). Compare behavior under read-heavy load.
3. **Replace BoundedBuffer with two Conditions** (`not_full`, `not_empty`) sharing one lock; discuss why targeted notifies are more efficient.
4. **CPU-bound benchmark:** run a prime-counting workload with `ThreadPoolExecutor` vs `ProcessPoolExecutor`; measure and explain the difference via the GIL.
5. **Add timeouts:** give `acquire_write` a timeout and a deadlock-avoidance fallback; test it.

### Interview Questions

1. Explain the GIL. What does it protect and not protect? Is `x += 1` atomic?
2. Threads vs processes in Python — when each, and why?
3. `Lock` vs `RLock` — show a deadlock with one that works with the other.
4. Why `while` (not `if`) around `cond.wait()`?
5. Implement a bounded buffer with a `Condition`. What are the predicates?
6. Implement a read-write lock. How do you prevent writer starvation?
7. Give a two-lock deadlock and the general fix.
8. Why prefer `queue.Queue` over lock + list for producer/consumer?

</details>
