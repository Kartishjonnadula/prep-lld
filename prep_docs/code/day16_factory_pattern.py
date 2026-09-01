"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day16_factory_pattern.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from typing import Protocol, Callable


class Notifier(Protocol):
    def send(self, to: str, msg: str) -> None: ...


class _Registry:
    def __init__(self) -> None:
        self._factories: dict[str, Callable[[], Notifier]] = {}

    def register(self, key: str, factory: Callable[[], Notifier]) -> None:
        self._factories[key] = factory

    def create(self, key: str) -> Notifier:
        try:
            return self._factories[key]()
        except KeyError:
            raise ValueError(f"Unknown channel: {key!r}")


notifiers = _Registry()


# Concrete products register themselves — zero edits to the factory on add.
class EmailNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[email] {to}: {msg}")

class SMSNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[sms] {to}: {msg}")

class PushNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[push] {to}: {msg}")

notifiers.register("EMAIL", EmailNotifier)
notifiers.register("SMS", SMSNotifier)
notifiers.register("PUSH", PushNotifier)


# Every call site is now trivial and coupling-free:
def signup(channel: str, contact: str) -> None:
    notifiers.create(channel).send(contact, "Welcome!")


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
