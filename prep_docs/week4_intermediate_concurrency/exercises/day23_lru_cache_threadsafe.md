# Exercise Scratchpad — Day 23 — LRU Cache: Thread-Safety

> Lesson: `day23_lru_cache_threadsafe.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. List every piece of shared mutable state in the Day 22 design. For each, name which public methods write it.
2. Construct a precise interleaving of two `get` calls that corrupts the doubly linked list. Show it as an ordered sequence of pointer writes from both threads.
3. The capacity check is a **check-then-act**. Write the interleaving that produces `len == capacity + 1`.
4. State the four invariants of the cache. For each race you found, say which invariant it breaks.
5. Why can't `get` take only a *shared read* lock? Answer in one sentence, then propose a design change that would make a shared read lock valid.
6. `Lock` vs `RLock`: which does this design need, and under exactly what refactor would the answer change?
7. You have a 32-core box and a global `Lock` is the bottleneck. Give two designs that increase throughput and state what each costs (semantics or memory).
8. Does the GIL make the cache thread-safe? Explain what the GIL does and does not protect.
9. Design a test that reliably *fails* on the unlocked version. Why is asserting on final `len` more reliable than asserting on values?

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
