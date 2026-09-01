# Day 43 — Ride Sharing (Uber): The Design Phase

> Week 7 · Day 43 · Estimated 90–120 min
> Prereq: Weeks 1–6. You know SOLID, Strategy, State, Observer, Factory, and thread-safety.
> **This is a design-only day.** No implementation code. We produce requirements, entities, relationships, interfaces, and diagrams. Day 44 implements matching + concurrency.

---

## Learning Objective

By the end of this lesson you will be able to:

- Take the vague prompt **"Design Uber"** and drive it to a bounded, defensible scope through clarifying questions.
- Decompose a **platform** (as opposed to a single-machine problem like a parking lot) into **service boundaries**: rider-facing, driver-facing, matching, pricing, trip lifecycle.
- Identify where **Strategy** (matching, pricing/surge) and **State** (trip lifecycle) are *justified* by real variability — not bolted on.
- Produce a class diagram and a request→match→trip sequence diagram you could hand to an implementer.

---

## Mental Model

> **A ride-sharing system is a matching engine wrapped in a lifecycle. Everything else — pricing, notifications, payments — hangs off two events: "a rider wants a ride" and "the trip state changed."**

A parking lot is a *closed inventory* problem: fixed spots, allocate one. Uber is an *open, moving inventory* problem: drivers are spots that move, appear, and disappear in real time, and demand is spatially and temporally bursty. That single difference — **moving supply meeting moving demand** — is why matching and geospatial reasoning dominate the design.

Hold two funnels in your head:
1. **The dispatch funnel:** rider request → candidate drivers (geo query) → ranked candidates (matching strategy) → offer → accept → trip.
2. **The lifecycle funnel:** REQUESTED → MATCHED → EN_ROUTE → STARTED → COMPLETED (with CANCELLED as an exit at several points).

Design the seams so pricing, surge, and matching are all **pluggable**, because in the real product they change constantly and independently.

---

## Why This Matters

**In interviews.** "Design Uber" is a top-5 senior LLD/OOD prompt. It separates candidates who model *platforms* from those who only model *objects*. The interviewer is watching for: Do you find the matching service boundary? Do you isolate pricing/surge so it can change without touching dispatch? Do you model the trip as a state machine rather than a pile of booleans? Do you spot the concurrency hazard (two riders, one driver) before being asked?

**In real systems.** Every marketplace/dispatch product — food delivery, freight, on-demand labor, ad auctions — is a variation of this. The extensibility points you choose here (matching Strategy, pricing Strategy, trip State) are exactly the seams that let a real business A/B test pricing and swap matching algorithms without rewrites.

**Why design-first, enforced.** If you jump to code you will hardcode "nearest driver wins" and a flat fare, and you will represent the trip with `is_started`/`is_completed` booleans. Then surge pricing and pooled rides arrive and your code fights you. Designing the seams first is the entire lesson.

---

## Concept — running the pipeline

### Stage 0: Clarify the vague prompt

The prompt is just **"Design Uber."** Ask sharp questions, grouped:

