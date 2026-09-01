"""Auto-extracted runnable code from day50_rate_limiter.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
