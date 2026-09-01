# DAY 6 — SOLID: Open/Closed Principle

> Week 1 · Phase 1 (Foundations) · Prereq: Day 5 · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should recognize the `if/elif`-on-type smell instantly, refactor
it into an **extension point** so new behavior arrives as new code rather than edits to old
code, and know when *not* to over-engineer an extension point that will never be used.

---

## 2. Mental Model

> **Software entities should be open for extension but closed for modification.** (Meyer/Martin)

"Open for extension": you can add new behavior. "Closed for modification": you add it
**without editing existing, tested code**. The mechanism is **polymorphism + a stable
abstraction**: existing code depends on an interface; new behavior is a new implementation.

**Analogy — power outlets.** The wall socket (stable interface) is closed for
modification. You extend the system by plugging in new devices (new implementations). You
don't rewire the wall every time you buy an appliance.

The enemy is the **type-switch**: `if kind == "student" ... elif kind == "senior" ...`.
Every new type forces you to reopen and edit that function — risking the cases that
already work.

> Smell test: *"When requirement N+1 arrives, do I edit an existing function, or add a new
> class?"* OCP wants the answer to be "add a new class."

---

## 3. Why This Matters in Senior Interviews

The discount-calculator `if/elif` is a canonical refactor prompt. Interviewers want to see
you turn a closed switch into an open extension point — usually via **Strategy** (the first
pattern that's genuinely justified by a real problem, not memorized).

- **Junior signal:** keeps adding `elif` branches; the function grows unbounded; tests for
  existing discounts must be re-run for every new one.
- **Senior signal:** extracts a `DiscountPolicy` abstraction, moves each rule into its own
  class, and the calculator never changes again. **Also** knows the trade-off: extension
  points add indirection, so they justify it by the *rate of change*.

---

## 4. Concept

### 4.1 The type-switch anti-pattern

```python
def price(kind, amount):
    if kind == "student": return amount * 0.90
    elif kind == "senior": return amount * 0.85
    elif kind == "employee": return amount * 0.80
    elif kind == "vip": return amount * 0.70
    else: return amount
```

Every new customer type edits this function. The branches also tend to leak elsewhere
(reporting, eligibility) — one concept scattered across many switches.

### 4.2 The fix: polymorphism behind a stable abstraction

Define `DiscountPolicy` with `apply(amount) -> amount`. Each rule becomes a class. The
calculator holds a policy and calls `policy.apply` — it never branches on type. Adding
"military discount" = adding one class. Existing code is untouched → **closed for
modification**.

This *is* the **Strategy pattern**, but note the discipline: we introduce it because a real
requirement (open-ended, growing set of interchangeable rules) demands it — not because
"Strategy is good."

### 4.3 Choosing the strategy: still need a mapping

You haven't magically eliminated the "which policy?" decision — you've *isolated* it. A
small **registry/factory** maps a customer type to a policy instance. The difference: that
mapping is *data* (a dict you extend), not *control flow* scattered through logic. When
policies register themselves, even the factory stays closed.

### 4.4 When NOT to apply OCP

If a set is truly fixed and tiny (e.g., a boolean flag with two branches that will never
grow), a Strategy hierarchy is over-engineering. OCP earns its keep where the axis of
variation is **expected to grow**. Predicting the *right* axis is the senior skill;
premature extension points are as costly as missing ones.

---

## 5. Guided Reasoning — YOUR TURN

Requirement:

> **"A checkout discount calculator applies discounts based on customer type: Student 10%,
> Senior 15%, Employee 20%, VIP 30%, none for regular. Marketing keeps inventing new
> customer types and promotions. Some promotions stack; most don't."**

You're handed the `if/elif` version above.

Answer in `exercises/day06_ocp.md` or in chat:

1. Explain concretely why the `if/elif` version violates OCP. What must change for a new
   "military" discount?
2. Design the extension point. What's the stable abstraction, and what's the unit of
   extension?
3. How do you choose *which* policy applies to a given customer **without** reintroducing
   an `if/elif`?
4. "Some promotions stack." How does your design express stacking without editing existing
   policies?
5. Where would OCP here be **over-engineering**, if the type set were actually fixed?

I'll critique before revealing the model.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

Stable abstraction: `DiscountPolicy.apply(Money) -> Money`. Each rule is a class. A
`DiscountRegistry` maps `CustomerType` → policy (data, not control flow). Stacking is
handled by a `CompositeDiscount` that holds several policies and applies them in sequence —
the **Composite** shape falls out naturally, and it's *itself* a `DiscountPolicy`, so the
calculator can't tell the difference.

```mermaid
classDiagram
    class DiscountPolicy {
        <<interface>>
        +apply(Money) Money
        +describe() str
    }
    class NoDiscount {
        +apply(Money) Money
    }
    class PercentageDiscount {
        -float rate
        +apply(Money) Money
    }
    class CompositeDiscount {
        -list~DiscountPolicy~ policies
        +apply(Money) Money
    }
    class DiscountRegistry {
        -dict~CustomerType,DiscountPolicy~ _policies
        +register(CustomerType, DiscountPolicy) None
        +for_customer(CustomerType) DiscountPolicy
    }
    class Checkout {
        -DiscountRegistry registry
        +price(Money, CustomerType) Money
    }

    DiscountPolicy <|.. NoDiscount
    DiscountPolicy <|.. PercentageDiscount
    DiscountPolicy <|.. CompositeDiscount
    CompositeDiscount o-- DiscountPolicy : contains
    DiscountRegistry o-- DiscountPolicy
    Checkout ..> DiscountRegistry
    Checkout ..> DiscountPolicy
```

A new "military 12%" discount = `registry.register(CustomerType.MILITARY, PercentageDiscount(0.12))`.
**No existing class changes.** `Checkout.price` has zero `if/elif`.

---

## 7. Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Checkout
    participant Registry as DiscountRegistry
    participant Policy as DiscountPolicy

    Client->>Checkout: price($100, VIP)
    Checkout->>Registry: for_customer(VIP)
    Registry-->>Checkout: PercentageDiscount(0.30)
    Checkout->>Policy: apply($100)
    Policy-->>Checkout: $70.00
    Checkout-->>Client: $70.00
```

Stacking:

```mermaid
sequenceDiagram
    participant Checkout
    participant Composite as CompositeDiscount
    participant P1 as Employee(20%)
    participant P2 as Loyalty(5%)

    Checkout->>Composite: apply($100)
    Composite->>P1: apply($100)
    P1-->>Composite: $80.00
    Composite->>P2: apply($80.00)
    P2-->>Composite: $76.00
    Composite-->>Checkout: $76.00
```

---

## 8. Design Decisions

1. **`DiscountPolicy` is the stable, closed abstraction.** Everything else depends on it.
   The calculator will never be edited to add a discount type.

2. **`PercentageDiscount` is parameterized**, so Student/Senior/Employee/VIP are all just
   instances with different rates — no class explosion for simple percentage rules. New
   *kinds* of rule (fixed-amount, buy-one-get-one) become new classes.

3. **`DiscountRegistry` turns the type-switch into data.** The mapping is a dict you extend
   at wiring time; there's no branching logic. Policies could even self-register.

4. **`CompositeDiscount` handles stacking** and is itself a `DiscountPolicy` — the
   calculator treats a stack exactly like a single discount (Liskov). "Most don't stack"
   is expressed by simply not composing them.

5. **Trade-off acknowledged:** if the type set were truly fixed at two values forever, this
   is over-engineering — a single function would be clearer. We justify the indirection by
   marketing's stated, ongoing invention of new types.

---

## 9. Python Implementation

```python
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
```

Wiring + demo:

```python
registry = DiscountRegistry()
registry.register(CustomerType.STUDENT, PercentageDiscount(0.10))
registry.register(CustomerType.SENIOR, PercentageDiscount(0.15))
registry.register(CustomerType.EMPLOYEE, PercentageDiscount(0.20))
registry.register(CustomerType.VIP, PercentageDiscount(0.30))

checkout = Checkout(registry)
print(checkout.price(Money(10000), CustomerType.VIP))      # $70.00
print(checkout.price(Money(10000), CustomerType.REGULAR))  # $100.00

# Extension: a NEW type + a NEW rule kind, no existing code touched
class CustomerType2:  # illustrative; in practice extend the enum
    ...
# stacking employee + a $5 coupon:
stacked = CompositeDiscount([PercentageDiscount(0.20), FixedAmountDiscount(Money(500))])
print(stacked.apply(Money(10000)))   # $75.00
```

---

## 10. Code Walkthrough

- **`DiscountPolicy` (ABC)** is the closed abstraction. `Checkout` depends only on it.
- **`PercentageDiscount`** collapses four "types" into parameterized instances — avoiding a
  needless class-per-rate explosion. `FixedAmountDiscount` shows a genuinely *new kind* of
  rule arriving as a new class, with no edits elsewhere.
- **`DiscountRegistry`** replaces the `if/elif` with a dict lookup. The "which policy?"
  decision is now extensible data.
- **`CompositeDiscount`** is a `DiscountPolicy` holding `DiscountPolicy`s — stacking with no
  special-casing in the calculator. This is Strategy + Composite, each introduced because
  the requirement demanded it.
- **`Checkout.price` contains no branching** on customer type — the OCP goal achieved.

---

## 11. Senior-Level Discussion

1. Stacking order affects the result (`20% then $5` vs `$5 then 20%`). Where should the
   *ordering policy* live, and is that a new responsibility?
2. `CustomerType` is still an enum — adding a type edits the enum. Is that an OCP violation?
   When would you switch to string keys or self-registration?
3. How would you make policies **self-register** so even the wiring code stays closed?
   (Decorator/registration table.)
4. When is the plain `if/elif` actually the better engineering choice here?

---

## 12. Refactoring Exercise

Extend the design:

1. Add a `BuyOneGetOneDiscount` rule — as a new class only.
2. Add "VIP gets employee discount PLUS 5% loyalty" using `CompositeDiscount` — without
   editing `PercentageDiscount` or `Checkout`.
3. Prove closure: list every existing file/class you had to modify. (Goal: zero for #1
   and #2, aside from wiring.)

Put your answer in `exercises/day06_ocp.md`.

---

## 13. Interview Questions

1. "State the Open/Closed Principle. What's the mechanism that achieves it?"
2. "Refactor this `if/elif` discount calculator to be open/closed." (Live.)
3. "After extracting policies, how do you pick which one applies without another `if/elif`?"
4. "How do you support stacking discounts without touching existing policy classes?"
5. "When is adding an OCP extension point premature/over-engineering?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
