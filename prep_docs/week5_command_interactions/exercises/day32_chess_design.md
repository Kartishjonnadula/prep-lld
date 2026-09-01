# Exercise Scratchpad — Day 32 — Chess: Design Phase

> Lesson: `day32_chess_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. State the exact criteria under which inheritance beats composition, then apply each to chess pieces. Where would the answer flip to Strategy?
2. A bishop can "move diagonally," but is blocked by pieces and can't leave its king in check. Which of these belongs on `Bishop`, and which on the `Game`/`Validator`? Draw the boundary.
3. Why is check/checkmate detection a board-level responsibility and not something a `King` computes about itself?
4. `MoveCommand.undo` must restore more than the moved piece's position. List everything it must capture for a correct undo (think capture, castling, en passant, promotion).
5. Is `Move` a mutable entity or an immutable value object? What breaks if it's mutable and stored in history?
6. Design the validation sequence: what's the order of checks when a player attempts a move, and which check is the most expensive (so should run last)?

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
