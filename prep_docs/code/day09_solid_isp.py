"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day09_solid_isp.py   (executes embedded tests via a no-dep shim)
"""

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
