# Exercise Scratchpad — Day 51 — Pub/Sub + Event Bus

> Lesson: `day51_pubsub_event_bus.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Define Event Bus vs Pub/Sub in one sentence each. Give one system where you'd call it a "bus" and one where you'd call it "pub/sub," and why.
2. Why return a `Subscription` handle instead of unsubscribing by passing the same callback back? What problem does the handle solve for lambdas and bound methods?
3. Construct the precise interleaving where a concurrent `subscribe` during `publish` raises or silently skips a subscriber. Then give the snapshot fix and prove it closes the race.
4. Why must you *never* invoke a subscriber's handler while holding the topic lock? Give the deadlock scenario.
5. Sync delivery: a subscriber sleeps 5s. What is the publisher's latency, and who else is affected? Async: same subscriber sleeps 5s — what is the publisher's latency now, and what grows instead?
6. At-least-once requires idempotent handlers. Why? Give a concrete double-delivery scenario in the async design (worker crashes after invoke, before ack).
7. Bounded queue is full. Compare block / drop / reject-publish for (a) a metrics pipeline and (b) a payment-events pipeline. Which for each and why?
8. Ordering: with a thread pool of N workers draining one shared queue, is per-topic FIFO preserved? What partitioning restores it?
9. Graceful shutdown: a publisher is mid-publish and workers have queued events. Describe a shutdown that loses nothing.
10.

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
