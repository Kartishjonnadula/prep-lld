# Exercise Scratchpad — Day 52 — Task Scheduler

> Lesson: `day52_task_scheduler.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Why a min-heap keyed by `next_run_at` rather than a sorted list or a plain queue? Give the complexity of "submit," "find next," and "pop next" for each.
2. Why does the dispatcher use `Condition.wait(timeout)` instead of `sleep(0.1)` in a loop? Name two concrete failures of the polling version.
3. A task is due in 60s. While the dispatcher sleeps, a new task due in 2s is scheduled. Walk the exact sequence that makes the dispatcher wake early and run the 2s task on time.
4. Why must the dispatcher re-check `heap[0]` in a `while` loop after waking, rather than trusting the task it peeked before sleeping?
5. Justify **Command** for tasks. What breaks if the scheduler instead had a giant `if task_type == ...`?
6. Cancellation: removing an arbitrary element from a heap is O(n). Design the O(log n)-friendly alternative and state its cost (memory / stale entries).
7. Retries make execution **at-least-once**. Give a scenario where a task runs twice, and state the property a command needs to be safe.
8. Two tasks are due at the exact same timestamp; one is priority 10, one priority 1. What must the heap key be so priority breaks the tie, and why include a monotonic sequence number?
9. Graceful shutdown: the dispatcher is asleep in `wait(timeout=60)` and 3 tasks are queued for workers. Describe a shutdown that (a) wakes the dispatcher immediately a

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
