"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day53_file_system.py   (executes embedded tests via a no-dep shim)
"""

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
