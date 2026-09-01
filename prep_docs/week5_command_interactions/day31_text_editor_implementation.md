# Day 31 — Text Editor: Implementation

> Week 5 · Command & Interactions
> We implement Day 30's design in Python: `Document`, `Cursor`, `Clipboard`, Insert/Delete/Replace commands with undo, a `History` with undo/redo stacks, Memento checkpoints, and an `EditorController`. Then tests, the buffer trade-off (list vs gap buffer vs rope), and what breaks under collaboration.

---

## Learning Objective

By the end you can:

- Translate a class + sequence design into clean, typed Python using ABC, dataclass, and DI.
- Implement Insert/Delete/Replace as reversible commands and a correct undo/redo invoker.
- Add Memento-based checkpoints alongside command undo without confusing the two.
- Write tests that pin the tricky invariants (redo-clear, macro reversal, checkpoint restore).
- Reason about buffer data structures and about concurrency for a collaborative editor.

---

## Mental Model

The controller is a **translator**: user intents in, commands out, all routed through one invoker. Every mutation is a command; the document never changes except through a command's `execute`/`undo`. Memento is a *separate lane* for whole-state checkpoints. Keep those two lanes mentally distinct while you code.

---

## Why This Matters

Design that never compiles is a hypothesis. Implementation is where the Command/Memento boundary either holds or collapses. Interviewers often say "now code the core" after a design — this is that moment. Clean, tested code that matches your diagram is the strongest possible senior signal.

---

## Concept

We build bottom-up: receiver (`Document`) → commands → invoker (`History`) → controller. The only new idea beyond Day 29 is **`Cursor`/`Clipboard` participation** and **Memento checkpoints**. Then we confront the thing Day 30 deferred: *how is the buffer actually stored?*

- **`list` of chars / Python `str`:** simplest. Insert/delete are O(n) slices. Fine for teaching and small docs.
- **Gap buffer:** keep a "gap" at the cursor; typing at the cursor is O(1) amortized. Editors like Emacs use this. Great when edits cluster near the cursor.
- **Rope (balanced tree of chunks):** O(log n) insert/delete/index anywhere; huge files, many cursors. Overkill for small docs, essential for IDEs.

The point of the Day 30 abstraction: `Document`'s *interface* (`insert/delete/content`) is stable, so swapping the buffer implementation doesn't touch commands, history, or controller.

---

## Guided Reasoning (answer before opening the solution)

1. Implement `ReplaceCommand` two ways — as a standalone command that stores both old and new text, and as a `MacroCommand([Delete, Insert])`. Which is better and why?
2. `DeleteCommand` needs the removed text for undo. Show the exact line where it must be captured and explain why not in `__init__`.
3. Write a test that would FAIL if `History.do` forgot to clear the redo stack. What's the asserted value?
4. When you `restore` a Memento, what should happen to the undo/redo stacks? Justify.
5. For the buffer trade-off: name the access pattern where a gap buffer wins big and the one where it degrades to O(n).
6. In a collaborative editor, two users insert at position 5 simultaneously. Why do absolute-position commands corrupt the document, and what's the fix called?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Command {
        <<interface>>
        +execute() None
        +undo() None
    }
    class InsertCommand
    class DeleteCommand
    class ReplaceCommand
    class MacroCommand
    class Document {
        -buffer: TextBuffer
        +insert(pos, s)
        +delete(pos, n) str
        +content() str
        +save_state() Memento
        +restore(m)
    }
    class TextBuffer {
        <<interface>>
        +insert(pos, s)
        +delete(pos, n) str
        +text() str
    }
    class ListBuffer
    class Cursor
    class Clipboard
    class History
    class Memento
    class Caretaker
    class EditorController
    Command <|.. InsertCommand
    Command <|.. DeleteCommand
    Command <|.. ReplaceCommand
    Command <|.. MacroCommand
    TextBuffer <|.. ListBuffer
    Document o-- TextBuffer
    EditorController o-- Document
    EditorController o-- Cursor
    EditorController o-- Clipboard
    EditorController o-- History
    EditorController o-- Caretaker
```

### Interaction Modeling (Mermaid sequence) — type, replace, undo

```mermaid
sequenceDiagram
    participant U as User
    participant EC as EditorController
    participant H as History
    participant RC as ReplaceCommand
    participant D as Document

    U->>EC: type("hello")
    EC->>H: do(InsertCommand(D, pos, "hello"))
    H->>D: insert(pos, "hello")

    U->>EC: replace(0,5,"HELLO")
    EC->>H: do(ReplaceCommand(D,0,5,"HELLO"))
    H->>RC: execute()
    RC->>D: delete(0,5) -> "hello" (captured)
    RC->>D: insert(0,"HELLO")

    U->>EC: undo()
    EC->>H: undo()
    H->>RC: undo()
    RC->>D: delete(0,5)
    RC->>D: insert(0,"hello")
