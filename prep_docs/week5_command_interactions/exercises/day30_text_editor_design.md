# Exercise Scratchpad — Day 30 — Text Editor: Design Phase

> Lesson: `day30_text_editor_design.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Give three clarifying questions whose answers most change the class model (e.g., an answer that would force a different design).
2. Why does `Document.delete` return the removed text, while `insert` returns nothing? How does that asymmetry serve undo?
3. Should `Cursor` live inside `Document` or beside it in the controller? Argue via SRP.
4. Command vs Memento: state the rule for when each is the right undo mechanism. Where's the boundary in *this* editor?
5. A "Paste over a selection" replaces selected text with clipboard contents. Which entities are involved and what compound command models it?
6. In the sequence for "cut", what is the order of operations across `Cursor`, `Clipboard`, `Document`, and `History`? What must be captured for undo?
7. Who clears the redo stack, and at which exact moment? Why can't `Document` do it?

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
