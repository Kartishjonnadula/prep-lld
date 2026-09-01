# Day 12 — Parking Lot: The Design Phase (No Code)

> Week 2 · Day 12 · Estimated 90–120 min
> Prereq: All of Week 1–2 so far. This is your first FULL LLD pipeline run. **We write no implementation code today.** Design is the skill; coding is the easy part that follows.
> You already have `../parking_lot.py`. We deliberately design *from scratch* first, then critique that file on Day 13.

---

## Learning Objective

By the end of this lesson you will be able to:

- Take a **deliberately vague** prompt ("Design a parking lot") and drive it to a crisp, bounded problem through *requirement clarification*.
- Execute the design pipeline: **Requirements → Use Cases → Entities → Responsibilities → Relationships → Interfaces → Class Diagram → Sequence Diagram**.
- Identify where a design pattern is *justified* (and resist naming patterns before the pain appears).
- Produce artifacts (diagrams + interface signatures) that you could hand to someone else to implement.

---

## Mental Model

> **The interviewer's vague prompt is not a spec — it's an invitation to demonstrate that you turn ambiguity into scope. The candidate who starts coding immediately has already failed the most important test.**

Think of yourself as a product-minded engineer at a whiteboard. "Design a parking lot" is a *conversation opener*. Your job for the first 10 minutes is to shrink the infinite problem to a finite one by asking sharp questions and stating explicit assumptions. Only then do entities and relationships fall out almost mechanically.

The pipeline is a **funnel**: fuzzy requirements at the top, concrete class + sequence diagrams at the bottom. Each stage constrains the next. Skip a stage and you'll thrash later.

---

## Why This Matters

**In interviews.** Parking Lot is the single most common LLD interview problem on earth. It's a rite of passage. But its real purpose is to test *process*: can you clarify scope, enumerate use cases, choose entities, assign responsibilities, and defend relationships — under time pressure, out loud? Interviewers have seen 500 parking lots. What distinguishes a senior is the *disciplined pipeline* and the *quality of clarifying questions*, not knowing "the answer."

**In real systems.** The habit transfers directly. Every feature ticket is a vague parking-lot prompt in disguise. The engineers who ship maintainable systems are the ones who clarify scope and model entities before touching a keyboard. This lesson is deliberately code-free to force that muscle.

**Why design-first, enforced.** If we let you code now, you'd anchor on implementation details (dicts vs classes, which loop) and never build the modeling reflex. Design today; implement Day 13. The separation is the pedagogy.

---

## Concept — running the pipeline

### Stage 0: Clarify the vague prompt

The prompt is just: **"Design a parking lot."** Before anything else, ask questions. Categorize them:

**Scope / scale**
- Single lot or multiple? Multiple floors? How many spots (10 or 10,000 — affects data structures)?
- Indoor/outdoor, single entry/exit or many gates?

**Vehicles & spots**
- What vehicle types? (motorcycle, car, truck/bus, EV?) Do spot sizes differ per vehicle?
- Can a small vehicle use a large spot? (allocation policy)
- Handicapped / EV-charging / reserved spots?

**Core operations**
- Entry: assign a spot + issue a ticket. Exit: compute fee + free the spot.
- Do we need spot *search* (find nearest), or first-available is fine?

**Pricing**
- Flat rate? Hourly? Per-vehicle-type? Free first 30 min? This is where variability lives — flag it.

**Payment**
- Cash / card / app? Pay-on-exit or pre-paid? Is payment in scope or stubbed?

**Non-functional**
- Concurrency: multiple gates assigning spots simultaneously? (huge — drives locking on Day 13)
- Persistence? Availability display? Reservation?

**State your assumptions explicitly.** For this lesson we bound it:

> **Bounded scope (our assumptions):** One parking lot, multiple floors. Vehicle types: MOTORCYCLE, CAR, TRUCK. Spots are typed; a vehicle fits a spot if the spot's allowed types include it (first-available allocation, no size upgrades for now). One logical entry and exit flow (but *concurrency-safe*, since real lots have multiple gates). Pricing is **variable** (flat and hourly both required → design for change). Payment is modeled as a step but kept thin. Persistence out of scope (in-memory). Availability query required.

