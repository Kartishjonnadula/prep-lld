# DAY 1 — The Object Mental Model

> Week 1 · Phase 1 (Foundations) · Prereq: none · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should be able to look at a vague requirement and instinctively
ask: **"What are the things here, what does each one know, and what is each one
responsible for doing?"** — instead of asking *"what functions do I write?"*

This is the single biggest mindset shift between a mid-level and a senior LLD candidate.

---

## 2. Mental Model

A **procedural** programmer sees a program as *a sequence of steps operating on data*.
An **object-oriented** designer sees a program as *a society of objects that each own
some data and some behavior, collaborating by sending messages*.

**Analogy — a restaurant.** You *could* write one giant `run_restaurant()` function
holding all the logic. Or you model a `Waiter`, a `Kitchen`, a `Chef`, a `Bill`. The
waiter doesn't know *how* to cook — it sends a message ("here's an order") to the
kitchen. Each object hides its internals and exposes a small, meaningful interface.

The power isn't the classes themselves — it's that **when the menu changes, only the
Chef changes**, and when the payment method changes, only the `Bill` changes. Change is
localized.

> The core question of all LLD: **"Where does this behavior belong, and who is allowed
> to know about it?"**

---

## 3. Why This Matters in Senior Interviews

Interviewers can tell within 10 minutes whether you think in objects or in scripts.

- **Junior signal:** a `Manager`/`Service` god class that does everything, with
  data-only classes hanging off it (the *anemic domain model* anti-pattern).
- **Senior signal:** behavior distributed to the object that owns the relevant data;
  small, cohesive classes; and a clear *why* for each responsibility placement.

The interviewer is evaluating **judgment about responsibility placement**, not vocabulary.

---

## 4. Concept

Three ideas do most of the work at this stage:

1. **An object = state + behavior + identity.**
   If a "class" is only fields with getters/setters and no behavior, ask whether the
   behavior was wrongly pulled out into a service.

2. **Encapsulation = an object protects its own invariants.**
   Nobody outside a `BankAccount` should set `balance` to a negative number directly.
   The object guards its own rules.

3. **Tell, don't ask.**
   Prefer `order.total()` over pulling `order.items` out and summing them elsewhere.
   Behavior belongs next to the data it needs. If you keep *asking* an object for its
   internals to compute something *outside* it, that behavior probably belongs *inside* it.

That's enough theory — the skill is applied, not memorized.

---

## 5. Guided Reasoning — YOUR TURN

Deliberately vague requirement:

> **"Build a system to manage a coffee shop's orders."**

Answer these three questions (write in `exercises/day01_coffee_shop.md` or reply in chat):

1. **List the candidate objects (nouns/entities)** you'd introduce. For each, give a
   one-line responsibility.
2. Pick the behavior **"calculate the total price of an order."** Which object should
   *own* that method, and why? Name at least one object you **considered and rejected**
   as the owner, and why.
3. Give one example of **state that must be encapsulated** (hidden/protected) in this
   system, and the invariant it protects.

I will critique your reasoning — strengths, gaps, where an interviewer would push back —
then we turn it into a class model.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

We identify **things** (nouns with state + identity) versus **operations** (verbs that
should become methods on those things). Candidate nouns from "manage a coffee shop's
orders": `MenuItem`, `OrderLine`, `Order`, `Customer`, `Barista`, `Money`.

A crucial modeling call: **an order is not just a list of items.** An `Order` has an
identity, a status lifecycle, and behavior (add line, compute total, mark ready). An
`OrderLine` binds a `MenuItem` to a quantity — this is where we avoid the trap of
storing quantity on `MenuItem` (a menu item is shared/immutable; the *line* is what
carries quantity for this specific order).

