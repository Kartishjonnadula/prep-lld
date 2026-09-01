"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day29_command_pattern.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from typing import List


class Command(ABC):
    """A request turned into an object: knows how to do and undo itself."""
    @abstractmethod
    def execute(self) -> None: ...
    @abstractmethod
    def undo(self) -> None: ...


class Document:
    """Receiver — the only thing that actually mutates text."""
    def __init__(self, text: str = "") -> None:
        self._text = text

    def insert(self, pos: int, s: str) -> None:
        if not (0 <= pos <= len(self._text)):
            raise IndexError(f"insert pos {pos} out of range")
        self._text = self._text[:pos] + s + self._text[pos:]

    def delete(self, pos: int, n: int) -> str:
        """Delete n chars at pos; return what was removed (needed for undo)."""
        if not (0 <= pos <= len(self._text)) or pos + n > len(self._text):
            raise IndexError(f"delete pos {pos} len {n} out of range")
        removed = self._text[pos:pos + n]
        self._text = self._text[:pos] + self._text[pos + n:]
        return removed

    def content(self) -> str:
        return self._text


class InsertCommand(Command):
    def __init__(self, doc: Document, pos: int, text: str) -> None:
        self._doc, self._pos, self._text = doc, pos, text

    def execute(self) -> None:
        self._doc.insert(self._pos, self._text)

    def undo(self) -> None:
        self._doc.delete(self._pos, len(self._text))


class DeleteCommand(Command):
    def __init__(self, doc: Document, pos: int, length: int) -> None:
        self._doc, self._pos, self._length = doc, pos, length
        self._removed: str = ""          # captured at execute time

    def execute(self) -> None:
        self._removed = self._doc.delete(self._pos, self._length)

    def undo(self) -> None:
        self._doc.insert(self._pos, self._removed)


class MacroCommand(Command):
    """A command composed of commands (Composite)."""
    def __init__(self, commands: List[Command]) -> None:
        self._commands = commands

    def execute(self) -> None:
        for c in self._commands:
            c.execute()

    def undo(self) -> None:
        for c in reversed(self._commands):   # reverse order is essential
            c.undo()


class History:
    """Invoker — owns the undo/redo stacks. Stays deliberately dumb."""
    def __init__(self) -> None:
        self._undo: List[Command] = []
        self._redo: List[Command] = []

    def do(self, cmd: Command) -> None:
        cmd.execute()
        self._undo.append(cmd)
        self._redo.clear()               # a new action forks the timeline

    def undo(self) -> None:
        if not self._undo:
            return
        cmd = self._undo.pop()
        cmd.undo()
        self._redo.append(cmd)

    def redo(self) -> None:
        if not self._redo:
            return
        cmd = self._redo.pop()
        cmd.execute()
        self._undo.append(cmd)


# A "Replace" is just a macro: delete then insert.
def make_replace(doc: Document, pos: int, length: int, new_text: str) -> MacroCommand:
    return MacroCommand([DeleteCommand(doc, pos, length),
                         InsertCommand(doc, pos, new_text)])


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
