# Day 24 — Elevator System: Full LLD

> Week 4 · Intermediate + Concurrency
> Full design pipeline from vague requirements → Python. We also critique your existing `elevatory_system.py`.

---

## Learning Objective

By the end you can:

- Run the **full LLD pipeline** on a genuinely ambiguous prompt ("design an elevator system").
- Separate **two decisions** interviewers conflate: *which* elevator serves a request (scheduling **Strategy**) and *how* one elevator behaves (**State** pattern).
- Model `Direction`, `Request`, `Door`, `Elevator`, `ElevatorController` with crisp responsibilities.
- Compare **FCFS vs. SCAN vs. LOOK** scheduling and defend a choice.
- Identify the concurrency in a request queue and elevator step loop, and where locks belong.
- Critique real code (`elevatory_system.py`) against these principles.

---

## Mental Model

An elevator system is a **dispatcher over a fleet of state machines**.

- Each **elevator is a state machine**: `IDLE → MOVING_UP/DOWN → (doors) → IDLE`, plus `MAINTENANCE`. Its transitions are driven by a "tick" (time step) and by the set of floors it still must visit.
- The **controller is a dispatcher**: requests arrive (hall calls with a direction, car calls with a target floor), and it decides *which* elevator should serve each. That decision is a **policy** — swappable (nearest, least-loaded, SCAN-aware).

Two axes, two patterns:
- *Per-elevator behavior* varies by mode → **State pattern**.
- *Fleet-level assignment* varies by policy → **Strategy pattern**.

Keeping these apart is the senior move. Juniors write one giant `if state == ... and direction == ...` block that fuses both and can't be extended.

---

## Why This Matters

- Elevator is a **top-5 LLD interview question**. It's chosen precisely because it tempts candidates into a procedural mega-`if`. Demonstrating the State/Strategy split is a clear hire signal.
- It's the cleanest problem where **State and Strategy coexist** without conflict — great for showing you know *which pattern solves which axis of change*.
- The scheduling discussion (FCFS/SCAN/LOOK) mirrors **OS disk scheduling** — showing that LLD patterns echo systems fundamentals.
- Multiple elevators + a shared request queue is a natural, non-contrived **concurrency** scenario.

---

## Concept

### Step 1 — Requirements clarification (the prompt is vague on purpose)

Ask these before designing:
- **Building shape:** how many floors? Basements (negative floors)? Sky lobby?
- **Fleet:** one elevator or many? Do they coordinate?
- **Request types:** *hall call* (button on a floor, has a direction) vs. *car call* (button inside the car, has a target floor). These are different!
- **Scheduling goal:** minimize wait time, minimize travel, fairness, energy?
- **Capacity:** weight/person limits? Overload behavior?
- **Special modes:** maintenance, fire/emergency (recall to ground), VIP/express?
- **Doors:** timing, obstruction sensor, open/close events?
- **Scope for the interview:** we'll assume N elevators, M floors (incl. basements), hall + car calls, pluggable scheduling, IDLE/MOVING/MAINTENANCE, door timing, single-process simulation with a tick loop.

### Step 2 — Use cases

- Passenger presses UP on floor 3 → controller assigns an elevator → it arrives → doors open → passenger enters, presses 9 (car call) → elevator moves to 9 → doors open.
- Two hall calls on the way get batched (SCAN/LOOK) rather than serviced one-round-trip each.
- An elevator goes to MAINTENANCE → controller stops assigning to it → in-flight requests reassigned.

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `Direction` (Enum) | `UP / DOWN / IDLE` |
| `Request` | A hall or car call: source floor, optional target, direction |
| `Door` | Open/close state + timing; obstruction handling |
| `ElevatorState` (State pattern) | Behavior for `IDLE / MOVING_UP / MOVING_DOWN / MAINTENANCE`; drives `step()` |
| `Elevator` | Holds current floor, direction, door, pending stops; delegates `step()` to state |
| `SchedulingStrategy` | *Which* elevator + *what order* of stops (FCFS/SCAN/LOOK) |
| `ElevatorController` | Owns fleet + request queue; assigns requests via strategy; runs ticks |

