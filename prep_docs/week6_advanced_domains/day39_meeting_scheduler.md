# Day 39 — Meeting Scheduler: Full LLD

> Week 6 · Advanced Domains
> Full pipeline. The new algorithmic muscle: **interval merging** for conflict detection and finding **common free slots** across many calendars — plus recurring meetings and the "two people book the same room" race.

---

## Learning Objective

By the end you can:

- Run the full LLD pipeline on "design a meeting scheduler" (think Google/Outlook Calendar).
- Model `User`, `Calendar`, `TimeSlot`, `Meeting`, `Room`, `Invitation` with clean boundaries.
- Implement **conflict detection** (does a new meeting overlap existing busy intervals?).
- Implement **find common free slots** across N attendees' calendars via interval merge.
- Handle **recurring meetings** (expand a rule into occurrences; store the rule, not every instance).
- Prevent the **double-booking of a room** under concurrency.
- Discuss when an **interval tree** beats a sorted list.

---

## Mental Model

A scheduler is **set algebra over time intervals**.

- Each `Calendar` is a set of busy `TimeSlot`s. "Am I free?" = "does this interval intersect my busy set?"
- "When can everyone meet?" = **intersection of the free sets** of all attendees (plus a free room) = complement of the **union of all busy sets**. So the two core operations are **merge** (union busy intervals) and **complement** (busy → free).
- A `Room` is just another calendar with its own busy set — booking a room is the same overlap check, which is why the room race is the same shape as the seat race.
- A **recurring meeting** is a *rule* (RRULE: "every Mon 10am for 8 weeks"), not 8 stored meetings. You **expand** it to occurrences on demand for a query window, and store exceptions ("this Monday moved") separately.

**One line:** busy sets are interval sets; free = complement; common slot = complement of the union; recurrence is a rule you expand lazily.

---

## Why This Matters

- Meeting scheduler is a **classic LLD prompt** that fuses OOD with a real **algorithm** (interval merge / sweep) — interviewers love the two-in-one signal.
- The "free slots across N calendars" is a direct application of **merge intervals** (LeetCode 56/57/986) inside a design — showing you can wire DSA into a system, not just solve it in isolation.
- **Recurrence done right** (store the rule + exceptions, expand on read) vs wrong (materialize every instance forever) is a strong senior differentiator with real storage/scale consequences.
- Room double-booking ties back to Days 37–38: the same check-then-act race, reinforcing the pattern across domains.

---

## Concept

### Step 1 — Requirements clarification

Functional:
- Users have calendars; a **meeting** has organizer, attendees, a `TimeSlot`, optional room.
- **Conflict detection:** warn/block if an attendee (or the room) is busy.
- **Find free slots:** given attendees + duration + a search window, return times everyone (and a room) is free.
- **Invitations:** attendees accept/decline/tentative.
- **Recurring meetings** with exceptions (edit/delete one occurrence).
- **Rooms** as bookable resources with capacity.

Non-functional:
- **No double-booking a room.** Hard invariant under concurrency.
- **Fast** conflict + free-slot queries.
- **Timezones** correct (store UTC, present local) — mention, don't over-build.
- Extensible recurrence rules.

Scope we'll assume: multi-user, meetings with attendees + optional room, conflict detection, common-free-slot search, simple recurrence (daily/weekly with count + per-occurrence exceptions), single-process concurrency.

### Step 2 — Use cases

- Organizer picks 4 attendees + 30 min + "this week 9–5" → scheduler returns the free windows for all 4 + an available room → organizer books one → invitations sent.
- A booking conflicts with an attendee's existing meeting → flagged before commit.
- Two organizers race for the last conference room at 2pm → exactly one wins.
- Weekly standup created as a rule; one week's instance is moved (exception) without touching the rest.

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `TimeSlot` | Half-open `[start, end)` interval; `overlaps`, `duration`. Immutable. |
| `User` | Identity + owns a `Calendar`. |
| `Calendar` | A user's/room's busy `TimeSlot`s; `is_free`, `busy_intervals(window)`. |
| `Meeting` | Organizer, attendees, `TimeSlot`, optional `Room`, optional `RecurrenceRule`, status. |
| `Invitation` | Per-attendee response (ACCEPTED/DECLINED/TENTATIVE/PENDING). |
| `Room` | A bookable resource with capacity + its own `Calendar`. |
| `RecurrenceRule` | Frequency + interval + count/until + exceptions; `occurrences(window)`. |
| `ConflictDetector` | Given attendees + slot, list conflicts. |
| `SlotFinder` | Given attendees + duration + window, return common free slots (interval merge). |
| `SchedulerService` | Orchestrates: find slots → check conflicts → book room + create meeting + send invites. |

### Step 4 — Relationships

