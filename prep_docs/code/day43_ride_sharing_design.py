"""Auto-extracted runnable code from day43_ride_sharing_design.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
