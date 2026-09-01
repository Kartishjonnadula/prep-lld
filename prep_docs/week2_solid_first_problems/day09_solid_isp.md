# Day 09 — SOLID: The Interface Segregation Principle (ISP)

> Week 2 · Day 09 · Estimated 60–90 min
> Prereq: Day 08 (LSP). Yesterday we fixed a bad hierarchy with tiny role interfaces. Today we make "keep interfaces small and client-specific" a principle in its own right.

---

## Learning Objective

By the end of this lesson you will be able to:

- State the Interface Segregation Principle and explain the difference between an interface's *provider* and its *clients*.
- Recognize a **fat interface** and the "forced to implement methods I don't need" smell.
- Split a fat interface into **role interfaces** driven by *what each client actually calls*.
- Use Python's `Protocol` for structural, decoupled ISP — and know when `ABC` is better.
- Explain the deep link between ISP and LSP: fat interfaces *cause* LSP violations.

---

## Mental Model

> **Interfaces are ordered by the client, not by the provider. A menu should list only dishes this diner can order — not everything the kitchen can theoretically cook.**

The classic image: a printer control panel. A photocopier has print, scan, fax, staple. If you hand a *simple print job* a remote control with 40 buttons, 37 of which do nothing (or error), you've coupled that job to fax hardware it will never touch. ISP says: give each client a remote with exactly the buttons it needs. When the fax module is removed for maintenance, the print job's remote is unaffected — because it never referenced fax at all.

Reframe: **an interface is a contract between a client and a provider. The client should not have to know about — or depend on — methods it does not use.** The unit of dependency is the *method*, not the class.

---

## Why This Matters

**In interviews.** ISP shows up as the "God interface" trap: an interviewer gives you a `Machine` with `print/scan/fax/staple` or a `Worker` with `work/eat/sleep`, then adds a client that can only do *some* of it. Splitting it correctly — and articulating *why* (clients depend only on what they use) — is a senior signal. Bonus points for connecting it to LSP.

**In real systems.** Fat interfaces are a coupling amplifier. Every client of a 20-method interface *recompiles/retests/redeploys* when any of the 20 methods changes signature — even clients that use only 2 of them. In Python (no compilation) the pain is subtler but real: mocking in tests requires stubbing all 20; a change to one method's contract can ripple through unrelated code; and implementers are forced to write `raise NotImplementedError` bodies (which, from Day 08, is an LSP time-bomb).

**The ISP↔LSP link (say this in interviews).** A fat interface *forces* some implementers to stub methods they can't fulfill → those stubs throw or no-op → that's an LSP violation. **ISP prevents LSP violations by never handing a class a method it can't honor.** The `Worker/Robot` exercise below is literally the `Bird/Penguin` problem in interface form.

---

## Concept

### 1. The statement

Robert Martin:

> *Clients should not be forced to depend on methods they do not use.*

The key word is **forced**. If a class implements an interface, and the interface has methods irrelevant to that class, the class is *forced* to provide (usually broken) implementations, and any client holding that interface is *forced* to depend on the irrelevant surface area.

### 2. What "fat interface" looks like

```python
class MultiFunctionDevice(ABC):
    @abstractmethod
    def print(self, doc): ...
    @abstractmethod
    def scan(self, doc): ...
    @abstractmethod
    def fax(self, doc): ...
    @abstractmethod
    def staple(self, doc): ...
```

A `SimplePrinter` can only print. To satisfy this interface it must implement `scan/fax/staple` — as throws or no-ops. Every symptom from Day 08 reappears. The interface is "fat" because it bundles four *unrelated capabilities* that no single simple client needs together.

### 3. Role interfaces (the fix)

Split by **capability / role**, guided by *how clients group their calls*:

```python
class Printer(Protocol):
    def print(self, doc) -> None: ...

class Scanner(Protocol):
    def scan(self, doc) -> None: ...

class Fax(Protocol):
    def fax(self, doc) -> None: ...
```

A `SimplePrinter` implements only `Printer`. A full `Photocopier` implements all three (via composition). A client that only prints declares `def job(p: Printer)` and is forever insulated from scan/fax changes.

