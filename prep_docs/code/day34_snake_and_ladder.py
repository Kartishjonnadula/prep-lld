"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day34_snake_and_ladder.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Dict, List, Optional
import random


class Dice(ABC):
    @abstractmethod
    def roll(self) -> int: ...


class StandardDice(Dice):
    def __init__(self, count: int = 1) -> None:
        self._count = count
    def roll(self) -> int:
        return sum(random.randint(1, 6) for _ in range(self._count))


class FixedDice(Dice):
    """Deterministic dice for tests: cycles through a preset list."""
    def __init__(self, rolls: List[int]) -> None:
        self._rolls = rolls
        self._i = 0
    def roll(self) -> int:
        r = self._rolls[self._i % len(self._rolls)]
        self._i += 1
        return r


@dataclass(frozen=True)
class Jump:
    start: int
    end: int
    def is_snake(self) -> bool: return self.end < self.start
    def is_ladder(self) -> bool: return self.end > self.start


class Board:
    def __init__(self, size: int, jumps: List[Jump]) -> None:
        self._size = size
        self._jumps: Dict[int, int] = {}
        self._ends: set[int] = set()
        for j in jumps:
            self._add(j)

    def _add(self, j: Jump) -> None:
        if not (1 <= j.start <= self._size) or not (1 <= j.end <= self._size):
            raise ValueError(f"jump {j} out of range 1..{self._size}")
        if j.start == j.end:
            raise ValueError(f"jump {j} has no effect")
        if j.start in self._jumps:
            raise ValueError(f"two jumps start at {j.start}")
        # forbid chaining: a jump must not start where another ends,
        # nor end where another starts.
        if j.start in self._ends or j.end in self._jumps or j.end in self._ends:
            raise ValueError(f"jump {j} chains with an existing jump")
        self._jumps[j.start] = j.end
        self._ends.add(j.end)

    @property
    def size(self) -> int:
        return self._size

    def resolve(self, square: int) -> int:
        return self._jumps.get(square, square)   # plain dict: read-only, no mutation

    def next_position(self, current: int, roll: int) -> int:
        target = current + roll
        if target > self._size:                  # exact-landing: overshoot -> stay
            return current
        if target == self._size:                 # exact win
            return self._size
        return self.resolve(target)              # apply any jump


@dataclass
class Player:
    name: str
    position: int = 0


@dataclass
class TurnResult:
    player: Player
    roll: int
    old_position: int
    new_position: int
    won: bool


class Game:
    def __init__(self, board: Board, dice: Dice, players: List[Player]) -> None:
        if len(players) < 2:
            raise ValueError("need at least 2 players")
        self._board = board
        self._dice = dice
        self._players = players
        self._finished: List[Player] = []

    def play_turn(self, player: Player) -> TurnResult:
        r = self._dice.roll()
        old = player.position
        new = self._board.next_position(old, r)
        player.position = new
        won = new == self._board.size
        if won:
            self._finished.append(player)
        return TurnResult(player, r, old, new, won)

    def play(self) -> List[Player]:
        """Play until all but one finish; returns finishing order (ranking)."""
        active = list(self._players)
        while len(active) > 1:
            for player in list(active):
                res = self.play_turn(player)
                if res.won:
                    active.remove(player)
        self._finished.extend(active)             # last player ranked last
        return self._finished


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
