"""Auto-extracted runnable code from day56_final_mock6_readiness.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
