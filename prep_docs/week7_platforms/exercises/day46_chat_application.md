# Exercise Scratchpad — Day 46 — Chat Application: Full LLD

> Lesson: `day46_chat_application.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

1. Why unify 1:1 and group under one `Conversation` instead of two classes? What's the 1:1 special-case cost if you don't?
2. Group chat: Mediator or Observer? Defend your choice. Could you argue it's both? Where does each apply?
3. Why must delivery state be tracked **per recipient** rather than one state on the message? Give the group-chat scenario that breaks a single flag.
4. An offline user has 200 queued messages and comes online. Whose responsibility is flushing, and in what order must they arrive?
5. Two users send into the same group at nearly the same time. What must be true about ordering and about the fan-out data structures under threads?
6. Why is SENT→DELIVERED→READ modeled as forward-only with guarded transitions rather than free assignment? What bug does the guard prevent?
7. Where does the actual network push live so that swapping websockets for push notifications changes one class?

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
