"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day15_strategy_pattern.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Protocol, Callable


# ---- Option A: Protocol (structural, most Pythonic) ----
class ShippingStrategy(Protocol):
    def cost(self, weight_kg: float, distance_km: float) -> float: ...


# ---- Concrete strategies as classes (stateful ones benefit) ----
class GroundShipping:
    def cost(self, weight_kg: float, distance_km: float) -> float:
        return 5.0 + 0.5 * weight_kg + 0.01 * distance_km


class SeaShipping:
    def cost(self, weight_kg: float, distance_km: float) -> float:
        return 15.0 + 0.2 * weight_kg + 0.001 * distance_km


class FuelSurchargeProvider(Protocol):
    def current_rate(self) -> float: ...


class AirShipping:
    """Stateful strategy: it has a dependency the others don't."""
    def __init__(self, fuel: FuelSurchargeProvider) -> None:
        self._fuel = fuel

    def cost(self, weight_kg: float, distance_km: float) -> float:
        base = 20.0 + 2.0 * weight_kg + 0.05 * distance_km
        return base * (1 + self._fuel.current_rate())


# ---- The context ----
@dataclass
class Cart:
    weight_kg: float
    distance_km: float
    strategy: ShippingStrategy

    def shipping_cost(self) -> float:
        # Cart depends only on the interface. No if/elif anywhere.
        return round(self.strategy.cost(self.weight_kg, self.distance_km), 2)


# ---- Usage ----
class FlatFuel:
    def current_rate(self) -> float:
        return 0.12

cart = Cart(weight_kg=10, distance_km=500, strategy=GroundShipping())
print(cart.shipping_cost())            # 15.0
cart.strategy = AirShipping(FlatFuel())
print(cart.shipping_cost())            # air pricing with surcharge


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
