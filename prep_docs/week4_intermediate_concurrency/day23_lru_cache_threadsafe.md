# Day 23 — LRU Cache: Thread-Safety

> Week 4 · Intermediate + Concurrency
> Prerequisite: **Day 22** (single-threaded LRU design). We take that exact design and make it safe under concurrency.

---

## Learning Objective

By the end of this lesson you can:

- Identify **shared mutable state** in the Day 22 cache and name the exact interleavings that corrupt it.
- State the cache's **invariants** and show which concurrent interleavings violate them.
- Add correct synchronization with `threading.Lock` and explain why `get` — a "read" — **must** hold the write lock.
- Reason precisely about **readers-writer locks** and explain why the naive RW lock is *wrong* for LRU.
- Quantify the **performance trade-offs** (lock contention, sharding, per-shard locks) and choose deliberately.
- Write **concurrent tests** that actually exercise the race (not just happy-path single-thread tests).

---

## Mental Model

Concurrency doesn't add features — it adds **interleavings**. The single-threaded cache is correct because operations run start-to-finish with no interruption. The concurrent cache faces a hostile scheduler that can pause any thread *between any two bytecode operations* and run another thread on the same data.

Think of the DLL pointer surgery in `on_access` — remove then re-add-front — as four pointer writes. If thread A is paused after write #2 and thread B runs the full surgery on an overlapping node set, the list is left with pointers that lie: `a.next` says B, but `b.prev` says something else. The list is now a corrupt graph. No exception fires. The corruption surfaces *later*, somewhere unrelated, as a lost entry or an infinite loop on traversal.

**Locking is the tool that collapses "many interleavings" back down to "one at a time" for a critical section.** The design question is: how big is that section, and can readers and writers share it?

---

## Why This Matters

- A cache is, by definition, **shared across threads** — that's the whole point of a cache. An LRU cache that isn't thread-safe is a latent production incident.
- This is the cleanest possible example of the **"reads are not free"** trap. LRU is the canonical case where a reader-writer lock — the "obvious" optimization — is *incorrect*, because `get` mutates the recency list.
- Interviewers use "now make it thread-safe" as the follow-up to *every* data-structure question. Nailing the invariants + minimal critical section + honest trade-off discussion is a strong senior signal.
- It teaches the discipline you'll reuse all week: **single-threaded first → shared state → races → invariants → synchronization → performance.**

---

## Concept

### Step 1 — What is shared mutable state?

