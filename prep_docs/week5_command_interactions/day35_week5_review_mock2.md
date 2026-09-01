# Day 35 — Week 5 Review + Mock Interview #2

> Week 5 · Command & Interactions
> Two parts: (1) a review quiz consolidating Days 29–34, then (2) a **timed 45-minute mock interview** — "Design a Task/Todo application with undo" — scored against `MOCK_INTERVIEW_RUBRIC.md`.

---

## Learning Objective

By the end you can:

- Recall and connect Week 5's core ideas: Command, undo/redo stacks, macro/composite commands, Memento, Command-vs-Strategy, justified inheritance (chess), and modeling discipline on "easy" problems.
- Run a **timed** LLD interview whose central feature is *undo* — the exact scenario Command was invented for.
- Self-assess against the 12-axis rubric and produce concrete next-practice items.

---

## Part 1 — Review Quiz

Answer from memory first. Solutions are collapsed at the end of Part 1.

### Section A — Command & Undo/Redo (Days 29–31)
1. State the pain that motivates Command in an editor. Why is whole-document snapshotting the wrong first instinct, and what's its complexity?
2. Give the exact three stack operations for `do`, `undo`, and `redo`.
3. Why must a new action clear the redo stack? Give a corruption bug if it doesn't.
4. Why does `DeleteCommand` capture removed text in `execute()`, not `__init__`? What breaks in a macro otherwise?
5. A macro runs children `[c1,c2,c3]` forward. In what order does `undo` run them and why?
6. Command vs Strategy: identical UML — how do you tell them apart by intent? One disambiguating question.
7. Command vs Memento: state the rule for which undo mechanism to use, and where the boundary sits in a text editor.

### Section B — Chess & Inheritance (Days 32–33)
8. State the four criteria under which inheritance beats composition, then apply each to chess pieces.
9. What requirement would flip chess pieces from inheritance to a Strategy design?
10. Why is check/checkmate a board/game responsibility, not the king's?
11. What's the difference between *pseudo-legal* and *legal* moves, and where is each computed?
12. What must `MoveCommand.undo` restore for a capturing move? For castling?
13. Derive checkmate and stalemate from one shared predicate pair.

### Section C — Modeling Discipline (Day 34)
14. Why unify snakes and ladders into one `Jump` abstraction? What branches vanish?
15. Explain the `defaultdict(lambda: None)` bug precisely.
16. State the exact-landing rule as three cases and say where it lives.
17. When does Command become justified for Snake & Ladder?

<details>
<summary><strong>Quiz answers — open after attempting</strong></summary>

