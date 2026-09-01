# DAY 18 — The State Pattern

> Week 3 · Phase 3 (Patterns) · Prereq: Day 15 (Strategy), OCP, polymorphism · Est. 60–75 min

---

## 1. Learning Objective

By the end of today you should be able to spot the smell of **an object whose behavior
depends on its internal mode, implemented as `if/elif self._state == ...` sprinkled through
every method**, and refactor it so that each state is a separate object that owns its own
transition and behavior logic.

You should also know when a simple `Enum` + guard clauses is *enough*, and when the full
State pattern earns its weight.

---

## 2. Mental Model

State is **"an object that changes its class."** The object's behavior shifts so
dramatically between modes that it *seems* like it becomes a different type. Instead of
branching on a flag, you delegate to a state object — and *swap the delegate* when the
state changes.

**Analogy — a traffic light.** A traffic light has three states: Red, Green, Yellow. The
*light itself* (the metal box, the context) doesn't change — but its behavior (which lanes
flow, how long it stays, what happens when the timer fires) changes completely depending on
which state it's in. Each colored lens is a "state object" that knows its own rules and
knows which color comes next.

> State answers: **"My object behaves like N different types depending on mode. How do I
> avoid an `if` ladder in every method?"**

---

## 3. Why This Matters in Senior Interviews

Order lifecycle, document workflow, game character modes, connection state — these are
*everywhere* in real systems and in interviews. Juniors write:

```python
def ship(self):
    if self._status == "PLACED":
        raise Error("Not confirmed yet")
    elif self._status == "CONFIRMED":
        self._status = "SHIPPED"
    elif self._status == "SHIPPED":
        raise Error("Already shipped")
    elif self._status == "DELIVERED":
        raise Error("Already delivered")
    elif self._status == "CANCELLED":
        raise Error("Order cancelled")
```

…and then *repeat that 5-way branch* in `confirm()`, `deliver()`, `cancel()`, `refund()`.
The interviewer is looking for the senior who recognizes: "each state has its own rules and
its own transitions — let each state be an object."

---

## 4. Concept

### The scenario: order lifecycle

An e-commerce order passes through states:

```
PLACED → CONFIRMED → SHIPPED → DELIVERED
                 ↘ CANCELLED (from PLACED or CONFIRMED only)
```

Each state allows different actions and transitions:

| State | `confirm()` | `ship()` | `deliver()` | `cancel()` |
|---|---|---|---|---|
| PLACED | → CONFIRMED | ✗ | ✗ | → CANCELLED |
| CONFIRMED | ✗ | → SHIPPED | ✗ | → CANCELLED |
| SHIPPED | ✗ | ✗ | → DELIVERED | ✗ |
| DELIVERED | ✗ | ✗ | ✗ | ✗ |
| CANCELLED | ✗ | ✗ | ✗ | ✗ |

### The naive design

```python
class Order:
    def __init__(self):
        self._status = "PLACED"

    def confirm(self):
        if self._status == "PLACED":
            self._status = "CONFIRMED"
        else:
            raise InvalidTransition(f"Cannot confirm from {self._status}")

    def ship(self):
        if self._status == "CONFIRMED":
            self._status = "SHIPPED"
        else:
            raise InvalidTransition(f"Cannot ship from {self._status}")

    def deliver(self):
        if self._status == "SHIPPED":
            self._status = "DELIVERED"
        else:
            raise InvalidTransition(f"Cannot deliver from {self._status}")

    def cancel(self):
        if self._status in ("PLACED", "CONFIRMED"):
            self._status = "CANCELLED"
        else:
            raise InvalidTransition(f"Cannot cancel from {self._status}")
```

### Where it hurts

- **Adding a state (`RETURNED`)** requires editing every single method to add a branch.
- **Adding an action (`refund()`)** requires a new method with an N-way branch.
- **States × actions = an N×M matrix** of branches spread across M methods, each checking
  N states. Bug surface area grows multiplicatively.
- **Transition logic is scattered** — to understand "what can happen in CONFIRMED?" you
  have to read *every* method and find the `CONFIRMED` branch.
- **Side effects (send email on ship, log on cancel) get stuffed** into branches, making
  them longer and tangling concerns.

The core problem: **each state's behavior is scattered across every method instead of
being cohesive in one place.**

### The abstraction

