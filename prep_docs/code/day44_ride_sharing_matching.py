"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day44_ride_sharing_matching.py   (executes embedded tests via a no-dep shim)
"""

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