1. After a method returns, the old state and the arguments are gone, so "undo the last action" has nothing to work with. Snapshotting the whole document is O(document size) memory *per keystroke* — absurd for large docs and it also needs forward snapshots for redo. Command replaces it with per-edit reversal at O(edit size).
2. `do`: `execute()`, push onto undo, clear redo. `undo`: pop undo, `undo()`, push onto redo. `redo`: pop redo, `execute()`, push onto undo.
3. The redo stack holds "undone futures." A fresh `do()` forks a new timeline, invalidating those futures. If not cleared: type "a", undo, type "b", then redo would re-apply "a" at a stale position → corrupted/incorrect document.
4. The content at a position isn't known until the command runs (earlier commands may have shifted it), and redo re-executes the command. Capturing in `__init__` makes it correct once but wrong inside a macro or on redo.
5. Reverse order: `c3, c2, c1`. Each child's `undo` assumes the state produced by the child after it; undoing forward would undo against the wrong intermediate state.
6. Strategy = "HOW do I do this one thing" (pick an algorithm, swap it). Command = "WHAT should be done, and can I reverse/queue/log/replay it." Disambiguating question: *"Do you ever store a list of these objects to reverse or replay them?"* Yes → Command; no, you just plug one in → Strategy.
7. Invertible fine-grained ops → Command (cheap, precise reversal). Coarse full-state checkpoints or non-invertible transforms → Memento (whole snapshot). In a text editor: keystroke undo = Command; "restore to last save" = Memento.
8. Criteria: (a) closed/small/stable type set; (b) behavioral (not just data) variation; (c) identity == behavior; (d) no runtime swapping of behavior. Chess: six fixed types (a✓); they differ in movement geometry (b✓); a knight's identity *is* how it moves (c✓); pieces never swap movement at runtime (d✓). All four → inheritance.
9. A requirement for custom/"fairy" pieces with arbitrary, recombinable movement (e.g., moves-like-rook-plus-knight) — behavior would then vary independently of a fixed type, favoring composed `MovementStrategy`.
10. "In check" = does *any* enemy piece attack the king's square — a scan over all pieces. A king can't know that without the whole board; centralizing avoids coupling every piece to global state and duplicating the rule.
11. Pseudo-legal = geometry + blocking + captures (computed per-piece in `candidate_moves`). Legal = pseudo-legal AND doesn't leave your own king in check (computed by the validator via simulate-and-check). Split keeps pieces simple.
12. Capture: restore the captured piece to its square and the mover to its origin, plus the mover's prior `has_moved`. Castling: reverse *both* king and rook, and restore castling rights (`has_moved`).
13. Shared: `in_check(color)` and `has_legal_moves(color)`. Checkmate = in_check ∧ ¬has_moves. Stalemate = ¬in_check ∧ ¬has_moves.
14. Both are "land on X → go to Y"; a ladder has end>start, a snake end<start. One `jumps` map holds all; every `if snake…elif ladder…` branch and the "square is both" bug disappear.
15. Reading a missing key on a `defaultdict(lambda: None)` *inserts* that key with value `None` — a read with a write side effect. The maps silently grow during play and generation-time `not in .keys()` checks become unreliable. Use a plain dict + `.get`.
16. `current+roll > size` → stay (overshoot); `== size` → win; `< size` → resolve any jump. It lives in `Board.next_position`, so the game loop never re-derives it.
17. When an "undo last turn" (or replay/logging) requirement appears — then a `MoveTurnCommand` capturing the pre-turn position is justified. Not before; adding it earlier is premature.

</details>

---

## Part 2 — Mock Interview #2 (45 minutes, timed)

> **Prompt:** *"Design a Task/Todo application with undo."*
> Follow the 45-minute phase clock from `MOCK_INTERVIEW_RUBRIC.md`. Set a timer. Work the phases in order. Do **not** open the model solution until you've completed all phases and self-scored. The word *undo* in the prompt is the signal — Command is expected, but you must justify it and get the mechanics right.

### Interviewer script (have someone read this, or self-administer)

- **0:00–3:00 Clarification.** Say nothing until you've asked: What operations mutate state (add/complete/delete/edit/reorder/move-between-lists)? Is undo unlimited or bounded? Undo across *all* operations or only some? Multiple lists/projects? Redo too? Persistence? Single user or shared? Priorities/due dates/tags?
- **3:00–8:00 Requirements + Use Cases.** Expect: create/edit/complete/delete task; organize into lists; reorder; **undo/redo** every mutation. Nail the mutation set and the undo contract first.
- **Mid-design curveball (~22:00):** *"Now support moving a task between two lists, and undoing that move must restore its original position in the original list."* (Tests capturing enough state in the command; likely a macro/compound command.)
- **Challenge (~35:00):** *"A user deletes a list containing 20 tasks, then hits undo. What exactly does your command store, and is storing 20 tasks acceptable?"* (Command vs Memento boundary — a bulk op may warrant a Memento-style snapshot inside the command.)
- **38:00–43:00 Extensibility:** *"Add 'complete all tasks in a list' as one undoable action."* (Macro command.)
- **43:00–45:00 Trade-offs.**

### What a strong candidate produces (self-score checklist)

- Every mutation modeled as a **Command** with `execute`/`undo`; a **`History`** invoker with undo/redo stacks and the *clear-redo-on-new-action* rule.
- Concrete commands: `AddTask`, `DeleteTask`, `EditTask`, `CompleteTask`, `ReorderTask`, `MoveTask` (between lists).
- **`MoveTask` captures source list + original index** so undo restores exact position — the curveball.
- **Bulk ops (`DeleteList`, `CompleteAll`) as macros OR snapshot-carrying commands** — and a *reasoned* choice between "store a macro of per-item commands" vs "store a Memento of the list." Articulating this Command-vs-Memento boundary is the senior signal.
- **`TaskList`/`Board` receiver** owns the data; commands mutate it through defined methods; the controller never mutates directly (so everything is undoable).
- Notes concurrency (shared todo) and persistence (undo log = serializable op log) in trade-offs.

