"""Auto-extracted runnable code from day39_meeting_scheduler.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta, date
from enum import Enum
from threading import Lock
from typing import Optional
import uuid


@dataclass(frozen=True)
class TimeSlot:
    start: datetime
    end: datetime

    def __post_init__(self):
        if self.end <= self.start:
            raise ValueError("end must be after start")

    def overlaps(self, other: "TimeSlot") -> bool:
        return self.start < other.end and other.start < self.end

    def duration_minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)


class Calendar:
    def __init__(self):
        self._busy: list[TimeSlot] = []
        self._lock = Lock()

    def is_free(self, slot: TimeSlot) -> bool:
        return not any(b.overlaps(slot) for b in self._busy)

    def add_busy(self, slot: TimeSlot) -> None:
        self._busy.append(slot)

    def remove_busy(self, slot: TimeSlot) -> None:
        self._busy = [b for b in self._busy if b != slot]

    def busy_within(self, window: TimeSlot) -> list[TimeSlot]:
        return [b for b in self._busy if b.overlaps(window)]

    # --- concurrency-safe room booking ---
    def try_book(self, slot: TimeSlot) -> bool:
        with self._lock:                 # check-then-act atomic
            if not self.is_free(slot):
                return False
            self.add_busy(slot)
            return True


@dataclass
class User:
    user_id: str
    name: str
    calendar: Calendar = field(default_factory=Calendar)


@dataclass
class Room:
    room_id: str
    capacity: int
    calendar: Calendar = field(default_factory=Calendar)


class RSVP(Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    TENTATIVE = "tentative"


@dataclass
class Invitation:
    attendee: User
    response: RSVP = RSVP.PENDING


class Frequency(Enum):
    DAILY = "daily"
    WEEKLY = "weekly"


@dataclass
class RecurrenceRule:
    freq: Frequency
    interval: int = 1
    count: int = 1
    exceptions: set = field(default_factory=set)  # dates to skip

    def occurrences(self, base: TimeSlot, window: TimeSlot) -> list[TimeSlot]:
        step = timedelta(days=1 if self.freq == Frequency.DAILY else 7) * self.interval
        out, s, e = [], base.start, base.end
        for _ in range(self.count):
            occ = TimeSlot(s, e)
            if s.date() not in self.exceptions and occ.overlaps(window):
                out.append(occ)
            s, e = s + step, e + step
        return out


# ---------- Interval algorithms ----------
def merge_intervals(slots: list[TimeSlot]) -> list[TimeSlot]:
    if not slots:
        return []
    ordered = sorted(slots, key=lambda s: s.start)
    merged = [ordered[0]]
    for s in ordered[1:]:
        last = merged[-1]
        if s.start <= last.end:                 # overlap or touch -> coalesce
            merged[-1] = TimeSlot(last.start, max(last.end, s.end))
        else:
            merged.append(s)
    return merged


def complement(busy: list[TimeSlot], window: TimeSlot) -> list[TimeSlot]:
    """Free gaps inside `window` given merged busy intervals."""
    free, cursor = [], window.start
    for b in busy:
        if b.start > cursor:
            free.append(TimeSlot(cursor, min(b.start, window.end)))
        cursor = max(cursor, b.end)
        if cursor >= window.end:
            break
    if cursor < window.end:
        free.append(TimeSlot(cursor, window.end))
    return free


class SlotFinder:
    def common_free(self, attendees: list[User], room: Optional[Room],
                    window: TimeSlot, minutes: int) -> list[TimeSlot]:
        busy: list[TimeSlot] = []
        for u in attendees:
            busy += u.calendar.busy_within(window)
        if room is not None:
            busy += room.calendar.busy_within(window)
        merged = merge_intervals(busy)
        gaps = complement(merged, window)
        return [g for g in gaps if g.duration_minutes() >= minutes]


class ConflictDetector:
    def conflicts(self, attendees: list[User], slot: TimeSlot) -> list[User]:
        return [u for u in attendees if not u.calendar.is_free(slot)]


class MeetingStatus(Enum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


@dataclass
class Meeting:
    meeting_id: str
    organizer: User
    invitations: list[Invitation]
    slot: TimeSlot
    room: Optional[Room] = None
    recurrence: Optional[RecurrenceRule] = None
    status: MeetingStatus = MeetingStatus.CONFIRMED


class SchedulerService:
    def __init__(self):
        self.slot_finder = SlotFinder()
        self.conflict_detector = ConflictDetector()

    def suggest(self, attendees, room, window, minutes) -> list[TimeSlot]:
        return self.slot_finder.common_free(attendees, room, window, minutes)

    def book(self, organizer: User, attendees: list[User],
             slot: TimeSlot, room: Optional[Room]) -> Optional[Meeting]:
        # HARD constraint: the room must be exclusively bookable
        if room is not None and not room.calendar.try_book(slot):
            return None  # lost the race for the room
        # SOFT: warn about busy attendees but still create the meeting
        for u in attendees + [organizer]:
            u.calendar.add_busy(slot)
        return Meeting(
            meeting_id=str(uuid.uuid4()),
            organizer=organizer,
            invitations=[Invitation(u) for u in attendees],
            slot=slot, room=room,
        )

def _dt(h, m=0):
    return datetime(2026, 8, 31, h, m)


def test_common_free_slots():
    a = User("a", "A"); b = User("b", "B")
    a.calendar.add_busy(TimeSlot(_dt(9), _dt(10)))
    a.calendar.add_busy(TimeSlot(_dt(13), _dt(14)))
    b.calendar.add_busy(TimeSlot(_dt(9, 30), _dt(11)))
    window = TimeSlot(_dt(9), _dt(17))
    free = SlotFinder().common_free([a, b], None, window, 60)
    # busy union merged: 9-11, 13-14 -> free: 11-13, 14-17 (both >= 60)
    assert free[0].start == _dt(11) and free[0].end == _dt(13)
    assert free[1].start == _dt(14) and free[1].end == _dt(17)
    print("PASS: common free slots", [(f.start.hour, f.end.hour) for f in free])


def test_adjacent_no_conflict():
    a = User("a", "A")
    a.calendar.add_busy(TimeSlot(_dt(10), _dt(11)))
    assert a.calendar.is_free(TimeSlot(_dt(11), _dt(12))) is True
    print("PASS: back-to-back meetings do not conflict")


def test_room_double_booking():
    import threading
    room = Room("R1", capacity=8)
    slot = TimeSlot(_dt(14), _dt(15))
    results, gate = [], threading.Barrier(8)

    def worker():
        gate.wait()
        results.append(room.calendar.try_book(slot))

    ts = [threading.Thread(target=worker) for _ in range(8)]
    for t in ts: t.start()
    for t in ts: t.join()
    assert results.count(True) == 1, f"expected 1 winner, got {results.count(True)}"
    print("PASS: exactly one organizer books the room")


def test_recurrence_with_exception():
    base = TimeSlot(_dt(10), _dt(10, 30))
    rule = RecurrenceRule(Frequency.WEEKLY, interval=1, count=4,
                          exceptions={date(2026, 9, 7)})  # skip week 2
    window = TimeSlot(datetime(2026, 8, 1), datetime(2026, 10, 1))
    occs = rule.occurrences(base, window)
    assert len(occs) == 3  # 4 planned, 1 exception
    print("PASS: recurrence expanded with exception ->", len(occs), "occurrences")


if __name__ == "__main__":
    test_common_free_slots()
    test_adjacent_no_conflict()
    test_room_double_booking()
    test_recurrence_with_exception()
