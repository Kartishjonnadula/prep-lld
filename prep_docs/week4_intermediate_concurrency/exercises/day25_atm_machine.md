# Exercise Scratchpad — Day 25 — ATM Machine: Full LLD

> Lesson: `day25_atm_machine.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Enumerate the ATM's legal states and the legal action(s) in each. How many *illegal* boolean combinations does a `(card_inserted, pin_verified, in_transaction)` flag model allow, and how does State pattern eliminate them?
2. Why is Chain of Responsibility a better fit for cash dispensing than a single greedy `for denom in denoms:` loop? What future change does CoR make cheap?
3. Dispensing must be **all-or-nothing**. Design the two-phase flow. Why can't you dispense-as-you-go and roll back?
4. Where exactly is the race when two ATMs withdraw from one account? Show the interleaving. Which object owns the invariant, and where does the lock belong — ATM, or Account/Bank?
5. Why should the lock be **per-account** and not one global lock? What does per-account cost you (memory, lock lifecycle)?
6. Amount = ₹3,760 with notes {200,100,50,10}. Trace the chain. What if inventory has only two ₹200 notes?
7. Should `ATM` know about `Bank` directly, or through an interface? Why does that matter for testing?
8. Add a "transfer between accounts" transaction. Two accounts, two locks — how do you avoid deadlock?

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
