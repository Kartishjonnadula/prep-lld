"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day06_solid_ocp.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Dict, List


@dataclass(frozen=True)
class Money:
    cents: int
    def scale(self, rate: float) -> "Money":
        return Money(round(self.cents * rate))
    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


class CustomerType(Enum):
    REGULAR = auto()
    STUDENT = auto()
    SENIOR = auto()
    EMPLOYEE = auto()
    VIP = auto()


class DiscountPolicy(ABC):
    @abstractmethod
    def apply(self, amount: Money) -> Money: ...
    @abstractmethod
    def describe(self) -> str: ...


class NoDiscount(DiscountPolicy):
    def apply(self, amount: Money) -> Money:
        return amount
    def describe(self) -> str:
        return "no discount"


@dataclass(frozen=True)
class PercentageDiscount(DiscountPolicy):
    rate: float  # e.g. 0.10 == 10% off
    def __post_init__(self) -> None:
        if not 0 <= self.rate < 1:
            raise ValueError("rate must be in [0, 1)")
    def apply(self, amount: Money) -> Money:
        return amount.scale(1 - self.rate)
    def describe(self) -> str:
        return f"{int(self.rate * 100)}% off"


@dataclass(frozen=True)
class FixedAmountDiscount(DiscountPolicy):
    """A NEW kind of rule added with zero edits to existing classes."""
    off: Money
    def apply(self, amount: Money) -> Money:
        return Money(max(0, amount.cents - self.off.cents))
    def describe(self) -> str:
        return f"{self.off} off"


class CompositeDiscount(DiscountPolicy):
    """Stacking. Itself a DiscountPolicy (Liskov-substitutable)."""
    def __init__(self, policies: List[DiscountPolicy]) -> None:
        self._policies = policies
    def apply(self, amount: Money) -> Money:
        for policy in self._policies:
            amount = policy.apply(amount)
        return amount
    def describe(self) -> str:
        return " + ".join(p.describe() for p in self._policies)


class DiscountRegistry:
    """Type -> policy as DATA, not control flow. Extend by registering."""
    def __init__(self) -> None:
        self._policies: Dict[CustomerType, DiscountPolicy] = {
            CustomerType.REGULAR: NoDiscount(),
        }
    def register(self, customer_type: CustomerType, policy: DiscountPolicy) -> None:
        self._policies[customer_type] = policy
    def for_customer(self, customer_type: CustomerType) -> DiscountPolicy:
        return self._policies.get(customer_type, NoDiscount())


class Checkout:
    def __init__(self, registry: DiscountRegistry) -> None:
        self._registry = registry
    def price(self, amount: Money, customer_type: CustomerType) -> Money:
        policy = self._registry.for_customer(customer_type)
        return policy.apply(amount)   # no if/elif, ever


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
