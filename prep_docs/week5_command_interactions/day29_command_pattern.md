# Day 29 — The Command Pattern + Undo/Redo

> Week 5 · Command & Interactions
> Motivated by a real problem: a text editor that must **undo** and **redo** every operation. We'll discover that you cannot undo an operation you didn't remember making — and that memory has a shape: an *object*.

---

## Learning Objective

By the end you can:

- Explain, from a concrete pain point, why encapsulating a **request as an object** is sometimes the only clean design.
- Build an `undo`/`redo` system with two stacks and reason about its invariants.
- Compose **macro commands** (a command made of commands) and know why the same interface makes this free.
- Distinguish **Command** from **Strategy** — they have identical UML and opposite intent.
- Recognize **when NOT to use Command** (most CRUD apps don't need it).

---

## Mental Model

A **Command** is a *verb turned into a noun*. "Insert 'x' at position 5" is normally something you *do*; the Command pattern makes it something you *hold* — an object you can store, pass around, queue, log, and — crucially — **reverse**.

Think of a **restaurant order ticket**. The customer's request ("medium-rare steak, no onions") is written on a ticket. The ticket:

- decouples the *waiter* (who takes the request) from the *cook* (who executes it),
- can be **queued** on the rail,
- can be **logged** for the day's records,
- and can be **voided** (undo) because the ticket still exists.

The waiter doesn't need to know how to cook. The rail doesn't need to know what's on the ticket. That decoupling — invoker from receiver, via an object — is the whole pattern.

---

## Why This Matters

Undo/redo is a senior-signal feature. Interviewers reach for text editors, drawing apps, spreadsheets, and IDEs precisely because a naive design collapses the moment you add "Ctrl+Z". Candidates who model each edit as an object glide through it; candidates who mutate state directly hit a wall and start bolting on special cases.

Command also underpins: transaction logs, task queues, job schedulers, GUI menu/button/shortcut wiring (one command, three triggers), and the *replay* half of event sourcing. If you understand Command deeply, a dozen other systems become "oh, it's just commands."

---

## Concept

### The pain: an editor without Command

Imagine a `Document` holding text. The obvious first cut:

```python
class Document:
    def __init__(self): self.text = ""
    def insert(self, pos, s): self.text = self.text[:pos] + s + self.text[pos:]
    def delete(self, pos, n): self.text = self.text[:pos] + self.text[pos+n:]
```

Now the requirement: **Ctrl+Z undoes the last action.** Ask yourself: undo *what*? The method already returned. The old text is gone. You have no record that `insert` even happened, let alone the arguments.

First patch: keep a snapshot of the whole document before each edit. That works, but a 2MB document snapshotted on every keystroke is absurd — O(document size) memory per keystroke. And "redo" needs the *forward* snapshots too.

The real insight: **an edit knows how to reverse itself if you remember the edit itself.** "Insert 'x' at 5" is undone by "delete 1 char at 5". "Delete 'abc' at 10" is undone by "insert 'abc' at 10" — *if* you captured what was deleted. So each operation must become an object that carries (a) how to `execute` and (b) how to `undo`.

### The four roles

| Role | In our editor | Responsibility |
|---|---|---|
| **Command** (interface) | `Command` | declares `execute()` / `undo()` |
| **Concrete Command** | `InsertCommand`, `DeleteCommand` | binds a *receiver* + parameters; knows how to do and undo |
| **Receiver** | `Document` | does the actual work (mutates text) |
| **Invoker** | `History` / editor | triggers commands, keeps the undo/redo stacks |
| **Client** | the app wiring | creates commands and hands them to the invoker |

### Undo/redo as two stacks

- On `do(cmd)`: `cmd.execute()`, push onto **undo stack**, and **clear the redo stack** (a new action invalidates the redo future).
- On `undo()`: pop from undo stack, `cmd.undo()`, push onto **redo stack**.
- On `redo()`: pop from redo stack, `cmd.execute()`, push back onto undo stack.

That "clear redo on a new action" rule is the one people forget — and it's exactly how every real editor behaves.

### Macro commands

Because every command shares one interface, a command can *contain* commands. "Replace" = "delete then insert". A macro's `execute` runs children forward; its `undo` runs them **in reverse order**. This composite structure is free precisely because of the uniform interface.

### Command vs Strategy (identical UML, opposite intent)

Both are "an interface with one method and interchangeable implementations." The difference is *intent*:

- **Strategy** answers *"HOW do I do this one thing?"* — pick an algorithm (e.g., which sort). You swap it; you don't stack it, log it, or undo it.
- **Command** answers *"WHAT should be done, and can I reverse/queue/log it?"* — it's a *request* object with a lifecycle (execute, undo, queue).

If you find yourself wanting to *store a list of* the objects, reverse them, or replay them → Command. If you're just choosing one *behavior* to plug in → Strategy.

---

## Guided Reasoning (answer before opening the solution)

1. Why is snapshotting the whole document on every keystroke a bad undo strategy? What's the memory complexity, and what does Command replace it with?
2. `DeleteCommand` must undo itself by re-inserting the deleted text. Where does it get that text from — the constructor, or `execute()`? Why does the timing matter?
3. Write the exact stack operations for: type "a", type "b", undo, undo, type "c". What's in the undo stack, the redo stack, and the document after each step?
4. Why must a *new* action clear the redo stack? Give a concrete corruption bug if it doesn't.
5. A macro command runs children `[c1, c2, c3]` forward. In what order must `undo()` run them, and why? What breaks if you undo in forward order?
6. You're building a simple settings form that saves to a DB. Should each field-save be a Command? Argue both sides, then decide.
7. Command and Strategy have the same class diagram. Give one question you can ask about a design that instantly tells you which one you're looking at.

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
    class InsertCommand {
        -doc: Document
        -pos: int
        -text: str
        +execute()
        +undo()
    }
    class DeleteCommand {
        -doc: Document
        -pos: int
        -length: int
        -removed: str
        +execute()
        +undo()
    }
    class MacroCommand {
        -commands: list~Command~
        +execute()
        +undo()
    }
    class Document {
        -text: str
        +insert(pos, s)
        +delete(pos, n) str
        +content() str
    }
    class History {
        -undo_stack: list~Command~
        -redo_stack: list~Command~
        +do(cmd)
        +undo()
        +redo()
    }
    Command <|.. InsertCommand
    Command <|.. DeleteCommand
    Command <|.. MacroCommand
    MacroCommand o-- "many" Command
    InsertCommand --> Document : receiver
    DeleteCommand --> Document : receiver
    History o-- "many" Command : undo/redo stacks
```

### Interaction Modeling (Mermaid sequence) — do, then undo, then redo

```mermaid
sequenceDiagram
    participant App
    participant H as History (invoker)
    participant C as InsertCommand
    participant D as Document (receiver)

    App->>H: do(InsertCommand("hi", 0))
    H->>C: execute()
    C->>D: insert(0, "hi")
    H->>H: push undo; clear redo

    App->>H: undo()
    H->>H: pop from undo
    H->>C: undo()
    C->>D: delete(0, 2)
    H->>H: push onto redo

    App->>H: redo()
    H->>H: pop from redo
    H->>C: execute()
    C->>D: insert(0, "hi")
    H->>H: push onto undo
```

### Design Decisions

1. **Command carries its own reverse.** Each concrete command knows how to undo *itself*. The `History` invoker stays dumb — it only pushes/pops and calls `execute`/`undo`. This is SRP: the command owns "how to reverse me," the history owns "what order things happened."
2. **`DeleteCommand` captures removed text in `execute()`, not `__init__`.** The text at position `pos` isn't known until the command actually runs (earlier commands in a macro may have changed it). Capturing at execute time makes commands **re-runnable** (redo works) and correct inside macros.
3. **Two stacks, and new actions clear redo.** The redo stack represents "undone futures." Any fresh `do()` forks a new timeline, so the old future is invalid and must be discarded.
4. **Macro `undo` reverses child order.** Doing is `c1;c2;c3`; undoing must be `c3;c2;c1` because each undo assumes the state produced by the one after it.
5. **Receiver is injected (DI).** Commands hold a reference to the `Document` they act on. That keeps commands testable and lets the same command class target different documents.

### Python Implementation

```python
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
```

### Tests

```python
def test_insert_undo_redo():
    doc = Document()
    h = History()
    h.do(InsertCommand(doc, 0, "hello"))
    assert doc.content() == "hello"
    h.do(InsertCommand(doc, 5, " world"))
    assert doc.content() == "hello world"
    h.undo()
    assert doc.content() == "hello"
    h.redo()
    assert doc.content() == "hello world"


def test_delete_captures_removed_text():
    doc = Document("hello world")
    h = History()
    h.do(DeleteCommand(doc, 5, 6))       # remove " world"
    assert doc.content() == "hello"
    h.undo()
    assert doc.content() == "hello world"


def test_new_action_clears_redo():
    doc = Document()
    h = History()
    h.do(InsertCommand(doc, 0, "a"))
    h.undo()                              # redo now has the "a" insert
    h.do(InsertCommand(doc, 0, "b"))      # new action must clear redo
    h.redo()                              # should be a no-op
    assert doc.content() == "b"


def test_macro_replace_undo():
    doc = Document("cat sat")
    h = History()
    h.do(make_replace(doc, 0, 3, "dog"))  # replace "cat" with "dog"
    assert doc.content() == "dog sat"
    h.undo()
    assert doc.content() == "cat sat"


if __name__ == "__main__":
    for fn in [test_insert_undo_redo, test_delete_captures_removed_text,
               test_new_action_clears_redo, test_macro_replace_undo]:
        fn()
        print(f"{fn.__name__} ✓")
```

### Code Walkthrough

- `Document` is the **receiver** and the *only* place text changes. `delete()` **returns** the removed text — that return is what makes deletion reversible.
- `InsertCommand.undo` deletes exactly `len(text)` chars at `pos`. `DeleteCommand.undo` re-inserts the captured `_removed`. Note `_removed` is filled in `execute()`, not the constructor — so redo (a second `execute`) re-captures correctly and macros compose correctly.
- `History.do` clears the redo stack. Trace `test_new_action_clears_redo`: after `undo`, the "a" command sits on redo; typing "b" clears it, so the later `redo()` finds nothing and the document stays `"b"`.
- `MacroCommand.undo` iterates `reversed(commands)`. Replace = `[Delete, Insert]`; undo runs `Insert.undo` then `Delete.undo`, restoring original text.

### Senior-Level Discussion

- **Where does state for undo live?** In the command object, captured at execute time — *not* as whole-document snapshots. Complexity is O(size of the edit) per command, not O(document). This is the core reason Command beats snapshotting for fine-grained edits. (Memento — Day 30 — is the right tool when an operation is *not* cleanly invertible and you must snapshot; the two are complementary.)
- **Idempotency & re-runnability.** Because `execute()` re-derives its captured state, commands survive multiple execute/undo cycles. A command that captured deleted text in `__init__` would be correct once but wrong after edits shifted the content.
- **Command as a log.** The undo stack is literally an operation log. Persist it and you have crash recovery / event sourcing: replay commands to rebuild state. This is why banks, editors, and databases all converge on Command-shaped designs.
- **Coalescing.** Real editors merge consecutive single-char inserts into one undo unit ("undo the word, not each letter"). You'd add a `merge(other) -> bool` hook to `Command` and let `History` coalesce on push. Mention this — it's a strong senior detail.
- **When NOT to use Command.** If you never need undo, replay, queueing, or multi-trigger (menu+button+shortcut), Command is ceremony. A settings form that just writes to a DB should call a service method directly. Introduce Command when a *reversal/replay/queue* requirement actually exists — show the pain first.

### Refactoring Exercise

1. Add a `merge(self, other: Command) -> Optional[Command]` hook and make `History.do` coalesce consecutive single-char `InsertCommand`s at adjacent positions into one undo unit. Prove with a test that typing "abc" then undoing once clears all three.
2. Cap the undo stack at N (e.g., 100). When it overflows, drop the oldest. What's the invariant on the redo stack when you drop old undo history?
3. Add a `MoveCommand` (cut a range and re-insert elsewhere) built as a `MacroCommand`. Do not add a new branch anywhere in `History` — prove the uniform interface pays off.
4. Make commands serializable (to JSON) so the undo log survives a restart. Which field of `DeleteCommand` must be part of the serialized state, and why does that force you to serialize *after* execute?

### Interview Questions

1. Walk me through what "undo" means without Command, and why snapshotting the whole document is the wrong first instinct.
2. Why does `DeleteCommand` capture the removed text in `execute()` rather than `__init__`? What bug appears in a macro if you capture in the constructor?
3. Give the exact undo/redo stack contents after: type "a", type "b", undo, type "c".
4. Command and Strategy have the same UML. How do you tell them apart from *intent*? Give one design question that disambiguates instantly.
5. How would you support "undo the whole word" instead of "undo each character"? Sketch the interface change.
6. When would you *not* introduce Command? Name a real feature that makes it justified.
7. How does the undo stack relate to event sourcing / a transaction log?

</details>
