# Day 22 — LRU Cache: Design Phase

> Week 4 · Intermediate + Concurrency
> Prerequisites: Days 01–21 (SOLID, Strategy, Composition). Today is **single-threaded** design only. Day 23 adds thread-safety.

---

## Learning Objective

By the end of this lesson you can:

- Derive the data-structure requirements of an LRU cache **from the operations**, not from memorizing "hash map + doubly linked list."
- Explain why `O(1)` `get` **and** `put` forces a specific structural pair.
- Model the cache as a small set of collaborating entities (`Cache`, `Node`, `EvictionPolicy`) with clean responsibilities.
- Justify `OrderedDict` vs. a hand-rolled DLL + HashMap as an engineering trade-off (not a religious one).
- Design for a **pluggable eviction policy** so the same skeleton supports LRU, LFU, FIFO.

---

## Mental Model

An LRU cache is two problems glued together:

1. **"Where is key K?"** — a *membership + lookup* problem. Solved by a hash map: `O(1)` average.
2. **"Which key is least recently used?"** — an *ordering by recency* problem. Solved by a structure that lets you (a) move an element to "most recent" in `O(1)`, and (b) pop the "least recent" in `O(1)`.

A plain list gives you ordering but `O(n)` reordering. A hash map gives you lookup but no order. **Neither alone is enough.** The doubly linked list is the missing piece: it makes "unlink this node and move it to the front" an `O(1)` pointer surgery — but only if you can *find* the node in `O(1)`, which is exactly what the hash map provides.

So the canonical answer is a **symbiosis**: hash map `key -> node`, doubly linked list ordered by recency. The map answers "where", the list answers "when".

---

## Why This Matters

- **It is the most common cache question in interviews**, and interviewers use it to test whether you *derive* structure or *recite* it. Reciting "hashmap + DLL" gets you a 5/10. Deriving it from the `O(1)` constraint gets you a 8/10.
- **Every real system caches.** CPU caches, DB buffer pools, CDN edges, `functools.lru_cache`, Redis eviction, browser caches. The recency-ordering problem recurs everywhere.
- It is a clean vehicle to practice **capacity as an invariant** and **eviction as a policy** — two ideas that generalize far beyond caching.
- It sets up Day 23: the moment two threads touch this structure, the pointer surgery becomes a **race condition**. Understanding the single-threaded design deeply is the only way to reason about the concurrent one.

---

## Concept

### The operations define the contract

```
get(key)      -> value or MISS. On hit, key becomes most-recently-used.
put(key, val) -> insert/update. Key becomes most-recently-used.
                 If over capacity, evict the least-recently-used key.
```

Two subtle points senior candidates get right and juniors miss:

- **`get` is a mutation.** A cache hit changes recency order. This is why a "read" cannot be treated as a pure read — it writes to the ordering structure. (This bites us hard on Day 23.)
- **`put` on an existing key is an update + promotion**, not an insert. It must not double-count capacity.

### Why `O(1)` forces the DLL

To keep recency order we need, on every access:
- **Detach** a node from its current position — needs pointers to *both* neighbors → doubly linked.
- **Attach** it at the "most recent" end.
- On eviction, remove from the "least recent" end.

A singly linked list can't detach in `O(1)` (you'd need the predecessor). An array can't shift in `O(1)`. A DLL with head/tail sentinels does all three in constant time.

### The sentinel trick

Use two dummy nodes — `head` (most-recent side) and `tail` (least-recent side) — that always exist. Real nodes live between them. This eliminates all `if node is None` edge cases at the boundaries. Insertion is always "between head and head.next"; eviction is always "the node at tail.prev."

### Entities

| Entity | Responsibility | Not responsible for |
|---|---|---|
| `Node` | Hold `key`, `value`, `prev`, `next` pointers | Knowing about capacity or the map |
| `Cache` | Public `get`/`put`, own the map + list, enforce capacity | *How* to choose a victim |
| `EvictionPolicy` | Decide *which* node to evict / how recency is tracked | Storing values |

