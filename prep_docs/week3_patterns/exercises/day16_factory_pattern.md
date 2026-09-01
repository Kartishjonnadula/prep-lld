# Exercise Scratchpad — DAY 16 — The Factory Family (Simple Factory · Factory Method · Abstract Factory)

> Lesson: `day16_factory_pattern.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. **The interface first.** What single method do all notifiers share? Write the `Protocol`.

2. **Simple Factory shape.** Sketch a `create_notifier(channel: str) -> Notifier`. What
   happens to *this* function when you add WhatsApp? Is that an OCP violation, and does it
   matter that it's now localized to one place?

3. **The Pythonic collapse.** Could `create_notifier` be a `dict[str, type[Notifier]]`
   instead of an `if/elif`? What do you gain? How would a class *register itself* into
   that dict so adding a channel touches zero existing code?

4. **When do you need Factory Method?** Imagine a `ReportExporter` base class whose
   subclasses (`PDFExporter`, `CSVExporter`) each know which `Document` object to build.
   Why might the *creation* belong in a subclass hook rather than a central function?

5. **When Abstract Factory?** Suppose you support a `DarkTheme` and `LightTheme`, each
   needing a matching `Button`, `Checkbox`, and `Scrollbar` that must not be mixed. Why is
   a single "create one product" factory insufficient here?

6. **When is NO factory the right call?** If there's one product type, or callers already
   hold the concrete instance via DI, is a factory pulling its weight?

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
