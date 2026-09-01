# Day 42 — Week 6 Review + Mock Interview #3

> Week 6 · Advanced Domains
> Two parts: (1) a review quiz consolidating Days 36–41 (BookMyShow, Hotel, Meeting Scheduler, Splitwise), then (2) a **timed 60-minute mock** — "Design a Restaurant Reservation System" — scored against `MOCK_INTERVIEW_RUBRIC.md`.

---

## Learning Objective

By the end you can:

- Recall and connect Week 6's core ideas: seat/interval inventory, hold-with-timeout locking, overbooking prevention, interval algorithms, Strategy for splits/pricing, and debt simplification.
- Run a **60-minute** LLD interview end-to-end under the phase clock, including a dedicated concurrency segment.
- Self-assess against the 12-axis rubric and produce concrete next-practice items.

---

## Part 1 — Review Quiz

Answer from memory first. Solutions are collapsed at the end of Part 1.

### Section A — Seat/Interval Inventory (Days 36–39)
1. Why are `Seat` and `ShowSeat` different entities? State the count argument (200 seats, 5 shows).
2. Which entity owns the "no double booking" invariant, and why not `Booking`?
3. Give the half-open interval overlap predicate. Why does hotel checkout-day / back-to-back meetings not conflict?
4. Hotel RoomType capacity 10 — state the exact bookability check for a date range. Why is "10 reservations exist" wrong?
5. Reduce "when can all attendees meet" to interval set operations. Name the two primitives.
6. Do hotel guests book a `RoomType` or a `Room`? When is the concrete room assigned?
7. Why store a recurrence *rule* instead of materializing occurrences?

### Section B — Concurrency & Locking (Days 37–39, 41)
8. Write the check-then-act interleaving that double-books a seat. Which step must be atomic?
9. Why do you NOT hold the mutex during payment? What's the alternative hold mechanism?
10. Optimistic vs pessimistic locking — when does each win? Which for a hot premiere seat?
11. Per-show vs per-seat locks: give the deadlock scenario and the ordered-acquisition fix.
12. Meeting scheduler: room double-booking vs person double-booking — which is hard, which is soft, and where's the lock?
13. Why is `net[u] -= share` unsafe without a lock even under the GIL?

### Section C — Strategy & Algorithms (Days 38, 40, 41)
14. Why is split-type a Strategy, not an enum + if/elif? What does adding a new type cost each way?
15. What invariant must hold after every Splitwise expense/settlement? Why is it the best test assertion?
16. Explain greedy debt simplification and its ≤ n−1 bound. Is it provably minimal?
17. $100 split equally 3 ways — how do you avoid losing a cent?
18. Why `Decimal` and never `float` for money? Give a failing example.
19. Hotel pricing: how do seasonal + weekend + dynamic all apply to one booking?

<details>
<summary><strong>Quiz answers — open after attempting</strong></summary>

