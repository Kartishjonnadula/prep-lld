# Exercise Scratchpad — Day 24 — Elevator System: Full LLD

> Lesson: `day24_elevator_system.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Distinguish a **hall call** from a **car call**. Why does the difference change your `Request` model and your scheduling?
2. Two decisions live in this system: "which elevator" and "how does one elevator behave over time." Which pattern fits each, and why is fusing them a design smell?
3. Draw the elevator state machine. What event triggers `IDLE → MOVING_UP`? What triggers `MOVING_UP → IDLE`?
4. Compare FCFS, SCAN, LOOK on a concrete request set (car at floor 5 going up; pending stops at 2, 8, 3, 10). Order of service for each? Which minimizes total travel?
5. What is the **shared mutable state** across the controller and elevators? Where do the locks go, and what invariant do they protect?
6. If an elevator enters MAINTENANCE mid-trip, what happens to its assigned stops? Whose responsibility is reassignment?
7. How would you add an **express elevator** (skips floors 2–8) with *zero* changes to `Elevator` and `Controller`?
8. Where could a **deadlock** arise if you lock both the controller queue and a per-elevator stop set? How do you avoid it?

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
