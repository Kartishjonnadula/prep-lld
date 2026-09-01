# Exercise Scratchpad — Day 31 — Text Editor: Implementation

> Lesson: `day31_text_editor_implementation.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Implement `ReplaceCommand` two ways — as a standalone command that stores both old and new text, and as a `MacroCommand([Delete, Insert])`. Which is better and why?
2. `DeleteCommand` needs the removed text for undo. Show the exact line where it must be captured and explain why not in `__init__`.
3. Write a test that would FAIL if `History.do` forgot to clear the redo stack. What's the asserted value?
4. When you `restore` a Memento, what should happen to the undo/redo stacks? Justify.
5. For the buffer trade-off: name the access pattern where a gap buffer wins big and the one where it degrades to O(n).
6. In a collaborative editor, two users insert at position 5 simultaneously. Why do absolute-position commands corrupt the document, and what's the fix called?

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
