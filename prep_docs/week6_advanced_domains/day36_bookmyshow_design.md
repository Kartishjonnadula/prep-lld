# Day 36 — BookMyShow: Design Phase + Code Critique

> Week 6 · Advanced Domains
> Design-only day. We run the front half of the LLD pipeline (requirements → class/sequence diagrams), then critique **your existing code** at `../bookmyshow/`. Concurrency is Day 37; here we get the *boundaries* right.

---

## Learning Objective

By the end you can:

- Clarify a deliberately vague "design BookMyShow" prompt into crisp functional + non-functional requirements.
- Separate the **catalog domain** (Movie/Theater/Screen/Show) from the **inventory domain** (Seat/ShowSeat) from the **transaction domain** (Booking/Payment) — three service boundaries most candidates fuse.
- Explain *why* `Seat` and `ShowSeat` are different entities (the single most important modeling insight in this problem).
- Draw a class diagram and a booking sequence diagram that survive senior scrutiny.
- Critique real code (`../bookmyshow/`) against these boundaries and name concrete refactors.

---

## Mental Model

BookMyShow is **not** one system — it is **three subsystems glued by a booking workflow**:

1. **Catalog** (mostly read-heavy, cache-friendly): what movies play where and when. `Movie → Show ← Screen ← Theater`.
2. **Inventory** (write-heavy, contended): which seats for *this show* are free. This is where money and race conditions live.
3. **Ordering** (transactional, saga-like): lock seats → take payment → confirm or release. This spans inventory + an external payment gateway and must be **atomic from the user's view** even though payment is remote and slow.