1. `Seat` is physical (immutable, per-screen); `ShowSeat` is availability (mutable, per-show). 200 seats × 5 shows = 200 `Seat` objects but 1000 `ShowSeat` objects — the same physical seat has independent availability per show. Merging them means you can't sell one seat across multiple shows without duplicating layout.
2. `ShowSeat` (via its owner `Show`). It's the object whose state (`AVAILABLE/LOCKED/BOOKED`) *is* the availability. `Booking` is downstream — two bookings can't be prevented from conflicting unless the seat itself enforces single ownership.
3. `a.start < b.end and b.start < a.end`. Half-open `[start, end)` means the end instant belongs to no one, so 10–11 and 11–12 (or checkout Aug 12 / checkin Aug 12) share only the boundary point → no overlap.
4. For **every night** in the range, count reservations overlapping that night; bookable iff every night's count `< 10`. "10 reservations exist" is wrong because those reservations may be on non-overlapping dates — capacity is per-night, not total.
5. **Union** (merge all busy intervals) then **complement** within the window → common free slots. Merge + complement.
6. A `RoomType` (fungible inventory); the concrete `Room` is assigned late, at **check-in**, to preserve housekeeping/upgrade flexibility.
7. Bounded storage (a "daily standup forever" is one rule, not infinite rows), correct single-occurrence edits (exceptions/overrides), and expansion happens lazily per query window.
8. Both threads read seat = AVAILABLE, both write LOCKED → both proceed to pay → double-booking. The **check + act** (read-available → write-locked) must be one atomic critical section under a lock.
9. Payment is slow (seconds) and external; holding the mutex would block every other buyer of that show and risk a stall if payment hangs. Alternative: a **business hold** = LOCKED state + `lock_expiry` (TTL); release the mutex immediately, re-acquire only to confirm.
10. Pessimistic wins for short critical sections and multi-item atomic holds (in-process seat inventory); optimistic wins for low contention + read-heavy distributed stores. For a **hot premiere seat**, optimistic performs worse — every CAS fails and retries (wasted work); pessimistic serializes cleanly.
11. Per-seat: A locks seat1→seat2, B locks seat2→seat1 → deadlock. Fix: acquire seat locks in a **global order** (sorted by seat_id). Per-show avoids it entirely (one lock) and is usually sufficient.
12. Room double-booking is a **hard** physical impossibility → locked, transactional. Person double-booking is a **soft** conflict (they can decline) → surface a warning. The lock goes on the **room's** calendar.
13. `net[u] -= share` is LOAD/SUB/STORE; the GIL is released between bytecodes, so two threads can both LOAD the old value and one STORE clobbers the other → lost update, invariant broken.
14. Each split type has different inputs and validation; Strategy gives each its own class/tests, and a new type is a new class (Open/Closed). An enum + if/elif means editing the splitter every time — a fat method with three tangled validations.
15. `sum(net_balances) == 0` (money is conserved). Best assertion because it catches remainder bugs, float creep, and apply-order bugs after *any* operation.
16. Split into creditors/debtors; repeatedly match largest creditor with largest debtor, transfer the min, drop whoever hits zero. Each transfer zeroes ≥1 party → ≤ n−1 transfers. **Not** provably minimal (optimal is NP-hard); greedy is the standard, near-optimal choice.
17. Quantize to cents, assign the leftover cent(s) to a deterministic participant (e.g., the first), so `sum(splits) == amount` exactly. 33.34 + 33.33 + 33.33 = 100.00.
18. Float can't represent 0.1/0.2 exactly: `0.1 + 0.2 == 0.30000000000000004`, so `== Decimal("0.3")` fails and cents drift over many operations. `Decimal` is exact for base-10 money.
19. Compose pricing strategies (decorator-style): `Dynamic(Seasonal(Weekend(Base)))`, each a per-night function; total = sum over nights. No single price field could express all three.

</details>

---

## Part 2 — Mock Interview #3 (60 minutes, timed)

> **Prompt:** *"Design a Restaurant Reservation System."*
> Follow the 60-minute phase clock from `MOCK_INTERVIEW_RUBRIC.md`. Set a timer. Work the phases in order. Do **not** open the model solution until you've completed all phases and self-scored.

### Phase clock (60-min round)

| Phase | Time |
|---|---|
| Clarification | 0:00–3:00 |
| Requirements + Use Cases | 3:00–8:00 |
| Entities + Responsibilities | 8:00–15:00 |
| Class Design + Diagram | 15:00–22:00 |
| Core Implementation | 22:00–40:00 |
| Interactions + Edge Cases | 40:00–50:00 |
| Concurrency Deep-Dive | 50:00–55:00 |
| Trade-offs + Extensibility | 55:00–60:00 |

### Interviewer script (self-administer or have someone read)

