# Day 13 — Parking Lot: Implementation, Concurrency & Trade-offs

> Week 2 · Day 13 · Estimated 90–120 min
> Prereq: Day 12 (the design). Today we turn the diagrams into Python, formalize **Strategy** (motivated by pricing variability — not taught in a vacuum), make spot allocation **thread-safe**, write **tests**, and critique the existing `../parking_lot.py`.

---

## Learning Objective

By the end of this lesson you will be able to:

- Translate a class/sequence diagram into idiomatic Python (`ABC`, `Enum`, `dataclass`, type hints, DI).
- Recognize *from the problem* why pricing needs the **Strategy** pattern, and implement it cleanly.
- Identify and fix the **spot-allocation race** using `threading.Lock`, and reason about lock granularity.
- Write focused unit tests, including a **contract test** for pricing strategies and a **concurrency test** that would catch double-booking.
- Critique real code (the existing `parking_lot.py`) against SOLID and thread-safety.

---

## Mental Model

> **Implementation is the mechanical downhill after the design climb — if the design is right. Where it gets hard is exactly the two seams you flagged on Day 12: pricing (variability → Strategy) and allocation (shared resource → locking).**

Keep the "pure logic vs shared mutable state" split front of mind. Pure logic (fee calc, compatibility checks) needs no locks. Shared mutable state (spot occupancy) needs *atomic* "check-then-act." Most concurrency bugs live in a check-then-act gap.

---

## Why This Matters

**In interviews.** After you design, the interviewer says "now code the core" and "make it thread-safe." Candidates who can't turn their own diagram into running code, or who wave their hands at "I'd add a lock somewhere," lose the senior signal. Precisely locating the race and picking the right lock granularity is the differentiator.

**In real systems.** A parking lot with multiple gates is a textbook concurrent shared-resource allocator — the same shape as connection pools, seat booking, and inventory reservation. The double-booking bug is real money. Getting check-then-act atomic is the transferable skill.

---

## Concept

### 1. Formalizing Strategy (because pricing varies)

On Day 12 we identified the pain: pricing schemes vary (flat, hourly, per-type, promotional) and adding one must not touch the lot. That is precisely the **Strategy pattern**: *define a family of interchangeable algorithms behind a common interface, and select/inject one at runtime.*

```python
class PricingStrategy(ABC):
    @abstractmethod
    def calculate_price(self, ticket: "Ticket") -> float: ...
```

The lot depends on the *interface* (DIP), holds a concrete strategy injected at construction, and calls `calculate_price` at exit. New scheme = new class, zero edits to `ParkingLot`. That's OCP delivered by DIP+Strategy. **We arrived here from pain, not from a pattern catalog.**

### 2. The allocation race (check-then-act)

"Find a free spot" then "occupy it" are two steps. Between them, another thread can grab the same spot:

```
Gate A: find_spot() -> spot #42 (free)
Gate B: find_spot() -> spot #42 (still free!)
Gate A: spot #42.park(carA)
Gate B: spot #42.park(carB)   # carA silently overwritten — double booked
```

Fix: make **find + occupy atomic** by holding a lock across both steps.

### 3. Lock granularity trade-offs

- **One global lot lock** (simplest): correct, easy to reason about, but serializes *all* parking across the whole lot — a throughput bottleneck at scale.
- **Per-floor lock**: concurrency across floors; contention only within a floor.
- **Per-spot lock + free-list**: highest concurrency, most complexity/risk (deadlock ordering, lost frees).

Start with the global lock (correct first), note the scaling path. In an interview, say exactly this.

### 4. Python-specific concurrency notes

- The **GIL** protects individual bytecodes but **not** compound "check-then-act" sequences — you still need explicit locks for correctness.
- `threading.Lock` via a `with` block is the idiom; it guarantees release even on exception.
- For "wait until a spot frees" semantics you'd use `Condition`; for our scope, reject-when-full is fine.

---

## Guided Reasoning — answer these before opening the solution

