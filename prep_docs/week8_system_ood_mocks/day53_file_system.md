# Day 53 — In-Memory File System

> Week 8 · System-Level / Infrastructure OOD
> The definitive **Composite** problem. A directory tree is a recursive structure where a directory contains files *and other directories*, uniformly. We build `mkdir`, `ls`, `cat`, `write`, `rm`, `find` on it.

---

## Learning Objective

By the end of this lesson you can:

- Recognize a **recursive part-whole hierarchy** and apply the **Composite** pattern deliberately — not because it's a named pattern, but because clients must treat a file and a directory uniformly.
- Model `Node`, `File`, `Directory`, `Path`, `FileSystem` with correct responsibilities and invariants.
- Implement **path resolution** (absolute/relative, `.`/`..`, normalization) as a first-class concern separate from the tree.
- Implement the core operations and reason about their complexity.
- Analyze the trade-offs of Composite: uniformity vs. type-safety (the "transparent vs. safe" tension), and where **Visitor** would help (`find`, `du`).
- Discuss thread-safety and where locks belong in a tree.

---

## Mental Model

A file system is a **tree of nodes**. The core insight that makes the code clean is that *a client walking a path should not care whether the next component is a file or a directory until it must* — both are `Node`s with a name, a parent, and metadata. Only *directories* can have children; only *files* have content.

**Composite** captures exactly this: a common `Node` interface, a **leaf** (`File`), and a **composite** (`Directory`) that holds child `Node`s. Operations that recurse — `find`, `du` (disk usage), `ls -R` — are expressed once against the `Node` interface and *the recursion falls out of the structure itself*. You never write `if isinstance(node, Directory)` at every call site; the directory knows how to recurse into its children, and the file knows it's a leaf.

The second insight: **path resolution is not part of the tree** — it's a traversal *algorithm over* the tree. Splitting `/a/b/../c` into components, resolving `.`/`..`, and walking from root or cwd is a distinct responsibility. Fusing it into `Directory` bloats the node; separating it keeps both clean.

The design tension Composite forces you to name: **transparent** (put `add_child`/`get_content` on the base `Node` so all nodes look identical — but calling `add_child` on a file is a runtime error) vs. **safe** (only `Directory` has `add_child`, only `File` has content — but clients must type-check). Senior candidates state this tension explicitly and pick deliberately.

---

## Why This Matters

