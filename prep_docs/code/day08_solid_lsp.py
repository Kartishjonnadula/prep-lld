"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day08_solid_lsp.py   (executes embedded tests via a no-dep shim)
"""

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


# --- minimal no-dependency test shim (auto-appended for standalone running) ---
if __name__ == "__main__":
    import sys, types, traceback, inspect
    _g = dict(globals())
    _tests = [(_n,_f) for _n,_f in _g.items()
              if _n.startswith("test_") and callable(_f)]
    if not _tests:
        print("module imported OK (no test_ functions found).")
    else:
        _passed=_failed=0
        for _n,_f in _tests:
            try:
                if len(inspect.signature(_f).parameters)==0:
                    _f()
                    _passed+=1; print(f"PASS {_n}")
                else:
                    print(f"SKIP {_n} (needs fixtures)")
            except Exception:
                _failed+=1; print(f"FAIL {_n}"); traceback.print_exc()
        print(f"\n{_passed} passed, {_failed} failed")
        sys.exit(1 if _failed else 0)
