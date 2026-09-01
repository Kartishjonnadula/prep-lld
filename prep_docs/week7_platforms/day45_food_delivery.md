# Day 45 — Food Delivery (DoorDash): Full LLD

> Week 7 · Day 45 · Estimated 120–150 min
> Prereq: Days 43–44 (matching/dispatch, State machine, Observer), Week 3 (patterns), Week 4 (concurrency).
> Full pipeline: vague Requirements → Use Cases → Entities → Responsibilities → Relationships → Interfaces → Class Diagram → Sequence → Patterns → Python → Tests → Concurrency → Trade-offs.

---

## Learning Objective

By the end of this lesson you will be able to:

- Model a **three-sided marketplace** (customer, restaurant, delivery agent) and see why it's harder than a two-sided one.
- Drive a **multi-actor order lifecycle** as a State machine (PLACED → CONFIRMED → PREPARING → READY → PICKED_UP → DELIVERED, plus CANCELLED).
- Reuse the **dispatch/assignment** pattern from ride sharing for agent assignment — recognizing the same shape.
- Apply **Observer** so order tracking notifications fan out to customer, restaurant, and agent without coupling.
- Model a **Cart → Order** flow with correct ownership and pricing.

---

## Mental Model

> **Food delivery is two matching problems chained by a state machine: match a customer's cart to a restaurant's kitchen, then match a ready order to a delivery agent — and everyone watches the order's state change.**

Compared to Uber (two sides: rider, driver), DoorDash has **three sides**: customer, restaurant, agent. The extra side is why the lifecycle is longer and why timing coordination matters: you don't want to dispatch an agent before the food is nearly ready (agent idles), nor too late (food gets cold). The order object is the shared truth all three sides subscribe to.