Notice: naming what's *out* of scope is as important as what's in.

### Stage 1: Use Cases

From the bounded scope, enumerate actor-goal use cases:

1. **Driver parks a vehicle** → system finds a compatible free spot, marks it occupied, issues a ticket.
2. **Driver exits** → system computes the fee from ticket duration + pricing policy, collects payment, frees the spot, closes the ticket.
3. **Operator/Display queries availability** → counts of free spots (by floor, by vehicle type).
4. (Edge) **Lot is full** → parking request is rejected gracefully.
5. (Edge) **Invalid/duplicate ticket on exit** → rejected.

### Stage 2: Entities (nouns that carry state/identity)

Extract nouns; keep only those with identity or state:

- **Vehicle** (license plate, type)
- **VehicleType** (enum: MOTORCYCLE, CAR, TRUCK)
- **ParkingSpot** (id, allowed types, occupied-by)
- **ParkingFloor** (number, spots) — organizes spots, offers per-floor search
- **ParkingLot** (floors, active tickets) — the top-level coordinator/facade
- **Ticket** (id, vehicle, spot, entry time, exit time, price)
- **PricingStrategy** (behavior, not data — will become an interface)
- **Payment** (amount, method, status) — thin

Reject non-entities: "gate," "driver" (actors, not modeled state unless needed), "space" (=spot).

### Stage 3: Responsibilities (verbs → which entity owns them)

Assign each behavior to exactly one owner (SRP):

| Responsibility | Owner | Rationale |
|---|---|---|
| Know if a spot fits a vehicle | `ParkingSpot.can_fit(vehicle)` | Spot owns its own compatibility & occupancy. |
| Occupy / free a spot | `ParkingSpot.park()/leave()` | State change belongs to the state holder. |
| Find a free spot on a floor | `ParkingFloor.find_spot(vehicle)` | Floor owns its spots. |
| Count availability on a floor | `ParkingFloor.available_count(type)` | Floor knows its spots. |
| Orchestrate park/exit across floors | `ParkingLot.park_vehicle()/leave_vehicle()` | Lot is the coordinator/facade. |
| Compute the fee | `PricingStrategy.calculate_price(ticket)` | Pricing *varies* → isolate it (see patterns). |
| Track a parking session | `Ticket` | Holds session data (times, spot, price). |

### Stage 4: Relationships (apply Day 11's toolbox)

- `ParkingLot` **1 composition `*`** `ParkingFloor` — floors don't exist without the lot (destroy lot → floors gone). Composition (`*--`).
- `ParkingFloor` **1 composition `*`** `ParkingSpot` — spots belong to a floor. Composition.
- `ParkingSpot` **0..1 association** `Vehicle` — a spot *references* the vehicle occupying it; the vehicle outlives the spot assignment. Association (`-->`), multiplicity `0..1`.
- `Ticket` **association** `Vehicle` and `ParkingSpot` — a ticket links them for a session.
- `ParkingLot` **association** `PricingStrategy` — injected, held as a field (DIP). Concrete strategy realizes the interface.
- `PricingStrategy` ← realized by `FlatRatePricing`, `HourlyPricing`.

### Stage 5: Interfaces (signatures only — no bodies)

```
VehicleType(Enum): MOTORCYCLE | CAR | TRUCK

Vehicle:
    license_plate: str
    vehicle_type: VehicleType

ParkingSpot:
    can_fit(vehicle: Vehicle) -> bool
    park(vehicle: Vehicle) -> None
    leave() -> None
    is_free() -> bool

ParkingFloor:
    find_spot(vehicle: Vehicle) -> ParkingSpot | None
    available_count(vehicle_type: VehicleType) -> int

PricingStrategy (interface):
    calculate_price(ticket: Ticket) -> float

Ticket:
    ticket_id: str
    vehicle: Vehicle
    spot: ParkingSpot
    entry_time: datetime
    exit_time: datetime | None
    price: float

ParkingLot:
    park_vehicle(vehicle: Vehicle) -> Ticket | None      # None if full
    leave_vehicle(ticket_id: str) -> float | None        # fee, or None if bad ticket
    get_availability() -> dict[int, dict[VehicleType, int]]
```

