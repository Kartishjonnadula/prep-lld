# Exercise Scratchpad — Day 27 — Python Concurrency Deep-Dive

> Lesson: `day27_concurrency_deep_dive.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Is `counter += 1` atomic in CPython? Justify using the bytecode steps. Why doesn't the GIL save you?
2. When do threads speed up a Python program and when do they not? Give one workload for each and the right executor.
3. `Lock` vs `RLock`: write a two-line snippet that deadlocks with `Lock` but works with `RLock`. What does that tell you to check in a code review?
4. Why must `cond.wait()` be inside a `while predicate` loop and not an `if`? What goes wrong with `if`?
5. Design a bounded buffer with two `Condition`s (or one) — what predicate does a producer wait on? A consumer? Who do they `notify`?
6. A reader-writer lock must allow many readers OR one writer. What state do you track, and how do you prevent writer starvation?
7. Give a concrete lock-ordering deadlock with two accounts (tie to Day 25's transfer). State the fix precisely.
8. Why is `queue.Queue` usually safer than rolling your own lock + list for producer/consumer?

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