**How fine-grained?** Segregate by *cohesive role*, not by individual method for its own sake. The driver is: *"Do these methods always change together and get used together by the same clients?"* If yes, keep them in one interface. If a subset of clients uses only a subset of methods, split there. Over-segregation (one interface per method) is its own smell — you get interface soup.

### 4. Python's `Protocol` is ISP-native

Structural typing means a class satisfies `Printer` *just by having `print()`* — no declaration, no inheritance, no coupling to a base. This is ISP's dream: clients define the *minimal* interface they need (`Printer`), and any object that fits works, with `mypy` checking it. Compare to `ABC`, where the implementer must *explicitly* inherit and thus knows about your interface.

- **Use `Protocol`** when clients should define their own minimal needs and you want zero coupling / duck-typing-with-checks (the common ISP case).
- **Use `ABC`** when you own the hierarchy, want shared implementation, or want to *force* implementers to acknowledge the contract explicitly.

### 5. ISP vs SRP — not the same

SRP is about a *class* having one reason to change. ISP is about an *interface* not forcing clients to depend on unused methods. They rhyme (both fight bloat) but operate on different units: SRP on the implementation's cohesion, ISP on the *client-facing contract's* granularity. A class can be perfectly SRP-compliant behind a fat interface, and vice versa.

---

## Guided Reasoning — answer these before opening the solution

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

3. **Design the interfaces.** Sketch the role interfaces. Which does `HumanWorker` implement? Which does `RobotWorker`? Draw the class diagram.

4. **Fix the client signatures.** Rewrite `run_shift` and `lunch_break` so a `RobotWorker` *cannot* be passed to something it can't fulfill. What's the type of each parameter now?

5. **`Protocol` vs `ABC` here.** Would you model these roles as `Protocol` or `ABC`? Justify. Does your answer change if `HumanWorker` and `RobotWorker` come from a third-party library you can't modify?

6. **Composition angle.** A `Human` has a `Workable` behavior, an `Eatable` behavior, a `Sleepable` behavior. Is there a case for *composing* behavior objects instead of implementing interfaces directly? When would you reach for that?

7. **Prove it.** Describe the test that proves a `RobotWorker` is a `Workable` but is provably *not* an `Eatable` — mirroring yesterday's Penguin-is-not-a-Flyer test.

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling

Split the fat `Worker` into three cohesive **role interfaces** grouped by capability. Concrete workers implement only the roles they can honor. `HumanWorker` implements all three; `RobotWorker` implements only `Workable`.

```mermaid
classDiagram
    class Workable {
        <<interface>>
        +work() None
    }
    class Eatable {
        <<interface>>
        +eat() None
    }
    class Sleepable {
        <<interface>>
        +sleep() None
    }
    class HumanWorker {
        +work() None
        +eat() None
        +sleep() None
    }
    class RobotWorker {
        +work() None
    }

    Workable <|.. HumanWorker
    Eatable  <|.. HumanWorker
    Sleepable <|.. HumanWorker
    Workable <|.. RobotWorker
```

Clients now depend on the *narrowest* role they need:

```mermaid
classDiagram
    class run_shift {
        +run_shift(w: Workable)
    }
    class lunch_break {
        +lunch_break(w: Eatable)
    }
    run_shift ..> Workable : depends on
    lunch_break ..> Eatable : depends on
```

### Interaction Modeling

The critical property: a `RobotWorker` can be handed to `run_shift` but **cannot be handed to `lunch_break`** — `mypy` rejects it at the boundary, so the `NotImplementedError` can never be reached.

```mermaid
sequenceDiagram
    participant Sched as Scheduler
    participant R as RobotWorker (Workable, not Eatable)

    Sched->>R: run_shift(R)  ✅ (R is Workable)
    R-->>Sched: works
    Note over Sched,R: lunch_break(R) ❌ mypy: RobotWorker is not Eatable<br/>error caught at the seam, not at runtime
```

### Design Decisions

**Answers to the guided questions.**

