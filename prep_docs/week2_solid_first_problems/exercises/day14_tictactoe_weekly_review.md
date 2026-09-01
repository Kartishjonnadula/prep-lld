# Exercise Scratchpad — Day 14 — Tic-Tac-Toe (Full Pipeline) + Week 2 Review

> Lesson: `day14_tictactoe_weekly_review.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day14_tictactoe.md` or in chat.

1. **Generalize.** How do you parameterize for NxN and K-in-a-row? What must change in win-detection vs a hardcoded 3x3?
2. **O(1) win check.** Design the counter scheme. What counters do you keep, when do you update them, and how do you detect the anti-diagonal cell `(r, c)` membership?
3. **Separation of concerns.** Which class owns win-detection — `Board` or `Game`? Why? Where does *input/output* live, and how do you keep it out of the core (DIP)?
4. **Player abstraction.** If AI players may be added later, where does move-selection go? Is Strategy justified *now*? Argue YAGNI vs future-proofing.
5. **Illegal moves.** Enumerate every illegal move and decide: return value vs exception for each.
6. **Draw detection.** How do you detect a draw in O(1) (without scanning for empties each time)?
7. **Class + sequence diagrams.** Sketch both (a full move including win-check).
8. **Tests.** List the tests: row/col/diag/anti-diag win, draw, illegal moves, turn alternation.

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
