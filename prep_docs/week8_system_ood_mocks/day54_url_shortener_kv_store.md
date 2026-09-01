# Day 54 — URL Shortener + KV Store

> Week 8 · System-Level / Infrastructure OOD
> Two related problems in one lesson. The URL shortener *is* a KV store with an encoding front end, so we build the store first, then layer shortening on top. This mirrors how you'd factor it in a real interview.

---

## Learning Objective

By the end of this lesson you can:

- Design a **thread-safe KV store** with `get`/`put`/`delete`, **TTL expiry**, and **capacity eviction** (reusing the Day 22/23 LRU).
- Separate the **storage engine** from **expiry policy** from **eviction policy** — three axes, three responsibilities.
- Design a **URL shortener**: base62 **encoding**, **collision handling**, **custom aliases**, and **expiry**, built *on top of* the KV store.
- Reason about **ID generation** (counter vs hash vs random) and the collision/coordination trade-offs of each.
- Defend the single-node design's boundary against a distributed shortener (ID ranges, cache + DB).

---

## Mental Model

Strip away the branding and a URL shortener is: **`put(short_code, long_url)` then `get(short_code) -> long_url`** — a KV store. The *only* extra parts are (1) how you mint the `short_code` and (2) expiry. So the clean factoring is:

```
URLShortener  ── uses ──▶  KVStore  ── uses ──▶  EvictionPolicy (LRU)
       │                        │
   IdGenerator            ExpiryPolicy (TTL)
   (base62 codes)
```

For the **KV store**, the mental model is three orthogonal decisions layered over a dict:
1. **Storage** — a hash map from key to an *entry* (value + metadata). O(1) point ops.
2. **Expiry** — each entry may carry an `expires_at`. Two strategies: **lazy** (check on read, evict if stale) and **active** (a background sweeper). Real stores do both.
3. **Eviction** — when at capacity, drop something. Reuse LRU from Week 4. Note the subtle interaction: expiry and LRU are *different* reasons to remove an entry.

For **ID generation**, the design choice is the whole game:
- **Counter → base62**: dense, short, sequential — but predictable and needs a coordinated counter.
- **Hash(long_url) → base62 prefix**: deterministic dedup — but collisions must be handled.
- **Random base62**: unpredictable, no coordination — but must check-and-retry on collision.

---

## Why This Matters

- "Design a URL shortener" and "design a KV store / cache" are two of the most-asked infrastructure prompts. Seeing that one *contains* the other is a strong factoring signal.
- It forces the discipline of **layering**: don't reimplement storage inside the shortener; compose. Interviewers reward candidates who reuse the KV abstraction.
- **TTL + eviction interacting** is a genuinely subtle area (a key can be logically expired but not yet physically removed; eviction must not resurrect it). Getting this right is senior-level.
- ID generation surfaces the **coordination vs collision** trade-off that recurs in every distributed system.

---

## Concept

### Step 1 — Requirements

**KV Store (functional):** `put(key, value, ttl=None)`, `get(key) -> Optional[value]`, `delete(key)`, `__contains__`. Optional bounded capacity with eviction. TTL per key.

**KV Store (non-functional):** thread-safe; O(1) point ops; bounded memory (eviction); pluggable persistence (a port, not an implementation).

**URL Shortener (functional):** `shorten(long_url, custom_alias=None, ttl=None) -> short_code`; `resolve(short_code) -> Optional[long_url]`; custom aliases; expiry; (optional) idempotent shorten (same URL → same code).

**URL Shortener (non-functional):** short codes (6–8 base62 chars); collision-free; high read:write ratio (reads dominate → cache-friendly).

**Boundary:** distributed ID allocation, global uniqueness across nodes, analytics/click-tracking, and durable storage are out of scope but seams are provided.

### Step 2 — KV entities

- **`Entry`** — `value`, `expires_at: Optional[float]`, plus whatever the eviction policy needs (handled by the policy, not the entry).
- **`ExpiryPolicy`** — decides `is_expired(entry, now)`. TTL policy compares `now >= expires_at`.
- **`EvictionPolicy`** (reused from Week 4) — `on_access`, `on_insert`, `evict_candidate`. LRU implementation.
- **`KVStore`** — composes storage dict + expiry + eviction + a lock. Owns the get/put/delete logic including **lazy expiry on read**.
- **`Persistence`** (port) — optional `load`/`save`; default is in-memory no-op.

