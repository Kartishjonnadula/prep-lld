# Day 44 — Ride Sharing: Matching & Concurrency

> Week 7 · Day 44 · Estimated 120–150 min
> Prereq: Day 43 (design), Week 4 (threading, Lock, RLock, thread pools).
> Today we **implement**: the geospatial index, the trip State machine, the dispatch/offer loop, and the concurrency guard that makes "two riders, one driver" correct. Tests included.

---

## Learning Objective

By the end of this lesson you will be able to:

- Implement a **pluggable geospatial index** (uniform grid) behind an interface, and articulate the grid-vs-quadtree trade-off.
- Implement the **trip State machine** (REQUESTED → MATCHED → STARTED → COMPLETED, with CANCELLED) so illegal transitions raise instead of silently corrupting state.
- Implement a **dispatch loop** with an offer/accept handshake.
- Make driver reservation **thread-safe** so a driver is offered to at most one rider — the classic race.
- Write tests that *prove* the race is handled, not just that the happy path works.

---

## Mental Model

> **Matching is a query over moving points; the lifecycle is a guarded transition graph; and the whole thing lives in a world where two threads want the same driver at the same nanosecond. Get the guard wrong and you double-book a human being.**

Three sub-problems, three techniques:
1. **Where are the nearby drivers?** → a spatial data structure (grid/quadtree). Bucket the world; only scan nearby buckets.
2. **What can this trip do next?** → a State machine. Legality lives in state objects.
3. **Can I claim this driver?** → an atomic check-and-set under a lock. The check ("is this driver free?") and the set ("mark them mine") must be one indivisible step.

The bug that separates juniors from seniors: doing the check and the set as two steps, so two threads both pass the check before either sets.

---

## Why This Matters

**In interviews.** After you design Uber, the interviewer *always* asks: "Two riders request the same driver simultaneously — what happens?" A candidate who says "I'd use a lock" without knowing *what to lock* and *why check-then-act is unsafe* gets a mid score. A candidate who implements an atomic `reserve()` and writes a test that spawns threads to prove it, gets a strong-hire signal.

**In real systems.** This exact pattern — atomic reservation of a shared, limited resource under contention — is inventory reservation, seat booking, ad-slot allocation, connection pooling. The technique transfers everywhere.

---

## Concept

### 1. Geospatial indexing — grid vs quadtree

**The problem:** given a pickup point and thousands of drivers, find the nearby ones *fast*. A linear scan is O(n) per request; with high request volume that's the bottleneck.

**Uniform grid.** Divide the map into fixed-size cells (e.g., ~1 km²). Each driver hashes to a cell by `(floor(lat/size), floor(lng/size))`. To find nearby drivers, look at the pickup's cell and its 8 neighbors (a 3×3 block), expanding rings if needed.

- **Pros:** O(1) insert/update/remove (just a dict of sets keyed by cell); trivial to implement; updates are cheap — critical because drivers ping constantly.
- **Cons:** fixed resolution. Dense downtown cells hold thousands (still scan many); sparse rural cells are mostly empty. No adaptivity.

**Quadtree.** Recursively subdivide space; a node splits into 4 children when it exceeds a capacity. Dense areas subdivide deeply; sparse areas stay coarse.

- **Pros:** adapts to density; query touches fewer points in dense regions.
- **Cons:** updates are costly — a moving driver may cross node boundaries, forcing re-insertion and possible tree rebalancing. With a high-frequency location stream this update cost dominates.

**Senior verdict:** For an *update-heavy* driver stream, a **grid (often via geohash)** usually wins in practice; the O(1) update beats the query savings of a quadtree. We implement the grid and hide it behind `DriverLocationIndex` so the choice is swappable.

### 2. Trip State machine

Transitions we allow:

```
REQUESTED --match--> MATCHED --start--> STARTED --complete--> COMPLETED
     |                   |
     +----cancel----> CANCELLED <----cancel----+
```

- `cancel` legal from REQUESTED and MATCHED (and typically not after STARTED without special handling — we bound it out).
- Every other transition raises `IllegalTransition`.
- On leaving MATCHED via cancel, the **driver is released** back to AVAILABLE. This side effect belongs to the state transition, not scattered around.

