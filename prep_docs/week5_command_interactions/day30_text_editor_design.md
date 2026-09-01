# Day 30 — Text Editor: Design Phase

> Week 5 · Command & Interactions
> A full LLD **design** pass on a text editor. No full implementation today — we run the pipeline from vague requirements to class + sequence diagrams, and decide *where* Command belongs and *where* Memento earns its place. Day 31 implements what we design here.

---

## Learning Objective

By the end you can:

- Take a one-line prompt ("design a text editor") and drive it to a defensible class model via the full pipeline.
- Justify **Command** for edits and **Memento** for snapshots — and articulate why they are *not* the same thing.
- Model `Document`, `Cursor`, `Clipboard`, `History`, and the command hierarchy with clear responsibilities.
- Produce class and sequence diagrams that survive interviewer pushback.

---

## Mental Model

A text editor is a **state machine driven by reversible operations, with a cursor as the point of action and a clipboard as a side channel.** Everything the user does ("type", "delete", "cut", "paste", "move cursor") is a *request against the document at the cursor*. If you keep those requests as objects, undo/redo, macros, and scripting all fall out. Memento enters only where an operation can't cheaply reverse itself and you need a full snapshot to restore.

---

## Why This Matters

The text editor is the canonical Command interview and a favorite because it *rewards structure and punishes shortcuts*. It also forces a subtle decision most candidates get wrong: **Command vs Memento**. Junior answers snapshot the document on every change (Memento everywhere) — O(N) memory per keystroke. Strong answers use Command for invertible edits and reserve Memento for genuine "checkpoint" needs (e.g., before a complex transform, or auto-save points). Getting that boundary right is the senior signal.

---

## The Pipeline

### 1. Requirements (start vague, ask questions)

Prompt: *"Design a text editor."* You must clarify before modeling. Questions to ask the interviewer:

- **Scope:** single document or tabs/multiple buffers? Plain text or rich (styles)?
- **Core ops:** insert, delete, replace, move cursor, select ranges?
- **Clipboard:** cut / copy / paste? System clipboard or in-app?
- **Undo/Redo:** required? Unlimited or bounded? Per-document?
- **Persistence:** load/save files? Auto-save?
- **Collaboration:** single user or concurrent editors (changes the whole model)?
- **Search/replace:** find, find-all, replace-all?