<details>
<summary><strong>SOLUTION — model design (open only after your 45 minutes)</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Command {
        <<interface>>
        +execute() None
        +undo() None
    }
    class AddTaskCommand
    class DeleteTaskCommand
    class EditTaskCommand
    class CompleteTaskCommand
    class MoveTaskCommand {
        -src: TaskList
        -dst: TaskList
        -task: Task
        -original_index: int
    }
    class MacroCommand {
        -commands: list~Command~
    }
    class Task {
        +id: str
        +title: str
        +done: bool
        +due: Optional~date~
    }
    class TaskList {
        -name: str
        -tasks: list~Task~
        +add(task, index)
        +remove(task) int
        +move(task, to_index)
        +index_of(task) int
    }
    class History {
        -undo_stack: list~Command~
        -redo_stack: list~Command~
        +do(cmd)
        +undo()
        +redo()
    }
    class TodoApp {
        -lists: dict~str, TaskList~
        -history: History
        +add_task(list, title)
        +delete_task(list, task)
        +move_task(task, src, dst)
        +complete_all(list)
        +undo()
        +redo()
    }
    Command <|.. AddTaskCommand
    Command <|.. DeleteTaskCommand
    Command <|.. EditTaskCommand
    Command <|.. CompleteTaskCommand
    Command <|.. MoveTaskCommand
    Command <|.. MacroCommand
    MacroCommand o-- "many" Command
    TaskList o-- "many" Task
    History o-- "many" Command
    TodoApp o-- "many" TaskList
    TodoApp o-- History
```

### Interaction Modeling (Mermaid sequence) — move task, then undo (restores original index)

```mermaid
sequenceDiagram
    participant U as User
    participant App as TodoApp
    participant H as History
    participant MC as MoveTaskCommand
    participant Src as Source List
    participant Dst as Dest List

    U->>App: move_task(task, src, dst)
    App->>MC: new MoveTaskCommand(task, src, dst)
    App->>H: do(MoveTaskCommand)
    H->>MC: execute()
    MC->>Src: original_index = index_of(task); remove(task)
    MC->>Dst: add(task)
    H->>H: push undo; clear redo

    U->>App: undo()
    App->>H: undo()
    H->>MC: undo()
    MC->>Dst: remove(task)
    MC->>Src: add(task, at=original_index)   %% exact position restored
```

### Interaction Modeling — complete-all as a macro

```mermaid
sequenceDiagram
    participant App as TodoApp
    participant H as History
    participant M as MacroCommand
    participant C as CompleteTaskCommand(i)
    App->>M: build [CompleteTask(t) for t in list if not t.done]
    App->>H: do(Macro)
    H->>M: execute()
    loop each child
        M->>C: execute()  %% mark done, remember prior state
    end
    Note over M: undo() runs children in reverse, restoring each prior 'done'
