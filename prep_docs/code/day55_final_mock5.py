"""Auto-extracted runnable code from day55_final_mock5.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
