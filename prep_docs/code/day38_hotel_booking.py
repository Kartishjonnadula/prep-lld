"""Auto-extracted runnable code from day38_hotel_booking.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
