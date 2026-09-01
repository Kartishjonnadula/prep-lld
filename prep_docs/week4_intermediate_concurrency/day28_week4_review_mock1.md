# Day 28 — Week 4 Review + Mock Interview #1

> Week 4 · Intermediate + Concurrency
> Two parts: (1) a review quiz consolidating Days 22–27, then (2) a **timed 45-minute mock interview** — "Design a Library Management System" — scored against `MOCK_INTERVIEW_RUBRIC.md`.

---

## Learning Objective

By the end you can:

- Recall and connect Week 4's core ideas: LRU design + thread-safety, State, Strategy, Chain of Responsibility, Observer, and the concurrency primitives.
- Run a **timed** LLD interview end-to-end under the phase clock, not just an untimed design.
- Self-assess against the 12-axis rubric and produce concrete next-practice items.

---

## Part 1 — Review Quiz

Answer from memory first. Solutions are collapsed at the end of Part 1.

### Section A — LRU & Data Structures (Days 22–23)
1. Derive, from the `O(1)` `get`/`put` requirement alone, why you need a hash map **and** a doubly linked list.
2. Why is `get` a *mutation* in an LRU cache? Name the two structures it touches.
3. State the four invariants of the thread-safe cache.
4. Why is a naive reader-writer lock **wrong** for exact LRU? What change makes it valid?
5. Global lock is the bottleneck on 32 cores — give two scaling designs and their costs.

### Section B — Patterns (Days 24–26)
6. Elevator: which axis of change does **State** address, and which does **Strategy** address?
7. Compare FCFS / SCAN / LOOK in one line each.
8. ATM: why State over boolean flags? How many illegal combos does `(card_in, pin_ok, in_txn)` allow?
9. Why is Chain of Responsibility the right tool for cash dispensing? What change does it make cheap?
10. Traffic signal: which axis does **Observer** address, and name three observers beyond the pedestrian signal.
11. Where does the "no two conflicting greens" invariant live, and why not on individual signals?

### Section C — Concurrency (Day 27)
12. Is `x += 1` atomic in CPython? Why doesn't the GIL protect it?
13. `Lock` vs `RLock` — when do you need reentrancy?
14. Why must `cond.wait()` sit inside a `while` loop?
15. Give a two-lock deadlock and its general fix.
16. Threads vs processes for CPU-bound work in Python — which and why?

<details>
<summary><strong>Quiz answers — open after attempting</strong></summary>

1. A hash map gives `O(1)` lookup but no recency order; a list gives order but `O(n)` reorder; only a DLL allows `O(1)` detach/move-to-front, and only *if* the map lets you find the node in `O(1)`. So both are required — map for "where", DLL for "when".
2. On a hit, recency changes → it mutates the DLL (unlink + re-add-front) and reads the map. Reads aren't free.
3. (a) `len(map) ≤ capacity`; (b) map and DLL hold the same node set; (c) DLL is a valid doubly linked list; (d) a present-key `get` promotes atomically with the lookup.
4. `get` mutates the recency list, so it's a writer; treating it as a shared-lock reader reintroduces list corruption. Fix: **approximate LRU** (lazy/sampled reorder) so reads truly don't mutate.
5. **Sharding** (N locks, per-shard LRU, ~N× throughput, cost: LRU no longer global) and **approximate LRU + RW lock** (read concurrency, cost: approximate eviction).
6. State = how *one* elevator behaves over time (IDLE/MOVING/MAINTENANCE); Strategy = *which* elevator serves a request + stop ordering (FCFS/SCAN/LOOK).
7. FCFS: serve in arrival order (simple, poor throughput). SCAN: sweep to the extreme then reverse. LOOK: sweep only to the last stop in a direction then reverse (best average wait).
8. State makes only legal phases/transitions representable. `(card_in, pin_ok, in_txn)` = 8 combos, most illegal (e.g., `pin_ok` without `card_in`).
9. Handlers pass a *remainder* down the chain; each owns one denomination. Adding ₹500 = insert one handler, zero edits elsewhere (Open/Closed).
10. Observer = who reacts when the signal changes. Beyond pedestrian: countdown display, audit logger, camera trigger, emergency-preemption monitor.
11. On the `Intersection` (the coordinator) — only it can serialize "who gets green"; a single signal can't guarantee non-conflict with its neighbors.
12. No — it's LOAD/ADD/STORE; the thread can be preempted between them (GIL is released between bytecodes) → lost update. GIL serializes bytecodes, not multi-step ops.
13. `RLock` when a locked method calls another locked method on the same object (re-entrancy). Otherwise `Lock`.
14. Because multiple waiters can wake and race for the same condition; the predicate must be re-checked after waking (also guards spurious/early wakeups).
15. A locks L1→L2, B locks L2→L1 → cycle. Fix: acquire locks in a global order (e.g., by `id`/id key), or use timeouts.
16. **Processes** (`ProcessPoolExecutor`/`multiprocessing`) — the GIL prevents CPU-bound threads from running Python bytecode in parallel; separate processes have separate GILs.