```

### Design Decisions

1. **`TextBuffer` abstraction behind `Document`.** Commands talk to `Document`; `Document` delegates to a `TextBuffer`. Today it's `ListBuffer`; a `GapBuffer`/`Rope` can drop in with zero changes upstream. This is the payoff of Day 30's stable interface.
2. **`ReplaceCommand` stores both old and new text** and does delete-then-insert in one `execute`, reversing in one `undo`. We keep it as a *single* command (not a macro) because it's a semantically atomic user action with a natural single reversal — simpler stack, one undo step. (The macro version is shown too, for comparison.)
3. **Removed text captured in `execute()`** so redo re-captures and macros compose.
4. **`restore(memento)` clears history.** After jumping to a full snapshot, the old command stacks describe a timeline that no longer matches the document — keeping them would let undo corrupt state. Clearing is the safe, honest choice (and matches "checkpoint" semantics).
5. **Controller owns cursor/clipboard side effects**, commands own document mutation. Clean separation of "where the user is" from "what changed."

### Python Implementation

```python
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
```

### Tests

```python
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
```

### Code Walkthrough

- **`TextBuffer` → `Document` → commands**: commands never touch a list; they call `Document.insert/delete`, which delegates to the buffer. To adopt a rope, implement `RopeBuffer(TextBuffer)` and inject it — nothing else changes.
- **`ReplaceCommand`** captures `_old` inside `execute` and reverses in one step. `test_replace_atomic_undo` shows a single `undo()` restores "cat sat" — one undo unit, as a user expects.
- **`test_redo_cleared_on_new_action`** is the guard test for the invariant everyone forgets: type "a", undo (redo now holds it), type "b" (must clear redo), redo (no-op) → content stays "b".
- **`cut`/`paste`** route the mutation through commands (so they're undoable) while the *clipboard* copy and *cursor* move are controller-side effects.
- **`undo`/`redo` clamp the cursor** via `_clamp_cursor()`: after an undo shrinks the document, the caret could point past the end. Clamping keeps it valid — a small but real correctness detail (a stronger design stores the caret position *inside* each command; see the refactoring exercise).
- **`restore`** rebuilds the buffer from the memento and calls `history.clear()`. `test_checkpoint_restore_clears_history` asserts a post-restore `redo()` does nothing — proving we didn't leave a stale timeline.

### Senior-Level Discussion

- **Buffer trade-offs.** `ListBuffer` gives O(n) insert/delete due to shifting. **Gap buffer**: O(1) amortized edits *at the cursor* (where edits cluster), O(n) only when the gap moves far — great for interactive typing, poor for scattered random edits. **Rope**: O(log n) for insert/delete/index anywhere and cheap concatenation/splitting — the choice for large files and many simultaneous cursors, at the cost of complexity and per-node overhead. Interview line: "start with a list, move to gap buffer for a single-cursor editor, rope for an IDE with huge files."
- **Command positions are absolute** — fine for one user. This is exactly why the design breaks under collaboration.
- **Memento cost.** Our memento stores the *whole* text — O(n) per checkpoint. That's acceptable at coarse granularity. Combine with commands (checkpoint every N ops) for a bounded-memory, fine-grained hybrid.
- **Persistence.** The undo stack is a serializable op log; persisting it gives crash recovery. `ReplaceCommand` must serialize `_old` *after* execute.

### Concurrency — a collaborative editor

Two users edit the same document over a network. The single-lock approach (serialize all edits through one `Lock`) preserves correctness but destroys the point of collaboration (no concurrency, and remote latency). The real problem is **positions shift under you**: if A inserts "X" at 5 and B independently deletes at 5, applying B's absolute command after A's corrupts the text.

Two industry solutions:

- **Operational Transformation (OT):** transform each incoming operation against concurrent ops so positions stay consistent (Google Docs lineage). Correct but notoriously tricky to implement.
- **CRDTs (e.g., RGA / Yjs / Automerge):** give each character a globally unique, ordered identity so inserts/deletes commute regardless of order — no central transform needed, works offline, merges deterministically.

Either way, **absolute-position Command objects are replaced by position-independent operations.** For an interview: acknowledge our model is single-user by design, and that collaboration is a *different* model (OT/CRDT), not a lock bolted onto this one.

```python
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
```

### Refactoring Exercise

1. Implement `GapBuffer(TextBuffer)` and run the same test suite against it (inject via `Document(GapBuffer())`). Prove commands/history are untouched.
2. Add cursor position into each command so undo restores the caret; update `test_cut_paste` to assert the cursor lands correctly.
3. Add command coalescing: consecutive single-char `InsertCommand`s at adjacent positions merge into one undo unit. Write a test: type "a","b","c" as three commands, one undo clears all three.
4. Serialize the undo log to JSON and reload it into a fresh editor to reconstruct the document. Which field of `ReplaceCommand` must be serialized, and why after execute?
5. Sketch (design only) how you'd replace `InsertCommand`'s absolute `pos` with a CRDT-style character identifier.

### Interview Questions

1. Why keep a `TextBuffer` interface behind `Document`? What does it buy you at trade-off time?
2. `ReplaceCommand` as one command vs a macro of Delete+Insert — argue the choice.
3. Show the test that proves redo is cleared on a new action.
4. Why does `restore` clear the history? What corruption happens if it doesn't?
5. Compare list / gap buffer / rope by access pattern and complexity.
6. Why can't you make this collaborative with a lock? What replaces absolute-position commands?
7. How would you bound undo memory while keeping fine-grained undo?

</details>
