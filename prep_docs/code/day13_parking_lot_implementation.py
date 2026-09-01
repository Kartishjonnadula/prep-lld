"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day13_parking_lot_implementation.py   (executes embedded tests via a no-dep shim)
"""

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
