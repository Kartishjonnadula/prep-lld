# Exercise Scratchpad — Day 34 — Snake & Ladder: Full LLD + Critique of Your Existing Code

> Lesson: `day34_snake_and_ladder.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why unify `Snake` and `Ladder` into one `Jump` abstraction? What special-casing disappears?
2. State the exact-landing rule as an equation on `current + roll` vs `board_size`. What are the three cases (win / overshoot / normal)?
3. Should "no snake/ladder at square X" be represented by `None`, a missing key, or a sentinel? Why does the choice matter for correctness?
4. Where does the win check belong, and *when* in the turn must it run relative to applying a jump? Can you win by landing on a ladder bottom that lifts you to 100?
5. Why inject `Dice` rather than call `random` inside `Game`? Write the two test scenarios this unlocks.
6. The turn loop rotates players. If the win condition is "first to finish," what's the exact loop-exit condition, and how does it differ for "rank all players"?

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