Splitting `EvictionPolicy` out is the design move that turns "an LRU cache" into "a cache that can be LRU, LFU, or FIFO." Whether you go that far is a trade-off (see Design Decisions).

### `OrderedDict` — the batteries-included option

CPython's `collections.OrderedDict` *is* a hash map + doubly linked list under the hood. It exposes:
- `move_to_end(key)` — `O(1)` recency promotion.
- `popitem(last=False)` — `O(1)` eviction of the oldest.

So a production LRU in Python is ~15 lines on top of `OrderedDict`. The hand-rolled version exists to prove you understand the machinery — interviewers often ask for it explicitly ("don't use OrderedDict").

---

## Guided Reasoning

Answer these **before** opening the solution. Write your answers in chat or in `exercises/day22.md`.

1. **Derive, don't recite.** Starting only from "`get` and `put` must be `O(1)` and I must know the least-recently-used item," walk step by step to the hash-map-plus-DLL structure. Where exactly does a single hash map fail? Where does a single list fail?

2. Why must the linked list be **doubly** linked and not singly linked? Give the specific operation that becomes `O(n)` with a singly linked list.

3. `get` on a hit changes state. Name the two structures that get mutated on a single `get` hit. Why does this matter for the "reads are cheap" assumption?

4. What is the **capacity invariant** of the cache? State it as a single sentence that must be true before and after every public operation.

5. `put(key, val)` where `key` already exists: enumerate every step. How many nodes are created? Does capacity change? What breaks if you naively "insert then evict"?

6. Should `EvictionPolicy` be a separate object, or is that over-engineering for LRU alone? Argue both sides. What single future requirement would make the split clearly worth it?

7. `OrderedDict` already does everything. When would you *still* hand-roll the DLL in real production code (not an interview)? Think about language, dependencies, and instrumentation hooks.

8. Sketch the sequence of pointer updates for a `put` that triggers an eviction. In what order must you update the map vs. the list so you never leave a dangling reference?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Node {
        +key: KeyT
        +value: ValueT
        +prev: Node
        +next: Node
    }

    class EvictionPolicy {
        <<interface>>
        +on_access(node) void
        +on_insert(node) void
        +evict_candidate() Node
    }

    class LRUEvictionPolicy {
        -head: Node
        -tail: Node
        +on_access(node) void
        +on_insert(node) void
        +evict_candidate() Node
        -_remove(node) void
        -_add_front(node) void
    }

    class Cache {
        -capacity: int
        -map: dict~KeyT, Node~
        -policy: EvictionPolicy
        +get(key) Optional~ValueT~
        +put(key, value) void
        +__len__() int
    }

    Cache o-- "1" EvictionPolicy : delegates ordering
    Cache "1" *-- "many" Node : owns via map
    EvictionPolicy <|.. LRUEvictionPolicy
    LRUEvictionPolicy "1" *-- "many" Node : links
```

Key relationships:
- `Cache` **owns** the `Node`s (they live in its map) and **delegates** recency ordering to an `EvictionPolicy`.
- `LRUEvictionPolicy` **references** the same `Node`s to maintain the linked list. Ownership is the map; the list is a *view* over those nodes.

### Interaction Modeling (Mermaid sequence)

**Flow 1 — `get` HIT**

```mermaid
sequenceDiagram
    participant C as Client
    participant Ca as Cache
    participant M as map
    participant P as LRUEvictionPolicy

    C->>Ca: get(K)
    Ca->>M: lookup K
    M-->>Ca: node
    Ca->>P: on_access(node)
    P->>P: _remove(node); _add_front(node)
    Ca-->>C: node.value
```

**Flow 2 — `get` MISS**

```mermaid
sequenceDiagram
    participant C as Client
    participant Ca as Cache
    participant M as map

    C->>Ca: get(K)
    Ca->>M: lookup K
    M-->>Ca: KeyError / None
    Ca-->>C: None (MISS)
