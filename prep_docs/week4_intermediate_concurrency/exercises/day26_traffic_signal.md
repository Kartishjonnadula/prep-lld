# Exercise Scratchpad — Day 26 — Traffic Signal System: Full LLD

> Lesson: `day26_traffic_signal.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Why is State the right pattern for the phase cycle rather than an `if color == GREEN: ...` block? What does "each state knows its successor and duration" buy you?
2. Why Observer for the pedestrian signal instead of the `TrafficSignal` directly flipping the ped sign? List three future observers that justify the decoupling.
3. `threading.Timer` fires the transition on a background thread. Name the shared mutable state and the exact race between a timer callback and a reader of the color.
4. State the intersection **safety invariant** in one sentence. What extra phase must exist between handing green from NS to EW, and why?
5. Should observer notifications happen while holding the signal's lock? Argue the risk of holding it (slow/re-entrant observers) vs. releasing it (observers see a slightly stale color).
6. A timer fires *late* (thread scheduling delay). Could two conflicting signals be green at once? How does the intersection design prevent it regardless of timer jitter?
7. On shutdown you must stop all timers. What bug appears if you forget to `cancel()` outstanding timers?
8. How would you add **emergency-vehicle preemption** (force a chosen approach green) without breaking the safety invariant or rewriting `TrafficSignal`?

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
