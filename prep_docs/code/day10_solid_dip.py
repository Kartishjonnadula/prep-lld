"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day10_solid_dip.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import NewType

OrderId = NewType("OrderId", int)


@dataclass(frozen=True)
class Order:
    customer_id: int
    items: tuple[dict, ...]
    total: float


# --- Abstraction: owned by the DOMAIN, in domain vocabulary -----------------
class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order) -> OrderId: ...

    @abstractmethod
    def get(self, order_id: OrderId) -> Order: ...


# --- High-level policy: depends ONLY on the abstraction ---------------------
class OrderService:
    def __init__(self, repo: OrderRepository) -> None:   # constructor injection
        self._repo = repo

    def place_order(self, customer_id: int, items: list[dict]) -> OrderId:
        total = sum(i["price"] * i["qty"] for i in items)   # pure business logic
        order = Order(customer_id=customer_id, items=tuple(items), total=total)
        return self._repo.save(order)


# --- Low-level details: depend UPWARD on the abstraction --------------------
class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._store: dict[int, Order] = {}
        self._next_id = 1

    def save(self, order: Order) -> OrderId:
        oid = OrderId(self._next_id)
        self._store[oid] = order
        self._next_id += 1
        return oid

    def get(self, order_id: OrderId) -> Order:
        return self._store[order_id]


class MySQLOrderRepository(OrderRepository):
    def __init__(self, connection) -> None:      # connection injected too!
        self._conn = connection

    def save(self, order: Order) -> OrderId:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO orders (customer_id, total) VALUES (%s, %s)",
            (order.customer_id, order.total),
        )
        self._conn.commit()
        return OrderId(cur.lastrowid)

    def get(self, order_id: OrderId) -> Order:
        cur = self._conn.cursor()
        cur.execute("SELECT customer_id, total FROM orders WHERE id=%s", (order_id,))
        row = cur.fetchone()
        return Order(customer_id=row[0], items=(), total=row[1])


# --- A cross-cutting concern added WITHOUT touching OrderService ------------
class CachingOrderRepository(OrderRepository):
    """Decorator: wraps any OrderRepository, adds a read cache."""
    def __init__(self, inner: OrderRepository) -> None:
        self._inner = inner
        self._cache: dict[int, Order] = {}

    def save(self, order: Order) -> OrderId:
        return self._inner.save(order)

    def get(self, order_id: OrderId) -> Order:
        if order_id not in self._cache:
            self._cache[order_id] = self._inner.get(order_id)
        return self._cache[order_id]


# --- Composition root: the ONE place that knows the concretes ---------------
def build_production_service(connection) -> OrderService:
    repo = CachingOrderRepository(MySQLOrderRepository(connection))
    return OrderService(repo)

def build_test_service() -> OrderService:
    return OrderService(InMemoryOrderRepository())


# --- minimal no-dependency test shim (auto-appended for standalone running) ---
if __name__ == "__main__":
    import sys, types, traceback, inspect
    _g = dict(globals())
    _tests = [(_n,_f) for _n,_f in _g.items()
              if _n.startswith("test_") and callable(_f)]
    if not _tests:
        print("module imported OK (no test_ functions found).")
    else:
        _passed=_failed=0
        for _n,_f in _tests:
            try:
                if len(inspect.signature(_f).parameters)==0:
                    _f()
                    _passed+=1; print(f"PASS {_n}")
                else:
                    print(f"SKIP {_n} (needs fixtures)")
            except Exception:
                _failed+=1; print(f"FAIL {_n}"); traceback.print_exc()
        print(f"\n{_passed} passed, {_failed} failed")
        sys.exit(1 if _failed else 0)
