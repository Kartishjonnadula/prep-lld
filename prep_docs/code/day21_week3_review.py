"""Auto-extracted runnable code from day21_week3_review.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

class NotificationFactory:
    def create(self, kind):
        if kind == "email":
            return EmailSender()
        # only email exists so far

class PriceObserver:
    _observers = []   # class-level list
    def subscribe(self, o):
        PriceObserver._observers.append(o)
    def notify(self, price):
        for o in self._observers:
            o.update(price)

class ShippingContext:
    def __init__(self, mode):
        self.mode = mode
    def cost(self, w, d):
        if self.mode == "ground":
            return 5 + 0.5 * w
        elif self.mode == "air":
            return 20 + 2 * w

from typing import Protocol
from functools import reduce

class Discount(Protocol):
    def apply(self, total: float) -> float: ...
    @property
    def name(self) -> str: ...

class PercentageDiscount:
    def __init__(self, pct: float) -> None:
        self._pct = pct
    def apply(self, total: float) -> float:
        return total * (1 - self._pct)
    @property
    def name(self) -> str:
        return f"{self._pct:.0%} off"

class FixedAmountDiscount:
    def __init__(self, amount: float) -> None:
        self._amount = amount
    def apply(self, total: float) -> float:
        return max(0.0, total - self._amount)
    @property
    def name(self) -> str:
        return f"${self._amount} off"

_registry: dict[str, "Discount"] = {}
def register(code: str, discount: Discount) -> None:
    _registry[code] = discount
def create(code: str) -> Discount:
    if code not in _registry:
        raise ValueError(f"Unknown coupon: {code}")
    return _registry[code]

class DiscountEngine:
    def __init__(self, discounts: list[Discount]) -> None:
        self._discounts = discounts   # ordered
    def total(self, order_total: float) -> float:
        return round(reduce(lambda t, d: d.apply(t), self._discounts, order_total), 2)

# usage
register("SAVE10", PercentageDiscount(0.10))
register("FLAT5", FixedAmountDiscount(5))
engine = DiscountEngine([create("SAVE10"), create("FLAT5")])
print(engine.total(100))   # 100 -> 90 -> 85