- `User` **1—1** `Calendar`; `Room` **1—1** `Calendar` (a room is a resource with a calendar).
- `Meeting` **\*—1** organizer `User`, **\*—\*** attendee `User`s (via `Invitation`), **0..1** `Room`.
- `Meeting` **0..1** `RecurrenceRule`.
- `SchedulerService` uses `SlotFinder` + `ConflictDetector`; books the room's `Calendar`.

### Step 5 — Conflict detection

A new `TimeSlot` conflicts for an attendee iff it overlaps any busy interval in that attendee's calendar for the window. Overlap (half-open): `a.start < b.end and b.start < a.end`. `ConflictDetector` returns the list of `(user, conflicting_meeting)` so the UI can show *who* is busy.

### Step 6 — Find common free slots (the algorithm)

1. Collect **all busy intervals** across every attendee (+ optional room) within the search window.
2. **Merge** them into a minimal disjoint set (sort by start, sweep, coalesce overlaps/adjacencies).
3. **Complement** within `[window.start, window.end)` → the free gaps common to everyone.
4. Filter gaps `>= requested duration`; optionally chunk into slot candidates.

This is merge-intervals + complement. Complexity `O(M log M)` where M = total busy intervals.

### Step 7 — Recurring meetings

- Store a `RecurrenceRule` (freq=WEEKLY, interval=1, count=8, byweekday=MON, plus a set of **exception dates** and **overrides**). Do **not** persist 8 rows.
- `occurrences(window)` expands the rule to concrete `TimeSlot`s intersecting the query window, skipping exceptions, applying overrides.
- Editing "this occurrence only" adds an override; "this and following" splits the rule. Mention the split; implement single-occurrence exceptions.

### Step 8 — Concurrency: the room race

Booking a room is check-then-act on the room's `Calendar.busy` set → identical to the seat race. Guard with a **per-room lock**: under the lock, verify the room is free for the slot, then append the busy interval. Two racers for one room serialize; the loser gets a conflict. (Attendee calendars can conflict too, but a person double-booked is a *soft* warning; a room double-booked is a *hard* physical impossibility — so the hard lock is on the room.)

---

## Guided Reasoning

Answer before opening the solution.

1. Give the half-open overlap predicate. Why do back-to-back meetings (10–11, 11–12) *not* conflict under it?
2. Reduce "find a time all N attendees are free" to a set operation over intervals. What are the two primitive operations?
3. Walk the merge-intervals algorithm on: A busy [9–10, 13–14]; B busy [9:30–11]; window [9–17]. What are the common free slots for a 60-min meeting?
4. Why store a recurrence *rule* instead of materializing every occurrence? Give a concrete failure of materialization (e.g., "meets weekly forever").
5. How do you represent "delete just next Tuesday's instance" of a weekly meeting without affecting other weeks?
6. Room double-booking vs attendee double-booking — which is a hard block and which is a soft warning? Where does the lock go?
7. When would you replace the sorted busy-list with an **interval tree**? What query cost changes?
8. Two organizers both find the same 2pm room free and both click book. Show the interleaving and the fix.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class TimeSlot {
        +datetime start
        +datetime end
        +overlaps(other) bool
        +duration_minutes() int
    }
    class User {
        +str user_id
        +str name
        +Calendar calendar
    }
    class Calendar {
        -List~TimeSlot~ _busy
        -Lock _lock
        +is_free(slot) bool
        +add_busy(slot) void
        +remove_busy(slot) void
        +busy_within(window) List~TimeSlot~
    }
    class Meeting {
        +str meeting_id
        +User organizer
        +List~Invitation~ invitations
        +TimeSlot slot
        +Room room
        +RecurrenceRule recurrence
        +MeetingStatus status
    }
    class Invitation {
        +User attendee
        +RSVP response
    }
    class Room {
        +str room_id
        +int capacity
        +Calendar calendar
    }
    class RecurrenceRule {
        +Frequency freq
        +int interval
        +int count
        +Set~date~ exceptions
        +occurrences(base_slot, window) List~TimeSlot~
    }
    class ConflictDetector {
        +conflicts(attendees, slot) List
    }
    class SlotFinder {
        +common_free(attendees, room, window, minutes) List~TimeSlot~
    }
    class SchedulerService {
        +suggest(attendees, minutes, window) List~TimeSlot~
        +book(organizer, attendees, slot, room) Meeting
    }

    User "1" --> "1" Calendar
    Room "1" --> "1" Calendar
    Meeting "*" --> "1" User : organizer
    Meeting "1" *-- "*" Invitation
    Invitation --> User
    Meeting "0..1" --> "1" Room
    Meeting "0..1" --> "1" RecurrenceRule
    Meeting --> TimeSlot
    SchedulerService --> SlotFinder
    SchedulerService --> ConflictDetector
    SchedulerService --> Room
