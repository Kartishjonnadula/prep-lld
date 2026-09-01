"""Auto-extracted runnable code from day31_text_editor_implementation.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional, Dict


# ---------- Buffer abstraction (the deferred data-structure choice) ----------
class TextBuffer(ABC):
    @abstractmethod
    def insert(self, pos: int, s: str) -> None: ...
    @abstractmethod
    def delete(self, pos: int, n: int) -> str: ...
    @abstractmethod
    def text(self) -> str: ...


class ListBuffer(TextBuffer):
    """Simplest buffer: a Python list of chars. O(n) insert/delete."""
    def __init__(self, text: str = "") -> None:
        self._chars: List[str] = list(text)

    def insert(self, pos: int, s: str) -> None:
        if not (0 <= pos <= len(self._chars)):
            raise IndexError(f"insert pos {pos} out of range")
        self._chars[pos:pos] = list(s)

    def delete(self, pos: int, n: int) -> str:
        if pos < 0 or pos + n > len(self._chars):
            raise IndexError(f"delete pos {pos} len {n} out of range")
        removed = "".join(self._chars[pos:pos + n])
        del self._chars[pos:pos + n]
        return removed

    def text(self) -> str:
        return "".join(self._chars)


# ---------- Memento ----------
@dataclass(frozen=True)
class Memento:
    text: str
    cursor_pos: int


# ---------- Receiver ----------
class Document:
    def __init__(self, buffer: Optional[TextBuffer] = None) -> None:
        self._buffer: TextBuffer = buffer or ListBuffer()

    def insert(self, pos: int, s: str) -> None:
        self._buffer.insert(pos, s)

    def delete(self, pos: int, n: int) -> str:
        return self._buffer.delete(pos, n)

    def content(self) -> str:
        return self._buffer.text()

    def save_state(self, cursor_pos: int) -> Memento:
        return Memento(self._buffer.text(), cursor_pos)

    def restore(self, m: Memento) -> None:
        self._buffer = ListBuffer(m.text)   # rebuild buffer from snapshot


# ---------- Commands ----------
class Command(ABC):
    @abstractmethod
    def execute(self) -> None: ...
    @abstractmethod
    def undo(self) -> None: ...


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
        self._removed = ""
    def execute(self) -> None:
        self._removed = self._doc.delete(self._pos, self._length)
    def undo(self) -> None:
        self._doc.insert(self._pos, self._removed)


class ReplaceCommand(Command):
    """Atomic replace: stores old text (captured on execute) and new text."""
    def __init__(self, doc: Document, pos: int, length: int, new_text: str) -> None:
        self._doc, self._pos, self._length, self._new = doc, pos, length, new_text
        self._old = ""
    def execute(self) -> None:
        self._old = self._doc.delete(self._pos, self._length)
        self._doc.insert(self._pos, self._new)
    def undo(self) -> None:
        self._doc.delete(self._pos, len(self._new))
        self._doc.insert(self._pos, self._old)


class MacroCommand(Command):
    def __init__(self, commands: List[Command]) -> None:
        self._commands = commands
    def execute(self) -> None:
        for c in self._commands:
            c.execute()
    def undo(self) -> None:
        for c in reversed(self._commands):
            c.undo()


# ---------- Invoker ----------
class History:
    def __init__(self) -> None:
        self._undo: List[Command] = []
        self._redo: List[Command] = []
    def do(self, cmd: Command) -> None:
        cmd.execute()
        self._undo.append(cmd)
        self._redo.clear()
    def undo(self) -> None:
        if not self._undo:
            return
        c = self._undo.pop(); c.undo(); self._redo.append(c)
    def redo(self) -> None:
        if not self._redo:
            return
        c = self._redo.pop(); c.execute(); self._undo.append(c)
    def clear(self) -> None:
        self._undo.clear(); self._redo.clear()


# ---------- Cursor & Clipboard ----------
class Cursor:
    def __init__(self) -> None:
        self.position = 0
        self.selection: Optional[tuple[int, int]] = None
    def move_to(self, pos: int) -> None:
        self.position = pos
    def select(self, start: int, end: int) -> None:
        self.selection = (start, end)
    def clear_selection(self) -> None:
        self.selection = None


class Clipboard:
    def __init__(self) -> None:
        self._buffer = ""
    def copy(self, text: str) -> None:
        self._buffer = text
    def paste(self) -> str:
        return self._buffer


# ---------- Controller (translates intents -> commands) ----------
class EditorController:
    def __init__(self) -> None:
        self.doc = Document()
        self.cursor = Cursor()
        self.clipboard = Clipboard()
        self.history = History()
        self._snapshots: Dict[str, Memento] = {}   # caretaker

    def type(self, text: str) -> None:
        self.history.do(InsertCommand(self.doc, self.cursor.position, text))
        self.cursor.move_to(self.cursor.position + len(text))

    def delete_back(self, n: int = 1) -> None:
        pos = max(0, self.cursor.position - n)
        length = self.cursor.position - pos
        if length == 0:
            return
        self.history.do(DeleteCommand(self.doc, pos, length))
        self.cursor.move_to(pos)

    def copy(self) -> None:
        if not self.cursor.selection:
            return
        s, e = self.cursor.selection
        self.clipboard.copy(self.doc.content()[s:e])

    def cut(self) -> None:
        if not self.cursor.selection:
            return
        s, e = self.cursor.selection
        self.clipboard.copy(self.doc.content()[s:e])
        self.history.do(DeleteCommand(self.doc, s, e - s))
        self.cursor.move_to(s); self.cursor.clear_selection()

    def paste(self) -> None:
        text = self.clipboard.paste()
        if not text:
            return
        self.history.do(InsertCommand(self.doc, self.cursor.position, text))
        self.cursor.move_to(self.cursor.position + len(text))

    def _clamp_cursor(self) -> None:
        # After undo/redo the document may have shrunk; keep the caret valid.
        self.cursor.move_to(min(self.cursor.position, len(self.doc.content())))

    def undo(self) -> None:
        self.history.undo(); self._clamp_cursor()

    def redo(self) -> None:
        self.history.redo(); self._clamp_cursor()

    def checkpoint(self, label: str) -> None:
        self._snapshots[label] = self.doc.save_state(self.cursor.position)

    def restore(self, label: str) -> None:
        m = self._snapshots[label]
        self.doc.restore(m)
        self.cursor.move_to(m.cursor_pos)
        self.history.clear()          # old timeline no longer valid

def test_type_and_undo_redo():
    ec = EditorController()
    ec.type("hello")
    assert ec.doc.content() == "hello"
    ec.type(" world")
    assert ec.doc.content() == "hello world"
    ec.undo(); assert ec.doc.content() == "hello"
    ec.redo(); assert ec.doc.content() == "hello world"


def test_replace_atomic_undo():
    ec = EditorController()
    ec.type("cat sat")
    ec.history.do(ReplaceCommand(ec.doc, 0, 3, "dog"))
    assert ec.doc.content() == "dog sat"
    ec.undo(); assert ec.doc.content() == "cat sat"


def test_redo_cleared_on_new_action():
    ec = EditorController()
    ec.type("a")
    ec.undo()                 # doc == "", redo has the insert
    ec.type("b")              # new action -> redo must be cleared
    ec.redo()                 # no-op
    assert ec.doc.content() == "b"


def test_cut_paste():
    ec = EditorController()
    ec.type("hello world")
    ec.cursor.select(0, 5)
    ec.cut()
    assert ec.doc.content() == " world"
    ec.cursor.move_to(len(ec.doc.content()))
    ec.paste()
    assert ec.doc.content() == " worldhello"


def test_checkpoint_restore_clears_history():
    ec = EditorController()
    ec.type("stable")
    ec.checkpoint("cp")
    ec.type(" edits")
    assert ec.doc.content() == "stable edits"
    ec.restore("cp")
    assert ec.doc.content() == "stable"
    ec.redo()                 # history cleared -> no-op
    assert ec.doc.content() == "stable"


if __name__ == "__main__":
    for fn in [test_type_and_undo_redo, test_replace_atomic_undo,
               test_redo_cleared_on_new_action, test_cut_paste,
               test_checkpoint_restore_clears_history]:
        fn(); print(f"{fn.__name__} ✓")

import threading

class ThreadSafeHistory(History):
    """Only correct for a single shared in-process document; NOT collaboration."""
    def __init__(self) -> None:
        super().__init__()
        self._lock = threading.RLock()
    def do(self, cmd: Command) -> None:
        with self._lock:
            super().do(cmd)
    def undo(self) -> None:
        with self._lock:
            super().undo()
    def redo(self) -> None:
        with self._lock:
            super().redo()
