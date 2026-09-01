# DAY 4 — Interfaces & Abstractions in Python

> Week 1 · Phase 1 (Foundations) · Prereq: Day 3 · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should be able to choose deliberately between **ABC**,
**Protocol**, and plain **duck typing** for a given design — and articulate the trade-off
(nominal vs. structural typing, shared behavior vs. pure contract, who owns the
dependency) the way a senior engineer does.

---

## 2. Mental Model

An interface is a **promise about behavior** decoupled from **who fulfills it**. It lets
high-level code depend on *what* is done, not *which class* does it (Dependency Inversion,
previewed).

Python gives you three ways to express that promise:

- **`abc.ABC` + `@abstractmethod`** — *nominal* typing. "You are a subclass and you
  promise these methods." Can also carry **shared concrete behavior** (template methods).
- **`typing.Protocol`** — *structural* typing. "If you have these methods with these
  signatures, you qualify — no inheritance needed." The contract lives with the
  *consumer*, not the implementer.
- **Duck typing** — no declared contract; "if it quacks, we call it." Maximum flexibility,
  zero static help.

> Rule of thumb: **Protocol when you own the caller but not the implementers; ABC when you
> own a family and want to share behavior or enforce a hierarchy; duck typing for small,
> internal, throwaway seams.**

---

## 3. Why This Matters in Senior Interviews

The "payment processing interface" question is really a typing-philosophy question in
disguise. The interviewer wants to see whether you understand **coupling direction**:

- If you `class StripeProcessor(PaymentProcessor)`, Stripe's code must import *your* ABC —
  fine if you own both, awkward if `StripeProcessor` is a third-party or lives in another
  module you don't control.
- With a `Protocol`, the *consumer* declares the shape; any object matching it works,
  including third-party ones you can't subclass.

- **Junior signal:** "always use ABC" / "always use interfaces" with no trade-off.
- **Senior signal:** picks based on ownership, shared-behavior needs, and testing, and
  names the downsides of the choice.

---

## 4. Concept

### 4.1 ABC — nominal, can share behavior

```python
from abc import ABC, abstractmethod

class PaymentProcessor(ABC):
    @abstractmethod
    def charge(self, amount: int) -> "Receipt": ...
```

Implementers **explicitly subclass**. Instantiating a subclass that forgot a method fails
loudly at construction. ABCs can also provide **concrete** methods and **template
methods** — shared behavior with abstract "holes." That's their superpower over Protocols.

### 4.2 Protocol — structural, pure contract

```python
from typing import Protocol

class PaymentProcessor(Protocol):
    def charge(self, amount: int) -> "Receipt": ...
```

No implementer imports or subclasses anything. A class is a `PaymentProcessor` **because
it has the right shape**. Great for decoupling from code you don't own and for testing
(any stub with the right methods works). Use `@runtime_checkable` if you need `isinstance`
(but it only checks method *names*, not signatures).

### 4.3 Duck typing — implicit

No declared contract at all. Pythonic for small internal seams, but offers no tooling
help and no documentation of intent. At senior scale you usually want *some* declared
contract.

### 4.4 The deciding questions

1. **Do implementers need to share concrete behavior?** → ABC (template method).
2. **Do you control the implementers, or are some third-party?** → Protocol decouples.
3. **Do you need `isinstance` / a strict hierarchy / registration?** → ABC.
4. **Is this a tiny internal seam?** → duck typing may suffice.

You can even combine: an ABC for your in-house family *and* a Protocol at the boundary so
external processors plug in without subclassing.

---

## 5. Guided Reasoning — YOUR TURN

Requirement:

> **"Design a payment processing interface. The app can charge, refund, and check status.
> We integrate Stripe and PayPal today; more providers later, some via third-party SDK
> objects we cannot modify. We also want a fake processor for tests."**

Answer in `exercises/day04_payment.md` or in chat:

1. **ABC or Protocol** for `PaymentProcessor`? Give the deciding reason from *this*
   requirement (not a general preference).
2. Is there any **shared concrete behavior** across processors that would pull you toward
   an ABC? If yes, what — if no, say so.
3. How does your choice affect writing the **fake test processor**?
4. Suppose one provider comes as a third-party object you can't subclass. Which approach
   survives, and why?

I'll critique before revealing the model.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

The boundary requirement — *"third-party SDK objects we cannot modify"* + *"fake for
tests"* — is decisive. It points to a **Protocol** at the app boundary: any object with
`charge`/`refund`/`status` qualifies, no subclassing required. If we *also* find shared
concrete behavior across our in-house processors (idempotency-key handling, common
logging), we introduce an **ABC** for *our* family that itself satisfies the Protocol.

