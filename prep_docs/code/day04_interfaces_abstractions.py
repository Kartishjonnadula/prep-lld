"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day04_interfaces_abstractions.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol, runtime_checkable
import itertools


@dataclass(frozen=True)
class Money:
    cents: int

    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


class PaymentStatus(Enum):
    SUCCEEDED = auto()
    FAILED = auto()
    REFUNDED = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class Receipt:
    transaction_id: str
    status: PaymentStatus
    amount: Money


@runtime_checkable
class PaymentProcessor(Protocol):
    """Structural contract at the app boundary."""

    def charge(self, amount: Money, idempotency_key: str) -> Receipt: ...
    def refund(self, transaction_id: str) -> Receipt: ...
    def status(self, transaction_id: str) -> PaymentStatus: ...


_txn = itertools.count(1)


class BaseProcessor(ABC):
    """In-house family: shares idempotency + logging via a template method."""

    def __init__(self) -> None:
        self._seen_keys: dict[str, Receipt] = {}

    def charge(self, amount: Money, idempotency_key: str) -> Receipt:
        # shared concern 1: idempotency
        if idempotency_key in self._seen_keys:
            return self._seen_keys[idempotency_key]
        # shared concern 2: logging (stub)
        self._log(f"charging {amount} key={idempotency_key}")
        receipt = self._do_charge(amount)   # provider-specific hole
        self._seen_keys[idempotency_key] = receipt
        return receipt

    def refund(self, transaction_id: str) -> Receipt:
        self._log(f"refunding {transaction_id}")
        return self._do_refund(transaction_id)

    def status(self, transaction_id: str) -> PaymentStatus:
        return self._do_status(transaction_id)

    def _log(self, msg: str) -> None:
        print(f"[{type(self).__name__}] {msg}")

    @abstractmethod
    def _do_charge(self, amount: Money) -> Receipt: ...
    @abstractmethod
    def _do_refund(self, transaction_id: str) -> Receipt: ...
    @abstractmethod
    def _do_status(self, transaction_id: str) -> PaymentStatus: ...


class StripeProcessor(BaseProcessor):
    def _do_charge(self, amount: Money) -> Receipt:
        return Receipt(f"stripe_{next(_txn)}", PaymentStatus.SUCCEEDED, amount)

    def _do_refund(self, transaction_id: str) -> Receipt:
        return Receipt(transaction_id, PaymentStatus.REFUNDED, Money(0))

    def _do_status(self, transaction_id: str) -> PaymentStatus:
        return PaymentStatus.SUCCEEDED


class PayPalProcessor(BaseProcessor):
    def _do_charge(self, amount: Money) -> Receipt:
        return Receipt(f"paypal_{next(_txn)}", PaymentStatus.SUCCEEDED, amount)

    def _do_refund(self, transaction_id: str) -> Receipt:
        return Receipt(transaction_id, PaymentStatus.REFUNDED, Money(0))

    def _do_status(self, transaction_id: str) -> PaymentStatus:
        return PaymentStatus.SUCCEEDED


class FakeProcessor:
    """Satisfies PaymentProcessor structurally. No ABC, no SDK. For tests."""

    def __init__(self) -> None:
        self.charges: list[Money] = []

    def charge(self, amount: Money, idempotency_key: str) -> Receipt:
        self.charges.append(amount)
        return Receipt("fake_1", PaymentStatus.SUCCEEDED, amount)

    def refund(self, transaction_id: str) -> Receipt:
        return Receipt(transaction_id, PaymentStatus.REFUNDED, Money(0))

    def status(self, transaction_id: str) -> PaymentStatus:
        return PaymentStatus.SUCCEEDED


class CheckoutService:
    """Depends on the abstraction (Protocol), never a concrete processor."""

    def __init__(self, processor: PaymentProcessor) -> None:
        self._processor = processor

    def pay(self, amount: Money, idempotency_key: str) -> Receipt:
        return self._processor.charge(amount, idempotency_key)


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
