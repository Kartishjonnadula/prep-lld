# DAY 15 — The Strategy Pattern

> Week 3 · Phase 3 (Patterns) · Prereq: Week 2 (SOLID, especially OCP) · Est. 60–75 min

---

## 1. Learning Objective

By the end of today you should be able to recognize the smell of **a family of
interchangeable algorithms hiding inside an `if/elif` ladder**, and refactor it into a
design where each algorithm is a first-class thing you can add, swap, and test in
isolation — *without touching the code that uses it*.

You should also be able to say, out loud in an interview, **when Strategy is overkill**
and a plain function or a dict lookup is the correct Python answer.

---

## 2. Mental Model

Strategy is **"pluggable behavior."** The object that has a job to do doesn't hard-code
*how* the job is done — it holds a reference to a **replaceable component** that knows how.

**Analogy — a power drill.** The drill is the *context*. The drill bits are *strategies*.
The drill knows how to spin and apply torque; it delegates the actual "make a hole" /
"drive a screw" work to whichever bit is attached. You swap bits without rebuilding the
drill. New bit? The drill doesn't change at all.

> Strategy answers one question: **"Same job, many ways to do it — how do I make the
> 'way' a swappable part?"**

---

## 3. Why This Matters in Senior Interviews

`if/elif` on a *type* or *mode* is the single most common junior smell in an LLD round.
The moment your pricing/shipping/routing/compression logic branches on a category, an
interviewer is watching to see whether you:

- notice that **adding a case means editing existing, tested code** (an OCP violation), and
- reach for the *smallest* abstraction that fixes it — not a 5-class cathedral.

The senior signal is **calibration**: you know Strategy, but you also know that in Python
a dict of functions often *is* the Strategy pattern, minus the ceremony.

---

## 4. Concept

### The scenario: shipping cost

An e-commerce checkout must compute shipping cost. Three modes exist today: `GROUND`,
`AIR`, `SEA`. Each has different math. The naive first cut:

```python
def shipping_cost(mode: str, weight_kg: float, distance_km: float) -> float:
    if mode == "GROUND":
        return 5.0 + 0.5 * weight_kg + 0.01 * distance_km
    elif mode == "AIR":
        return 20.0 + 2.0 * weight_kg + 0.05 * distance_km
    elif mode == "SEA":
        return 15.0 + 0.2 * weight_kg + 0.001 * distance_km
    else:
        raise ValueError(f"Unknown mode: {mode}")
```

It works. Ship it? Let's feel the pain first.

### Where it hurts

- **Adding `DRONE` shipping** means editing this function — reopening tested code (OCP).
- The function **grows unbounded**; each branch may need its own helper state, config,
  surcharge tables. Soon it's 200 lines.
- You **cannot unit-test AIR pricing in isolation** without going through the dispatcher.
- If pricing for one mode needs a dependency (a fuel-surcharge API), you now inject that
  dependency into a function that *also* handles two modes that don't need it.
- The same `if mode == ...` ladder tends to **get copy-pasted** for delivery-estimate,
  for label generation, for insurance. Now the enum is duplicated in five places.

The core problem: **a family of algorithms is welded to the code that selects among them.**

### The abstraction

What varies is the *cost formula*. What stays constant is *"given weight and distance,
produce a cost."* Extract that stable shape into an interface, and make each formula an
object (or a function) that satisfies it. The caller depends on the *shape*, not the
concrete formula.

That is the **Strategy pattern**.

---

## 5. Guided Reasoning — YOUR TURN

Do not skip to the solution. Answer these first (in chat or `exercises/`):

1. **Name the stable interface.** What is the single method every shipping strategy must
   provide? What are its inputs and its output? Write the signature.

2. **Who selects the strategy?** When a `Cart` needs to check out, where does the decision
   "use AIR" come from — is the strategy passed in, looked up, or chosen by the cart? What
   are the trade-offs of each?

