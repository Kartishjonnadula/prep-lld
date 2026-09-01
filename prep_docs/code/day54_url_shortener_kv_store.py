"""Auto-extracted runnable code from day54_url_shortener_kv_store.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
import itertools
import random
import string
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Optional, Protocol


# ---------- KV Store ----------
@dataclass
class Entry:
    value: Any
    expires_at: Optional[float] = None


class ExpiryPolicy(Protocol):
    def is_expired(self, entry: Entry, now: float) -> bool: ...


class TTLExpiry:
    def is_expired(self, entry: Entry, now: float) -> bool:
        return entry.expires_at is not None and now >= entry.expires_at


class EvictionPolicy(Protocol):
    def on_access(self, key: str) -> None: ...
    def on_insert(self, key: str) -> None: ...
    def forget(self, key: str) -> None: ...
    def evict_candidate(self) -> str: ...


class LRUEviction:
    """Recency via an OrderedDict of keys (reuses Week 4 idea, simplified)."""
    def __init__(self) -> None:
        self._order: "OrderedDict[str, None]" = OrderedDict()

    def on_access(self, key: str) -> None:
        self._order.move_to_end(key)

    def on_insert(self, key: str) -> None:
        self._order[key] = None
        self._order.move_to_end(key)

    def forget(self, key: str) -> None:
        self._order.pop(key, None)

    def evict_candidate(self) -> str:
        key, _ = next(iter(self._order.items()))    # least-recently-used = front
        return key


class KVStore:
    def __init__(self, capacity: Optional[int] = None,
                 expiry: Optional[ExpiryPolicy] = None,
                 eviction: Optional[EvictionPolicy] = None,
                 clock=time.time) -> None:
        self._data: dict[str, Entry] = {}
        self._capacity = capacity
        self._expiry = expiry or TTLExpiry()
        self._eviction = eviction or LRUEviction()
        self._clock = clock
        self._lock = threading.Lock()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:                          # get is a WRITER (LRU + lazy expiry)
            entry = self._data.get(key)
            if entry is None:
                return None
            if self._expiry.is_expired(entry, self._clock()):
                self._remove(key)                 # lazy expiry
                return None
            self._eviction.on_access(key)
            return entry.value

    def put(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        with self._lock:
            self._put_locked(key, value, ttl)

    def put_if_absent(self, key: str, value: Any, ttl: Optional[float] = None) -> bool:
        with self._lock:
            existing = self._data.get(key)
            if existing is not None and not self._expiry.is_expired(existing, self._clock()):
                return False                       # taken and live -> claim fails
            self._put_locked(key, value, ttl)      # absent or expired -> claim it
            return True

    def _put_locked(self, key: str, value: Any, ttl: Optional[float]) -> None:
        expires_at = self._clock() + ttl if ttl is not None else None
        if key not in self._data and self._capacity is not None \
                and len(self._data) >= self._capacity:
            victim = self._eviction.evict_candidate()   # make room
            self._remove(victim)
        self._data[key] = Entry(value, expires_at)
        self._eviction.on_insert(key)

    def delete(self, key: str) -> bool:
        with self._lock:
            if key in self._data:
                self._remove(key)
                return True
            return False

    def _remove(self, key: str) -> None:
        self._data.pop(key, None)
        self._eviction.forget(key)                 # keep map & LRU consistent

    def sweep_expired(self) -> int:
        with self._lock:
            now = self._clock()
            stale = [k for k, e in self._data.items() if self._expiry.is_expired(e, now)]
            for k in stale:
                self._remove(k)
            return len(stale)

    def __contains__(self, key: str) -> bool:
        return self.get(key) is not None


# ---------- Base62 codec ----------
class Base62:
    _ALPHABET = string.digits + string.ascii_uppercase + string.ascii_lowercase  # 62

    @classmethod
    def encode(cls, n: int) -> str:
        if n == 0:
            return cls._ALPHABET[0]
        out = []
        while n > 0:
            n, rem = divmod(n, 62)
            out.append(cls._ALPHABET[rem])
        return "".join(reversed(out))

    @classmethod
    def decode(cls, s: str) -> int:
        n = 0
        for ch in s:
            n = n * 62 + cls._ALPHABET.index(ch)
        return n


# ---------- ID generators (Strategy) ----------
class IdGenerator(Protocol):
    def next_id(self, long_url: str) -> str: ...


class CounterBase62Generator:
    """Dense, short, sequential. Atomic counter -> base62. No collisions."""
    def __init__(self, start: int = 1_000_000) -> None:
        self._counter = itertools.count(start)
        self._lock = threading.Lock()

    def next_id(self, long_url: str) -> str:
        with self._lock:
            n = next(self._counter)
        return Base62.encode(n)


class RandomBase62Generator:
    """Unpredictable, no coordination. Shortener retries on collision."""
    def __init__(self, length: int = 7) -> None:
        self._length = length
        self._alphabet = Base62._ALPHABET

    def next_id(self, long_url: str) -> str:
        return "".join(random.choice(self._alphabet) for _ in range(self._length))


# ---------- URL Shortener ----------
class AliasTakenError(Exception):
    pass


class URLShortener:
    def __init__(self, store: KVStore, idgen: Optional[IdGenerator] = None,
                 max_collisions: int = 5) -> None:
        self._store = store
        self._idgen = idgen or CounterBase62Generator()
        self._max_collisions = max_collisions

    def shorten(self, long_url: str, custom_alias: Optional[str] = None,
                ttl: Optional[float] = None) -> str:
        if custom_alias is not None:
            if not self._store.put_if_absent(custom_alias, long_url, ttl):
                raise AliasTakenError(custom_alias)
            return custom_alias
        for _ in range(self._max_collisions):
            code = self._idgen.next_id(long_url)
            if self._store.put_if_absent(code, long_url, ttl):   # atomic claim
                return code
        raise RuntimeError("could not allocate a unique code; lengthen the code space")

    def resolve(self, code: str) -> Optional[str]:
        return self._store.get(code)

import time


class FakeClock:
    def __init__(self, t=0.0): self.t = t
    def __call__(self): return self.t
    def advance(self, s): self.t += s


def test_kv_basic_get_put_delete():
    kv = KVStore()
    kv.put("a", 1)
    assert kv.get("a") == 1
    assert kv.delete("a") is True
    assert kv.get("a") is None


def test_kv_ttl_lazy_expiry():
    clk = FakeClock()
    kv = KVStore(clock=clk)
    kv.put("a", 1, ttl=10)
    assert kv.get("a") == 1
    clk.advance(11)
    assert kv.get("a") is None          # lazily expired on read
    assert "a" not in kv._data          # and physically removed


def test_kv_capacity_eviction_lru():
    kv = KVStore(capacity=2)
    kv.put("a", 1)
    kv.put("b", 2)
    kv.get("a")                          # touch a -> b is now LRU
    kv.put("c", 3)                       # evicts b
    assert kv.get("a") == 1 and kv.get("c") == 3
    assert kv.get("b") is None


def test_kv_sweep_active_expiry():
    clk = FakeClock()
    kv = KVStore(clock=clk)
    kv.put("a", 1, ttl=5)
    kv.put("b", 2, ttl=50)
    clk.advance(10)
    assert kv.sweep_expired() == 1       # only a expired
    assert "a" not in kv._data and "b" in kv._data


def test_put_if_absent_is_atomic_claim():
    kv = KVStore()
    assert kv.put_if_absent("x", 1) is True
    assert kv.put_if_absent("x", 2) is False     # taken
    assert kv.get("x") == 1


def test_base62_roundtrip():
    for n in [0, 1, 61, 62, 12345, 999_999_999]:
        assert Base62.decode(Base62.encode(n)) == n


def test_shorten_counter_is_collision_free():
    kv = KVStore()
    s = URLShortener(kv, CounterBase62Generator())
    c1 = s.shorten("https://a.com")
    c2 = s.shorten("https://b.com")
    assert c1 != c2
    assert s.resolve(c1) == "https://a.com"
    assert s.resolve(c2) == "https://b.com"


def test_custom_alias_and_collision():
    kv = KVStore()
    s = URLShortener(kv)
    assert s.shorten("https://a.com", custom_alias="promo") == "promo"
    try:
        s.shorten("https://b.com", custom_alias="promo")
        assert False, "expected AliasTakenError"
    except AliasTakenError:
        pass


def test_shortened_url_expiry():
    clk = FakeClock()
    kv = KVStore(clock=clk)
    s = URLShortener(kv)
    code = s.shorten("https://a.com", ttl=30)
    assert s.resolve(code) == "https://a.com"
    clk.advance(31)
    assert s.resolve(code) is None       # expired link


def test_random_generator_retries_on_collision(monkeypatch):
    kv = KVStore()
    s = URLShortener(kv, RandomBase62Generator(length=1), max_collisions=10)
    codes = iter(["A", "A", "B"])        # force a collision then success
    s._idgen.next_id = lambda url: next(codes)
    assert s.shorten("u1") == "A"
    assert s.shorten("u2") == "B"        # "A" taken -> retried to "B"
