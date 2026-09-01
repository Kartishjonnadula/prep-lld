# Exercise Scratchpad — DAY 6 — SOLID: Open/Closed Principle

> Lesson: `day06_solid_ocp.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Requirement:

> **"A checkout discount calculator applies discounts based on customer type: Student 10%,
> Senior 15%, Employee 20%, VIP 30%, none for regular. Marketing keeps inventing new
> customer types and promotions. Some promotions stack; most don't."**

You're handed the `if/elif` version above.

Answer in `exercises/day06_ocp.md` or in chat:

1. Explain concretely why the `if/elif` version violates OCP. What must change for a new
   "military" discount?
2. Design the extension point. What's the stable abstraction, and what's the unit of
   extension?
3. How do you choose *which* policy applies to a given customer **without** reintroducing
   an `if/elif`?
4. "Some promotions stack." How does your design express stacking without editing existing
   policies?
5. Where would OCP here be **over-engineering**, if the type set were actually fixed?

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