Two funnels again:
1. **Order funnel:** cart → order placed → restaurant confirms → prep → ready → agent picks up → delivered.
2. **Assignment funnel:** order (near ready) → nearby agents → ranked → offered → accepted (same shape as Day 44's dispatch).

---

## Why This Matters

**In interviews.** DoorDash/food-delivery is a common "design a marketplace" prompt. The senior signal is recognizing you already *have* the tools: it's Uber's dispatch plus a longer state machine plus Observer. Candidates who re-derive everything from scratch waste time; candidates who say "agent assignment is the same reservation problem as driver matching, so I'll reuse that" demonstrate transfer.

**In real systems.** The chained-state-machine-plus-fan-out-notifications shape appears in logistics, fulfillment, ticketing, and any workflow with multiple parties tracking shared progress.

---

## Concept — the pipeline

### Stage 0: Clarify

**Scope:** Solo delivery (one order per agent trip; batching noted as extensibility). One city. Payment stubbed. Menus are static per restaurant. No scheduled orders for now.

**Actors:** Customer, Restaurant, DeliveryAgent, plus the platform (DispatchService).

**Key questions:**
- Who confirms the order — restaurant auto-accepts or manually? (Manual confirm → CONFIRMED state.)
- When do we assign an agent — at placement or when food is nearly ready? (When PREPARING/READY, to avoid idle agents.)
- Can the customer cancel? Until when? (Until PREPARING starts, then it's restaurant/support policy.)
- Pricing: item prices + delivery fee + surge? (Item subtotal + flat delivery fee for now; fee is a Strategy seam.)

> **Bounded scope:** Customer builds a `Cart` from one restaurant's `Menu`, checks out → `Order` (PLACED). Restaurant confirms → CONFIRMED → PREPARING → READY. Platform assigns a `DeliveryAgent` (reuse Day 44 dispatch). Agent picks up → PICKED_UP → DELIVERED. Cancellation legal until PREPARING. Notifications via Observer to all parties. In-memory. Payment/mapping injected + stubbed.

### Stage 1: Use Cases

1. Customer browses a restaurant `Menu`, adds items to a `Cart`.
2. Customer checks out → `Order` created in PLACED, payment authorized (stub).
3. Restaurant confirms → CONFIRMED; begins prep → PREPARING; marks READY.
4. Platform assigns a nearby available agent (offer/accept, reused dispatch).
5. Agent picks up at restaurant → PICKED_UP; delivers → DELIVERED.
6. Customer cancels before PREPARING → CANCELLED (refund stub, agent released if assigned).
7. All parties receive tracking notifications on each state change.
8. No agent available → order waits/retries (bounded); flagged.

### Stage 2: Entities

- **Customer** (id, name, `Location`)
- **Restaurant** (id, name, `Location`, `Menu`, status open/closed)
- **MenuItem** (id, name, price, available)
- **Menu** (restaurant_id, items) — a catalog
- **CartItem** (menu_item, quantity)
- **Cart** (customer, restaurant, items) — mutable, pre-order
- **Order** (id, customer, restaurant, line items, `OrderState`, agent, pricing, timestamps)
- **OrderState** (State machine: PLACED, CONFIRMED, PREPARING, READY, PICKED_UP, DELIVERED, CANCELLED)
- **DeliveryAgent** (id, name, `Location`, `AgentStatus`) — analogous to Driver
- **AgentStatus** (enum: OFFLINE, AVAILABLE, ASSIGNED, DELIVERING)

Behavioral abstractions (interfaces):
- **PricingStrategy** (subtotal + fees)
- **AgentAssignmentStrategy** (rank nearby agents — same shape as MatchingStrategy)
- **AgentLocationIndex** (geo lookup — reuse grid concept)
- **OrderObserver** (Observer for tracking)
- **PaymentService**, **Notifier** (stubs)

### Stage 3: Responsibilities

| Responsibility | Owner | Rationale |
|---|---|---|
| Hold catalog & prices | `Menu` / `MenuItem` | Restaurant's data. |
| Build a pending order | `Cart.add/remove/total` | Mutable pre-order basket. |
| Compute order pricing | `PricingStrategy.price(order)` | Fees vary → Strategy. |
| Enforce order lifecycle | `Order` + `OrderState` | Legality per state; State pattern. |
| Reserve/assign an agent | `DeliveryAgent.reserve()` + `DispatchService` | Same reservation invariant as drivers. |
| Rank nearby agents | `AgentAssignmentStrategy.rank(...)` | Assignment varies → Strategy. |
| Fan out tracking updates | `Order` (subject) → observers | Decouple notifications. |
| Coordinate placement→delivery | `OrderService` (facade) | One coordinator owns the flow. |

### Stage 4: Relationships

- `Cart` **composition** `CartItem`; `Cart` **association** `Customer`, `Restaurant`.
- `Menu` **composition** `MenuItem`; `Restaurant` **composition** `Menu`.
- `Order` **composition** its line items + `pricing` snapshot; **association** `Customer`, `Restaurant`, `DeliveryAgent`.
- `Order` **has-a** `OrderState`.
- `DispatchService` **association** (injected) `AgentLocationIndex`, `AgentAssignmentStrategy`.
- `Order` **aggregation** `OrderObserver` (registered watchers).

### Stage 5: Patterns justified

- **State** — order lifecycle: each state permits different transitions; cancel legality depends on state. Justified.
- **Observer** — three parties + analytics react to state changes. Justified (avoids `Order` importing the push service).
- **Strategy** — pricing (fees/surge) and agent assignment. Justified by variability.
- **Reuse** of Day 44 dispatch/reservation — recognizing the same problem is itself the senior move.
- **Avoid**: no Command, no Builder ceremony for `Cart` (a simple mutable object suffices).

---

## Guided Reasoning (answer before opening the solution)

1. Why is a three-sided marketplace harder to coordinate than Uber's two sides? Give a concrete timing failure.
2. When should the platform assign a delivery agent — at order placement or when the food is nearly ready? Argue the trade-off (agent idle time vs cold food).
3. Which states allow cancellation, and what side effects must each cancellation perform (refund, agent release, kitchen stop)?
4. `Cart` vs `Order`: why keep them as separate objects rather than mutating a single "order" from empty to placed?
5. The delivery-agent reservation is the same invariant as Day 44's driver reservation. State it, and say what you'd literally copy.
6. The restaurant, customer, and agent all need different notification content on `READY`. How does Observer let you do that without `Order` knowing about any of them?
7. Where does the delivery fee live so that a "free delivery promo" never touches the state machine?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class MenuItem {
        +str id
        +str name
        +float price
        +bool available
    }
    class Menu {
        +str restaurant_id
        +dict items
        +get(item_id) MenuItem
    }
    class Restaurant {
        +str id
        +str name
        +Location location
        +Menu menu
        +bool is_open
    }
    class Customer {
        +str id
        +str name
        +Location location
    }
    class CartItem {
        +MenuItem item
        +int qty
        +subtotal() float
    }
    class Cart {
        +Customer customer
        +Restaurant restaurant
        +list items
        +add(menu_item, qty)
        +remove(item_id)
        +subtotal() float
        +checkout() Order
    }
    class OrderState {
        <<abstract>>
        +name() str
        +confirm(order)
        +start_prep(order)
        +ready(order)
        +pick_up(order)
        +deliver(order)
        +cancel(order)
    }
    class Order {
        +str id
        +Customer customer
        +Restaurant restaurant
        +list line_items
        +Pricing pricing
        +DeliveryAgent agent
        +OrderState state
        +add_observer(o)
    }
    class DeliveryAgent {
        +str id
        +Location location
        +AgentStatus status
        +reserve() bool
        +release()
    }
    class PricingStrategy {
        <<interface>>
        +price(subtotal) Pricing
    }
    class AgentAssignmentStrategy {
        <<interface>>
        +rank(location, agents) List~DeliveryAgent~
    }
    class AgentLocationIndex {
        <<interface>>
        +update(agent)
        +nearby(loc, r) List~DeliveryAgent~
    }
    class OrderObserver {
        <<interface>>
        +on_order_event(order, event)
    }
    class OrderService {
        +place_order(cart) Order
        +assign_agent(order)
    }

    Restaurant *-- Menu
    Menu *-- MenuItem
    Cart o-- CartItem
    Cart --> Customer
    Cart --> Restaurant
    Order *-- CartItem
    Order --> Customer
    Order --> Restaurant
    Order --> DeliveryAgent
    Order --> OrderState
    Order o-- OrderObserver
    OrderService --> AgentLocationIndex
    OrderService --> AgentAssignmentStrategy
    OrderService --> PricingStrategy
    OrderState <|-- PlacedState
    OrderState <|-- ConfirmedState
    OrderState <|-- PreparingState
    OrderState <|-- ReadyState
    OrderState <|-- PickedUpState
    OrderState <|-- DeliveredState
    OrderState <|-- CancelledState
```

### Interaction Modeling (Mermaid sequence) — place → deliver

```mermaid
sequenceDiagram
    actor Customer
    participant Cart
    participant OS as OrderService
    participant Order
    actor Restaurant
    participant Dispatch as DispatchService
    actor Agent

    Customer->>Cart: add(items)
    Customer->>Cart: checkout()
    Cart->>OS: place_order(cart)
    OS->>Order: new (PLACED), price()
    Order-->>Customer: on_order_event(PLACED)
    Restaurant->>Order: confirm() -> CONFIRMED
    Restaurant->>Order: start_prep() -> PREPARING
    Restaurant->>Order: ready() -> READY
    Order-->>OS: on READY, trigger assignment
    OS->>Dispatch: assign nearby agent
    Dispatch->>Agent: reserve() (atomic)
    Agent-->>Dispatch: accept
    OS->>Order: set agent
    Agent->>Order: pick_up() -> PICKED_UP
    Order-->>Restaurant: on_order_event(PICKED_UP)
    Agent->>Order: deliver() -> DELIVERED
    Order-->>Customer: on_order_event(DELIVERED)
```

### Design Decisions

1. **Cart and Order are distinct.** `Cart` is mutable and pre-commitment; `Order` is an immutable-ish record created at checkout with a *snapshot* of prices. This prevents a menu price change mid-checkout from silently altering a placed order.
2. **Assignment triggered on READY (or PREPARING near-ready).** We assign when the kitchen signals readiness so the agent arrives just in time — the timing coordination the third side forces.
3. **Agent reservation reuses the driver invariant.** `DeliveryAgent.reserve()` is the same atomic check-and-set from Day 44. We literally reuse the pattern — recognizing it is the point.
4. **State owns side effects.** `PlacedState.cancel` refunds; `PreparingState.cancel` is illegal (kitchen already cooking) — legality per state.
5. **Observer fans out tailored content.** Each observer decides what the event means for its audience. `Order` never imports customer/restaurant/agent notification code.
6. **Pricing is a Strategy.** A promo is a different `PricingStrategy`; the state machine is untouched.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import threading
import itertools


@dataclass(frozen=True)
class Location:
    lat: float
    lng: float


@dataclass
class MenuItem:
    id: str
    name: str
    price: float
    available: bool = True


class Menu:
    def __init__(self, restaurant_id: str, items: list[MenuItem]):
        self.restaurant_id = restaurant_id
        self._items = {i.id: i for i in items}

    def get(self, item_id: str) -> MenuItem:
        item = self._items.get(item_id)
        if item is None or not item.available:
            raise ValueError(f"item {item_id} unavailable")
        return item


@dataclass
class Restaurant:
    id: str
    name: str
    location: Location
    menu: Menu
    is_open: bool = True


@dataclass
class Customer:
    id: str
    name: str
    location: Location


@dataclass
class CartItem:
    item: MenuItem
    qty: int

    def subtotal(self) -> float:
        return round(self.item.price * self.qty, 2)


@dataclass
class Pricing:
    subtotal: float
    delivery_fee: float

    @property
    def total(self) -> float:
        return round(self.subtotal + self.delivery_fee, 2)


class PricingStrategy(ABC):
    @abstractmethod
    def price(self, subtotal: float) -> Pricing: ...


class FlatFeePricing(PricingStrategy):
    def __init__(self, fee: float = 3.99):
        self.fee = fee
    def price(self, subtotal: float) -> Pricing:
        return Pricing(subtotal, self.fee)


class FreeDeliveryPromo(PricingStrategy):
    def price(self, subtotal: float) -> Pricing:
        return Pricing(subtotal, 0.0)


class AgentStatus(Enum):
    OFFLINE = "offline"
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    DELIVERING = "delivering"


class DeliveryAgent:
    def __init__(self, id: str, name: str, location: Location):
        self.id = id
        self.name = name
        self.location = location
        self.status = AgentStatus.AVAILABLE
        self._lock = threading.Lock()

    def reserve(self) -> bool:                # reused invariant from Day 44
        with self._lock:
            if self.status != AgentStatus.AVAILABLE:
                return False
            self.status = AgentStatus.ASSIGNED
            return True

    def release(self) -> None:
        with self._lock:
            self.status = AgentStatus.AVAILABLE

    def start_delivery(self) -> None:
        with self._lock:
            self.status = AgentStatus.DELIVERING


# ---------- Observer ----------

class OrderObserver(ABC):
    @abstractmethod
    def on_order_event(self, order: "Order", event: str) -> None: ...


class CustomerNotifier(OrderObserver):
    def __init__(self): self.log: list[str] = []
    def on_order_event(self, order: "Order", event: str) -> None:
        self.log.append(f"[customer {order.customer.name}] {event}")


class RestaurantDashboard(OrderObserver):
    def __init__(self): self.log: list[str] = []
    def on_order_event(self, order: "Order", event: str) -> None:
        if event in ("CONFIRMED", "PREPARING", "PICKED_UP"):
            self.log.append(f"[restaurant {order.restaurant.name}] {event}")


# ---------- Order State machine ----------

class IllegalTransition(Exception):
    pass


class OrderState(ABC):
    @abstractmethod
    def name(self) -> str: ...
    def confirm(self, o: "Order"): raise IllegalTransition(self.name())
    def start_prep(self, o: "Order"): raise IllegalTransition(self.name())
    def ready(self, o: "Order"): raise IllegalTransition(self.name())
    def pick_up(self, o: "Order"): raise IllegalTransition(self.name())
    def deliver(self, o: "Order"): raise IllegalTransition(self.name())
    def cancel(self, o: "Order"): raise IllegalTransition(self.name())


class PlacedState(OrderState):
    def name(self): return "PLACED"
    def confirm(self, o): o._transition(ConfirmedState(), "CONFIRMED")
    def cancel(self, o): o._refund(); o._transition(CancelledState(), "CANCELLED")


class ConfirmedState(OrderState):
    def name(self): return "CONFIRMED"
    def start_prep(self, o): o._transition(PreparingState(), "PREPARING")
    def cancel(self, o): o._refund(); o._transition(CancelledState(), "CANCELLED")


class PreparingState(OrderState):
    def name(self): return "PREPARING"
    def ready(self, o): o._transition(ReadyState(), "READY")
    # no cancel: kitchen is cooking


class ReadyState(OrderState):
    def name(self): return "READY"
    def pick_up(self, o):
        if o.agent is None:
            raise IllegalTransition("no agent assigned")
        o.agent.start_delivery()
        o._transition(PickedUpState(), "PICKED_UP")


class PickedUpState(OrderState):
    def name(self): return "PICKED_UP"
    def deliver(self, o):
        if o.agent:
            o.agent.release()
        o._transition(DeliveredState(), "DELIVERED")


class DeliveredState(OrderState):
    def name(self): return "DELIVERED"


class CancelledState(OrderState):
    def name(self): return "CANCELLED"


class Order:
    _ids = itertools.count(1)

    def __init__(self, customer: Customer, restaurant: Restaurant,
                 line_items: list[CartItem], pricing: Pricing):
        self.id = f"order-{next(self._ids)}"
        self.customer = customer
        self.restaurant = restaurant
        self.line_items = line_items
        self.pricing = pricing
        self.agent: DeliveryAgent | None = None
        self._state: OrderState = PlacedState()
        self._observers: list[OrderObserver] = []
        self.refunded = False

    @property
    def state_name(self) -> str:
        return self._state.name()

    def add_observer(self, obs: OrderObserver) -> None:
        self._observers.append(obs)

    def _transition(self, new_state: OrderState, event: str) -> None:
        self._state = new_state
        for obs in self._observers:
            obs.on_order_event(self, event)

    def _refund(self) -> None:
        self.refunded = True  # stub

    # delegation
    def confirm(self): self._state.confirm(self)
    def start_prep(self): self._state.start_prep(self)
    def ready(self): self._state.ready(self)
    def pick_up(self): self._state.pick_up(self)
    def deliver(self): self._state.deliver(self)
    def cancel(self):
        if self.agent:               # release agent if one was reserved
            self.agent.release()
        self._state.cancel(self)


# ---------- Cart ----------

class Cart:
    def __init__(self, customer: Customer, restaurant: Restaurant,
                 pricing: PricingStrategy):
        self.customer = customer
        self.restaurant = restaurant
        self.pricing = pricing
        self._items: dict[str, CartItem] = {}

    def add(self, item_id: str, qty: int) -> None:
        item = self.restaurant.menu.get(item_id)   # validates availability
        if item_id in self._items:
            self._items[item_id].qty += qty
        else:
            self._items[item_id] = CartItem(item, qty)

    def remove(self, item_id: str) -> None:
        self._items.pop(item_id, None)

    def subtotal(self) -> float:
        return round(sum(ci.subtotal() for ci in self._items.values()), 2)

    def checkout(self) -> Order:
        if not self._items:
            raise ValueError("empty cart")
        pricing = self.pricing.price(self.subtotal())
        # snapshot line items into the order
        return Order(self.customer, self.restaurant,
                     list(self._items.values()), pricing)


# ---------- Dispatch (agent assignment) ----------

class AgentAssignmentStrategy(ABC):
    @abstractmethod
    def rank(self, at: Location, agents: list[DeliveryAgent]) -> list[DeliveryAgent]: ...


class NearestAgentAssignment(AgentAssignmentStrategy):
    def rank(self, at, agents):
        def d(a): return (a.location.lat - at.lat) ** 2 + (a.location.lng - at.lng) ** 2
        return sorted(agents, key=d)


class NoAgentAvailable(Exception):
    pass


class DispatchService:
    def __init__(self, agents: list[DeliveryAgent],
                 strategy: AgentAssignmentStrategy):
        self.agents = agents
        self.strategy = strategy

    def assign(self, order: Order) -> DeliveryAgent:
        available = [a for a in self.agents if a.status == AgentStatus.AVAILABLE]
        for agent in self.strategy.rank(order.restaurant.location, available):
            if agent.reserve():
                order.agent = agent
                return agent
        raise NoAgentAvailable(f"no agent for {order.id}")
```

### Code Walkthrough

- **`Cart.checkout()`** snapshots the current line items and computed pricing into a new `Order`. The order no longer depends on the cart or live menu prices — the price is frozen at checkout, like Day 43's locked quote.
- **`Menu.get()`** validates availability at add-time, so a cart can't hold an unavailable item.
- **`Order` State classes** encode legality: `PreparingState` has no `cancel`, so cancelling a cooking order raises. `PlacedState.cancel` refunds. `ReadyState.pick_up` requires an assigned agent.
- **`Order.cancel()`** releases the agent (if any) *then* delegates to the state's cancel — the coordinator-level cleanup plus state-level legality.
- **`DispatchService.assign`** reuses the exact reservation pattern: rank available agents, `reserve()` the first winner, fall through on lost races. Identical shape to Day 44 — deliberate reuse.
- **Observers** filter which events they care about (restaurant dashboard ignores DELIVERED to the customer's phone).

### Tests

```python
import pytest


def _setup():
    menu = Menu("r1", [MenuItem("i1", "Burger", 10.0), MenuItem("i2", "Fries", 4.0)])
    rest = Restaurant("r1", "GoodEats", Location(0, 0), menu)
    cust = Customer("c1", "Alice", Location(0.01, 0.01))
    return rest, cust


def test_cart_to_order_snapshots_pricing():
    rest, cust = _setup()
    cart = Cart(cust, rest, FlatFeePricing(3.99))
    cart.add("i1", 2); cart.add("i2", 1)
    order = cart.checkout()
    assert order.pricing.subtotal == 24.0
    assert order.pricing.total == 27.99
    assert order.state_name == "PLACED"


def test_unavailable_item_rejected():
    menu = Menu("r1", [MenuItem("i1", "Burger", 10.0, available=False)])
    rest = Restaurant("r1", "GoodEats", Location(0, 0), menu)
    cust = Customer("c1", "Alice", Location(0, 0))
    cart = Cart(cust, rest, FlatFeePricing())
    with pytest.raises(ValueError):
        cart.add("i1", 1)


def test_full_lifecycle_with_observers():
    rest, cust = _setup()
    cart = Cart(cust, rest, FlatFeePricing())
    cart.add("i1", 1)
    order = cart.checkout()
    cnote, rdash = CustomerNotifier(), RestaurantDashboard()
    order.add_observer(cnote); order.add_observer(rdash)

    agent = DeliveryAgent("a1", "Bob", Location(0, 0))
    order.confirm(); order.start_prep(); order.ready()
    assert agent.reserve()
    order.agent = agent
    order.pick_up(); order.deliver()

    assert order.state_name == "DELIVERED"
    assert "DELIVERED" in cnote.log[-1]
    assert any("PICKED_UP" in m for m in rdash.log)
    assert agent.status == AgentStatus.AVAILABLE  # released on deliver


def test_cannot_cancel_while_preparing():
    rest, cust = _setup()
    cart = Cart(cust, rest, FlatFeePricing()); cart.add("i1", 1)
    order = cart.checkout()
    order.confirm(); order.start_prep()
    with pytest.raises(IllegalTransition):
        order.cancel()


def test_cancel_placed_refunds():
    rest, cust = _setup()
    cart = Cart(cust, rest, FlatFeePricing()); cart.add("i1", 1)
    order = cart.checkout()
    order.cancel()
    assert order.state_name == "CANCELLED" and order.refunded


def test_dispatch_assigns_one_agent_under_contention():
    import threading
    rest, cust = _setup()
    agent = DeliveryAgent("a1", "Bob", Location(0, 0))
    dispatch = DispatchService([agent], NearestAgentAssignment())

    orders = []
    for _ in range(2):
        cart = Cart(cust, rest, FlatFeePricing()); cart.add("i1", 1)
        orders.append(cart.checkout())

    results = []
    barrier = threading.Barrier(2)

    def go(o):
        barrier.wait()
        try:
            dispatch.assign(o); results.append("ASSIGNED")
        except NoAgentAvailable:
            results.append("REJECTED")

    ts = [threading.Thread(target=go, args=(o,)) for o in orders]
    for t in ts: t.start()
    for t in ts: t.join()
    assert results.count("ASSIGNED") == 1 and results.count("REJECTED") == 1
```

### Senior Discussion

- **Timing the assignment.** Assigning on READY minimizes agent idle time but risks food sitting if no agent is near. Real systems predict prep time and dispatch during PREPARING so the agent arrives as food is ready — a scheduling/ETA problem layered on the state machine.
- **Batching (extensibility).** DoorDash batches multiple orders to one agent. Our `DeliveryAgent` currently holds one order; batching means an agent has a *route* of orders. `Order` and its state machine survive; assignment becomes route optimization.
- **Idempotent placement.** Like Day 43, `place_order` should be idempotent per client request id to survive retries.
- **Where surge/promo lives.** `PricingStrategy` — the state machine and dispatch never change when marketing runs a promo. That's the payoff of the seam.
- **Consistency of the READY→assign hop.** In a distributed system, "restaurant marks READY" and "assign agent" are separate events; you'd use an event/queue so a crash between them doesn't strand the order. Note it; the Observer already models the event.

### Refactoring Exercise

Given a `process_order` god-function that does everything with if/elif on a string status, no cart, hardcoded fee, and directly calls `send_sms(...)`:

1. Extract the string status into the `OrderState` machine.
2. Introduce `Cart` and snapshot pricing at checkout.
3. Replace hardcoded fee with `PricingStrategy`.
4. Replace inline `send_sms` calls with `OrderObserver`s.
5. Extract agent selection into `DispatchService` + `AgentAssignmentStrategy` with atomic `reserve()`.

Name the SOLID principle restored at each step.

### Interview Questions

1. Why separate `Cart` and `Order`? What bug does snapshotting prices at checkout prevent?
2. When do you assign the delivery agent and why? What's the failure mode of assigning too early/late?
3. Show me a state where cancellation is illegal and explain the domain reason.
4. How is agent assignment the same problem as driver matching? What did you reuse?
5. Add a "free delivery promo." What changes? (Only the injected `PricingStrategy`.)
6. Three parties need different notifications on READY. How does Observer handle this without `Order` knowing about them?
7. How would you extend to batched deliveries (one agent, multiple orders)?
8. What breaks if "mark READY" and "assign agent" happen on different machines and one crashes in between?

</details>

---

## Definition of Done (Day 45)

- [ ] Full pipeline executed from vague prompt to diagrams to Python.
- [ ] Order State machine with per-state cancellation legality; illegal transitions raise.
- [ ] Cart → Order with price snapshotting at checkout.
- [ ] Agent assignment reuses the atomic reservation pattern; contended test passes.
- [ ] Observer fans tailored notifications to customer/restaurant without coupling `Order`.
- [ ] Weak area logged in `DESIGN_JOURNAL.md`.

Next: **Day 46 — Chat Application**, where Observer meets Mediator and message delivery states.
