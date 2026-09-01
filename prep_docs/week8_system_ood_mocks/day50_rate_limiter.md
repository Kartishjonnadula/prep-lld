# Day 50 — Rate Limiter

> Week 8 · System-Level / Infrastructure OOD
> First problem of the capstone week. We treat the rate limiter as an *infrastructure component*: many algorithms behind one interface, thread-safe, per-key, and honest about clock and memory trade-offs.

---

## Learning Objective

By the end of this lesson you can:

- Extract crisp functional and non-functional requirements for a rate limiter, including the difference between **"allow N per window"** and **"smooth N per second."**
- Model five classic algorithms — **Token Bucket, Leaky Bucket, Fixed Window, Sliding Window Log, Sliding Window Counter** — behind a single **Strategy** interface.
- Explain the exact trade-off each algorithm makes on **burst tolerance, memory, accuracy at window edges, and clock dependence.**
- Make each algorithm **thread-safe** with the *minimal* critical section, and reason about per-key lock granularity.
- Design the **per-user / per-API** keying layer (the registry) as a separate responsibility from the algorithm.
- Defend the boundary between this single-node design and a distributed rate limiter (Redis, token sync).

---

## Mental Model

A rate limiter answers one question, repeatedly and cheaply: **"Given this key, right now, is this request allowed?"** Everything else is a strategy for *how you remember the past* to answer that question.

Think of each algorithm as a different **memory of history**:

- **Token Bucket** remembers a *balance* (tokens) and a *refill clock*. History is compressed to a single number that regenerates over time. Bursts are allowed up to the bucket size.
- **Leaky Bucket** remembers a *queue depth* draining at a fixed rate. It *smooths* output — no bursts leak through.
- **Fixed Window** remembers a *count* and the *window it belongs to*. Cheap, but it lets 2× the limit slip across a window boundary.
- **Sliding Window Log** remembers *every timestamp*. Perfectly accurate, most memory.
- **Sliding Window Counter** remembers *two counts* (current + previous window) and interpolates. A pragmatic middle: near-accurate, tiny memory.

The design insight: the **decision interface is identical** (`allow(key) -> bool`), only the memory representation differs. That is the textbook signal for **Strategy**.

---

## Why This Matters

- Rate limiting is the single most common infrastructure OOD prompt after caches. It is asked at API-gateway teams, at payment teams, at every service that fronts a shared resource.
- It is the cleanest justification for **Strategy** you will ever see: five interchangeable algorithms, one decision contract, chosen at configuration time.
- It forces you to be honest about **clock**: every algorithm depends on `now()`, and injecting the clock is what makes it testable. Candidates who hardcode `time.time()` cannot write deterministic tests — a senior red flag.
- The **per-key** dimension separates a toy from a system: real limiters manage millions of keys, so lock granularity and memory reclamation (idle-key eviction) become first-class concerns.

---

## Concept

### Step 1 — Requirements

**Functional:**
- `allow(key, cost=1) -> Decision` — the single hot-path call. Returns allow/deny plus metadata (remaining, retry-after).
- Support **per-user**, **per-API-route**, and **composite** keys (`user:123|route:/search`).
- Support **different limits per key class** (free tier 10/s, premium 100/s).
- Pluggable **algorithm** per key class.

**Non-functional:**
- **Thread-safe** — the limiter is shared across all request-handling threads.
- **Low latency** — the decision is on the hot path; O(1) preferred.
- **Bounded memory** — millions of keys; must reclaim idle keys.
- **Testable** — deterministic under an injected clock.
- **Fail-open vs fail-closed** — a policy decision the design must expose.

**Out of scope (state the boundary):** distributed coordination across nodes, persistence of counters across restarts. We design a *single-node* limiter with a clean seam for distribution.

### Step 2 — The five algorithms, precisely

**Token Bucket.** A bucket holds up to `capacity` tokens, refilled at `rate` tokens/sec. Each request removes `cost` tokens; allowed iff enough tokens. Refill is *lazy*: on each call compute `tokens = min(capacity, tokens + elapsed * rate)`. **Allows bursts** up to `capacity`. O(1) memory (two floats).

**Leaky Bucket (as a queue/meter).** Requests enter a bucket that "leaks" at a fixed rate. Modeled as a meter: track `water_level`, leak `elapsed * rate` on each call, admit iff `level + cost <= capacity`. **No bursts** downstream — output is smoothed. O(1) memory.

