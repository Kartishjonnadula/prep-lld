# Exercise Scratchpad — Day 40 — Splitwise: Design Phase

> Lesson: `day40_splitwise_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Why is split-type a **Strategy** and not an `enum` + `if/elif`? Name a concrete new split type and show the diff (one new class vs. editing a method).
2. State the balance-sheet invariant that must hold after *every* expense and settlement. Why is it your best test assertion?
3. Alice pays $90 split equally among 3. Write the exact net-balance changes for Alice/Bob/Carol.
4. $100 split equally among 3 → $33.33 each leaves a penny. How do you avoid losing/creating money? Whose problem is the remainder?
5. For ExactSplit and PercentageSplit, what validation must run before mutating any balance, and what happens if it fails?
6. Describe the greedy debt-simplification algorithm. Why does each transfer zero at least one person, giving ≤ n−1 transfers?
7. Is the greedy result provably minimal? If not, what's the honest thing to say in an interview?
8. Two expenses are added to the same group concurrently. Where's the lost-update risk, and what's the concurrency boundary? (Design it; implement in Day 41.)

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
