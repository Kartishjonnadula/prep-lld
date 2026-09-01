# Day 56 — Final Mock Interview #6 (SCORED) + Final Readiness Review

> Week 8 · System-Level / Infrastructure OOD — **the last lesson**
> Two parts: (1) a full **60-minute timed mock** — *"Design a Parking Lot,"* revisited at **senior level** to measure your growth since Week 2 — scored on the 12 axes; then (2) a **Final Readiness Checklist**, a program retrospective, and guidance on what to practice next.

---

## Why "Parking Lot" again?

You almost certainly designed a parking lot early in this program. Revisiting it is deliberate: the *problem* is unchanged, but a senior answer looks completely different from a junior one. This mock measures the delta. A junior enumerates classes; a senior nails **invariants, concurrency, extensibility, and trade-offs**, and treats the parking lot as a **concurrent allocation system** rather than a bag of nouns.

> **Alternative prompt (pick if you've over-practiced parking lot):** *"Design a network of vending machines with central inventory and cashless payment."* The scoring sheet and readiness review apply equally.

---

## Part 1 — Mock Interview #6 (60 minutes, timed)

Set a 60-minute timer. Interviewer script below. **Do not open the model solution until you have finished all phases and self-scored.**

> **Prompt (interviewer):** *"Design a parking lot for a multi-floor garage. Multiple entry and exit gates operate concurrently. Support different vehicle and spot sizes, pricing, and finding a spot fast. Start wherever you like."*

### Interviewer Script (60-minute round)

#### 0:00–3:00 — Clarification
Strong candidates ask: multiple floors/gates? Vehicle→spot size compatibility rules? Pricing model (hourly/flat/tiered)? Reservations? Payment at exit? Real-time "spot available" display? Scale (spots, gates, throughput)? EV charging spots?

**Senior tell:** immediately frames *concurrency* — "multiple gates means concurrent allocation, so spot assignment is the core contested resource."

#### 3:00–8:00 — Requirements + Use Cases
Functional: park (assign nearest compatible free spot), unpark (free spot, compute fee, take payment), query availability, multi-floor. Non-functional: **thread-safe concurrent gate operations**, fast spot lookup (O(1)/O(log n), not O(spots)), extensible pricing & spot types.

#### 8:00–15:00 — Entities + Responsibilities
Expected: `Vehicle` (+ size), `ParkingSpot` (+ size, status), `ParkingFloor`, `ParkingLot`, `Ticket`, `SpotAssignmentStrategy`, `PricingStrategy`, `Gate` (entry/exit). Probe: *"Where does the 'no two cars in one spot' invariant live?"* (On the spot/lot allocator, enforced atomically — **not** on the client.)

#### 15:00–22:00 — Class Design
Watch for: Strategy for spot assignment and pricing (both genuinely vary); composition over inheritance for vehicle/spot sizing; the allocator owning the free-spot index per size class.

Challenge: *"Why a Strategy for pricing instead of an `if`?"* and *"Why not one `Spot` subclass per vehicle type?"* (Prefer a `size` attribute + compatibility rule over a class explosion.)

#### 22:00–40:00 — Core Implementation
Ask for `ParkingLot.park()` / `unpark()` with the **allocation being atomic** and the free-spot index. Probe: *"Two cars arrive at two gates and there's one compatible spot left — trace it."*

#### 40:00–50:00 — Interactions + Edge Cases + **Curveball**

**Mid-interview requirement change (~40:00):**
> *"Add reservations: a driver can reserve a spot 30 minutes ahead from an app. A reserved spot can't be given to a walk-in, and if the driver is a no-show after 15 minutes, the reservation expires and the spot returns to the pool."*

Expected reasoning:
- Spot gets a **RESERVED** state distinct from OCCUPIED/FREE (State-ish, but a simple enum + guarded transitions suffices — don't over-pattern).
- Reservation has a **TTL** → reuse the **Day 52 scheduler** (schedule an expiry task) *or* lazy-check on allocation. Name both; pick lazy + sweep for simplicity.
- The allocator must **exclude reserved spots** from the walk-in free set → the free index is now per-(size, state).
- Concurrency: reserve and walk-in-assign contend for the same spot → the same atomic transition guards both. A reservation is just another claimant.

Edge cases: full lot; oversize vehicle taking a larger spot (allowed? policy); vehicle exits without paying; lost ticket; gate crash mid-transaction.

#### 50:00–55:00 — Concurrency (dedicated)
- *"One free spot, two gates — the race?"* (Check-then-assign; atomic compare-and-set on spot status, or a lock around the free-index pop.)
- *"Global lot lock vs per-floor lock?"* (Per-floor reduces contention; the free-spot index can be a concurrent structure per size class.)
- *"How do you assign without scanning all spots under a lock?"* (Maintain a free-spot set/queue per size class; pop is O(1) under a short lock.)

#### 55:00–60:00 — Trade-offs
Assignment strategy (nearest vs any vs balanced-by-floor); pricing extensibility; spot-size compatibility rules; lock granularity; when this becomes a distributed system (multi-garage, central availability service).

### Self-Scoring — BEFORE opening the solution

| Axis | Score /10 | Your note |
|---|---|---|
| Requirements Understanding | | |
| Object Modeling | | |
| Responsibilities | | |
| Abstraction | | |
| SOLID Adherence | | |
| Patterns (usage + restraint) | | |
| Interaction Design | | |
| Python Implementation | | |
| Concurrency Awareness | | |
| Extensibility | | |
| Communication | | |
| Senior-Level Signal | | |

---

<details>
<summary><strong>SOLUTION — model design + scored example (open only after your 60 minutes)</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class VehicleSize {
        <<enum>>
        MOTORCYCLE
        CAR
        TRUCK
    }
    class Vehicle {
        +plate: str
        +size: VehicleSize
    }
    class SpotStatus {
        <<enum>>
        FREE
        OCCUPIED
        RESERVED
    }
    class ParkingSpot {
        +id: str
        +size: VehicleSize
        +status: SpotStatus
        +floor: int
    }
    class ParkingFloor {
        +number: int
        -free_by_size: dict~VehicleSize, set~
        -lock: Lock
        +try_take(size) Optional~ParkingSpot~
        +release(spot)
    }
    class SpotAssignmentStrategy {
        <<protocol>>
        +assign(floors, vehicle) Optional~ParkingSpot~
    }
    class NearestFirstStrategy
    class BalancedStrategy
    class PricingStrategy {
        <<protocol>>
        +price(duration, size) Decimal
    }
    class HourlyPricing
    class TieredPricing
    class Ticket {
        +id: str
        +spot: ParkingSpot
        +entry_time: float
    }
    class ParkingLot {
        -floors: list~ParkingFloor~
        -assignment: SpotAssignmentStrategy
        -pricing: PricingStrategy
        -active: dict~str, Ticket~
        +park(vehicle) Ticket
        +unpark(ticket_id, now) Decimal
        +reserve(size, ttl) Reservation
    }

    Vehicle o-- VehicleSize
    ParkingSpot o-- SpotStatus
    ParkingFloor o-- "N" ParkingSpot
    SpotAssignmentStrategy <|.. NearestFirstStrategy
    SpotAssignmentStrategy <|.. BalancedStrategy
    PricingStrategy <|.. HourlyPricing
    PricingStrategy <|.. TieredPricing
    ParkingLot o-- "N" ParkingFloor
    ParkingLot o-- SpotAssignmentStrategy
    ParkingLot o-- PricingStrategy
    ParkingLot o-- "N" Ticket
```

### Interaction Modeling (Mermaid sequence)

**Two gates race for the last spot — atomic allocation wins:**

```mermaid
sequenceDiagram
    participant G1 as Gate 1
    participant G2 as Gate 2
    participant L as ParkingLot
    participant F as ParkingFloor(lock)

    G1->>L: park(carA)
    G2->>L: park(carB)
    L->>F: try_take(CAR)   %% G1
    activate F
    F->>F: lock: pop last free CAR spot -> spot7, mark OCCUPIED
    F-->>L: spot7
    deactivate F
    L->>F: try_take(CAR)   %% G2, now serialized
    activate F
    F->>F: lock: free set empty -> None
    F-->>L: None
    deactivate F
    L-->>G1: Ticket(spot7)
    L-->>G2: LotFullError    %% no double-assignment
```

### Design Decisions

1. **Free-spot index per (floor, size), not a scan.** `ParkingFloor.try_take(size)` pops from a per-size free set under a short lock — O(1), not O(spots). This is the senior difference from the junior "loop all spots" answer.
2. **Atomic allocation is the core invariant.** "No two vehicles in one spot" lives in `try_take` (pop-and-mark under the floor lock), never on the client. Reservation and walk-in both go through it, so they can't both win.
3. **`SpotAssignmentStrategy` and `PricingStrategy` are Strategies** — both are axes that genuinely vary (nearest vs balanced; hourly vs tiered vs flat). Injected, Open/Closed.
4. **Size as an attribute + compatibility rule, not a subclass per vehicle.** Avoids a class explosion; compatibility is a small function (a truck can't fit a motorcycle spot).
5. **Per-floor locks, not one global lock** — concurrent gates on different floors never contend. The lot only briefly coordinates via the assignment strategy.
6. **Reservation via RESERVED status + lazy expiry** (optionally the Day 52 scheduler). Kept simple: don't reach for full State pattern when a guarded enum transition suffices.

### Python Implementation

```python
from __future__ import annotations
import threading
import time
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum, auto
from typing import Dict, List, Optional, Protocol


class VehicleSize(Enum):
    MOTORCYCLE = 1
    CAR = 2
    TRUCK = 3


class SpotStatus(Enum):
    FREE = auto()
    OCCUPIED = auto()
    RESERVED = auto()


@dataclass(frozen=True)
class Vehicle:
    plate: str
    size: VehicleSize


@dataclass
class ParkingSpot:
    id: str
    size: VehicleSize
    floor: int
    status: SpotStatus = SpotStatus.FREE


def fits(vehicle: VehicleSize, spot: VehicleSize) -> bool:
    return spot.value >= vehicle.value      # smaller vehicle fits bigger spot


class ParkingFloor:
    def __init__(self, number: int, spots: List[ParkingSpot]) -> None:
        self.number = number
        self._spots = {s.id: s for s in spots}
        self._free_by_size: Dict[VehicleSize, set] = {sz: set() for sz in VehicleSize}
        for s in spots:
            self._free_by_size[s.size].add(s.id)
        self._lock = threading.Lock()

    def try_take(self, vehicle_size: VehicleSize) -> Optional[ParkingSpot]:
        with self._lock:                                # atomic pop-and-mark
            for sz in VehicleSize:                       # smallest fitting size first
                if sz.value >= vehicle_size.value and self._free_by_size[sz]:
                    spot_id = self._free_by_size[sz].pop()
                    spot = self._spots[spot_id]
                    spot.status = SpotStatus.OCCUPIED
                    return spot
            return None

    def reserve(self, vehicle_size: VehicleSize) -> Optional[ParkingSpot]:
        with self._lock:
            for sz in VehicleSize:
                if sz.value >= vehicle_size.value and self._free_by_size[sz]:
                    spot_id = self._free_by_size[sz].pop()
                    spot = self._spots[spot_id]
                    spot.status = SpotStatus.RESERVED       # excluded from walk-ins
                    return spot
            return None

    def release(self, spot: ParkingSpot) -> None:
        with self._lock:
            spot.status = SpotStatus.FREE
            self._free_by_size[spot.size].add(spot.id)

    def available(self, vehicle_size: VehicleSize) -> int:
        with self._lock:
            return sum(len(self._free_by_size[sz]) for sz in VehicleSize
                       if sz.value >= vehicle_size.value)


# ---- Strategies ----
class SpotAssignmentStrategy(Protocol):
    def assign(self, floors: List[ParkingFloor], v: Vehicle) -> Optional[ParkingSpot]: ...


class NearestFirstStrategy:
    def assign(self, floors, v):
        for floor in floors:                             # lowest floor first
            spot = floor.try_take(v.size)
            if spot is not None:
                return spot
        return None


class BalancedStrategy:
    def assign(self, floors, v):
        ordered = sorted(floors, key=lambda f: f.available(v.size), reverse=True)
        for floor in ordered:
            spot = floor.try_take(v.size)
            if spot is not None:
                return spot
        return None


class PricingStrategy(Protocol):
    def price(self, duration_hours: float, size: VehicleSize) -> Decimal: ...


class HourlyPricing:
    def __init__(self, rate: Decimal = Decimal("2.5")) -> None:
        self._rate = rate
    def price(self, duration_hours, size):
        import math
        return self._rate * Decimal(max(1, math.ceil(duration_hours)))


class TieredPricing:
    def price(self, duration_hours, size):
        import math
        hours = max(1, math.ceil(duration_hours))
        total = Decimal(0)
        for h in range(1, hours + 1):
            total += Decimal("5") if h <= 2 else Decimal("3")   # first 2h pricier
        mult = {VehicleSize.MOTORCYCLE: Decimal("0.5"),
                VehicleSize.CAR: Decimal("1"), VehicleSize.TRUCK: Decimal("2")}[size]
        return total * mult


@dataclass
class Ticket:
    spot: ParkingSpot
    vehicle: Vehicle
    entry_time: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


class LotFullError(Exception):
    pass


class ParkingLot:
    def __init__(self, floors: List[ParkingFloor],
                 assignment: SpotAssignmentStrategy,
                 pricing: PricingStrategy, clock=time.time) -> None:
        self._floors = floors
        self._assignment = assignment
        self._pricing = pricing
        self._clock = clock
        self._active: Dict[str, Ticket] = {}
        self._lock = threading.Lock()

    def park(self, vehicle: Vehicle) -> Ticket:
        spot = self._assignment.assign(self._floors, vehicle)   # atomic per-floor
        if spot is None:
            raise LotFullError(f"no spot for {vehicle.size.name}")
        ticket = Ticket(spot, vehicle, self._clock())
        with self._lock:
            self._active[ticket.id] = ticket
        return ticket

    def unpark(self, ticket_id: str, now: Optional[float] = None) -> Decimal:
        now = now if now is not None else self._clock()
        with self._lock:
            ticket = self._active.pop(ticket_id, None)
        if ticket is None:
            raise KeyError("unknown ticket")
        duration_h = (now - ticket.entry_time) / 3600.0
        fee = self._pricing.price(duration_h, ticket.vehicle.size)
        floor = self._floors[ticket.spot.floor]
        floor.release(ticket.spot)                              # spot back to pool
        return fee
```

### Tests

```python
import threading


def make_lot(assignment=None, pricing=None):
    f0 = ParkingFloor(0, [ParkingSpot(f"0-{i}", VehicleSize.CAR, 0) for i in range(2)])
    f1 = ParkingFloor(1, [ParkingSpot(f"1-{i}", VehicleSize.CAR, 1) for i in range(2)])
    return ParkingLot([f0, f1], assignment or NearestFirstStrategy(),
                      pricing or HourlyPricing())


def test_park_and_unpark_charges_fee():
    lot = make_lot()
    t = lot.park(Vehicle("ABC", VehicleSize.CAR))
    fee = lot.unpark(t.id, now=t.entry_time + 3600)   # 1 hour
    assert fee == Decimal("2.5")


def test_no_double_assignment_under_concurrency():
    # Single floor, single CAR spot; 20 threads race to park.
    floor = ParkingFloor(0, [ParkingSpot("0-0", VehicleSize.CAR, 0)])
    lot = ParkingLot([floor], NearestFirstStrategy(), HourlyPricing())
    winners, lock = [], threading.Lock()
    barrier = threading.Barrier(20)
    def worker(i):
        barrier.wait()
        try:
            t = lot.park(Vehicle(f"P{i}", VehicleSize.CAR))
            with lock: winners.append(t.id)
        except LotFullError:
            pass
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert len(winners) == 1        # exactly one car parked, never two


def test_full_lot_raises():
    lot = make_lot()
    for i in range(4):
        lot.park(Vehicle(f"C{i}", VehicleSize.CAR))
    try:
        lot.park(Vehicle("X", VehicleSize.CAR)); assert False
    except LotFullError:
        pass


def test_motorcycle_fits_car_spot():
    lot = make_lot()
    t = lot.park(Vehicle("M", VehicleSize.MOTORCYCLE))   # fits a CAR spot
    assert t.spot.size == VehicleSize.CAR


def test_reservation_excluded_from_walkins():
    floor = ParkingFloor(0, [ParkingSpot("0-0", VehicleSize.CAR, 0)])
    reserved = floor.reserve(VehicleSize.CAR)            # the only spot
    assert reserved is not None
    assert floor.try_take(VehicleSize.CAR) is None       # walk-in can't take it


def test_pricing_strategy_is_swappable():
    lot = make_lot(pricing=TieredPricing())
    t = lot.park(Vehicle("ABC", VehicleSize.CAR))
    fee = lot.unpark(t.id, now=t.entry_time + 3 * 3600)  # 3 hours
    assert fee == Decimal("5") + Decimal("5") + Decimal("3")   # 2h @5 + 1h @3
```

### Code Walkthrough

- **`try_take` is the atomic heart.** It pops a free spot id from the per-size set and flips status under the floor lock, so two gates cannot both get the last spot — `test_no_double_assignment_under_concurrency` fires 20 threads at one spot and asserts exactly one winner. This is the invariant most junior designs get wrong (they scan-then-assign non-atomically).
- **Free index per size** makes allocation O(1) and lets the smallest fitting spot be chosen first (a motorcycle takes a car spot only if no smaller spot exists) — `test_motorcycle_fits_car_spot`.
- **Per-floor locks**: gates on different floors never contend; only same-floor allocations serialize, and only for the microsecond of the pop.
- **Strategies are injected and swappable** — `test_pricing_strategy_is_swappable` proves `TieredPricing` drops in with zero `ParkingLot` changes; `BalancedStrategy` likewise.
- **Reservation reuses `try_take`'s atomicity** via `reserve` marking RESERVED, which the walk-in free set excludes — `test_reservation_excluded_from_walkins`. The curveball is absorbed by extending the enum and the allocator, not rewriting the lot.

### Senior Discussion (growth vs the Week 2 version)

- **Junior answer:** classes for every vehicle/spot subtype, `park()` loops over all spots, no concurrency, pricing in an `if`. **Senior answer:** size as data + compatibility function, O(1) free index, atomic allocation, per-floor locking, Strategies for the two real axes, and an honest concurrency + reservation story.
- **Invariant ownership:** "no double-assignment" lives in one place (`try_take`) and is enforced atomically. Everything else composes around it. Naming *where* an invariant lives is the senior tell.
- **Restraint:** reservations use a guarded enum transition, not the full State pattern — patterns only when justified. State would be over-engineering for three statuses.
- **Scale boundary:** one garage → many garages needs a central availability service and per-garage sharding; the `ParkingLot`/`ParkingFloor` split already localizes contention, so distribution is additive, not a rewrite.

---

## Example Scored Sheet (a "strong hire" candidate)

| Axis | Score /10 | Feedback |
|---|---|---|
| Requirements Understanding | 9 | Framed concurrency from the first minute; clarified sizing, pricing, scale before modeling. |
| Object Modeling | 9 | Size-as-data over subclass explosion; clean floor/lot/spot split. |
| Responsibilities | 9 | Stated exactly where the no-double-assignment invariant lives. |
| Abstraction | 8 | Free-index abstraction is the right one; assignment strategy well-abstracted. |
| SOLID Adherence | 9 | Open/Closed on both varying axes; DI throughout. |
| Patterns (usage + restraint) | 9 | Strategy where justified; explicitly *declined* State for reservations. Excellent restraint. |
| Interaction Design | 8 | Race sequence was crisp; reservation flow needed one clarifying question. |
| Python Implementation | 9 | Atomic `try_take`, per-floor locks, O(1) allocation, swappable pricing all correct. |
| Concurrency Awareness | 9 | Nailed the last-spot race and per-floor vs global lock trade-off. |
| Extensibility | 9 | Absorbed reservations by extending allocator + enum, not rewriting. |
| Communication | 8 | Continuous trade-off narration; occasionally verbose. |
| Senior-Level Signal | 9 | Clear growth: treated it as a concurrent allocation system, named invariants, showed restraint. |

**Overall: 8.8 / 10 — Strong hire.**

### What you did well
Treated the parking lot as a concurrent allocation system from minute one, owned the core invariant explicitly, kept an O(1) free index, and showed pattern *restraint* (declined State). That combination is the senior signal.

### What was weak
Slightly verbose in communication; needed one clarifying question on the reservation expiry mechanism.

### What an interviewer would worry about
Very little — a true strong hire. Would confirm the reservation-expiry sweep vs scheduler choice under load.

### How to improve
Tighten narration; state the reservation-expiry mechanism (lazy sweep vs Day-52 scheduler) proactively.

### One thing to practice next
Multi-garage distribution: central availability service, per-garage sharding, and eventual-consistency of the "spots available" display.

---

## Part 2 — FINAL READINESS CHECKLIST

Rate yourself honestly. You are interview-ready when you can answer **yes** to nearly all of these unprompted.

### Process & communication
- [ ] I always clarify before designing (actors, scope, scale, consistency).
- [ ] I drive: Requirements → Use Cases → Entities → Responsibilities → Relationships → Interfaces → Class Diagram → Interactions → Patterns (only if justified) → Code → Tests → Concurrency → Trade-offs.
- [ ] I narrate trade-offs continuously and state assumptions out loud.
- [ ] I can absorb a mid-interview requirement change by *extending*, not rewriting.

### Object modeling
- [ ] I name entities as nouns with single responsibilities and clear ownership.
- [ ] I know *where each invariant lives* and can defend it.
- [ ] I prefer composition over inheritance and can justify every inheritance edge.
- [ ] I use data/attributes over subclass explosions (e.g., `size` not `MotorcycleSpot`).

### SOLID & patterns
- [ ] I apply SRP/OCP/LSP/ISP/DIP by reflex and can name violations.
- [ ] I introduce a pattern only when a real axis of change or structure demands it.
- [ ] I can *decline* a pattern and defend the simpler choice (restraint).
- [ ] I fluently justify Strategy, Observer, Command, State, Composite, Factory, Decorator, Chain of Responsibility — by problem shape, not vocabulary.

### Concurrency (Python)
- [ ] I identify all shared mutable state and the exact interleavings that corrupt it.
- [ ] I choose `Lock` vs `RLock` correctly and keep critical sections minimal.
- [ ] I know "reads can be writes" (LRU) and when a reader-writer lock is *wrong*.
- [ ] I use `Condition` for wait/notify (schedulers) and `queue.Queue` + thread pools for producer/consumer.
- [ ] I reason about check-then-act races, deadlock + lock ordering, and the GIL's real (limited) guarantees.
- [ ] I scale a global lock via sharding and state the semantic cost.

### System-level / infrastructure
- [ ] I can design rate limiters, pub/sub, schedulers, caches, KV stores, file systems, URL shorteners.
- [ ] I separate the node-local object design from the distribution boundary and name the seam.
- [ ] I reason about delivery guarantees (at-least-once + idempotency), backpressure, TTL/eviction, consistent hashing, and replication trade-offs.

### Testing
- [ ] I write tests that *reliably* reproduce races (barriers, hammering, structural assertions).
- [ ] I inject the clock for deterministic time-based tests.
- [ ] I test invariants, not just happy paths.

---

## Program Retrospective — what the 8 weeks built

- **Weeks 1–2 (Foundations, SOLID):** you learned to decompose, name responsibilities, and apply SOLID — moving from procedural code to owned objects with invariants.
- **Week 3 (Patterns):** you learned patterns as *answers to design pressures* — Strategy, Observer, State, Command, Decorator, Factory, Composite, Chain of Responsibility — always justified by an axis of change, never by vocabulary.
- **Week 4 (Intermediate + Concurrency):** LRU, State, Strategy, Chain, Observer, and the Python concurrency toolkit — plus the discipline of single-threaded-first, then races, invariants, synchronization.
- **Weeks 5–7 (Command/interactions, advanced domains, platforms):** larger systems, richer interactions, and applying the pipeline under more realistic scope.
- **Week 8 (System OOD + mocks):** infrastructure components (rate limiter, pub/sub, scheduler, file system, shortener/KV, distributed cache, parking lot) where concurrency, data structures, APIs, and scalability boundaries dominate — and two scored 60-minute mocks measuring readiness.

The through-line: **design first, code second; patterns only when justified; own your invariants; be honest about concurrency and trade-offs.**

---

## What to practice next

1. **Distributed consistency deeply:** quorum reads/writes (R+W>N), read repair, hinted handoff, CRDTs, and what staleness each configuration allows. This is the most common gap between "hire" and "strong hire" at senior/staff.
2. **More timed mocks under real pressure:** have a peer run the interviewer script and introduce curveballs you haven't seen. Aim for 8+ on all 12 axes unprompted.
3. **Two fresh, unseen systems:** e.g., a collaborative document editor (operational transforms/CRDT), a notification/fan-out service, a feature-flag system, or a distributed lock. The goal from Day 1 stands: **design a system you have never seen before.**
4. **Refactoring drills:** take your own earlier-week code and level it up — tighten invariants, remove an unjustified pattern, add the concurrency story.
5. **Communication reps:** record yourself designing for 45 minutes; watch for filler, un-stated assumptions, and missed trade-off narration.

You've completed the program. Revisit weak areas via **Review**, run more **Mock interview**s, and keep designing systems you've never seen. Good luck.

</details>
