# Day 26 — Traffic Signal System: Full LLD

> Week 4 · Intermediate + Concurrency
> Full pipeline. Patterns: **State** (signal phases), **Observer** (pedestrian signals react), plus timer-driven transitions with real threads.

---

## Learning Objective

By the end you can:

- Model traffic-light phases (`GREEN → YELLOW → RED`) as a **State machine** with time-bounded transitions.
- Use the **Observer pattern** so pedestrian signals (and displays, sensors, loggers) react to phase changes without the signal knowing about them.
- Drive transitions with `threading.Timer` and reason about the concurrency hazards timer threads introduce.
- Coordinate multiple signals at an **intersection** so conflicting directions are never green simultaneously (the safety invariant).
- Run the full LLD pipeline and defend the pattern choices.

---

## Mental Model

A traffic signal is a **timed, cyclic state machine that broadcasts its changes**.

- **Cyclic State:** GREEN → YELLOW → RED → GREEN … forever. Each state has a *duration* and a *fixed successor*. This is the State pattern with time-boxing — a `Timer` fires the transition.
- **Broadcast:** when the vehicle signal changes, other things must react — the pedestrian "WALK/DON'T WALK" sign, a countdown display, an audit log, a camera. The signal shouldn't hardcode any of them. **Observer** lets the signal publish "I changed to RED" and let subscribers decide what that means.
- **Intersection coordination:** the dangerous part. Two signals on crossing roads must never both be green. An `Intersection` controller sequences phases so the safety invariant holds — this is a *coordination* concern above the individual signals.

The timer thread is what makes this a genuine concurrency problem: the transition fires on a **background thread**, while the main thread (or another timer) may be reading/mutating the same signal's state.

---

## Why This Matters

- It's the canonical pairing of **State + Observer** — showing you can use two patterns together, each on its own axis (State = my behavior over time; Observer = who I notify).
- **Timer-driven transitions** force you to confront background-thread concurrency that isn't a simple producer/consumer — a good stretch beyond queues and locks.
- The **safety invariant** ("conflicting greens never coexist") is a crisp, testable correctness property — exactly the kind interviewers probe with "what happens if a timer fires late?"
- Observer decoupling is a real-world necessity: pedestrian signals, emergency-vehicle preemption, and traffic-camera triggers are all *added later* without touching the core signal.

---

## Concept

### Step 1 — Requirements clarification

