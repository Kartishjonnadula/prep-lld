# Exercise Scratchpad — Day 36 — BookMyShow: Design Phase + Code Critique

> Lesson: `day36_bookmyshow_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Give the concrete numbers: a screen with 200 seats runs 5 shows/day. How many `Seat` objects exist? How many `ShowSeat` objects? What does that prove about the split?
2. Which single entity owns the "no double booking" invariant — `Seat`, `ShowSeat`, `Show`, or `Booking`? Why can't it live on `Booking`?
3. Draw the booking sequence: user selects seats A1, A2 → confirmed booking. Where exactly does payment sit, and what happens to the seats if it fails?
4. Why is `Seat` a `frozen` dataclass but `ShowSeat` is not? What would break if `Seat` were mutable and shared across shows?
5. The existing code has pricing as a `category_prices` dict on `Show`. Name two requirements that dict cannot express, and the pattern that fixes it.
6. Is `BookingService` allowed to mutate `ShowSeat.state` directly? Argue the boundary — who should own that mutation and why.
7. Sketch the `ShowSeat` state machine. What are the legal transitions and what triggers each? Which transition is the dangerous one under concurrency?
8. The existing `BookingApp` was described as a "facade with two dicts {movies:theaters} and {theaters:movies}". Is a facade the right role here? What logic must *not* leak into it?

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
