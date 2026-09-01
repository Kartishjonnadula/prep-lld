"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day18_state_pattern.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod


class InvalidTransition(Exception):
    pass


class OrderState(ABC):
    """Base state with default 'not allowed' for every action."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    def confirm(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot confirm from {self.name}")

    def ship(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot ship from {self.name}")

    def deliver(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot deliver from {self.name}")

    def cancel(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot cancel from {self.name}")

    def on_enter(self, ctx: Order) -> None:
        """Hook for side effects on entering this state."""
        pass


class PlacedState(OrderState):
    @property
    def name(self) -> str:
        return "PLACED"

    def confirm(self, ctx: Order) -> None:
        ctx._set_state(ConfirmedState())

    def cancel(self, ctx: Order) -> None:
        ctx._set_state(CancelledState())


class ConfirmedState(OrderState):
    @property
    def name(self) -> str:
        return "CONFIRMED"

    def ship(self, ctx: Order) -> None:
        ctx._set_state(ShippedState())

    def cancel(self, ctx: Order) -> None:
        ctx._set_state(CancelledState())


class ShippedState(OrderState):
    @property
    def name(self) -> str:
        return "SHIPPED"

    def deliver(self, ctx: Order) -> None:
        ctx._set_state(DeliveredState())

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: shipment email sent")


class DeliveredState(OrderState):
    @property
    def name(self) -> str:
        return "DELIVERED"

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: delivery confirmed")


class CancelledState(OrderState):
    @property
    def name(self) -> str:
        return "CANCELLED"

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: order cancelled, refund initiated")


# ---- Context ----

class Order:
    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
        self._state: OrderState = PlacedState()

    @property
    def status(self) -> str:
        return self._state.name

    def _set_state(self, new_state: OrderState) -> None:
        old = self._state.name
        self._state = new_state
        self._state.on_enter(self)
        print(f"  Order {self.order_id}: {old} → {new_state.name}")

    def confirm(self) -> None:
        self._state.confirm(self)

    def ship(self) -> None:
        self._state.ship(self)

    def deliver(self) -> None:
        self._state.deliver(self)

    def cancel(self) -> None:
        self._state.cancel(self)


# ---- Demo ----

if __name__ == "__main__":
    o = Order("ORD-001")
    print(f"Status: {o.status}")   # PLACED

    o.confirm()                     # PLACED → CONFIRMED
    o.ship()                        # CONFIRMED → SHIPPED (email sent)
    o.deliver()                     # SHIPPED → DELIVERED

    o2 = Order("ORD-002")
    o2.cancel()                     # PLACED → CANCELLED

    o3 = Order("ORD-003")
    o3.confirm()
    try:
        o3.confirm()                # Already confirmed → error
    except InvalidTransition as e:
        print(f"  Expected: {e}")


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