### 3. The concurrency hazard

Naive (buggy) reservation:

```python
if driver.status == AVAILABLE:   # thread A and B both read AVAILABLE
    driver.status = OFFERED      # both set it — double-booked
```

Two threads interleave between the check and the set. Fix: guard the **check-and-set** with the driver's own lock so it's atomic. A per-driver lock (not one global lock) preserves concurrency — different drivers can be reserved in parallel.

---

## Guided Reasoning (answer before opening the solution)

1. Why is `if driver.available: driver.available = False` not thread-safe even though each line looks atomic? Name the interleaving.
2. Should the lock be **one global lock**, **one lock per driver**, or **one lock per cell**? What does each choice cost in throughput and correctness?
3. In the grid, why do we scan the 3×3 block of cells around the pickup rather than just the pickup's own cell? When must we expand further?
4. When a driver's location updates, what must the index do besides record the new position? (Hint: the driver may have changed cells.)
5. Why put the "release the driver" side effect inside the `cancel` transition of `MatchedState` instead of in `DispatchService`?
6. Write the test that would *fail* on the naive reservation and *pass* on the locked one. What does it spawn, and what does it assert?
7. If `reserve()` returns `False`, whose job is it to try the next candidate — the `Trip`, the `Driver`, or the `DispatchService`? Why?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class DriverLocationIndex {
        <<interface>>
        +update(driver)
        +remove(driver)
        +nearby(location, radius_km) List~Driver~
    }
    class GridIndex {
        -float cell_size_deg
        -dict cells
        -Lock lock
        +update(driver)
        +remove(driver)
        +nearby(location, radius_km) List~Driver~
        -_cell_of(location) tuple
    }
    class TripState {
        <<abstract>>
        +name() str
        +match(trip, driver)
        +start(trip)
        +complete(trip)
        +cancel(trip)
    }
    class RequestedState
    class MatchedState
    class StartedState
    class CompletedState
    class CancelledState
    class Trip {
        -TripState state
        +match(driver)
        +start()
        +complete()
        +cancel()
    }
    class DispatchService {
        -DriverLocationIndex index
        -MatchingStrategy matcher
        +request_ride(request) Trip
        -_try_offer(trip, candidates) bool
    }
    class Driver {
        -Lock _lock
        +reserve() bool
        +release()
        +confirm_on_trip()
    }
    DriverLocationIndex <|.. GridIndex
    TripState <|-- RequestedState
    TripState <|-- MatchedState
    TripState <|-- StartedState
    TripState <|-- CompletedState
    TripState <|-- CancelledState
    Trip --> TripState
    DispatchService --> DriverLocationIndex
    DispatchService --> Driver
    Trip --> Driver
```

### Interaction Modeling (Mermaid sequence) — contended reservation

```mermaid
sequenceDiagram
    participant RA as Rider A thread
    participant RB as Rider B thread
    participant D as Driver D (lock)

    RA->>D: reserve()  (acquire lock)
    RB->>D: reserve()  (blocks on lock)
    Note over D: status AVAILABLE -> OFFERED\nreturn True to A
    D-->>RA: True (release lock)
    D-->>RB: (acquires lock) status != AVAILABLE\nreturn False
    Note over RB: A got D; B moves to next candidate
