# Exercise Scratchpad — Day 10 — SOLID: Dependency Inversion Principle (DIP) + Dependency Injection

> Lesson: `day10_solid_dip.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day10_dip.md` or in chat.

**The exercise:** Here is the offending code.

```python
class MySQLDatabase:
    def __init__(self):
        self.conn = connect("mysql://prod-host:3306/orders")  # real connection!
    def insert_order(self, order: dict) -> int:
        # ... executes SQL, returns new id
        ...

class OrderService:
    def __init__(self):
        self.db = MySQLDatabase()          # ← hardcoded concrete, connects on init

    def place_order(self, customer_id: int, items: list) -> int:
        total = sum(i["price"] * i["qty"] for i in items)
        order = {"customer_id": customer_id, "items": items, "total": total}
        return self.db.insert_order(order)
```

1. **Enumerate the problems.** List everything wrong with `OrderService` from a DIP/testing/extensibility standpoint. There are at least five distinct issues.

2. **Try to test it — out loud.** Write (in words) how you'd unit-test `place_order`'s total-calculation logic *as written*. What do you have to do? Why is that bad?

3. **Design the abstraction.** What should the interface be called and what methods should it have? In *whose* vocabulary — MySQL's or the order domain's? Should it be `execute(sql)` or `save(order)`? Why does that choice matter?

4. **Invert.** Redraw the dependency arrows. Who owns the interface? Where does `MySQLDatabase` sit now? Draw the class diagram.

5.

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
