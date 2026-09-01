# Exercise Scratchpad — Day 45 — Food Delivery (DoorDash): Full LLD

> Lesson: `day45_food_delivery.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why is a three-sided marketplace harder to coordinate than Uber's two sides? Give a concrete timing failure.
2. When should the platform assign a delivery agent — at order placement or when the food is nearly ready? Argue the trade-off (agent idle time vs cold food).
3. Which states allow cancellation, and what side effects must each cancellation perform (refund, agent release, kitchen stop)?
4. `Cart` vs `Order`: why keep them as separate objects rather than mutating a single "order" from empty to placed?
5. The delivery-agent reservation is the same invariant as Day 44's driver reservation. State it, and say what you'd literally copy.
6. The restaurant, customer, and agent all need different notification content on `READY`. How does Observer let you do that without `Order` knowing about any of them?
7. Where does the delivery fee live so that a "free delivery promo" never touches the state machine?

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