- **Q1 — smell & principles.** `RobotWorker` fails `eat` and `sleep`. `Worker` is wrong because it bundles three *independent capabilities* and asserts every worker has all three. **Two principles violated:** ISP (robot forced to depend on/implement methods it doesn't use) *and* LSP (the stubbed methods throw, breaking substitutability for any client holding a `Worker`). This is the Penguin problem wearing an interface costume.

- **Q2 — group by client need.** `run_shift → {work}`; `lunch_break → {eat}`; a hypothetical `night_shift → {sleep}`. The methods do **not** travel together across clients, which is exactly the evidence to split them. Grouping: `Workable{work}`, `Eatable{eat}`, `Sleepable{sleep}`. (If some client always used `eat`+`sleep` together, `LivingNeeds{eat,sleep}` could be justified — but no such client exists here.)

- **Q3 — interfaces.** As diagrammed: `Workable`, `Eatable`, `Sleepable`. `HumanWorker` implements all three; `RobotWorker` implements only `Workable`.

- **Q4 — client signatures.** `def run_shift(w: Workable)` and `def lunch_break(w: Eatable)`. Now the *type of the parameter* encodes the requirement, and passing a `RobotWorker` to `lunch_break` is a static error. The unsafe call is unreachable.

- **Q5 — Protocol vs ABC.** Prefer **`Protocol`**: the roles are pure behavioral contracts with no shared implementation, and structural typing means clients state minimal needs without forcing inheritance. **Third-party twist:** if `HumanWorker`/`RobotWorker` are external classes you can't edit, `Protocol` is the *only* option that works — a class satisfies a `Protocol` structurally without inheriting it, so you can retrofit role interfaces onto code you don't own. `ABC` would require editing the classes to add `class RobotWorker(Workable)`. This is `Protocol`'s killer feature for ISP.

- **Q6 — composition.** Yes, there's a real case: if the *behaviors* are complex, reused, and vary independently (e.g., different eating strategies), model them as injected behavior objects (`self._eating: EatingBehavior`) — composition over inheritance, Strategy-flavored. Reach for it when behavior needs to *vary at runtime* or be *shared across unrelated types*. For simple role marking, plain `Protocol` implementation is lighter; don't over-engineer.

- **Q7 — the proof.** A parametrized test asserting `isinstance(robot, Workable)` is `True` and `isinstance(robot, Eatable)` is `False` (with `@runtime_checkable` protocols), plus a `mypy` check that `lunch_break(robot)` fails to type-check.

**Why not one `LivingBeing(Eatable, Sleepable)` combo?** Only if a client always uses eat+sleep together. Absent that evidence, combining them re-introduces a (smaller) fat interface. Segregate to the coarseness the *clients* justify — no finer, no coarser.

### Python Implementation

```python
from __future__ import annotations
from typing import Protocol, runtime_checkable


# --- Role interfaces (segregated by capability) -----------------------------
@runtime_checkable
class Workable(Protocol):
    def work(self) -> None: ...


@runtime_checkable
class Eatable(Protocol):
    def eat(self) -> None: ...


@runtime_checkable
class Sleepable(Protocol):
    def sleep(self) -> None: ...


# --- Concrete workers implement ONLY the roles they can honor ---------------
class HumanWorker:                 # Workable + Eatable + Sleepable
    def __init__(self, name: str) -> None:
        self.name = name

    def work(self) -> None:  print(f"{self.name} is working")
    def eat(self) -> None:   print(f"{self.name} is eating")
    def sleep(self) -> None: print(f"{self.name} is sleeping")


class RobotWorker:                 # Workable ONLY — no eat/sleep at all
    def __init__(self, unit_id: str) -> None:
        self.unit_id = unit_id

    def work(self) -> None:  print(f"Robot {self.unit_id} is working")
    # deliberately NO eat/sleep — not stubs, not throws: simply absent.


# --- Clients depend on the narrowest role they actually use -----------------
def run_shift(w: Workable) -> None:
    w.work()

def lunch_break(w: Eatable) -> None:
    w.eat()

def night_shift(w: Sleepable) -> None:
    w.sleep()
```

### Code Walkthrough

- **Three `Protocol`s**, one per capability, `runtime_checkable` so we can assert membership at runtime in tests.
- **`HumanWorker`** structurally satisfies all three — no explicit inheritance needed. `mypy` infers it fits `Workable`, `Eatable`, `Sleepable`.
- **`RobotWorker`** has *only* `work`. Crucially, it does **not** define `eat`/`sleep` even as throws. The methods are *absent*, so the type system knows a robot is not `Eatable`. Contrast the original, where `eat` existed but threw — present-but-broken is the worst of both worlds.
- **Client signatures** encode requirements: `lunch_break(w: Eatable)` can never receive a `RobotWorker`. The runtime error is *designed out*, not guarded against.

### Contract test

```python
import pytest

def test_human_satisfies_all_roles():
    h = HumanWorker("Ada")
    assert isinstance(h, Workable)
    assert isinstance(h, Eatable)
    assert isinstance(h, Sleepable)

def test_robot_is_workable_but_not_eatable_or_sleepable():
    r = RobotWorker("R2D2")
    assert isinstance(r, Workable)
    assert not isinstance(r, Eatable)      # the ISP guarantee, asserted
    assert not isinstance(r, Sleepable)

def test_clients_only_call_honored_methods():
    run_shift(RobotWorker("R2D2"))         # fine: robot is Workable
    run_shift(HumanWorker("Ada"))          # fine
    lunch_break(HumanWorker("Ada"))        # fine
    # lunch_break(RobotWorker("R2D2"))     # mypy error; would raise at runtime
```

The `not isinstance(r, Eatable)` assertion is ISP, codified: the robot provably does not carry a capability it can't honor.

### Senior-Level Discussion

1. **How fine is too fine?** When does interface segregation become "interface soup"? (When you split methods that always change and are used together — you pay declaration overhead for no decoupling gain. Segregate by cohesive client-facing role.)
2. **ISP in a dynamic language.** Python doesn't force you to declare interfaces at all — duck typing "just works." So why bother with `Protocol`? (Documentation, `mypy` safety, explicit minimal contracts, refactor-safety, and it makes ISP violations *visible*.)
3. **Retrofitting roles onto third-party code.** Show how `Protocol` lets you define `Eatable` and treat an external class as `Eatable` without touching it. Why is this impossible with `ABC` + inheritance?
4. **The ISP→LSP causal chain.** Argue that ISP is partly *preventive* for LSP. Where does the causality break down (a fat interface that happens to fit all implementers)?
5. **Interfaces vs capabilities at scale.** In a plugin system with 50 plugins each supporting a different subset of 10 features, how do you model capability discovery? (Role protocols + capability queries / feature flags, not one fat plugin base.)

### Refactoring Exercise

Given this real fat interface, segregate it. Identify the clients first, then split.

```python
class CloudStorage(ABC):
    @abstractmethod
    def upload(self, path, data): ...
    @abstractmethod
    def download(self, path): ...
    @abstractmethod
    def delete(self, path): ...
    @abstractmethod
    def generate_signed_url(self, path, ttl): ...   # only some backends support
    @abstractmethod
    def set_bucket_policy(self, policy): ...         # admin-only
    @abstractmethod
    def enable_versioning(self): ...                 # admin-only, some backends
```

**Task:** A read-only report generator only needs `download`. An uploader needs `upload/download`. An admin console needs the policy/versioning ops. A local-disk backend can't do signed URLs or bucket policies. (a) List clients → methods. (b) Propose role interfaces (`Reader`, `Writer`, `Admin`, `SignedUrlProvider`, …). (c) Show the local-disk backend implementing only what it can. (d) Write a contract test proving the local backend is a `Reader`/`Writer` but not an `Admin`.

### Interview Questions

1. State ISP. Give a fat interface you've encountered and how you'd split it.
2. `Worker{work, eat, sleep}` with a robot that can't eat/sleep — segregate it. (This exact exercise.)
3. How does ISP relate to LSP? Show how a fat interface *causes* an LSP violation.
4. `Protocol` vs `ABC` for interfaces in Python — decision criteria?
5. How do you avoid over-segregation? What's the granularity rule?
6. You can't modify a third-party class but need to treat it as implementing your interface. How? (Structural `Protocol`.)

</details>

---

### Definition of Done (Day 09)

- [ ] You split `Worker` into role interfaces driven by *client needs*, not by rote.
- [ ] `RobotWorker` implements only `Workable` — no stubs, no throws.
- [ ] Client signatures use the narrowest role; unsafe calls fail at type-check time.
- [ ] You can explain the ISP→LSP causal chain and the `Protocol` third-party advantage.

**Next:** Day 10 — Dependency Inversion + Dependency Injection. We keep depending on abstractions, now at the *module wiring* level.
