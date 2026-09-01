# Exercise Scratchpad — DAY 3 — Composition vs Inheritance

> Lesson: `day03_composition_vs_inheritance.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Requirement:

> **"Build a notification system. Today we support Email, SMS, and Push. A single
> notification may need to be delivered over more than one channel. Each channel has its
> own delivery mechanism and its own retry policy. More channels are coming."**

Answer in `exercises/day03_notification.md` or in chat:

1. Draw the inheritance design (`EmailNotification`, etc.). List **three** concrete
   requirements above that break it.
2. Redesign with composition. What is the *thing* that varies, and what object should
   `Notification` **have** rather than **be**?
3. Where does **retry policy** live? Is it part of the channel, or a separate composed
   part? Argue it.
4. Give one place in this system where inheritance *is* still appropriate.

I'll critique before revealing the model.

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