```

### Design Decisions

1. **Every mutation is a Command.** Add/Delete/Edit/Complete/Reorder/Move each know how to reverse themselves. The `History` invoker stays dumb (push/pop, clear-redo). This guarantees *complete* undo coverage — no mutation escapes the log.
2. **`MoveTaskCommand` captures the source list and original index at execute time** so undo restores the exact prior position — directly answering the curveball. Capturing index at execute (not construction) keeps it correct if earlier commands shifted the list.
3. **Bulk ops: macro vs snapshot — a reasoned boundary.** `CompleteAll` is a clean **MacroCommand** of per-task commands (each individually invertible, cheap state). `DeleteList` of 20 tasks is better as a command that stores a **Memento** of the list (the 20 tasks + their order) — reconstructing via 20 individual re-adds is possible but a single snapshot is simpler and the state (20 task refs) is modest. State the rule: *invertible, cheap per-item → macro; bulk/awkward-to-invert → snapshot inside the command.* Storing 20 task references is acceptable (they're references, not copies).
4. **`TaskList` is the receiver;** commands mutate through `add/remove/move`. `TodoApp` (controller) builds commands and routes them through `History` — it never mutates a list directly, or that change would be invisible to undo.
5. **Redo cleared on new action** — same invariant as the editor; a fresh mutation forks the timeline.
6. **Command as op log** — persist the undo stack for crash recovery / audit; note this in trade-offs.

### Key Python (core flows)

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional
import uuid


@dataclass
class Task:
    title: str
    done: bool = False
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:8])


class TaskList:
    def __init__(self, name: str) -> None:
        self.name = name
        self._tasks: List[Task] = []
    def add(self, task: Task, index: Optional[int] = None) -> None:
        if index is None:
            self._tasks.append(task)
        else:
            self._tasks.insert(index, task)
    def remove(self, task: Task) -> int:
        i = self._tasks.index(task)
        self._tasks.pop(i)
        return i
    def index_of(self, task: Task) -> int:
        return self._tasks.index(task)
    def tasks(self) -> List[Task]:
        return list(self._tasks)


class Command(ABC):
    @abstractmethod
    def execute(self) -> None: ...
    @abstractmethod
    def undo(self) -> None: ...


class AddTaskCommand(Command):
    def __init__(self, lst: TaskList, task: Task) -> None:
        self._lst, self._task = lst, task
    def execute(self) -> None: self._lst.add(self._task)
    def undo(self) -> None: self._lst.remove(self._task)


class DeleteTaskCommand(Command):
    def __init__(self, lst: TaskList, task: Task) -> None:
        self._lst, self._task = lst, task
        self._index = -1
    def execute(self) -> None: self._index = self._lst.remove(self._task)
    def undo(self) -> None: self._lst.add(self._task, self._index)


class CompleteTaskCommand(Command):
    def __init__(self, task: Task) -> None:
        self._task = task
        self._prev = task.done
    def execute(self) -> None:
        self._prev = self._task.done
        self._task.done = True
    def undo(self) -> None: self._task.done = self._prev


class MoveTaskCommand(Command):
    def __init__(self, task: Task, src: TaskList, dst: TaskList) -> None:
        self._task, self._src, self._dst = task, src, dst
        self._original_index = -1
    def execute(self) -> None:
        self._original_index = self._src.remove(self._task)
        self._dst.add(self._task)
    def undo(self) -> None:
        self._dst.remove(self._task)
        self._src.add(self._task, self._original_index)   # exact position


class MacroCommand(Command):
    def __init__(self, commands: List[Command]) -> None:
        self._commands = commands
    def execute(self) -> None:
        for c in self._commands: c.execute()
    def undo(self) -> None:
        for c in reversed(self._commands): c.undo()


class History:
    def __init__(self) -> None:
        self._undo: List[Command] = []
        self._redo: List[Command] = []
    def do(self, cmd: Command) -> None:
        cmd.execute(); self._undo.append(cmd); self._redo.clear()
    def undo(self) -> None:
        if self._undo:
            c = self._undo.pop(); c.undo(); self._redo.append(c)
    def redo(self) -> None:
        if self._redo:
            c = self._redo.pop(); c.execute(); self._undo.append(c)


class TodoApp:
    def __init__(self) -> None:
        self.lists: dict[str, TaskList] = {}
        self.history = History()
    def get_list(self, name: str) -> TaskList:
        return self.lists.setdefault(name, TaskList(name))
    def add_task(self, list_name: str, title: str) -> Task:
        t = Task(title)
        self.history.do(AddTaskCommand(self.get_list(list_name), t))
        return t
    def move_task(self, task: Task, src: str, dst: str) -> None:
        self.history.do(MoveTaskCommand(task, self.get_list(src), self.get_list(dst)))
    def complete_all(self, list_name: str) -> None:
        lst = self.get_list(list_name)
        cmds = [CompleteTaskCommand(t) for t in lst.tasks() if not t.done]
        self.history.do(MacroCommand(cmds))
    def undo(self) -> None: self.history.undo()
    def redo(self) -> None: self.history.redo()
```

### Minimal test proving the curveball

