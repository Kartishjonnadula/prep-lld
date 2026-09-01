# Day 55 — Final Mock Interview #5 (SCORED)

> Week 8 · System-Level / Infrastructure OOD
> A full **60-minute timed mock**, scored against `MOCK_INTERVIEW_RUBRIC.md`. Prompt: **"Design a Distributed Cache."** This is a system-level OOD — you own the *node-local* object design and must reason crisply about the distribution boundary.

---

## How to run this mock

Set a 60-minute timer. Have someone read the interviewer script, or self-administer by revealing one phase at a time. **Work the phases in order. Do NOT open the model solution until you have completed all phases and self-scored on the 12 axes.**

> **Prompt (interviewer says this, nothing more):**
> *"Design a distributed cache — something like Memcached or Redis used as a look-aside cache in front of a database. Focus on the object design of a cache node, and be ready to discuss how nodes coordinate. Start wherever you like."*

---

## Interviewer Script (60-minute round)

Timings follow the 60-minute variant of the rubric (expanded implementation 22:00–40:00, dedicated concurrency 50:00–55:00, trade-offs 55:00–60:00).

### 0:00–3:00 — Clarification (interviewer stays quiet; reward questions)

Strong candidates ask:
- Look-aside (client reads cache, falls back to DB) or read-through/write-through (cache owns DB access)?
- Single node object design, or the full cluster? *(Interviewer: "Design the node well; we'll discuss the cluster.")*
- Eviction needed? Expected working set vs memory? *(Yes — bounded memory, eviction required.)*
- TTL / expiry? *(Yes.)*
- Consistency expectations on writes? *(Eventual is fine; discuss staleness.)*
- Value sizes, read:write ratio? *(Reads dominate ~10:1; values up to a few KB.)*
- Do we need to survive node restarts (persistence)? *(Optional; note the seam.)*

**Red flag:** jumping straight into a hash-ring diagram without nailing the node's object model.

### 3:00–8:00 — Requirements + Use Cases

Expected functional set:
- `get(key) -> Optional[value]`, `set(key, value, ttl=None)`, `delete(key)`.
- **Bounded memory** with an **eviction policy** (LRU default, pluggable).
- **TTL expiry** (lazy + active sweep).
- **Thread-safe** (many client connections per node).
- **Stats** (hits, misses, evictions) for observability.

Non-functional: low-latency O(1) ops, bounded memory, thread-safety, a clean **cluster seam** (routing/sharding), metrics.

**Curveball is queued for ~35:00 — don't reveal early.**

### 8:00–15:00 — Entities + Responsibilities

Interviewer probes: *"What are the objects on a single node? Who owns eviction? Who owns expiry?"*

Expected:
- `CacheEntry` (value + expires_at).
- `EvictionPolicy` (Strategy: LRU/LFU) — owns recency/frequency.
- `ExpiryPolicy` — decides staleness.
- `CacheNode` — composes storage + policies + lock + stats.
- `Cluster`/`Router` (`ConsistentHashRing`) — maps key → node. *Separate* from the node.