```

### Design Decisions

1. **Per-driver lock.** Each `Driver` owns a `threading.Lock`. `reserve()` does check-and-set inside it. Different drivers reserve concurrently; only contention on the *same* driver serializes. This is the finest lock granularity that's still correct.
2. **Grid guarded by its own lock.** `GridIndex` mutations (`update`/`remove`) and reads (`nearby`) are guarded so the driver-ping stream doesn't corrupt the cell dict. Reads copy out a snapshot list to avoid holding the lock during ranking.
3. **State owns side effects.** `MatchedState.cancel` releases the driver; `MatchedState.match` is illegal; `StartedState.complete` finalizes. `Trip` is a thin delegator.
4. **Dispatch drives fallback.** If `reserve()` fails (someone else won), `DispatchService` tries the next ranked candidate. The `Driver` doesn't know about `Trip`; the `Trip` doesn't know about the candidate list. The coordinator owns the loop — SRP.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
import threading
import math
import datetime as dt
import itertools


# ---------- value objects & enums ----------

@dataclass(frozen=True)
class Location:
    lat: float
    lng: float

    def distance_to(self, other: "Location") -> float:
        r = 6371.0
        dlat = math.radians(other.lat - self.lat)
        dlng = math.radians(other.lng - self.lng)
        a = (math.sin(dlat / 2) ** 2
             + math.cos(math.radians(self.lat)) * math.cos(math.radians(other.lat))
             * math.sin(dlng / 2) ** 2)
        return r * 2 * math.asin(math.sqrt(a))


class VehicleClass(Enum):
    ECONOMY = "economy"
    PREMIUM = "premium"
    XL = "xl"


class DriverStatus(Enum):
    OFFLINE = "offline"
    AVAILABLE = "available"
    OFFERED = "offered"
    ON_TRIP = "on_trip"


# ---------- Driver with atomic reservation ----------

class Driver:
    def __init__(self, id: str, name: str, vehicle_class: VehicleClass,
                 location: Location):
        self.id = id
        self.name = name
        self.vehicle_class = vehicle_class
        self.location = location
        self.rating = 5.0
        self.status = DriverStatus.AVAILABLE
        self._lock = threading.Lock()

    def reserve(self) -> bool:
        """Atomic check-and-set: at most one caller wins."""
        with self._lock:
            if self.status != DriverStatus.AVAILABLE:
                return False
            self.status = DriverStatus.OFFERED
            return True

    def release(self) -> None:
        with self._lock:
            self.status = DriverStatus.AVAILABLE

    def confirm_on_trip(self) -> None:
        with self._lock:
            self.status = DriverStatus.ON_TRIP

    def __repr__(self) -> str:
        return f"Driver({self.id}, {self.status.value})"


# ---------- Geospatial index (grid) behind an interface ----------

class DriverLocationIndex(ABC):
    @abstractmethod
    def update(self, driver: Driver) -> None: ...
    @abstractmethod
    def remove(self, driver: Driver) -> None: ...
    @abstractmethod
    def nearby(self, location: Location, radius_km: float) -> list[Driver]: ...


class GridIndex(DriverLocationIndex):
    """Uniform grid. Cell keyed by (lat_bucket, lng_bucket).

    ~0.01 deg latitude ~= 1.1 km, a reasonable city cell.
    """
    def __init__(self, cell_size_deg: float = 0.01):
        self.cell_size = cell_size_deg
        self._cells: dict[tuple[int, int], set[Driver]] = {}
        self._driver_cell: dict[str, tuple[int, int]] = {}
        self._lock = threading.Lock()

    def _cell_of(self, loc: Location) -> tuple[int, int]:
        return (math.floor(loc.lat / self.cell_size),
                math.floor(loc.lng / self.cell_size))

    def update(self, driver: Driver) -> None:
        new_cell = self._cell_of(driver.location)
        with self._lock:
            old_cell = self._driver_cell.get(driver.id)
            if old_cell == new_cell:
                self._cells.setdefault(new_cell, set()).add(driver)
                return
            if old_cell is not None:
                bucket = self._cells.get(old_cell)
                if bucket:
                    bucket.discard(driver)
                    if not bucket:
                        del self._cells[old_cell]
            self._cells.setdefault(new_cell, set()).add(driver)
            self._driver_cell[driver.id] = new_cell

    def remove(self, driver: Driver) -> None:
        with self._lock:
            cell = self._driver_cell.pop(driver.id, None)
            if cell is not None:
                bucket = self._cells.get(cell)
                if bucket:
                    bucket.discard(driver)
                    if not bucket:
                        del self._cells[cell]

    def nearby(self, location: Location, radius_km: float) -> list[Driver]:
        # ring radius in cells; expand until we cover the km radius.
        cells_radius = max(1, math.ceil((radius_km / 111.0) / self.cell_size))
        cx, cy = self._cell_of(location)
        found: list[Driver] = []
        with self._lock:
            for dx, dy in itertools.product(
                    range(-cells_radius, cells_radius + 1),
                    range(-cells_radius, cells_radius + 1)):
                bucket = self._cells.get((cx + dx, cy + dy))
                if bucket:
                    found.extend(bucket)  # snapshot copy
        # filter by real distance & availability outside the lock
        return [d for d in found
                if d.status == DriverStatus.AVAILABLE
                and location.distance_to(d.location) <= radius_km]


# ---------- Matching strategy ----------

class MatchingStrategy(ABC):
    @abstractmethod
    def rank(self, pickup: Location, candidates: list[Driver]) -> list[Driver]: ...


class NearestDistanceMatching(MatchingStrategy):
    def rank(self, pickup: Location, candidates: list[Driver]) -> list[Driver]:
        return sorted(candidates, key=lambda d: pickup.distance_to(d.location))


class HighestRatedMatching(MatchingStrategy):
    def rank(self, pickup: Location, candidates: list[Driver]) -> list[Driver]:
        return sorted(candidates,
                      key=lambda d: (-d.rating, pickup.distance_to(d.location)))


# ---------- Trip State machine ----------

class IllegalTransition(Exception):
    pass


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


class RequestedState(TripState):
    def name(self) -> str: return "REQUESTED"
    def match(self, trip: "Trip", driver: Driver) -> None:
        trip.driver = driver
        driver.confirm_on_trip()
        trip._transition(MatchedState(), "MATCHED")
    def cancel(self, trip: "Trip") -> None:
        trip._transition(CancelledState(), "CANCELLED")


class MatchedState(TripState):
    def name(self) -> str: return "MATCHED"
    def start(self, trip: "Trip") -> None:
        trip._transition(StartedState(), "STARTED")
    def cancel(self, trip: "Trip") -> None:
        if trip.driver:
            trip.driver.release()  # side effect owned by the state
        trip._transition(CancelledState(), "CANCELLED")


class StartedState(TripState):
    def name(self) -> str: return "STARTED"
    def complete(self, trip: "Trip") -> None:
        if trip.driver:
            trip.driver.release()
        trip._transition(CompletedState(), "COMPLETED")


class CompletedState(TripState):
    def name(self) -> str: return "COMPLETED"


class CancelledState(TripState):
    def name(self) -> str: return "CANCELLED"


class Trip:
    _ids = itertools.count(1)

    def __init__(self, rider_id: str, pickup: Location, dropoff: Location):
        self.id = f"trip-{next(self._ids)}"
        self.rider_id = rider_id
        self.pickup = pickup
        self.dropoff = dropoff
        self.driver: Driver | None = None
        self._state: TripState = RequestedState()
        self._observers: list = []
        self.created_at = dt.datetime.utcnow()

    @property
    def state_name(self) -> str:
        return self._state.name()

    def add_observer(self, obs) -> None:
        self._observers.append(obs)

    def _transition(self, new_state: TripState, event: str) -> None:
        self._state = new_state
        for obs in self._observers:
            obs.on_trip_event(self, event)

    def match(self, driver: Driver) -> None: self._state.match(self, driver)
    def start(self) -> None: self._state.start(self)
    def complete(self) -> None: self._state.complete(self)
    def cancel(self) -> None: self._state.cancel(self)


# ---------- Dispatch service (owns the offer/fallback loop) ----------

class NoDriverAvailable(Exception):
    pass


class DispatchService:
    def __init__(self, index: DriverLocationIndex, matcher: MatchingStrategy):
        self.index = index
        self.matcher = matcher

    def request_ride(self, rider_id: str, pickup: Location, dropoff: Location,
                     radius_km: float = 3.0) -> Trip:
        trip = Trip(rider_id, pickup, dropoff)
        candidates = self.index.nearby(pickup, radius_km)
        ranked = self.matcher.rank(pickup, candidates)
        for driver in ranked:
            if driver.reserve():                 # atomic claim
                trip.match(driver)               # REQUESTED -> MATCHED
                self.index.remove(driver)         # no longer matchable
                return trip
            # else: lost the race, try next candidate
        raise NoDriverAvailable(f"no driver within {radius_km}km for {rider_id}")
```

