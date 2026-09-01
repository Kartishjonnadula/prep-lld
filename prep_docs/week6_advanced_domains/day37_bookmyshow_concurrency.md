# Day 37 — BookMyShow: Seat Locking & Concurrency

> Week 6 · Advanced Domains
> The hard part. Two users tap the same seat at the same millisecond. We make double-booking *impossible*, add hold-with-timeout, formalize the `ShowSeat` state machine, and prove it with concurrent tests.

---

## Learning Objective

By the end you can:

- State the **check-then-act race** precisely and show why it causes double-booking.
- Choose between **pessimistic** and **optimistic** locking and defend the choice for seat inventory.
- Implement a **hold with timeout** (temporary lock) and **lazy vs active expiry reclamation**.
- Formalize `ShowSeat` as a **state machine** with guarded transitions (`AVAILABLE → LOCKED → BOOKED`, plus expiry back to `AVAILABLE`).
- Get the **lock granularity** right (per-show, all-or-nothing across the requested seat set) and avoid deadlock via ordered acquisition.
- Write **threading tests** that reliably reproduce the race and prove exactly one winner.

---

## Mental Model

A seat booking is a **compare-and-swap on `ShowSeat.state`**, wrapped in a **saga** whose slow middle step (payment) happens while the seat is *held, not sold*.

- The dangerous window is between "I saw the seat was AVAILABLE" and "I marked it LOCKED". Two threads can both pass the check. That window must be **atomic**.
- We don't hold the lock during payment — payment is slow (seconds) and external. Instead we **hold the seat** (a LOCKED state with an expiry) and release the actual mutex immediately. The hold is a *business-level* lock; the mutex is a *memory-level* lock. Don't confuse them.
- The state machine is the contract: only `AVAILABLE → LOCKED`, `LOCKED → BOOKED`, `LOCKED → AVAILABLE` (release or expiry) are legal. Everything else raises. Illegal states become unrepresentable.

**One-line summary:** short in-memory mutex to flip AVAILABLE→LOCKED atomically; long business hold (LOCKED + expiry) to survive payment; guarded transitions so the machine can never lie.

---

## Why This Matters

- Double-booking is a **money bug and a trust bug** — the failure mode interviewers probe hardest. If you can't articulate the race and the fix, the seat-reservation problem is a fail regardless of how pretty the classes are.
- Optimistic vs pessimistic is a **staple senior discussion**; being able to say *when each wins* (contention level, hold duration) is the signal.
- Hold-with-timeout is the exact mechanism behind "your seats are reserved for 5:00" on every ticketing site — a concrete, real system you can point to.
- Deadlock via multi-seat acquisition is a subtle, real trap; ordered locking is the standard fix and a great thing to volunteer unprompted.

---

## Concept

### Step 1 — The race, precisely

```
Thread A                         Thread B
read A12.state -> AVAILABLE
                                 read A12.state -> AVAILABLE   # B also passed the check!
write A12.state = LOCKED
                                 write A12.state = LOCKED      # B overwrites; both think they won
```

Both proceed to pay. Both get a "confirmed" booking for seat A12. That's a double-booking. The root cause: **check and act are two separate steps** with a preemption point between them.

### Step 2 — Pessimistic locking (what we use for inventory)

Acquire a mutex *before* the check-then-act, release *after*. The whole "verify all available → mark all LOCKED" becomes one atomic critical section.

- **Granularity:** one lock **per `Show`** (all seats of a show share it). Simpler than per-seat and avoids the multi-lock deadlock entirely for the common case. A hot show serializes its bookings — acceptable because a single show's booking rate is modest and the critical section is tiny (no I/O inside it).
- **Why not per-seat locks?** Booking N seats atomically would require acquiring N locks → deadlock risk (A locks 1→2, B locks 2→1). If you *must* (huge stadium, extreme contention), acquire seat locks in a **global order** (sorted by seat_id).

### Step 3 — Optimistic locking (the alternative)

No lock on read. Attach a **version** to each `ShowSeat`. On write: `UPDATE ... WHERE seat_id=? AND version=?` — if the version changed, someone else won; retry or fail.

