"""Auto-extracted runnable code from day37_bookmyshow_concurrency.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from threading import Lock
from typing import Optional
import uuid


class SeatState(Enum):
    AVAILABLE = "available"
    LOCKED = "locked"
    BOOKED = "booked"


class IllegalTransition(Exception):
    pass


@dataclass(frozen=True)
class Seat:
    seat_id: str
    row: str
    category: str


@dataclass
class ShowSeat:
    seat: Seat
    state: SeatState = SeatState.AVAILABLE
    locked_by_user_id: Optional[str] = None
    lock_expiry: Optional[datetime] = None

    def is_available(self, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        if self.state == SeatState.AVAILABLE:
            return True
        return (
            self.state == SeatState.LOCKED
            and self.lock_expiry is not None
            and now > self.lock_expiry
        )

    def is_held_by(self, user_id: str, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        return (
            self.state == SeatState.LOCKED
            and self.locked_by_user_id == user_id
            and self.lock_expiry is not None
            and now <= self.lock_expiry
        )


class SeatStateMachine:
    """Single source of truth for legal ShowSeat transitions."""
    _LEGAL = {
        SeatState.AVAILABLE: {SeatState.LOCKED},
        SeatState.LOCKED: {SeatState.BOOKED, SeatState.AVAILABLE},
        SeatState.BOOKED: set(),  # terminal until cancellation reopens the show seat
    }

    @classmethod
    def to_locked(cls, seat: ShowSeat, user_id: str, ttl: timedelta) -> None:
        cls._assert(seat.state, SeatState.LOCKED)
        seat.state = SeatState.LOCKED
        seat.locked_by_user_id = user_id
        seat.lock_expiry = datetime.now() + ttl

    @classmethod
    def to_booked(cls, seat: ShowSeat) -> None:
        cls._assert(seat.state, SeatState.BOOKED)
        seat.state = SeatState.BOOKED
        seat.locked_by_user_id = None
        seat.lock_expiry = None

    @classmethod
    def to_available(cls, seat: ShowSeat) -> None:
        # release / expiry / cancellation
        if seat.state == SeatState.AVAILABLE:
            return
        cls._assert(seat.state, SeatState.AVAILABLE, allow_from={SeatState.LOCKED, SeatState.BOOKED})
        seat.state = SeatState.AVAILABLE
        seat.locked_by_user_id = None
        seat.lock_expiry = None

    @classmethod
    def _assert(cls, frm: SeatState, to: SeatState, allow_from=None) -> None:
        legal = cls._LEGAL[frm]
        ok = (to in legal) or (allow_from is not None and frm in allow_from)
        if not ok:
            raise IllegalTransition(f"{frm.value} -> {to.value} is not allowed")


class Show:
    def __init__(self, show_id: str, screen_seats: list[Seat],
                 hold_ttl: timedelta = timedelta(minutes=5)):
        self.show_id = show_id
        self._hold_ttl = hold_ttl
        self._lock = Lock()
        self.show_seats: dict[str, ShowSeat] = {
            s.seat_id: ShowSeat(s) for s in screen_seats
        }

    def lock_seats(self, user_id: str, seat_ids: list[str]) -> bool:
        """Atomic, all-or-nothing hold of the requested seats."""
        with self._lock:
            seats = [self.show_seats[sid] for sid in seat_ids]
            # CHECK — every seat must be available (fresh or expired lock)
            if not all(s.is_available() for s in seats):
                return False
            # ACT — mark all LOCKED (atomic within the mutex)
            for s in seats:
                # normalize an expired lock back to AVAILABLE first
                if s.state == SeatState.LOCKED:
                    SeatStateMachine.to_available(s)
                SeatStateMachine.to_locked(s, user_id, self._hold_ttl)
            return True

    def confirm(self, user_id: str, seat_ids: list[str]) -> bool:
        """Called after successful payment. Re-verifies ownership."""
        with self._lock:
            seats = [self.show_seats[sid] for sid in seat_ids]
            if not all(s.is_held_by(user_id) for s in seats):
                return False  # hold expired / stolen — do NOT double book
            for s in seats:
                SeatStateMachine.to_booked(s)
            return True

    def release(self, seat_ids: list[str]) -> None:
        with self._lock:
            for sid in seat_ids:
                SeatStateMachine.to_available(self.show_seats[sid])

    def reap_expired(self) -> int:
        """Active reclamation of expired holds. Returns count reaped."""
        reaped = 0
        now = datetime.now()
        with self._lock:
            for s in self.show_seats.values():
                if (s.state == SeatState.LOCKED and s.lock_expiry
                        and now > s.lock_expiry):
                    SeatStateMachine.to_available(s)
                    reaped += 1
        return reaped


class FakePaymentService:
    def __init__(self, succeed: bool = True):
        self.succeed = succeed

    def process(self, booking_id: str, amount: float) -> bool:
        return self.succeed


class BookingService:
    def __init__(self, payment_service):
        self.payment_service = payment_service

    def create_booking(self, user_id: str, show: Show, seat_ids: list[str]):
        if not show.lock_seats(user_id, seat_ids):
            raise RuntimeError("Requested seats are unavailable")
        booking_id = str(uuid.uuid4())
        try:
            amount = 100.0 * len(seat_ids)  # placeholder pricing
            ok = self.payment_service.process(booking_id, amount)
            if ok and show.confirm(user_id, seat_ids):
                return {"booking_id": booking_id, "status": "CONFIRMED",
                        "seats": seat_ids}
            show.release(seat_ids)
            return {"booking_id": booking_id, "status": "FAILED", "seats": []}
        except Exception:
            show.release(seat_ids)
            raise

import threading
from datetime import timedelta


def test_no_double_booking_under_race():
    seats = [Seat(f"A{i}", "A", "GOLD") for i in range(1, 4)]
    show = Show("S1", seats)
    svc = BookingService(FakePaymentService(succeed=True))

    results = []
    start = threading.Barrier(20)  # line everyone up at the gate

    def worker(uid):
        start.wait()  # all threads fire on the same instant -> maximize race
        try:
            r = svc.create_booking(f"U{uid}", show, ["A1"])
            results.append(r["status"])
        except RuntimeError:
            results.append("REJECTED")

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    for t in threads: t.start()
    for t in threads: t.join()

    confirmed = results.count("CONFIRMED")
    assert confirmed == 1, f"expected exactly 1 winner, got {confirmed}"
    assert show.show_seats["A1"].state == SeatState.BOOKED
    print("PASS: exactly one winner among 20 racers")


def test_all_or_nothing():
    seats = [Seat("A1", "A", "GOLD"), Seat("A2", "A", "GOLD")]
    show = Show("S1", seats)
    # Pre-lock A2 by someone else
    assert show.lock_seats("other", ["A2"]) is True
    # A tries to grab A1+A2 -> must get NEITHER
    assert show.lock_seats("me", ["A1", "A2"]) is False
    assert show.show_seats["A1"].state == SeatState.AVAILABLE  # untouched
    print("PASS: all-or-nothing hold")


def test_expired_hold_reclaimable():
    seats = [Seat("A1", "A", "GOLD")]
    show = Show("S1", seats, hold_ttl=timedelta(seconds=-1))  # already expired
    assert show.lock_seats("slow_user", ["A1"]) is True
    # expiry is in the past -> another user can re-acquire
    assert show.lock_seats("fast_user", ["A1"]) is True
    assert show.show_seats["A1"].locked_by_user_id == "fast_user"
    print("PASS: expired hold reclaimed")


def test_confirm_rejects_stolen_hold():
    seats = [Seat("A1", "A", "GOLD")]
    show = Show("S1", seats, hold_ttl=timedelta(seconds=-1))
    show.lock_seats("slow", ["A1"])          # expires immediately
    show.lock_seats("fast", ["A1"])          # fast steals it
    # slow's confirm must fail (not held by slow anymore)
    assert show.confirm("slow", ["A1"]) is False
    assert show.show_seats["A1"].locked_by_user_id == "fast"
    print("PASS: confirm rejects stolen/expired hold")


if __name__ == "__main__":
    test_no_double_booking_under_race()
    test_all_or_nothing()
    test_expired_hold_reclaimable()
    test_confirm_rejects_stolen_hold()
