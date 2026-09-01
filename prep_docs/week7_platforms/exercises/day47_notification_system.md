# Exercise Scratchpad — Day 47 — Notification System: Full LLD

> Lesson: `day47_notification_system.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Map each of the five patterns to the *one requirement* that justifies it. If you deleted the "fallback" requirement, which pattern disappears?
2. Why is retry a **Decorator** and not baked into each adapter? What does the Decorator let you compose?
3. Chain of Responsibility vs a simple `for channel in channels: if channel.send(): break`. When is the explicit chain worth it, and when is the loop fine? (Be honest — this is a restraint question.)
4. Where does rate limiting sit in the pipeline — before or after priority ordering? Before or after the channel chain? Why?
5. Two worker threads deliver to the same user simultaneously. What must the `RateLimiter` guarantee, and how?
6. Why a priority queue rather than FIFO? Give the OTP-vs-marketing scenario.
7. Adding a Slack channel: exactly what do you write and what do you *not* touch? (Tests your seams.)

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
