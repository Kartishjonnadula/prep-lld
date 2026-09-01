# Day 38 — Hotel Booking System: Full LLD

> Week 6 · Advanced Domains
> Full pipeline: vague prompt → requirements → entities → diagrams → Python → concurrency → trade-offs. The new wrinkle vs BookMyShow: reservations span a **date range**, not a point in time, so "availability" is an interval-overlap problem.

---

## Learning Objective

By the end you can:

- Run the full LLD pipeline on "design a hotel booking system."
- Model `Hotel`, `RoomType`, `Room`, `Reservation`, `Guest`, and pricing with clean boundaries.
- Reason about availability as **date-range overlap**, not a single boolean — and choose the right data structure.
- Prevent **overbooking** under concurrency (the hotel analog of double-booking, but over intervals).
- Apply **Strategy** for pricing (base / seasonal / dynamic) where it's genuinely justified.
- Decide the key modeling question: do guests book a **RoomType** (fungible inventory) or a **specific Room**?

---

## Mental Model

A hotel is **fungible inventory rented over intervals**.

- Unlike a movie seat (a specific, chosen thing), a hotel guest usually books a **RoomType** ("1 King Deluxe"), and the front desk assigns a *specific* `Room` at check-in. So availability is a **count of a type over a date range**, not the status of one object. This is the central modeling decision.
- Availability is an **interval problem**: RoomType X has 10 rooms; a date range is bookable iff, for **every night** in the range, fewer than 10 reservations overlap it. Overbooking is "letting the count exceed capacity on some night."
- Pricing varies by **date** (seasonal, weekend, demand) — a per-night computation, naturally a **Strategy**.

**One line:** book a *type* over an *interval*; availability = capacity minus overlapping reservations per night; assign a concrete *room* late.

---

## Why This Matters

