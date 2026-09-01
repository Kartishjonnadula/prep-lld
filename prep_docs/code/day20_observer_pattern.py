"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day20_observer_pattern.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from typing import Protocol
import logging

log = logging.getLogger(__name__)


class Observer(Protocol):
    def update(self, symbol: str, price: float) -> None: ...


class Subject:
    def __init__(self) -> None:
        self._observers: list[Observer] = []

    def subscribe(self, observer: Observer) -> None:
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, symbol: str, price: float) -> None:
        # snapshot so observers can (un)subscribe during notification
        for observer in list(self._observers):
            try:
                observer.update(symbol, price)
            except Exception:                       # isolate failures
                log.exception("Observer %r failed", observer)


class Stock(Subject):
    def __init__(self, symbol: str, price: float) -> None:
        super().__init__()
        self.symbol = symbol
        self._price = price

    @property
    def price(self) -> float:
        return self._price

    def set_price(self, price: float) -> None:
        if price != self._price:
            self._price = price
            self.notify(self.symbol, price)   # only notify on actual change


# ---- Concrete observers ----

class PriceDisplay:
    def update(self, symbol: str, price: float) -> None:
        print(f"[display] {symbol} is now ${price:.2f}")


class ThresholdAlert:
    def __init__(self, limit: float) -> None:
        self._limit = limit

    def update(self, symbol: str, price: float) -> None:
        if price > self._limit:
            print(f"[alert] {symbol} crossed ${self._limit:.2f} (now ${price:.2f})")


class AuditLog:
    def __init__(self) -> None:
        self.history: list[tuple[str, float]] = []

    def update(self, symbol: str, price: float) -> None:
        self.history.append((symbol, price))


# ---- Usage ----

if __name__ == "__main__":
    aapl = Stock("AAPL", 95.0)
    display = PriceDisplay()
    alert = ThresholdAlert(limit=100.0)
    audit = AuditLog()

    aapl.subscribe(display)
    aapl.subscribe(alert)
    aapl.subscribe(audit)

    aapl.set_price(98.0)    # display + audit
    aapl.set_price(105.0)   # display + alert (crossed) + audit

    aapl.unsubscribe(display)
    aapl.set_price(110.0)   # alert + audit only

    print("History:", audit.history)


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
