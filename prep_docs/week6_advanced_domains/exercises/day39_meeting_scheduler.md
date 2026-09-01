# Exercise Scratchpad — Day 39 — Meeting Scheduler: Full LLD

> Lesson: `day39_meeting_scheduler.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Give the half-open overlap predicate. Why do back-to-back meetings (10–11, 11–12) *not* conflict under it?
2. Reduce "find a time all N attendees are free" to a set operation over intervals. What are the two primitive operations?
3. Walk the merge-intervals algorithm on: A busy [9–10, 13–14]; B busy [9:30–11]; window [9–17]. What are the common free slots for a 60-min meeting?
4. Why store a recurrence *rule* instead of materializing every occurrence? Give a concrete failure of materialization (e.g., "meets weekly forever").
5. How do you represent "delete just next Tuesday's instance" of a weekly meeting without affecting other weeks?
6. Room double-booking vs attendee double-booking — which is a hard block and which is a soft warning? Where does the lock go?
7. When would you replace the sorted busy-list with an **interval tree**? What query cost changes?
8. Two organizers both find the same 2pm room free and both click book. Show the interleaving and the fix.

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