The trap is treating a "seat" as one thing. A **seat is a physical property of a screen** (row A, seat 12, it's a recliner). Its **availability is a property of a show** (seat A12 is booked for the 9pm show but free for the 6pm show). Fuse them and you either duplicate the physical layout per show or you can't sell the same seat twice across shows. Splitting `Seat` (immutable, per-screen) from `ShowSeat` (mutable state, per-show) is the senior move.

---

## Why This Matters

- BookMyShow / movie-ticket booking is a **top-5 LLD interview question** and the canonical "seat reservation" family (also covers Ticketmaster, airline seats, stadium booking).
- It forces you to demonstrate **service boundaries** under pressure — a Senior signal. Juniors produce one `BookingApp` god-object.
- The `Seat` vs `ShowSeat` split is a litmus test: candidates who miss it cannot later solve the double-booking problem cleanly.
- The booking flow is a real-world **distributed transaction / saga** in miniature (local inventory + remote payment). Getting the compensation (release on failure) right is exactly what Day 37 builds on.

---

## Concept

### Step 1 — Requirements clarification (ask before designing)

Functional scope to pin down:
- **Catalog:** browse movies by city/language/genre? Browse theaters? See showtimes for a movie?
- **Show:** a screening = (movie, screen, start time). Multiple shows per screen per day.
- **Seats:** categories (Platinum/Gold/Silver)? Fixed layout per screen? Accessibility seats? Couple seats?
- **Pricing:** per-category? Per-show (weekend surge, matinee discount)? Dynamic?
- **Booking:** select N seats, hold them, pay, confirm. Timeout on the hold? Partial booking allowed? (No — all-or-nothing.)
- **Payment:** external gateway, async callbacks, retries, refunds on cancel.
- **Cancellation:** refund policy, seat release.

Non-functional (the ones that shape the design):
- **No double booking** — a seat sells at most once per show. *The* hard invariant.
- **Atomic booking** — all selected seats or none; never a partial reservation.
- **Fast availability lookup** — `O(1)`/`O(seats)` to render a seat map.
- **Extensible** — new seat categories, pricing rules, payment providers without touching the core.

Interview scope we'll assume: one city, many theaters, per-screen fixed layout, category pricing (with a hook for per-show pricing), hold-with-timeout booking, one external payment provider, cancellation with full refund.

### Step 2 — Use cases

- User browses movies → picks a movie → sees shows across theaters → picks a show → sees the seat map (available/booked) → selects seats → **holds** them → pays → **confirmed booking**.
- Payment fails / user abandons → held seats are **released** back to available.
- User cancels a confirmed booking → seats released, payment refunded.

### Step 3 — Entities & responsibilities

| Entity | Domain | Responsibility |
|---|---|---|
| `Movie` | Catalog | Title, duration, language, genre. Immutable metadata. |
| `Theater` | Catalog | A venue with a name, city, list of `Screen`s. |
| `Screen` | Catalog | An auditorium inside a theater; owns the **physical `Seat` layout**. |
| `Seat` | Catalog | A *physical* seat: id, row, category. **Immutable, per-screen.** |
| `Show` | Catalog + Inventory | A screening = (movie, screen, start time, pricing). **Owns the `ShowSeat` inventory.** |
| `ShowSeat` | Inventory | Availability of one seat *for this show*: state + who holds it + expiry. **Mutable.** |
| `SeatCategory` (Enum) | Catalog | PLATINUM / GOLD / SILVER. |
| `SeatState` (Enum) | Inventory | AVAILABLE / LOCKED / BOOKED. |
| `PricingStrategy` | Pricing | Price for a `ShowSeat` given category + show context. Swappable. |
| `Booking` | Ordering | who, which show, which seats, status, amount. |
| `BookingStatus` (Enum) | Ordering | PENDING_PAYMENT / CONFIRMED / FAILED / CANCELLED. |
| `Payment` / `PaymentService` | Ordering | Talk to the gateway; return SUCCESS/FAILED. |
| `BookingService` | Ordering | Orchestrates hold → pay → confirm/release (the saga). |
| `CatalogService` | Catalog | Search movies/theaters/shows. Read side. |

### Step 4 — Relationships

- `Theater` **1—\*** `Screen` (composition — a screen has no meaning without its theater).
- `Screen` **1—\*** `Seat` (composition — physical layout).
- `Show` **\*—1** `Movie`, `Show` **\*—1** `Screen` (associations).
- `Show` **1—\*** `ShowSeat`, where each `ShowSeat` **wraps** exactly one `Seat` of that screen.
- `Booking` **\*—1** `Show`, `Booking` **1—\*** `ShowSeat` (the seats it holds/owns).
- `Booking` **1—1** `Payment`.

### Step 5 — Why split `Seat` and `ShowSeat`?

- A `Screen` has 200 physical seats. It runs 5 shows/day. There are **200 `Seat` objects** (shared layout) but **1000 `ShowSeat` objects** (200 × 5), each carrying independent availability.
- `Seat` is `frozen` (immutable value object): id + category never change.
- `ShowSeat` holds the *volatile* triplet `(state, locked_by, lock_expiry)` — this is the only thing threads fight over. Isolating it into a small object with a tiny surface is what makes Day 37's locking tractable.

### Step 6 — Service boundaries (why not one `BookingApp`?)

- **CatalogService** (read): search/browse. Cacheable, horizontally scalable, no contention.
- **InventoryService** (the `Show` + its `ShowSeat`s): the *only* place seat state mutates. All locking lives here.
- **BookingService** (orchestration): a workflow that calls Inventory (hold), Payment (charge), Inventory (confirm/release). Owns the saga + compensation, owns *no* seat state itself.
- **PaymentService** (external boundary): isolates the slow, failure-prone gateway behind an interface so the booking flow is testable with a fake.

Keeping these apart means a payment-provider change never touches seat code, and the contended inventory logic is small and auditable.

### Step 7 — Where do patterns belong (only if justified)?

- **Strategy** for `PricingStrategy` — pricing genuinely varies (category, weekend, matinee, dynamic). Justified.
- **State** for `ShowSeat` transitions — AVAILABLE→LOCKED→BOOKED with guarded transitions. Justified (formalized Day 37).
- **Facade** for a thin `BookMyShow` app entry that wires CatalogService + BookingService. Justified as a convenience seam, *not* as the place logic lives.
- **Factory** for payment providers — justified once there's more than one.
- Do **not** add Observer/Visitor/etc. speculatively. No current requirement demands them.

---

## Guided Reasoning

Answer before opening the solution.

1. Give the concrete numbers: a screen with 200 seats runs 5 shows/day. How many `Seat` objects exist? How many `ShowSeat` objects? What does that prove about the split?
2. Which single entity owns the "no double booking" invariant — `Seat`, `ShowSeat`, `Show`, or `Booking`? Why can't it live on `Booking`?
3. Draw the booking sequence: user selects seats A1, A2 → confirmed booking. Where exactly does payment sit, and what happens to the seats if it fails?
4. Why is `Seat` a `frozen` dataclass but `ShowSeat` is not? What would break if `Seat` were mutable and shared across shows?
5. The existing code has pricing as a `category_prices` dict on `Show`. Name two requirements that dict cannot express, and the pattern that fixes it.
6. Is `BookingService` allowed to mutate `ShowSeat.state` directly? Argue the boundary — who should own that mutation and why.
7. Sketch the `ShowSeat` state machine. What are the legal transitions and what triggers each? Which transition is the dangerous one under concurrency?
8. The existing `BookingApp` was described as a "facade with two dicts {movies:theaters} and {theaters:movies}". Is a facade the right role here? What logic must *not* leak into it?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Movie {
        +str movie_id
        +str title
        +int duration_minutes
        +str language
    }
    class Theater {
        +str theater_id
        +str name
        +str city
        +List~Screen~ screens
    }
    class Screen {
        +str screen_id
        +List~Seat~ seats
    }
    class Seat {
        <<frozen value object>>
        +str seat_id
        +str row
        +SeatCategory category
    }
    class SeatCategory {
        <<enum>>
        PLATINUM
        GOLD
        SILVER
    }
    class Show {
        +str show_id
        +Movie movie
        +Screen screen
        +datetime start_time
        +PricingStrategy pricing
        +Dict~str,ShowSeat~ show_seats
        +lock_seats(user, seat_ids) bool
        +confirm(booking) bool
        +release(booking) void
        +price_of(seat_id) float
    }
    class ShowSeat {
        +Seat seat
        +SeatState state
        +str locked_by_user_id
        +datetime lock_expiry
        +is_available() bool
    }
    class SeatState {
        <<enum>>
        AVAILABLE
        LOCKED
        BOOKED
    }
    class PricingStrategy {
        <<interface>>
        +price(show, seat) float
    }
    class Booking {
        +str booking_id
        +str user_id
        +str show_id
        +List~str~ seat_ids
        +BookingStatus status
        +float amount
    }
    class Payment {
        +str payment_id
        +str booking_id
        +float amount
        +PaymentStatus status
    }
    class BookingService {
        +create_booking(user, show, seat_ids) Booking
        +cancel(booking) void
    }
    class PaymentService {
        <<interface>>
        +process(booking_id, amount) Payment
        +refund(payment) void
    }

    Theater "1" *-- "*" Screen
    Screen "1" *-- "*" Seat
    Show "*" --> "1" Movie
    Show "*" --> "1" Screen
    Show "1" *-- "*" ShowSeat
    ShowSeat "1" --> "1" Seat
    Show --> PricingStrategy
    Seat --> SeatCategory
    ShowSeat --> SeatState
    Booking "*" --> "1" Show
    Booking "1" --> "1" Payment
    BookingService --> Show
    BookingService --> PaymentService
    PaymentService ..> Payment
```

### Interaction Modeling (Mermaid sequence) — happy path

```mermaid
sequenceDiagram
    actor User
    participant BS as BookingService
    participant Show as Show (Inventory)
    participant PS as PaymentService (external)

    User->>BS: create_booking(user, show, [A1, A2])
    BS->>Show: lock_seats(user, [A1, A2])
    Show->>Show: check all AVAILABLE (under lock)
    Show-->>BS: locked = true (state=LOCKED, expiry=+5m)
    BS->>Show: price_of(A1) + price_of(A2)
    Show-->>BS: total = 600
    BS->>PS: process(booking_id, 600)
    PS-->>BS: Payment(status=SUCCESS)
    BS->>Show: confirm(booking)
    Show->>Show: LOCKED -> BOOKED (under lock)
    Show-->>BS: confirmed
    BS-->>User: Booking(status=CONFIRMED)
```

### Interaction Modeling — payment failure (compensation)

```mermaid
sequenceDiagram
    actor User
    participant BS as BookingService
    participant Show
    participant PS as PaymentService

    User->>BS: create_booking(user, show, [A1, A2])
    BS->>Show: lock_seats(user, [A1, A2])
    Show-->>BS: locked = true
    BS->>PS: process(booking_id, 600)
    PS-->>BS: Payment(status=FAILED)
    BS->>Show: release(booking)
    Show->>Show: LOCKED -> AVAILABLE
    BS-->>User: BookingException / status=FAILED
```

### Design Decisions

1. **`Seat` vs `ShowSeat` split.** Physical (immutable, per-screen) vs availability (mutable, per-show). This is the whole ballgame — it enables selling the same physical seat across many shows and localizes contention to a tiny object.
2. **`Show` owns inventory + the lock.** Availability mutations (`lock_seats`, `confirm`, `release`) live on `Show`. `BookingService` never touches `ShowSeat.state` directly — it asks `Show`. This keeps the invariant enforceable in one place.
3. **`BookingService` is the saga orchestrator, holds no state.** It sequences hold → pay → confirm/release and owns compensation. Testable with a fake `PaymentService`.
4. **`PricingStrategy` interface** replaces a raw price dict, so weekend surge / matinee / dynamic pricing plug in without editing `Show`.
5. **`PaymentService` behind an interface.** The gateway is slow and flaky; isolating it keeps the booking flow unit-testable and provider-swappable.
6. **All-or-nothing hold.** `lock_seats` verifies *every* requested seat is available before mutating *any* — atomic from the user's view.

### Python Implementation (design skeleton — full concurrency in Day 37)

```python
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Protocol
import uuid


class SeatCategory(Enum):
    PLATINUM = "platinum"
    GOLD = "gold"
    SILVER = "silver"


class SeatState(Enum):
    AVAILABLE = "available"
    LOCKED = "locked"
    BOOKED = "booked"


@dataclass(frozen=True)
class Seat:
    """Physical seat — immutable, one instance per screen position."""
    seat_id: str
    row: str
    category: SeatCategory


@dataclass
class ShowSeat:
    """Availability of one seat for one show — the only contended state."""
    seat: Seat
    state: SeatState = SeatState.AVAILABLE
    locked_by_user_id: Optional[str] = None
    lock_expiry: Optional[datetime] = None

    def is_available(self, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        if self.state == SeatState.AVAILABLE:
            return True
        # An expired lock is effectively available again.
        return (
            self.state == SeatState.LOCKED
            and self.lock_expiry is not None
            and now > self.lock_expiry
        )


@dataclass(frozen=True)
class Movie:
    movie_id: str
    title: str
    duration_minutes: int
    language: str = "en"


class Screen:
    def __init__(self, screen_id: str, seats: list[Seat]):
        self.screen_id = screen_id
        self.seats = seats


class Theater:
    def __init__(self, theater_id: str, name: str, city: str):
        self.theater_id = theater_id
        self.name = name
        self.city = city
        self.screens: list[Screen] = []


class PricingStrategy(Protocol):
    def price(self, show: "Show", seat: Seat) -> float: ...


class CategoryPricing:
    """Simplest strategy: flat price per category."""
    def __init__(self, table: dict[SeatCategory, float]):
        self._table = table

    def price(self, show: "Show", seat: Seat) -> float:
        return self._table[seat.category]


class WeekendSurgePricing:
    """Wraps a base strategy, adds a multiplier on weekends."""
    def __init__(self, base: PricingStrategy, multiplier: float = 1.2):
        self._base = base
        self._multiplier = multiplier

    def price(self, show: "Show", seat: Seat) -> float:
        base = self._base.price(show, seat)
        is_weekend = show.start_time.weekday() >= 5
        return base * self._multiplier if is_weekend else base


class Show:
    """Inventory boundary — owns ShowSeats. (Locking added in Day 37.)"""
    def __init__(self, show_id: str, movie: Movie, screen: Screen,
                 start_time: datetime, pricing: PricingStrategy):
        self.show_id = show_id
        self.movie = movie
        self.screen = screen
        self.start_time = start_time
        self.pricing = pricing
        self.show_seats: dict[str, ShowSeat] = {
            s.seat_id: ShowSeat(s) for s in screen.seats
        }

    def price_of(self, seat_id: str) -> float:
        return self.pricing.price(self, self.show_seats[seat_id].seat)
```

### Code Walkthrough

- `Seat(frozen=True)` — value object; equal seats compare equal, hashable, cannot mutate. One set per screen.
- `ShowSeat` — the mutable trio `(state, locked_by, lock_expiry)`. `is_available` treats an *expired* lock as available, which is how abandoned carts free up seats without a background sweeper (lazy expiry).
- `Show.show_seats` — a dict keyed by `seat_id` for `O(1)` availability lookup, satisfying the non-functional requirement. Built by wrapping each physical `Seat` in a fresh `ShowSeat`.
- `PricingStrategy` as a `Protocol` — structural typing; any object with `price(show, seat)` qualifies, no inheritance required. `WeekendSurgePricing` **decorates** a base strategy — composition, not a subclass explosion.
- Note what is *absent*: `Show` here has no `lock_seats/confirm/release`. That is Day 37's job; today we lock the *boundaries*, not the seats.

### Senior Discussion

- **"Why not one `Show` price field?"** Because pricing is a policy that changes independently of the show (surge, discounts, A/B tests). A field forces edits; a strategy plugs in.
- **"Where does the double-booking race live?"** In `lock_seats`: check-then-act on `ShowSeat.state`. Two threads both read AVAILABLE, both write LOCKED. The fix is Day 37 — but the *boundary* (mutation only via `Show`) is decided today, and getting it wrong here makes Day 37 impossible.
- **"Is a facade appropriate?"** Yes, as a thin wiring/entry layer (`BookMyShow` holding CatalogService + BookingService). It must contain **no** booking logic, no seat mutation — just delegation. The existing "two dicts" idea is a fine *index* for catalog search but is not where booking belongs.
- **"Scaling the catalog vs inventory."** Catalog is read-heavy → cache/replicate freely. Inventory is write-contended → shard by show, and a single show's seats become the lock granularity. Different scaling stories = different services.

### Refactoring Exercise — critique of your existing `../bookmyshow/`

Read your code, then map each finding to a fix.

**What's already good (keep it):**
- `Seat` is a `frozen` dataclass and `ShowSeat` is separate — **the key split is correct.** 
- `ShowSeat.is_available()` already handles lazy lock expiry. Nice.
- `Show` already owns `lock_seats` / `confirm_booking` / `release_booking` and guards them with an `RLock` — mutation lives in the right boundary.
- `BookingService` is a proper saga: lock → pay → confirm/release with a `try/except` compensation. `PaymentService` is behind a seam. Good structure for a first pass.

**Concrete problems to fix:**

1. **`Show.__init__` references `Movie` without importing it.** `show.py` imports `Screen`, `ShowSeat`, `SeatState`, `Booking`, `BookingStatus`, `RLock` (twice!) but not `Movie`, yet the constructor is typed `movie: Movie`. It runs only because the annotation isn't evaluated. Fix: `from movie import Movie` (or `from __future__ import annotations`). Also remove the **duplicate `from threading import RLock`**.

2. **Pricing is a raw dict on `Show` (`category_prices`).** Cannot express weekend surge, matinee discount, per-seat dynamic pricing, or a discount that isn't category-based. Fix: introduce `PricingStrategy` and inject it; `get_price` delegates to it.

3. **`Theater.screens` and the catalog side are stubs.** No `Movie ↔ Show ↔ Theater` navigation, no `CatalogService`. There is no way to actually *browse*. Fix: add `CatalogService` with movie/theater/show indexes (your "two dicts" idea) as a separate read-side service.

4. **`_calculate_total_amount` starts `total = 0` (int) and the price table holds ints.** Money as `int`/`float` is a latent bug. Fix: use `Decimal` for currency, or at minimum type prices as `float` consistently and centralize in the pricing strategy.

5. **`lock_seats` sets a 5-minute expiry but nothing ever reclaims expired locks except a *future* availability check.** If nobody looks at a seat again, it stays `LOCKED` forever in state (only `is_available` treats it as free). Acceptable as lazy expiry, but document it and add a note that Day 37 adds explicit reaping and the AVAILABLE/LOCKED/BOOKED state machine with guarded transitions.

6. **`confirm_booking`/`release_booking` mutate `booking.status` inside `Show`.** That couples the inventory boundary to the ordering entity. Fix: let `Show` return success/failure and let `BookingService` own the `Booking.status` transition.

7. **No cancellation path.** `BookingStatus.CANCELLED` exists but nothing sets it or refunds. Fix: `BookingService.cancel(booking)` → `show.release` + `payment_service.refund`.

8. **`payment_service.pu` typo file** and a stray `test.py` calling itself at import time. Cosmetic, but clean it up; move to a real test module.

Your task: apply fixes #1, #2, and #6 (imports, pricing strategy, status ownership) — these are pure design improvements with no concurrency. Leave #5's locking to Day 37.

### Interview Questions

1. Walk me through why `Seat` and `ShowSeat` are different classes. What breaks if you merge them?
2. Which object owns the "no double booking" invariant, and why not `Booking`?
3. Your `BookingService` calls a payment gateway that can take 8 seconds and sometimes fails. How do you keep the seat hold correct across that? What's the compensation?
4. Pricing must support weekend surge and a "matinee before noon" discount simultaneously. Show your class design.
5. How do you render a seat map for a show in `O(seats)` with correct live availability?
6. Where would you put the lock, and what exactly does it protect? (Preview of Day 37.)
7. How would you add a second payment provider without touching `BookingService`?
8. The catalog is read 1000× more than it's written; inventory is write-contended. How does that difference shape your service boundaries and scaling?

</details>