```mermaid
classDiagram
    class PaymentProcessor {
        <<Protocol>>
        +charge(Money, str) Receipt
        +refund(str) Receipt
        +status(str) PaymentStatus
    }
    class BaseProcessor {
        <<abstract ABC>>
        +charge(Money, str) Receipt
        #do_charge(Money)* Receipt
        +refund(str) Receipt
        #do_refund(str)* Receipt
    }
    class StripeProcessor {
        #do_charge(Money) Receipt
        #do_refund(str) Receipt
    }
    class PayPalProcessor {
        #do_charge(Money) Receipt
        #do_refund(str) Receipt
    }
    class FakeProcessor {
        +charge(Money, str) Receipt
        +refund(str) Receipt
        +status(str) PaymentStatus
    }
    class CheckoutService {
        -PaymentProcessor processor
        +pay(Order) Receipt
    }

    PaymentProcessor <|.. BaseProcessor : satisfies (structural)
    BaseProcessor <|-- StripeProcessor : extends
    BaseProcessor <|-- PayPalProcessor : extends
    PaymentProcessor <|.. FakeProcessor : satisfies (structural)
    CheckoutService ..> PaymentProcessor : depends on
```

`CheckoutService` depends on the **Protocol** — the abstraction, not any concrete class.
Our in-house `StripeProcessor`/`PayPalProcessor` share code via the **ABC** template
method. `FakeProcessor` satisfies the Protocol directly with no inheritance — perfect for
tests. A third-party object would likewise just need the right shape.

---

## 7. Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Checkout as CheckoutService
    participant Proc as PaymentProcessor (Stripe)

    Client->>Checkout: pay(order)
    Checkout->>Proc: charge($42.00, idem_key)
    Note over Proc: BaseProcessor.charge()<br/>adds idempotency + logging,<br/>then calls do_charge()
    Proc-->>Checkout: Receipt(SUCCEEDED, txn_id)
    Checkout-->>Client: Receipt
```

The template method in `BaseProcessor.charge` wraps the provider-specific `do_charge` with
shared concerns (idempotency, logging) — the *legitimate* use of an ABC's concrete code.

---

## 8. Design Decisions

1. **Boundary abstraction is a `Protocol`.** The "can't-subclass third-party" and
   "fake for tests" requirements make structural typing the right call: consumers depend
   on shape, not lineage. Coupling points *from* the consumer, not *into* implementers.

2. **In-house family uses an ABC with a template method.** Because our own processors
   share idempotency + logging, an ABC removes duplication. The ABC *satisfies* the
   Protocol, so both worlds coexist.

3. **`CheckoutService` depends on the Protocol type** (Dependency Inversion). It never
   names `StripeProcessor`. Swapping providers or injecting `FakeProcessor` requires no
   change to `CheckoutService`.

4. **`FakeProcessor` implements the Protocol directly** — no ABC, no real SDK. Tests are
   fast and deterministic.

---

## 9. Python Implementation

```python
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
```

Demo:

```python
# production
checkout = CheckoutService(StripeProcessor())
print(checkout.pay(Money(4200), "order-1"))

# test — no real processor needed
fake = FakeProcessor()
CheckoutService(fake).pay(Money(999), "t-1")
assert fake.charges == [Money(999)]

assert isinstance(StripeProcessor(), PaymentProcessor)  # runtime_checkable
assert isinstance(FakeProcessor(), PaymentProcessor)
```

---

## 10. Code Walkthrough

- **`PaymentProcessor` is a `@runtime_checkable Protocol`.** `StripeProcessor` (via
  `BaseProcessor`) and `FakeProcessor` both satisfy it — one by inheriting our ABC, the
  other purely structurally. Neither imports the Protocol to "register."
- **`BaseProcessor` (ABC) uses a template method:** `charge` fixes the *shared* algorithm
  (idempotency → log → provider call → cache) and delegates the varying part to abstract
  `_do_charge`. This is the case where an ABC beats a Protocol: **shared concrete behavior**.
- **`FakeProcessor` shows the Protocol's payoff** — a test double with zero inheritance and
  zero real dependencies.
- **`CheckoutService` type-hints the Protocol**, so it's decoupled from every concrete
  processor (Dependency Inversion in action).

---

## 11. Senior-Level Discussion

1. `@runtime_checkable` only verifies method *names*, not signatures. What class of bug can
   still slip through, and how do you catch it (static type checker, tests)?
2. When would you drop the ABC entirely and let every processor implement the Protocol
   directly? What do you lose?
3. If a third-party SDK object *almost* matches the Protocol (wrong method name), what
   pattern bridges it? (Adapter — Day 15+.)
4. Is duck typing ever the right call here? Where's the line between "small internal seam"
   and "public contract"?

---

## 12. Refactoring Exercise

You find this:

```python
class PaymentProcessor:
    def charge(self, amount):
        if self.kind == "stripe":
            ...
        elif self.kind == "paypal":
            ...
        else:
            raise ValueError("unknown")
```

- Identify why this is neither a real abstraction nor open/closed (Day 6).
- Convert it to a Protocol-based design with separate `StripeProcessor`/`PayPalProcessor`.
- Decide whether the shared logging belongs in an ABC. Justify.

Answer in `exercises/day04_payment.md`.

---

## 13. Interview Questions

1. "ABC vs Protocol vs duck typing — when do you use each?"
2. "You must integrate a payment SDK object you can't modify or subclass. Design the seam."
3. "What does a Protocol give you that an ABC doesn't, and vice versa?"
4. "Where would you put behavior shared by all your processors? Why not in the Protocol?"
5. "How does `@runtime_checkable` work, and what are its limits?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
