# Exercise Scratchpad — DAY 4 — Interfaces & Abstractions in Python

> Lesson: `day04_interfaces_abstractions.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Requirement:

> **"Design a payment processing interface. The app can charge, refund, and check status.
> We integrate Stripe and PayPal today; more providers later, some via third-party SDK
> objects we cannot modify. We also want a fake processor for tests."**

Answer in `exercises/day04_payment.md` or in chat:

1. **ABC or Protocol** for `PaymentProcessor`? Give the deciding reason from *this*
   requirement (not a general preference).
2. Is there any **shared concrete behavior** across processors that would pull you toward
   an ABC? If yes, what — if no, say so.
3. How does your choice affect writing the **fake test processor**?
4. Suppose one provider comes as a third-party object you can't subclass. Which approach
   survives, and why?

I'll critique before revealing the model.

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
