# Exercise Scratchpad — Day 43 — Ride Sharing (Uber): The Design Phase

> Lesson: `day43_ride_sharing_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Write your answers in `exercises/day43.md` or reply in chat. **Do not peek.**

1. Why is a parking spot allocation *not* a good mental model for driver matching? Name the two properties of Uber's "inventory" that break the parking-lot analogy.
2. The interviewer says: "Just always pick the nearest driver by straight-line distance." Give two concrete product reasons that's wrong, and explain why Strategy still helps even if today you only ship one algorithm.
3. Should the fare be computed at **request time** (locked quote) or at **completion**? Argue both sides. What does locking buy you for *testing* and *trust*?
4. List every point in the lifecycle where a **cancellation** is legal and what must happen to the driver in each case. Why does this argue for State over booleans?
5. Two riders request a ride within milliseconds and the best candidate for both is Driver D. What invariant must hold, and *which entity* should own enforcing it? (Design-level answer; implementation is Day 44.)
6. Where does surge pricing live so that changing the surge formula never touches matching or the geo index? Draw the dependency arrows.
7. Why model `Location` as a value object rather than an entity with identity?
8. If we later add **UberPool** (one driver, multiple riders), which of your abstractions survive unchanged and which must change? (This tests whether your seams are in the right place.

… (see the full questions in the lesson file)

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