Work in `exercises/day13_parking_impl.md` or in chat.

1. **Strategy shape.** Write the `PricingStrategy` interface and two concretes (flat, hourly). Where is the strategy *injected* — into `Ticket`, or into `ParkingLot`? Why does the injection point matter? (Recall the existing file's mistake.)

2. **Locate the lock.** In your `park_vehicle`, mark the exact lines that must be atomic. Would locking only `spot.park()` fix the race? Why or why not?

3. **Lock granularity.** Global vs per-floor vs per-spot — pick one for the first implementation and justify. What's the scaling upgrade path?

4. **Ticket design.** Should `Ticket` be a `dataclass`? Mutable or frozen? It has a settable `exit_time`/`price` — how do you reconcile that with immutability preferences?

5. **Tests.** Design three tests: (a) fee correctness for hourly pricing, (b) a Strategy contract test all strategies must pass, (c) a concurrency test that would fail on the buggy version and pass on the fixed one. How do you *reliably* trigger the race in a test?

6. **Critique the existing file.** Read `../parking_lot.py`. Find at least four defects: pricing coupling, the singleton, thread-safety, and the `HourlyPricing()` construction bug. For each, say the principle violated and the fix.

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (implementation view)

Same as Day 12, with the lock made explicit as a `ParkingLot` collaborator and the Strategy family injected into the *lot* (not the ticket).

```mermaid
classDiagram
    class PricingStrategy {
        <<interface>>
        +calculate_price(ticket) float
    }
    class FlatRatePricing
    class HourlyPricing
    class ParkingLot {
        -_lock: Lock
        -_pricing: PricingStrategy
        +park_vehicle(vehicle) Ticket
        +leave_vehicle(ticket_id) float
    }
    PricingStrategy <|.. FlatRatePricing
    PricingStrategy <|.. HourlyPricing
    ParkingLot --> PricingStrategy : injected (DIP)
```

### Interaction Modeling — atomic allocation

```mermaid
sequenceDiagram
    participant A as Gate A
    participant B as Gate B
    participant Lot as ParkingLot(_lock)

    A->>Lot: park_vehicle(carA)
    activate Lot
    Note over Lot: acquire _lock
    Lot->>Lot: find_spot + spot.park(carA)  [atomic]
    Note over Lot: release _lock
    Lot-->>A: ticket #1
    deactivate Lot
    B->>Lot: park_vehicle(carB)
    activate Lot
    Note over Lot: acquire _lock (waits for A)
    Lot->>Lot: find DIFFERENT spot + park(carB) [atomic]
    Lot-->>B: ticket #2
    deactivate Lot
```

### Design Decisions

- **Q1 — injection point.** Inject the strategy into **`ParkingLot`**, not `Ticket`. The existing file's bug is `self.pricing_strategy = HourlyPricing()` *inside* `Ticket.__init__` — that (a) hardcodes a concrete (DIP violation), (b) couples the data record to pricing (SRP violation), and (c) is even called with no `hourly_rate` arg → `TypeError` at runtime. Pricing is a *policy of the lot*, applied to a ticket at exit.
- **Q2 — the lock scope.** Locking only `spot.park()` does **not** fix the race: two threads can still both *return* the same spot from `find_spot()` before either parks. The **entire find-then-occupy sequence** must be inside the lock.
- **Q3 — granularity.** Start with **one global lot lock**: correct and simple. Scaling path: per-floor locks (concurrency across floors), then per-spot atomic free-lists if a single floor is the hotspot. State the path; implement the simple correct thing first.
- **Q4 — Ticket.** Use a `dataclass`. `entry_time` is set at creation; `exit_time`/`price` are set at exit, so a fully-frozen dataclass doesn't fit cleanly. Options: mutable dataclass (simple, pragmatic) or a frozen "closed ticket" produced from an "open ticket" (cleaner, more ceremony). We use a mutable dataclass here and note the immutable alternative.
- **Q5 — triggering the race in a test.** Reliably provoking it is hard because it's timing-dependent. Techniques: run many threads (e.g., 50) all parking into a lot with exactly a few spots and assert no spot is double-occupied and the count of issued tickets ≤ capacity; optionally inject a tiny `sleep` at the check-then-act gap in a test subclass to widen the window. On the fixed version, invariants always hold.
- **Q6 — critique** (details below).

### Python Implementation

```python
from __future__ import annotations
import math
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from threading import Lock


class VehicleType(Enum):
    MOTORCYCLE = auto()
    CAR = auto()
    TRUCK = auto()


@dataclass(frozen=True)
class Vehicle:
    license_plate: str
    vehicle_type: VehicleType


class ParkingSpot:
    def __init__(self, spot_id: str, allowed_types: list[VehicleType]) -> None:
        self.spot_id = spot_id
        self.allowed_types = allowed_types
        self.occupied_by: Vehicle | None = None

    def is_free(self) -> bool:
        return self.occupied_by is None

    def can_fit(self, vehicle: Vehicle) -> bool:
        return self.is_free() and vehicle.vehicle_type in self.allowed_types

    def park(self, vehicle: Vehicle) -> None:
        if not self.is_free():
            raise ValueError(f"spot {self.spot_id} already occupied")
        self.occupied_by = vehicle

    def leave(self) -> None:
        self.occupied_by = None


class ParkingFloor:
    def __init__(self, floor_number: int, spots: list[ParkingSpot]) -> None:
        self.floor_number = floor_number
        self.spots = spots

    def find_spot(self, vehicle: Vehicle) -> ParkingSpot | None:
        return next((s for s in self.spots if s.can_fit(vehicle)), None)

    def available_count(self, vehicle_type: VehicleType) -> int:
        return sum(
            1 for s in self.spots
            if s.is_free() and vehicle_type in s.allowed_types
        )


@dataclass
class Ticket:
    vehicle: Vehicle
    spot: ParkingSpot
    entry_time: datetime
    ticket_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    exit_time: datetime | None = None
    price: float = 0.0


# --- Strategy: pricing family, injected into the lot ------------------------
class PricingStrategy(ABC):
    @abstractmethod
    def calculate_price(self, ticket: Ticket) -> float: ...


class FlatRatePricing(PricingStrategy):
    def __init__(self, rate: float) -> None:
        self.rate = rate

    def calculate_price(self, ticket: Ticket) -> float:
        return self.rate


class HourlyPricing(PricingStrategy):
    def __init__(self, hourly_rate: float) -> None:
        self.hourly_rate = hourly_rate

    def calculate_price(self, ticket: Ticket) -> float:
        if ticket.exit_time is None:
            raise ValueError("ticket not closed")
        seconds = (ticket.exit_time - ticket.entry_time).total_seconds()
        hours = max(1, math.ceil(seconds / 3600))   # min 1 hour
        return hours * self.hourly_rate


class ParkingLot:
    def __init__(self, floors: list[ParkingFloor], pricing: PricingStrategy) -> None:
        self._floors = floors
        self._pricing = pricing                     # DI: depend on abstraction
        self._active: dict[str, Ticket] = {}
        self._lock = Lock()

    def park_vehicle(self, vehicle: Vehicle) -> Ticket | None:
        with self._lock:                            # find + occupy is ATOMIC
            for floor in self._floors:
                spot = floor.find_spot(vehicle)
                if spot is not None:
                    spot.park(vehicle)
                    ticket = Ticket(vehicle, spot, entry_time=datetime.now())
                    self._active[ticket.ticket_id] = ticket
                    return ticket
            return None                             # lot full

    def leave_vehicle(self, ticket_id: str) -> float | None:
        with self._lock:
            ticket = self._active.pop(ticket_id, None)
            if ticket is None:
                return None                         # invalid/duplicate
            ticket.exit_time = datetime.now()
            ticket.price = self._pricing.calculate_price(ticket)
            ticket.spot.leave()
            return ticket.price

    def get_availability(self) -> dict[int, dict[VehicleType, int]]:
        with self._lock:
            return {
                f.floor_number: {vt: f.available_count(vt) for vt in VehicleType}
                for f in self._floors
            }
```

### Code Walkthrough

- **`Vehicle`** is a `frozen` dataclass — immutable value object.
- **`ParkingSpot.park`** guards against double-park with a `ValueError` (defense in depth; the lock is the real guarantee).
- **`Ticket`** is a mutable dataclass; `exit_time`/`price` set at exit. `ticket_id` auto-generated via `default_factory`.
- **Strategy** is injected into `ParkingLot.__init__` (DIP) — *not* into `Ticket`. Adding `WeekendPricing` needs zero changes to the lot.
- **The lock** wraps the whole find-then-occupy in `park_vehicle`, closing the race. `leave_vehicle` and `get_availability` also lock to keep the `_active` map and spot state consistent.
- **`with self._lock`** guarantees release even if `park` raises.

### Tests

```python
import threading
from datetime import datetime, timedelta

def make_lot(pricing):
    floor = ParkingFloor(1, [ParkingSpot(f"s{i}", [VehicleType.CAR]) for i in range(3)])
    return ParkingLot([floor], pricing)

def test_hourly_fee_rounds_up_with_min_one_hour():
    lot = make_lot(HourlyPricing(10.0))
    t = lot.park_vehicle(Vehicle("KA01", VehicleType.CAR))
    # simulate 90 minutes
    t.entry_time = datetime.now() - timedelta(minutes=90)
    fee = lot.leave_vehicle(t.ticket_id)
    assert fee == 20.0                       # ceil(1.5h) = 2 * 10

def test_flat_fee_is_constant():
    lot = make_lot(FlatRatePricing(5.0))
    t = lot.park_vehicle(Vehicle("KA02", VehicleType.CAR))
    assert lot.leave_vehicle(t.ticket_id) == 5.0

def test_full_lot_rejects():
    lot = make_lot(FlatRatePricing(5.0))
    for i in range(3):
        assert lot.park_vehicle(Vehicle(f"c{i}", VehicleType.CAR)) is not None
    assert lot.park_vehicle(Vehicle("overflow", VehicleType.CAR)) is None

def test_invalid_ticket_on_exit():
    lot = make_lot(FlatRatePricing(5.0))
    assert lot.leave_vehicle("does-not-exist") is None

# --- Strategy contract test: every strategy must return a non-negative float
import pytest
STRATEGIES = [FlatRatePricing(5.0), HourlyPricing(10.0)]

@pytest.mark.parametrize("strategy", STRATEGIES)
def test_pricing_contract_non_negative(strategy):
    spot = ParkingSpot("s", [VehicleType.CAR])
    t = Ticket(Vehicle("x", VehicleType.CAR), spot, entry_time=datetime.now())
    t.exit_time = t.entry_time + timedelta(hours=2)
    price = strategy.calculate_price(t)
    assert isinstance(price, float) and price >= 0.0

# --- Concurrency: no double-booking under contention
def test_no_double_booking_under_concurrency():
    capacity = 5
    floor = ParkingFloor(1, [ParkingSpot(f"s{i}", [VehicleType.CAR]) for i in range(capacity)])
    lot = ParkingLot([floor], FlatRatePricing(1.0))
    tickets: list = []
    lock = threading.Lock()

    def worker(n):
        tk = lot.park_vehicle(Vehicle(f"c{n}", VehicleType.CAR))
        if tk:
            with lock:
                tickets.append(tk)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(50)]
    for th in threads: th.start()
    for th in threads: th.join()

    # invariant 1: never issue more tickets than capacity
    assert len(tickets) <= capacity
    # invariant 2: no spot is assigned to two tickets
    used_spots = [t.spot.spot_id for t in tickets]
    assert len(used_spots) == len(set(used_spots))
```

Run: `pytest -q`. The concurrency test's two invariants would fail on a lock-less version.

### Critique of the existing `../parking_lot.py`

| # | Defect | Principle / risk | Fix |
|---|---|---|---|
| 1 | `Ticket.__init__` does `self.pricing_strategy = HourlyPricing()` | **DIP + SRP**: ticket (a data record) hardcodes a concrete pricing class. Also **crashes**: `HourlyPricing()` is called with no `hourly_rate`, and `HourlyPricing.__init__` requires it → `TypeError`. | Remove pricing from `Ticket`. Inject `PricingStrategy` into `ParkingLot`; apply at exit. |
| 2 | `ParkingLot.__new__` singleton | **Global state**: hard to test (state leaks across tests), can't run two lots, hidden coupling. | Drop the singleton; construct explicitly at a composition root. If a single instance is truly needed, manage it there, not via `__new__`. |
| 3 | No locking in `park_vehicle` | **Concurrency**: check-then-act race → double-booking with multiple gates. | Wrap find+occupy in a `threading.Lock` (as above). |
| 4 | `ParkingLot` has both `self.pricing_strategy` *and* tickets carry one | **Confused ownership / dead code**: two sources of pricing truth. | Single source: pricing on the lot only. |
| 5 | `HourlyPricing` can produce fee `0` for sub-hour or same-instant stays; no min charge | Business-rule gap | `max(1, ceil(...))` minimum-hour rule. |
| 6 | `Vehicle` is a plain mutable class | Minor: value object should be immutable | `@dataclass(frozen=True)`. |

The singleton (#2) is the one to call out loudest in an interview: it's the classic "pattern used without justified pain," and it actively harms testability — which is exactly why Day 12 flagged it as a question rather than adopting it.

### Senior-Level Discussion

1. **Global lock throughput.** At what scale does the single lock hurt, and what's your first refactor? (Per-floor locks; measure contention first.)
2. **Wait-for-spot semantics.** How would you let drivers *queue* for a spot instead of being rejected? (`threading.Condition`, notify on `leave`.)
3. **Reservations.** How does adding reservations change the locking and the availability count?
4. **Idempotent exit.** How do you make `leave_vehicle` safe against double-scan? (Pop-based removal is already idempotent — second call returns `None`.)
5. **Strategy selection.** How would you pick pricing per-vehicle-type or per-membership without an `if/elif` ladder? (A registry/map of `VehicleType -> PricingStrategy`, or composite strategy.)

### Refactoring Exercise

Extend the implementation (with tests) for **best-fit allocation with upgrades**: when no exact-type spot is free, a smaller vehicle may take a larger compatible spot. Introduce an `AllocationStrategy` interface (`select_spot(floors, vehicle) -> ParkingSpot | None`), inject it into `ParkingLot`, and provide `ExactFitAllocation` and `UpgradeAllocation`. Keep the lock correct. Add a test proving a CAR takes a TRUCK spot only when car spots are exhausted.

### Interview Questions

1. Implement the parking lot core, then make it thread-safe. Where exactly is the race?
2. Why is Strategy the right pattern for pricing, and where do you inject it?
3. Global lock vs per-floor vs per-spot — trade-offs and your default choice.
4. The GIL exists — why do you still need a lock here?
5. Critique this `Ticket` that constructs its own pricing strategy.
6. How would you test for the double-booking bug?
7. Would you make `ParkingLot` a singleton? (Expect this — argue against.)

</details>

---

### Definition of Done (Day 13)

- [ ] Working Python implementation matching the Day 12 diagrams, with Strategy injected into the lot.
- [ ] `park_vehicle` makes find+occupy atomic under a lock.
- [ ] Tests pass: fee correctness, full-lot rejection, invalid ticket, Strategy contract, and a concurrency no-double-booking test.
- [ ] You listed ≥4 concrete defects in `../parking_lot.py` with principle + fix for each.

**Next:** Day 14 — Tic-Tac-Toe full pipeline + the Week 2 review (concept quiz, design drill, code review, pattern recognition).