```

**Flow 3 — `put` with EVICTION**

```mermaid
sequenceDiagram
    participant C as Client
    participant Ca as Cache
    participant M as map
    participant P as LRUEvictionPolicy

    C->>Ca: put(K, V)
    Ca->>M: K in map?
    M-->>Ca: no
    alt at capacity
        Ca->>P: evict_candidate()
        P-->>Ca: victim (tail.prev)
        Ca->>P: on_access is skipped; unlink victim
        Ca->>M: del map[victim.key]
    end
    Ca->>Ca: node = Node(K, V)
    Ca->>M: map[K] = node
    Ca->>P: on_insert(node)  %% add to front
    Ca-->>C: ok
```

### Design Decisions

1. **Sentinel head/tail nodes.** Eliminates null checks. The list is never empty structurally — it always has the two dummies.

2. **`EvictionPolicy` as a Strategy.** For *LRU alone* this is arguably over-engineering (YAGNI). We include it because (a) the interview prompt asks for `EvictionPolicy` as an entity, and (b) it cleanly demonstrates the seam. The honest senior answer: *"For a single policy I'd inline the DLL into the cache; I'd extract the policy the moment a second policy (LFU) is required."* We show the extracted version so the seam is explicit.

3. **Map owns nodes, policy links them.** Single source of truth for existence is the map. The list is derived state. This matters on Day 23 — both must be mutated atomically.

4. **`get` returns `Optional[V]`, not raising.** A miss is normal control flow, not exceptional. (A `Sentinel MISS` object is an alternative if `None` is a legal value.)

5. **Capacity checked on insert of a *new* key only.** Updating an existing key never evicts.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Dict, Generic, Optional, TypeVar

K = TypeVar("K")
V = TypeVar("V")


class Node(Generic[K, V]):
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key: Optional[K] = None, value: Optional[V] = None) -> None:
        self.key = key
        self.value = value
        self.prev: Optional[Node[K, V]] = None
        self.next: Optional[Node[K, V]] = None


class EvictionPolicy(ABC, Generic[K, V]):
    """Decides recency/order. Does NOT store values."""

    @abstractmethod
    def on_access(self, node: Node[K, V]) -> None:
        """Called on get-hit and on update of existing key."""

    @abstractmethod
    def on_insert(self, node: Node[K, V]) -> None:
        """Called when a brand-new node enters the cache."""

    @abstractmethod
    def evict_candidate(self) -> Node[K, V]:
        """Return (and unlink) the node that should be evicted."""


class LRUEvictionPolicy(EvictionPolicy[K, V]):
    """Doubly linked list with sentinels. head=MRU side, tail=LRU side."""

    def __init__(self) -> None:
        self._head: Node[K, V] = Node()  # sentinel
        self._tail: Node[K, V] = Node()  # sentinel
        self._head.next = self._tail
        self._tail.prev = self._head

    def _remove(self, node: Node[K, V]) -> None:
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add_front(self, node: Node[K, V]) -> None:
        first = self._head.next
        node.prev = self._head
        node.next = first
        self._head.next = node
        first.prev = node

    def on_access(self, node: Node[K, V]) -> None:
        self._remove(node)
        self._add_front(node)

    def on_insert(self, node: Node[K, V]) -> None:
        self._add_front(node)

    def evict_candidate(self) -> Node[K, V]:
        victim = self._tail.prev
        if victim is self._head:
            raise RuntimeError("evict_candidate called on empty cache")
        self._remove(victim)
        return victim


class Cache(Generic[K, V]):
    def __init__(self, capacity: int, policy: Optional[EvictionPolicy[K, V]] = None) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._capacity = capacity
        self._map: Dict[K, Node[K, V]] = {}
        self._policy: EvictionPolicy[K, V] = policy or LRUEvictionPolicy()

    def get(self, key: K) -> Optional[V]:
        node = self._map.get(key)
        if node is None:
            return None
        self._policy.on_access(node)  # get is a MUTATION
        return node.value

    def put(self, key: K, value: V) -> None:
        node = self._map.get(key)
        if node is not None:                # update path — no capacity change
            node.value = value
            self._policy.on_access(node)
            return
        if len(self._map) >= self._capacity:  # evict path
            victim = self._policy.evict_candidate()
            del self._map[victim.key]
        node = Node(key, value)             # insert path
        self._map[key] = node
        self._policy.on_insert(node)

    def __len__(self) -> int:
        return len(self._map)

    def __contains__(self, key: K) -> bool:
        return key in self._map
```

