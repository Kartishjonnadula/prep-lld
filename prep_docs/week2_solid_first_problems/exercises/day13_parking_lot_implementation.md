# Exercise Scratchpad — Day 13 — Parking Lot: Implementation, Concurrency & Trade-offs

> Lesson: `day13_parking_lot_implementation.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day13_parking_impl.md` or in chat.

1. **Strategy shape.** Write the `PricingStrategy` interface and two concretes (flat, hourly). Where is the strategy *injected* — into `Ticket`, or into `ParkingLot`? Why does the injection point matter? (Recall the existing file's mistake.)

2. **Locate the lock.** In your `park_vehicle`, mark the exact lines that must be atomic. Would locking only `spot.park()` fix the race? Why or why not?

3. **Lock granularity.** Global vs per-floor vs per-spot — pick one for the first implementation and justify. What's the scaling upgrade path?

4. **Ticket design.** Should `Ticket` be a `dataclass`? Mutable or frozen? It has a settable `exit_time`/`price` — how do you reconcile that with immutability preferences?

5. **Tests.** Design three tests: (a) fee correctness for hourly pricing, (b) a Strategy contract test all strategies must pass, (c) a concurrency test that would fail on the buggy version and pass on the fixed one. How do you *reliably* trigger the race in a test?

6. **Critique the existing file.** Read `../parking_lot.py`. Find at least four defects: pricing coupling, the singleton, thread-safety, and the `HourlyPricing()` construction bug. For each, say the principle violated and the fix.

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
