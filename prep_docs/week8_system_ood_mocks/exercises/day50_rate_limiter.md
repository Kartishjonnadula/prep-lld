# Exercise Scratchpad — Day 50 — Rate Limiter

> Lesson: `day50_rate_limiter.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Give a concrete request sequence that Fixed Window *wrongly* allows but Sliding Window Log correctly denies. Use timestamps.
2. Token Bucket vs Leaky Bucket: both cap the average rate. What is the observable difference to a *downstream* service, and when does each matter?
3. Why model the algorithm as a **Strategy** rather than an `if algo == "token": ...`? Name the axis of change and what a new algorithm costs under each design.
4. The registry (`key -> limiter`) and the per-key state are two different pieces of shared mutable state. Give a race for *each* and the lock that fixes it.
5. Why per-key locks instead of one global lock? What is the failure mode of a global lock at 1M keys and 100k rps?
6. Sliding Window Log is exact but O(limit) memory per key. Derive the total memory for 1M keys at limit=1000. Why is that unacceptable, and how does Sliding Window Counter fix it while staying ~accurate?
7. Why inject a `Clock`? Write the two-line test that proves Fixed Window's boundary bug — it is impossible without an injectable clock. Why?
8. A limiter must decide **fail-open** (allow on internal error) or **fail-closed** (deny). Which for a login endpoint, which for a search endpoint, and why?
9. Idle keys accumulate forever. Design the eviction policy. What invariant must hold so evicting a key never *wrongly resets* an active limiter?
1

… (see the full questions in the lesson file)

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