```

### Interaction Modeling (Mermaid sequence) — suggest + book

```mermaid
sequenceDiagram
    actor Org as Organizer
    participant SS as SchedulerService
    participant SF as SlotFinder
    participant R as Room (per-room Lock)

    Org->>SS: suggest([A,B,C], 30min, Mon 9-17)
    SS->>SF: common_free([A,B,C], room?, window, 30)
    SF->>SF: gather busy -> merge -> complement -> filter>=30
    SF-->>SS: [10:00-10:30, 14:00-15:00]
    SS-->>Org: suggested slots
    Org->>SS: book([A,B,C], 14:00-14:30, RoomX)
    SS->>R: is_free(14:00-14:30)?
    activate R
    Note over R: acquire room lock
    R->>R: free? yes -> add_busy
    Note over R: release lock
    deactivate R
    R-->>SS: booked
    SS->>SS: create Meeting + Invitations
    SS-->>Org: Meeting CONFIRMED
```

### Design Decisions

1. **A `Room` is a `User`-shaped resource** — both own a `Calendar`. Uniform overlap logic for people and rooms.
2. **Hard lock on the room, soft warning on people.** A room physically can't hold two meetings; a person *can* be double-booked (they'll decline). So the concurrency guard is per-room.
3. **Store recurrence rule + exceptions, expand on read.** Bounded storage, correct edits, no infinite materialization.
4. **`SlotFinder` = merge + complement.** Pure algorithm, injected into the service, unit-testable without any calendar plumbing.
5. **Half-open `TimeSlot`** so adjacent meetings don't falsely conflict.

### Python Implementation

```python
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
```

### Code Walkthrough

- `TimeSlot.overlaps` (half-open) makes 10–11 and 11–12 non-conflicting (Reasoning Q1): `11 < 12 and 11 < 11` → `11 < 11` is False.
- `merge_intervals` is textbook merge-intervals: sort, sweep, coalesce when `start <= last.end`.
- `complement` walks merged busy intervals, emitting the gaps inside `window` — this is the "free = complement of union" step.
- `SlotFinder.common_free` unions everyone's busy (attendees + room), merges, complements, filters by duration. That's the whole algorithm.
- `Calendar.try_book` is the concurrency guard: check-then-act under the per-room `_lock`. Room booking uses it (hard); attendee calendars just `add_busy` (soft) because a person can resolve a conflict by declining.
- `RecurrenceRule.occurrences` expands the rule lazily for a window, skipping `exceptions` — no materialized rows.

### Tests

```python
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
```

### Senior Discussion

- **Sorted list vs interval tree:** with a modest calendar, a sorted busy list + `O(M log M)` merge is fine. When a single resource has thousands of intervals and you need frequent point/range overlap queries, an **interval tree** (augmented BST storing max-end) gives `O(log n + k)` overlap queries. State the crossover; don't build a tree for a 10-meeting calendar.
- **Recurrence at scale:** storing the rule is the difference between O(1) storage for "daily standup forever" and unbounded rows. Google Calendar stores RRULEs + `EXDATE`/overrides; expansion happens per query window. "This and following" edits split the rule into two.
- **Timezones:** store everything in **UTC**, attach the originating tz for display and for DST-correct recurrence ("10am local" must stay 10am across a DST boundary — expand in local time then convert). Mention; don't implement in the interview.
- **Person vs room lock rationale:** double-booking a room is physically impossible → hard, locked, transactional. Double-booking a person is a policy soft-conflict → surface it, let them decline. Encoding that asymmetry is the senior insight.

### Refactoring Exercise

1. Replace `Calendar._busy` list with an **interval tree** and re-implement `is_free`/`busy_within` as `O(log n)` queries. Benchmark against the list at 10k intervals.
2. Add "find the *earliest* common slot of duration D after time T" and prove it returns the first qualifying gap.
3. Extend `RecurrenceRule` with `until: date` (end by date) and `byweekday: set` (Mon+Wed). Add tests.
4. Add per-attendee **working hours** so free-slot search never suggests 3am. Where does that constraint compose in the pipeline?
5. Make attendee double-booking configurable (hard vs soft) via a policy object injected into `SchedulerService`.

### Interview Questions

1. Half-open overlap predicate — why don't back-to-back meetings conflict?
2. Reduce "when can everyone meet" to interval set operations. What are the two primitives?
3. Trace merge + complement on a concrete 2-attendee example.
4. Why store a recurrence rule, not the occurrences? What breaks with materialization?
5. How do you delete a single occurrence of a weekly meeting?
6. Room vs person double-booking — which is hard, which is soft, and where's the lock?
7. When do you switch from a sorted list to an interval tree, and what query cost changes?
8. Show the two-organizer room-booking race and your fix.

</details>
