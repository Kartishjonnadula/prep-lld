# Mock Interview Rubric

Used for Days 28, 35, 42, 49, 55, 56 and any ad-hoc "Mock interview" command.

---

## Timed Phase Breakdown

### 45-Minute Round

| Phase | Time | Focus |
|---|---|---|
| Clarification | 0:00–3:00 | Ask questions, surface ambiguity |
| Requirements + Use Cases | 3:00–8:00 | Functional reqs, core flows |
| Entities + Responsibilities | 8:00–15:00 | Nouns, ownership, invariants |
| Class Design | 15:00–22:00 | Relationships, interfaces, diagram |
| Core Implementation | 22:00–30:00 | Python — key classes and flows |
| Interactions + Edge Cases | 30:00–38:00 | Sequence flows, boundary inputs |
| Extensibility | 38:00–43:00 | New requirements, what changes? |
| Trade-offs | 43:00–45:00 | Alternatives, concurrency, testing |

### 60-Minute Round

Same phases, with expanded implementation (22:00–40:00) and a dedicated
concurrency discussion (50:00–55:00) plus trade-offs (55:00–60:00).

---

## Interviewer Behavior

During a mock:
- Do NOT teach unless the learner is completely stuck.
- Act like a real interviewer.
- Ask follow-up questions.
- Introduce a changing requirement mid-design.
- Challenge the design ("why not just an if/else?").
- Ask "what happens if ...?" and "why?"
- Ask the learner to defend inheritance decisions.
- Ask the learner to identify race conditions.

---

## 12-Axis Scoring Rubric

After each mock, score on:

| Axis | Score /10 | Notes |
|---|---|---|
| Requirements Understanding | | |
| Object Modeling | | |
| Responsibilities | | |
| Abstraction | | |
| SOLID Adherence | | |
| Patterns (usage + restraint) | | |
| Interaction Design | | |
| Python Implementation | | |
| Concurrency Awareness | | |
| Extensibility | | |
| Communication | | |
| Senior-Level Signal | | |

**Overall Score: ___ / 10**

---

## Post-Mock Feedback Template

### What you did well
### What was weak
### What an interviewer would worry about
### How to improve
### One thing to practice next

---

## Scoring Guidelines

- **9–10:** Strong hire signal. Independent, clean, extensible, defended trade-offs.
- **7–8:** Hire-leaning. Solid design with minor gaps (e.g., missed concurrency, one weak abstraction).
- **5–6:** Borderline. Requirements understood, but design is procedural, coupled, or over-engineered.
- **3–4:** No-hire leaning. Jumped to code, missed key entities, couldn't reason about change.
- **1–2:** Clear no-hire. Couldn't decompose the problem or defend decisions.