### Code Walkthrough

- **`Driver.reserve()`** is the crux: the `if status != AVAILABLE: return False` and the assignment happen inside one `with self._lock`. No two threads can both observe AVAILABLE and both set OFFERED.
- **`GridIndex`** keeps a `cells` dict (cell → set of drivers) and a reverse `driver_cell` map so `update` can move a driver out of its old cell when it changes cells. All mutations are under `self._lock`; `nearby` copies matches out and does distance filtering *outside* the lock to keep the critical section short.
- **`nearby`** computes a ring radius in cells from the km radius and scans a square block. It filters by real Haversine distance and availability at the end so cell coarseness never returns a driver that's actually too far.
- **State classes** encapsulate legality. `MatchedState.cancel` releases the driver — the side effect lives with the transition that causes it. `Trip._transition` swaps state and notifies observers in one place.
- **`DispatchService.request_ride`** is the fallback loop: rank candidates, try to `reserve()` each in order, take the first winner, remove them from the index. Losing a race just advances to the next candidate — no exception, no retry storm.

### Tests

```python
import threading
import pytest


def _driver(id, lat, lng):
    return Driver(id, id, VehicleClass.ECONOMY, Location(lat, lng))


def test_grid_nearby_finds_close_and_filters_far():
    idx = GridIndex(cell_size_deg=0.01)
    near = _driver("near", 0.001, 0.001)
    far = _driver("far", 5.0, 5.0)
    idx.update(near)
    idx.update(far)
    result = idx.nearby(Location(0.0, 0.0), radius_km=2.0)
    assert near in result and far not in result


def test_grid_update_moves_driver_between_cells():
    idx = GridIndex(cell_size_deg=0.01)
    d = _driver("d", 0.0, 0.0)
    idx.update(d)
    d.location = Location(1.0, 1.0)   # moved far
    idx.update(d)
    assert d not in idx.nearby(Location(0.0, 0.0), radius_km=2.0)
    assert d in idx.nearby(Location(1.0, 1.0), radius_km=2.0)


def test_state_machine_happy_path():
    t = Trip("rider1", Location(0, 0), Location(1, 1))
    d = _driver("d", 0.0, 0.0)
    assert t.state_name == "REQUESTED"
    t.match(d); assert t.state_name == "MATCHED"
    t.start(); assert t.state_name == "STARTED"
    t.complete(); assert t.state_name == "COMPLETED"
    assert d.status == DriverStatus.AVAILABLE  # released on complete


def test_illegal_transition_raises():
    t = Trip("rider1", Location(0, 0), Location(1, 1))
    with pytest.raises(IllegalTransition):
        t.start()          # cannot start from REQUESTED
    t.cancel()
    with pytest.raises(IllegalTransition):
        t.match(_driver("d", 0, 0))  # cannot match from CANCELLED


def test_cancel_from_matched_releases_driver():
    t = Trip("rider1", Location(0, 0), Location(1, 1))
    d = _driver("d", 0.0, 0.0)
    t.match(d)
    assert d.status == DriverStatus.ON_TRIP
    t.cancel()
    assert d.status == DriverStatus.AVAILABLE


def test_reserve_is_atomic_under_contention():
    """The core race: 50 threads, 1 driver, exactly 1 winner."""
    d = _driver("d", 0.0, 0.0)
    winners = []
    barrier = threading.Barrier(50)

    def attempt():
        barrier.wait()             # maximize simultaneity
        if d.reserve():
            winners.append(threading.get_ident())

    threads = [threading.Thread(target=attempt) for _ in range(50)]
    for th in threads: th.start()
    for th in threads: th.join()
    assert len(winners) == 1
    assert d.status == DriverStatus.OFFERED


def test_dispatch_two_riders_one_driver():
    """Only one rider matches the sole driver; the other gets NoDriverAvailable."""
    idx = GridIndex()
    d = _driver("d", 0.0, 0.0)
    idx.update(d)
    dispatch = DispatchService(idx, NearestDistanceMatching())

    results = {}
    barrier = threading.Barrier(2)

    def request(name):
        barrier.wait()
        try:
            trip = dispatch.request_ride(name, Location(0, 0), Location(1, 1))
            results[name] = trip.state_name
        except NoDriverAvailable:
            results[name] = "REJECTED"

    a = threading.Thread(target=request, args=("A",))
    b = threading.Thread(target=request, args=("B",))
    a.start(); b.start(); a.join(); b.join()

    matched = [k for k, v in results.items() if v == "MATCHED"]
    rejected = [k for k, v in results.items() if v == "REJECTED"]
    assert len(matched) == 1 and len(rejected) == 1
```

