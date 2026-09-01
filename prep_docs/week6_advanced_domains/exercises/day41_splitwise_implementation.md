# Exercise Scratchpad — Day 41 — Splitwise: Implementation

> Lesson: `day41_splitwise_implementation.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Why is `net[u] -= share` unsafe without a lock even under the GIL? Name the three bytecodes.
2. Should split computation happen inside or outside the lock? Justify by what state it touches.
3. Prove `BalanceSheet.apply` preserves `sum(net) == 0` given `sum(shares) == amount`.
4. In greedy simplification, why does each transfer reduce the participant count by at least one, giving ≤ n−1 transfers?
5. Construct a case where greedy is *not* the minimum number of transfers. What do you tell the interviewer?
6. For $100 split equally 3 ways, show the exact three `Decimal` shares your `EqualSplit` produces and confirm they sum to $100.00.
7. Write the property test: generate random expenses, apply them, assert what? Why is this stronger than example tests?
8. How do you test the concurrency guard *deterministically* rather than "run it a lot and hope"?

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
