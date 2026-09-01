"""Auto-extracted runnable code from day42_week6_review_mock3.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from threading import Lock
from typing import Optional
import uuid


@dataclass(frozen=True)
class TimeSlot:
    start: datetime
    end: datetime
    def overlaps(self, o: "TimeSlot") -> bool:
        return self.start < o.end and o.start < self.end


@dataclass(frozen=True)
class Table:
    id: str
    seats: int
    location: str = "main"


class ReservationStatus(Enum):
    CONFIRMED = "confirmed"; SEATED = "seated"; COMPLETED = "completed"
    CANCELLED = "cancelled"; NO_SHOW = "no_show"


@dataclass
class Reservation:
    id: str
    guest_id: str
    tables: list[Table]
    slot: TimeSlot
    party_size: int
    status: ReservationStatus = ReservationStatus.CONFIRMED


class Restaurant:
    def __init__(self, tables: list[Table], turn_time=timedelta(minutes=90)):
        self.tables = tables
        self.turn_time = turn_time
        self.reservations: list[Reservation] = []
        self._lock = Lock()

    def _free_at(self, table: Table, slot: TimeSlot) -> bool:
        return not any(
            table in r.tables and r.slot.overlaps(slot)
            for r in self.reservations
            if r.status in (ReservationStatus.CONFIRMED, ReservationStatus.SEATED)
        )

    def _allocate(self, party: int, slot: TimeSlot) -> list[Table]:
        # best-fit single table first
        singles = sorted((t for t in self.tables
                          if t.seats >= party and self._free_at(t, slot)),
                         key=lambda t: t.seats)
        if singles:
            return [singles[0]]
        # else combine smallest free tables until capacity met
        free = sorted((t for t in self.tables if self._free_at(t, slot)),
                      key=lambda t: -t.seats)
        combo, total = [], 0
        for t in free:
            combo.append(t); total += t.seats
            if total >= party:
                return combo
        return []  # cannot seat this party at this time

    def reserve(self, guest_id: str, start: datetime, party: int) -> Optional[Reservation]:
        slot = TimeSlot(start, start + self.turn_time)
        with self._lock:                        # check-then-act atomic
            tables = self._allocate(party, slot)
            if not tables:
                return None                     # offer waitlist upstream
            res = Reservation(str(uuid.uuid4()), guest_id, tables, slot, party)
            self.reservations.append(res)
            return res

def test_last_table_race():
    import threading
    r = Restaurant([Table("T1", 4)], turn_time=timedelta(minutes=90))
    start = datetime(2026, 8, 31, 19, 0)
    results, gate = [], threading.Barrier(10)
    def worker(i):
        gate.wait()
        results.append(r.reserve(f"g{i}", start, 4) is not None)
    ts = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert results.count(True) == 1
    print("PASS: exactly one party gets the last table")