Run: `pytest -q day44_tests.py`. The `test_reserve_is_atomic_under_contention` test **fails** if you replace `reserve()` with the naive two-line check-then-set; that's the whole point.

### Senior Discussion

- **Why per-driver locks beat one global lock.** A global lock serializes *all* reservations city-wide — throughput collapses under load. Per-driver locks only serialize contention on the *same* driver, which is rare. Correctness is identical; concurrency is far better.
- **GIL caveat (Python-specific).** CPython's GIL means these threads don't run Python bytecode truly in parallel, but the GIL can release between the check and the set (bytecode boundaries), so the race is still real and the lock is still required. The lesson transfers directly to a language with real parallelism.
- **Snapshot reads.** `nearby` copies drivers out under the lock, then filters outside. Holding the lock through distance math and ranking would create a long critical section that stalls the location-update stream.
- **Removing vs marking.** We `index.remove(driver)` on match. Alternative: leave them and filter by status in `nearby`. Removal keeps the index smaller and queries faster; re-add on trip completion.
- **Offer timeouts.** Real dispatch offers with a TTL; if the driver doesn't accept in N seconds, `release()` and offer the next. Add a timer/expiry; the fallback loop already handles "next candidate."
- **Quadtree revisited.** If you truly needed adaptive density (e.g., a stadium letting out), a hybrid — coarse grid whose hot cells contain a local k-d tree or geohash refinement — beats a full quadtree under a heavy update stream.