### Stage 6: Where is a pattern *justified*?

**Do not name patterns yet — find the pain first.**

- **Pricing varies** (flat, hourly, per-type, promotional…) and the *rest of the system shouldn't change* when a new pricing scheme appears. That's a family of interchangeable algorithms selected at runtime → **Strategy** is justified. We'll formalize it Day 13. (Note: we're *identifying the need*, not memorizing the pattern.)
- **`ParkingLot` as the single entry point** hiding floor/spot complexity from callers → it plays a **Facade** role. Emerges naturally; no need to force it.
- **Singleton?** The existing file makes `ParkingLot` a singleton via `__new__`. Is that justified? *Flag it as a question for Day 13* — singletons are often a smell (global state, hard to test). We'll critique it.

We stop here. Strategy is the only pattern with clear, present pain.

---

## Guided Reasoning — answer these before opening the solution

Work in `exercises/day12_parking_design.md` or in chat. **No code.**

1. **Clarifying questions.** Write the 8–10 questions you'd ask the interviewer, grouped by category. Which single answer most changes your data structures? Which most changes your concurrency design?

2. **Allocation policy.** Should a CAR be allowed to take a TRUCK spot when car spots are full? Design both policies. How would you make this pluggable *without* rewriting `find_spot`? (This hints at another Strategy.)

3. **Entities.** From the bounded scope, list your entities. Defend including or excluding: `Gate`, `Driver`, `Payment`, `DisplayBoard`.

4. **Responsibilities.** Who computes the fee — `Ticket`, `ParkingLot`, or something else? Argue it via SRP. Who owns "find a spot"?

5. **Relationships.** For each pair below, pick composition / aggregation / association / dependency and justify by *lifecycle*: (Lot, Floor), (Floor, Spot), (Spot, Vehicle), (Lot, PricingStrategy), (Ticket, Spot).

6. **Interfaces.** Should `park_vehicle` return a `Ticket | None`, raise an exception when full, or return a `Result` object? Argue the trade-offs (this is a real API-design decision).

7. **Pattern justification.** Name the *one* pattern you're confident is justified and articulate the pain it solves in one sentence. For every *other* pattern you're tempted by (Singleton, Factory, Observer for the display board), state whether the pain is real yet or speculative.

8. **Sequence.** Sketch the "park a vehicle" and "exit" sequence diagrams. Where can two concurrent gates collide? (Mark it — Day 13 fixes it.)

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Diagram

```mermaid
classDiagram
    class VehicleType {
        <<enumeration>>
        MOTORCYCLE
        CAR
        TRUCK
    }
    class Vehicle {
        +license_plate: str
        +vehicle_type: VehicleType
    }
    class ParkingSpot {
        +spot_id: str
        +allowed_types: list~VehicleType~
        -occupied_by: Vehicle
        +can_fit(vehicle) bool
        +park(vehicle) None
        +leave() None
        +is_free() bool
    }
    class ParkingFloor {
        +floor_number: int
        +find_spot(vehicle) ParkingSpot
        +available_count(type) int
    }
    class ParkingLot {
        +park_vehicle(vehicle) Ticket
        +leave_vehicle(ticket_id) float
        +get_availability() dict
    }
    class Ticket {
        +ticket_id: str
        +entry_time: datetime
        +exit_time: datetime
        +price: float
    }
    class PricingStrategy {
        <<interface>>
        +calculate_price(ticket) float
    }
    class FlatRatePricing {
        +calculate_price(ticket) float
    }
    class HourlyPricing {
        +calculate_price(ticket) float
    }

    ParkingLot "1" *-- "1..*" ParkingFloor : composition
    ParkingFloor "1" *-- "1..*" ParkingSpot : composition
    ParkingSpot "0..1" --> "1" Vehicle : occupied by
    Ticket --> Vehicle
    Ticket --> ParkingSpot
    ParkingLot --> PricingStrategy : injected
    ParkingLot "1" o-- "*" Ticket : active tickets
    PricingStrategy <|.. FlatRatePricing
    PricingStrategy <|.. HourlyPricing
```

