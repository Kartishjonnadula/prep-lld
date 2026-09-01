"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day45_food_delivery.py   (executes embedded tests via a no-dep shim)
"""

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