3. **State-carrying strategies.** AIR shipping needs a live fuel-surcharge rate fetched
   from a service. GROUND needs nothing. How does your interface accommodate a strategy
   that has dependencies without forcing the stateless ones to carry them?

4. **The Python question.** In Java you'd make an interface + 3 classes. In Python, a
   strategy could just be a *function* `(weight, distance) -> cost`. When is the class
   version worth it, and when is a function (or a `dict[str, Callable]`) strictly better?

5. **When is Strategy wrong?** If there will only *ever* be one algorithm, or the branches
   differ by a single constant, is Strategy justified? What's the cost of the pattern?

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Class Modeling

```mermaid
classDiagram
    class ShippingStrategy {
        <<interface>>
        +cost(weight_kg, distance_km) float
    }
    class GroundShipping {
        +cost(weight_kg, distance_km) float
    }
    class AirShipping {
        -fuel_surcharge_provider
        +cost(weight_kg, distance_km) float
    }
    class SeaShipping {
        +cost(weight_kg, distance_km) float
    }
    class Cart {
        -items
        -strategy ShippingStrategy
        +set_strategy(s)
        +checkout() Receipt
    }

    ShippingStrategy <|.. GroundShipping
    ShippingStrategy <|.. AirShipping
    ShippingStrategy <|.. SeaShipping
    Cart o--> ShippingStrategy : delegates
```

The key relationship is the **hollow diamond** (`o-->`): `Cart` *has-a* strategy but does
not own its lifecycle — the strategy is injected. The `Cart` depends only on the
`<<interface>>`, never on a concrete class. Adding `DroneShipping` touches zero existing
classes.

### Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Cart
    participant Strategy as AirShipping
    participant Fuel as FuelSurchargeProvider

    Client->>Cart: set_strategy(AirShipping(fuel))
    Client->>Cart: checkout()
    Cart->>Cart: weight = sum(items)
    Cart->>Strategy: cost(weight, distance)
    Strategy->>Fuel: current_rate()
    Fuel-->>Strategy: 0.12
    Strategy-->>Cart: 47.30
    Cart-->>Client: Receipt(shipping=47.30)
```

Note the `Cart` never learns *how* AIR pricing works — it sends one message and receives
a number. The fuel dependency is entirely encapsulated inside `AirShipping`.

### Design Decisions

- **Interface via `Protocol`, not just `ABC`.** Because a strategy is "anything callable
  with the right shape," `Protocol` gives us structural typing: a plain function *and* a
  class instance can both satisfy it. We show both.
- **Dependency injection over the strategy.** `AirShipping` takes its `FuelSurchargeProvider`
  in `__init__`. Stateless strategies (`GroundShipping`) take nothing. The interface stays
  clean — dependencies live in constructors, not method signatures.
- **The context (`Cart`) is open for extension, closed for modification.** New strategy =
  new class, no edit to `Cart`.

### Python Implementation

```python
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
```

#### Option B — strategies as first-class functions

When a strategy is *stateless* and *single-method*, a class is ceremony. Python functions
are objects; a function *is* a strategy.

```python
from typing import Callable

ShippingFn = Callable[[float, float], float]

def ground(weight: float, distance: float) -> float:
    return 5.0 + 0.5 * weight + 0.01 * distance

def sea(weight: float, distance: float) -> float:
    return 15.0 + 0.2 * weight + 0.001 * distance

@dataclass
class CartFn:
    weight_kg: float
    distance_km: float
    strategy: ShippingFn

    def shipping_cost(self) -> float:
        return round(self.strategy(self.weight_kg, self.distance_km), 2)

cart = CartFn(10, 500, strategy=ground)
```

For AIR (which needs state), use a closure or `functools.partial`:

```python
def make_air(fuel: FuelSurchargeProvider) -> ShippingFn:
    def air(weight: float, distance: float) -> float:
        base = 20.0 + 2.0 * weight + 0.05 * distance
        return base * (1 + fuel.current_rate())
    return air