- The in-memory file system is *the* canonical Composite interview problem (LeetCode 588, and a staple at every level). Getting the recursion and path resolution clean is a direct competence signal.
- It teaches you to justify a pattern by the *structure of the problem* (recursive part-whole) rather than by vocabulary — exactly the discipline this program is built on.
- The transparent-vs-safe tension is a genuine design decision with no free answer; being able to argue both sides is senior-level.
- It sets up **Visitor** naturally (traversals that don't belong on the nodes) and **thread-safety in trees** (subtree locking, lock ordering) — both rich follow-ups.

---

## Concept

### Step 1 — Requirements

**Functional:**
- `mkdir(path)` — create a directory (and intermediate dirs, mkdir -p style).
- `ls(path)` — list a directory's children (sorted), or the file name if path is a file.
- `write(path, content)` — create/overwrite a file's content.
- `cat(path)` — read a file's content.
- `rm(path)` — remove a file or a directory (recursively).
- `find(path, predicate)` — recursively find nodes matching a predicate (name/glob/size).

**Non-functional:**
- Correct handling of **absolute and relative paths**, `.`, `..`, trailing slashes, root `/`.
- Clear **errors** for "not found", "not a directory", "is a directory", "already exists".
- Reasonable **complexity** — resolution is O(path depth); `ls` is O(children); `find` is O(subtree).
- **Thread-safety** discussed (subtree locking).

**Boundary:** persistence to disk, permissions/ownership, symlinks, hard links — out of scope initially (symlinks and links are excellent extensions).

### Step 2 — Entities & responsibilities

- **`Node`** (abstract base): `name`, `parent`, `created_at`; abstract `size()`. The common type clients hold.
- **`File`** (leaf): owns `content: str`; `size()` = `len(content)`. Cannot have children.
- **`Directory`** (composite): owns `children: dict[str, Node]`; `add`, `remove`, `get_child`; `size()` = sum of children's sizes (recursion). 
- **`Path`**: value object that parses a string into components and knows absolute vs relative; provides normalization.
- **`FileSystem`**: the facade holding `root` and (optionally) a `cwd`. Owns **resolution** and the public ops. This is where locking lives.

### Step 3 — Composite structure

```
Node (abstract: name, parent, size())
 ├── File (leaf: content)
 └── Directory (composite: children: dict[name -> Node])
```

Directory operations that recurse (`size`, `find`, walk) are implemented by delegating to children, which are themselves `Node`s. A `File` terminates the recursion (it's a leaf). This is the whole point: **no call site enumerates node types; the structure recurses itself.**

### Step 4 — Path resolution

`resolve(path_str, start)`:
1. Parse into components. If it starts with `/`, `start = root`.
2. For each component: `.` → stay; `..` → go to `parent` (root's parent is root); else descend into `get_child(component)`.
3. If any intermediate component is missing or is a `File` (can't descend), raise the appropriate error.
4. Return the resolved `Node` (or its parent + final name, for create operations).

Two resolution modes: **resolve-existing** (for `cat`, `ls`, `rm`) and **resolve-parent-for-create** (for `mkdir`, `write` — you need the parent dir and the new leaf's name).

### Step 5 — Transparent vs safe Composite

- **Transparent:** `add_child`, `get_content` on `Node`. Uniform clients, but `file.add_child(...)` must raise at runtime.
- **Safe:** child ops only on `Directory`, content only on `File`. Clients `isinstance`-check, but illegal calls are compile-visible (type-checker catches them).

We choose **safe** (child ops on `Directory`, content on `File`) and keep only the truly-common members (`name`, `size()`) on `Node`. This gives type safety where it matters and still lets recursion work through the `Node` interface for `size`/traversal.

### Step 6 — Concurrency

The tree is shared mutable state. Options:
- **Single global lock** on the `FileSystem`: simple, correct, serializes everything.
- **Per-directory locks** with a **global lock order** (e.g., by depth then name, or by node id) to avoid deadlock when an operation touches two directories (e.g., `mv`).
- **Read/write concerns:** `ls`/`cat` are reads; `mkdir`/`write`/`rm` are writes. A subtree read-write lock is possible but must handle a rename moving a subtree under a locked ancestor.

We implement the global-lock baseline and discuss subtree locking.

---

## Guided Reasoning

Answer before opening the solution.

1. Why is this a Composite problem specifically? Name the "part," the "whole," and the operation that must treat them uniformly. What would the code look like *without* Composite?
2. Which members belong on `Node`, which only on `File`, which only on `Directory`? Defend the "safe" split against the "transparent" one.
3. `find` and `du` recurse the whole subtree. Show how the recursion "falls out of the structure" — i.e., why you don't write a type switch at each level.
4. Why is path resolution a separate responsibility from the tree? What bloats if you put `resolve` on `Directory`?
5. Resolve `/a/./b/../c` step by step. What is `..` from root? What error if `b` is a file?
6. `mkdir /a/b/c` when `/a` doesn't exist — mkdir -p semantics. What is the resolution + creation sequence, and what's the invariant on intermediate nodes?
7. `rm` of a non-empty directory: what does `rm` vs `rm -r` mean, and how does the recursion terminate? Who updates the parent's children map?
8. `write` to an existing file vs a new file vs a path whose parent is a file — three cases, three outcomes. Enumerate them.
9. Where does a `find(predicate)` traversal belong — on `Directory`, on `FileSystem`, or as a **Visitor**? Argue for Visitor and say what it decouples.
10. Two threads `mkdir` the same new path concurrently. Give the race and the lock that fixes it. Then: `mv /a /b/a` touches two directories — how do you avoid deadlock?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Node {
        <<abstract>>
        +name: str
        +parent: Directory
        +created_at: float
        +size()* int
        +path() str
    }
    class File {
        +content: str
        +size() int
    }
    class Directory {
        -children: dict~str, Node~
        +add(node) None
        +remove(name) None
        +get_child(name) Optional~Node~
        +list_names() list~str~
        +size() int
    }
    class Path {
        +components: list~str~
        +is_absolute: bool
        +parse(s)$ Path
    }
    class FileSystem {
        -root: Directory
        -lock: RLock
        +mkdir(path) None
        +ls(path) list~str~
        +write(path, content) None
        +cat(path) str
        +rm(path) None
        +find(path, predicate) list~Node~
        -_resolve(path) Node
        -_resolve_parent(path) tuple
    }
    class Visitor {
        <<protocol>>
        +visit_file(f) None
        +visit_dir(d) None
    }

    Node <|-- File
    Node <|-- Directory
    Directory o-- "0..*" Node : children
    FileSystem o-- Directory : root
    FileSystem ..> Path : parses
    FileSystem ..> Visitor : optional traversals
```

### Interaction Modeling (Mermaid sequence)

**`write("/a/b/f.txt", "hi")` with resolve-parent-for-create:**

```mermaid
sequenceDiagram
    participant C as Client
    participant FS as FileSystem
    participant R as root(Directory)
    participant A as /a (Directory)
    participant B as /a/b (Directory)

    C->>FS: write("/a/b/f.txt", "hi")
    FS->>FS: lock; Path.parse -> [a, b, f.txt]
    FS->>R: get_child("a") -> A
    FS->>A: get_child("b") -> B
    Note over FS,B: parent=B, leaf name="f.txt"
    alt f.txt exists and is a File
        FS->>B: get_child("f.txt").content = "hi"
    else new
        FS->>B: add(File("f.txt", "hi"))
    else parent component is a File
        FS-->>C: NotADirectoryError
    end
    FS->>FS: unlock
```

**`find` recursion (Composite + Visitor):**

```mermaid
sequenceDiagram
    participant FS as FileSystem
    participant D as Directory.accept(v)
    participant Ch as each child Node
    FS->>D: accept(collector)
    D->>D: v.visit_dir(self)
    loop each child
        D->>Ch: child.accept(v)
        Ch->>Ch: File-> v.visit_file(self)  OR  Dir-> recurse
    end
    Note over FS,Ch: recursion driven by structure, no isinstance at call sites
```

### Design Decisions

1. **Composite with a "safe" split.** `Node` holds only `name`, `parent`, `size()`, `path()`. `File` owns `content`; `Directory` owns `children` + child ops. Illegal calls (`file.add`) don't exist on the type — the type-checker catches misuse. We accept that clients occasionally `isinstance`-check, because the alternative (transparent) hides real errors until runtime.
2. **`size()` on `Node`, recursive on `Directory`.** This is the pure Composite win: `Directory.size()` sums `child.size()` for all children; `File.size()` returns content length. The recursion is structural — no type switch.
3. **Path is a value object; resolution lives in `FileSystem`.** The tree stays focused on structure; traversal/normalization is the facade's job. Two resolution helpers: `_resolve` (must exist) and `_resolve_parent` (for create).
4. **`FileSystem` owns the lock.** Global `RLock` baseline: correct and simple. Subtree/per-dir locking discussed as the scaling step with a defined lock order.
5. **Visitor for open-ended traversals** (`find`, `du`, `tree`). These don't belong on nodes (they'd bloat `Directory` and couple it to every new query). Visitor keeps the node classes closed while queries stay open.

### Python Implementation

```python
from __future__ import annotations
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol


# ---------- Path value object ----------
@dataclass(frozen=True)
class Path:
    components: tuple[str, ...]
    is_absolute: bool

    @staticmethod
    def parse(s: str) -> "Path":
        is_abs = s.startswith("/")
        raw = [c for c in s.split("/") if c != ""]   # drops "" from // and trailing /
        return Path(tuple(raw), is_abs)


# ---------- Composite: Node / File / Directory ----------
class Node(ABC):
    def __init__(self, name: str) -> None:
        self.name = name
        self.parent: Optional["Directory"] = None
        self.created_at = time.time()

    @abstractmethod
    def size(self) -> int: ...

    def path(self) -> str:
        parts, n = [], self
        # root is its own parent (n.parent is n); stop there to avoid looping.
        while n.parent is not None and n.parent is not n:
            parts.append(n.name)
            n = n.parent
        return "/" + "/".join(reversed(parts))

    def accept(self, visitor: "Visitor") -> None:      # Visitor hook
        raise NotImplementedError


class File(Node):                                       # LEAF
    def __init__(self, name: str, content: str = "") -> None:
        super().__init__(name)
        self.content = content

    def size(self) -> int:
        return len(self.content)

    def accept(self, visitor: "Visitor") -> None:
        visitor.visit_file(self)


class Directory(Node):                                  # COMPOSITE
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self._children: Dict[str, Node] = {}

    def add(self, node: Node) -> None:
        if node.name in self._children:
            raise FileExistsError(f"{node.name} already exists in {self.path()}")
        node.parent = self
        self._children[node.name] = node

    def remove(self, name: str) -> None:
        if name not in self._children:
            raise FileNotFoundError(name)
        del self._children[name]

    def get_child(self, name: str) -> Optional[Node]:
        return self._children.get(name)

    def list_names(self) -> List[str]:
        return sorted(self._children.keys())

    def size(self) -> int:                              # recursive Composite op
        return sum(child.size() for child in self._children.values())

    def accept(self, visitor: "Visitor") -> None:
        visitor.visit_dir(self)
        for child in list(self._children.values()):
            child.accept(visitor)                       # structure drives recursion


# ---------- Visitor (open-ended traversals off the node classes) ----------
class Visitor(Protocol):
    def visit_file(self, f: File) -> None: ...
    def visit_dir(self, d: Directory) -> None: ...


class FindVisitor:
    def __init__(self, predicate: Callable[[Node], bool]) -> None:
        self._pred = predicate
        self.matches: List[Node] = []

    def visit_file(self, f: File) -> None:
        if self._pred(f):
            self.matches.append(f)

    def visit_dir(self, d: Directory) -> None:
        if self._pred(d):
            self.matches.append(d)


# ---------- FileSystem facade ----------
class FileSystem:
    def __init__(self) -> None:
        self._root = Directory("")
        self._root.parent = self._root      # root's parent is itself (.. at root = root)
        self._lock = threading.RLock()

    # ---- resolution ----
    def _resolve(self, path_str: str) -> Node:
        path = Path.parse(path_str)
        node: Node = self._root
        for comp in path.components:
            if comp == ".":
                continue
            if comp == "..":
                node = node.parent  # type: ignore[assignment]
                continue
            if not isinstance(node, Directory):
                raise NotADirectoryError(f"{node.path()} is not a directory")
            child = node.get_child(comp)
            if child is None:
                raise FileNotFoundError(path_str)
            node = child
        return node

    def _resolve_parent(self, path_str: str) -> tuple[Directory, str]:
        path = Path.parse(path_str)
        if not path.components:
            raise ValueError("cannot operate on root")
        *parent_comps, leaf = path.components
        parent = self._resolve("/" + "/".join(parent_comps)) if parent_comps else self._root
        if not isinstance(parent, Directory):
            raise NotADirectoryError(f"{parent.path()} is not a directory")
        return parent, leaf

    # ---- operations ----
    def mkdir(self, path_str: str) -> None:
        """mkdir -p: create intermediate directories as needed."""
        with self._lock:
            node: Node = self._root
            for comp in Path.parse(path_str).components:
                if comp in (".", ".."):
                    continue
                assert isinstance(node, Directory)
                child = node.get_child(comp)
                if child is None:
                    d = Directory(comp)
                    node.add(d)
                    node = d
                elif isinstance(child, Directory):
                    node = child
                else:
                    raise NotADirectoryError(f"{child.path()} is a file")

    def ls(self, path_str: str) -> List[str]:
        with self._lock:
            node = self._resolve(path_str)
            if isinstance(node, Directory):
                return node.list_names()
            return [node.name]

    def write(self, path_str: str, content: str) -> None:
        with self._lock:
            parent, leaf = self._resolve_parent(path_str)
            existing = parent.get_child(leaf)
            if existing is None:
                parent.add(File(leaf, content))
            elif isinstance(existing, File):
                existing.content = content          # overwrite
            else:
                raise IsADirectoryError(f"{existing.path()} is a directory")

    def cat(self, path_str: str) -> str:
        with self._lock:
            node = self._resolve(path_str)
            if not isinstance(node, File):
                raise IsADirectoryError(f"{node.path()} is a directory")
            return node.content

    def rm(self, path_str: str) -> None:
        with self._lock:
            node = self._resolve(path_str)
            if node.parent is node:
                raise ValueError("cannot remove root")
            node.parent.remove(node.name)           # subtree GC'd by dropping the ref

    def find(self, path_str: str, predicate: Callable[[Node], bool]) -> List[Node]:
        with self._lock:
            start = self._resolve(path_str)
            v = FindVisitor(predicate)
            start.accept(v)                         # Visitor + Composite recursion
            return v.matches

    def du(self, path_str: str) -> int:
        with self._lock:
            return self._resolve(path_str).size()
```

### Tests

```python
import pytest


def fs_with_tree():
    fs = FileSystem()
    fs.mkdir("/a/b/c")
    fs.write("/a/b/f.txt", "hello")
    fs.write("/a/g.txt", "world!!")
    return fs


def test_mkdir_p_and_ls():
    fs = fs_with_tree()
    assert fs.ls("/") == ["a"]
    assert fs.ls("/a") == ["b", "g.txt"]
    assert fs.ls("/a/b") == ["c", "f.txt"]


def test_cat_and_write_overwrite():
    fs = fs_with_tree()
    assert fs.cat("/a/b/f.txt") == "hello"
    fs.write("/a/b/f.txt", "bye")
    assert fs.cat("/a/b/f.txt") == "bye"


def test_path_dotdot_and_dot():
    fs = fs_with_tree()
    assert fs.cat("/a/b/../g.txt") == "world!!"     # .. climbs to /a
    assert fs.ls("/a/./b") == ["c", "f.txt"]        # . stays


def test_dotdot_at_root_is_root():
    fs = fs_with_tree()
    assert fs.ls("/..") == ["a"]                    # root's parent is root


def test_cat_on_directory_errors():
    fs = fs_with_tree()
    with pytest.raises(IsADirectoryError):
        fs.cat("/a/b")


def test_write_where_parent_is_file_errors():
    fs = fs_with_tree()
    with pytest.raises(NotADirectoryError):
        fs.write("/a/g.txt/x", "nope")              # g.txt is a file, can't descend


def test_rm_recursive_drops_subtree():
    fs = fs_with_tree()
    fs.rm("/a/b")
    assert fs.ls("/a") == ["g.txt"]
    with pytest.raises(FileNotFoundError):
        fs.cat("/a/b/f.txt")


def test_du_is_recursive_composite():
    fs = fs_with_tree()
    # /a/b/f.txt = 5, /a/g.txt = 7  -> /a subtree = 12
    assert fs.du("/a") == 12
    assert fs.du("/a/b") == 5


def test_find_by_predicate_via_visitor():
    fs = fs_with_tree()
    txts = fs.find("/", lambda n: isinstance(n, File) and n.name.endswith(".txt"))
    assert sorted(n.name for n in txts) == ["f.txt", "g.txt"]


def test_mkdir_existing_is_idempotent_for_dirs():
    fs = fs_with_tree()
    fs.mkdir("/a/b")            # already exists as a dir -> no error, just walks in
    assert fs.ls("/a") == ["b", "g.txt"]
```

### Code Walkthrough

- **`Directory.size()` is three lines and recursive** — `sum(child.size() for child in children)`. `File.size()` terminates it. `test_du_is_recursive_composite` proves `/a` = 12 without a single `isinstance` in the size code. This is the Composite payoff.
- **`accept`/`Visitor` drives `find`.** `Directory.accept` calls `visit_dir(self)` then recurses into children; `File.accept` calls `visit_file(self)`. The traversal logic lives in the *structure*, and the *query* lives in the visitor — so adding a new query (`du`, `grep`, `tree`) never touches the node classes. `test_find_by_predicate_via_visitor` uses it.
- **Resolution is one loop** over path components handling `.`, `..`, and descent, raising `NotADirectoryError` when it hits a file mid-path (`test_write_where_parent_is_file_errors`) and `FileNotFoundError` for a missing component.
- **Root's parent is itself**, so `..` at root is a no-op (`test_dotdot_at_root_is_root`) — a small but classic correctness detail.
- **`_resolve_parent`** returns `(parent_dir, leaf_name)` so create ops know *where* to attach the new node — the "resolve-parent-for-create" mode. `write` then branches over the three cases: new file, overwrite existing file, or error if the name is a directory.
- **`rm` drops the reference** from the parent's children dict; Python GC reclaims the whole subtree. No manual recursive delete needed — dropping the root of a subtree orphans it.

### Senior Discussion

- **Why Composite here and not just nested dicts?** You *could* use nested dicts, but then every operation re-implements "is this a file or dir?" and recursion by hand, and you lose a place to hang behavior (`size`, `accept`, metadata). Composite gives a typed `Node` interface so recursion and polymorphism do the work; operations like `du` become trivial.
- **Transparent vs safe.** I chose safe: child ops only on `Directory`. The cost is occasional `isinstance` in the facade; the benefit is that `file.add_child(...)` is a *type error*, not a runtime surprise. Transparent Composite (everything on `Node`) reads uniformly but converts design errors into runtime exceptions — a bad trade for infrastructure code.
- **Why Visitor for `find`/`du`?** Traversal-based queries are open-ended (grep, size, tree, permission audit). Putting each on `Directory` bloats it and couples the node to every future query (Open/Closed violation). Visitor keeps `Node`/`Directory` closed and lets queries multiply freely. The one cost: adding a *new node type* forces every visitor to add a method (the classic Visitor trade-off) — acceptable because node types are stable (file/dir) while queries churn.
- **Concurrency.** Baseline is a single `RLock` on the `FileSystem` — every op serializes. It's correct and often fine. To scale, use **per-directory locks** with a **global order** (e.g., lock ancestors before descendants, and for `mv` touching two subtrees, acquire in a canonical order like by node id) to prevent deadlock. Reads (`ls`, `cat`) could use a shared lock; the danger is a `mv` moving a subtree under a node another thread is reading — the rename must lock both old and new parents.
- **`mkdir -p` idempotency.** Re-`mkdir`ing an existing directory is a no-op (walk in), but hitting an existing *file* on the path is an error — `test_mkdir_existing_is_idempotent_for_dirs` and `test_write_where_parent_is_file_errors` pin both.

### Refactoring Exercise

1. **Symlinks.** Add a `SymLink(Node)` that points to a target path; resolution must follow it (with a cycle-guard / max-hops). Where does resolution change, and what new error appears?
2. **Move/rename (`mv`).** Implement `mv(src, dst)`. Handle dst existing, dst being a directory (move *into* it), and the two-directory locking order to avoid deadlock.
3. **Glob in `find`.** Support `find("/", "*.txt")` with a glob predicate. Reuse the Visitor — prove only the predicate/visitor changes.
4. **Quota.** Add a per-directory byte quota enforced on `write`. Where does the check live so it composes with the recursive `size()`?

### Interview Questions

1. Why Composite here? Name the part, the whole, and the operation that treats them uniformly. Sketch the non-Composite version.
2. Which members go on `Node` vs `File` vs `Directory`? Defend safe over transparent.
3. Show how `du`/`find` recursion "falls out of the structure" — why no type switch at each level?
4. Why is path resolution separate from the tree? What bloats if it lives on `Directory`?
5. Resolve `/a/./b/../c`. What is `..` at root? What error if `b` is a file?
6. Describe `mkdir -p /a/b/c` when `/a` is missing. What's the invariant on intermediate nodes?
7. `write` — enumerate the three cases (new / overwrite / parent-is-file) and outcomes.
8. Why put `find` in a Visitor? What does it decouple, and what's the trade-off?
9. Two threads `mkdir` the same path — the race and the fix. Then avoid deadlock for `mv` across two dirs.
10. How does `rm -r` reclaim the subtree in Python without a manual recursive delete?

</details>
