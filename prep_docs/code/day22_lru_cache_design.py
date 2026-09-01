"""Auto-extracted runnable code from day22_lru_cache_design.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