</details>

---

## Part 2 — Mock Interview #1 (45 minutes, timed)

> **Prompt:** *"Design a Library Management System."*
> Follow the 45-minute phase clock from `MOCK_INTERVIEW_RUBRIC.md`. Set a timer. Work the phases in order. Do **not** open the model solution until you've completed all phases and self-scored.

### Interviewer script (have someone read this, or self-administer)

- **0:00–3:00 Clarification.** Say nothing until you've asked: single branch or multi? Physical books only or e-books/media? Members + limits? Reservations/holds? Fines? Who are the actors (member, librarian, admin)? Search requirements?
- **3:00–8:00 Requirements + Use Cases.** Interviewer expects: register member, add/remove book copies, search catalog, borrow, return, reserve, compute fines. Nail the borrow/return core.
- **Mid-design curveball (introduce ~22:00):** *"Now support multiple physical copies of the same title, and members can place a hold that's fulfilled when a copy is returned."* (Tests Book vs. BookItem separation + a notification/observer.)
- **Challenge (~35:00):** *"Why not just store everything in one `Book` class with a `count`? Why separate `BookItem`?"* and *"Two members try to borrow the last copy at the same time — what happens?"* (concurrency).
- **38:00–43:00 Extensibility:** *"Add e-books (no physical copy limit)."*
- **43:00–45:00 Trade-offs.**

### What a strong candidate produces (checklist you score yourself against)

- Distinguishes **`Book` (title/metadata)** from **`BookItem`/`BookCopy` (a physical, borrowable instance with a barcode + status)**. This is *the* key modeling insight.
- `Member` with a **borrowing limit** and a list of current loans; `Librarian`/`Admin` as actors.
- A **`Loan`/`BorrowRecord`** entity (who, which item, due date) — not a boolean on the book.
- **`Catalog`/search** as a separate responsibility (Strategy for search-by-title/author/subject).
- **Holds/reservations** with an **Observer**: when a `BookItem` is returned, notify the next member in the hold queue.
- **Fine calculation** as a **Strategy** (flat/day, tiered, grace period) — swappable.
- **Concurrency:** borrowing the last copy is a check-then-act on `BookItem.status` → guard with a lock (or atomic status transition `AVAILABLE → LOANED`). The invariant lives on the `BookItem`, not the `Book`.

<details>
<summary><strong>SOLUTION — model design (open only after your 45 minutes)</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Book {
        +isbn: str
        +title: str
        +authors: list~str~
        +subject: str
    }
    class BookItem {
        +barcode: str
        +status: ItemStatus
        -lock: Lock
        +try_checkout() bool
        +checkin()
    }
    class ItemStatus {
        <<enum>>
        AVAILABLE
        LOANED
        RESERVED
    }
    class Member {
        +id: str
        +max_loans: int
        +current_loans: list~Loan~
        +can_borrow() bool
    }
    class Loan {
        +item: BookItem
        +member: Member
        +due_date: date
        +returned_on: Optional~date~
    }
    class HoldQueue {
        -queue: deque~Member~
        +add(member)
        +next() Optional~Member~
    }
    class FineStrategy {
        <<interface>>
        +compute(loan, today) int
    }
    class PerDayFine
    class Catalog {
        +search(criteria) list~Book~
        +items_for(isbn) list~BookItem~
    }
    class Library {
        -catalog: Catalog
        -fine_strategy: FineStrategy
        +borrow(member, barcode)
        +return_item(barcode)
        +place_hold(member, isbn)
    }
    class HoldObserver {
        <<interface>>
        +on_available(item, member)
    }
    Book "1" *-- "many" BookItem
    BookItem o-- ItemStatus
    Member "1" o-- "many" Loan
    Loan --> BookItem
    Loan --> Member
    Library o-- Catalog
    Library o-- FineStrategy
    Library o-- "many" HoldQueue
    FineStrategy <|.. PerDayFine
    HoldObserver <|.. Member