**Assumptions for this session (state them out loud):** single plain-text document, single user, in-app clipboard, undo/redo required and unlimited, save/load to disk, no rich text, no real-time collaboration (we'll touch it in Day 31 trade-offs).

### 2. Use Cases

- Type text at the cursor.
- Delete a character / a selected range.
- Move the cursor (left/right/to position).
- Cut / Copy the selection to the clipboard; Paste at the cursor.
- Undo the last operation; Redo an undone operation.
- Replace a range with new text (a compound operation).
- Save / Load the document; create a **checkpoint** and restore to it.

### 3. Entities & Responsibilities

| Entity | Responsibility (one sentence) | Does NOT do |
|---|---|---|
| `Document` | Hold and mutate the text buffer (insert/delete). | Track undo history; know about cursor position policy. |
| `Cursor` | Track the caret position and (optionally) a selection range. | Mutate text. |
| `Clipboard` | Hold cut/copied text. | Know about the document structure. |
| `Command` (interface) | Represent one reversible editor operation (`execute`/`undo`). | Store history. |
| Concrete commands | Bind receiver + params; know how to do/undo one op. | Own stacks. |
| `History` | Own undo/redo stacks; run commands. | Know *how* an op reverses (the command does). |
| `EditorController` | Translate user intents into commands and drive `History`. | Mutate the document directly. |
| `Memento` / `EditorState` | Capture a full document+cursor snapshot for checkpoint/restore. | Perform edits. |
| `Caretaker` | Store mementos and hand them back (doesn't inspect them). | Read memento internals. |

### 4. Relationships

- `EditorController` **has-a** `Document`, `Cursor`, `Clipboard`, `History`.
- Each concrete `Command` **references** the `Document` (and possibly `Cursor`/`Clipboard`) as its receiver.
- `History` **aggregates** commands in two stacks.
- `Document` can **create** a `Memento` of its state and **restore** from one; `Caretaker` stores mementos opaquely.
- `MacroCommand` **contains** commands (Composite) — e.g., "Replace" and "Paste-over-selection".

### 5. Interfaces (contracts, not implementations)

- `Command`: `execute() -> None`, `undo() -> None`.
- `Document`: `insert(pos, s)`, `delete(pos, n) -> str`, `content() -> str`, `save_state() -> Memento`, `restore(m: Memento)`.
- `Clipboard`: `copy(text)`, `paste() -> str`.
- `History`: `do(cmd)`, `undo()`, `redo()`.
- `Caretaker`: `save(label, m)`, `get(label) -> Memento`.

### 6. Where the patterns actually belong

- **Command** — every user edit (insert/delete/replace/paste/cut) is a Command so undo/redo and macros work. This is the backbone.
- **Memento** — for **checkpoints** (auto-save points, "restore to last save"), where you want to jump to an entire past state rather than replay/reverse individual ops. Also the safety net for operations that aren't cleanly invertible.
- **Composite** — `MacroCommand` composes commands (Replace = Delete + Insert; Paste-over-selection = Delete + Insert).

Do **not** use Memento for ordinary keystroke undo — that's Command's job and Memento would be O(N) per keystroke.

---

## Guided Reasoning (answer before opening the solution)

1. Give three clarifying questions whose answers most change the class model (e.g., an answer that would force a different design).
2. Why does `Document.delete` return the removed text, while `insert` returns nothing? How does that asymmetry serve undo?
3. Should `Cursor` live inside `Document` or beside it in the controller? Argue via SRP.
4. Command vs Memento: state the rule for when each is the right undo mechanism. Where's the boundary in *this* editor?
5. A "Paste over a selection" replaces selected text with clipboard contents. Which entities are involved and what compound command models it?
6. In the sequence for "cut", what is the order of operations across `Cursor`, `Clipboard`, `Document`, and `History`? What must be captured for undo?
7. Who clears the redo stack, and at which exact moment? Why can't `Document` do it?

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
    class MacroCommand {
        -commands: list~Command~
    }
    class Document {
        -text: str
        +insert(pos, s)
        +delete(pos, n) str
        +content() str
        +save_state() Memento
        +restore(m)
    }
    class Cursor {
        -position: int
        -selection: Optional~tuple~
        +move_to(pos)
        +select(start, end)
        +clear_selection()
    }
    class Clipboard {
        -buffer: str
        +copy(text)
        +paste() str
    }
    class History {
        -undo_stack: list~Command~
        -redo_stack: list~Command~
        +do(cmd)
        +undo()
        +redo()
    }
    class Memento {
        -text: str
        -cursor_pos: int
    }
    class Caretaker {
        -snapshots: dict~str, Memento~
        +save(label, m)
        +get(label) Memento
    }
    class EditorController {
        -doc: Document
        -cursor: Cursor
        -clipboard: Clipboard
        -history: History
        +type(text)
        +delete_back()
        +cut()
        +copy()
        +paste()
        +undo()
        +redo()
        +checkpoint(label)
        +restore(label)
    }
    Command <|.. InsertCommand
    Command <|.. DeleteCommand
    Command <|.. MacroCommand
    MacroCommand o-- "many" Command
    InsertCommand --> Document
    DeleteCommand --> Document
    History o-- "many" Command
    Document ..> Memento : creates
    Caretaker o-- "many" Memento
    EditorController o-- Document
    EditorController o-- Cursor
    EditorController o-- Clipboard
    EditorController o-- History
    EditorController o-- Caretaker
```

### Interaction Modeling (Mermaid sequence)

**Cut (copy selection to clipboard, delete it, record for undo):**

```mermaid
sequenceDiagram
    participant U as User
    participant EC as EditorController
    participant Cur as Cursor
    participant Clip as Clipboard
    participant H as History
    participant DC as DeleteCommand
    participant D as Document

    U->>EC: cut()
    EC->>Cur: selection() -> (start, end)
    EC->>D: content()[start:end]
    EC->>Clip: copy(selected_text)
    EC->>DC: new DeleteCommand(D, start, len)
    EC->>H: do(DeleteCommand)
    H->>DC: execute()
    DC->>D: delete(start, len) -> removed
    H->>H: push undo; clear redo
    EC->>Cur: move_to(start); clear_selection()
```

**Undo, then Redo:**

```mermaid
sequenceDiagram
    participant U as User
    participant EC as EditorController
    participant H as History
    participant C as Command
    participant D as Document

    U->>EC: undo()
    EC->>H: undo()
    H->>C: undo()  %% e.g., re-insert deleted text
    C->>D: insert(pos, removed)
    H->>H: move command to redo stack

    U->>EC: redo()
    EC->>H: redo()
    H->>C: execute()
    C->>D: delete(pos, len)
    H->>H: move command back to undo stack
```

**Checkpoint + restore (Memento):**

```mermaid
sequenceDiagram
    participant U as User
    participant EC as EditorController
    participant D as Document
    participant CT as Caretaker

    U->>EC: checkpoint("before-refactor")
    EC->>D: save_state() -> Memento(text, cursor)
    EC->>CT: save("before-refactor", memento)

    U->>EC: restore("before-refactor")
    EC->>CT: get("before-refactor") -> memento
    EC->>D: restore(memento)
    Note over EC,D: history is cleared/invalidated after a full restore
```

### Design Decisions

1. **Command for edits, Memento for checkpoints.** Keystroke-level undo uses Command (O(edit-size) memory, precise reversal). Coarse "restore to a saved point" uses Memento (a full snapshot). Using Memento per keystroke would be O(document) each time — the classic junior mistake.
2. **`Cursor` is separate from `Document`.** SRP: `Document` owns text bytes; `Cursor` owns "where the user is." A command mutates the document; the controller updates the cursor after. This also lets you have multiple cursors / views over one document later.
3. **`EditorController` never mutates the document directly** — it builds commands and routes them through `History`. This guarantees *every* mutation is undoable. If the controller took a shortcut and mutated `Document`, that change would be invisible to undo — a subtle correctness bug.
4. **`Document.delete` returns removed text** so `DeleteCommand` can capture it for undo. `insert` needs no return because its undo is "delete what I inserted," fully determined by its own args.
5. **`History` clears redo on `do()`** — the only place that's correct, because only the invoker knows a *new* action happened. `Document` can't know; it just sees a mutation.
6. **`Caretaker` treats mementos opaquely** — it stores/returns them without reading internals (encapsulation). Only `Document` can create and interpret its own memento.
7. **Compound ops are Macros (Composite).** Replace and paste-over-selection are `MacroCommand([Delete, Insert])`, giving atomic undo for free.

### Senior-Level Discussion

- **The Command/Memento boundary is the interview's crux.** Verbalize it: "Invertible fine-grained ops → Command; coarse full-state checkpoints or non-invertible transforms → Memento." Mention hybrid strategies: periodic mementos + command replay between them (bounded memory *and* fine-grained undo) — exactly how big editors and databases (checkpoints + WAL) work.
- **Cursor/selection after undo.** A good design restores the cursor to a sensible spot after undo. You can either store cursor position inside each command (undo restores it) or accept a heuristic. Storing it in the command is cleaner and is a strong detail to mention.
- **Buffer representation is deferred.** Today `Document` is "some text buffer." Day 31 confronts list-of-chars vs gap buffer vs rope — a data-structure trade-off that doesn't change *this* class model (that's the point of the abstraction).
- **Collaboration would break this model.** Two users editing concurrently means positions shift under each other; you'd move from Command-with-absolute-positions to Operational Transformation or CRDTs. Flag it as out of scope but show you know the model changes fundamentally.

### Refactoring Exercise

1. Add a `selection` to `Cursor` and design `CopyCommand` (note: copy doesn't mutate the document — is it even a Command? Argue it out).
2. Add cursor position into `InsertCommand`/`DeleteCommand` so undo restores the caret. Update the sequence diagram.
3. Design a hybrid history: a Memento every 50 commands plus the command log between checkpoints. What's the memory bound? How do you undo across a checkpoint boundary?
4. Sketch how the class model would change for two concurrent editors. Which class disappears, which appears (hint: operations become relative, not absolute)?

### Interview Questions

1. Why Command for typing but Memento for "restore to last save"? Where exactly is the boundary?
2. Should the cursor be part of the document? Defend your answer with SRP.
3. Why must the controller route all edits through commands and never mutate the document directly?
4. Model "paste over a selection" — which commands, in what structure?
5. What's the memory cost of Memento-per-keystroke vs Command? Give the complexities.
6. How would collaboration change this design? Name the technique that replaces absolute-position commands.
7. Who clears the redo stack and when? Why can't the Document do it?

</details>