### Step 4 — State pattern for the elevator

Each state knows how to `step()` (advance one tick) and how to handle a newly added stop. `IdleState.step` picks a direction if there are pending stops. `MovingUpState.step` moves one floor toward the next stop, opening doors when it arrives. `MaintenanceState` ignores requests. Transitions are returned by the state, not hard-coded in `Elevator`.

### Step 5 — Strategy pattern for scheduling

- **FCFS:** serve requests strictly in arrival order. Simple, fair-ish, terrible throughput (lots of direction reversals).
- **SCAN ("elevator algorithm"):** go all the way to the top servicing every stop in that direction, then reverse to the bottom. Like a disk-head sweep.
- **LOOK:** like SCAN but reverse as soon as there are no further stops in the current direction (don't run to the physical end). Usually best real-world latency.

The strategy also chooses *which* elevator (nearest suitable, least-loaded). Swappable behind `SchedulingStrategy`.

### Step 6 — Concurrency

- Requests arrive from many threads (button presses) → the controller's **request queue is shared state**. Use a thread-safe `queue.Queue` or a `Lock`-guarded structure.
- Each elevator's **pending-stops set** is mutated by the controller (assignment) and read/mutated by the elevator's step loop → guard with a per-elevator `Lock`.
- A dedicated **tick thread** (or one per elevator) advances the simulation. Assignment and stepping must not corrupt the stop set.
- Invariant: a stop assigned to an elevator is eventually served or reassigned; no stop is silently dropped.

---

## Guided Reasoning

Answer before opening the solution.

1. Distinguish a **hall call** from a **car call**. Why does the difference change your `Request` model and your scheduling?
2. Two decisions live in this system: "which elevator" and "how does one elevator behave over time." Which pattern fits each, and why is fusing them a design smell?
3. Draw the elevator state machine. What event triggers `IDLE → MOVING_UP`? What triggers `MOVING_UP → IDLE`?
4. Compare FCFS, SCAN, LOOK on a concrete request set (car at floor 5 going up; pending stops at 2, 8, 3, 10). Order of service for each? Which minimizes total travel?
5. What is the **shared mutable state** across the controller and elevators? Where do the locks go, and what invariant do they protect?
6. If an elevator enters MAINTENANCE mid-trip, what happens to its assigned stops? Whose responsibility is reassignment?
7. How would you add an **express elevator** (skips floors 2–8) with *zero* changes to `Elevator` and `Controller`?
8. Where could a **deadlock** arise if you lock both the controller queue and a per-elevator stop set? How do you avoid it?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Direction {
        <<enum>>
        UP
        DOWN
        IDLE
    }
    class Request {
        +source_floor: int
        +target_floor: Optional~int~
        +direction: Direction
        +is_hall_call() bool
    }
    class Door {
        -is_open: bool
        +open()
        +close()
    }
    class ElevatorState {
        <<interface>>
        +step(elevator) ElevatorState
        +name() str
    }
    class IdleState
    class MovingUpState
    class MovingDownState
    class MaintenanceState
    class Elevator {
        -id: int
        -current_floor: int
        -state: ElevatorState
        -door: Door
        -stops: set~int~
        -lock: RLock
        +add_stop(floor)
        +step()
        +direction() Direction
    }
    class SchedulingStrategy {
        <<interface>>
        +select_elevator(elevators, request) Optional~Elevator~
        +order_stops(elevator) list~int~
    }
    class FCFSStrategy
    class LookStrategy
    class ElevatorController {
        -elevators: list~Elevator~
        -strategy: SchedulingStrategy
        -queue: Queue~Request~
        -lock: Lock
        +submit(request)
        +tick()
        +set_maintenance(elevator_id)
    }
    ElevatorState <|.. IdleState
    ElevatorState <|.. MovingUpState
    ElevatorState <|.. MovingDownState
    ElevatorState <|.. MaintenanceState
    SchedulingStrategy <|.. FCFSStrategy
    SchedulingStrategy <|.. LookStrategy
    Elevator o-- ElevatorState
    Elevator *-- Door
    ElevatorController o-- "many" Elevator
    ElevatorController o-- SchedulingStrategy
    ElevatorController o-- "many" Request
```

### Interaction Modeling (Mermaid sequence)

```mermaid
sequenceDiagram
    participant P as Passenger
    participant C as ElevatorController
    participant S as SchedulingStrategy
    participant E as Elevator
    participant St as ElevatorState

    P->>C: submit(hall call: floor 3, UP)
    C->>S: select_elevator(fleet, request)
    S-->>C: Elevator #2 (nearest, going UP)
    C->>E: add_stop(3)
    loop tick loop
        C->>E: step()
        E->>St: step(self)
        St->>E: move one floor toward next stop
        St-->>E: (arrived) open door, remove stop
        St-->>E: next state (IDLE if no stops)
    end
    P->>E: car call: press 9
    E->>E: add_stop(9)
    Note over E: state transitions IDLE->MOVING_UP->IDLE
```

### Design Decisions

1. **State pattern for the elevator.** `Elevator.step()` delegates to `self._state.step(self)`, which returns the next state. No mode `if`-ladder in `Elevator`.
2. **Strategy pattern for scheduling.** `SchedulingStrategy` owns both *elevator selection* and *stop ordering*. LOOK is the default; FCFS kept for contrast/tests.
3. **`stops` as a `set[int]`** per elevator; the strategy computes the *order* to visit them. Separates "what to visit" (state) from "in what order" (policy).
4. **Per-elevator `RLock`** guards its `stops` + `current_floor`. Controller `Lock` guards fleet-level assignment. **Lock ordering rule:** never hold the elevator lock while acquiring the controller lock — always controller-then-elevator — to prevent deadlock.
5. **`queue.Queue`** for incoming requests → thread-safe producer/consumer between button threads and the controller.
6. **Maintenance reassignment** is the controller's job: on `set_maintenance`, drain that elevator's stops back into the queue for reassignment.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Set
import threading
import queue


class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0


@dataclass
class Request:
    source_floor: int
    direction: Direction = Direction.IDLE
    target_floor: Optional[int] = None      # None => hall call

    def is_hall_call(self) -> bool:
        return self.target_floor is None


class Door:
    def __init__(self) -> None:
        self._open = False
    def open(self) -> None: self._open = True
    def close(self) -> None: self._open = False
    @property
    def is_open(self) -> bool: return self._open


class ElevatorState(ABC):
    @abstractmethod
    def step(self, e: "Elevator") -> "ElevatorState": ...
    @abstractmethod
    def name(self) -> str: ...
    def direction(self) -> Direction: return Direction.IDLE


class IdleState(ElevatorState):
    def name(self) -> str: return "IDLE"
    def step(self, e: "Elevator") -> "ElevatorState":
        if not e.stops:
            return self
        target = min(e.stops)               # simple pick; strategy can override
        if target > e.current_floor:
            return MovingUpState()
        if target < e.current_floor:
            return MovingDownState()
        e.arrive_at(e.current_floor)        # already here
        return self


class _MovingState(ElevatorState):
    _delta: int
    _dir: Direction
    def direction(self) -> Direction: return self._dir
    def step(self, e: "Elevator") -> "ElevatorState":
        if not e.stops:
            return IdleState()
        e.current_floor += self._delta
        if e.current_floor in e.stops:
            e.arrive_at(e.current_floor)
        return self if e.stops else IdleState()


class MovingUpState(_MovingState):
    _delta = 1; _dir = Direction.UP
    def name(self) -> str: return "MOVING_UP"


class MovingDownState(_MovingState):
    _delta = -1; _dir = Direction.DOWN
    def name(self) -> str: return "MOVING_DOWN"


class MaintenanceState(ElevatorState):
    def name(self) -> str: return "MAINTENANCE"
    def step(self, e: "Elevator") -> "ElevatorState":
        return self                          # ignores everything until cleared


class Elevator:
    def __init__(self, elevator_id: int, current_floor: int = 1) -> None:
        self.id = elevator_id
        self.current_floor = current_floor
        self.door = Door()
        self.stops: Set[int] = set()
        self._state: ElevatorState = IdleState()
        self._lock = threading.RLock()

    def add_stop(self, floor: int) -> None:
        with self._lock:
            self.stops.add(floor)

    def arrive_at(self, floor: int) -> None:
        self.door.open()
        self.stops.discard(floor)
        self.door.close()

    def step(self) -> None:
        with self._lock:
            self._state = self._state.step(self)

    def direction(self) -> Direction:
        return self._state.direction()

    def enter_maintenance(self) -> Set[int]:
        with self._lock:
            self._state = MaintenanceState()
            orphaned, self.stops = self.stops, set()
            return orphaned

    @property
    def state_name(self) -> str:
        return self._state.name()


class SchedulingStrategy(ABC):
    @abstractmethod
    def select_elevator(self, elevators: List[Elevator], req: Request) -> Optional[Elevator]: ...


class FCFSStrategy(SchedulingStrategy):
    def select_elevator(self, elevators, req):
        candidates = [e for e in elevators if e.state_name != "MAINTENANCE"]
        return candidates[0] if candidates else None


class LookStrategy(SchedulingStrategy):
    """Prefer an elevator already moving toward the request in the same direction;
    else nearest idle."""
    def select_elevator(self, elevators, req):
        best, best_dist = None, float("inf")
        for e in elevators:
            if e.state_name == "MAINTENANCE":
                continue
            d = e.direction()
            suitable = (
                d == Direction.IDLE
                or (d == req.direction and self._on_the_way(e, req))
            )
            if suitable:
                dist = abs(e.current_floor - req.source_floor)
                if dist < best_dist:
                    best, best_dist = e, dist
        return best

    @staticmethod
    def _on_the_way(e: Elevator, req: Request) -> bool:
        if req.direction == Direction.UP:
            return e.current_floor <= req.source_floor
        return e.current_floor >= req.source_floor


class ElevatorController:
    def __init__(self, elevators: List[Elevator], strategy: SchedulingStrategy) -> None:
        self._elevators = elevators
        self._strategy = strategy
        self._queue: "queue.Queue[Request]" = queue.Queue()
        self._lock = threading.Lock()       # fleet-level assignment lock

    def submit(self, req: Request) -> None:
        self._queue.put(req)

    def _assign_pending(self) -> None:
        while not self._queue.empty():
            req = self._queue.get()
            with self._lock:                # controller lock FIRST (ordering rule)
                elevator = self._strategy.select_elevator(self._elevators, req)
            if elevator is None:
                self._queue.put(req)        # no one free; retry next tick
                return
            floor = req.source_floor if req.is_hall_call() else req.target_floor
            elevator.add_stop(floor)        # acquires elevator lock (never held with controller lock)

    def tick(self) -> None:
        self._assign_pending()
        for e in self._elevators:
            e.step()

    def set_maintenance(self, elevator_id: int) -> None:
        for e in self._elevators:
            if e.id == elevator_id:
                orphaned = e.enter_maintenance()
                for floor in orphaned:      # reassign
                    self.submit(Request(source_floor=floor))
```

### Code Walkthrough

- **`Elevator.step` delegates to the state** and stores whatever state it returns. Adding `EmergencyState` requires zero `Elevator` changes → Open/Closed.
- **`_MovingState`** shares movement logic; `MovingUp`/`Down` differ only by `_delta`/`_dir`. DRY without an `if direction ==` branch.
- **Lock ordering** (`_assign_pending`): acquire the controller lock only around `select_elevator`, release it, *then* call `add_stop` (which takes the elevator lock). We never hold both simultaneously → no deadlock.
- **`enter_maintenance` returns orphaned stops** and the controller re-submits them → the "no stop silently dropped" invariant holds.
- **`queue.Queue`** decouples button-press threads (producers) from the tick thread (consumer).

### Senior Discussion

- **State vs Strategy, said out loud:** "State captures how *one* elevator behaves over time; Strategy captures *fleet* assignment. Different axes of change, different patterns."
- **SCAN vs LOOK:** LOOK reverses as soon as no further same-direction stops remain; SCAN runs to the physical extreme. LOOK usually wins on average wait; SCAN is simpler and more predictable.
- **Fairness vs throughput:** pure SCAN/LOOK can starve a request behind the sweep direction — mention aging/priority as a mitigation.
- **Concurrency invariant:** every submitted request is eventually served or requeued; per-elevator stop sets are mutated only under the elevator lock; the two locks are always taken in a fixed order.
- **Testing:** drive the tick loop deterministically in tests (no real timers) — inject ticks and assert floor sequences.

### Critique of your `elevatory_system.py`

Read alongside the file. What it does **well**:
- ✅ `Direction` as an `Enum` — good.
- ✅ `ElevatorSelectionStrategy` ABC with `NearestElevatorStrategy` — you correctly reached for **Strategy** for elevator selection, and `_is_suitable` already encodes direction-aware matching (the core of LOOK). Strong instinct.
- ✅ `Elevator` holds a `state` object (`IdleState()`) — you're gesturing at the **State pattern**.
- ✅ `up_requests` / `down_requests` as separate sets — this is actually the SCAN/LOOK data model (split by direction). Nice.

What's **weak / needs fixing**:
- ❌ **`ElevatorState` enum AND state objects coexist.** You have both `class ElevatorState(Enum){MOVING, IDLE}` *and* `self.state = IdleState()`. Pick one. The enum-plus-object split means two sources of truth for state → they'll drift. Go all-in on the **State object** pattern (as in the solution) and delete the enum, or keep the enum only as a *label*.
- ❌ **`NearestElevatorStrategy` selects by distance to `request.target_floor`, but suitability checks `target_floor` too** — a hall call has no target yet; you need to distinguish hall vs car calls. Model `Request.is_hall_call()`.
- ❌ **Missing `MAINTENANCE` state** entirely — the prompt requires it, and it's where State earns its keep.
- ❌ **`current_floor_lock` on the elevator but no lock discipline** — you added a lock field but there's no defined ordering vs. any controller lock, and `up_requests`/`down_requests` mutations aren't shown as guarded. Define the invariant and the lock order (controller-then-elevator).
- ❌ **`is_running` flag** suggests an ad-hoc loop; prefer an explicit `step()` driven by the controller's tick so tests are deterministic.
- ❌ **No `ElevatorController` shown** — the dispatcher that owns the queue and assignment loop is the missing centerpiece.

Refactor target: keep your Strategy (it's good), promote your `IdleState()` into a full `ElevatorState` hierarchy with `step()`, delete the redundant enum, add `MaintenanceState`, model hall vs car calls, and introduce an `ElevatorController` with a `queue.Queue` and a defined lock order.

### Refactoring Exercise

1. **Delete the `ElevatorState` enum** from your code; make `step()` fully state-object-driven. Prove `Elevator` has no mode `if`.
2. **Add `MaintenanceState`** + `enter_maintenance()` that returns orphaned stops; wire controller reassignment.
3. **Implement `LookStrategy.order_stops`** so the sweep visits same-direction stops in order before reversing.
4. **Add an express elevator** (skips floors 2–8) as a strategy/state variation with no controller changes.
5. **Write a deterministic tick test:** submit a known request set, tick N times, assert the floor-visit sequence for LOOK vs FCFS differs as expected.

### Interview Questions

1. Hall call vs car call — how does each affect the model and scheduling?
2. Which pattern handles per-elevator behavior and which handles fleet assignment? Why not one big `if`?
3. Draw the state machine; name the transition triggers.
4. FCFS vs SCAN vs LOOK on a given request set — service order and total travel for each?
5. What's shared mutable state, where are the locks, and what's the ordering rule to avoid deadlock?
6. Elevator enters maintenance mid-trip — what happens to its stops?
7. Add an express elevator with zero controller changes — how?
8. How do you make the simulation deterministically testable?

</details>