### Step 3 — Lazy vs active expiry

- **Lazy:** on `get`, if the entry is expired, delete it and return `None`. Cheap, but memory holds expired entries until they're next accessed.
- **Active:** a background sweeper periodically scans (or samples) and removes expired entries. Bounds memory but costs CPU/locking.

Production (Redis) does **both**: lazy on access + sampled active expiry. We implement lazy and provide an active sweep method.

### Step 4 — Eviction vs expiry interaction

Two different removal reasons:
- **Expired** — logically gone; `get` must return `None` even if physically present.
- **Evicted** — removed to make room; LRU picks the victim.

Invariant: an expired entry must never be returned, and eviction must be consistent with the storage map (map and LRU list agree). This is exactly the Day 23 invariant plus an expiry check on the read path.

### Step 5 — URL shortener design

- **`IdGenerator`** (Strategy): `next_id(long_url) -> str`. Implementations:
  - `CounterBase62Generator` — atomic counter, encode to base62.
  - `RandomBase62Generator` — random N-char code, shortener retries on collision.
- **`Base62`** codec — encode int → string over `[0-9A-Za-z]`.
- **`URLShortener`** — holds a `KVStore` (code → long_url) and the `IdGenerator`. `shorten` mints a code (handling custom alias + collision), stores with optional TTL; `resolve` is a `KVStore.get`.

**Collision handling:** custom alias must be unique (reject if taken). Random generator: generate, check `contains`, retry with a bounded loop (and lengthen the code after K failures). Counter generator: collisions impossible if the counter is the source of truth.

### Step 6 — Concurrency

- **KVStore** — single `Lock` around get/put/delete (get mutates: LRU on_access + lazy expiry delete). Same "reads are writes" lesson as Day 23; shard for scale.
- **Shortener** — `shorten` is check-then-act (alias free? then claim). Must be atomic: check-and-claim under the store's lock, or a store-level `put_if_absent`. The counter must be atomic.

---

## Guided Reasoning

Answer before opening the solution.

1. Argue that a URL shortener *is* a KV store plus two concerns. Name the two concerns and why layering beats one monolithic class.
2. TTL expiry: lazy vs active. For a store with 90% of keys expiring in 60s but rarely read again, which strategy bounds memory, and what does the other waste?
3. On the KV `get` path, an entry is present but expired. Walk the exact steps `get` performs and what it returns. Why must `get` be a *writer* here?
4. Expiry and LRU both remove entries. Give a scenario where they'd pick *different* victims, and state the invariant that keeps map and LRU list consistent.
5. Base62 vs base64 for short codes — why base62 (what two characters do you drop and why)? How many codes does 7 chars give?
6. Counter → base62 vs random → base62: compare on (a) code length, (b) predictability/security, (c) collision handling, (d) coordination needed across nodes.
7. Two users request the same long URL. Should they get the same code? Argue both sides (dedup vs privacy) and say what the design must add for dedup.
8. `shorten` with a custom alias is a check-then-act (is it taken? then claim). Give the race for two users claiming the same alias and the fix.
9. Random generator hits a collision. Design the retry loop. When do you lengthen the code, and why is an unbounded retry a bug?
10. Sketch the distributed shortener. How do you generate globally-unique codes without a single-counter bottleneck? What is the read path with a cache in front of a DB?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Entry {
        +value: Any
        +expires_at: Optional~float~
    }
    class ExpiryPolicy {
        <<protocol>>
        +is_expired(entry, now) bool
    }
    class TTLExpiry
    class EvictionPolicy {
        <<protocol>>
        +on_access(key) None
        +on_insert(key) None
        +evict_candidate() str
    }
    class LRUEviction
    class Persistence {
        <<protocol>>
        +load(key) Optional~Entry~
        +save(key, entry) None
    }
    class KVStore {
        -data: dict~str, Entry~
        -expiry: ExpiryPolicy
        -eviction: EvictionPolicy
        -capacity: int
        -lock: Lock
        +get(key) Optional~Any~
        +put(key, value, ttl) None
        +put_if_absent(key, value, ttl) bool
        +delete(key) bool
        +sweep_expired() int
    }
    class Base62 {
        +encode(n)$ str
        +decode(s)$ int
    }
    class IdGenerator {
        <<protocol>>
        +next_id(long_url) str
    }
    class CounterBase62Generator
    class RandomBase62Generator
    class URLShortener {
        -store: KVStore
        -idgen: IdGenerator
        +shorten(long_url, alias, ttl) str
        +resolve(code) Optional~str~
    }

    ExpiryPolicy <|.. TTLExpiry
    EvictionPolicy <|.. LRUEviction
    IdGenerator <|.. CounterBase62Generator
    IdGenerator <|.. RandomBase62Generator
    KVStore o-- ExpiryPolicy
    KVStore o-- EvictionPolicy
    KVStore o-- Persistence
    KVStore o-- "N" Entry
    URLShortener o-- KVStore
    URLShortener o-- IdGenerator
    CounterBase62Generator ..> Base62