### Refactoring Exercise

Given this buggy dispatcher, fix it and add a test that proves the fix:

```python
def assign(self, pickup):
    drivers = self.index.nearby(pickup, 3.0)
    best = self.matcher.rank(pickup, drivers)[0]   # IndexError if empty
    best.status = "on_trip"                          # not atomic; string status
    return Trip(...)  # no state machine
```

Tasks:
1. Handle the empty-candidate case (`NoDriverAvailable`).
2. Replace the non-atomic status set with `reserve()` and a fallback loop.
3. Use the enum, not strings.
4. Wire the trip through the State machine.
5. Add a contended test with a `Barrier` proving exactly one winner.

### Interview Questions

1. Show me the exact interleaving that double-books a driver with check-then-set. Now show me the fix.
2. Global lock vs per-driver lock vs per-cell lock — pick one and defend it under 10k requests/sec.
3. Why filter by real distance *after* pulling from the grid cells?
4. A driver's app pings a new location every 4 seconds. Walk through what `update()` does when the driver crosses a cell boundary.
5. Where does the "release the driver" side effect live and why there?
6. How do you add offer timeouts without changing `Driver` or `Trip`?
7. Your `nearby` returns nothing because everyone's just outside 3 km. How should the system expand the search, and where does that logic belong?
8. How would you test that a cancelled trip never leaves a driver stuck in ON_TRIP?

</details>

---

## Definition of Done (Day 44)

- [ ] `GridIndex` implemented behind `DriverLocationIndex`; you can state the grid-vs-quadtree trade-off.
- [ ] Trip State machine implemented; illegal transitions raise; cancel releases the driver.
- [ ] `Driver.reserve()` is an atomic check-and-set under a per-driver lock.
- [ ] `DispatchService` offers to ranked candidates with fallback on lost races.
- [ ] The contended test (`test_reserve_is_atomic_under_contention`) passes and would fail on the naive version.
- [ ] Weak area logged in `DESIGN_JOURNAL.md`.

Next: **Day 45 — Food Delivery (DoorDash)**, a full pipeline with order lifecycle, agent assignment, and Observer-based tracking.
