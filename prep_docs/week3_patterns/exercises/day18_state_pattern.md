# Exercise Scratchpad — DAY 18 — The State Pattern

> Lesson: `day18_state_pattern.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. **The interface.** What methods does every state object need? List them. Should invalid
   transitions raise an exception, return a failure, or silently no-op?

2. **Who triggers transitions?** Does the *context* (`Order`) decide the next state, or
   does the *current state object* set the new state on the context? What are the
   trade-offs?

3. **Where do side effects go?** When the order moves to `SHIPPED`, an email must be sent.
   Does the state object do it? Or does the context do it after the transition? Consider
   testability and SRP.

4. **State vs. Strategy.** The class diagrams look identical. What's the conceptual
   difference? Who chooses the delegate — the client (Strategy) or the object itself (State)?

5. **When is an Enum enough?** If the order's *only* state-dependent behavior is "which
   transitions are legal," with no per-state side effects or complex logic, do you need
   state objects? Could you use a transition table (`dict[(State, Action), State]`) instead?

6. **State objects: singletons or fresh instances?** Are states stateless (shared) or do
   they carry data (e.g., `ShippedState` stores a tracking number)? What changes?

---

---

## My answers

_(Write here. Bullet points are fine. Reason first, reveal second.)_




---

## Self-grade (after revealing the solution)

- Requirements clarified?        ⬜ solid  ⬜ partial  ⬜ gap
- Entities / responsibilities?   ⬜ solid  ⬜ partial  ⬜ gap
- Relationships (comp/inherit)?  ⬜ solid  ⬜ partial  ⬜ gap
- Abstraction / interfaces?      ⬜ solid  ⬜ partial  ⬜ gap
- Pattern choice (if any) + why? ⬜ solid  ⬜ partial  ⬜ gap
- Concurrency (if relevant)?     ⬜ solid  ⬜ partial  ⬜ gap
- Trade-offs / alternatives?     ⬜ solid  ⬜ partial  ⬜ gap

**One thing I got wrong / must remember:**
