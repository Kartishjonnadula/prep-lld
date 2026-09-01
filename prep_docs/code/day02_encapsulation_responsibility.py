"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day02_encapsulation_responsibility.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations

from dataclasses import dataclass
import itertools


class InsufficientFundsError(Exception):
    """Raised when a withdrawal would overdraw the account."""


@dataclass(frozen=True)
class Money:
    cents: int

    def add(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def subtract(self, other: "Money") -> "Money":
        return Money(self.cents - other.cents)

    def is_negative(self) -> bool:
        return self.cents < 0

    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


_account_ids = itertools.count(1)


class Account:
    """Guards its own balance invariant: balance >= 0 at all times."""

    def __init__(self, opening_balance: Money = Money(0)) -> None:
        if opening_balance.is_negative():
            raise ValueError("opening balance cannot be negative")
        self._id: int = next(_account_ids)
        self._balance: Money = opening_balance

    @property
    def id(self) -> int:
        return self._id

    def balance(self) -> Money:
        # read-only accessor returning an immutable value object
        return self._balance

    def deposit(self, amount: Money) -> None:
        if amount.is_negative() or amount.cents == 0:
            raise ValueError("deposit must be positive")
        self._balance = self._balance.add(amount)

    def withdraw(self, amount: Money) -> None:
        if amount.is_negative() or amount.cents == 0:
            raise ValueError("withdrawal must be positive")
        remaining = self._balance.subtract(amount)
        if remaining.is_negative():
            raise InsufficientFundsError(
                f"balance {self._balance} < withdrawal {amount}"
            )
        self._balance = remaining


class TransferService:
    """Orchestrates a two-account transfer. Uses only the public Account API."""

    def transfer(self, source: Account, dest: Account, amount: Money) -> None:
        if source.id == dest.id:
            raise ValueError("cannot transfer to the same account")
        # Withdraw first: if it raises, nothing has moved.
        source.withdraw(amount)
        try:
            dest.deposit(amount)
        except Exception:
            # Compensate: put the money back so it never vanishes.
            source.deposit(amount)
            raise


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