```

### Interaction Modeling (Mermaid sequence) — borrow the last copy (concurrent)

```mermaid
sequenceDiagram
    participant M1 as Member A
    participant M2 as Member B
    participant L as Library
    participant BI as BookItem (last copy)

    M1->>L: borrow(barcode X)
    M2->>L: borrow(barcode X)
    L->>BI: try_checkout()  %% A, under item lock
    BI-->>L: True (AVAILABLE->LOANED)
    L->>BI: try_checkout()  %% B, under item lock
    BI-->>L: False (already LOANED)
    L-->>M1: Loan created
    L-->>M2: unavailable -> offer hold
```

### Interaction Modeling — return fulfilling a hold (Observer)

```mermaid
sequenceDiagram
    participant M as Returning member
    participant L as Library
    participant BI as BookItem
    participant HQ as HoldQueue
    participant N as Next member (observer)

    M->>L: return_item(barcode)
    L->>BI: checkin() -> AVAILABLE
    L->>HQ: next()
    HQ-->>L: Member N
    L->>BI: reserve for N -> RESERVED
    L->>N: on_available(item)  %% Observer notification
```

### Design Decisions
1. **`Book` vs `BookItem`** — metadata vs. borrowable instance. The status/lock lives on `BookItem`; borrowing is a per-item state transition. This is the make-or-break modeling decision.
2. **`Loan` as a first-class entity**, not a flag — carries due date, member, and history (enables fines and audit).
3. **`FineStrategy` (Strategy)** — fine policy swappable without touching return logic.
4. **`HoldQueue` + `HoldObserver` (Observer)** — on check-in, the next waiting member is notified; `Library` doesn't hardcode notification channels.
5. **Search as a separate `Catalog`** responsibility (SRP), extensible to multiple search strategies.
6. **Concurrency invariant:** a `BookItem` is loaned to at most one member. `try_checkout()` does an atomic `AVAILABLE → LOANED` under the item lock → the "last copy" race is closed at the item, not the title.

### Key Python (core flows)

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import List, Optional, Dict
import threading


class ItemStatus(Enum):
    AVAILABLE = "AVAILABLE"
    LOANED = "LOANED"
    RESERVED = "RESERVED"


@dataclass
class Book:
    isbn: str
    title: str
    authors: List[str] = field(default_factory=list)


class BookItem:
    def __init__(self, barcode: str, book: Book) -> None:
        self.barcode = barcode
        self.book = book
        self._status = ItemStatus.AVAILABLE
        self._lock = threading.Lock()

    def try_checkout(self) -> bool:
        with self._lock:                       # atomic check-then-act
            if self._status != ItemStatus.AVAILABLE:
                return False
            self._status = ItemStatus.LOANED
            return True

    def checkin(self) -> None:
        with self._lock:
            self._status = ItemStatus.AVAILABLE

    @property
    def status(self) -> ItemStatus:
        with self._lock:
            return self._status


@dataclass
class Loan:
    item: BookItem
    member: "Member"
    due_date: date
    returned_on: Optional[date] = None


class FineStrategy(ABC):
    @abstractmethod
    def compute(self, loan: Loan, today: date) -> int: ...


class PerDayFine(FineStrategy):
    def __init__(self, per_day: int = 2, grace: int = 0) -> None:
        self._per_day, self._grace = per_day, grace
    def compute(self, loan: Loan, today: date) -> int:
        end = loan.returned_on or today
        overdue = (end - loan.due_date).days - self._grace
        return max(0, overdue) * self._per_day


class Member:
    def __init__(self, member_id: str, max_loans: int = 5) -> None:
        self.id = member_id
        self.max_loans = max_loans
        self.loans: List[Loan] = []
    def can_borrow(self) -> bool:
        active = [l for l in self.loans if l.returned_on is None]
        return len(active) < self.max_loans
    def on_available(self, item: BookItem) -> None:      # Observer hook
        pass  # notify member (email/push) — decoupled from Library


class Library:
    def __init__(self, fine_strategy: FineStrategy, loan_days: int = 14) -> None:
        self._items: Dict[str, BookItem] = {}
        self._holds: Dict[str, List[Member]] = {}
        self._fine = fine_strategy
        self._loan_days = loan_days

    def add_item(self, item: BookItem) -> None:
        self._items[item.barcode] = item

    def borrow(self, member: Member, barcode: str) -> Optional[Loan]:
        item = self._items[barcode]
        if not member.can_borrow():
            raise RuntimeError("loan limit reached")
        if not item.try_checkout():             # closes the last-copy race
            self._holds.setdefault(item.book.isbn, []).append(member)
            return None
        loan = Loan(item, member, date.today() + timedelta(days=self._loan_days))
        member.loans.append(loan)
        return loan

    def return_item(self, barcode: str) -> int:
        item = self._items[barcode]
        item.checkin()
        # fulfill next hold (Observer)
        queue = self._holds.get(item.book.isbn, [])
        if queue:
            nxt = queue.pop(0)
            nxt.on_available(item)
        return 0
```

