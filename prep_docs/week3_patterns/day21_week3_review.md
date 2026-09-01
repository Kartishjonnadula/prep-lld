# DAY 21 — Week 3 Review: Pattern Judgment

> Week 3 · Phase 3 (Patterns) · Prereq: Days 15–20 · Est. 75–90 min

---

## 1. Learning Objective

This week you learned Strategy, Factory, State, and Observer, plus two full LLD problems
(Deck of Cards, Vending Machine). Today is not about learning new patterns — it's about
**judgment**: recognizing when a pattern fits, when it's overkill, and how patterns
*combine* in real systems.

The senior differentiator is not knowing patterns — it's knowing **when NOT to use them.**

---

## 2. Mental Model

Patterns are **answers to recurring design problems**. If you can't name the *problem* a
pattern solves, you shouldn't reach for it. The failure mode of intermediate engineers is
**pattern-driven design** — starting from "let's use a Factory" instead of "creation is
duplicated across call sites."

> The correct order is always: **problem → pain → smallest abstraction that removes the
> pain**. The pattern is the *output*, never the *input*.

Quick reference — the trigger for each Week 3 pattern:

| Pattern | Trigger (the problem) | Smallest Python form |
|---|---|---|
| Strategy | Family of interchangeable algorithms behind `if/elif` | `dict[str, Callable]` |
| Factory | Object creation logic duplicated / concrete types leaking | registry dict |
| State | Behavior changes by mode; `if state ==` in every method | Enum + transition table |
| Observer | One change must notify N unknown consumers | list of callbacks |

---

## 3. Why This Matters in Senior Interviews

Interviewers deliberately plant *bait*: "we might add more payment types later" (tempting
you to over-abstract), or "just make it work" (tempting you to under-abstract). The senior
calibrates to actual, present requirements and states assumptions explicitly. Pattern
*overuse* is a red flag as strong as pattern *ignorance*.

---

## 4. Concept Recap (skim, then test yourself)

- **Strategy vs. State:** identical diagrams; Strategy's delegate is chosen by the client
  and strategies don't know each other; State's states know the graph and swap themselves.
- **Factory family:** Simple Factory (one function, key→type), Factory Method (subclass
  hook), Abstract Factory (family of consistent products). In Python, mostly a dict.
- **Observer:** synchronous in-process pub/sub; watch for lapsed-listener leaks (weak refs)
  and error isolation.
- **Iterator (Deck):** `__iter__`/`__next__` give idiomatic traversal for free.

---

## 5. Guided Reasoning — YOUR TURN

### 5a. Pattern Recognition Drill

For each scenario, answer: **which pattern (if any)? What's the trigger? Or is no pattern
warranted?** Justify in one or two sentences. Do NOT peek at the solution.

1. A tax calculator picks a formula based on the customer's country code. There are ~40
   countries, and new ones are added a few times a year.

2. A game character can be Normal, PoweredUp, or Invincible. In each mode, `take_damage()`,
   `move()`, and `attack()` behave differently, and hitting a power-up or a timer switches
   modes.

3. A `Logger` writes to a file. There is exactly one logger and it will only ever write to
   a file for the foreseeable future.

4. A shopping cart's total must be recomputed and shown in the header badge, the checkout
   summary, and sent to an analytics service whenever an item is added or removed.

5. You need to construct either a `MySQLConnection` or a `PostgresConnection` depending on
   a config string, and this decision currently appears in six different modules.

### 5b. Concept Quiz

1. Strategy and State have the same class diagram. Give the *one* sentence that
   distinguishes them.
2. When is a `dict[str, Callable]` strictly better than an ABC-based Strategy hierarchy in
   Python? When is it not?
3. What is the lapsed-listener problem, and what's the trade-off of fixing it with weak
   references?
4. Name one situation where introducing a Factory is *over-engineering*.
5. In the State pattern, where should the transition logic live — the context or the state
   objects? Why?

### 5c. Design Drill — E-commerce Discount System

Design a discount system for a checkout. Requirements:

- Multiple discount types: percentage-off, fixed-amount-off, buy-one-get-one, and
  loyalty-tier discounts.
- Discounts are selected based on a coupon code or the customer's tier.
- New discount types are added regularly by the marketing team.
- Some orders qualify for *multiple stackable* discounts applied in a defined order.

Design the classes. Decide which pattern(s) apply and whether they combine. Sketch the
class diagram (you can do this on paper / in chat).

### 5d. Code Review — Spot the Flaws

Critique this code. What's wrong? How would you fix it?

```python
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
```

### 5e. Senior Trade-off Question

> "A teammate's PR introduces `AbstractStrategyFactory`, `StrategyRegistry`,
> `ObserverManager`, and a `StateContextBuilder` to implement a feature that computes a
> discount and logs it. The feature is ~30 lines of actual logic. How do you handle this
> in review?"

Write your response as if talking to the teammate.

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### 5a. Pattern Recognition — Answers

1. **Strategy, via a registry dict.** Trigger: a family of interchangeable formulas
   selected by key, with frequent additions (OCP pressure). 40 stateless formulas → a
   `dict[str, Callable]` or a registry, *not* 40 classes. Full class hierarchy would be
   over-engineering.

2. **State.** Trigger: behavior of multiple methods changes by mode, and the modes
   transition among themselves (power-up, timer). Classic State — each mode is an object
   owning its own `take_damage`/`move`/`attack` and its transitions.

3. **No pattern.** One logger, one destination, no anticipated change. Just instantiate it.
   Introducing a Factory or Strategy "for flexibility" is speculative generality (YAGNI).
   If a second destination appears later, refactor then.

