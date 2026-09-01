# Day 11 — Coupling & Cohesion + UML Basics

> Week 2 · Day 11 · Estimated 60–90 min
> Prereq: Days 05–10 (SOLID). SOLID is *how* you achieve loose coupling and high cohesion. Today we name those forces directly and learn the diagram vocabulary you'll draw in every interview.

---

## Learning Objective

By the end of this lesson you will be able to:

- Define **coupling** and **cohesion** precisely and place a given design on both spectrums.
- Recognize the concrete *types* of coupling (content, common, control, data) and cohesion (coincidental → functional).
- Read and draw **UML class diagrams**: distinguishing association, aggregation, composition, dependency, and inheritance/realization — and know *when* each is correct.
- Draw **UML sequence diagrams** with lifelines, synchronous/async messages, returns, and activations.
- Use these diagrams as a *thinking tool* during the LLD pipeline (starting Day 12), not decoration.

---

## Mental Model

> **Coupling is how tangled your modules are with each other. Cohesion is how focused each module is within itself. You want components that are loners on the outside and zealots on the inside — minimal ties to others, laser-focused internally.**

Two dials on a mixing board:
- Turn **coupling DOWN**: modules connect through thin, stable interfaces; changing one rarely forces changes in others.
- Turn **cohesion UP**: everything inside a module belongs together and serves one purpose.

The goal state — **loose coupling, high cohesion** — is what every SOLID principle has been quietly steering you toward. SRP raises cohesion. DIP, OCP, ISP lower coupling. LSP keeps the couplings that exist *honest*.

For diagrams, the mental model is: **UML is a shared sketch language, not paperwork.** In an interview you draw a class diagram to *reason about relationships* and a sequence diagram to *reason about a flow over time*. The value is in the thinking, not the notation police.

---

## Why This Matters

