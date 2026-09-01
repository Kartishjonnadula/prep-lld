# Exercise Scratchpad — Day 12 — Parking Lot: The Design Phase (No Code)

> Lesson: `day12_parking_lot_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day12_parking_design.md` or in chat. **No code.**

1. **Clarifying questions.** Write the 8–10 questions you'd ask the interviewer, grouped by category. Which single answer most changes your data structures? Which most changes your concurrency design?

2. **Allocation policy.** Should a CAR be allowed to take a TRUCK spot when car spots are full? Design both policies. How would you make this pluggable *without* rewriting `find_spot`? (This hints at another Strategy.)

3. **Entities.** From the bounded scope, list your entities. Defend including or excluding: `Gate`, `Driver`, `Payment`, `DisplayBoard`.

4. **Responsibilities.** Who computes the fee — `Ticket`, `ParkingLot`, or something else? Argue it via SRP. Who owns "find a spot"?

5. **Relationships.** For each pair below, pick composition / aggregation / association / dependency and justify by *lifecycle*: (Lot, Floor), (Floor, Spot), (Spot, Vehicle), (Lot, PricingStrategy), (Ticket, Spot).

6. **Interfaces.** Should `park_vehicle` return a `Ticket | None`, raise an exception when full, or return a `Result` object? Argue the trade-offs (this is a real API-design decision).

7. **Pattern justification.** Name the *one* pattern you're confident is justified and articulate the pain it solves in one sentence. For every *other* pattern you're tempted by (Singleton, Factory, Observer for the display board), st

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
