"""Auto-extracted runnable code from day33_chess_implementation.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional


class Color(Enum):
    WHITE = "W"
    BLACK = "B"

    def opponent(self) -> "Color":
        return Color.BLACK if self is Color.WHITE else Color.WHITE


@dataclass(frozen=True)
class Position:
    row: int
    col: int

    def offset(self, dr: int, dc: int) -> "Position":
        return Position(self.row + dr, self.col + dc)

    def on_board(self) -> bool:
        return 0 <= self.row < 8 and 0 <= self.col < 8


# ---------------- Piece hierarchy (inheritance, justified) ----------------
class Piece(ABC):
    def __init__(self, color: Color) -> None:
        self.color = color
        self.has_moved = False

    @abstractmethod
    def candidate_moves(self, board: "Board", pos: Position) -> List[Position]:
        """Pseudo-legal targets: geometry + blocking + captures. No self-check filter."""

    @abstractmethod
    def symbol(self) -> str: ...

    def _is_enemy(self, board: "Board", pos: Position) -> bool:
        p = board.piece_at(pos)
        return p is not None and p.color != self.color


class SlidingPiece(Piece):
    """Template: walk each direction until blocked. Subclasses supply directions."""
    @abstractmethod
    def directions(self) -> List[tuple[int, int]]: ...

    def candidate_moves(self, board: "Board", pos: Position) -> List[Position]:
        out: List[Position] = []
        for dr, dc in self.directions():
            nxt = pos.offset(dr, dc)
            while nxt.on_board():
                occupant = board.piece_at(nxt)
                if occupant is None:
                    out.append(nxt)
                else:
                    if occupant.color != self.color:
                        out.append(nxt)      # capture
                    break                    # blocked either way
                nxt = nxt.offset(dr, dc)
        return out


class Rook(SlidingPiece):
    def directions(self): return [(1, 0), (-1, 0), (0, 1), (0, -1)]
    def symbol(self): return "R"


class Bishop(SlidingPiece):
    def directions(self): return [(1, 1), (1, -1), (-1, 1), (-1, -1)]
    def symbol(self): return "B"


class Queen(SlidingPiece):
    def directions(self):
        return [(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)]
    def symbol(self): return "Q"


class Knight(Piece):
    _JUMPS = [(2, 1), (2, -1), (-2, 1), (-2, -1), (1, 2), (1, -2), (-1, 2), (-1, -2)]
    def candidate_moves(self, board, pos):
        out = []
        for dr, dc in self._JUMPS:
            nxt = pos.offset(dr, dc)
            if nxt.on_board():
                occ = board.piece_at(nxt)
                if occ is None or occ.color != self.color:
                    out.append(nxt)
        return out
    def symbol(self): return "N"


class King(Piece):
    def candidate_moves(self, board, pos):
        out = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nxt = pos.offset(dr, dc)
                if nxt.on_board():
                    occ = board.piece_at(nxt)
                    if occ is None or occ.color != self.color:
                        out.append(nxt)
        return out
    def symbol(self): return "K"


class Pawn(Piece):
    def candidate_moves(self, board, pos):
        out = []
        direction = -1 if self.color == Color.WHITE else 1   # white moves up (row 0 top)
        one = pos.offset(direction, 0)
        if one.on_board() and board.piece_at(one) is None:
            out.append(one)
            start_row = 6 if self.color == Color.WHITE else 1
            two = pos.offset(2 * direction, 0)
            if pos.row == start_row and board.piece_at(two) is None:
                out.append(two)
        for dc in (-1, 1):                                    # captures
            diag = pos.offset(direction, dc)
            if diag.on_board() and self._is_enemy(board, diag):
                out.append(diag)
        return out
    def symbol(self): return "P"


# ---------------- Board ----------------
class Board:
    def __init__(self) -> None:
        self._grid: List[List[Optional[Piece]]] = [[None] * 8 for _ in range(8)]

    def piece_at(self, pos: Position) -> Optional[Piece]:
        return self._grid[pos.row][pos.col]

    def place(self, piece: Optional[Piece], pos: Position) -> None:
        self._grid[pos.row][pos.col] = piece

    def move(self, frm: Position, to: Position) -> Optional[Piece]:
        captured = self._grid[to.row][to.col]
        self._grid[to.row][to.col] = self._grid[frm.row][frm.col]
        self._grid[frm.row][frm.col] = None
        return captured

    def find_king(self, color: Color) -> Optional[Position]:
        for r in range(8):
            for c in range(8):
                p = self._grid[r][c]
                if isinstance(p, King) and p.color == color:
                    return Position(r, c)
        return None

    def positions_of(self, color: Color) -> List[Position]:
        out = []
        for r in range(8):
            for c in range(8):
                p = self._grid[r][c]
                if p is not None and p.color == color:
                    out.append(Position(r, c))
        return out


# ---------------- Move + Command ----------------
@dataclass(frozen=True)
class Move:
    frm: Position
    to: Position


class MoveCommand:
    """Encapsulates an applied move for undo (Command)."""
    def __init__(self, board: Board, move: Move) -> None:
        self._board = board
        self._move = move
        self._captured: Optional[Piece] = None
        self._moved_had_moved: bool = False

    def execute(self) -> None:
        piece = self._board.piece_at(self._move.frm)
        assert piece is not None
        self._moved_had_moved = piece.has_moved
        self._captured = self._board.move(self._move.frm, self._move.to)
        piece.has_moved = True

    def undo(self) -> None:
        piece = self._board.piece_at(self._move.to)
        self._board.place(piece, self._move.frm)
        self._board.place(self._captured, self._move.to)  # restore capture (or None)
        if piece is not None:
            piece.has_moved = self._moved_had_moved


# ---------------- Validator ----------------
class MoveValidator:
    def is_in_check(self, board: Board, color: Color) -> bool:
        king_pos = board.find_king(color)
        if king_pos is None:
            return False
        for pos in board.positions_of(color.opponent()):
            attacker = board.piece_at(pos)
            if king_pos in attacker.candidate_moves(board, pos):
                return True
        return False

    def is_pseudo_legal(self, board: Board, move: Move, color: Color) -> bool:
        piece = board.piece_at(move.frm)
        if piece is None or piece.color != color:
            return False
        return move.to in piece.candidate_moves(board, move.frm)

    def is_legal(self, board: Board, move: Move, color: Color) -> bool:
        if not self.is_pseudo_legal(board, move, color):
            return False
        cmd = MoveCommand(board, move)      # simulate via apply+undo
        cmd.execute()
        safe = not self.is_in_check(board, color)
        cmd.undo()
        return safe

    def legal_moves(self, board: Board, color: Color) -> List[Move]:
        moves = []
        for frm in board.positions_of(color):
            piece = board.piece_at(frm)
            for to in piece.candidate_moves(board, frm):
                m = Move(frm, to)
                if self.is_legal(board, m, color):
                    moves.append(m)
        return moves


# ---------------- Game ----------------
class GameStatus(Enum):
    ONGOING = "ONGOING"
    CHECK = "CHECK"
    CHECKMATE = "CHECKMATE"
    STALEMATE = "STALEMATE"


class Game:
    def __init__(self, board: Board, validator: Optional[MoveValidator] = None) -> None:
        self.board = board
        self.validator = validator or MoveValidator()
        self.turn = Color.WHITE
        self.history: List[MoveCommand] = []

    def make_move(self, frm: Position, to: Position) -> bool:
        move = Move(frm, to)
        if not self.validator.is_legal(self.board, move, self.turn):
            return False
        cmd = MoveCommand(self.board, move)
        cmd.execute()
        self.history.append(cmd)
        self.turn = self.turn.opponent()
        return True

    def undo(self) -> None:
        if not self.history:
            return
        self.history.pop().undo()
        self.turn = self.turn.opponent()

    def status(self) -> GameStatus:
        color = self.turn
        in_check = self.validator.is_in_check(self.board, color)
        has_moves = len(self.validator.legal_moves(self.board, color)) > 0
        if in_check and not has_moves:
            return GameStatus.CHECKMATE
        if not in_check and not has_moves:
            return GameStatus.STALEMATE
        return GameStatus.CHECK if in_check else GameStatus.ONGOING

def _empty(): return Board()

def test_rook_blocked_and_captures():
    b = _empty()
    b.place(Rook(Color.WHITE), Position(4, 4))
    b.place(Pawn(Color.WHITE), Position(4, 6))   # friendly blocks
    b.place(Pawn(Color.BLACK), Position(2, 4))   # enemy capturable
    moves = b.piece_at(Position(4, 4)).candidate_moves(b, Position(4, 4))
    assert Position(4, 5) in moves               # up to friendly, not onto it
    assert Position(4, 6) not in moves
    assert Position(2, 4) in moves               # can capture enemy
    assert Position(1, 4) not in moves           # blocked beyond capture

def test_knight_jumps_over():
    b = _empty()
    b.place(Knight(Color.WHITE), Position(4, 4))
    b.place(Pawn(Color.WHITE), Position(3, 4))   # adjacent, ignored by knight
    moves = b.piece_at(Position(4, 4)).candidate_moves(b, Position(4, 4))
    assert Position(2, 5) in moves and Position(6, 3) in moves

def test_self_check_is_illegal():
    b = _empty()
    b.place(King(Color.WHITE), Position(7, 4))
    b.place(Bishop(Color.WHITE), Position(6, 4))  # pinned in front of king
    b.place(Rook(Color.BLACK), Position(0, 4))    # attacks down the file
    v = MoveValidator()
    # moving the bishop off the file exposes the king -> illegal
    assert not v.is_legal(b, Move(Position(6, 4), Position(5, 5)), Color.WHITE)

def test_fools_mate_checkmate():
    b = _empty()
    # Minimal mate: black king cornered, white queen+rook deliver mate
    b.place(King(Color.BLACK), Position(0, 0))
    b.place(King(Color.WHITE), Position(7, 7))
    b.place(Queen(Color.WHITE), Position(1, 1))   # adjacent, guarded
    b.place(Rook(Color.WHITE), Position(1, 0))     # guards queen / covers escape
    g = Game(b)
    g.turn = Color.BLACK
    assert g.status() == GameStatus.CHECKMATE

def test_stalemate():
    b = _empty()
    b.place(King(Color.BLACK), Position(0, 0))
    b.place(Queen(Color.WHITE), Position(2, 1))    # covers escapes but not check
    b.place(King(Color.WHITE), Position(2, 2))
    g = Game(b)
    g.turn = Color.BLACK
    assert g.status() == GameStatus.STALEMATE

def test_move_and_undo_restores_capture():
    b = _empty()
    b.place(Rook(Color.WHITE), Position(4, 4))
    b.place(Pawn(Color.BLACK), Position(4, 7))
    g = Game(b)
    assert g.make_move(Position(4, 4), Position(4, 7))  # capture
    assert isinstance(b.piece_at(Position(4, 7)), Rook)
    g.undo()
    assert isinstance(b.piece_at(Position(4, 4)), Rook)
    assert isinstance(b.piece_at(Position(4, 7)), Pawn)  # captured pawn restored


if __name__ == "__main__":
    for fn in [test_rook_blocked_and_captures, test_knight_jumps_over,
               test_self_check_is_illegal, test_fools_mate_checkmate,
               test_stalemate, test_move_and_undo_restores_capture]:
        fn(); print(f"{fn.__name__} ✓")

class MovementStrategy(ABC):
    @abstractmethod
    def moves(self, board, pos, color) -> List[Position]: ...

class Piece:                             # single concrete class
    def __init__(self, color, strategy: MovementStrategy, symbol: str):
        self.color = color
        self._strategy = strategy
        self._symbol = symbol
    def candidate_moves(self, board, pos):
        return self._strategy.moves(board, pos, self.color)
