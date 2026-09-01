# DAY 7 — Week 1 Review & Consolidation

> Week 1 · Phase 1 (Foundations) · Prereq: Days 1–6 · Est. 60–75 min

---

## 1. Learning Objective

By the end of today you should be able to apply the week's foundations — object mental
model, encapsulation, responsibility placement, composition vs inheritance, interfaces,
SRP, OCP — to an **unfamiliar** small problem under interview conditions, and critique
flawed code the way an interviewer critiques yours.

This is a **drill day**. Every section asks *you* to produce something first. The solution
block reveals model answers and the reasoning behind them.

---

## 2. Mental Model

Week 1 was one continuous idea seen from six angles:

> **Behavior belongs with the data it needs; abstractions decouple change; each unit has
> one reason to change and grows by extension, not edits.**

Everything else — value objects, DI, Protocols vs ABCs, Strategy/Composite — is machinery
in service of that sentence. Today you prove you can *reach for it* without being told
which tool to use.

---

## 3. Why This Matters in Senior Interviews

Interviews don't announce "this is the OCP question." They hand you a vague domain and
watch which instincts fire. The signal is **transfer**: can you take principles learned on
coffee shops and banks and apply them to a library card system you've never modeled? Today
trains exactly that transfer.

---

## 4. Concept — The Week-1 Checklist

Keep this mental checklist during any design:

1. **Nouns → entities.** What things have state + identity?
2. **Verbs → methods on the owning entity.** Behavior next to its data (tell, don't ask).
3. **Invariants → guarded inside the object.** No public path to an invalid state.
4. **Varying axis → abstraction + composition.** Prefer HAS-A; inherit only for true
   substitutability.
5. **Boundaries → Protocol/ABC.** Depend on abstractions; inject dependencies.
6. **One reason to change per class** (SRP); **extend, don't modify** (OCP).

---

## 5. Guided Reasoning — YOUR TURN (the full drill)

Do these in order. Write answers in `exercises/day07_review.md` or reply in chat. **Attempt
everything before opening the solution.**

### 5.1 Concept Quiz (10 questions)

1. Give the sharp definition of SRP (not "does one thing").
2. Why is `float` a poor choice for money, and what do you use instead?
3. When is inheritance the right tool over composition? State the criteria.
4. Difference between `abc.ABC` and `typing.Protocol` in one sentence each.
5. Define "tell, don't ask" and give a one-line violation.
6. What is the fragile base class problem?
7. What is an anemic domain model, and why is it a smell?
8. OCP: what's the mechanism that makes code "closed for modification"?
9. What is an invariant? Give an example and how an object protects it.
10. When is applying SRP actually *over-engineering*?

### 5.2 Design Drill — unfamiliar problem

> **"Design a library card system. Members hold a card; they can borrow and return books.
> A member may hold at most 5 books at once. Overdue books accrue a fine. Some members are
> 'premium' and may hold 10 books and are exempt from fines."**

Produce: (a) candidate entities + one-line responsibilities, (b) where the "at most N
books" invariant lives, (c) how you model premium vs regular (inherit? compose? data?),
(d) where fine calculation lives.

### 5.3 Class Diagram Drill

Draw a Mermaid class diagram for your library design. Mark composition vs association, and
any interface/abstraction.

### 5.4 Interaction Drill

Draw a Mermaid sequence diagram for "member borrows a book," showing where the borrow-limit
invariant is enforced.

### 5.5 Code Review — critique this flawed Python

```python
class Library:
    def __init__(self):
        self.members = {}
        self.books = {}

    def borrow(self, member_id, book_id):
        m = self.members[member_id]
        if m["type"] == "premium":
            limit = 10
        else:
            limit = 5
        if len(m["borrowed"]) < limit:
            m["borrowed"].append(book_id)
            self.books[book_id]["available"] = False
            print("borrowed")
        else:
            print("limit reached")

    def fine(self, member_id):
        m = self.members[member_id]
        total = 0
        for b in m["borrowed"]:
            days = self.books[b]["days_over"]
            if m["type"] != "premium":
                total += days * 50
        return total
```

List every issue you can find across all six week-1 lenses.

### 5.6 Pattern Recognition

The library adds fine rules: flat, per-day, per-day-capped, and "first week free." Which
week-1 principle and which (justified) pattern apply? Sketch the abstraction.

### 5.7 Senior-Level Trade-off

Premium membership is modeled today as a subclass. Product says membership tiers will
multiply (student, senior, corporate, premium, trial) and a member can *change tier* at
runtime. Argue whether subclassing survives, and what you'd do instead.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Concept Quiz — Model Answers

1. **SRP:** a class should have exactly one reason to change — be responsible to a single
   actor. Grouping is by *source of change*, not by verb count.
2. **Money:** floats can't represent decimal cents exactly (`0.1+0.2 != 0.3`), causing
   rounding drift. Use an integer-cents value object (or `Decimal`), immutable, with a
   currency where needed.
3. **Inheritance is right** when: genuine IS-A with behavioral (Liskov) substitutability;
   subclass specializes without breaking the base contract; hierarchy is shallow/stable;
   you're mainly inheriting an interface, not concrete state.
4. **ABC:** nominal typing — implementers explicitly subclass; can share concrete behavior.
   **Protocol:** structural typing — any object of the right shape qualifies, no
   inheritance; contract lives with the consumer.
5. **Tell, don't ask:** send a command and let the object decide, rather than reading its
   state to decide externally. Violation: `if acct.get_balance() >= x: acct.set_balance(...)`.
6. **Fragile base class:** changes to a base class silently break subclasses that depend on
   its internal behavior/override points — invisible coupling across the hierarchy.
7. **Anemic domain model:** entities are data-only (getters/setters) with all logic in fat
   services — a procedural design wearing OO clothes; violates encapsulation and tell-don't-ask.
8. **OCP mechanism:** polymorphism behind a stable abstraction — existing code depends on
   an interface; new behavior arrives as a new implementation, not an edit.
9. **Invariant:** a rule that always holds between method calls, e.g. `balance >= 0`. The
   object protects it by allowing state change only through validating methods (no public
   setter).
10. **SRP over-engineering:** when you split cohesive things that always change together and
    share state into separate anemic classes, adding indirection with no change-isolation
    benefit.

---

## 7. Design Drill — Model Answer

(a) **Entities:** `Member` (identity, holds loans, tier), `Book` (identity, availability),
`Loan` (a borrow record: book, due date), `Library`/`LendingService` (orchestrates borrow
/return), `FinePolicy` (computes fines). `MembershipTier` captures limit + fine-exemption
as **data**, not a subclass.

(b) **"At most N books" invariant lives in `Member`.** `member.borrow(loan)` checks the
tier's limit; there is no public path to exceed it. The service asks the member to borrow;
the member enforces its own rule (tell, don't ask).

(c) **Premium vs regular = data (a `MembershipTier` value/strategy), not a subclass.**
Because a member can change tier at runtime and tiers will multiply, subclassing fails
(you can't change an object's class; the tree explodes). Compose the tier.

(d) **Fine calculation lives behind a `FinePolicy` abstraction** (OCP: new fine rules =
new classes). The member/tier decides *whether* fines apply; the policy decides *how much*.

---

## 8. Class Diagram — Model Answer

```mermaid
classDiagram
    class Member {
        -MemberId id
        -MembershipTier tier
        -list~Loan~ _loans
        +borrow(Book, date) Loan
        +return_book(Book) None
        +can_borrow() bool
    }
    class MembershipTier {
        +str name
        +int max_books
        +bool fine_exempt
    }
    class Book {
        -BookId id
        -str title
        -bool _available
        +is_available() bool
    }
    class Loan {
        -Book book
        -date due
        +is_overdue(date) bool
        +days_overdue(date) int
    }
    class FinePolicy {
        <<interface>>
        +fine_for(Loan, date) Money
    }
    class PerDayFine {
        -Money per_day
        +fine_for(Loan, date) Money
    }
    class LendingService {
        +borrow(Member, Book) Loan
        +assess_fine(Member) Money
    }

    Member o-- MembershipTier : has (swappable)
    Member *-- Loan : composes
    Loan --> Book : references
    FinePolicy <|.. PerDayFine
    LendingService ..> Member
    LendingService ..> FinePolicy
```

`Member` **composes** `Loan` (loans belong to the member) and **has** a swappable
`MembershipTier`. `Loan` **references** `Book` (books exist independently). Fine rules sit
behind an interface.

---

## 9. Interaction Diagram — Model Answer

```mermaid
sequenceDiagram
    participant Client
    participant Svc as LendingService
    participant Member
    participant Book

    Client->>Svc: borrow(member, book)
    Svc->>Book: is_available()
    Book-->>Svc: true
    Svc->>Member: borrow(book, due_date)
    Note over Member: checks tier.max_books<br/>against len(_loans)<br/>(invariant enforced HERE)
    alt limit reached
        Member-->>Svc: raise BorrowLimitExceeded
        Svc-->>Client: error
    else ok
        Member-->>Svc: Loan
        Svc->>Book: mark_unavailable()
        Svc-->>Client: Loan
    end
```

The borrow-limit invariant is enforced **inside `Member`**, not in the service — the
service orchestrates and manages the book's availability (a cross-cutting concern).

---

## 10. Code Review — Model Critique

Issues across the six lenses:

- **Anemic/procedural (Day 1):** `Library` is a god class holding raw dicts; members and
  books are `dict`s with string keys, not objects with behavior. No entities own anything.
- **Encapsulation (Day 2):** `m["borrowed"].append(...)` mutates internal state from
  outside; nothing guards invariants; `books[book_id]["available"]` is set externally.
- **Tell, don't ask (Day 2):** `borrow` *asks* for type and borrowed-list, then decides
  externally. The member should decide.
- **Composition/inheritance & data modeling (Day 3):** premium/regular encoded as a magic
  string `m["type"]` and duplicated in two methods — should be a `MembershipTier`.
- **Interfaces (Day 4):** no abstraction anywhere; can't test without the whole `Library`.
- **SRP (Day 5):** `Library` does membership limits, availability, *and* fine calculation —
  three actors in one class.
- **OCP (Day 6):** fine logic is a hardcoded `days * 50` with an inline premium check;
  every new fine rule edits `fine()`. The limit `10/5` is duplicated (magic numbers).
- **Bonus:** `print` instead of returning/raising; `float`-style money as bare ints with no
  value object; no `Loan` concept so due dates/overdue live nowhere coherent.

---

## 11. Pattern Recognition — Model Answer

Flat / per-day / per-day-capped / first-week-free are **interchangeable algorithms for the
same operation** ("compute a fine for a loan"), and the set is **open-ended**. That's OCP +
the **Strategy pattern**, justified here (not memorized): a `FinePolicy` interface with one
class per rule, injected into `LendingService`. Tier exemption is handled by the member/tier
deciding *whether* to apply a policy, keeping the policy classes ignorant of membership.

```python
from abc import ABC, abstractmethod

class FinePolicy(ABC):
    @abstractmethod
    def fine_for(self, days_overdue: int) -> "Money": ...

class PerDayFine(FinePolicy):
    def __init__(self, per_day_cents: int): self.per_day = per_day_cents
    def fine_for(self, days_overdue: int) -> "Money":
        return Money(max(0, days_overdue) * self.per_day)

class FirstWeekFreeFine(FinePolicy):
    def __init__(self, per_day_cents: int): self.per_day = per_day_cents
    def fine_for(self, days_overdue: int) -> "Money":
        chargeable = max(0, days_overdue - 7)
        return Money(chargeable * self.per_day)
```

---

## 12. Senior-Level Trade-off — Model Answer

**Subclassing (`PremiumMember(Member)`) does not survive** these requirements:

1. **Runtime tier change:** you can't change an object's class in place; you'd have to
   destroy and recreate the member, losing identity and loans.
2. **Combinatorial growth:** five tiers today, and any tier-specific behavior combined with
   other axes (region, promo) multiplies subclasses.
3. **Behavioral difference is just data:** `max_books` and `fine_exempt` are *values*, not
   *behavior* — encoding values as types is the classic inheritance misuse.

**Better:** compose a `MembershipTier` value object (or a tier *strategy* if tiers gain real
behavior). Changing tier is `member.tier = premium_tier` — one assignment, identity
preserved. New tiers are new data/instances. This is Day 3 (favor composition; inherit only
for true substitutability) plus Day 6 (extend without modifying) working together.

If tiers eventually gain genuinely different *behavior* (not just limits), promote
`MembershipTier` to a strategy interface — still composed, still runtime-swappable.

---

## 13. Interview Questions (self-test)

1. "Design a library lending system." (Full drill, 35 min — treat as a mock.)
2. "Where does the borrow-limit invariant belong and why not in the service?"
3. "Model membership tiers. Defend composition over inheritance."
4. "Add a new fine rule without modifying existing code. Show it."
5. "Critique this dict-based `Library` class." (Use §10 as the rubric.)

---

### Week 1 Definition of Done

- [ ] Quiz: 9/10 correct with sharp definitions.
- [ ] Designed the library system unprompted, choosing composition for tiers.
- [ ] Correctly placed the borrow invariant inside `Member`.
- [ ] Identified ≥7 issues in the code review.
- [ ] Recognized Strategy for fines *and* justified it (not memorized).
- [ ] Argued the composition-over-inheritance trade-off for tiers.

Log weak areas in `DESIGN_JOURNAL.md` for spaced-repetition `Review` sessions.

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
