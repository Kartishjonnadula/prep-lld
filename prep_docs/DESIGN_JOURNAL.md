# Design Journal

Rolling log of decisions, mistakes, and weak areas. I update this each session.
Reviewed at the end of every week for recurring patterns.

---

## Weak-Area Tracker (spaced repetition)

Status values: `not-yet-assessed` · `weak` · `improving` · `solid`

| Concept | First seen | Status | Notes |
|---|---|---|---|
| Responsibility assignment | Day 1 | not-yet-assessed | Who owns which behavior |
| Composition vs inheritance | Day 3 | not-yet-assessed | HAS-A vs IS-A, substitutability |
| Abstraction (ABC vs Protocol) | Day 4 | not-yet-assessed | When to introduce an interface |
| SOLID | Day 5 | not-yet-assessed | SRP/OCP/LSP/ISP/DIP |
| Pattern selection | Day 15 | not-yet-assessed | Justify or reject a pattern |
| Class diagrams | Day 11 | not-yet-assessed | Relationship classification |
| Sequence diagrams | Day 12 | not-yet-assessed | WHO calls WHOM and WHY |
| Python OOP idioms | Day 4 | not-yet-assessed | dataclass/Enum/property/DI |
| Concurrency | Day 23 | not-yet-assessed | Shared state, locks, races |
| Trade-offs | Day 13 | not-yet-assessed | Alternatives + defense |

---

## Session Log

### Day 1 — Object mental model — 2026-08-31
- **Topic:** state + behavior + identity; encapsulation; tell-don't-ask; responsibility placement.
- **Exercise:** Coffee-shop order system (candidate objects, owner of `total()`, encapsulated state).
- **Your answer:** _pending_
- **Critique:** _pending_
- **Mistakes:** _pending_
- **Remember:** Good LLD puts the right behavior in the right place while keeping change manageable.

---

## Per-Problem Records

_(Filled in as we complete each major problem, using the template below.)_

```
Problem:
Date:
Requirements:
Core use cases:
Entities:
Responsibilities:
Important relationships:
Interfaces:
Patterns (and why each):
Key design decisions:
Alternative designs:
Trade-offs:
Concurrency concerns:
Extensibility:
Common mistakes I made:
Things I should remember:
```