What if each state were an object that implements the same set of actions? The `Order`
(context) holds a reference to its current state object. When you call `order.ship()`, it
delegates to `self._state.ship(order)`. The state object either performs the transition
(setting `order`'s state to a new state object) or raises an error. Adding a new state =
adding a new class. Adding a new action = adding a method to the interface.

That is the **State pattern**.

---

## 5. Guided Reasoning — YOUR TURN

1. **The interface.** What methods does every state object need? List them. Should invalid
   transitions raise an exception, return a failure, or silently no-op?

2. **Who triggers transitions?** Does the *context* (`Order`) decide the next state, or
   does the *current state object* set the new state on the context? What are the
   trade-offs?

3. **Where do side effects go?** When the order moves to `SHIPPED`, an email must be sent.
   Does the state object do it? Or does the context do it after the transition? Consider
   testability and SRP.

4. **State vs. Strategy.** The class diagrams look identical. What's the conceptual
   difference? Who chooses the delegate — the client (Strategy) or the object itself (State)?

5. **When is an Enum enough?** If the order's *only* state-dependent behavior is "which
   transitions are legal," with no per-state side effects or complex logic, do you need
   state objects? Could you use a transition table (`dict[(State, Action), State]`) instead?

6. **State objects: singletons or fresh instances?** Are states stateless (shared) or do
   they carry data (e.g., `ShippedState` stores a tracking number)? What changes?

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Class Modeling

```mermaid
classDiagram
    class OrderState {
        <<interface>>
        +confirm(ctx: Order)
        +ship(ctx: Order)
        +deliver(ctx: Order)
        +cancel(ctx: Order)
        +name() str
    }
    class PlacedState
    class ConfirmedState
    class ShippedState
    class DeliveredState
    class CancelledState
    class Order {
        -state OrderState
        +confirm()
        +ship()
        +deliver()
        +cancel()
        +status() str
    }

    OrderState <|.. PlacedState
    OrderState <|.. ConfirmedState
    OrderState <|.. ShippedState
    OrderState <|.. DeliveredState
    OrderState <|.. CancelledState
    Order --> OrderState : delegates to
    PlacedState ..> ConfirmedState : transitions to
    PlacedState ..> CancelledState : transitions to
    ConfirmedState ..> ShippedState : transitions to
    ConfirmedState ..> CancelledState : transitions to
    ShippedState ..> DeliveredState : transitions to
```

### State Transition Diagram

```mermaid
stateDiagram-v2
    [*] --> Placed
    Placed --> Confirmed : confirm()
    Placed --> Cancelled : cancel()
    Confirmed --> Shipped : ship()
    Confirmed --> Cancelled : cancel()
    Shipped --> Delivered : deliver()
    Delivered --> [*]
    Cancelled --> [*]
```

### Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Order
    participant S1 as PlacedState
    participant S2 as ConfirmedState

    Client->>Order: confirm()
    Order->>S1: confirm(order)
    S1->>Order: set_state(ConfirmedState())
    S1-->>Order: (done)
    Order-->>Client: ok

    Client->>Order: ship()
    Order->>S2: ship(order)
    Note over S2: transition to ShippedState
    S2->>Order: set_state(ShippedState())
```

### Design Decisions

- **State objects handle transitions.** Each state knows which states it can transition to.
  The `Order` is a thin delegator — it doesn't know the state graph. This keeps transition
  logic cohesive (all CONFIRMED behavior in one class).
- **Default methods raise.** The base class provides a default "invalid transition" for all
  actions. Concrete states override only valid ones. Adding a new action to the base means
  no state suddenly allows it by accident.
- **States are stateless singletons (optional).** Since our states carry no per-order data,
  they can be shared. If `ShippedState` needed a tracking number, it would carry instance
  data and be created fresh per order.
- **Side effects via hooks.** We call `_on_enter()` on the new state after setting it.
  This keeps side effects (email, logging) in the state class but separable from the
  transition logic.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod


class InvalidTransition(Exception):
    pass


class OrderState(ABC):
    """Base state with default 'not allowed' for every action."""

    @property
    @abstractmethod
    def name(self) -> str: ...

    def confirm(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot confirm from {self.name}")

    def ship(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot ship from {self.name}")

    def deliver(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot deliver from {self.name}")

    def cancel(self, ctx: Order) -> None:
        raise InvalidTransition(f"Cannot cancel from {self.name}")

    def on_enter(self, ctx: Order) -> None:
        """Hook for side effects on entering this state."""
        pass


class PlacedState(OrderState):
    @property
    def name(self) -> str:
        return "PLACED"

    def confirm(self, ctx: Order) -> None:
        ctx._set_state(ConfirmedState())

    def cancel(self, ctx: Order) -> None:
        ctx._set_state(CancelledState())


class ConfirmedState(OrderState):
    @property
    def name(self) -> str:
        return "CONFIRMED"

    def ship(self, ctx: Order) -> None:
        ctx._set_state(ShippedState())

    def cancel(self, ctx: Order) -> None:
        ctx._set_state(CancelledState())


class ShippedState(OrderState):
    @property
    def name(self) -> str:
        return "SHIPPED"

    def deliver(self, ctx: Order) -> None:
        ctx._set_state(DeliveredState())

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: shipment email sent")


class DeliveredState(OrderState):
    @property
    def name(self) -> str:
        return "DELIVERED"

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: delivery confirmed")


class CancelledState(OrderState):
    @property
    def name(self) -> str:
        return "CANCELLED"

    def on_enter(self, ctx: Order) -> None:
        print(f"[notify] Order {ctx.order_id}: order cancelled, refund initiated")


# ---- Context ----

class Order:
    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
        self._state: OrderState = PlacedState()

    @property
    def status(self) -> str:
        return self._state.name

    def _set_state(self, new_state: OrderState) -> None:
        old = self._state.name
        self._state = new_state
        self._state.on_enter(self)
        print(f"  Order {self.order_id}: {old} → {new_state.name}")

    def confirm(self) -> None:
        self._state.confirm(self)

    def ship(self) -> None:
        self._state.ship(self)

    def deliver(self) -> None:
        self._state.deliver(self)

    def cancel(self) -> None:
        self._state.cancel(self)


# ---- Demo ----

if __name__ == "__main__":
    o = Order("ORD-001")
    print(f"Status: {o.status}")   # PLACED

    o.confirm()                     # PLACED → CONFIRMED
    o.ship()                        # CONFIRMED → SHIPPED (email sent)
    o.deliver()                     # SHIPPED → DELIVERED

    o2 = Order("ORD-002")
    o2.cancel()                     # PLACED → CANCELLED

    o3 = Order("ORD-003")
    o3.confirm()
    try:
        o3.confirm()                # Already confirmed → error
    except InvalidTransition as e:
        print(f"  Expected: {e}")
```

### When Enum + transition table is enough

If you only need valid-transition checking with no per-state side effects:

```python
from enum import Enum, auto

class Status(Enum):
    PLACED = auto()
    CONFIRMED = auto()
    SHIPPED = auto()
    DELIVERED = auto()
    CANCELLED = auto()

TRANSITIONS: dict[tuple[Status, str], Status] = {
    (Status.PLACED, "confirm"): Status.CONFIRMED,
    (Status.PLACED, "cancel"): Status.CANCELLED,
    (Status.CONFIRMED, "ship"): Status.SHIPPED,
    (Status.CONFIRMED, "cancel"): Status.CANCELLED,
    (Status.SHIPPED, "deliver"): Status.DELIVERED,
}

class SimpleOrder:
    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
        self.status = Status.PLACED

    def transition(self, action: str) -> None:
        key = (self.status, action)
        if key not in TRANSITIONS:
            raise InvalidTransition(f"Cannot {action} from {self.status.name}")
        self.status = TRANSITIONS[key]
```

This is 15 lines, fully correct, and easy to visualize. **Use the full State pattern when
states carry behavior, side effects, or complex per-state logic. Use the table when you
just need transition guards.**

### Code Walkthrough

- **Default-deny base class.** `OrderState` makes every action raise by default. Concrete
  states override only their valid transitions. This means adding a new state can't
  accidentally allow an action you forgot to block — safety by default.
- **`_set_state` is the hinge.** It swaps the delegate, calls `on_enter`, and logs. All
  transitions go through this point, making it a natural place for aspect-like concerns
  (audit logging, event emission).
- **States create successors.** `PlacedState.confirm()` creates `ConfirmedState()` — the
  state graph lives in the state classes, not in `Order`. To understand "what happens
  from CONFIRMED?", read one class.
- **The Enum table** is the pragmatic alternative: same correctness, less ceremony, but
  no hook for per-state behavior.

### Senior Discussion

- **State vs. Strategy.** Structurally identical (context delegates to a swappable object).
  *Intent* differs: Strategy's strategies are chosen by the *client* and don't know about
  each other. State's states know the graph and trigger their own replacements. Strategy =
  algorithm choice; State = lifecycle management.
- **Guard against state explosion.** If you have 20 states × 15 actions, the State pattern
  produces 20 classes, each with 15 methods (mostly raising). At that scale, a transition
  table + side-effect hooks may be cleaner. State pattern shines at 3–8 states.
- **Stateful states.** If `ShippedState` needs a tracking number, pass it in the
  constructor: `ctx._set_state(ShippedState(tracking="1Z999"))`. The state object now
  carries per-instance data, which is hard to do with the Enum table approach.
- **Event sourcing connection.** Each transition is a domain event. In production, the
  `_set_state` hook is where you'd append to an event log.

### Refactoring Exercise

```python
class Document:
    def __init__(self):
        self._state = "DRAFT"
    def submit(self):
        if self._state == "DRAFT":
            self._state = "PENDING_REVIEW"
        elif self._state == "PENDING_REVIEW":
            raise Error("Already submitted")
        elif self._state == "APPROVED":
            raise Error("Already approved")
        elif self._state == "REJECTED":
            self._state = "PENDING_REVIEW"  # resubmit
    def approve(self):
        if self._state == "PENDING_REVIEW":
            self._state = "APPROVED"
        else:
            raise Error("Can only approve from review")
    def reject(self):
        if self._state == "PENDING_REVIEW":
            self._state = "REJECTED"
        else:
            raise Error("Can only reject from review")
```

Tasks:
1. Draw the state transition diagram.
2. Refactor using the State pattern.
3. Add an `on_enter` hook that logs "document published" when entering `APPROVED`.
4. Decide: at 4 states and 3 actions, is the pattern justified or would the Enum table
   suffice? Argue both sides.

### Interview Questions

1. "Walk me through the State pattern using an example. When does it beat an `if/elif`?"
2. "State and Strategy have identical class diagrams. How do you distinguish them?"
3. "When does a simple transition table outperform the State pattern?"
4. "If a state needs data (e.g., a tracking number), how do you model that?"
5. "How would you test state transitions exhaustively? How many tests do you need?"
6. "Can you combine State with Observer — emit an event on every transition?"

</details>