- **0:00–3:00 Clarification.** Say nothing until you've asked: single restaurant or a chain/platform? Do we seat by **table** or by **party-size capacity**? Fixed time slots (7:00, 7:30) or arbitrary start times? Reservation **duration** (turn time)? Walk-ins vs reservations? Waitlist? Deposits/no-show policy? Who are the actors (guest, host/staff, admin)?
- **3:00–8:00 Requirements + Use Cases.** Expected: search availability by (date, time, party size), reserve a table, cancel/modify, seat/complete a reservation, waitlist when full. Nail the "find an available table for a party of N at time T for a duration D" core.
- **Mid-design curveball (~30:00):** *"A party of 6 wants 7pm but you only have 4-tops free — support **combining two tables** into one reservation."* (Tests table-vs-capacity modeling and allocation.)
- **Challenge (~35:00):** *"Why not just store a boolean `is_reserved` on each table?"* (Wrong: reservations are time-ranged; a table is free at 6pm and booked at 8pm — it's an interval problem, exactly like Days 38–39.) And *"Two hosts reserve the last 4-top for overlapping times at the same instant — what happens?"* (concurrency).
- **50:00–55:00 Concurrency:** *"Walk the race and your lock. What's the granularity?"*
- **55:00–60:00 Trade-offs:** slot-based vs continuous-time availability; fixed turn-time vs dynamic.

### What a strong candidate produces (checklist you score yourself against)

- **Table vs capacity:** models `Table` (id, seats, location) and treats a reservation as a **time interval** on a table — *not* a boolean. Availability = "is there a table of ≥ party size with no overlapping reservation for `[T, T+turn_time)`?" This is the interval-inventory insight from Days 38–39.
- **`Reservation`** = guest + table(s) + `TimeSlot([start, start+turn_time))` + party size + status. Half-open interval so back-to-back seatings (7:00–8:30, 8:30–10:00) don't conflict.
- **`AvailabilityService`** that, for (date, time, party), finds a table with no overlapping reservation — the same overlap/merge logic as the meeting scheduler.
- **Turn time as policy** (Strategy or config): dinner 90 min, lunch 60 min; possibly per-party-size. Not hard-coded.
- **Table combination:** allocate multiple small tables to one reservation when no single table fits; model `Reservation.tables: list[Table]`. Allocation strategy (best-fit single table first, else combine).
- **Concurrency:** reserving the last suitable table is check-then-act on that table's interval set → **per-restaurant or per-table lock**; verify no overlap, then insert. Two hosts racing → exactly one wins; the loser sees a conflict or gets offered the waitlist. Hard lock (a physical table can't seat two parties at once).
- **Waitlist:** when nothing's free, enqueue; on cancellation, notify the next party (Observer, only if the requirement is real).
- **No-show / deposit:** status machine `REQUESTED → CONFIRMED → SEATED → COMPLETED / CANCELLED / NO_SHOW`.
- **Trade-offs:** slot-based (discrete 30-min slots — simpler search, some wasted capacity) vs continuous-time (arbitrary start — tighter packing, harder search). Names the interval-tree upgrade for many tables/reservations.

### Model solution sketch (open after your 60 minutes)

<details>
<summary><strong>SOLUTION — open only after your timed attempt</strong></summary>

**Entities:** `Restaurant` (owns tables + reservations + lock), `Table` (id, seats, location), `TimeSlot([start,end))`, `Reservation` (guest, tables, slot, party_size, status), `Guest`, `TurnTimePolicy` (Strategy), `AvailabilityService`, `WaitlistEntry`, `ReservationService`.

**Class diagram:**

```mermaid
classDiagram
    class Restaurant {
        +str id
        +List~Table~ tables
        +List~Reservation~ reservations
        -Lock _lock
        +find_table(slot, party) List~Table~
        +reserve(guest, slot, party) Reservation
    }
    class Table {
        +str id
        +int seats
        +str location
    }
    class TimeSlot {
        +datetime start
        +datetime end
        +overlaps(other) bool
    }
    class Reservation {
        +str id
        +Guest guest
        +List~Table~ tables
        +TimeSlot slot
        +int party_size
        +ReservationStatus status
    }
    class TurnTimePolicy {
        <<interface>>
        +duration(party_size, when) timedelta
    }
    class ReservationStatus {
        <<enum>>
        REQUESTED
        CONFIRMED
        SEATED
        COMPLETED
        CANCELLED
        NO_SHOW
    }
    Restaurant "1" *-- "*" Table
    Restaurant "1" o-- "*" Reservation
    Reservation "*" --> "*" Table
    Reservation --> TimeSlot
    Reservation --> Guest
    Restaurant --> TurnTimePolicy
```

