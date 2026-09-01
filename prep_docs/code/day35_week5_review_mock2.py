"""Auto-extracted runnable code from day35_week5_review_mock2.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