### Senior Discussion
- **`Book` vs `BookItem`** is the interview's central signal. Storing a `count` on `Book` cannot model *which* copy is out, hold fulfillment, or per-copy condition. Separating them is non-negotiable at senior level.
- **The last-copy race** is the concurrency question: the invariant "one copy → one borrower" lives on `BookItem.try_checkout`, an atomic `AVAILABLE→LOANED`. This is Day 25's "invariant lives where it can be enforced" applied again.
- **Strategy + Observer** appear naturally (fines, holds) — used with restraint, on real axes of change.
- **E-book extension:** an `EBookItem` with `try_checkout` always returning True (no scarcity) — polymorphism means `Library.borrow` doesn't change. Good extensibility answer.

### Refactoring Exercise
1. Add e-books via polymorphic `BookItem` subtypes; prove `borrow` is unchanged.
2. Add a second `FineStrategy` (tiered) and swap it in a test.
3. Make hold notification a real Observer list (email + push) with zero `Library` edits.
4. Concurrent test: 10 members race for the last copy; assert exactly one loan is created.

</details>

### Scoring Template (fill after your mock)

Score each 1–10 per `MOCK_INTERVIEW_RUBRIC.md`:

| Axis | Score /10 | Notes |
|---|---|---|
| Requirements Understanding | | Did you ask about copies/holds/fines before designing? |
| Object Modeling | | Did you separate `Book` from `BookItem`? |
| Responsibilities | | Loan/Catalog/Fine each own their concern? |
| Abstraction | | Interfaces for Fine/Search/Observer? |
| SOLID Adherence | | SRP on Catalog; OCP on strategies |
| Patterns (usage + restraint) | | Strategy + Observer justified, not forced? |
| Interaction Design | | Borrow + return-with-hold sequences correct? |
| Python Implementation | | dataclass/Enum/ABC/type hints used well? |
| Concurrency Awareness | | Did you catch the last-copy race and locate the invariant? |
| Extensibility | | E-book added with minimal change? |
| Communication | | Did you narrate trade-offs under the clock? |
| Senior-Level Signal | | Overall independence + defense of decisions |

**Overall: ___ / 10**

### Post-Mock Feedback (write it yourself)
- **What you did well:**
- **What was weak:**
- **What an interviewer would worry about:**
- **How to improve:**
- **One thing to practice next:**

---

## Week 4 Wrap-Up

You now have: LRU design + a correct thread-safe version, three State-pattern systems (elevator, ATM, traffic signal), Strategy (scheduling, fines), Chain of Responsibility (cash), Observer (pedestrian/holds), and the full concurrency-primitive toolkit. The recurring senior theme across every problem: **invariants live at the level that can enforce them, and locks protect exactly those invariants — no more, no less.** Carry that into Week 5.