**Fixed Window Counter.** Bucket time into fixed windows (e.g., each second). Keep `(window_start, count)`. Reset count when the window rolls. **Flaw:** a client can send `limit` at the end of window W and `limit` at the start of W+1 → `2*limit` in a sub-window straddle. O(1) memory.

**Sliding Window Log.** Store a timestamp for every request. On each call, drop timestamps older than `now - window`, then allow iff `len(log) < limit`. **Perfectly accurate.** Memory O(limit) per key — expensive.

**Sliding Window Counter.** Keep counts for the current and previous fixed window. Estimate `count = curr + prev * (fraction of previous window still inside the sliding window)`. Allow iff estimate `< limit`. **~99% accurate, O(1) memory.** The production sweet spot (Cloudflare's approach).

### Step 3 — Where Strategy lives

The **algorithm** is the strategy. Its contract is a per-key mutable state plus a decision:

```
RateLimitStrategy.allow(state, cost, now) -> (allowed: bool, new_state, retry_after)
```

But it is cleaner to make each strategy *own its state per key* — i.e., the strategy is a factory of per-key limiter objects. We use a **`Limiter`** protocol for the per-key object (`try_acquire`) and a **`LimiterFactory`** to mint one per key. The **`RateLimiter`** (registry) maps key → limiter and owns keying, locking, and eviction. This separation is the crux.

### Step 4 — Concurrency

Two shared-state layers:
1. The **registry dict** `key -> Limiter` — mutated on first-seen keys. Guard with a registry lock (or a concurrent map).
2. Each **per-key limiter's internal state** — `try_acquire` is a read-modify-write on tokens/counts. Guard with a **per-key lock** so different keys never contend.

Per-key locking is the scalability win: 1M keys should not serialize on one global lock.

### Step 5 — Clock injection

Every algorithm needs `now()`. Inject a `Clock` (Protocol with `now() -> float`). Production uses a monotonic clock; tests use a `FakeClock` you advance manually. This is what makes window-edge behavior *deterministically testable*.

### Step 6 — Trade-off table

| Algorithm | Memory/key | Burst | Edge accuracy | Cost |
|---|---|---|---|---|
| Token Bucket | O(1) | Allows up to capacity | N/A (rate-based) | Cheap, most common |
| Leaky Bucket | O(1) | None (smoothed) | N/A | Good for shaping outbound |
| Fixed Window | O(1) | 2× at boundary | Poor | Cheapest, boundary bug |
| Sliding Log | O(limit) | None | Exact | Accurate, memory-heavy |
| Sliding Counter | O(1) | Slight | ~99% | Best general-purpose |

---

## Guided Reasoning

Answer before opening the solution.

1. Give a concrete request sequence that Fixed Window *wrongly* allows but Sliding Window Log correctly denies. Use timestamps.
2. Token Bucket vs Leaky Bucket: both cap the average rate. What is the observable difference to a *downstream* service, and when does each matter?
3. Why model the algorithm as a **Strategy** rather than an `if algo == "token": ...`? Name the axis of change and what a new algorithm costs under each design.
4. The registry (`key -> limiter`) and the per-key state are two different pieces of shared mutable state. Give a race for *each* and the lock that fixes it.
5. Why per-key locks instead of one global lock? What is the failure mode of a global lock at 1M keys and 100k rps?
6. Sliding Window Log is exact but O(limit) memory per key. Derive the total memory for 1M keys at limit=1000. Why is that unacceptable, and how does Sliding Window Counter fix it while staying ~accurate?
7. Why inject a `Clock`? Write the two-line test that proves Fixed Window's boundary bug — it is impossible without an injectable clock. Why?
8. A limiter must decide **fail-open** (allow on internal error) or **fail-closed** (deny). Which for a login endpoint, which for a search endpoint, and why?
9. Idle keys accumulate forever. Design the eviction policy. What invariant must hold so evicting a key never *wrongly resets* an active limiter?
10. Sketch the seam to a **distributed** limiter. Which class changes, which stays? Why is the `Limiter` protocol the right seam?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Clock {
        <<protocol>>
        +now() float
    }
    class MonotonicClock
    class FakeClock {
        +advance(seconds)
    }
    class Limiter {
        <<protocol>>
        +try_acquire(cost) Decision
    }
    class Decision {
        +allowed: bool
        +remaining: float
        +retry_after: float
    }
    class TokenBucketLimiter {
        -capacity: float
        -rate: float
        -tokens: float
        -last_refill: float
        -lock: Lock
        +try_acquire(cost) Decision
    }
    class LeakyBucketLimiter
    class FixedWindowLimiter
    class SlidingLogLimiter
    class SlidingCounterLimiter
    class LimiterFactory {
        <<protocol>>
        +create() Limiter
    }
    class RateLimiter {
        -factory: LimiterFactory
        -limiters: dict~str, Limiter~
        -registry_lock: Lock
        +allow(key, cost) Decision
        +evict_idle(max_age)
    }

    Clock <|.. MonotonicClock
    Clock <|.. FakeClock
    Limiter <|.. TokenBucketLimiter
    Limiter <|.. LeakyBucketLimiter
    Limiter <|.. FixedWindowLimiter
    Limiter <|.. SlidingLogLimiter
    Limiter <|.. SlidingCounterLimiter
    RateLimiter o-- LimiterFactory : creates per-key
    RateLimiter o-- "N" Limiter : key -> limiter
    TokenBucketLimiter ..> Clock : uses
```

### Interaction Modeling (Mermaid sequence)

**Two threads, same key, last token — the check-then-act race, serialized:**

```mermaid
sequenceDiagram
    participant T1 as Thread-1 allow(k)
    participant T2 as Thread-2 allow(k)
    participant R as RateLimiter
    participant L as TokenBucketLimiter(k)

    T1->>R: allow("k")
    T2->>R: allow("k")
    R->>R: registry_lock: get-or-create limiter for k
    R->>L: try_acquire(1)
    activate L
    L->>L: lock: refill, tokens=1 -> allow, tokens=0
    L-->>R: Decision(allowed=True)
    deactivate L
    R->>L: try_acquire(1)   %% T2, now serialized
    activate L
    L->>L: lock: refill, tokens=0 -> deny, retry_after=t
    L-->>R: Decision(allowed=False)
    deactivate L
```

### Design Decisions

1. **Strategy via per-key `Limiter` objects, minted by a `LimiterFactory`.** Each algorithm is a class implementing `try_acquire`. Adding an algorithm = one new class + one factory; zero edits to `RateLimiter`. This is Open/Closed on the algorithm axis.
2. **Registry (`RateLimiter`) is separate from algorithm.** Keying, get-or-create, locking, and eviction are the registry's job; the *decision* is the limiter's job. Single Responsibility.
3. **Per-key lock inside each limiter.** Different keys never contend. The registry lock is held only briefly for get-or-create, never during `try_acquire`.
4. **Injected `Clock`.** Determinism for tests; monotonic clock in prod to survive wall-clock jumps.
5. **Lazy refill / lazy leak.** No background threads. State advances *on access* using elapsed time — cheap and correct.
6. **`Decision` value object** carries `remaining` and `retry_after` so callers can set `Retry-After` headers.

### Python Implementation

```python
from __future__ import annotations
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Deque, Dict, Protocol


# ---------- Clock (dependency injection for testability) ----------
class Clock(Protocol):
    def now(self) -> float: ...


class MonotonicClock:
    def now(self) -> float:
        return time.monotonic()


class FakeClock:
    def __init__(self, start: float = 0.0) -> None:
        self._t = start

    def now(self) -> float:
        return self._t

    def advance(self, seconds: float) -> None:
        self._t += seconds


# ---------- Decision value object ----------
@dataclass(frozen=True)
class Decision:
    allowed: bool
    remaining: float = 0.0
    retry_after: float = 0.0


# ---------- Strategy contract ----------
class Limiter(Protocol):
    def try_acquire(self, cost: float = 1.0) -> Decision: ...


# ---------- Token Bucket ----------
class TokenBucketLimiter:
    """Allows bursts up to `capacity`; refills at `rate` tokens/sec. O(1)."""

    def __init__(self, capacity: float, rate: float, clock: Clock) -> None:
        self._capacity = capacity
        self._rate = rate
        self._tokens = capacity
        self._clock = clock
        self._last = clock.now()
        self._lock = threading.Lock()

    def _refill(self, now: float) -> None:
        elapsed = now - self._last
        if elapsed > 0:
            self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
            self._last = now

    def try_acquire(self, cost: float = 1.0) -> Decision:
        with self._lock:
            now = self._clock.now()
            self._refill(now)
            if self._tokens >= cost:
                self._tokens -= cost
                return Decision(True, remaining=self._tokens)
            deficit = cost - self._tokens
            retry = deficit / self._rate if self._rate > 0 else float("inf")
            return Decision(False, remaining=self._tokens, retry_after=retry)


# ---------- Leaky Bucket (meter form: smooths output) ----------
class LeakyBucketLimiter:
    """Water level leaks at `rate`/sec; admits iff level+cost <= capacity."""

    def __init__(self, capacity: float, rate: float, clock: Clock) -> None:
        self._capacity = capacity
        self._rate = rate
        self._level = 0.0
        self._clock = clock
        self._last = clock.now()
        self._lock = threading.Lock()

    def try_acquire(self, cost: float = 1.0) -> Decision:
        with self._lock:
            now = self._clock.now()
            leaked = (now - self._last) * self._rate
            self._level = max(0.0, self._level - leaked)
            self._last = now
            if self._level + cost <= self._capacity:
                self._level += cost
                return Decision(True, remaining=self._capacity - self._level)
            overflow = self._level + cost - self._capacity
            return Decision(False, retry_after=overflow / self._rate)


# ---------- Fixed Window ----------
class FixedWindowLimiter:
    """(window_start, count). Cheap; allows 2x at boundary."""

    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self._limit = limit
        self._window = window
        self._clock = clock
        self._start = self._window_start(clock.now())
        self._count = 0
        self._lock = threading.Lock()

    def _window_start(self, now: float) -> float:
        return now - (now % self._window)

    def try_acquire(self, cost: float = 1.0) -> Decision:
        with self._lock:
            now = self._clock.now()
            ws = self._window_start(now)
            if ws != self._start:            # window rolled
                self._start = ws
                self._count = 0
            if self._count + cost <= self._limit:
                self._count += int(cost)
                return Decision(True, remaining=self._limit - self._count)
            return Decision(False, retry_after=(self._start + self._window) - now)


# ---------- Sliding Window Log (exact, O(limit) memory) ----------
class SlidingLogLimiter:
    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self._limit = limit
        self._window = window
        self._clock = clock
        self._log: Deque[float] = deque()
        self._lock = threading.Lock()

    def try_acquire(self, cost: float = 1.0) -> Decision:
        with self._lock:
            now = self._clock.now()
            cutoff = now - self._window
            while self._log and self._log[0] <= cutoff:
                self._log.popleft()
            if len(self._log) + cost <= self._limit:
                for _ in range(int(cost)):
                    self._log.append(now)
                return Decision(True, remaining=self._limit - len(self._log))
            retry = self._log[0] + self._window - now
            return Decision(False, retry_after=max(0.0, retry))


# ---------- Sliding Window Counter (O(1), ~99% accurate) ----------
class SlidingCounterLimiter:
    def __init__(self, limit: int, window: float, clock: Clock) -> None:
        self._limit = limit
        self._window = window
        self._clock = clock
        self._curr_start = self._floor(clock.now())
        self._curr = 0
        self._prev = 0
        self._lock = threading.Lock()

    def _floor(self, now: float) -> float:
        return now - (now % self._window)

    def try_acquire(self, cost: float = 1.0) -> Decision:
        with self._lock:
            now = self._clock.now()
            ws = self._floor(now)
            if ws == self._curr_start + self._window:
                self._prev, self._curr = self._curr, 0
                self._curr_start = ws
            elif ws > self._curr_start + self._window:
                self._prev, self._curr = 0, 0
                self._curr_start = ws
            elapsed_frac = (now - self._curr_start) / self._window
            estimate = self._prev * (1 - elapsed_frac) + self._curr
            if estimate + cost <= self._limit:
                self._curr += int(cost)
                return Decision(True, remaining=self._limit - (estimate + cost))
            return Decision(False, retry_after=self._window * (1 - elapsed_frac))


# ---------- Registry: keying + get-or-create + eviction ----------
LimiterFactory = Callable[[], Limiter]


class RateLimiter:
    """Maps key -> per-key Limiter. Registry lock guards the map only."""

    def __init__(self, factory: LimiterFactory, clock: Clock) -> None:
        self._factory = factory
        self._clock = clock
        self._limiters: Dict[str, Limiter] = {}
        self._last_seen: Dict[str, float] = {}
        self._lock = threading.Lock()

    def allow(self, key: str, cost: float = 1.0) -> Decision:
        with self._lock:                     # brief: get-or-create only
            limiter = self._limiters.get(key)
            if limiter is None:
                limiter = self._factory()
                self._limiters[key] = limiter
            self._last_seen[key] = self._clock.now()
        return limiter.try_acquire(cost)      # per-key lock, NOT under registry lock

    def evict_idle(self, max_age: float) -> int:
        now = self._clock.now()
        with self._lock:
            stale = [k for k, t in self._last_seen.items() if now - t > max_age]
            for k in stale:
                del self._limiters[k]
                del self._last_seen[k]
            return len(stale)
```

### Concurrent Tests

```python
import threading


def make_token(clock, cap=5, rate=1.0):
    return lambda: TokenBucketLimiter(cap, rate, clock)


def test_token_bucket_allows_burst_then_denies():
    clk = FakeClock()
    rl = RateLimiter(make_token(clk, cap=3, rate=1.0), clk)
    assert [rl.allow("u1").allowed for _ in range(4)] == [True, True, True, False]
    clk.advance(2.0)                     # 2 tokens refill
    assert rl.allow("u1").allowed is True
    assert rl.allow("u1").allowed is True
    assert rl.allow("u1").allowed is False


def test_fixed_window_boundary_bug_is_real():
    """This test is IMPOSSIBLE without an injectable clock."""
    clk = FakeClock(start=0.0)
    rl = RateLimiter(lambda: FixedWindowLimiter(5, 1.0, clk), clk)
    clk._t = 0.9
    allowed_end = sum(rl.allow("u").allowed for _ in range(5))   # 5 at end of W0
    clk._t = 1.0
    allowed_start = sum(rl.allow("u").allowed for _ in range(5)) # 5 at start of W1
    assert allowed_end == 5 and allowed_start == 5               # 10 in 0.1s window!


def test_sliding_log_has_no_boundary_bug():
    clk = FakeClock(start=0.0)
    rl = RateLimiter(lambda: SlidingLogLimiter(5, 1.0, clk), clk)
    clk._t = 0.9
    end = sum(rl.allow("u").allowed for _ in range(5))
    clk._t = 1.0
    start = sum(rl.allow("u").allowed for _ in range(5))
    assert end == 5 and start == 0        # window still holds the 5 from t=0.9


def test_per_key_isolation_under_threads():
    clk = MonotonicClock()
    rl = RateLimiter(lambda: TokenBucketLimiter(1000, 1e6, clk), clk)
    results = {}
    def worker(k):
        results[k] = sum(rl.allow(k).allowed for _ in range(500))
    ts = [threading.Thread(target=worker, args=(f"u{i}",)) for i in range(8)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert all(v == 500 for v in results.values())   # keys never contend/leak


def test_never_exceeds_limit_single_key_concurrent():
    clk = MonotonicClock()
    rl = RateLimiter(lambda: TokenBucketLimiter(100, 0.0, clk), clk)  # no refill
    allowed = [0]
    lock = threading.Lock()
    barrier = threading.Barrier(20)
    def worker():
        barrier.wait()
        for _ in range(50):
            if rl.allow("shared").allowed:
                with lock: allowed[0] += 1
    ts = [threading.Thread(target=worker) for _ in range(20)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert allowed[0] == 100          # exactly capacity, never 101 (no race)


def test_evict_idle_reclaims_memory():
    clk = FakeClock()
    rl = RateLimiter(lambda: TokenBucketLimiter(5, 1.0, clk), clk)
    rl.allow("a"); rl.allow("b")
    clk.advance(100)
    rl.allow("b")                     # b is fresh, a is stale
    assert rl.evict_idle(max_age=50) == 1
    assert "a" not in rl._limiters and "b" in rl._limiters
```

### Code Walkthrough

- **The registry lock is held only for get-or-create**, never during `try_acquire`. This is the scalability decision: 1M keys hitting distinct limiters never serialize on the registry lock, and same-key requests serialize only on that key's own lock.
- **Lazy refill/leak** means no background timer threads. `_refill` computes `elapsed * rate` on each call — correct because time is continuous and the token count is a pure function of elapsed time and prior state.
- **`test_fixed_window_boundary_bug_is_real`** demonstrates *why* the clock must be injected: we place 5 requests at t=0.9 and 5 at t=1.0 and prove 10 slipped through inside 0.1s. With `time.time()` this test is nondeterministic and effectively unwritable.
- **`test_never_exceeds_limit_single_key_concurrent`** uses a `Barrier` to make 20 threads hammer the same key simultaneously with refill disabled; the assertion `allowed == 100` (never 101) proves the per-key lock closes the check-then-act race on `tokens`.
- **Sliding Counter** interpolates the previous window's count by the fraction still inside the sliding window — O(1) memory yet edge-accurate, which is why it is the production default.

### Senior Discussion

- **"Why Strategy, not an enum + if/else?"** The axis of change is *the algorithm*. With Strategy, a new algorithm is one class; with if/else it edits every decision site and grows a god-method. Strategy also lets *different keys use different algorithms* simultaneously (free tier fixed-window, premium token-bucket) via different factories.
- **Global vs per-key lock.** A global lock turns the limiter into a serialization point — at 100k rps every request queues behind one mutex. Per-key locks make contention proportional to *same-key* traffic only. The registry lock is the only shared point and is held for microseconds.
- **Clock correctness.** Use `time.monotonic()`, not `time.time()`: wall-clock can jump backward (NTP), which would make a token bucket refill negatively or a window never roll. Monotonic is immune.
- **Fail-open vs fail-closed.** If the limiter itself errors, a *search* endpoint should fail-open (availability > strictness); a *login/OTP* endpoint should fail-closed (a broken limiter must not enable brute force). Expose this as policy, not a hardcoded default.
- **Memory reclamation.** Idle keys must be evicted or memory grows unbounded. `evict_idle` uses `last_seen`; the invariant is that eviction only removes keys untouched for `max_age`, so an active limiter is never reset mid-stream. Alternatively, use an LRU-bounded map (reuse Day 22/23).
- **Distributed seam.** The `Limiter` protocol is the seam: a `RedisTokenBucketLimiter` implements the same `try_acquire` using an atomic Lua script (`INCRBY`/`EXPIRE`), and `RateLimiter` is unchanged. The trade-off is a network hop per decision vs. cross-node accuracy; many systems use *local* limiters with periodic token sync to bound the network cost.

### Refactoring Exercise

1. **Add a distributed strategy.** Implement `RedisSlidingCounterLimiter` behind the same `Limiter` protocol using a Lua script for atomicity. Prove `RateLimiter` needs zero changes.
2. **Composite keys + hierarchical limits.** Enforce *both* per-user (100/s) and per-route (10k/s) — a request must pass both. Design the composition (chain of limiters). What is the deny precedence?
3. **Bounded registry.** Replace the unbounded dict with the Day 23 `ShardedCache` so the limiter cannot OOM. What semantic changes when an active key is evicted under memory pressure?
4. **Adaptive limits.** Add a `LimiterFactory` that reads the current limit from a config object at creation. Support live limit changes without dropping existing state.

### Interview Questions

1. Give a request sequence Fixed Window wrongly allows but Sliding Log denies — with timestamps.
2. Token vs Leaky bucket: what does a *downstream* service observe differently? When does each matter?
3. Why Strategy over an enum + if/else? What does a new algorithm cost under each?
4. Name the two pieces of shared mutable state and the lock that protects each. Why not one global lock?
5. Derive memory for Sliding Log at 1M keys, limit=1000. How does Sliding Counter fix it while staying accurate?
6. Why inject the clock? Write the test that proves the Fixed Window boundary bug.
7. Fail-open or fail-closed for a login endpoint vs a search endpoint? Defend both.
8. How do you reclaim idle-key memory without wrongly resetting an active limiter?
9. Sketch the single-node → distributed seam. Which class changes, which doesn't?
10. Two threads hit the last token simultaneously. Trace the interleaving and show your lock prevents 101 allows.

</details>
