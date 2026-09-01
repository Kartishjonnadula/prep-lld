# Exercise Scratchpad — Day 11 — Coupling & Cohesion + UML Basics

> Lesson: `day11_coupling_cohesion_uml.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day11_uml.md` or in chat.

**The exercise — system description.** Model this domain as a UML class diagram, choosing the correct relationship type for each link and adding multiplicities:

> A **Library** contains many **Books**. Each **Book** has one **Author** (authors exist independently of any library and may write for many books). A **Member** can borrow multiple **Books**; borrowing creates a **Loan** record linking one member to one book with a due date. The **Library** runs a **FineCalculator** to compute overdue fines — it only calls the calculator's `compute(loan)` method when returning a book. Every **Book** and **Magazine** is a kind of **CatalogItem** (shares `title`, `id`). The **FineCalculator** is an interface; the library uses a concrete `StandardFineCalculator`.

For each pair, decide the relationship and defend it:

1. **Library ↔ Book** — composition, aggregation, or association? If the library is deleted, do the books cease to exist? What's the multiplicity?

2. **Book ↔ Author** — which relationship, and why does "authors exist independently" matter? Multiplicity on each end?

3. **Member ↔ Book (borrowing) and the Loan** — is `Loan` an *association class* / reified relationship? Model it. Why not just a direct `Member → Book` link?

4. **Library ↔ FineCalculator** — association or dependency? The library only *calls* `compute(loan)` dur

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
