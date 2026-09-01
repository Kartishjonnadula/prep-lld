# Exercise Scratchpad — Day 53 — In-Memory File System

> Lesson: `day53_file_system.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Answer before opening the solution.

1. Why is this a Composite problem specifically? Name the "part," the "whole," and the operation that must treat them uniformly. What would the code look like *without* Composite?
2. Which members belong on `Node`, which only on `File`, which only on `Directory`? Defend the "safe" split against the "transparent" one.
3. `find` and `du` recurse the whole subtree. Show how the recursion "falls out of the structure" — i.e., why you don't write a type switch at each level.
4. Why is path resolution a separate responsibility from the tree? What bloats if you put `resolve` on `Directory`?
5. Resolve `/a/./b/../c` step by step. What is `..` from root? What error if `b` is a file?
6. `mkdir /a/b/c` when `/a` doesn't exist — mkdir -p semantics. What is the resolution + creation sequence, and what's the invariant on intermediate nodes?
7. `rm` of a non-empty directory: what does `rm` vs `rm -r` mean, and how does the recursion terminate? Who updates the parent's children map?
8. `write` to an existing file vs a new file vs a path whose parent is a file — three cases, three outcomes. Enumerate them.
9. Where does a `find(predicate)` traversal belong — on `Directory`, on `FileSystem`, or as a **Visitor**? Argue for Visitor and say what it decouples.
10. Two threads `mkdir` the same new path concurrently. Give the race and the lock that fixes it. Then: `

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