```

### Interaction Modeling (Mermaid sequence)

**`shorten(url, custom_alias)` — atomic check-and-claim:**

```mermaid
sequenceDiagram
    participant U as User
    participant S as URLShortener
    participant KV as KVStore

    U->>S: shorten(url, alias="promo")
    alt custom alias
        S->>KV: put_if_absent("promo", url, ttl)
        alt claimed
            KV-->>S: True
            S-->>U: "promo"
        else taken
            KV-->>S: False
            S-->>U: AliasTakenError
        end
    else generated
        loop until unique (bounded)
            S->>S: code = idgen.next_id(url)
            S->>KV: put_if_absent(code, url, ttl)
            KV-->>S: True/False
        end
        S-->>U: code
    end
```

**`get` with lazy expiry (get is a writer):**

```mermaid
sequenceDiagram
    participant C as Client
    participant KV as KVStore
    participant E as ExpiryPolicy
    C->>KV: get("k")
    KV->>KV: lock
    KV->>KV: entry = data.get("k")
    alt missing
        KV-->>C: None
    else present
        KV->>E: is_expired(entry, now)?
        alt expired
            KV->>KV: del data["k"]; eviction forget  %% get MUTATES
            KV-->>C: None
        else live
            KV->>KV: eviction.on_access("k")          %% LRU touch = mutation
            KV-->>C: entry.value
        end
    end
    KV->>KV: unlock