```mermaid
classDiagram
    class Money {
        +int cents
        +add(Money) Money
        +multiply(int) Money
        +__str__() str
    }
    class MenuItem {
        +str name
        +Money base_price
        +Size size
    }
    class OrderLine {
        -MenuItem item
        -int quantity
        +subtotal() Money
    }
    class Order {
        -OrderId id
        -list~OrderLine~ _lines
        -OrderStatus _status
        +add_line(MenuItem, int) None
        +total() Money
        +mark_paid() None
        +mark_ready() None
    }
    class OrderStatus {
        <<enumeration>>
        OPEN
        PAID
        READY
        COMPLETED
    }

    Order "1" *-- "many" OrderLine : composes
    OrderLine "1" --> "1" MenuItem : references
    MenuItem --> Size
    Order --> OrderStatus
    OrderLine --> Money : produces
```

Notice: `Order` **composes** `OrderLine` (the lines don't exist without the order), but
`OrderLine` merely **references** a `MenuItem` (the menu item exists independently in a
catalog). This distinction — composition vs. association — is a recurring senior signal.

---

## 7. Interaction Modeling

How does "customer orders two lattes and pays" flow through the objects? The key is that
the caller **tells** objects what to do; it never reaches inside them to mutate state.

```mermaid
sequenceDiagram
    actor Cashier
    participant Order
    participant OrderLine
    participant Money

    Cashier->>Order: add_line(latte, 2)
    Order->>OrderLine: new OrderLine(latte, 2)
    Cashier->>Order: total()
    Order->>OrderLine: subtotal()
    OrderLine->>Money: base_price.multiply(2)
    Money-->>OrderLine: Money(1100)
    OrderLine-->>Order: Money(1100)
    Order-->>Cashier: Money(1100)
    Cashier->>Order: mark_paid()
    Note over Order: status OPEN -> PAID (guarded)
```

The cashier never sums prices itself. It asks the `Order` for its total; the `Order`
delegates to each `OrderLine`. That's *tell, don't ask* made concrete.

---

## 8. Design Decisions

1. **`Money` as a value object, not a float.** Floating point for currency is a classic
   bug (`0.1 + 0.2 != 0.3`). We model money in integer cents with a value type. Value
   objects have no identity — two `Money(1100)` instances are equal.

2. **Quantity lives on `OrderLine`, not `MenuItem`.** A `MenuItem` is a shared catalog
   entry; putting quantity on it would corrupt every order sharing that item.

3. **`Order` owns `total()`.** The order holds the lines, so the behavior that needs the
   lines lives there. We *rejected* a `PricingService.calculate(order)` because it would
   force `Order` to expose its internal `_lines`, breaking encapsulation for no gain at
   this scale. (When pricing grows tax/discount/promo rules, we revisit — that's a
   *strategy*, introduced only when justified.)

4. **Status transitions are guarded.** You cannot `mark_ready()` an unpaid order. The
   invariant lives inside `Order`, not in scattered caller checks.

---

## 9. Python Implementation

```python
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List
import itertools


@dataclass(frozen=True)
class Money:
    """Value object. Currency in integer cents to avoid float errors."""
    cents: int

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValueError("Money cannot be negative")

    def add(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def multiply(self, factor: int) -> "Money":
        if factor < 0:
            raise ValueError("factor must be non-negative")
        return Money(self.cents * factor)

    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


class Size(Enum):
    SMALL = auto()
    MEDIUM = auto()
    LARGE = auto()


class OrderStatus(Enum):
    OPEN = auto()
    PAID = auto()
    READY = auto()
    COMPLETED = auto()


@dataclass(frozen=True)
class MenuItem:
    """Immutable catalog entry. Shared across orders; carries no per-order state."""
    name: str
    base_price: Money
    size: Size = Size.MEDIUM


@dataclass
class OrderLine:
    """Binds a MenuItem to a quantity within a single order."""
    item: MenuItem
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")

    def subtotal(self) -> Money:
        return self.item.base_price.multiply(self.quantity)


_order_ids = itertools.count(1)


class Order:
    """Aggregate root: owns its lines, guards its own status lifecycle."""

    def __init__(self) -> None:
        self._id: int = next(_order_ids)
        self._lines: List[OrderLine] = []
        self._status: OrderStatus = OrderStatus.OPEN

    @property
    def id(self) -> int:
        return self._id

    @property
    def status(self) -> OrderStatus:
        return self._status

    def add_line(self, item: MenuItem, quantity: int) -> None:
        if self._status is not OrderStatus.OPEN:
            raise RuntimeError("cannot modify an order that is no longer OPEN")
        self._lines.append(OrderLine(item, quantity))

    def total(self) -> Money:
        total = Money(0)
        for line in self._lines:
            total = total.add(line.subtotal())
        return total

    def mark_paid(self) -> None:
        if self._status is not OrderStatus.OPEN:
            raise RuntimeError(f"cannot pay from {self._status.name}")
        if not self._lines:
            raise RuntimeError("cannot pay for an empty order")
        self._status = OrderStatus.PAID

    def mark_ready(self) -> None:
        if self._status is not OrderStatus.PAID:
            raise RuntimeError("order must be PAID before it can be READY")
        self._status = OrderStatus.READY

    def complete(self) -> None:
        if self._status is not OrderStatus.READY:
            raise RuntimeError("order must be READY before completion")
        self._status = OrderStatus.COMPLETED
```

Quick demo:

```python
latte = MenuItem("Latte", Money(550))
muffin = MenuItem("Muffin", Money(325))

order = Order()
order.add_line(latte, 2)
order.add_line(muffin, 1)
print(order.total())        # $14.25
order.mark_paid()
order.mark_ready()
print(order.status.name)    # READY
```

---

## 10. Code Walkthrough

- **`Money(frozen=True)`** — immutable value object; equality by value; the guard in
  `__post_init__` makes an invalid `Money` unrepresentable.
- **`MenuItem(frozen=True)`** — because it's shared, immutability prevents one order from
  mutating a catalog entry seen by others.
- **`OrderLine`** — mutable but small; owns the `subtotal()` behavior because it holds
  the item and quantity it needs.
- **`Order`** — the *aggregate root*. `_lines` and `_status` are private; the only way to
  change them is through methods that enforce invariants. `total()` delegates downward
  rather than exposing `_lines`. Status transitions are a tiny hand-rolled state machine.

The whole design has **no getters that leak internals** — the objects expose *behavior*,
not *data*.

---

## 11. Senior-Level Discussion

1. Where is the boundary of the `Order` aggregate? Should `Customer` be inside it or a
   separate aggregate referenced by id?
2. `total()` recomputes every call. When would you cache it, and what invalidation risk
   does caching introduce?
3. We hand-rolled the status machine with `if` guards. At what point does an explicit
   State pattern pay for itself?
4. Is `Money` in cents enough, or do you need a currency code? What breaks in a
   multi-currency shop?

---

## 12. Refactoring Exercise

The shop now wants a **happy-hour 20% discount** on all drinks between 3–5 PM. A junior
adds `if is_happy_hour(): total *= 0.8` inside `Order.total()`.

- Why does that violate the Open/Closed Principle (previewing Day 6)?
- Sketch how you'd introduce a pricing strategy **without** `Order` knowing the rules.
- What new object owns "is it happy hour right now?" — and why not `Order`?

Write your refactor in `exercises/day01_coffee_shop.md`.

---

## 13. Interview Questions

1. "Design the domain model for a coffee shop ordering system." (Whiteboard the classes,
   then defend where `total()` lives.)
2. "Why not just use a dict `{item: qty}` and a function `total(cart)`?" (Discuss anemic
   models and encapsulation.)
3. "A teammate wants a `PricingService` that takes an `Order`. Argue for or against."
4. "How do you prevent an order from being marked ready before it's paid?"
5. "What's the difference between `MenuItem` and `OrderLine`, and why do both exist?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