**Scope / product surface**
- Just solo rides (UberX), or also pooled (UberPool), scheduled rides, rentals? (Pooling changes matching from 1:1 to 1:N.)
- One city or global? (Affects geo-indexing granularity, timezones, currency — we'll bound to one city, extensible.)
- Do we model the payment rail, or stub it? (Stub — payment is its own domain.)

**Actors & core flow**
- Rider requests → we find a driver → driver drives to pickup → trip → drop-off → fare → rating. Confirm this is the happy path.
- Who can cancel, and when? (Rider before start; driver before start; system on timeout.)

**Matching**
- Match by nearest distance? Nearest ETA (accounts for traffic/one-ways)? Highest driver rating? Fewest cancellations? → **This variability screams Strategy.**
- Do drivers *accept/decline* offers, or is assignment automatic? (Offer/accept — this creates the concurrency hazard.)

**Pricing**
- Flat per-trip? Distance + time? Surge multiplier by zone/time? Per vehicle class? → **Variability again → Strategy.**
- Is surge computed at request time and locked, or live? (Lock the quote at request time — critical for trust and testability.)

**Geo / scale**
- How many active drivers per city (hundreds? tens of thousands)? Drives the geospatial index choice (grid vs quadtree) — we discuss both Day 44.
- How fresh are driver locations (ping every few seconds)?

**Non-functional**
- Concurrency: many riders and drivers acting simultaneously; a driver must be offered to at most one rider at a time. (Central to Day 44.)
- Availability, persistence, latency SLAs — acknowledge, then bound out for LLD.

**State your assumptions explicitly:**

> **Bounded scope (our assumptions):** One city. Solo rides only (pooling noted as an extensibility axis). Vehicle classes: ECONOMY, PREMIUM, XL. Drivers ping location periodically; we keep the latest. Matching = pluggable **Strategy** (default: nearest by ETA). Pricing = pluggable **Strategy** producing a **locked quote** at request time; surge is a multiplier from a `SurgePricingStrategy`. Drivers receive an **offer** and accept/decline; a driver can be offered to **at most one** rider at a time (concurrency-critical). Trip lifecycle modeled as an explicit **state machine**. Payment and mapping/ETA are **injected interfaces**, stubbed. In-memory storage. Ratings modeled thinly.

Naming what's *out* (pooling, multi-city, real payment rail, real routing) is as important as what's in.

### Stage 1: Use Cases

1. **Rider requests a ride** → system produces a fare **quote**, finds candidate drivers, sends an **offer** to the best candidate.
2. **Driver accepts offer** → trip transitions REQUESTED→MATCHED; driver reserved; other riders can no longer be offered this driver.
3. **Driver declines / offer times out** → system offers the next candidate.
4. **Driver arrives & starts trip** → MATCHED→STARTED.
5. **Trip completes** → STARTED→COMPLETED; fare finalized from the locked quote + actuals; both parties rate.
6. **Rider cancels** (before start) → CANCELLED; driver released back to the available pool.
7. **No drivers available** → request rejected gracefully.
8. **Driver goes online/offline** → enters/leaves the matchable pool and geo-index.

### Stage 2: Entities (nouns with identity/state)

- **Rider** (id, name, rating, current `Location`)
- **Driver** (id, name, rating, `VehicleClass`, `DriverStatus`, current `Location`)
- **Location** (lat, lng) — a value object; supports distance
- **VehicleClass** (enum: ECONOMY, PREMIUM, XL)
- **DriverStatus** (enum: OFFLINE, AVAILABLE, OFFERED, ON_TRIP)
- **Trip** (id, rider, driver, pickup, dropoff, `TripState`, quote, timestamps)
- **TripState** (enum + State machine: REQUESTED, MATCHED, STARTED, COMPLETED, CANCELLED)
- **Fare / Quote** (base, distance, time, surge multiplier, total) — the *locked* estimate
- **RideRequest** (rider, pickup, dropoff, requested vehicle class, timestamp)
- **Offer** (trip/request, driver, expiry) — the transient reservation handshake

Behavioral abstractions (become interfaces, not data):
- **MatchingStrategy** — how to rank candidate drivers
- **PricingStrategy** / **SurgePricingStrategy** — how to compute the quote
- **DriverLocationIndex** — the geospatial lookup (grid/quadtree — Day 44)
- **RoutingService** — distance/ETA (stubbed)
- **PaymentService** — charge the rider (stubbed)
- **Notifier / TripObserver** — push updates (Observer)

Reject non-entities: "map," "phone," "GPS" (mechanisms), "surge" alone (it's an attribute of a pricing strategy's output).

### Stage 3: Responsibilities (verbs → single owner, SRP)

| Responsibility | Owner | Rationale |
|---|---|---|
| Hold current location & status | `Driver` / `Rider` | State holders own their state. |
| Find candidate drivers near a point | `DriverLocationIndex.nearby(location, radius)` | Geospatial concern isolated. |
| Rank candidates for a request | `MatchingStrategy.rank(request, candidates)` | Matching *varies* → Strategy. |
| Compute a locked fare quote | `PricingStrategy.quote(request, route)` | Pricing *varies* → Strategy. |
| Apply surge multiplier | `SurgePricingStrategy.multiplier(zone, time)` | Surge changes independently of base pricing. |
| Reserve a driver for an offer | `Driver.reserve()` / `DispatchService` | Prevents double-offer (concurrency). |
| Drive the trip lifecycle | `Trip` + `TripState` | State-specific rules live in states, not `if`s. |
| Orchestrate request→offer→match | `DispatchService` (coordinator/facade) | One place owns the dance. |
| Notify parties of state changes | `Trip` (subject) → observers | Decouples delivery from lifecycle. |
| Finalize & charge | `TripService` + `PaymentService` | Payment is an injected boundary. |

### Stage 4: Relationships (Day 11 toolbox)

- `DispatchService` **association** `DriverLocationIndex`, `MatchingStrategy`, `PricingStrategy` — all **injected** (DIP). It holds references; it doesn't own their lifecycle.
- `Trip` **association** `Rider`, `Driver` — links participants for a session; both outlive the trip.
- `Trip` **composition** `Quote` — the quote is created with and belongs to the trip.
- `Trip` **has-a** `TripState` — the current state object (State pattern).
- `Driver` **has-a** `Location`, `DriverStatus`, `VehicleClass` — value/attribute composition.
- `DriverLocationIndex` **aggregation** `Driver` — indexes drivers it does not own.
- `PricingStrategy` **association** `SurgePricingStrategy` — base pricing consults surge; surge is swappable on its own.

### Stage 5: Service boundaries (the platform lens)

Even in an LLD, name the seams — they map to how you'd split classes/modules:

- **Rider/Driver domain** — identity, profile, status, location updates.
- **Location/Geo service** — the `DriverLocationIndex`; pure spatial queries.
- **Dispatch/Matching service** — turns a `RideRequest` into an accepted `Trip`; owns offer/accept, uses `MatchingStrategy`.
- **Pricing service** — quotes; owns `PricingStrategy` + surge.
- **Trip lifecycle service** — the state machine, notifications, finalization.
- **Payment/Notification** — injected boundaries (stubbed).

The value of naming boundaries: it tells you *what can change independently*. Surge should never require touching the geo index; matching should never require touching pricing.

### Stage 6: Where patterns are *justified*

- **Strategy — matching.** "Nearest distance" vs "nearest ETA" vs "highest acceptance rate" are interchangeable algorithms selected at runtime. Textbook Strategy. An `if/else` here would violate OCP and bloat `DispatchService`.
- **Strategy — pricing/surge.** Base fare formula and surge multiplier vary by market and experiment. Two composed strategies keep them independently swappable.
- **State — trip lifecycle.** Each state permits different transitions (you can `cancel` a MATCHED trip but not a COMPLETED one; you can only `start` a MATCHED trip). State pattern keeps transition rules in state classes rather than a growing `if self.state == ...` in `Trip`.
- **Observer — trip updates.** Rider app, driver app, analytics, and notifications all react to trip state changes. Subject/observer decouples the lifecycle from who cares.
- **Factory (light).** Building the right `PricingStrategy`/`MatchingStrategy` from config can use a small factory — justified only if selection logic grows.

Patterns we deliberately **avoid** for now: no Command (no undo/queueing of user actions needed here), no Visitor, no elaborate builders. Restraint is a senior signal.

---

## Guided Reasoning (answer before opening the solution)

Write your answers in `exercises/day43.md` or reply in chat. **Do not peek.**

1. Why is a parking spot allocation *not* a good mental model for driver matching? Name the two properties of Uber's "inventory" that break the parking-lot analogy.
2. The interviewer says: "Just always pick the nearest driver by straight-line distance." Give two concrete product reasons that's wrong, and explain why Strategy still helps even if today you only ship one algorithm.
3. Should the fare be computed at **request time** (locked quote) or at **completion**? Argue both sides. What does locking buy you for *testing* and *trust*?
4. List every point in the lifecycle where a **cancellation** is legal and what must happen to the driver in each case. Why does this argue for State over booleans?
5. Two riders request a ride within milliseconds and the best candidate for both is Driver D. What invariant must hold, and *which entity* should own enforcing it? (Design-level answer; implementation is Day 44.)
6. Where does surge pricing live so that changing the surge formula never touches matching or the geo index? Draw the dependency arrows.
7. Why model `Location` as a value object rather than an entity with identity?
8. If we later add **UberPool** (one driver, multiple riders), which of your abstractions survive unchanged and which must change? (This tests whether your seams are in the right place.)

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Location {
        +float lat
        +float lng
        +distance_to(other) float
    }
    class VehicleClass {
        <<enum>>
        ECONOMY
        PREMIUM
        XL
    }
    class DriverStatus {
        <<enum>>
        OFFLINE
        AVAILABLE
        OFFERED
        ON_TRIP
    }
    class Rider {
        +str id
        +str name
        +float rating
        +Location location
    }
    class Driver {
        +str id
        +str name
        +float rating
        +VehicleClass vehicle_class
        +DriverStatus status
        +Location location
        +reserve() bool
        +release()
        +start_trip()
    }
    class RideRequest {
        +Rider rider
        +Location pickup
        +Location dropoff
        +VehicleClass requested_class
        +datetime requested_at
    }
    class Quote {
        +float base
        +float distance_cost
        +float time_cost
        +float surge_multiplier
        +float total
    }
    class Trip {
        +str id
        +Rider rider
        +Driver driver
        +Location pickup
        +Location dropoff
        +Quote quote
        +TripState state
        +request()
        +match(driver)
        +start()
        +complete()
        +cancel()
        +add_observer(o)
    }
    class TripState {
        <<interface>>
        +match(trip, driver)
        +start(trip)
        +complete(trip)
        +cancel(trip)
        +name() str
    }
    class MatchingStrategy {
        <<interface>>
        +rank(request, candidates) List~Driver~
    }
    class PricingStrategy {
        <<interface>>
        +quote(request, route) Quote
    }
    class SurgePricingStrategy {
        <<interface>>
        +multiplier(zone, at) float
    }
    class DriverLocationIndex {
        <<interface>>
        +update(driver)
        +nearby(location, radius_km) List~Driver~
    }
    class RoutingService {
        <<interface>>
        +route(a, b) Route
    }
    class TripObserver {
        <<interface>>
        +on_trip_event(trip, event)
    }
    class DispatchService {
        -DriverLocationIndex index
        -MatchingStrategy matcher
        -PricingStrategy pricing
        -RoutingService routing
        +request_ride(request) Trip
        +handle_accept(trip, driver)
        +handle_decline(trip, driver)
    }

    DispatchService --> DriverLocationIndex
    DispatchService --> MatchingStrategy
    DispatchService --> PricingStrategy
    DispatchService --> RoutingService
    PricingStrategy --> SurgePricingStrategy
    Trip --> Rider
    Trip --> Driver
    Trip *-- Quote
    Trip --> TripState
    Driver --> Location
    Driver --> VehicleClass
    Driver --> DriverStatus
    Rider --> Location
    DriverLocationIndex o-- Driver
    Trip o-- TripObserver
    TripState <|.. RequestedState
    TripState <|.. MatchedState
    TripState <|.. StartedState
    TripState <|.. CompletedState
    TripState <|.. CancelledState
```

### Interaction Modeling (Mermaid sequence) — request → match → trip

```mermaid
sequenceDiagram
    actor Rider
    participant Dispatch as DispatchService
    participant Pricing as PricingStrategy
    participant Index as DriverLocationIndex
    participant Match as MatchingStrategy
    participant Trip
    actor Driver

    Rider->>Dispatch: request_ride(pickup, dropoff, ECONOMY)
    Dispatch->>Pricing: quote(request, route)
    Pricing-->>Dispatch: Quote(total, surge=1.4)  // locked
    Dispatch->>Index: nearby(pickup, radius=3km)
    Index-->>Dispatch: [D1, D2, D3]
    Dispatch->>Match: rank(request, [D1,D2,D3])
    Match-->>Dispatch: [D2, D1, D3]  // best first
    Dispatch->>Driver: offer(trip)  // D2, reserve()
    Note over Driver: D2 is now OFFERED\n(cannot be offered elsewhere)
    Driver-->>Dispatch: accept()
    Dispatch->>Trip: match(D2)  // REQUESTED -> MATCHED
    Trip-->>Rider: on_trip_event(MATCHED)
    Driver->>Trip: start()  // MATCHED -> STARTED
    Trip-->>Rider: on_trip_event(STARTED)
    Driver->>Trip: complete()  // STARTED -> COMPLETED
    Trip-->>Rider: on_trip_event(COMPLETED, fare)
```

### Design Decisions

1. **Locked quote at request time.** `PricingStrategy.quote()` runs *before* matching and the result is stored on the `Trip`. This makes fares deterministic for tests, honest for riders, and decouples pricing from trip duration jitter. Actuals can adjust at completion, but the surge multiplier is frozen.

2. **Two composed pricing strategies.** `PricingStrategy` owns the base formula; it *consults* a `SurgePricingStrategy`. Changing surge (e.g., new zone model) never touches base pricing or matching. This is composition-over-inheritance and OCP in action.

3. **Matching is a Strategy, injected into Dispatch.** `DispatchService` never knows *how* candidates are ranked. Swap `NearestDistanceMatching` for `NearestEtaMatching` without editing dispatch — the seam that lets a real business experiment.

4. **Trip as a State machine.** Each concrete state (`RequestedState`, `MatchedState`, …) implements the transition methods and raises on illegal transitions. `Trip` delegates. This kills the boolean-flag explosion and centralizes "what's legal now."

5. **Geo index behind an interface.** `DriverLocationIndex` hides whether we use a grid or quadtree (Day 44). Dispatch depends on `nearby()`, not on the data structure. DIP again.

6. **Observer for trip events.** `Trip` is the subject; rider app, driver app, notifications, and analytics are observers. Adding "send a push on MATCHED" means adding an observer, not editing `Trip`.

7. **Offer/reserve owns the concurrency invariant.** A driver can be `reserve()`d only once; `reserve()` returns `False` if already OFFERED/ON_TRIP. This is where Day 44's lock lives. The *design* names the invariant now: **a driver is offered to at most one active request at a time.**

### Python Implementation (design-level skeletons — full impl is Day 44)

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol, runtime_checkable
import math
import datetime as dt


class VehicleClass(Enum):
    ECONOMY = "economy"
    PREMIUM = "premium"
    XL = "xl"


class DriverStatus(Enum):
    OFFLINE = "offline"
    AVAILABLE = "available"
    OFFERED = "offered"
    ON_TRIP = "on_trip"


@dataclass(frozen=True)
class Location:
    lat: float
    lng: float

    def distance_to(self, other: "Location") -> float:
        # Haversine (km) — good enough for candidate filtering.
        r = 6371.0
        dlat = math.radians(other.lat - self.lat)
        dlng = math.radians(other.lng - self.lng)
        a = (math.sin(dlat / 2) ** 2
             + math.cos(math.radians(self.lat)) * math.cos(math.radians(other.lat))
             * math.sin(dlng / 2) ** 2)
        return r * 2 * math.asin(math.sqrt(a))


@dataclass
class Quote:
    base: float
    distance_cost: float
    time_cost: float
    surge_multiplier: float

    @property
    def total(self) -> float:
        return round((self.base + self.distance_cost + self.time_cost)
                     * self.surge_multiplier, 2)


# ---- Behavioral interfaces (Strategy / DIP seams) ----

@runtime_checkable
class SurgePricingStrategy(Protocol):
    def multiplier(self, zone: str, at: dt.datetime) -> float: ...


class PricingStrategy(ABC):
    @abstractmethod
    def quote(self, request: "RideRequest", distance_km: float,
              eta_min: float) -> Quote: ...


class MatchingStrategy(ABC):
    @abstractmethod
    def rank(self, request: "RideRequest",
             candidates: list["Driver"]) -> list["Driver"]: ...


@runtime_checkable
class DriverLocationIndex(Protocol):
    def update(self, driver: "Driver") -> None: ...
    def nearby(self, location: Location, radius_km: float) -> list["Driver"]: ...


# ---- Entities ----

@dataclass
class Rider:
    id: str
    name: str
    rating: float = 5.0
    location: Location | None = None


@dataclass
class Driver:
    id: str
    name: str
    vehicle_class: VehicleClass
    location: Location
    rating: float = 5.0
    status: DriverStatus = DriverStatus.AVAILABLE

    def reserve(self) -> bool:
        """Design-level: the concurrency guard lives here (locking on Day 44)."""
        if self.status != DriverStatus.AVAILABLE:
            return False
        self.status = DriverStatus.OFFERED
        return True

    def release(self) -> None:
        self.status = DriverStatus.AVAILABLE

    def confirm_on_trip(self) -> None:
        self.status = DriverStatus.ON_TRIP


@dataclass
class RideRequest:
    rider: Rider
    pickup: Location
    dropoff: Location
    requested_class: VehicleClass
    requested_at: dt.datetime = field(default_factory=dt.datetime.utcnow)


# ---- Trip State (State pattern) — interfaces + skeleton ----

class TripState(ABC):
    @abstractmethod
    def name(self) -> str: ...

    def match(self, trip: "Trip", driver: Driver) -> None:
        raise IllegalTransition(f"cannot match from {self.name()}")

    def start(self, trip: "Trip") -> None:
        raise IllegalTransition(f"cannot start from {self.name()}")

    def complete(self, trip: "Trip") -> None:
        raise IllegalTransition(f"cannot complete from {self.name()}")

    def cancel(self, trip: "Trip") -> None:
        raise IllegalTransition(f"cannot cancel from {self.name()}")


class IllegalTransition(Exception):
    pass


# Concrete states implemented fully on Day 44.
class Trip:
    """Coordinator of one ride's lifecycle; delegates transitions to state."""
    def __init__(self, trip_id: str, request: RideRequest, quote: Quote):
        self.id = trip_id
        self.rider = request.rider
        self.driver: Driver | None = None
        self.pickup = request.pickup
        self.dropoff = request.dropoff
        self.quote = quote
        self._state: TripState  # set to RequestedState on Day 44
        self._observers: list = []

    def add_observer(self, obs) -> None:
        self._observers.append(obs)

    def _notify(self, event: str) -> None:
        for obs in self._observers:
            obs.on_trip_event(self, event)
```

> The State transitions, `DispatchService`, the geo index, and thread-safety are implemented in full on **Day 44**. Today we stop at defensible skeletons — that's the discipline.

### Code Walkthrough

- `Location` is a **frozen dataclass** — a value object with no identity, safe to share and hash. `distance_to` uses Haversine for candidate filtering (ETA comes from `RoutingService`).
- `Quote.total` derives from components × surge; the multiplier is *stored*, so re-reading a trip reproduces the exact locked fare.
- `PricingStrategy` and `MatchingStrategy` are `ABC`s (we want enforced subclassing); `DriverLocationIndex` and `SurgePricingStrategy` are `Protocol`s (structural — any conforming object works, easy to fake in tests).
- `Driver.reserve()` is the **single owner** of the "offered to at most one" invariant. Today it's a plain flag check; Day 44 wraps it in a lock so the check-and-set is atomic.
- `Trip` holds observers and a `_state`; it exposes lifecycle verbs that delegate to the current state object. No `if self.state == ...` anywhere.

### Senior Discussion

- **Why locked quotes?** Trust and determinism. A rider who is quoted $18 must not be charged $27 because traffic was bad. Surge is frozen at request; only metered actuals (extra distance) adjust, and even those are bounded by policy.
- **Grid vs quadtree (preview).** A uniform **grid** is O(1) to update and query a cell, dead simple, but wastes space in sparse areas and hot-spots in dense ones. A **quadtree** adapts to density but is costlier to update as drivers move constantly. Real systems often use grid + geohash for the update-heavy driver stream. Full treatment Day 44.
- **Where's the auction?** Real Uber sometimes broadcasts to several drivers. Our design supports it: `MatchingStrategy.rank` already returns an ordered list; `DispatchService` can offer sequentially or in a small fan-out — the seam is there.
- **Idempotency.** `request_ride` should be idempotent per client request id so a retrying phone doesn't create two trips. Note it now; implement with a request-id map.
- **Pooling extensibility.** For UberPool, `Trip` becomes 1 driver : N riders, and `MatchingStrategy` must consider route overlap. `PricingStrategy`, `DriverLocationIndex`, and the State machine survive largely intact — evidence the seams are placed well.

### Refactoring Exercise

You are handed a legacy `RideManager` god-class:

```python
class RideManager:
    def request(self, rider, pickup, dropoff, klass):
        drivers = self.db.all_drivers()
        best = None
        for d in drivers:                       # linear scan, no geo index
            if d.status == "available" and d.klass == klass:
                dist = haversine(pickup, d.loc)
                if best is None or dist < best[1]:
                    best = (d, dist)
        if not best:
            raise Exception("no driver")
        d = best[0]
        d.status = "on_trip"                    # no reserve/offer step
        fare = 5 + 2 * haversine(pickup, dropoff)  # pricing hardcoded
        if is_peak():                           # surge hardcoded
            fare *= 1.5
        trip = {"rider": rider, "driver": d, "fare": fare, "state": "started"}
        return trip
```

Refactor toward the design:
1. Extract the linear scan behind `DriverLocationIndex.nearby()`.
2. Extract ranking into a `MatchingStrategy`.
3. Extract fare + surge into `PricingStrategy` + `SurgePricingStrategy`.
4. Replace the string `state` and the missing offer step with the `Trip` State machine and a `reserve()`/accept handshake.
5. Represent the trip as an object, not a dict.

State which SOLID principle each step restores.

### Interview Questions

1. Walk me through what happens from "rider taps request" to "driver accepts." Which component owns which step?
2. I want to A/B test a new matching algorithm on 5% of requests. What changes in your design? (Answer: swap/route `MatchingStrategy`; nothing else moves.)
3. Why compute the fare before matching? What breaks if you compute it at completion?
4. Two riders both want driver D. Where is the invariant enforced and what is it? How would you make the check atomic?
5. Grid vs quadtree for driver location — when would you pick each?
6. A driver declines. Trace the flow. What state is the trip in, and what happens to the offer?
7. How would you add scheduled rides? Pooled rides? Which abstractions change?
8. Where do notifications fit, and why is Observer better than calling the push service inside `Trip.match()`?

</details>

---

## Definition of Done (Day 43)

- [ ] You clarified scope with grouped questions and stated explicit assumptions before designing.
- [ ] You produced a class diagram with Strategy (matching, pricing/surge), State (trip), Observer (events), and an injected geo index.
- [ ] You produced a request→match→trip sequence diagram.
- [ ] You can name the concurrency invariant and its owner *without* writing the lock yet.
- [ ] You logged one weak area in `DESIGN_JOURNAL.md`.

Next: **Day 44 — Matching & Concurrency.** We implement the geo index, the State machine, the dispatch loop, and make "two riders, one driver" correct under threads.
