# 8-Week LLD/OOD Roadmap

Guiding pipeline (never skipped):

> Requirements → Use Cases → Entities → Responsibilities → Relationships → Interfaces
> → Class Diagram → Interactions → Patterns (only if justified) → Python → Tests
> → Concurrency → Trade-offs

---

## PHASE 1 — FOUNDATIONS (Weeks 1–2)

### Week 1 — Thinking in Objects
- **Objectives:** Stop thinking in functions; think in responsibilities & collaborations.
- **Concepts:** OOP mental model, encapsulation, composition vs inheritance, interfaces/abstractions, SRP, OCP.
- **Problems:** Small guided design drills (not full problems yet).
- **Patterns:** None in isolation — motivation only.
- **Python:** `class`, `@property`, `ABC`/`abstractmethod`, `Protocol`, `Enum`, `dataclass`.
- **Skill target:** Decompose a vague requirement into classes with clear ownership.

### Week 2 — SOLID Complete + First Problems
- **Objectives:** Finish LSP/ISP/DIP; apply full pipeline to a real problem.
- **Concepts:** LSP, ISP, DIP, coupling/cohesion, UML class & sequence diagrams.
- **Problems:** Parking Lot, Tic-Tac-Toe.
- **Patterns:** Strategy emerges naturally (pricing); dependency injection.
- **Python:** Constructor injection, type hints, `typing`.
- **Skill target:** Run the full design-first pipeline end-to-end.

---

## PHASE 1→2 — PATTERNS VIA PROBLEMS (Week 3)

### Week 3 — Patterns Earn Their Place
- **Objectives:** Recognize *when* a pattern helps — and when it doesn't.
- **Concepts:** Strategy, Factory (simple/method), State, Observer — each motivated by pain.
- **Problems:** Deck of Cards, Vending Machine.
- **Patterns:** Strategy, Factory, State, Observer.
- **Python:** Where Python makes a pattern unnecessary (first-class functions vs Strategy).
- **Skill target:** Justify or reject a pattern with trade-offs, not reflex.

---

## PHASE 2 — INTERMEDIATE + CONCURRENCY (Weeks 4–5)

### Week 4 — State, Data Structures, First Concurrency
- **Objectives:** Model state machines; introduce thread-safety reasoning.
- **Concepts:** State pattern deepened, shared state, race conditions, invariants.
- **Problems:** LRU Cache, Elevator, ATM, Traffic Signal.
- **Patterns:** State, Strategy (reuse), Singleton (and its dangers).
- **Python:** `threading`, `Lock`, `RLock`, `Condition`, `OrderedDict`/hand-rolled DLL.
- **Skill target:** Identify shared state, place locks correctly, discuss race conditions.

### Week 5 — Command, Undo/Redo, Complex Interactions
- **Objectives:** Model reversible operations & rich interaction.
- **Concepts:** Command pattern, undo/redo stacks, complex collaboration graphs.
- **Problems:** Text Editor, Chess, Snake & Ladder.
- **Patterns:** Command, Strategy, State, Factory (reuse).
- **Python:** Command objects, memento-ish snapshots, iterators.
- **Skill target:** Design multi-object interactions; trace runtime flow.

---

## PHASE 3 — ADVANCED MULTI-DOMAIN (Weeks 6–7)

### Week 6 — Business Systems, Lifecycle, Concurrency at Scale
- **Objectives:** Coordinate multiple domains with real business rules.
- **Concepts:** Service boundaries, lifecycle management, seat/resource locking, timeouts.
- **Problems:** BookMyShow (critique existing code), Hotel Booking, Meeting Scheduler, Splitwise.
- **Patterns:** Strategy, Observer, State, Factory, Facade.
- **Python:** Optimistic vs pessimistic locking, `Condition`, expiry reasoning.
- **Skill target:** Design a booking-class system with concurrency correctness.

### Week 7 — Real-World Platforms
- **Objectives:** Match/dispatch systems, event-driven design, notifications.
- **Concepts:** Matching algorithms, pub/sub, pluggable channels, extensibility points.
- **Problems:** Ride Sharing, Food Delivery, Chat, Notification System.
- **Patterns:** Observer, Strategy, Factory, Adapter, Chain of Responsibility.
- **Python:** `queue.Queue`, thread pools, adapter interfaces for channels.
- **Skill target:** Design extensible platforms with clear event flow.

---

## PHASE 4 — SYSTEM-LEVEL OOD + MOCKS (Week 8)

### Week 8 — Infrastructure OOD + Timed Interviews
- **Objectives:** Design infrastructure components; perform under 45–60 min timing.
- **Concepts:** Rate-limiting algorithms, pub/sub internals, scheduling, storage abstractions.
- **Problems:** Rate Limiter, Pub/Sub, Task Scheduler, File System, URL Shortener, KV Store, Event Bus.
- **Patterns:** Strategy, Observer, Command, Composite (file system), Proxy.
- **Python:** Token bucket with locks, thread pools, Composite for FS tree.
- **Skill target:** Full autonomous 45-min mock: clarify → model → code → trade-offs, scored.
