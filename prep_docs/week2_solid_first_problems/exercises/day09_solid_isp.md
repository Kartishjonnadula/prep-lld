# Exercise Scratchpad — Day 09 — SOLID: The Interface Segregation Principle (ISP)

> Lesson: `day09_solid_isp.md`
> Write your answers BELOW each prompt **before** opening the lesson's
> collapsed "SOLUTION — open only after attempting" block.
> Then grade yourself with `../../SELF_ASSESSMENT.md` and log mistakes in
> `../../DESIGN_JOURNAL.md`.

---

## Guided Reasoning prompts (from the lesson)

Work in `exercises/day09_isp.md` or in chat.

**The exercise:** A team modeled a workforce like this.

```python
from abc import ABC, abstractmethod

class Worker(ABC):
    @abstractmethod
    def work(self) -> None: ...
    @abstractmethod
    def eat(self) -> None: ...
    @abstractmethod
    def sleep(self) -> None: ...

class HumanWorker(Worker):
    def work(self):  print("human working")
    def eat(self):   print("human eating")
    def sleep(self): print("human sleeping")

class RobotWorker(Worker):
    def work(self):  print("robot working")
    def eat(self):   raise NotImplementedError("robots don't eat")   # smell
    def sleep(self): raise NotImplementedError("robots don't sleep") # smell
```

And clients:

```python
def run_shift(w: Worker):          # only ever calls work()
    w.work()

def lunch_break(w: Worker):        # calls eat()
    w.eat()                        # explodes for a RobotWorker
```

1. **Name the smell and the principle.** Which methods does `RobotWorker` fail to honor, and why is `Worker` the wrong abstraction? Which two SOLID principles are being violated at once?

2. **Group by client need.** List every client and exactly which methods it calls. Which methods "travel together"? Use that to propose the interface split — don't just split every method blindly.

3. **Design the interfaces.** Sketch the role interfaces. Which does `HumanWorker`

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
