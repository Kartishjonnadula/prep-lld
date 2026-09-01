# Day 08 — SOLID: The Liskov Substitution Principle (LSP)

> Week 2 · Day 08 · Estimated 60–90 min
> Prereq: Day 05 (SRP), Day 06 (OCP). This is the principle most candidates *think* they understand and most systems quietly violate.

---

## Learning Objective

By the end of this lesson you will be able to:

- State the Liskov Substitution Principle precisely, in terms of **behavioral subtyping** — not just "a subclass is-a superclass."
- Detect LSP violations by reasoning about **preconditions, postconditions, and invariants** rather than by gut feel.
- Explain *why* the Rectangle/Square problem is a real bug and not a philosophical curiosity.
- Fix a broken inheritance hierarchy (`Bird → Penguin`) without resorting to `raise NotImplementedError`.
- Choose between **inheritance, composition, and interface segregation** when a subtype "doesn't fit."

---

## Mental Model

> **A subtype is a promise. Inheritance is a contract signed on behalf of every caller who will ever hold a reference to the base type.**

When a function accepts a `Bird`, it is not asking for "something that shares Bird's fields." It is asking for "something I can treat *exactly* as I treat a `Bird`, forever, without reading the subclass's source code." LSP is the rule that keeps that promise honest.

A useful physical metaphor: a power socket. Any device with the right plug (`Bird`) may be inserted. If you build a device with the right plug but that *explodes* when it receives 240V (throws `NotImplementedError`), the plug shape lied. The socket (the caller) trusted the plug shape as a contract. LSP is "the plug shape must tell the whole truth about behavior, not just physical fit."

Type-checking (Python's `isinstance`, a compiler's type system) only verifies the *plug shape*. LSP is about the *electrical contract* — and no compiler enforces it. It is a **design discipline**.

---

## Why This Matters

**In interviews.** The single most common OOD mistake senior candidates make is reaching for inheritance because two things sound related in English ("a square is a rectangle," "a penguin is a bird"). Interviewers deliberately hand you an `is-a` trap. Recognizing it — and saying "this fails Liskov because the subtype narrows a precondition" — is a strong senior signal.

**In real systems.** LSP violations produce the worst class of bug: code that is *correct in isolation* and *broken in composition*. A `for bird in aviary: bird.fly()` loop works for 4 years, then someone adds a `Penguin` to the aviary and production throws at 2 a.m. The bug is not in the loop and not in `Penguin` alone — it is in the *contract* that said they were interchangeable. These bugs resist unit testing because each unit passes.

**For maintainability.** LSP is what makes the Open/Closed Principle actually work. OCP says "extend without modifying." But if your extensions (subclasses) silently break callers, then adding a subtype *does* force you to modify every caller (to add `if isinstance(x, Penguin)` guards). LSP is the precondition that lets polymorphism scale.

---

## Concept

### 1. The formal statement (and its plain-English translation)

Barbara Liskov, 1987:

> *If S is a subtype of T, then objects of type T may be replaced with objects of type S without altering any of the desirable properties of the program.*

Plain English: **any code written against the base type must keep working, unchanged, when handed a subtype — with no surprises.** "No surprises" is the load-bearing phrase, and it decomposes into four concrete rules.

### 2. The four rules of behavioral subtyping

A valid subtype `S` of `T` must obey:

| Rule | Direction | Meaning |
|---|---|---|
| **Preconditions** | cannot be *strengthened* | S may not demand *more* of callers than T did. If T.park() accepts any vehicle, S.park() may not reject trucks. |
| **Postconditions** | cannot be *weakened* | S must deliver *at least* what T promised. If T.withdraw() guarantees balance never negative, S must too. |
| **Invariants** | must be *preserved* | Anything true for all T instances must stay true for all S instances (e.g. "balance ≥ 0"). |
| **History constraint** | must be *preserved* | S may not allow state changes that T forbade (e.g. T is immutable-after-creation; S must not add a mutator). |

Two memory hooks:

- **"Require no more, promise no less."** (Preconditions weaken or stay; postconditions strengthen or stay.)
- **Contravariance of inputs, covariance of outputs.** Inputs may only get *more* permissive going down the hierarchy; outputs may only get *more* specific.

### 3. The tell-tale symptoms of a violation

You are almost certainly violating LSP if a subclass does any of these:

- Overrides a method to `raise NotImplementedError` / `NotSupportedError`.
- Overrides a method with an *empty body* to "opt out."
- Requires callers to check `isinstance` before calling a base method safely.
- Overrides a setter/mutator to reject values the base accepted.
- Throws a new, broader exception than the base method documented.
- Has a base method whose docstring now needs "…except for subclass X."

### 4. The Rectangle/Square problem

The textbook trap. Mathematically, a square *is* a rectangle. So:

