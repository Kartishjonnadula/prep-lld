# Exercise Scratchpad — Day 33 — Chess: Implementation

> Lesson: `day33_chess_implementation.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why do `candidate_moves` return pseudo-legal moves rather than fully-legal ones? What would you have to inject into every piece to make them fully legal, and why is that bad?
2. To test "does this move leave my king in check," you simulate the move. How do you simulate-and-rollback cleanly? Two approaches — copy the board, or apply+undo — which and why?
3. Checkmate and stalemate share most of their computation. Write the shared helper's signature and describe how each is derived from it.
4. `MoveCommand.undo` for a capture must restore the captured piece *to its square*. Where does it store that piece, and when is it captured?
5. Sliding pieces (rook/bishop/queen) share "walk in a direction until blocked." How do you avoid duplicating that logic across three classes?
6. Show, in two sentences each, what the composition (Strategy) version buys and costs versus the inheritance version.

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
