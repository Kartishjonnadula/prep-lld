# Exercise Scratchpad — Day 38 — Hotel Booking System: Full LLD

> Lesson: `day38_hotel_booking.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Do guests book a `RoomType` or a specific `Room`? Justify, and say when the concrete `Room` gets assigned.
2. Write the interval-overlap predicate for two half-open date ranges. Why half-open (checkout day free)? Give a boundary example (checkout Aug 12, checkin Aug 12 — overlap or not?).
3. RoomType has capacity 10. State the exact bookability condition for a new range. Why is "10 reservations exist" the *wrong* check?
4. Compare naive per-night scan vs sweep-line vs interval tree for availability. When is each appropriate?
5. Where's the overbooking race? What's the lock granularity and what does the critical section contain?
6. Design the pricing strategies so that "dynamic + seasonal + weekend" can all apply to one booking. Which pattern shape lets them compose?
7. What's the reservation state machine? Which transition assigns a concrete `Room`?
8. A guest modifies dates (Aug 10–13 → Aug 11–14). How do you re-check availability without a window where their own old reservation blocks the new one?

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