**Reserve sequence (with the race guarded):**

```mermaid
sequenceDiagram
    actor Host
    participant RS as ReservationService
    participant R as Restaurant (Lock)
    Host->>RS: reserve(guest, 7:00pm, party=4)
    RS->>R: reserve(guest, [7:00,8:30), 4)
    activate R
    Note over R: acquire lock
    R->>R: find table >=4 with no overlapping reservation
    alt table found
        R->>R: insert reservation (CONFIRMED)
        R-->>RS: reservation
    else none free
        R-->>RS: None (offer waitlist)
    end
    Note over R: release lock
    deactivate R
    RS-->>Host: CONFIRMED or WAITLISTED
```

**Core Python (allocation + guarded reserve):**

```python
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
```

**Concurrency test (the winner check):**

```python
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
```

**Scoring notes (what separates 7 from 9):**
- 9–10: nails table-as-interval (not boolean), guards the race with the right granularity, supports table combination cleanly, discusses slot-vs-continuous trade-off and the interval-tree upgrade unprompted.
- 7–8: correct interval model and lock, but misses table combination or the waitlist/observer, or hard-codes turn time.
- 5–6: models a boolean `is_reserved` and only fixes it under challenge; procedural allocation.

</details>

---

## Part 3 — Self-Assessment

Score yourself on all 12 axes from `MOCK_INTERVIEW_RUBRIC.md`:

| Axis | Score /10 | Notes |
|---|---|---|
| Requirements Understanding | | Did you catch table-as-interval before coding? |
| Object Modeling | | `Table` vs boolean; `Reservation` as interval |
| Responsibilities | | Who owns the no-double-seat invariant? |
| Abstraction | | Turn time / allocation behind seams? |
| SOLID Adherence | | Allocation & turn-time swappable? |
| Patterns (usage + restraint) | | Strategy for turn time only if justified; Observer only if waitlist real |
| Interaction Design | | Reserve + waitlist sequence clear? |
| Python Implementation | | Interval overlap, allocation correct? |
| Concurrency Awareness | | Race identified + guarded at right granularity? |
| Extensibility | | Table combination added without rewrites? |
| Communication | | Drove the clock, narrated trade-offs? |
| Senior-Level Signal | | Volunteered interval-tree / slot-vs-continuous? |

**Overall: ___ / 10**

### Post-Mock Feedback Template
- **What you did well:**
- **What was weak:**
- **What an interviewer would worry about:**
- **How to improve:**
- **One thing to practice next:**

---

## Week 6 Wrap-Up

Themes that repeated across all four systems — internalize these, they generalize:

1. **Abstract catalog item vs concrete instance:** `Movie`/`ShowSeat`, `RoomType`/`Room`, recurrence-rule/occurrence, `Table`/`Reservation`. Recognize it instantly.
2. **Point-in-time inventory (seats) vs interval inventory (rooms/rooms/tables/calendars):** the latter is always an overlap/merge problem — never a boolean.
3. **Check-then-act is the universal race:** guard it with the smallest correct lock; never hold a lock across slow I/O — use a TTL'd business hold instead.
4. **Strategy where behavior genuinely varies** (pricing, splits, turn time); restraint where it doesn't.
5. **State the invariant** (no double-booking, capacity-per-night, `sum(net)==0`) and make it your test assertion.
6. **In-process locks → DB row locks / optimistic versioning / distributed locks** at scale; the design (state machine + saga) stays the same.

Next: Week 7 — Platforms.
