# Exercise Scratchpad — Day 44 — Ride Sharing: Matching & Concurrency

> Lesson: `day44_ride_sharing_matching.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why is `if driver.available: driver.available = False` not thread-safe even though each line looks atomic? Name the interleaving.
2. Should the lock be **one global lock**, **one lock per driver**, or **one lock per cell**? What does each choice cost in throughput and correctness?
3. In the grid, why do we scan the 3×3 block of cells around the pickup rather than just the pickup's own cell? When must we expand further?
4. When a driver's location updates, what must the index do besides record the new position? (Hint: the driver may have changed cells.)
5. Why put the "release the driver" side effect inside the `cancel` transition of `MatchedState` instead of in `DispatchService`?
6. Write the test that would *fail* on the naive reservation and *pass* on the locked one. What does it spawn, and what does it assert?
7. If `reserve()` returns `False`, whose job is it to try the next candidate — the `Trip`, the `Driver`, or the `DispatchService`? Why?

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
