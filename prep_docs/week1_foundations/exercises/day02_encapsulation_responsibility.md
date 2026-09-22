# Exercise Scratchpad — DAY 2 — Encapsulation & Responsibility Placement

> Lesson: `day02_encapsulation_responsibility.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Requirement:

   > **"Build a bank account system that supports deposit, withdraw, and transfer between
> two accounts. Overdrafts are not allowed."**

Answer in `exercises/day02_bank_account.md` or in chat:

1. List the invariants a single `Account` must protect. For each, how does the public API
   make it **impossible** to violate?
2. **Who owns `transfer`?** Consider all three placements above. Pick one and justify it.
   What does your choice do about **atomicity** (money must not vanish if the deposit half
   fails after the withdraw half)?
3. Show a concrete **tell-don't-ask violation** for this system, then rewrite it correctly.
4. Should `balance` have a public setter? A public getter? Argue each separately.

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