### Sequence Diagram — park a vehicle

```mermaid
sequenceDiagram
    actor Driver
    participant Lot as ParkingLot
    participant Floor as ParkingFloor
    participant Spot as ParkingSpot

    Driver->>Lot: park_vehicle(vehicle)
    activate Lot
    loop over floors until a spot is found
        Lot->>Floor: find_spot(vehicle)
        Floor->>Spot: can_fit(vehicle)
        Spot-->>Floor: true/false
        Floor-->>Lot: spot | None
    end
    alt spot found
        Lot->>Spot: park(vehicle)
        Note over Lot,Spot: ⚠ RACE: two gates can find_spot() the<br/>SAME free spot before either park()s it.<br/>(Day 13: guard with a lock)
        Lot->>Lot: create Ticket, store in active_tickets
        Lot-->>Driver: ticket
    else lot full
        Lot-->>Driver: None (rejected)
    end
    deactivate Lot
```

### Sequence Diagram — exit

```mermaid
sequenceDiagram
    actor Driver
    participant Lot as ParkingLot
    participant Ticket
    participant Calc as PricingStrategy
    participant Spot as ParkingSpot

    Driver->>Lot: leave_vehicle(ticket_id)
    activate Lot
    Lot->>Ticket: lookup active ticket
    alt valid ticket
        Ticket-->>Lot: ticket
        Lot->>Ticket: set exit_time = now
        Lot->>Calc: calculate_price(ticket)
        Calc-->>Lot: fee
        Lot->>Spot: leave()
        Lot->>Lot: remove from active_tickets
        Lot-->>Driver: fee
    else invalid/duplicate ticket
        Lot-->>Driver: None (rejected)
    end
    deactivate Lot
```

### Design Decisions

**Answers to the guided questions.**

- **Q1 — clarifying questions.** The full grouped list is in the Concept section. The single answer that most changes **data structures** is *scale* (10 vs 10,000+ spots → do we need indexes/maps by type per floor, or is a linear scan fine?). The one that most changes **concurrency** is *multiple gates/entries* — if yes, spot allocation is a shared-resource contention problem needing locks (Day 13).

- **Q2 — allocation policy.** "First fit, exact type" vs "best fit with upgrades (a car may take a truck spot if car spots are full)." Make it pluggable by extracting an `AllocationStrategy` interface with `select_spot(floors, vehicle) -> Spot | None`, injected into `ParkingLot`. Then `find_spot` logic becomes swappable without touching the lot. This is a *second* legitimate Strategy — but only introduce it if the requirement (upgrades) is real. Flag it, don't force it.

