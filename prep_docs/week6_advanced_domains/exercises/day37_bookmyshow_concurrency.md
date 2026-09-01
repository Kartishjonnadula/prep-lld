# Exercise Scratchpad — Day 37 — BookMyShow: Seat Locking & Concurrency

> Lesson: `day37_bookmyshow_concurrency.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Write the exact interleaving of two threads that produces a double-booking without a lock. Which line is the "act" that should have been atomic with the "check"?
2. Why do we **not** hold the mutex during the payment call? What would happen to throughput and to other users if we did?
3. Per-show lock vs per-seat locks: give the deadlock scenario for per-seat, and the ordered-acquisition fix. Why is per-show simpler *and* usually sufficient?
4. Optimistic vs pessimistic: for a sold-out premiere where the front row is hammered, which performs worse and why?
5. In the confirm step (after payment), why must we **re-check** that the seats are still LOCKED by this user before flipping to BOOKED? Give a scenario where they aren't.
6. Lazy expiry leaves the stored state as LOCKED past expiry. Name a feature that breaks if you rely on stored state instead of `is_available()`.
7. Design the guarded-transition table. Which transition is impossible-by-construction once guarded, that a boolean-flag design would allow?
8. How do you write a test that *reliably* triggers the race (not just "usually")? What synchronization primitive lines the threads up at the starting gate?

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