**In interviews.** You *will* be asked to draw a class diagram. Getting the relationship arrows right — "is this composition or aggregation? association or dependency?" — signals you understand *lifecycles and ownership*, not just boxes. Mixing them up ("I'll draw inheritance here" when it's really composition) is a tell that you don't think about object lifetimes. Sequence diagrams show you can reason about *interactions and control flow*, which is the second half of every LLD.

**In real systems.** Tight coupling is why "a one-line change" cascades into ten files and a week of regression testing. Low cohesion is why a class called `Utils` or `Manager` becomes a 3000-line junk drawer nobody dares touch. These two metrics predict maintainability better than almost anything else. When you say "this design is hard to change," you almost always mean "it's tightly coupled and/or low-cohesion" — now you can name it precisely.

**As a bridge to the pipeline.** Days 12–14 run the full LLD pipeline where "Relationships → Class Diagram → Sequence Diagram" are explicit steps. Today is the toolbox for those steps.

---

## Concept

### 1. Coupling — the degrees (worst → best)

Coupling measures *how much one module must know about another*. Types, from most harmful to least:

| Type | What it means | Smell |
|---|---|---|
| **Content coupling** (worst) | Module A reaches into B's internals / modifies B's private state. | `b._internal_list.append(...)` from outside B. |
| **Common coupling** | Modules share global mutable state. | Two classes both read/write a global config singleton. |
| **Control coupling** | A passes a flag that controls B's internal logic. | `render(mode="pdf")` where mode switches whole branches. |
| **Stamp coupling** | A passes a whole object when B needs one field. | `charge(order)` when it only uses `order.total`. |
| **Data coupling** (best) | Modules communicate via simple parameters/return values. | `charge(amount: float)`. |

**Loose coupling** = communicate through narrow, stable interfaces with minimal shared assumptions. This is what DIP/ISP buy you.

### 2. Cohesion — the degrees (worst → best)

Cohesion measures *how related the responsibilities inside one module are*:

| Type | What it means |
|---|---|
| **Coincidental** (worst) | Parts grouped arbitrarily (`Utils`, `Helpers`). |
| **Logical** | Parts do similar *kinds* of things, selected by a flag. |
| **Temporal** | Parts run at the same time (e.g., `init()` doing 8 unrelated setups). |
| **Procedural** | Parts sequence together but on different data. |
| **Communicational** | Parts operate on the same data. |
| **Sequential** | Output of one part is input to the next. |
| **Functional** (best) | All parts contribute to one single, well-defined task. |

**High cohesion** = a class does one thing and everything in it serves that thing. This is SRP restated.

### 3. The relationship between them

They move together in practice: **low cohesion tends to force high coupling.** A `UserManager` that handles auth + email + billing (low cohesion) inevitably gets tangled with the auth, mail, and billing subsystems (high coupling). Fix cohesion (split it) and coupling usually drops too. This is why SRP is so foundational.

### 4. UML class diagram — the five relationships

This is the part interviewers watch. Get the semantics right.

| Relationship | Meaning | Lifecycle | Arrow (Mermaid) | Example |
|---|---|---|---|---|
| **Inheritance** ("is-a") | Subtype extends a base *class*. | — | `Base <|-- Derived` | `Car <|-- SportsCar` |
| **Realization** ("implements") | Class implements an *interface*. | — | `Iface <|.. Class` | `Repository <|.. MySQLRepo` |
| **Composition** ("part-of", strong) | Whole *owns* part; part cannot outlive whole. | shared death | `Whole *-- Part` | `House *-- Room` |
| **Aggregation** ("has-a", weak) | Whole references part; part can outlive whole. | independent | `Whole o-- Part` | `Team o-- Player` |
| **Association** ("uses/knows") | Persistent structural link, no ownership. | independent | `A --> B` | `Order --> Customer` |
| **Dependency** ("uses transiently") | A uses B in a method param/local/return only. | transient | `A ..> B` | `OrderService ..> EmailValidator` |

**The composition vs aggregation test (memorize this):** *If I destroy the whole, must the part die too?*
- Yes → **composition** (a `Room` makes no sense without its `House`; delete the house, the rooms are gone).
- No → **aggregation** (a `Player` outlives the `Team`; disband the team, players persist).

**Association vs dependency test:** *Does A hold a reference to B as a field (persistent), or just touch B inside a method (transient)?*
- Field → **association**.
- Method-local/param only → **dependency** (the dashed arrow).

Multiplicity annotations: `1`, `*` (many), `0..1` (optional), `1..*` (one or more), placed near the ends: `ParkingLot "1" *-- "1..*" ParkingFloor`.

### 5. UML sequence diagram — the vocabulary

Models *interaction over time* between objects (lifelines).

- **Lifeline**: a participant, drawn as a vertical dashed line under a box.
- **Synchronous message**: solid arrow `->>` (caller waits).
- **Return / reply**: dashed arrow `-->>`.
- **Async message**: open arrowhead (`-)` in some tools) — sender doesn't wait.
- **Activation bar**: the thin rectangle showing when an object is "busy" executing.
- **Self-message**: an arrow from a lifeline to itself (internal call).
- **Combined fragments**: `alt` (branch), `opt` (optional), `loop` (repeat), `par` (parallel).

Read top-to-bottom = time; left-to-right = participants.

---

## Guided Reasoning — answer these before opening the solution

Work in `exercises/day11_uml.md` or in chat.

**The exercise — system description.** Model this domain as a UML class diagram, choosing the correct relationship type for each link and adding multiplicities:

> A **Library** contains many **Books**. Each **Book** has one **Author** (authors exist independently of any library and may write for many books). A **Member** can borrow multiple **Books**; borrowing creates a **Loan** record linking one member to one book with a due date. The **Library** runs a **FineCalculator** to compute overdue fines — it only calls the calculator's `compute(loan)` method when returning a book. Every **Book** and **Magazine** is a kind of **CatalogItem** (shares `title`, `id`). The **FineCalculator** is an interface; the library uses a concrete `StandardFineCalculator`.

For each pair, decide the relationship and defend it:

1. **Library ↔ Book** — composition, aggregation, or association? If the library is deleted, do the books cease to exist? What's the multiplicity?

2. **Book ↔ Author** — which relationship, and why does "authors exist independently" matter? Multiplicity on each end?

3. **Member ↔ Book (borrowing) and the Loan** — is `Loan` an *association class* / reified relationship? Model it. Why not just a direct `Member → Book` link?

4. **Library ↔ FineCalculator** — association or dependency? The library only *calls* `compute(loan)` during return. Does it hold a `FineCalculator` field? (There's a subtlety — read carefully.)

5. **CatalogItem ↔ Book/Magazine** — inheritance or realization? Is `CatalogItem` a class or interface here?

6. **FineCalculator ↔ StandardFineCalculator** — inheritance or realization? Which arrow?

7. **Now a sequence diagram.** Draw the interaction for "a member returns a book": member → library → find the loan → call fine calculator → mark book available → return the fine amount. Include an `alt` for "on time vs overdue."

8. **Coupling/cohesion check.** In your design, where is coupling tightest? Is `Library` at risk of becoming a low-cohesion "god object"? What would you extract?

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling

```mermaid
classDiagram
    class CatalogItem {
        <<abstract>>
        +id: str
        +title: str
    }
    class Book {
        +isbn: str
    }
    class Magazine {
        +issue: int
    }
    class Author {
        +name: str
    }
    class Library {
        -items: list~CatalogItem~
        +return_book(member, book) float
    }
    class Member {
        +member_id: str
        +name: str
    }
    class Loan {
        +due_date: date
        +returned: bool
    }
    class FineCalculator {
        <<interface>>
        +compute(loan: Loan) float
    }
    class StandardFineCalculator {
        +compute(loan: Loan) float
    }

    CatalogItem <|-- Book
    CatalogItem <|-- Magazine
    FineCalculator <|.. StandardFineCalculator

    Library "1" o-- "*" CatalogItem : catalogs
    Book "*" --> "1" Author : written by
    Loan "*" --> "1" Member : borrower
    Loan "*" --> "1" Book : item
    Member "1" o-- "*" Loan : has loans
    Library ..> FineCalculator : uses (compute)
```

### Interaction Modeling

Return-a-book flow, with the on-time vs overdue branch:

```mermaid
sequenceDiagram
    actor Member
    participant Lib as Library
    participant Loan
    participant Calc as FineCalculator
    participant Book

    Member->>Lib: return_book(member, book)
    activate Lib
    Lib->>Loan: find active loan(member, book)
    Loan-->>Lib: loan
    Lib->>Calc: compute(loan)
    activate Calc
    alt returned on time
        Calc-->>Lib: 0.0
    else overdue
        Calc-->>Lib: fine = days_late * rate
    end
    deactivate Calc
    Lib->>Loan: mark returned
    Lib->>Book: mark available
    Lib-->>Member: fine amount
    deactivate Lib
```

### Design Decisions

**Answers to the guided questions.**

- **Q1 — Library ↔ Book: aggregation (`o--`), `1 .. *`.** Books do *not* cease to exist if the library entity is deleted — a book is a physical/logical thing that can be transferred to another library, sold, or catalogued elsewhere. That independent lifecycle = aggregation, not composition. (If the prompt had said "digital-only books that exist solely as rows owned by this library," you could argue composition. Lifecycle is the deciding question.)

- **Q2 — Book ↔ Author: association (`-->`), `* .. 1` (many books → one author here; authors could be `1..*` in a richer model).** "Authors exist independently" is the tell: an `Author` is not *owned* by a `Book`, and one author writes many books. No ownership → association, not composition/aggregation. It's a structural link (a book holds a reference to its author), so association (solid), not dependency (dashed).

- **Q3 — Member/Book/Loan: reify the relationship as `Loan` (association class).** A direct `Member → Book` "borrows" link can't hold the *attributes of the borrowing* — due date, returned flag, fine. Those belong to the *relationship*, not to member or book. So you promote the relationship to a first-class entity `Loan`, linked `Loan → Member (1)` and `Loan → Book (1)`, with `Member o-- Loan (1..*)`. This is a classic reification and a strong senior move — interviewers love seeing "the relationship has data, so I'll model it as an entity."

- **Q4 — Library ↔ FineCalculator: dependency (`..>`), *unless* it holds it as a field.** The subtlety: the prompt says the library "runs a FineCalculator... only calls `compute(loan)` when returning a book." If the calculator is *injected and stored as a field* (`self._calc: FineCalculator`), that's an **association** (persistent structural link) — and per DIP that's the design I'd actually build. If it's created transiently inside `return_book` and used only locally, it's a **dependency** (dashed). I'd model it as **dependency in the diagram to reflect the transient usage described**, but note that injecting it as a field (association) is the DIP-correct choice. Either answer is defensible *if you state the lifecycle reasoning* — that's what's being tested.

- **Q5 — CatalogItem ↔ Book/Magazine: inheritance (`<|--`).** `CatalogItem` shares *state* (`id`, `title`) and is a base *class* (abstract), so Book/Magazine *extend* it → inheritance. (If `CatalogItem` were a pure behavioral interface with no shared state, it'd be realization. Shared attributes → abstract class → inheritance.)

- **Q6 — FineCalculator ↔ StandardFineCalculator: realization (`<|..`).** `FineCalculator` is explicitly an *interface*; the concrete class *implements* it → realization (dashed hollow-triangle arrow).

- **Q7 — sequence diagram:** as drawn, with the `alt` fragment splitting on-time (0.0) vs overdue (days × rate).

- **Q8 — coupling/cohesion check.** Tightest coupling risk is `Library` — it touches catalog, loans, members, and fines. That's a cohesion smell (it's trending toward a god object: catalog management + lending policy + fine policy all in one). Extract: a `Catalog` (owns items), a `LendingService` (owns loan lifecycle), and keep `FineCalculator` injected (already extracted). That drops `Library` to a thin coordinator, raising cohesion and lowering coupling — exactly the SRP/DIP payoff.

### Notation cheatsheet (Mermaid)

```
Base <|-- Derived     inheritance (is-a, class)
Iface <|.. Class      realization (implements interface)
Whole *-- Part        composition (part dies with whole)
Whole o-- Part        aggregation (part outlives whole)
A --> B               association (persistent reference/field)
A ..> B               dependency (transient use in a method)
"1" *-- "1..*"        multiplicities on the ends
```

Sequence:
```
A->>B    synchronous call        A-->>B   return
A-)B     async message           loop/alt/opt/par  fragments
activate A / deactivate A        activation bars
```

### Senior-Level Discussion

1. **Is aggregation vs composition worth arguing about in an interview?** (It signals lifecycle thinking. Get it right, but don't rat-hole — state your lifecycle reasoning in one sentence and move on.)
2. **When does an association become an entity?** (When the relationship carries data or behavior — reify it, like `Loan`.)
3. **Can you have high cohesion and tight coupling simultaneously?** (Yes — a laser-focused class can still be tightly coupled to concretes. Cohesion and coupling are independent axes; you want high + loose.)
4. **Which is worse to leave un-fixed: one tightly-coupled seam or one low-cohesion class?** (Usually low cohesion, because it *breeds* coupling and resists all future change. Fixing cohesion often fixes coupling for free.)
5. **How much UML should you draw in a 45-minute interview?** (A class diagram with correct relationships and one key sequence diagram for the critical flow. It's a thinking aid; don't gold-plate.)

### Refactoring Exercise

Here's a tightly-coupled, low-cohesion class. Diagnose and redesign.

```python
class OrderManager:
    def __init__(self):
        self.db = MySQLDatabase()               # common/content coupling
    def process(self, order, mode):             # control coupling via mode
        if mode == "online":
            self.send_email(order)
            self.charge_card(order)
        elif mode == "store":
            self.print_receipt(order)
        self.db.conn.execute(f"INSERT ...")     # content coupling: reaches into db.conn
        self.update_inventory(order)
        self.log(order)
    def send_email(self, o): ...
    def charge_card(self, o): ...
    def print_receipt(self, o): ...
    def update_inventory(self, o): ...
    def log(self, o): ...
```

**Task:** (a) Label each coupling type present (content, control, common…) and the cohesion level. (b) Draw the *current* class diagram. (c) Redesign into cohesive collaborators (`PaymentService`, `InventoryService`, `NotificationService`, `OrderRepository`) with DIP injection; eliminate the `mode` control flag (hint: polymorphism/strategy). (d) Draw the *target* class diagram with correct relationship arrows. (e) Draw a sequence diagram for the online-order path.

### Interview Questions

1. Define coupling and cohesion. What's the ideal combination and why?
2. Name three types of coupling from worst to best, with an example of each.
3. Composition vs aggregation — what's the deciding question? Give an example of each.
4. Association vs dependency in a class diagram — how do you tell them apart?
5. When would you model a relationship as its own class? (Association class / reification.)
6. Draw the class diagram for [Library / any given domain], choosing correct relationships. (This exact style of exercise.)
7. Draw a sequence diagram for [some flow], including a branch (`alt`) and a loop.

</details>

---

### Definition of Done (Day 11)

- [ ] You correctly classified every relationship in the library domain and defended the composition/aggregation/association/dependency choices by *lifecycle*.
- [ ] You drew both a class diagram and a sequence diagram (with an `alt` fragment).
- [ ] You can name coupling/cohesion types and connect them back to SOLID.

**Next:** Day 12 — Parking Lot, Design Phase. We run the FULL LLD pipeline (requirements → diagrams) using exactly today's UML toolbox. No code — design only.