- **Q3 — entities.** Include: Vehicle, VehicleType, ParkingSpot, ParkingFloor, ParkingLot, Ticket, PricingStrategy. *Payment*: include as a thin concept (amount/method/status) if payment is in scope; otherwise fold the fee into `leave_vehicle`'s return. *Gate*: model only if you need multiple physical entry points with their own state; otherwise it's an actor, not an entity. *Driver*: an actor, not modeled unless you track membership/accounts. *DisplayBoard*: only if real-time availability push is required (then consider Observer — but that's speculative here).

- **Q4 — responsibilities.** The **fee is computed by `PricingStrategy`**, invoked by `ParkingLot` at exit. Not by `Ticket` (a ticket is a data record; making it compute price couples it to pricing rules — SRP violation, and it's exactly the bug in the existing file, which hardcodes `HourlyPricing()` inside `Ticket`). "Find a spot" is owned by `ParkingFloor` (it owns its spots); `ParkingLot` orchestrates across floors.

- **Q5 — relationships.** (Lot, Floor): **composition** — floors die with the lot. (Floor, Spot): **composition** — spots die with the floor. (Spot, Vehicle): **association `0..1`** — the vehicle outlives the occupancy; the spot merely references it. (Lot, PricingStrategy): **association** (injected field) per DIP. (Ticket, Spot): **association** — the ticket references the spot for the session.

- **Q6 — API design for `park_vehicle`.** Three options: (a) `Ticket | None` — simple, but `None` is a weak signal (why did it fail? full? invalid vehicle?). (b) raise `LotFullError` — explicit, forces caller to handle, good when "full" is exceptional; but exceptions for expected control flow can be debatable. (c) a `Result`/`ParkResult` object carrying success + reason — most expressive, best for APIs with multiple failure modes, at the cost of ceremony. **Recommendation:** for an interview, `Ticket | None` is acceptable if you *state* the limitation; for production, prefer a typed exception or `Result` so failure reasons are explicit. There's no single right answer — articulating the trade-off is the point.

- **Q7 — patterns.** **Justified now: Strategy for pricing** — "pricing rules vary independently and new ones must be addable without changing the lot." That's the one with present pain. **Speculative:** *Singleton* (the existing file uses it — global state, hurts testability; usually a smell, defer/critique on Day 13), *Factory* (only if spot/lot construction gets complex — not yet), *Observer* (only if a live display board must be pushed updates — not in scope), *AllocationStrategy* (only if upgrades/best-fit are required). Name only Strategy with confidence.

- **Q8 — the race.** In "park," two gates can both call `find_spot` and receive the *same* free spot before either calls `park`, double-booking it. Marked on the diagram. Day 13 fixes it by making "find + occupy" atomic under a lock.

### Senior-Level Discussion

1. **Where does the design bend if scale jumps to 100k spots across 50 lots?** (Per-type free-lists/indexes instead of linear scans; per-floor or per-region locks instead of one global lock; possibly a reservation subsystem.)
2. **Is `ParkingLot` a Facade, and is that good or a god-object risk?** (It's a legitimate coordinator/facade; the risk is it accreting pricing/payment/allocation logic. Keep those injected/extracted.)
3. **How do you keep `Ticket` a pure data record?** (No pricing logic inside it; pricing is injected/applied externally at exit.)
4. **What breaks first under concurrency, and what's the minimal fix vs the scalable fix?** (Double-booking; minimal = one lock around allocation; scalable = finer-grained per-spot/per-floor locking or atomic compare-and-set.)
5. **When would you introduce `AllocationStrategy` and `PaymentProcessor` interfaces?** (When their behavior must vary — upgrades policy, multiple payment methods. Not before.)

### Refactoring Exercise (design-level, no code)

Re-scope the design for this *changed* requirement set and update your diagrams (not code):

> Now there are **multiple lots** in a city, each with **reserved/EV/handicap** spot categories, **best-fit allocation with upgrades**, **membership-based pricing** (members get discounts), and a **real-time availability display** at each entrance.

**Task:** (a) Which new entities appear? (b) Which behaviors now clearly justify Strategy (pricing, allocation) and which justify Observer (display)? (c) Redraw the class diagram with the new relationships and multiplicities. (d) Which existing responsibilities move, and to where, to keep cohesion high? (e) What new concurrency contention appears with reservations?

### Interview Questions

1. "Design a parking lot." — Drive the full pipeline out loud, starting with clarifying questions.
2. What clarifying questions change your data structures the most? Your concurrency the most?
3. Who computes the parking fee, and why not the Ticket?
4. Composition vs aggregation for (Lot→Floor) and (Spot→Vehicle) — justify each.
5. Which pattern is justified here and what pain does it solve? Which patterns would you *avoid* introducing and why?
6. Where's the concurrency race in "park a vehicle"?
7. Would you make `ParkingLot` a singleton? Defend your answer.

</details>

---

### Definition of Done (Day 12)

- [ ] You produced clarifying questions and an explicit *bounded scope* with assumptions.
- [ ] You have use cases, entities, responsibilities, relationships, interface signatures, a class diagram, and two sequence diagrams — **no implementation code**.
- [ ] You justified exactly one pattern (Strategy) by its present pain and deferred the rest.
- [ ] You marked the concurrency race for Day 13.

**Next:** Day 13 — we implement this design in Python, formalize the Strategy pattern, make spot allocation thread-safe, write tests, and critique the existing `../parking_lot.py`.
