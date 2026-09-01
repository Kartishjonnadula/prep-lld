"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day14_tictactoe_weekly_review.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from collections import defaultdict
from enum import Enum, auto


class Mark(Enum):
    X = "X"
    O = "O"


class GameStatus(Enum):
    IN_PROGRESS = auto()
    WIN = auto()
    DRAW = auto()


class IllegalMove(Exception):
    pass


class Player:
    def __init__(self, name: str, mark: Mark) -> None:
        self.name = name
        self.mark = mark


class Board:
    def __init__(self, size: int = 3, win_len: int | None = None) -> None:
        self.size = size
        self.win_len = win_len or size          # default: full line (K == N)
        self._grid: list[list[Mark | None]] = [[None] * size for _ in range(size)]
        self._row: dict[Mark, list[int]] = defaultdict(lambda: [0] * size)
        self._col: dict[Mark, list[int]] = defaultdict(lambda: [0] * size)
        self._diag: dict[Mark, int] = defaultdict(int)
        self._anti: dict[Mark, int] = defaultdict(int)
        self._moves = 0

    def is_valid(self, r: int, c: int) -> bool:
        return 0 <= r < self.size and 0 <= c < self.size and self._grid[r][c] is None

    def is_full(self) -> bool:
        return self._moves == self.size * self.size

    def place(self, mark: Mark, r: int, c: int) -> bool:
        """Place mark; return True if this move wins. Assumes is_valid checked."""
        self._grid[r][c] = mark
        self._moves += 1
        target = self.win_len

        self._row[mark][r] += 1
        self._col[mark][c] += 1
        if r == c:
            self._diag[mark] += 1
        if r + c == self.size - 1:
            self._anti[mark] += 1

        # For K == N this is exact; for K < N a windowed check is needed.
        return (
            self._row[mark][r] == target
            or self._col[mark][c] == target
            or self._diag[mark] == target
            or self._anti[mark] == target
        )


class Game:
    def __init__(self, players: list[Player], size: int = 3,
                 win_len: int | None = None) -> None:
        if len(players) < 2:
            raise ValueError("need at least 2 players")
        self.players = players
        self.board = Board(size, win_len)
        self._turn = 0
        self.status = GameStatus.IN_PROGRESS
        self.winner: Player | None = None

    def current_player(self) -> Player:
        return self.players[self._turn]

    def move(self, r: int, c: int) -> GameStatus:
        if self.status is not GameStatus.IN_PROGRESS:
            raise IllegalMove("game is over")
        if not self.board.is_valid(r, c):
            raise IllegalMove(f"cell ({r},{c}) is invalid or occupied")

        player = self.current_player()
        won = self.board.place(player.mark, r, c)
        if won:
            self.status = GameStatus.WIN
            self.winner = player
        elif self.board.is_full():
            self.status = GameStatus.DRAW
        else:
            self._turn = (self._turn + 1) % len(self.players)
        return self.status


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