**The production-simple version (for contrast):**

```python
from collections import OrderedDict
from typing import Optional, TypeVar, Generic

K = TypeVar("K"); V = TypeVar("V")

class SimpleLRU(Generic[K, V]):
    def __init__(self, capacity: int) -> None:
        self._cap = capacity
        self._od: "OrderedDict[K, V]" = OrderedDict()

    def get(self, key: K) -> Optional[V]:
        if key not in self._od:
            return None
        self._od.move_to_end(key)          # O(1) promote
        return self._od[key]

    def put(self, key: K, value: V) -> None:
        if key in self._od:
            self._od.move_to_end(key)
        self._od[key] = value
        if len(self._od) > self._cap:
            self._od.popitem(last=False)   # O(1) evict oldest
```

### Code Walkthrough

- **`Node.__slots__`** — avoids per-instance `__dict__`, cutting memory. In a cache with millions of entries this is a real win.
- **Sentinels** (`_head`, `_tail`) mean `_remove`/`_add_front` never test for `None`. `node.prev` and `node.next` are always valid because real nodes are always sandwiched between sentinels.
- **`get` calls `on_access`** — this is the "read is a write" reality made explicit.
- **`put` has three code paths**: *update* (existing key, no capacity effect), *evict* (full + new key), *insert*. The order in the evict path — unlink victim, delete from map, *then* insert new — guarantees no dangling map entry points at an unlinked node.
- **`victim.key`** is why `Node` stores its key: on eviction we hold a node but must delete a *map* entry, so the node must know its own key.

### Senior Discussion

- **"Why store the key in the node?"** Because eviction starts from the list (the victim node) but must delete from the map. Without `node.key`, you'd have no way back to the map key → the whole thing degrades to `O(n)`.
- **Thread-safety is deferred, not ignored.** Note out loud: "This is single-threaded. `get` mutates the list, so under concurrency two `get`s can corrupt the pointers. Day 23 handles that with a lock; a naive reader-writer lock is *wrong* here because reads mutate."
- **`OrderedDict` vs hand-rolled**: In Python, ship `OrderedDict`. Hand-roll only when (a) the interviewer forbids it, (b) you need custom instrumentation (hit/miss counters per node, TTL), or (c) you're porting the algorithm to a language without an ordered dict.
- **TTL / expiry** is a common follow-up. It composes: add `expires_at` to `Node`, check on `get`, treat expired as MISS + lazy-evict.
- **Capacity as an invariant** — say it explicitly: *"`len(map) <= capacity` holds before and after every public call, and `map` and the DLL always contain exactly the same set of nodes."*

### Refactoring Exercise

1. **Add an LFU policy.** Implement `LFUEvictionPolicy(EvictionPolicy)` using a frequency-bucketed structure so `evict_candidate` is still `O(1)`. Verify `Cache` needs **zero** changes — that's the payoff of the Strategy seam.
2. **Add metrics.** Wrap `Cache` in a decorator that counts hits/misses and exposes `hit_rate()`, without modifying `Cache`.
3. **Collapse to `OrderedDict`.** Reimplement `LRUEvictionPolicy`'s behavior using `OrderedDict` internally while keeping the `EvictionPolicy` interface. Compare line count and readability.
4. **Add TTL.** Give each entry an expiry; expired reads count as misses.

### Interview Questions

1. Derive the data structure from the `O(1)` requirement without naming it first.
2. Why doubly and not singly linked? Which operation degrades?
3. Why is `get` not a pure read? What does it mutate?
4. Walk the pointer updates for an eviction in exact order. Where could a dangling reference appear?
5. When would you extract `EvictionPolicy` vs. inline the list? What's the YAGNI line?
6. How would you add TTL without breaking `O(1)`?
7. `OrderedDict` already does this — when do you still hand-roll it in production?
8. (Bridge to Day 23) Where are the race conditions if two threads call `get` and `put` concurrently?

</details>