In the Day 22 `Cache`:
- `self._map: Dict[K, Node]` — mutated by `put` (insert/evict) and read by both.
- The **doubly linked list** inside `LRUEvictionPolicy` (`_head`, `_tail`, and every node's `prev`/`next`) — mutated by `on_access`, `on_insert`, `evict_candidate`.
- `len(self._map)` — read for the capacity check, then mutated. This is a **check-then-act**.

Every one of these is touched by `get` *and* `put`. There is no read-only path.

### Step 2 — Races

**Race A — corrupt list via concurrent `get`.** Two threads `get` two different keys. Both call `on_access` → both run `_remove` + `_add_front`. The four-pointer surgeries interleave; the list becomes an inconsistent graph. Nodes get lost or loop.

**Race B — capacity check-then-act.** Two threads `put` new keys when `len == capacity - 1`. Both read `len` as `capacity - 1`, both decide "no eviction needed," both insert. Now `len == capacity + 1` — the **capacity invariant is violated**.

**Race C — lost update / torn state.** Thread A updates key K's value; thread B evicts K concurrently. A writes `node.value`, B unlinks `node` and deletes `map[K]`. Result: A's node is orphaned, or the map and list disagree about K's existence.

**Race D — map/list divergence.** The map and DLL must always hold the *same set of nodes*. Any interleaving that updates one before the other leaves a window where a lookup finds a node that's been unlinked (or vice-versa).

### Step 3 — Invariants (the contract locking must preserve)

1. `len(map) <= capacity` — before and after every public call.
2. `map` and the DLL contain **exactly the same set of real nodes**.
3. The DLL is a valid doubly linked list: for every real node `n`, `n.prev.next is n` and `n.next.prev is n`.
4. `get` on a present key promotes it to MRU **atomically** with the lookup.

### Step 4 — Synchronization

The minimal correct answer: **one `Lock`, held for the entire body of `get` and `put`.** Because `get` mutates the list, both are writers. There is no lock-free read path.

```python
with self._lock:
    ... entire operation ...
```

`Lock` (not `RLock`) suffices *if* no public method calls another public method while holding the lock. Our `get`/`put` don't re-enter, so plain `Lock` is correct and slightly cheaper. Use `RLock` only if you refactor so that, e.g., `put` calls `self.get()` internally.

### Step 5 — Readers-writer lock: why the "obvious" optimization is wrong

A reader-writer lock lets many readers proceed concurrently and only serializes writers. It's a huge win **when reads don't mutate**. For LRU, `get` mutates the recency list — so a `get` is a **writer**, not a reader. Treating `get` as a reader (acquiring only a shared read lock) reintroduces Race A.

Two escape hatches senior candidates mention:
- **Approximate LRU** (a la Redis): don't reorder on every read. Track access with a cheap timestamp/counter and reorder lazily or sample-evict. Now `get` really *is* a read → RW lock or even lock-free reads become valid. You trade exact-LRU semantics for read concurrency.
- **Sharding**: partition keys across N independent caches, each with its own lock. Cuts contention ~N× with no semantic change. This is the pragmatic production answer.

### Step 6 — Performance trade-offs

| Strategy | Read concurrency | Correctness | Notes |
|---|---|---|---|
| Single `Lock` around everything | None | Exact LRU | Simplest, correct. Lock is the bottleneck. |
| RW lock, `get` as reader | High | **WRONG** for exact LRU | Corrupts recency list. |
| RW lock + approximate LRU | High | Approximate | Redis-style; reorder lazily. |
| Sharded (N locks) | ~N× | Exact per-shard | Best pragmatic win; LRU is per-shard, not global. |

**GIL caveat (Python-specific):** the GIL serializes bytecode, so pure-Python critical sections can't run *truly* in parallel anyway — but the GIL is released between bytecodes and on I/O, so you **still get preemption mid-operation** and therefore still need explicit locks. The GIL does *not* make your code thread-safe.

---

## Guided Reasoning

Answer before opening the solution.

1. List every piece of shared mutable state in the Day 22 design. For each, name which public methods write it.
2. Construct a precise interleaving of two `get` calls that corrupts the doubly linked list. Show it as an ordered sequence of pointer writes from both threads.
3. The capacity check is a **check-then-act**. Write the interleaving that produces `len == capacity + 1`.
4. State the four invariants of the cache. For each race you found, say which invariant it breaks.
5. Why can't `get` take only a *shared read* lock? Answer in one sentence, then propose a design change that would make a shared read lock valid.
6. `Lock` vs `RLock`: which does this design need, and under exactly what refactor would the answer change?
7. You have a 32-core box and a global `Lock` is the bottleneck. Give two designs that increase throughput and state what each costs (semantics or memory).
8. Does the GIL make the cache thread-safe? Explain what the GIL does and does not protect.
9. Design a test that reliably *fails* on the unlocked version. Why is asserting on final `len` more reliable than asserting on values?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class ThreadSafeCache {
        -capacity: int
        -map: dict~K, Node~
        -policy: EvictionPolicy
        -lock: threading.Lock
        +get(key) Optional~V~
        +put(key, value) void
        +__len__() int
    }
    class EvictionPolicy {
        <<interface>>
        +on_access(node)
        +on_insert(node)
        +evict_candidate() Node
    }
    class LRUEvictionPolicy
    class ShardedCache {
        -shards: list~ThreadSafeCache~
        +get(key) Optional~V~
        +put(key, value) void
        -_shard_for(key) ThreadSafeCache
    }
    ThreadSafeCache o-- EvictionPolicy
    EvictionPolicy <|.. LRUEvictionPolicy
    ShardedCache o-- "N" ThreadSafeCache : partitions by hash(key)
```

### Interaction Modeling (Mermaid sequence)

**Concurrent `get` + `put`, serialized by the lock:**

```mermaid
sequenceDiagram
    participant T1 as Thread-1 (get K)
    participant T2 as Thread-2 (put K2)
    participant L as Lock
    participant Ca as Cache internals

    T1->>L: acquire()
    Note over T2: T2 blocks on acquire()
    T1->>Ca: lookup + on_access(K)  %% full critical section
    T1->>L: release()
    T2->>L: acquire()  %% now unblocked
    T2->>Ca: capacity check + maybe evict + insert
    T2->>L: release()
```

**The corruption (unlocked) — Race A:**

```mermaid
sequenceDiagram
    participant A as Thread-A on_access(n1)
    participant B as Thread-B on_access(n2)
    A->>A: n1.prev.next = n1.next  (write 1)
    B->>B: n2.prev.next = n2.next  (write 1)
    Note over A,B: scheduler interleaves remaining writes
    A->>A: n1.next.prev = n1.prev  (write 2)
    B->>B: add_front(n2) rewrites head.next
    A->>A: add_front(n1) rewrites head.next  %% clobbers B
    Note over A,B: head.next now points to n1, B's n2 orphaned → invariant 2 & 3 broken
```

### Design Decisions

1. **One `Lock`, whole-method critical sections.** Correct and minimal for exact LRU. Chosen as the baseline.
2. **`Lock` not `RLock`.** No public method re-enters another under the lock. `RLock` only if a future refactor introduces re-entrancy.
3. **No reader-writer lock for exact LRU.** Because `get` mutates. Documented explicitly.
4. **`ShardedCache` for scale.** Composes N independently-locked `ThreadSafeCache`es. LRU semantics become per-shard (acceptable in practice; a global LRU across shards would reintroduce a global lock).
5. **Critical section kept tight** — no I/O, logging, or user callbacks inside the lock. (If a value factory must run, compute it *outside* the lock, then insert under the lock.)

### Python Implementation

```python
from __future__ import annotations
import threading
from typing import Dict, Generic, Optional, TypeVar
# Reuses Node, EvictionPolicy, LRUEvictionPolicy from Day 22.
from day22_lru import Node, EvictionPolicy, LRUEvictionPolicy  # illustrative import

K = TypeVar("K"); V = TypeVar("V")


class ThreadSafeCache(Generic[K, V]):
    def __init__(self, capacity: int, policy: Optional[EvictionPolicy] = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._map: Dict[K, Node] = {}
        self._policy = policy or LRUEvictionPolicy()
        self._lock = threading.Lock()

    def get(self, key: K) -> Optional[V]:
        with self._lock:                    # get is a WRITER: it mutates the list
            node = self._map.get(key)
            if node is None:
                return None
            self._policy.on_access(node)
            return node.value

    def put(self, key: K, value: V) -> None:
        with self._lock:
            node = self._map.get(key)
            if node is not None:            # update: atomic with capacity, no evict
                node.value = value
                self._policy.on_access(node)
                return
            if len(self._map) >= self._capacity:   # check-then-act, now atomic
                victim = self._policy.evict_candidate()
                del self._map[victim.key]
            node = Node(key, value)
            self._map[key] = node
            self._policy.on_insert(node)

    def __len__(self) -> int:
        with self._lock:
            return len(self._map)


class ShardedCache(Generic[K, V]):
    """Reduces contention ~N×. LRU is per-shard, not global."""

    def __init__(self, total_capacity: int, num_shards: int = 16) -> None:
        per = max(1, total_capacity // num_shards)
        self._shards = [ThreadSafeCache(per) for _ in range(num_shards)]
        self._n = num_shards

    def _shard_for(self, key: K) -> ThreadSafeCache:
        return self._shards[hash(key) % self._n]

    def get(self, key: K) -> Optional[V]:
        return self._shard_for(key).get(key)

    def put(self, key: K, value: V) -> None:
        self._shard_for(key).put(key, value)
```

### Concurrent Tests

```python
import threading
import pytest


def test_capacity_invariant_under_concurrency():
    """Without the lock, len can exceed capacity. With it, never."""
    cache = ThreadSafeCache(capacity=50)
    barrier = threading.Barrier(20)

    def worker(base: int):
        barrier.wait()                      # maximize contention
        for i in range(1000):
            cache.put(f"{base}-{i}", i)
            cache.get(f"{base}-{i}")

    threads = [threading.Thread(target=worker, args=(b,)) for b in range(20)]
    for t in threads: t.start()
    for t in threads: t.join()

    # INVARIANT 1: len never exceeds capacity.
    assert len(cache) <= 50


def test_list_not_corrupted_under_concurrency():
    """After hammering, the DLL must still be traversable (no cycle/loss)."""
    cache = ThreadSafeCache(capacity=100)
    barrier = threading.Barrier(16)

    def worker(base):
        barrier.wait()
        for i in range(2000):
            cache.put(i % 100, base)
            cache.get(i % 100)

    ts = [threading.Thread(target=worker, args=(b,)) for b in range(16)]
    for t in ts: t.start()
    for t in ts: t.join()

    # Walk the internal list; a corrupt DLL either loops forever or loses nodes.
    pol = cache._policy
    seen, node, limit = 0, pol._head.next, len(cache) + 5
    while node is not pol._tail:
        seen += 1
        assert seen <= limit, "DLL corrupted: traversal exceeded node count (cycle)"
        node = node.next
    assert seen == len(cache), "DLL/map divergence"


def test_no_lost_writes_single_key():
    cache = ThreadSafeCache(capacity=10)
    def writer(v):
        for _ in range(1000):
            cache.put("k", v)
    ts = [threading.Thread(target=writer, args=(v,)) for v in range(5)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert cache.get("k") in {0, 1, 2, 3, 4}   # some write won; none corrupted


def test_sharded_reduces_to_same_contract():
    cache = ShardedCache(total_capacity=160, num_shards=16)
    def worker(base):
        for i in range(500):
            cache.put(f"{base}-{i}", i)
    ts = [threading.Thread(target=worker, args=(b,)) for b in range(16)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert cache.get("0-499") in (499, None)  # may have been evicted; never corrupt
```

### Code Walkthrough

- **`get` acquires the same lock as `put`.** This is the single most important line. It encodes "reads are writes here."
- **`with self._lock:`** guarantees release even on exception — critical, because a leaked lock deadlocks the whole cache forever.
- **The capacity check-then-act is now atomic** — the `len` read, the eviction decision, and the insert all happen under one lock hold, closing Race B.
- **`test_list_not_corrupted_under_concurrency`** walks the raw DLL with a traversal cap. A corrupt list either exceeds the node count (a cycle) or has fewer nodes than the map (loss). This asserts on *structure*, which is far more sensitive than asserting on returned values.
- **`Barrier`** forces all threads to start their hot loop simultaneously, maximizing the chance of hitting a race window (important — races are timing-dependent; you engineer for them).

### Senior Discussion

- **"Why not a reader-writer lock — reads are more common?"** Because in exact LRU, `get` mutates the recency list, so it *is* a write. An RW lock with `get` as reader reintroduces Race A. To use RW correctly you must switch to **approximate LRU** (reorder lazily/sampled), which changes eviction semantics.
- **GIL:** it serializes bytecode execution but is released between bytecodes and on I/O, so preemption mid-operation still happens → you still need locks. The GIL is not a mutex for your data.
- **Contention:** a single global lock makes the cache a serialization point. On many cores, **shard** by key hash. LRU becomes per-shard; that's almost always fine.
- **Keep I/O out of the critical section.** If a value must be fetched (compute-on-miss), do it outside the lock, then insert under the lock — otherwise the lock is held across latency and throughput collapses. Beware the "thundering herd" (many threads miss the same key and all compute) — mitigate with a per-key in-flight marker.
- **Deadlock:** with a single lock and no re-entrancy there's no deadlock risk. Sharding keeps one lock per operation (never acquire two shard locks together) so it stays deadlock-free.

### Refactoring Exercise

1. **Approximate LRU + RW lock.** Add a `last_access` counter to `Node`, make `get` a true read under a shared lock, and evict by sampling K nodes and dropping the oldest. Measure read throughput vs. exact LRU under a read-heavy load.
2. **Instrument contention.** Add timing around `acquire`; log average lock-wait. Compare single-lock vs. 16-shard under 32 threads.
3. **Compute-on-miss without herding.** Add `get_or_compute(key, factory)` that runs `factory` outside the lock but ensures only one thread computes a missing key at a time.
4. **Property test.** Use `hypothesis` to generate random op sequences across threads and assert the four invariants hold at the end.

### Interview Questions

1. Name every shared mutable field and who writes it.
2. Give a concrete interleaving that corrupts the DLL. Show pointer writes.
3. Why can't `get` use a shared read lock? What design change makes it valid?
4. `Lock` vs `RLock` here — which, and when would that flip?
5. State the four invariants; map each race to the invariant it breaks.
6. Global lock is the bottleneck on 32 cores — two ways to scale, and their costs?
7. Does the GIL make this thread-safe? What does it actually protect?
8. How do you write a test that *reliably* catches the race? Why assert on structure, not values?
9. You must compute values on a miss (DB call). How do you keep that out of the critical section and avoid a thundering herd?

</details>
