# Exercise Scratchpad — DAY 20 — The Observer Pattern

> Lesson: `day20_observer_pattern.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. **The interface.** What's the single method on `Observer`? What should its arguments be?

2. **Push vs. pull.** Should `update` *push* the new data (`update(symbol, price)`), or
   *pull* by passing the subject so the observer reads what it wants
   (`update(subject)`)? What are the trade-offs (coupling, over-fetching, flexibility)?

3. **Error isolation.** If one observer's `update` raises, should the others still run?
   How do you prevent one bad observer from breaking the notification loop?

4. **Ordering & re-entrancy.** Does notification order matter? What if an observer
   subscribes or unsubscribes *during* notification (mutating the list you're iterating)?

5. **The memory leak.** The subject holds strong references to observers. If a `PriceDisplay`
   is destroyed everywhere else but never unsubscribes, what happens? How does a *weak
   reference* solve it? What's the downside of weak refs?

6. **When NOT to use Observer.** If there's exactly one consumer, or the flow is a fixed
   pipeline, is Observer worth the indirection? When does it make control flow hard to trace?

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
