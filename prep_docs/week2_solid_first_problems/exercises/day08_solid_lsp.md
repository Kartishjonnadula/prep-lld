# Exercise Scratchpad — Day 08 — SOLID: The Liskov Substitution Principle (LSP)

> Lesson: `day08_solid_lsp.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work these in `exercises/day08_lsp.md` or in chat. I will critique before revealing.

**The exercise:** You are given this hierarchy.

```python
class Bird:
    def fly(self) -> None:
        print("flap flap")
    def eat(self) -> None:
        print("peck peck")

class Sparrow(Bird):
    pass

class Penguin(Bird):
    def fly(self) -> None:
        raise NotImplementedError("penguins can't fly")   # ← the smell
```

And a caller:

```python
def migrate(birds: list[Bird]) -> None:
    for b in birds:
        b.fly()   # explodes the moment a Penguin is in the list
```

1. **Name the violation precisely.** Which of the four rules (precondition / postcondition / invariant / history) does `Penguin.fly()` break, and how? Say it in one sentence a senior would accept.

2. **Why is `raise NotImplementedError` worse than it looks?** What does it force every caller of `fly()` to do? What does that do to the Open/Closed Principle?

3. **Is "add an `isinstance` check in `migrate`" a fix?** Argue both sides, then commit to a position.

4. **Model the real world correctly.** What is the *actual* shared capability here? Is it "being a Bird" or something narrower? Sketch a hierarchy or set of interfaces where no method ever needs to throw "unsupported."

5. **Where do abilities live?** Should `fly` be a method on a base class at all, or should "can fly" be a *capability/role* that only some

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