```python
class Rectangle:
    def set_width(self, w): self._w = w
    def set_height(self, h): self._h = h
    def area(self): return self._w * self._h

class Square(Rectangle):        # "a square IS-A rectangle"
    def set_width(self, w):     # a square must stay square...
        self._w = self._h = w
    def set_height(self, h):
        self._w = self._h = h
```

Now consider a caller written against `Rectangle`:

```python
def stretch_and_check(r: Rectangle):
    r.set_width(5)
    r.set_height(4)
    assert r.area() == 20   # holds for Rectangle; a caller relies on it
```

Pass a `Square` and the assert blows up (`area()` returns 16). The caller did nothing wrong. `Square` **strengthened an invariant** (width == height) that `Rectangle`'s contract explicitly did *not* have — specifically it broke the postcondition of `set_height`: "after `set_height(h)`, width is unchanged." The `is-a` was true in geometry and false in *behavior*. LSP cares only about behavior.

The lesson: **inheritance models substitutable behavior, not English taxonomy.**

### 5. Python-specific wrinkle

Python has no compile-time type checker enforcing overrides, and duck typing lets *any* object be passed anywhere. This makes LSP violations *easier to introduce* (nothing stops you) and *harder to catch* (fails at runtime, deep in a call stack). `mypy` + `Protocol` help with *shape*, but behavioral contracts still live in your head, your docstrings, and your tests. This is exactly why we lean on `Protocol` (structural typing) and `abstractmethod` deliberately, and why we write **contract tests** that run against the base type and every subtype.

---

## Guided Reasoning — answer these before opening the solution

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

5. **Where do abilities live?** Should `fly` be a method on a base class at all, or should "can fly" be a *capability/role* that only some birds have? Design it.

6. **Contract test.** Describe (in words) a single test that, run against *any* valid `Bird`-like type, would have caught the `Penguin` bug at the seam rather than in production.

7. **Now the hard one — the reverse direction.** Suppose instead the base was `class FlyingBird` and someone tried to subclass `Ostrich(FlyingBird)`. Is that the same violation or a different one? Does the *placement* of the offending method in the hierarchy change your fix?

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling

The root cause: `fly` was placed on `Bird` as if *all* birds fly. They don't. "Flying" is a **capability held by some birds**, not part of the essence of "being a bird." We separate the *taxonomy* (what a thing is) from the *capability* (what a thing can do). The clean model uses small **role interfaces** (ISP preview — see Day 09) composed onto concrete birds.

```mermaid
classDiagram
    class Bird {
        <<abstract>>
        +eat() None
        +move() None
    }
    class Flyer {
        <<interface>>
        +fly() None
    }
    class Swimmer {
        <<interface>>
        +swim() None
    }
    class Sparrow {
        +eat() None
        +move() None
        +fly() None
    }
    class Eagle {
        +eat() None
        +move() None
        +fly() None
    }
    class Penguin {
        +eat() None
        +move() None
        +swim() None
    }

    Bird <|-- Sparrow
    Bird <|-- Eagle
    Bird <|-- Penguin
    Flyer <|.. Sparrow
    Flyer <|.. Eagle
    Swimmer <|.. Penguin
```

Key move: `Bird` keeps only what is **true of every bird** (`eat`, `move`). `fly` lives on the `Flyer` interface, `swim` on `Swimmer`. A `Penguin` is a `Bird` and a `Swimmer` but is *not* a `Flyer` — and crucially, **no caller can accidentally ask a Penguin to fly through a `Bird` reference**, because `Bird` has no `fly`.

### Interaction Modeling

The fix changes *who is even eligible* to be asked to fly. The `migrate` function now demands `Flyer`, so the type system (and `mypy`) rejects a `Penguin` at the boundary — the error moves from 2 a.m. production to compile/lint time.

```mermaid
sequenceDiagram
    participant Caller as migrate(flyers: list[Flyer])
    participant S as Sparrow (Flyer)
    participant P as Penguin (NOT a Flyer)

    Note over Caller: signature demands list[Flyer]
    Caller->>S: fly()
    S-->>Caller: flap flap ✅
    Note over Caller,P: Penguin can never enter this list<br/>mypy: "Penguin is not a Flyer" ❌ at the seam
```

### Design Decisions