4. **Observer.** Trigger: one state change (cart contents) must notify multiple unknown
   consumers (header, summary, analytics) without the cart coupling to each. In-process
   Observer fits; if analytics is remote/high-volume, hand off to a queue.

5. **Factory (registry).** Trigger: the same creation decision (`if config == "mysql"`)
   is duplicated across six modules — DRY + DIP violation. Centralize into one factory the
   six modules call. Simple Factory / registry, not Abstract Factory (single product).

### 5b. Concept Quiz — Answers

1. **Strategy's delegate is chosen externally by the client and strategies are unaware of
   each other; State's states know the transition graph and replace themselves on the
   context.** Intent: algorithm selection vs. lifecycle management.

2. A `dict[str, Callable]` is better when strategies are **stateless, single-method, and
   selected by key** — less ceremony, self-registering. It's *not* better when strategies
   **carry dependencies/state**, need multiple methods, or benefit from explicit typing and
   testable classes (then use classes / `Protocol`).

3. **Lapsed listener:** the subject holds strong references to observers, keeping dead
   observers alive (memory leak) and still calling them. **Weak references** (`WeakSet`)
   auto-drop collected observers, but make lifetimes implicit and break on bound
   methods/lambdas (collected immediately unless kept alive).

4. Over-engineering examples: a Factory for a **single product type**; an
   `AbstractXFactory` with **one** concrete implementation; a factory when callers already
   receive the instance via **dependency injection**.

5. **In the state objects.** Each state owns which states it can transition to, keeping
   per-state behavior cohesive (read one class to understand one state). The context is a
   thin delegator and doesn't know the graph.

### 5c. Design Drill — Solution

Two patterns combine cleanly here.

```mermaid
classDiagram
    class Discount {
        <<interface>>
        +apply(order_total) float
        +name() str
    }
    class PercentageDiscount
    class FixedAmountDiscount
    class BogoDiscount
    class LoyaltyDiscount
    class DiscountFactory {
        -registry dict
        +register(code, factory)
        +create(code) Discount
    }
    class DiscountEngine {
        -discounts list~Discount~
        +add(discount)
        +total(order) float
    }

    Discount <|.. PercentageDiscount
    Discount <|.. FixedAmountDiscount
    Discount <|.. BogoDiscount
    Discount <|.. LoyaltyDiscount
    DiscountFactory ..> Discount : creates
    DiscountEngine o--> Discount : applies in order
```

- **Strategy** — each discount is an interchangeable algorithm (`apply(total) -> total`).
- **Factory** — a registry maps coupon codes / tiers to discount instances; marketing adds
  a new discount by registering a class, touching zero existing code.
- **Composition (chain)** — `DiscountEngine` holds an *ordered list* of discounts and
  folds them: `reduce(lambda t, d: d.apply(t), discounts, order_total)`. Stacking order is
  explicit.

```python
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
```

**Key judgment:** Strategy + Factory + composition is the right amount. We did *not* add
State (discounts have no lifecycle) or Observer (no fan-out). Stacking order is an explicit
list, not a hidden pattern.

### 5d. Code Review — Flaws & Fixes

**`NotificationFactory`:**
- Returns `None` for any unknown kind (implicit fall-through) — should raise `ValueError`.
- With one product type it's premature — but as a *seam* it's defensible if more are
  imminent. Fix: registry dict + explicit error; document why the factory exists.

**`PriceObserver`:**
- **`_observers` is a class-level list** — *all* instances share one global observer list.
  This is a shared-mutable-state bug. Fix: initialize `self._observers = []` in `__init__`.
- No error isolation — one failing observer breaks the loop. Wrap `update` in try/except.
- No `unsubscribe` and strong refs → lapsed-listener leak risk.

**`ShippingContext`:**
- `if self.mode == ...` — the exact Strategy smell. Adding a mode edits this method (OCP).
  Fix: inject a `ShippingStrategy` (class or callable) instead of a mode string.

### 5e. Senior Trade-off — Model Response

> "The feature is 30 lines but the PR adds five abstraction layers. Each of those
> abstractions solves a problem we don't have yet: `AbstractStrategyFactory` with one
> strategy, an `ObserverManager` with no second observer, a `StateContextBuilder` with no
> real states. That's speculative generality — it adds indirection, makes the code harder
> to read and debug, and locks in a shape before we know the real requirements.
>
> My rule: introduce a pattern when a *concrete, present* pain justifies it — duplicated
> creation, an `if/elif` we're actively extending, real fan-out. Right now none of those
> exist. I'd ship the 30 lines as a plain function (or a single small class), with a
> comment noting where we'd add a Strategy *if* a second discount algorithm shows up.
>
> If we genuinely expect three more discount types next sprint, let's talk about a registry
> — but even then it's one dict, not four manager classes. Patterns are cheap to add later
> and expensive to remove. Let's earn them."

Key senior points made: (1) patterns answer present problems, not imagined ones; (2)
indirection has a real cost (readability, debuggability); (3) refactoring toward a pattern
later is cheap; (4) calibrate abstraction to actual requirements; (5) deliver the critique
constructively with a concrete alternative.

### Week 3 Self-Assessment

You're ready for Week 4 if you can:
- [ ] Name the *trigger problem* for Strategy, Factory, State, Observer without notes.
- [ ] Explain Strategy vs. State in one sentence.
- [ ] Give the Pythonic minimal form of each (dict, registry, table, callback list).
- [ ] Identify at least two "when NOT to use" cases per pattern.
- [ ] Refactor an `if/elif` ladder to Strategy and a state-flag mess to State live.
- [ ] Argue against pattern overuse with concrete reasoning.

Log any unchecked box in `DESIGN_JOURNAL.md` as a weak area for spaced repetition.

</details>