Probe: *"Why is the ring separate from the node?"* (SRP: routing is a cluster concern; a node shouldn't know the topology.)

### 15:00–22:00 — Class Design

Interviewer asks for a class diagram and relationships. Watch for:
- Composition (`CacheNode` *has-a* `EvictionPolicy`), not inheritance.
- Strategy for eviction, injected.
- The router depends on an abstract `NodeClient`, not a concrete node (so local and remote nodes are interchangeable).

Challenge: *"Why Strategy for eviction and not just hardcode LRU?"*

### 22:00–40:00 — Core Implementation

Ask for Python of `CacheNode.get/set/delete` with eviction + lazy expiry + locking, and the `ConsistentHashRing.get_node`. Probe:
- *"Is `get` a read or a write?"* (Write — it touches LRU recency and may lazily expire.)
- *"Where's the lock, and how big is the critical section?"*
- *"Show me the eviction happening on a full `set`."*

### 40:00–50:00 — Interactions + Edge Cases + **Curveball**

**Mid-interview requirement change (introduce at ~40:00):**
> *"We're adding replication: each key lives on a primary node and is replicated to 2 followers for availability. A client `set` should not lose data if the primary dies right after. How does your design change, and what consistency do you now offer?"*

Expected reasoning:
- The **`NodeClient` abstraction pays off** — the router now returns a *primary + replica set* (N replicas) via the ring's "next N nodes."
- Write path: primary writes, then replicates (sync = strong but slow, async = fast but can lose the last write). Name the trade-off explicitly.
- Read path: read from primary (consistent) or any replica (faster, possibly stale). Quorum (R+W>N) if strong reads needed.
- Failure: primary dies → a replica is promoted; the ring/coordinator detects via heartbeat.
- Honest statement: this is now **eventual consistency** (async) or **reduced availability** (sync). No free lunch.

Edge cases to probe: hot key (single node overloaded → replicas help reads, not writes), thundering herd on miss (many clients miss the same key → single-flight), key just expired during a read.

### 50:00–55:00 — Concurrency (dedicated)

- *"Two clients `set` the last free slot — race?"* (Check-then-act on capacity; lock closes it.)
- *"Why not a reader-writer lock, reads dominate?"* (LRU `get` mutates recency → it's a writer; RW lock is wrong unless you go approximate-LRU.)
- *"Single node lock is the bottleneck at 100k rps — what do you do?"* (Shard within the node; the cluster already shards across nodes.)
- *"Thundering herd — many clients miss the same key and all hit the DB?"* (Single-flight: one loader per key, others wait.)

### 55:00–60:00 — Trade-offs

- LRU vs LFU vs TTL-only; memory vs hit-rate.
- Look-aside vs read-through/write-through.
- Consistent hashing vs mod-N (rehash storm on node change).
- Sync vs async replication.
- When to just use Redis instead of building this.

---

## Self-Scoring — do this BEFORE opening the solution

Score yourself 1–10 on each axis, with a one-line justification. Be honest.

| Axis | Score /10 | Your note |
|---|---|---|
| Requirements Understanding | | |
| Object Modeling | | |
| Responsibilities | | |
| Abstraction | | |
| SOLID Adherence | | |
| Patterns (usage + restraint) | | |
| Interaction Design | | |
| Python Implementation | | |
| Concurrency Awareness | | |
| Extensibility | | |
| Communication | | |
| Senior-Level Signal | | |

---

<details>
<summary><strong>SOLUTION — model design + scored example (open only after your 60 minutes)</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class CacheEntry {
        +value: Any
        +expires_at: Optional~float~
    }
    class EvictionPolicy {
        <<protocol>>
        +record_access(key)
        +record_insert(key)
        +forget(key)
        +evict_candidate() str
    }
    class LRUPolicy
    class LFUPolicy
    class CacheNode {
        -data: dict~str, CacheEntry~
        -capacity: int
        -eviction: EvictionPolicy
        -lock: Lock
        -stats: Stats
        +get(key) Optional~Any~
        +set(key, value, ttl)
        +delete(key) bool
        +sweep_expired() int
    }
    class NodeClient {
        <<protocol>>
        +get(key)
        +set(key, value, ttl)
        +delete(key)
    }
    class LocalNodeClient
    class RemoteNodeClient
    class ConsistentHashRing {
        -ring: sorted map~int, NodeClient~
        -vnodes: int
        +add_node(client)
        +remove_node(client)
        +route(key) NodeClient
        +replicas(key, n) list~NodeClient~
    }
    class Cluster {
        -ring: ConsistentHashRing
        -replication: int
        +get(key)
        +set(key, value, ttl)
    }

    EvictionPolicy <|.. LRUPolicy
    EvictionPolicy <|.. LFUPolicy
    NodeClient <|.. LocalNodeClient
    NodeClient <|.. RemoteNodeClient
    CacheNode o-- EvictionPolicy
    CacheNode o-- "N" CacheEntry
    LocalNodeClient o-- CacheNode
    ConsistentHashRing o-- "N" NodeClient
    Cluster o-- ConsistentHashRing
```

### Interaction Modeling (Mermaid sequence)

**`Cluster.set` with replication (post-curveball):**

```mermaid
sequenceDiagram
    participant C as Client
    participant Cl as Cluster
    participant R as HashRing
    participant P as Primary node
    participant F1 as Follower 1
    participant F2 as Follower 2

    C->>Cl: set(k, v, ttl)
    Cl->>R: replicas(k, n=3) -> [P, F1, F2]
    Cl->>P: set(k, v)          %% primary first
    par async replication (eventual)
        Cl->>F1: set(k, v)
        Cl->>F2: set(k, v)
    end
    Cl-->>C: ack (after primary; followers may lag)
    Note over Cl,F2: sync replication -> ack after quorum (slower, safer)
```

**Look-aside `get` with single-flight (thundering-herd guard):**

```mermaid
sequenceDiagram
    participant C1 as Client A
    participant C2 as Client B
    participant N as CacheNode
    participant DB as Database
    C1->>N: get(k) -> miss
    C2->>N: get(k) -> miss (same key)
    C1->>N: acquire loader lock for k
    Note over C2: B waits on k's loader instead of hitting DB
    C1->>DB: load(k)
    C1->>N: set(k, v); release loader
    C2->>N: get(k) -> hit v   %% no duplicate DB load
```

### Design Decisions

1. **`CacheNode` composes an injected `EvictionPolicy`.** LRU default; LFU/TTL-only swappable. Strategy on the eviction axis — the one axis that genuinely varies.
2. **`get` is a writer.** It records LRU access and lazily expires — so it holds the write lock. No reader-writer lock for exact LRU (documented).
3. **Routing is a separate `ConsistentHashRing`, not on the node.** SRP: the node knows nothing about topology; the ring maps key→node and, post-curveball, key→N replicas.
4. **`NodeClient` abstraction** makes local and remote nodes interchangeable, and is exactly the seam replication plugs into (`replicas(key, n)`).
5. **Consistent hashing with virtual nodes**, not mod-N, so adding/removing a node remaps only ~1/N of keys instead of nearly all.
6. **Lazy expiry + `sweep_expired`**; single-flight loader to prevent thundering herd on misses.
7. **Stats** as a first-class collaborator for observability (hit rate drives every cache decision).

### Python Implementation

```python
from __future__ import annotations
import bisect
import hashlib
import threading
import time
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from typing import Any, List, Optional, Protocol


@dataclass
class CacheEntry:
    value: Any
    expires_at: Optional[float] = None
    def is_expired(self, now: float) -> bool:
        return self.expires_at is not None and now >= self.expires_at


@dataclass
class Stats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0


class EvictionPolicy(Protocol):
    def record_access(self, key: str) -> None: ...
    def record_insert(self, key: str) -> None: ...
    def forget(self, key: str) -> None: ...
    def evict_candidate(self) -> str: ...


class LRUPolicy:
    def __init__(self) -> None:
        self._order: "OrderedDict[str, None]" = OrderedDict()
    def record_access(self, key: str) -> None:
        self._order.move_to_end(key)
    def record_insert(self, key: str) -> None:
        self._order[key] = None; self._order.move_to_end(key)
    def forget(self, key: str) -> None:
        self._order.pop(key, None)
    def evict_candidate(self) -> str:
        return next(iter(self._order))


class LFUPolicy:
    def __init__(self) -> None:
        self._freq: dict[str, int] = defaultdict(int)
    def record_access(self, key: str) -> None:
        self._freq[key] += 1
    def record_insert(self, key: str) -> None:
        self._freq[key] = 1
    def forget(self, key: str) -> None:
        self._freq.pop(key, None)
    def evict_candidate(self) -> str:
        return min(self._freq, key=self._freq.get)


class CacheNode:
    def __init__(self, capacity: int, eviction: Optional[EvictionPolicy] = None,
                 clock=time.time) -> None:
        self._data: dict[str, CacheEntry] = {}
        self._capacity = capacity
        self._eviction = eviction or LRUPolicy()
        self._clock = clock
        self._lock = threading.Lock()
        self.stats = Stats()

    def get(self, key: str) -> Optional[Any]:
        with self._lock:                          # get MUTATES -> writer
            entry = self._data.get(key)
            if entry is None:
                self.stats.misses += 1
                return None
            if entry.is_expired(self._clock()):
                self._remove(key)
                self.stats.misses += 1
                return None
            self._eviction.record_access(key)
            self.stats.hits += 1
            return entry.value

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        with self._lock:
            if key not in self._data and len(self._data) >= self._capacity:
                victim = self._eviction.evict_candidate()   # check-then-act, atomic
                self._remove(victim)
                self.stats.evictions += 1
            exp = self._clock() + ttl if ttl is not None else None
            self._data[key] = CacheEntry(value, exp)
            self._eviction.record_insert(key)

    def delete(self, key: str) -> bool:
        with self._lock:
            if key in self._data:
                self._remove(key); return True
            return False

    def _remove(self, key: str) -> None:
        self._data.pop(key, None)
        self._eviction.forget(key)               # keep map & policy consistent

    def sweep_expired(self) -> int:
        with self._lock:
            now = self._clock()
            stale = [k for k, e in self._data.items() if e.is_expired(now)]
            for k in stale: self._remove(k)
            return len(stale)


# ---- Cluster routing ----
class NodeClient(Protocol):
    def get(self, key: str) -> Optional[Any]: ...
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None: ...
    def delete(self, key: str) -> bool: ...


class LocalNodeClient:
    def __init__(self, node: CacheNode, name: str) -> None:
        self._node = node; self.name = name
    def get(self, key): return self._node.get(key)
    def set(self, key, value, ttl=None): self._node.set(key, value, ttl)
    def delete(self, key): return self._node.delete(key)


class ConsistentHashRing:
    def __init__(self, vnodes: int = 150) -> None:
        self._vnodes = vnodes
        self._keys: List[int] = []               # sorted hash positions
        self._map: dict[int, NodeClient] = {}
        self._lock = threading.Lock()

    @staticmethod
    def _hash(s: str) -> int:
        return int(hashlib.md5(s.encode()).hexdigest(), 16)

    def add_node(self, client: NodeClient) -> None:
        with self._lock:
            for i in range(self._vnodes):
                h = self._hash(f"{client.name}#{i}")
                bisect.insort(self._keys, h)
                self._map[h] = client

    def remove_node(self, client: NodeClient) -> None:
        with self._lock:
            for i in range(self._vnodes):
                h = self._hash(f"{client.name}#{i}")
                idx = bisect.bisect_left(self._keys, h)
                if idx < len(self._keys) and self._keys[idx] == h:
                    self._keys.pop(idx); self._map.pop(h, None)

    def route(self, key: str) -> NodeClient:
        h = self._hash(key)
        idx = bisect.bisect(self._keys, h) % len(self._keys)
        return self._map[self._keys[idx]]

    def replicas(self, key: str, n: int) -> List[NodeClient]:
        """Primary + next distinct nodes clockwise (for replication)."""
        if not self._keys:
            return []
        h = self._hash(key)
        idx = bisect.bisect(self._keys, h) % len(self._keys)
        out: List[NodeClient] = []
        seen = set()
        i = idx
        while len(out) < n and len(seen) < len({id(c) for c in self._map.values()}):
            c = self._map[self._keys[i % len(self._keys)]]
            if id(c) not in seen:
                seen.add(id(c)); out.append(c)
            i += 1
        return out


class Cluster:
    def __init__(self, ring: ConsistentHashRing, replication: int = 1) -> None:
        self._ring = ring
        self._n = replication

    def get(self, key: str) -> Optional[Any]:
        return self._ring.route(key).get(key)     # read primary (consistent)

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        nodes = self._ring.replicas(key, self._n) or [self._ring.route(key)]
        for node in nodes:                        # sync here; async in prod
            node.set(key, value, ttl)
```

### Code Walkthrough

- **`get` holds the write lock** because it records LRU access and lazily expires — the "reads are writes" lesson. This is the single most-probed concurrency point; getting it right (not reaching for an RW lock) is a senior signal.
- **`set`'s capacity check-then-act is atomic** under the lock: evict-candidate → remove → insert all happen together, so two concurrent `set`s on a full node can never push it to `capacity+1`.
- **`_remove` forgets from the eviction policy**, preserving the map/policy consistency invariant (same as Day 23/54).
- **`ConsistentHashRing` uses virtual nodes** (`vnodes=150`) so load spreads evenly and adding/removing a node remaps only ~1/N of keys — the `replicas(key, n)` method walks clockwise to distinct nodes, which is exactly what the replication curveball needs.
- **`Cluster.set` iterates the replica set**; swapping the loop for async fire-and-forget (or quorum) is the sync-vs-async replication trade-off made concrete.
- **`NodeClient` abstraction** means `LocalNodeClient` (tests/single-process) and a future `RemoteNodeClient` (RPC) are interchangeable — the ring never changes.

### Senior Discussion (model answers to the probes)

- **Why Strategy for eviction?** Eviction policy is the one axis proven to vary in practice (LRU vs LFU vs ARC vs TTL-only) and it's chosen per workload. Strategy makes a new policy one class with zero `CacheNode` edits. Hardcoding LRU would force a god-method when the second policy arrives.
- **RW lock?** Wrong for exact LRU because `get` mutates recency. Only valid with approximate LRU (sampled/lazy reorder) — a deliberate accuracy-for-throughput trade.
- **Node lock bottleneck?** Shard within the node (N sub-caches, N locks); the cluster already shards across nodes, so this composes.
- **Consistent hashing vs mod-N?** Mod-N remaps ~all keys when node count changes (rehash storm → mass misses → DB stampede). Consistent hashing remaps ~1/N. Virtual nodes fix uneven distribution.
- **Replication consistency (curveball):** async = fast, eventual, can lose the last write on primary failure; sync/quorum = safe, slower, reduced availability under partition. State the CAP-flavored trade explicitly; there is no free lunch.
- **Thundering herd:** single-flight per key so one loader hits the DB and others wait — otherwise a hot-key miss stampedes the DB.
- **When to build vs use Redis:** unless you need custom semantics, use Redis. The interview value is showing you understand the internals well enough to operate/extend it.

---

## Example Scored Sheet (a solid "hire-leaning" candidate)

| Axis | Score /10 | Feedback |
|---|---|---|
| Requirements Understanding | 8 | Clarified look-aside vs read-through and consistency up front; missed asking about value-size limits until prompted. |
| Object Modeling | 8 | Clean `CacheEntry`/`CacheNode`/`EvictionPolicy` split; ring correctly separated from node. |
| Responsibilities | 9 | Explicitly justified why routing isn't on the node (SRP). Strong. |
| Abstraction | 8 | `NodeClient` seam anticipated remote nodes; slightly late to see it also enabled replication. |
| SOLID Adherence | 8 | Open/Closed on eviction via Strategy; DI throughout. |
| Patterns (usage + restraint) | 8 | Strategy justified by a real axis; did not over-pattern. No gratuitous Observer/Factory. |
| Interaction Design | 7 | Good `set`-with-replication sequence; the single-flight flow needed a nudge. |
| Python Implementation | 8 | Correct locking, `get`-as-writer, atomic eviction. `replicas()` had an off-by-one initially, fixed on probe. |
| Concurrency Awareness | 9 | Nailed "reads are writes," rejected RW lock correctly, proposed intra-node sharding. Top signal. |
| Extensibility | 8 | Handled the replication curveball by extending the ring, not rewriting the node. |
| Communication | 8 | Narrated trade-offs continuously; stated assumptions before coding. |
| Senior-Level Signal | 8 | Named the sync/async replication trade honestly and said "use Redis unless you need custom semantics." |

**Overall: 8.1 / 10 — Hire-leaning.**

### What you did well
Separated concerns crisply (node vs ring vs policy), nailed the concurrency subtlety that trips most candidates (`get` is a writer, no RW lock), and absorbed the replication curveball by *extending* the existing `NodeClient`/ring seam rather than redesigning.

### What was weak
Slightly slow to state the sync-vs-async replication consistency trade until asked; the single-flight thundering-herd guard needed prompting; an off-by-one in `replicas()`.

### What an interviewer would worry about
Minor: would want to see quorum reads reasoned through unprompted for a true "strong hire."

### How to improve
Rehearse the replication consistency spectrum (async / sync / quorum R+W>N) so it comes out unprompted. Practice single-flight as a default reflex on any cache-miss discussion.

### One thing to practice next
Quorum-based consistency (R + W > N) end to end: read repair, hinted handoff, and what staleness each configuration allows.

</details>