```python
def test_move_undo_restores_original_index():
    app = TodoApp()
    a = app.add_task("todo", "A")
    b = app.add_task("todo", "B")
    c = app.add_task("todo", "C")
    # move B (index 1) to "done"
    app.move_task(b, "todo", "done")
    assert [t.title for t in app.get_list("todo").tasks()] == ["A", "C"]
    app.undo()
    # B must return to index 1, between A and C
    assert [t.title for t in app.get_list("todo").tasks()] == ["A", "B", "C"]


def test_complete_all_macro_undo():
    app = TodoApp()
    app.add_task("todo", "A"); app.add_task("todo", "B")
    app.complete_all("todo")
    assert all(t.done for t in app.get_list("todo").tasks())
    app.undo()
    assert all(not t.done for t in app.get_list("todo").tasks())


if __name__ == "__main__":
    test_move_undo_restores_original_index(); print("move undo ✓")
    test_complete_all_macro_undo(); print("complete-all macro ✓")
```

### Senior Discussion
- **The prompt says "undo" — so Command is expected**, but a strong candidate still *justifies* it (undo across all mutations = the exact reversal/replay requirement Command exists for) rather than reaching for it reflexively.
- **The move curveball** is closed by capturing `original_index` at execute time — the same "capture-on-execute" discipline as the editor's `DeleteCommand`.
- **The bulk-delete challenge** is the Command-vs-Memento question in disguise: per-item macro for cheap invertible ops, snapshot-in-command for bulk/awkward ones. Naming that boundary out loud is the senior differentiator.
- **Concurrency (shared todo):** absolute-index commands race exactly like the editor's absolute-position commands. A single lock serializes; true multi-user needs conflict resolution (last-writer-wins per field, or CRDT-style lists). Flag it.
- **Persistence:** the undo stack is a serializable operation log → free audit trail and crash recovery.

### Refactoring Exercise
1. Add `DeleteListCommand` that stores a Memento of the list's tasks+order; undo restores it. Compare against a macro-of-deletes and justify your choice.
2. Add `ReorderTaskCommand` (move within one list); ensure undo restores the exact prior index.
3. Add command coalescing for rapid consecutive edits to the same task's title (one undo unit).
4. Make `History` bounded (last 100) and thread-safe; write a concurrent test that 10 threads adding tasks never corrupts the stacks.

</details>

### Scoring Template (fill after your mock)

Score each 1–10 per `MOCK_INTERVIEW_RUBRIC.md`:

| Axis | Score /10 | Notes |
|---|---|---|
| Requirements Understanding | | Did you pin the mutation set + undo contract before designing? |
| Object Modeling | | Task / TaskList / Command hierarchy clean? |
| Responsibilities | | Receiver mutates; controller routes; history is dumb? |
| Abstraction | | One `Command` interface; macro composes it? |
| SOLID Adherence | | SRP on History; OCP — new command = no History edits? |
| Patterns (usage + restraint) | | Command justified (not reflexive); Memento only for bulk? |
| Interaction Design | | Move-then-undo restores exact index? Macro undo reverses? |
| Python Implementation | | dataclass/ABC/type hints; capture-on-execute discipline? |
| Concurrency Awareness | | Caught the shared-list race; located the invariant? |
| Extensibility | | complete-all added as a macro with zero History change? |
| Communication | | Did you narrate the Command-vs-Memento boundary aloud? |
| Senior-Level Signal | | Justified Command rather than name-dropping it? |

**Overall: ___ / 10**

### Post-Mock Feedback (write it yourself)
- **What you did well:**
- **What was weak:**
- **What an interviewer would worry about:**
- **How to improve:**
- **One thing to practice next:**

---

## Week 5 Wrap-Up

You now have Command down to the reflexes: undo/redo stacks with the clear-redo invariant, macro/composite commands, the capture-on-execute discipline, and the Command-vs-Strategy and Command-vs-Memento boundaries. You defended inheritance *deliberately* in chess (the one place the composition default flips) while still composing the validator and command around it. And you practiced modeling discipline on a "trivial" game — unifying snakes/ladders, killing the `defaultdict` read-mutation bug, and knowing exactly when a new requirement (undo) would justify introducing Command. The recurring senior theme: **model the request as an object only when reversal/replay/queueing is really needed — then get the reversal mechanics exactly right, capturing state at the moment it's known.** Carry that into Week 6.
