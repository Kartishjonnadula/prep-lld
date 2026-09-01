# Exercise Scratchpad — Day 48 — Cross-Cutting Pattern Review

> Lesson: `day48_crosscutting_patterns_review.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. For each of Observer, Adapter, CoR, state the **force** in one sentence — no domain words.
2. Give a real example from this week where **Observer would be soup** (one observer, never changes). What do you do instead?
3. The notification system stacks Adapter + Decorator + Chain. Draw their responsibilities as three non-overlapping boxes. Do they overlap anywhere?
4. You see `class PricingStrategyFactory` that returns `FlatPricing()` always — the only strategy. Is this soup? What do you do, and what would make it *not* soup later?
5. When is a `for channel in channels: if channel.send(): break` *better* than a Chain of Responsibility class? Be specific about the crossover point.
6. A teammate wraps every class in a Decorator "for logging." Diagnose: pattern or soup? What's the coherent alternative for cross-cutting logging?
7. Given: "our payment provider changed from Stripe to Adyen and their APIs differ." Name the pattern and the ~5 lines of structure.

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