```

### Design Decisions

1. **Layering: `URLShortener` composes `KVStore`.** The shortener adds only encoding + collision handling; storage/TTL/eviction are the KV store's job. No reimplementation, clean reuse of Week 4 LRU.
2. **Three orthogonal policies in the KV store:** storage dict, `ExpiryPolicy`, `EvictionPolicy`. Each varies independently (TTL vs sliding TTL; LRU vs LFU) without touching the others.
3. **Lazy expiry on read + optional active `sweep_expired()`.** Matches Redis; lazy keeps `get` correct, sweep bounds memory.
4. **`put_if_absent` is the atomic primitive** the shortener needs for alias claiming and collision-safe insert. It closes the check-then-act race inside the store's lock.
5. **`IdGenerator` is a Strategy.** Counter (dense, needs coordination) vs random (no coordination, needs retry) are swappable. `Base62` is a pure codec.
6. **`Persistence` is a port**, defaulting to in-memory. Durable backends implement the protocol without changing `KVStore` logic.

### Python Implementation

```python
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
```

### Tests

```python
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
```

### Code Walkthrough

- **`URLShortener` holds a `KVStore` and never touches a dict directly** — `resolve` is literally `store.get(code)`. This is the layering payoff: TTL, eviction, and thread-safety are inherited from the store, so `test_shortened_url_expiry` works with zero extra shortener code.
- **`get` is a writer.** It does lazy expiry (delete on stale read) and LRU `on_access` — both mutate — so it holds the same lock as `put`. `test_kv_ttl_lazy_expiry` asserts the entry is *physically* removed after an expired read, and `test_kv_capacity_eviction_lru` proves the recency touch works.
- **`put_if_absent` is the atomic claim primitive.** The shortener uses it for both custom aliases and generated codes, so the "is it taken? then claim it" check-then-act happens entirely under the store's lock — no race between two users claiming `promo` (`test_put_if_absent_is_atomic_claim`, `test_custom_alias_and_collision`).
- **`_remove` always forgets from the eviction policy too**, keeping the map and LRU order consistent — the Day 23 invariant, now with expiry as a second removal reason.
- **`sweep_expired`** is the active-expiry complement to lazy expiry — `test_kv_sweep_active_expiry` shows it removes only the stale key.
- **Counter generator is collision-free** because the atomic counter is the single source of truth (`test_shorten_counter_is_collision_free`); the **random generator retries** via `put_if_absent` returning `False`, with a bounded loop that raises rather than spinning forever (`test_random_generator_retries_on_collision`).

### Senior Discussion

- **A shortener is a KV store + encoding + expiry.** The strongest signal in this problem is *not* rebuilding storage inside the shortener. Compose. The shortener owns only code minting and collision policy.
- **Lazy vs active expiry.** Lazy alone leaks memory for write-once-never-read keys; active alone wastes CPU scanning live keys. Redis does both (lazy on access + random sampling). I expose `sweep_expired` so a background thread can sample; the read path stays correct via lazy expiry regardless.
- **Base62 not base64:** base64 includes `+` and `/` (and `=` padding) which are unsafe/ambiguous in URLs. Base62 (`0-9A-Za-z`) is URL-safe. 7 chars = 62⁷ ≈ 3.5 trillion codes — plenty.
- **Counter vs random.** Counter → base62 gives the shortest codes and zero collisions, but the counter is a coordination point (single-node atomic; distributed needs ID ranges/Snowflake). It's also *predictable* (enumerable), which can leak volume and enable scraping. Random is unpredictable and coordination-free but needs collision retry and slightly longer codes. Choose per requirement: predictability tolerance vs coordination cost.
- **Dedup same URL → same code?** Pro: saves space, idempotent. Con: leaks that two users shortened the same link, and breaks per-link TTL/analytics. If you want dedup, add a reverse index `long_url -> code` and check it first — but document the privacy trade-off.
- **Concurrency.** The KV store is the Day 23 lesson again: `get` mutates (LRU + lazy expiry) so it's a writer; single lock is correct, shard for scale. The shortener's only race is claim-a-code, solved by `put_if_absent`.
- **Distributed seam.** Reads dominate (100:1+), so put a cache (this KVStore) in front of a durable DB via the `Persistence` port. Generate globally-unique codes with per-node counter ranges (each node hands out a block of IDs) or Snowflake-style IDs — avoiding a single global counter bottleneck while staying collision-free.

### Refactoring Exercise

1. **Sliding TTL.** Add an `ExpiryPolicy` that refreshes `expires_at` on each `get` (session-style). Prove only a new policy class is needed.
2. **LFU eviction.** Swap `LRUEviction` for an `LFUEviction` implementing the same `EvictionPolicy`. `KVStore` must not change.
3. **Durable persistence.** Implement a `FilePersistence` (or SQLite) behind the `Persistence` port; make `KVStore` write-through on `put` and load-on-miss in `get`. What new failure modes appear?
4. **Distributed IDs.** Implement a `RangeCounterGenerator` that leases blocks of IDs from a coordinator so multiple shortener nodes never collide. Keep the `IdGenerator` protocol unchanged.

### Interview Questions

1. Show that a URL shortener is a KV store plus two concerns. Why layer instead of one class?
2. Lazy vs active expiry — which bounds memory for write-once-never-read keys? What does each waste?
3. Walk `get` on a present-but-expired entry. Why is `get` a writer?
4. Give a case where expiry and LRU pick different victims. State the map/LRU consistency invariant.
5. Why base62 over base64? How many codes does 7 chars give?
6. Counter vs random ID generation: compare length, predictability, collisions, coordination.
7. Should the same URL map to the same code? Argue both sides; what does dedup require?
8. Two users claim the same custom alias — the race and how `put_if_absent` fixes it.
9. Design the random-generator retry loop. When to lengthen the code? Why is unbounded retry a bug?
10. Sketch the distributed shortener: unique-code generation without a single counter, and the cached read path.

</details>