cart.strategy = make_air(FlatFuel())
```

#### Option C — dict dispatch (when selection is by key)

If the caller only ever has a *string key* (from a request/config) and strategies are
stateless, the entire pattern collapses to a lookup table:

```python
STRATEGIES: dict[str, ShippingFn] = {
    "GROUND": ground,
    "SEA": sea,
    "AIR": make_air(FlatFuel()),
}

def shipping_cost(mode: str, weight: float, distance: float) -> float:
    try:
        return STRATEGIES[mode](weight, distance)
    except KeyError:
        raise ValueError(f"Unknown mode: {mode}")
```

Adding `DRONE` = one line in the dict. **No `if/elif`, and it's open for extension.** This
is Strategy — the pattern is the *idea* (pluggable behavior via a stable interface), not
the class hierarchy.

### Code Walkthrough

- `ShippingStrategy` is a `Protocol`, so `GroundShipping`, a bare function, and a closure
  *all* satisfy it without inheritance. This is the Pythonic edge over Java.
- `Cart` holds a `strategy` field and calls it — it is the **context**. It never branches
  on type. Swapping `cart.strategy` at runtime changes behavior with no other change.
- `AirShipping` demonstrates the one case classes clearly beat functions: it carries a
  **dependency** (`fuel`) and could carry more state (caching, config). A closure can do
  this too, but a class makes the state explicit and testable.
- The dict-dispatch version shows the collapse: when strategies are stateless and chosen
  by key, the "pattern" is 5 lines.

### Senior Discussion

- **Strategy vs. polymorphism.** Strategy *is* polymorphism used deliberately to make an
  algorithm swappable and injectable. The distinguishing feature is that the varying
  behavior is a *separate object the context holds*, not a subclass of the context itself.
- **Strategy vs. State (Day 18).** Structurally identical (context delegates to a swappable
  object). The *intent* differs: Strategy's strategies are chosen by the client and don't
  know about each other; State's states transition among themselves and drive the change.
- **Injection point.** Passing the strategy into the constructor (constructor injection)
  is usually cleaner than a setter, because it makes the `Cart` valid on construction. Use
  a setter only when the strategy genuinely changes over an object's lifetime.
- **Testing win.** You can test `AirShipping.cost` with a fake `FuelSurchargeProvider`
  returning `0.0` — no `Cart`, no dispatcher. That isolation is the payoff.

### Refactoring Exercise

Here is real "before" code. Refactor it.

```python
class InvoiceGenerator:
    def total(self, subtotal, customer_type, country):
        if customer_type == "RETAIL":
            discount = 0
        elif customer_type == "WHOLESALE":
            discount = 0.1 if subtotal > 1000 else 0.05
        elif customer_type == "VIP":
            discount = 0.2
        else:
            discount = 0
        taxed = subtotal * (1 - discount)
        if country == "US":
            tax = 0.08
        elif country == "DE":
            tax = 0.19
        elif country == "IN":
            tax = 0.18
        else:
            tax = 0
        return taxed * (1 + tax)
```

Tasks:
1. Identify the **two independent families of algorithms** tangled in one method.
2. Extract each into a Strategy (`DiscountPolicy`, `TaxPolicy`). Pick class vs. dict
   dispatch for each and justify.
3. Make `InvoiceGenerator` depend only on the two interfaces. Show that adding a `STUDENT`
   discount and a `FR` tax touches zero existing code.

### Interview Questions

1. "You have `if/elif` branching on a payment method. Walk me through refactoring to
   Strategy. When would you *not* bother?"
2. "In Python, when is a `dict[str, Callable]` a better Strategy than an ABC hierarchy?
   When is the class version actually necessary?"
3. "Your strategy needs a database connection. Where does that dependency go, and why not
   in the method signature?"
4. "What's the difference between Strategy and the State pattern? They look identical on a
   class diagram."
5. "A colleague introduced Strategy for a mode that has exactly one implementation 'for
   future flexibility.' Critique this."

</details>
