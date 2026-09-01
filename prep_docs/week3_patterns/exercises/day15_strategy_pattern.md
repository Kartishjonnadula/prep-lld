# Exercise Scratchpad — DAY 15 — The Strategy Pattern

> Lesson: `day15_strategy_pattern.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Do not skip to the solution. Answer these first (in chat or `exercises/`):

1. **Name the stable interface.** What is the single method every shipping strategy must
   provide? What are its inputs and its output? Write the signature.

2. **Who selects the strategy?** When a `Cart` needs to check out, where does the decision
   "use AIR" come from — is the strategy passed in, looked up, or chosen by the cart? What
   are the trade-offs of each?

3. **State-carrying strategies.** AIR shipping needs a live fuel-surcharge rate fetched
   from a service. GROUND needs nothing. How does your interface accommodate a strategy
   that has dependencies without forcing the stateless ones to carry them?

4. **The Python question.** In Java you'd make an interface + 3 classes. In Python, a
   strategy could just be a *function* `(weight, distance) -> cost`. When is the class
   version worth it, and when is a function (or a `dict[str, Callable]`) strictly better?

5. **When is Strategy wrong?** If there will only *ever* be one algorithm, or the branches
   differ by a single constant, is Strategy justified? What's the cost of the pattern?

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