- **Best when:** contention is low (most seats aren't fought over), reads dominate, and you want lock-free reads across a distributed DB.
- **Worst when:** a specific hot seat (front row, premiere) is hammered — every optimistic write fails and retries, wasting work (livelock-ish).
- In an interview: "In-process, I use a per-show mutex (pessimistic) because the critical section is tiny and I need atomic multi-seat holds. At DB scale I'd use optimistic versioning or `SELECT ... FOR UPDATE` row locks depending on contention."

### Step 4 — Hold with timeout (don't lock the mutex during payment!)

1. Under the per-show mutex: verify all requested seats available → set them LOCKED, `locked_by=user`, `lock_expiry=now+5min`. **Release the mutex.**
2. Payment happens *outside* the mutex (seconds, external, may fail).
3. On success, re-acquire the mutex → verify the seats are still LOCKED **by this user** → flip to BOOKED.
4. On failure/abandon, release the seats back to AVAILABLE.

Between (1) and (3) the seat is *held* by state+expiry, not by a held mutex. Other threads see LOCKED and back off.

### Step 5 — Expiry reclamation: lazy vs active

- **Lazy:** `is_available()` treats a LOCKED seat past its expiry as available. Cheap, no background thread, but the *stored* state stays LOCKED until someone touches it, so a naive "count LOCKED seats" is wrong.
- **Active:** a reaper thread periodically scans and flips expired LOCKED → AVAILABLE. Accurate stored state, costs a thread + scan.
- **Practical:** do **both** — lazy for correctness on the hot path, a coarse active sweep for hygiene/metrics. Guard the reaper with the same per-show mutex.

### Step 6 — The state machine (guarded transitions)

```
        select (mutex)            pay success (mutex)
AVAILABLE ───────────▶ LOCKED ───────────────────▶ BOOKED
    ▲                    │
    │  release / expiry  │
    └────────────────────┘
```

Legal transitions only. Any attempt like `AVAILABLE → BOOKED` or `BOOKED → LOCKED` raises `IllegalTransition`. Encode the table once; every mutation goes through it.

### Step 7 — Concurrency invariants (what the tests must prove)

1. A seat is BOOKED by **at most one** booking, ever.
2. `lock_seats` is **all-or-nothing**: either every requested seat becomes LOCKED-by-me or none change.
3. No deadlock under N threads booking overlapping seat sets.
4. An expired hold is reclaimable by another user.

---

## Guided Reasoning

Answer before opening the solution.

1. Write the exact interleaving of two threads that produces a double-booking without a lock. Which line is the "act" that should have been atomic with the "check"?
2. Why do we **not** hold the mutex during the payment call? What would happen to throughput and to other users if we did?
3. Per-show lock vs per-seat locks: give the deadlock scenario for per-seat, and the ordered-acquisition fix. Why is per-show simpler *and* usually sufficient?
4. Optimistic vs pessimistic: for a sold-out premiere where the front row is hammered, which performs worse and why?
5. In the confirm step (after payment), why must we **re-check** that the seats are still LOCKED by this user before flipping to BOOKED? Give a scenario where they aren't.
6. Lazy expiry leaves the stored state as LOCKED past expiry. Name a feature that breaks if you rely on stored state instead of `is_available()`.
7. Design the guarded-transition table. Which transition is impossible-by-construction once guarded, that a boolean-flag design would allow?
8. How do you write a test that *reliably* triggers the race (not just "usually")? What synchronization primitive lines the threads up at the starting gate?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class SeatState {
        <<enum>>
        AVAILABLE
        LOCKED
        BOOKED
    }
    class ShowSeat {
        +Seat seat
        +SeatState state
        +str locked_by_user_id
        +datetime lock_expiry
        +is_available(now) bool
        +is_held_by(user, now) bool
    }
    class Show {
        +str show_id
        +Dict~str,ShowSeat~ show_seats
        -Lock _lock
        -timedelta _hold_ttl
        +lock_seats(user, seat_ids) bool
        +confirm(user, seat_ids) bool
        +release(seat_ids) void
        +reap_expired() int
    }
    class SeatStateMachine {
        <<static>>
        +transition(seat, to, user) void
    }
    class IllegalTransition {
        <<exception>>
    }
    class BookingService {
        +create_booking(user, show, seat_ids) Booking
    }
    Show "1" *-- "*" ShowSeat
    ShowSeat --> SeatState
    Show ..> SeatStateMachine
    SeatStateMachine ..> IllegalTransition
    BookingService --> Show
```

### Interaction Modeling (Mermaid sequence) — two users, one seat

```mermaid
sequenceDiagram
    participant A as Thread A (User A)
    participant B as Thread B (User B)
    participant S as Show (per-show Lock)

    A->>S: lock_seats(A, [A12])
    activate S
    Note over S: acquire mutex
    S->>S: A12 available? yes -> LOCKED by A
    Note over S: release mutex
    deactivate S
    S-->>A: True

    B->>S: lock_seats(B, [A12])
    activate S
    Note over S: acquire mutex
    S->>S: A12 available? NO (LOCKED by A)
    Note over S: release mutex
    deactivate S
    S-->>B: False
    Note over B: B told seats unavailable — no double booking
```

### Design Decisions

1. **Per-show `threading.Lock`** guards the check-then-act. Critical section is tiny (in-memory only), so serialization per show is cheap.
2. **No mutex during payment.** Seats are held by `LOCKED + lock_expiry`, mutex released. Payment is outside any lock.
3. **Confirm re-checks ownership.** After payment we re-acquire the mutex and verify each seat is still LOCKED *by this user* (could have expired and been re-held). Only then BOOKED.
4. **Guarded transitions via a static table** (`SeatStateMachine`). Every state change flows through it → illegal transitions raise, illegal states are unrepresentable.
5. **Lazy expiry on the hot path + optional reaper** for stored-state hygiene. `is_available()` and `lock_seats` treat expired LOCKED as free.
6. **All-or-nothing hold:** verify the entire requested set before mutating any element.

### Python Implementation

```python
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
```

### Code Walkthrough

- `SeatStateMachine` centralizes every transition. `to_booked` from AVAILABLE raises `IllegalTransition` — the impossible-by-construction guarantee. A boolean-flag design (`is_locked`, `is_booked`) would happily allow `is_booked=True` while `is_locked=False` and `state` inconsistent; the enum + guard forbids it.
- `lock_seats` is the critical section: **check all, then act on all**, entirely inside `self._lock`. No I/O inside. This closes the race from Step 1.
- The mutex is released the instant `lock_seats` returns; payment in `create_booking` runs lock-free.
- `confirm` re-acquires the mutex and calls `is_held_by(user_id)` — this is the re-check from Reasoning Q5. If the user was slow and the hold expired and someone else re-held the seat, `is_held_by` is False → we `release` our (now-invalid) claim and fail rather than double-book.
- `reap_expired` is the active sweeper; it uses the same mutex so it never races a booking.

### Concurrency Tests

```python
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
```

The `threading.Barrier` is the trick from Reasoning Q8: all 20 threads block until every one has arrived, then release simultaneously — maximizing the chance of an interleaved check-then-act. Without a lock this test fails intermittently; with the per-show mutex it passes deterministically (exactly one CONFIRMED).

### Senior Discussion

- **GIL caveat:** the GIL does *not* make `lock_seats` safe — it's released between bytecodes, so the check-then-act can still interleave. The explicit `Lock` is required. Don't ever rely on the GIL for correctness.
- **Lock granularity trade-off:** per-show lock serializes all bookings for one show. For the world's biggest premiere you might shard by seat *section* (each section its own lock) — but then multi-section bookings need ordered acquisition. Volunteer this before being asked.
- **Distributed reality:** in-process locks vanish across servers. At scale the per-show mutex becomes a **row lock / `SELECT ... FOR UPDATE`** (pessimistic) or a **version column CAS** (optimistic) in the DB, or a **Redis distributed lock (Redlock)** with a TTL that mirrors the hold expiry. The state machine and saga are identical; only the mutex implementation changes.
- **Why hold-with-timeout beats holding a mutex:** payment is seconds long and can fail. A held OS mutex during payment would block every other buyer of that show and risk the whole show stalling if a payment hangs. The TTL'd business hold degrades gracefully — worst case a seat is unavailable for 5 minutes, then auto-reclaimed.

### Refactoring Exercise

Your existing `show.py` uses `RLock` and sets `seat.state` directly in `lock_seats/confirm_booking/release_booking`.

1. Route every state change through a `SeatStateMachine` so illegal transitions raise. Prove it with a test asserting `IllegalTransition` on `AVAILABLE → BOOKED`.
2. Change `RLock` to `Lock` unless you have a re-entrant call path (you don't — none of these methods call each other while holding the lock). Explain why `Lock` is the correct default.
3. Add `confirm(user_id, seat_ids)` that re-checks `is_held_by` and wire `BookingService` to call it *after* payment (your current `confirm_booking` trusts the LOCKED state without checking ownership — fix the stolen-hold hole).
4. Add `reap_expired()` and a test using a negative `hold_ttl`.
5. Bonus: add per-section sharded locks and ordered acquisition; benchmark bookings/sec vs the single per-show lock under 50 threads.

### Interview Questions

1. Show the exact two-thread interleaving that double-books a seat, then show how the lock removes it.
2. Why don't you hold the lock during payment? What's your hold mechanism instead?
3. Optimistic vs pessimistic for seat inventory — when does each win? Which for a hot premiere?
4. After payment succeeds, why re-check the hold before marking BOOKED?
5. Booking 4 seats atomically with per-seat locks — where's the deadlock, and what's the fix?
6. The GIL exists — do you still need a `Lock`? Prove your answer.
7. How does this design translate to 10 servers behind a load balancer? What replaces the in-process mutex?
8. Write a test that *deterministically* reproduces the race. What primitive lines the threads up?

</details>