- Hotel booking is a **frequent LLD prompt** and the cleanest example of **interval-based inventory** (vs BookMyShow's point-in-time inventory). Interviewers use it to see if you can move beyond a single boolean flag.
- The **RoomType vs Room** distinction mirrors BookMyShow's `Movie` vs `BookItem` and Library's `Book` vs `BookItem` — recognizing the recurring "abstract catalog item vs concrete instance" pattern is a senior signal.
- Overbooking-over-intervals is a **richer concurrency problem** than seat locking: the contended resource is "count on a night," not a single object.
- Seasonal/dynamic pricing is a textbook, *justified* Strategy use — good place to show restraint (no pattern where none is needed) and application (pattern where change is real).

---

## Concept

### Step 1 — Requirements clarification

Functional:
- Search rooms by **city / dates / guests / room type**.
- A guest **reserves** a room type for a check-in→check-out range.
- **Check-in / check-out** (assign a concrete room, mark occupied/free).
- **Cancel / modify** a reservation; refund policy.
- **Pricing** varies by season/weekend/occupancy.
- Amenities, ratings — mostly catalog metadata.

Non-functional:
- **No overbooking** — reserved count per type per night ≤ capacity. *The* hard invariant.
- **Fast availability search** across date ranges.
- **Atomic reservation** — succeed fully or not at all.
- **Extensible** pricing and search.

Scope we'll assume: multi-hotel, book a `RoomType` (assign `Room` at check-in), nightly pricing via Strategy, cancellation with refund, single-process concurrency with locks.

### Step 2 — Use cases

- Guest searches "NYC, Aug 10–13, 2 guests, King" → sees available room types + total price → reserves → gets a confirmation.
- Two guests race for the last King room over overlapping dates → exactly one succeeds.
- Guest checks in → desk assigns Room 412 → checks out → Room 412 freed for cleaning then future dates.
- Guest cancels → the nights are released, availability restored.

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `Hotel` | Name, address, city, star rating; owns `RoomType`s. |
| `RoomType` | A category (King Deluxe): capacity metadata, list of concrete `Room`s, a `PricingStrategy`. **Bookable unit.** |
| `Room` | A concrete physical room: number, floor, `RoomStatus` (AVAILABLE/OCCUPIED/MAINTENANCE). Assigned late. |
| `DateRange` | `[check_in, check_out)` half-open; the nights `check_in .. check_out-1`. Overlap logic lives here. |
| `Reservation` | Guest + hotel + room type + date range + status + amount; optional assigned `Room`. |
| `ReservationStatus` (Enum) | PENDING / CONFIRMED / CHECKED_IN / CHECKED_OUT / CANCELLED. |
| `Guest` | Profile + contact. |
| `PricingStrategy` | Nightly price given room type + date. Strategy. |
| `AvailabilityService` | Given type + range, is capacity free every night? Owns the overlap check + the lock. |
| `ReservationService` | Orchestrates search → reserve → confirm; owns the reservation lifecycle. |

### Step 4 — Relationships

- `Hotel` **1—\*** `RoomType` (composition).
- `RoomType` **1—\*** `Room` (composition).
- `RoomType` **1—1** `PricingStrategy` (association, injected).
- `Reservation` **\*—1** `RoomType`, **\*—1** `Guest`, **0..1—1** `Room` (room assigned at check-in).
- `AvailabilityService` reads `RoomType`'s reservations to compute overlap.

### Step 5 — Availability as interval overlap

Two ranges `[s1,e1)` and `[s2,e2)` (half-open, checkout day is free) overlap iff `s1 < e2 and s2 < e1`.

For a `RoomType` with capacity `C` and existing confirmed reservations, a new range `[s,e)` is bookable iff for **every night** in `[s,e)`, the number of existing reservations covering that night is `< C`.

- **Naive:** for each night, scan all reservations → `O(nights × reservations)`.
- **Sweep-line / difference array:** `+1` at each reservation's start, `-1` at its end; prefix-sum gives occupancy per night in `O(reservations log reservations)`. Great for a batch availability calendar.
- **Interval tree / segment tree:** `O(log n)` overlap queries; worth it when there are many reservations and frequent point queries. Mention it; the sweep suffices for the interview.

### Step 6 — Pricing via Strategy (justified)

- `BasePricing` — flat nightly rate.
- `SeasonalPricing` — multiplier for defined date windows (peak season, holidays).
- `WeekendPricing` — surcharge Fri/Sat.
- `DynamicPricing` — rate scales with current occupancy of the type.
- These **compose** (decorator-style): `Dynamic(Seasonal(Base))`. Total = sum of nightly prices over the range. A single price field couldn't express any of this.

### Step 7 — Concurrency: overbooking prevention

- The contended resource is **capacity-on-a-night**, per RoomType. Guard each `RoomType`'s availability check-then-reserve with a **per-RoomType lock**.
- Critical section: compute per-night occupancy for the requested range → if every night `< C`, append the reservation → release. Two racing threads for the last room serialize; the second sees occupancy `== C` on some night and fails.
- Room *assignment* at check-in is a separate, cheaper mutation (pick any AVAILABLE `Room` of the type) guarded by the same lock.
- Distributed version: DB row lock on a per-type-per-date inventory table, or optimistic version on an occupancy counter.

---

## Guided Reasoning

Answer before opening the solution.

1. Do guests book a `RoomType` or a specific `Room`? Justify, and say when the concrete `Room` gets assigned.
2. Write the interval-overlap predicate for two half-open date ranges. Why half-open (checkout day free)? Give a boundary example (checkout Aug 12, checkin Aug 12 — overlap or not?).
3. RoomType has capacity 10. State the exact bookability condition for a new range. Why is "10 reservations exist" the *wrong* check?
4. Compare naive per-night scan vs sweep-line vs interval tree for availability. When is each appropriate?
5. Where's the overbooking race? What's the lock granularity and what does the critical section contain?
6. Design the pricing strategies so that "dynamic + seasonal + weekend" can all apply to one booking. Which pattern shape lets them compose?
7. What's the reservation state machine? Which transition assigns a concrete `Room`?
8. A guest modifies dates (Aug 10–13 → Aug 11–14). How do you re-check availability without a window where their own old reservation blocks the new one?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Hotel {
        +str hotel_id
        +str name
        +str city
        +int star_rating
        +List~RoomType~ room_types
    }
    class RoomType {
        +str type_id
        +str name
        +int capacity_guests
        +List~Room~ rooms
        +PricingStrategy pricing
        -Lock _lock
        +List~Reservation~ reservations
        +is_available(range) bool
        +reserve(reservation) bool
        +assign_room() Room
    }
    class Room {
        +str number
        +int floor
        +RoomStatus status
    }
    class RoomStatus {
        <<enum>>
        AVAILABLE
        OCCUPIED
        MAINTENANCE
    }
    class DateRange {
        +date check_in
        +date check_out
        +overlaps(other) bool
        +nights() List~date~
    }
    class Reservation {
        +str reservation_id
        +Guest guest
        +RoomType room_type
        +DateRange dates
        +ReservationStatus status
        +float amount
        +Room assigned_room
    }
    class ReservationStatus {
        <<enum>>
        PENDING
        CONFIRMED
        CHECKED_IN
        CHECKED_OUT
        CANCELLED
    }
    class Guest {
        +str guest_id
        +str name
        +str email
    }
    class PricingStrategy {
        <<interface>>
        +nightly(room_type, day) float
    }
    class ReservationService {
        +search(city, range, guests) List~RoomType~
        +reserve(guest, room_type, range) Reservation
        +check_in(reservation) Room
        +cancel(reservation) void
    }

    Hotel "1" *-- "*" RoomType
    RoomType "1" *-- "*" Room
    RoomType --> PricingStrategy
    RoomType "1" o-- "*" Reservation
    Reservation "*" --> "1" RoomType
    Reservation "*" --> "1" Guest
    Reservation "0..1" --> "1" Room
    Reservation --> DateRange
    Room --> RoomStatus
    ReservationService --> RoomType
```

### Interaction Modeling (Mermaid sequence) — reserve

```mermaid
sequenceDiagram
    actor Guest
    participant RS as ReservationService
    participant RT as RoomType (per-type Lock)
    participant P as PricingStrategy

    Guest->>RS: reserve(guest, "King", Aug10-13)
    RS->>RT: is_available(Aug10-13)?
    activate RT
    Note over RT: acquire lock
    RT->>RT: per-night occupancy < capacity? yes
    RT->>P: nightly(King, Aug10..12)
    P-->>RT: [200, 200, 260]  (weekend surge on 12th)
    RT->>RT: append Reservation (CONFIRMED)
    Note over RT: release lock
    deactivate RT
    RT-->>RS: reservation (amount=660)
    RS-->>Guest: Reservation CONFIRMED
```

### Design Decisions

1. **Book a `RoomType`, assign `Room` at check-in.** Inventory is fungible; committing a specific room early wastes flexibility (can't optimize housekeeping/upgrades). `assigned_room` is null until check-in.
2. **`RoomType` owns availability + the lock.** The overbooking invariant (occupancy ≤ capacity per night) lives where the reservations list lives.
3. **Half-open `DateRange`** so checkout day is free — the standard hotel convention; makes overlap arithmetic clean.
4. **Pricing as composable Strategy.** Nightly rate is a per-day function; `Dynamic(Seasonal(Weekend(Base)))` composes. Total = sum over nights.
5. **Per-RoomType lock** (not per-hotel, not global) — the right granularity: different types don't contend, one type serializes only its own bookings.

### Python Implementation

```python
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from threading import Lock
from typing import Optional, Protocol
import uuid


class RoomStatus(Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    MAINTENANCE = "maintenance"


class ReservationStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class DateRange:
    check_in: date
    check_out: date  # exclusive (guest leaves this morning)

    def __post_init__(self):
        if self.check_out <= self.check_in:
            raise ValueError("check_out must be after check_in")

    def overlaps(self, other: "DateRange") -> bool:
        # half-open: [s1,e1) overlaps [s2,e2) iff s1 < e2 and s2 < e1
        return self.check_in < other.check_out and other.check_in < self.check_out

    def nights(self) -> list[date]:
        days, d = [], self.check_in
        while d < self.check_out:
            days.append(d)
            d += timedelta(days=1)
        return days


@dataclass(frozen=True)
class Room:
    number: str
    floor: int
    status: RoomStatus = RoomStatus.AVAILABLE


@dataclass
class Guest:
    guest_id: str
    name: str
    email: str


class PricingStrategy(Protocol):
    def nightly(self, room_type: "RoomType", day: date) -> float: ...


class BasePricing:
    def __init__(self, rate: float):
        self.rate = rate

    def nightly(self, room_type: "RoomType", day: date) -> float:
        return self.rate


class WeekendPricing:
    """Decorator: +surcharge on Fri/Sat."""
    def __init__(self, base: PricingStrategy, surcharge: float = 60.0):
        self.base = base
        self.surcharge = surcharge

    def nightly(self, room_type: "RoomType", day: date) -> float:
        price = self.base.nightly(room_type, day)
        return price + self.surcharge if day.weekday() >= 4 else price


class SeasonalPricing:
    """Decorator: multiplier within a peak window."""
    def __init__(self, base: PricingStrategy, window: DateRange, multiplier: float):
        self.base = base
        self.window = window
        self.multiplier = multiplier

    def nightly(self, room_type: "RoomType", day: date) -> float:
        price = self.base.nightly(room_type, day)
        in_window = self.window.check_in <= day < self.window.check_out
        return price * self.multiplier if in_window else price


@dataclass
class Reservation:
    reservation_id: str
    guest: Guest
    room_type: "RoomType"
    dates: DateRange
    amount: float
    status: ReservationStatus = ReservationStatus.CONFIRMED
    assigned_room: Optional[Room] = None


class RoomType:
    def __init__(self, type_id: str, name: str, rooms: list[Room],
                 pricing: PricingStrategy, capacity_guests: int = 2):
        self.type_id = type_id
        self.name = name
        self.rooms = rooms
        self.pricing = pricing
        self.capacity_guests = capacity_guests
        self.reservations: list[Reservation] = []
        self._lock = Lock()

    @property
    def capacity(self) -> int:
        return len(self.rooms)

    def _active(self) -> list[Reservation]:
        return [r for r in self.reservations
                if r.status in (ReservationStatus.CONFIRMED,
                                ReservationStatus.CHECKED_IN)]

    def _occupancy_ok(self, dates: DateRange, exclude: Optional[str] = None) -> bool:
        """True iff every night in `dates` has a free room. O(nights * reservations)."""
        cap = self.capacity
        active = [r for r in self._active() if r.reservation_id != exclude]
        for night in dates.nights():
            night_range = DateRange(night, night + timedelta(days=1))
            count = sum(1 for r in active if r.dates.overlaps(night_range))
            if count >= cap:
                return False
        return True

    def quote(self, dates: DateRange) -> float:
        return sum(self.pricing.nightly(self, d) for d in dates.nights())

    def reserve(self, guest: Guest, dates: DateRange) -> Optional[Reservation]:
        with self._lock:  # check-then-act must be atomic to prevent overbooking
            if not self._occupancy_ok(dates):
                return None
            res = Reservation(
                reservation_id=str(uuid.uuid4()),
                guest=guest, room_type=self, dates=dates,
                amount=self.quote(dates),
                status=ReservationStatus.CONFIRMED,
            )
            self.reservations.append(res)
            return res

    def check_in(self, reservation: Reservation) -> Optional[Room]:
        with self._lock:
            room = next((r for r in self.rooms
                         if r.status == RoomStatus.AVAILABLE), None)
            if room is None:
                return None
            occupied = Room(room.number, room.floor, RoomStatus.OCCUPIED)
            self.rooms[self.rooms.index(room)] = occupied
            reservation.assigned_room = occupied
            reservation.status = ReservationStatus.CHECKED_IN
            return occupied

    def cancel(self, reservation: Reservation) -> None:
        with self._lock:
            reservation.status = ReservationStatus.CANCELLED

    def modify(self, reservation: Reservation, new_dates: DateRange) -> bool:
        with self._lock:
            # exclude the reservation's own nights so it doesn't block itself
            if not self._occupancy_ok(new_dates, exclude=reservation.reservation_id):
                return False
            reservation.dates = new_dates
            reservation.amount = self.quote(new_dates)
            return True
```

### Code Walkthrough

- `DateRange` is `frozen`, validates `check_out > check_in`, and encodes overlap once. `nights()` enumerates the billable/occupied nights (checkout excluded).
- `_occupancy_ok` is the core: for each night, count overlapping active reservations; fail if any night is at capacity. This is the "count per night," not "total reservations," that Reasoning Q3 warns about.
- Pricing decorators (`Weekend`, `Seasonal`) wrap a `base` — `SeasonalPricing(WeekendPricing(BasePricing(180)), peak, 1.5)` applies weekend surcharge then a seasonal multiplier, composing cleanly. `quote` sums nights.
- `reserve` wraps check-then-act in `self._lock` → the overbooking race is closed at per-type granularity.
- `modify` passes `exclude=reservation_id` so the reservation's existing nights don't count against its own new range (Reasoning Q8).

### Tests

```python
def test_no_overbooking():
    rooms = [Room("101", 1), Room("102", 1)]  # capacity 2
    rt = RoomType("king", "King", rooms, BasePricing(200))
    aug = lambda d: date(2026, 8, d)
    assert rt.reserve(Guest("g1", "A", "a@x"), DateRange(aug(10), aug(13)))
    assert rt.reserve(Guest("g2", "B", "b@x"), DateRange(aug(11), aug(14)))
    # both overlap the night of Aug 11-12 -> capacity full for that night
    assert rt.reserve(Guest("g3", "C", "c@x"), DateRange(aug(11), aug(12))) is None
    # but a non-overlapping range still books
    assert rt.reserve(Guest("g4", "D", "d@x"), DateRange(aug(14), aug(16)))
    print("PASS: no overbooking; non-overlapping still books")


def test_concurrent_last_room():
    import threading
    rooms = [Room("101", 1)]  # capacity 1
    rt = RoomType("king", "King", rooms, BasePricing(200))
    aug = lambda d: date(2026, 8, d)
    results, gate = [], threading.Barrier(10)

    def worker(i):
        gate.wait()
        r = rt.reserve(Guest(f"g{i}", str(i), "x"), DateRange(aug(10), aug(12)))
        results.append(r is not None)

    ts = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert results.count(True) == 1, f"expected 1 winner, got {results.count(True)}"
    print("PASS: exactly one winner for the last room")


def test_weekend_seasonal_pricing():
    peak = DateRange(date(2026, 8, 1), date(2026, 9, 1))
    pricing = SeasonalPricing(WeekendPricing(BasePricing(100), 40), peak, 2.0)
    rt = RoomType("king", "King", [Room("1", 1)], pricing)
    # Aug 14 2026 is a Friday (weekday 4): (100+40)*2 = 280
    q = rt.quote(DateRange(date(2026, 8, 14), date(2026, 8, 15)))
    assert q == 280, q
    print("PASS: composed pricing =", q)


if __name__ == "__main__":
    test_no_overbooking()
    test_concurrent_last_room()
    test_weekend_seasonal_pricing()
```

### Senior Discussion

- **RoomType vs Room** is the analog of BookMyShow's `Movie`/`BookItem`. Booking the abstract type and assigning the concrete instance late is standard for fungible inventory (also airlines with seat-class fare buckets).
- **Interval structure choice:** the per-night scan is `O(nights × reservations)`. For a busy hotel querying a 6-month calendar, switch to a **difference array / sweep-line** to compute the full occupancy curve in one pass, or an **interval/segment tree** for `O(log n)` point queries. Name the upgrade path; don't over-engineer the interview answer.
- **Lock granularity:** per-RoomType is the sweet spot. Per-hotel over-serializes (unrelated types block each other); per-reservation is meaningless (the contention is the shared count). At DB scale: a per-type-per-date inventory row with `SELECT ... FOR UPDATE`, or an occupancy counter with optimistic versioning.
- **Overbooking on purpose:** real hotels *intentionally* overbook (expected no-shows). Model it as `capacity = physical_rooms + overbook_buffer` — a one-line policy change the design already supports.

### Refactoring Exercise

1. Replace `_occupancy_ok`'s per-night scan with a sweep-line: build a `dict[date,int]` delta map from all active reservations once, prefix-sum it, and check the requested nights against it. Compare complexity.
2. Add `DynamicPricing` whose nightly rate = base × (1 + occupancy_fraction). Verify it composes with Seasonal.
3. Add an `overbook_buffer` to `RoomType.capacity` and a test that it allows exactly `buffer` extra reservations.
4. Extract `AvailabilityService` from `RoomType` so the type is a pure data holder and availability logic is testable in isolation. Discuss the trade-off (cohesion vs. a thinner entity).

### Interview Questions

1. Do guests book a room type or a specific room? When is the concrete room assigned, and why late?
2. Give the half-open overlap predicate and explain the checkout-day boundary.
3. Capacity 10 — what's the exact bookability check for a new range? Why is "count all reservations" wrong?
4. Where's the overbooking race, what's your lock granularity, and what's inside the critical section?
5. Design pricing so seasonal + weekend + dynamic all apply. Which pattern, and how do they compose?
6. Availability over a 6-month calendar is slow. What data structure fixes it?
7. How do you support intentional overbooking for expected no-shows?
8. Guest modifies their dates — how do you re-check availability without their own reservation blocking the change?

</details>
