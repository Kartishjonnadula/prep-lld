# Self-Assessment — Grading Your Own Answers

Without a mentor to critique you, use these rubrics to grade honestly. The goal is to
catch the mistakes an interviewer would catch.

---

## For concept days (Weeks 1, and concept lessons)

After revealing the SOLUTION block, score each Guided Reasoning question:

| Level | Meaning |
|---|---|
| ✅ Solid | Your answer matched the solution's reasoning, including the *why*. |
| ⚠️ Partial | Right conclusion, weak or missing justification; or missed an alternative. |
| ❌ Gap | Wrong owner/relationship/abstraction, or you jumped to code. |

**A day is only `[x]` if every question is ✅ or ⚠️ — and every ⚠️/❌ is logged.**

---

## For LLD problem days — the 12 checks

Grade your design against the solution on each axis. This mirrors the interview rubric.

1. **Requirements** — Did you clarify before designing? Did you ask about the same
   dimensions the solution flags (types, scale, concurrency, extensibility)?
2. **Use cases** — Did you enumerate the core flows the solution lists?
3. **Entities** — Did you find the same core entities? Extra/missing ones?
4. **Responsibilities** — Is each behavior owned by the same class the solution chose?
   For every mismatch, ask: is mine defensible, or is it a god class / anemic model?
5. **Relationships** — Composition vs inheritance vs aggregation: did you classify the
   same way? Did you over-use inheritance?
6. **Interfaces** — Did you introduce an abstraction only where the solution did?
7. **Class diagram** — Could you draw it? Are relationships labeled correctly?
8. **Interactions** — Can you trace WHO calls WHOM for each flow?
9. **Patterns** — Did you reach for the same pattern *for the same reason*? Did you
   over-apply a pattern the solution deliberately avoided?
10. **Python** — Idiomatic? ABC/Protocol/dataclass/Enum used appropriately?
11. **Concurrency** — Did you spot the same shared state / race the solution flags?
12. **Trade-offs** — Can you name an alternative design and why it was rejected?

Score each 0–2 (0 miss, 1 partial, 2 solid). Total /24. Below 16 → redo the design
after a day's gap.

---

## Honesty guardrails (the hard part of self-study)

- **Do not read the solution "just to check" before attempting.** That destroys the signal.
- **A "conclusion match" is not a "reasoning match."** If you picked the right class to
  own a method but for the wrong reason, that's ⚠️, not ✅.
- **If you couldn't produce it on a blank page, you don't own it yet.** Recognition ≠ recall.
- **Log every ❌ immediately** in DESIGN_JOURNAL.md. Patterns of repeated ❌ across days
  are your real weak areas — that's what the weekly review targets.

---

## Mapping to the mock rubric

The 12 checks above map 1:1 onto the 12 axes in `MOCK_INTERVIEW_RUBRIC.md`. By the time
you reach Days 55–56, self-grading should feel automatic.
