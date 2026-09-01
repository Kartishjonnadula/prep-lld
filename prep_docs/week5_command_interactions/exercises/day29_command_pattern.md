# Exercise Scratchpad — Day 29 — The Command Pattern + Undo/Redo

> Lesson: `day29_command_pattern.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why is snapshotting the whole document on every keystroke a bad undo strategy? What's the memory complexity, and what does Command replace it with?
2. `DeleteCommand` must undo itself by re-inserting the deleted text. Where does it get that text from — the constructor, or `execute()`? Why does the timing matter?
3. Write the exact stack operations for: type "a", type "b", undo, undo, type "c". What's in the undo stack, the redo stack, and the document after each step?
4. Why must a *new* action clear the redo stack? Give a concrete corruption bug if it doesn't.
5. A macro command runs children `[c1, c2, c3]` forward. In what order must `undo()` run them, and why? What breaks if you undo in forward order?
6. You're building a simple settings form that saves to a DB. Should each field-save be a Command? Argue both sides, then decide.
7. Command and Strategy have the same class diagram. Give one question you can ask about a design that instantly tells you which one you're looking at.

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