- One signal, or a full intersection (N approaches)? (We'll do an intersection of ≥2 directions.)
- Fixed timing or adaptive (sensor-based)? (Fixed for core; adaptive as extension.)
- Pedestrian signals? Countdown? (Yes — observers.)
- Emergency preemption (ambulance forces green)? (Extension.)
- All-red clearance interval between phases? (Yes — a safety gap.)
- Failure mode: what if a timer fires late or a thread dies → flash red? (Discuss.)

### Step 2 — Use cases

- Signal cycles GREEN(30s) → YELLOW(5s) → RED, automatically, on timers.
- When vehicle signal goes RED, the crossing pedestrian signal goes WALK; when it goes GREEN, pedestrian goes DON'T WALK — via Observer.
- Intersection sequences North-South and East-West so only one axis is green at a time, with an all-red clearance between.

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `SignalColor` (Enum) | RED / YELLOW / GREEN |
| `SignalState` (State) | Duration + successor for a phase; drives the transition |
| `TrafficSignal` | Current state; schedules the next transition; is an Observable |
| `Observer` (Protocol) | `on_signal_change(signal, color)` |
| `PedestrianSignal` | Observer: WALK when vehicle RED, DON'T WALK otherwise |
| `Timer` | `threading.Timer` scheduling the next transition |
| `Intersection` | Owns multiple signals; sequences phases; enforces the safety invariant |

### Step 4 — State pattern

Each `SignalState` knows its `color`, its `duration`, and the `next_state()`. The signal, on entering a state, arms a timer for `duration`; when it fires, it transitions to `next_state()` and notifies observers.

### Step 5 — Observer pattern

`TrafficSignal` maintains a list of observers and calls `on_signal_change` on every transition. `PedestrianSignal`, `CountdownDisplay`, `AuditLogger` all implement the observer interface. The signal is oblivious to who's listening → Open/Closed.

### Step 6 — Concurrency (this is the crux)

- **Timer threads** fire transitions on background threads. The signal's `_state` is **shared mutable state** between the timer callback and any thread reading the color.
- Race: a timer fires and mutates `_state` while `Intersection` reads it to decide the next phase → torn read / stale decision.
- **Invariant (safety):** at an intersection, no two conflicting approaches are GREEN or YELLOW at the same time. There is always an all-RED clearance between handing green from one axis to another.
- **Guard `_state` with a `Lock`.** The transition (read current → compute next → set state → notify) must be atomic. Notification of observers is best done *after* releasing the lock (or with care) to avoid holding the lock across observer callbacks (which could be slow or re-enter).
- **Cancel timers on shutdown / preemption** — a stray timer firing after shutdown is a classic bug. Always keep a handle and `cancel()`.

---

## Guided Reasoning

Answer before opening the solution.

1. Why is State the right pattern for the phase cycle rather than an `if color == GREEN: ...` block? What does "each state knows its successor and duration" buy you?
2. Why Observer for the pedestrian signal instead of the `TrafficSignal` directly flipping the ped sign? List three future observers that justify the decoupling.
3. `threading.Timer` fires the transition on a background thread. Name the shared mutable state and the exact race between a timer callback and a reader of the color.
4. State the intersection **safety invariant** in one sentence. What extra phase must exist between handing green from NS to EW, and why?
5. Should observer notifications happen while holding the signal's lock? Argue the risk of holding it (slow/re-entrant observers) vs. releasing it (observers see a slightly stale color).
6. A timer fires *late* (thread scheduling delay). Could two conflicting signals be green at once? How does the intersection design prevent it regardless of timer jitter?
7. On shutdown you must stop all timers. What bug appears if you forget to `cancel()` outstanding timers?
8. How would you add **emergency-vehicle preemption** (force a chosen approach green) without breaking the safety invariant or rewriting `TrafficSignal`?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class SignalColor {
        <<enum>>
        RED
        YELLOW
        GREEN
    }
    class SignalState {
        <<interface>>
        +color() SignalColor
        +duration() float
        +next_state() SignalState
    }
    class GreenState
    class YellowState
    class RedState
    class Observer {
        <<interface>>
        +on_signal_change(signal, color)
    }
    class TrafficSignal {
        -state: SignalState
        -observers: list~Observer~
        -timer: threading.Timer
        -lock: Lock
        +start()
        +stop()
        +transition()
        +add_observer(o)
        +color() SignalColor
    }
    class PedestrianSignal {
        +on_signal_change(signal, color)
    }
    class CountdownDisplay
    class AuditLogger
    class Intersection {
        -signals: dict~str, TrafficSignal~
        -lock: Lock
        +run_cycle()
        +stop()
    }
    SignalState <|.. GreenState
    SignalState <|.. YellowState
    SignalState <|.. RedState
    Observer <|.. PedestrianSignal
    Observer <|.. CountdownDisplay
    Observer <|.. AuditLogger
    TrafficSignal o-- SignalState
    TrafficSignal o-- "many" Observer
    Intersection o-- "many" TrafficSignal
```

### Interaction Modeling (Mermaid sequence)

```mermaid
sequenceDiagram
    participant T as Timer(thread)
    participant Sig as TrafficSignal
    participant St as SignalState
    participant Ped as PedestrianSignal
    participant Log as AuditLogger

    Note over Sig: state = GREEN, timer armed for 30s
    T->>Sig: transition() (fires after 30s)
    Sig->>Sig: acquire lock
    Sig->>St: next_state() -> YELLOW
    Sig->>Sig: state = YELLOW; arm new timer(5s)
    Sig->>Sig: release lock
    Sig->>Ped: on_signal_change(YELLOW)
    Sig->>Log: on_signal_change(YELLOW)
    Note over Ped: still DON'T WALK (only WALK on RED)
```

### Design Decisions

1. **State objects encode color + duration + successor.** The cycle is data-in-the-states, not a switch. Adding a `FlashingRedState` (fault mode) is a new class, no edits elsewhere.
2. **Observer for reactions.** `TrafficSignal` knows nothing about pedestrians, displays, or logs. Notifications fire *after* releasing the lock so a slow observer can't stall the signal or deadlock via re-entry.
3. **`Lock` around the transition.** `next_state → set → arm timer` is atomic. Readers of `color()` take the same lock for a consistent read.
4. **`Intersection` owns the safety invariant**, not individual signals. It sequences phases with an explicit **all-red clearance**, so timer jitter on one signal can never produce conflicting greens — the intersection only grants the next green after confirming all others are red.
5. **Timers are cancellable and tracked.** `stop()` cancels outstanding timers → no zombie transitions after shutdown.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Dict, Optional, Protocol
import threading


class SignalColor(Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


class SignalState(ABC):
    @abstractmethod
    def color(self) -> SignalColor: ...
    @abstractmethod
    def duration(self) -> float: ...
    @abstractmethod
    def next_state(self) -> "SignalState": ...


class GreenState(SignalState):
    def __init__(self, green=30.0, yellow=5.0, red=30.0):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.GREEN
    def duration(self): return self._g
    def next_state(self): return YellowState(self._g, self._y, self._r)


class YellowState(SignalState):
    def __init__(self, green, yellow, red):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.YELLOW
    def duration(self): return self._y
    def next_state(self): return RedState(self._g, self._y, self._r)


class RedState(SignalState):
    def __init__(self, green, yellow, red):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.RED
    def duration(self): return self._r
    def next_state(self): return GreenState(self._g, self._y, self._r)


class Observer(Protocol):
    def on_signal_change(self, signal: "TrafficSignal", color: SignalColor) -> None: ...


class TrafficSignal:
    def __init__(self, name: str, initial: Optional[SignalState] = None) -> None:
        self.name = name
        self._state: SignalState = initial or RedState(30, 5, 30)
        self._observers: List[Observer] = []
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()
        self._running = False

    def add_observer(self, o: Observer) -> None:
        self._observers.append(o)

    def color(self) -> SignalColor:
        with self._lock:
            return self._state.color()

    def start(self) -> None:
        with self._lock:
            self._running = True
            self._arm_locked()
        self._notify(self.color())

    def _arm_locked(self) -> None:
        """Must hold lock. Schedule the next transition."""
        if not self._running:
            return
        self._timer = threading.Timer(self._state.duration(), self._transition)
        self._timer.daemon = True
        self._timer.start()

    def _transition(self) -> None:
        with self._lock:
            if not self._running:
                return
            self._state = self._state.next_state()
            new_color = self._state.color()
            self._arm_locked()
        self._notify(new_color)             # notify OUTSIDE the lock

    def _notify(self, color: SignalColor) -> None:
        for o in self._observers:
            o.on_signal_change(self, color)

    def set_state(self, state: SignalState) -> None:
        """Used by Intersection for coordinated phase control."""
        with self._lock:
            if self._timer:
                self._timer.cancel()
            self._state = state
            new_color = self._state.color()
        self._notify(new_color)

    def stop(self) -> None:
        with self._lock:
            self._running = False
            if self._timer:
                self._timer.cancel()        # no zombie transitions


class PedestrianSignal:
    def __init__(self, crossing_road: str) -> None:
        self.crossing_road = crossing_road
        self.walk = False
    def on_signal_change(self, signal: TrafficSignal, color: SignalColor) -> None:
        # Pedestrians cross when the vehicle signal is RED.
        self.walk = (color == SignalColor.RED)


class AuditLogger:
    def __init__(self): self.events: List[str] = []
    def on_signal_change(self, signal: TrafficSignal, color: SignalColor) -> None:
        self.events.append(f"{signal.name}->{color.value}")


class Intersection:
    """Owns the safety invariant: no two axes green simultaneously.
    Sequences NS and EW with an all-red clearance."""
    def __init__(self, all_red_clearance: float = 2.0) -> None:
        self._signals: Dict[str, TrafficSignal] = {}
        self._clearance = all_red_clearance
        self._lock = threading.Lock()

    def add_signal(self, axis: str, signal: TrafficSignal) -> None:
        self._signals[axis] = signal

    def grant_green(self, axis: str) -> None:
        """Set target axis green ONLY after forcing all others to red."""
        with self._lock:
            for a, sig in self._signals.items():
                if a != axis:
                    sig.set_state(RedState(30, 5, 30))
            # (In production: wait clearance interval here before granting green)
            self._signals[axis].set_state(GreenState(30, 5, 30))

    def stop(self) -> None:
        for sig in self._signals.values():
            sig.stop()
```

### Code Walkthrough

- **`_transition` acquires the lock, mutates state and re-arms the timer, then notifies observers *after* releasing** — so a slow `on_signal_change` can't stall or deadlock the signal.
- **`_arm_locked` requires the lock** (naming convention: `_locked` = "caller holds the lock") — the timer callback and `start` both use it under the lock.
- **`daemon = True`** so timer threads don't block process exit; `stop()` still cancels them explicitly to avoid a transition firing after shutdown.
- **`Intersection.grant_green`** forces every *other* axis to RED before granting green → the safety invariant holds regardless of individual timer jitter, because the intersection is the single serialization point for "who gets green."
- **`PedestrianSignal.on_signal_change`** encodes the rule "walk iff vehicle RED" — and the signal never had to know a pedestrian existed.

### Senior Discussion

- **State + Observer, on separate axes:** State = "how do I evolve over time"; Observer = "who cares when I change." Using both, cleanly separated, is a strong signal.
- **Don't hold locks across callbacks.** Notifying observers under the lock invites deadlock (observer calls back into the signal) and priority inversion (slow observer stalls transitions). Notify after release.
- **Safety invariant ownership:** individual signals can't guarantee non-conflict — only the `Intersection` can, because it's the coordinator. This is the "invariant lives at the level that can enforce it" principle (same as Account owning balance on Day 25).
- **Timer jitter / lateness:** because the intersection forces all-red before any green, a late timer just delays a phase; it can never create two greens. Correctness doesn't depend on timer precision — only on the serialized grant.
- **Fault mode:** on error, transition all signals to flashing red (a `FlashingRedState`) — fail safe, not fail open.
- **Testing timers:** inject a fake clock / call `_transition` directly in tests instead of sleeping, so tests are deterministic and fast.

### Refactoring Exercise

1. **Add `CountdownDisplay`** observer showing seconds remaining — verify zero changes to `TrafficSignal`.
2. **Add emergency preemption:** `Intersection.preempt(axis)` forces one axis green (others red) and later resumes normal cycling — without breaking the invariant.
3. **Make transitions deterministically testable:** inject a `Scheduler` abstraction so tests advance time manually instead of using real `threading.Timer`.
4. **Add all-red clearance** as a real timed phase (`AllRedState`) between axis handovers and test that the two axes are never simultaneously non-red.
5. **Concurrency test:** run two signals with real timers for a few cycles and assert (via the audit log) the safety invariant was never violated.

### Interview Questions

1. Why State for phases and Observer for pedestrian signals? What axis does each address?
2. Name the shared mutable state and the race introduced by `threading.Timer`.
3. State the intersection safety invariant. Why is an all-red clearance required?
4. Should observers be notified while holding the lock? Trade-offs each way.
5. A timer fires late — can two greens coexist? Why not, given your design?
6. What bug appears if you don't cancel timers on shutdown?
7. Add emergency preemption without breaking safety or editing `TrafficSignal`.
8. How do you test timer-driven code deterministically?

</details>