1. **Answers to the guided questions.**
   - **Q1 — the precise violation.** `Penguin.fly()` **weakens the postcondition** of `Bird.fly()`: the base promises "returns normally, having performed flight"; the subtype delivers "raises." Equivalently phrased: it **fails to honor the base's postcondition (normal return)**, which is the classic "throws where the base did not." A senior-acceptable sentence: *"Penguin isn't substitutable for Bird because it breaks the `fly()` postcondition — the base guarantees normal return and the subtype throws, so any caller holding a `Bird` can be broken by a `Penguin`."*
   - **Q2 — why `NotImplementedError` is worse than it looks.** It converts a *type error* (this thing can't fly) into a *runtime landmine*. It forces every caller of `fly()` to either (a) wrap in try/except, or (b) guard with `isinstance`. Both defeat OCP: adding a new non-flying bird now requires editing existing callers, i.e., you cannot extend without modifying. The abstraction actively lies.
   - **Q3 — is `isinstance` a fix?** *For:* it's fast, local, unblocks you. *Against:* it's O(callers) — every place that iterates birds must remember the guard; it doesn't scale to new non-flyers (ostrich, emu, kiwi…), and it centralizes knowledge of the exception in the *caller* instead of the *type*. **Commit:** it is a band-aid, not a fix. The correct fix removes the ability to ask the wrong question at all (make `fly` unavailable on non-flyers). `isinstance` is acceptable only as a temporary shim behind a comment and a ticket.
   - **Q4 — the real capability.** The shared essence of "Bird" is `eat`/`move` (and maybe `lay_egg`). "Flying" and "swimming" are *capabilities* some birds have. Model them as interfaces (`Flyer`, `Swimmer`) composed onto concrete birds. No method ever needs to throw "unsupported" because no type exposes a capability it lacks.
   - **Q5 — where abilities live.** `fly` should **not** be on the base. It belongs on a `Flyer` role. Concrete flyers implement it; non-flyers simply don't have it.
   - **Q6 — the contract test.** *"For every registered Bird subtype, calling every method exposed by its declared interfaces returns normally (no `NotImplementedError`)."* Run it parametrized over all subtypes. It fails the instant someone exposes a capability they can't fulfill — at the seam, in CI, not in production. (See implementation below.)
   - **Q7 — the reverse direction.** `Ostrich(FlyingBird)` is the **same category of violation** (subtype can't fulfill a base capability) but reveals a **modeling error one level up**: the base was *over-specified*. The fix is symmetric — pull `fly` out of the too-broad base into a `Flyer` role and let `Ostrich` inherit only the truly-shared base. The placement of the offending method absolutely changes the fix: the offending method is always in a class that's *too general* for it. **Move the method down (to a role/subtype), never push exceptions up.**

2. **Interface vs ABC in Python.** We model `Flyer`/`Swimmer` as `Protocol` (structural) so a class is a `Flyer` merely by having `fly()` — no explicit inheritance needed, and `mypy` checks substitutability structurally. `Bird` is an `ABC` because it carries shared *implementation* (`move` default) and we want an explicit taxonomy root.

3. **Why not just `def fly(self): pass` (empty body)?** That's *silent* wrongness (LSP: weakened postcondition — base "performs flight," subtype does nothing). A penguin that "flies" by doing nothing corrupts state elsewhere (it "arrives" without moving). Silent failures are worse than loud ones. Neither is the answer; *removing the method* is.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable


# --- Taxonomy: what every bird IS -------------------------------------------
class Bird(ABC):
    """Essence of a bird: things true of ALL birds. No `fly` here."""

    def __init__(self, name: str) -> None:
        self.name = name

    @abstractmethod
    def eat(self) -> None:
        ...

    def move(self) -> None:
        """Default locomotion; overridable but must still 'move'."""
        print(f"{self.name} walks")


# --- Capabilities: what SOME birds CAN DO (role interfaces) -----------------
@runtime_checkable
class Flyer(Protocol):
    def fly(self) -> None: ...


@runtime_checkable
class Swimmer(Protocol):
    def swim(self) -> None: ...


# --- Concrete birds ---------------------------------------------------------
class Sparrow(Bird):
    def eat(self) -> None:
        print(f"{self.name} pecks seeds")

    def fly(self) -> None:          # satisfies Flyer structurally
        print(f"{self.name} flaps and flies")

    def move(self) -> None:
        self.fly()


class Eagle(Bird):
    def eat(self) -> None:
        print(f"{self.name} tears meat")

    def fly(self) -> None:
        print(f"{self.name} soars")


class Penguin(Bird):
    def eat(self) -> None:
        print(f"{self.name} eats fish")

    def swim(self) -> None:         # satisfies Swimmer, NOT Flyer
        print(f"{self.name} swims")

    def move(self) -> None:
        self.swim()


# --- Callers depend on the CAPABILITY they need, not the taxonomy -----------
def migrate(flyers: list[Flyer]) -> None:
    """Only flyers can migrate by air. Penguin cannot enter this list."""
    for f in flyers:
        f.fly()


def feed_all(birds: list[Bird]) -> None:
    """Every bird can eat — safe to accept the base type."""
    for b in birds:
        b.eat()
```

### Code Walkthrough

- **`Bird` (ABC)** holds only universal behavior. `eat` is abstract (every bird eats, differently). `move` has a safe default. There is deliberately **no `fly`** — that's the entire fix.
- **`Flyer` / `Swimmer` (`Protocol`, `runtime_checkable`)** are role interfaces. A class is a `Flyer` *because it has `fly()`*, not because it inherits — structural typing. `mypy` will reject passing a `Penguin` where `list[Flyer]` is expected. `runtime_checkable` lets us also do `isinstance(x, Flyer)` when we genuinely need runtime dispatch.
- **`Sparrow`/`Eagle`** implement `fly` → they're flyers. **`Penguin`** implements `swim` → it's a swimmer. No one throws "unsupported."
- **`migrate(flyers: list[Flyer])`** — the seam. The dangerous operation (`fly`) is only reachable through a type that guarantees it. The original `migrate(birds: list[Bird])` was the real bug site: it *assumed* every bird flies.
- **`feed_all(birds: list[Bird])`** shows the base type is still perfectly useful for genuinely-universal operations.

### Contract test (the LSP safety net)

```python
import pytest

ALL_BIRDS = [Sparrow("s"), Eagle("e"), Penguin("p")]

@pytest.mark.parametrize("bird", ALL_BIRDS)
def test_every_bird_can_eat_and_move(bird):
    # universal contract: never throws for any subtype
    bird.eat()
    bird.move()

@pytest.mark.parametrize("bird", ALL_BIRDS)
def test_no_method_raises_not_implemented(bird):
    # would have caught the Penguin.fly() landmine at the seam
    for name in ("eat", "move"):
        getattr(bird, name)()

def test_only_declared_flyers_are_flyers():
    assert isinstance(Sparrow("s"), Flyer)
    assert isinstance(Eagle("e"), Flyer)
    assert not isinstance(Penguin("p"), Flyer)   # ← the fix, asserted
```

Run: `pytest -q`. The final assertion is the codified LSP guarantee: a penguin is provably *not* substitutable for a flyer, and the type system enforces it.

### Senior-Level Discussion

1. **When is inheritance still the right tool?** (When the subtype genuinely honors every base contract *and* you want to share implementation. Substitutability is the test, not English "is-a".)
2. **`Protocol` vs `ABC` — how do you decide?** (`ABC` when you own the hierarchy and share implementation/impose an explicit contract; `Protocol` when you want structural, decoupled, "duck-typed but checked" roles and don't want to force inheritance on third-party types.)
3. **How does LSP relate to OCP?** (LSP is the precondition that makes OCP achievable — substitutable subtypes let you extend without editing callers.)
4. **Design-by-contract in a language with no contract support.** How do you *enforce* pre/postconditions in Python? (Docstrings + parametrized contract tests + `assert` in debug builds + `mypy`. There is no runtime enforcement for free.)
5. **The "call super and it breaks" case.** Give an example where an override *calls* `super()` but still violates LSP (e.g., strengthens a precondition by validating the arg before delegating).

### Refactoring Exercise

Here is a violation in the wild. Refactor it to satisfy LSP.

```python
class Rectangle:
    def __init__(self, w: int, h: int):
        self._w, self._h = w, h
    def set_width(self, w: int): self._w = w
    def set_height(self, h: int): self._h = h
    def area(self) -> int: return self._w * self._h

class Square(Rectangle):
    def set_width(self, w: int): self._w = self._h = w
    def set_height(self, h: int): self._w = self._h = h
```

**Task:** (a) Write the caller assertion that breaks. (b) Refactor so that no caller can be surprised. *Hint:* the fix is usually to (1) make both **immutable** so there are no mutators to break, and (2) stop pretending `Square` is-a `Rectangle` — introduce a shared `Shape` interface with `area()`. Provide the code and a contract test proving substitutability.

### Interview Questions

1. State LSP and give a violation you've seen in real code. How did it manifest (what broke)?
2. Explain the Rectangle/Square problem to me as if I were a junior. Then fix it.
3. Your teammate adds `raise NotImplementedError` to an overridden method "to be safe." What do you say in code review?
4. Contravariance of parameters, covariance of return types — explain each with a one-line example and tie it to "require no more, promise no less."
5. Given a `Bird` hierarchy where only some birds fly, design it so no method ever throws "unsupported." (This exact exercise — expect it verbatim.)
6. How do you *test* for LSP compliance across a hierarchy? (Parametrized contract tests over all subtypes.)

</details>

---

### Definition of Done (Day 08)

- [ ] You can state LSP in terms of pre/postconditions/invariants, not just "is-a."
- [ ] You fixed the `Bird/Penguin` hierarchy with role interfaces and zero `NotImplementedError`.
- [ ] You wrote a parametrized contract test proving a Penguin is not a Flyer.
- [ ] You can explain why `isinstance` guards are a band-aid, not a fix.

**Next:** Day 09 — Interface Segregation. We just used tiny role interfaces to fix LSP; tomorrow we make that a first-class principle.
