# Day 33 — Chess: Implementation

> Week 5 · Command & Interactions
> We implement Day 32's design: a `Piece` inheritance tree with `candidate_moves`, a `Board`, a `MoveValidator` for check/self-check/checkmate, `MoveCommand` for undo, and a `Game` orchestrator. Tests, trade-offs, and a deep treatment of the inheritance-vs-composition decision — with the composition alternative shown so you can *measure* the difference.

---

## Learning Objective

By the end you can:

- Implement per-piece movement via inheritance and a global validator via composition — using each tool where it fits.
- Detect check, self-check (illegal move), checkmate, and stalemate correctly.
- Encapsulate a move as a `MoveCommand` that undoes captures and `has_moved` state.
- Write tests that pin movement, blocking, self-check rejection, and checkmate.
- Articulate the inheritance-vs-composition trade-off with a concrete side-by-side.

---

## Mental Model

Pieces answer "where could I go on this board?" (local, per-type, inheritance). The validator answers "is this specific move legal right now?" (global, stateful, composition). The game orchestrates turns, history, and status. Three layers, three responsibilities — don't let them bleed.

---

## Why This Matters

Chess is a large enough problem that sloppy layering shows immediately: if pieces know about turns or check, the code balloons. A clean three-layer implementation with working checkmate detection under time pressure is a top-tier senior signal, and the inheritance defense is the discussion an interviewer will push hardest on.

---

## Concept

We scope to a *correct core*: all six piece movements with blocking, self-check rejection, check/checkmate/stalemate detection, and undo. We omit castling/en passant/promotion from the shipped code (they're in the refactoring exercise) to keep the file focused — but the design accommodates them.

Key implementation facts:
- `candidate_moves` returns *pseudo-legal* moves (geometry + blocking + captures), **not** filtered for self-check. The validator does the self-check filter. This separation is what keeps each layer simple.
- "In check" = the king's square is attacked by any enemy piece = the king's square appears in some enemy piece's `candidate_moves`.
- A move is legal iff it's pseudo-legal AND, after simulating it, the mover is not in check.
- Checkmate = in check AND *no* legal move exists. Stalemate = *not* in check AND no legal move exists.

---

## Guided Reasoning (answer before opening the solution)

1. Why do `candidate_moves` return pseudo-legal moves rather than fully-legal ones? What would you have to inject into every piece to make them fully legal, and why is that bad?
2. To test "does this move leave my king in check," you simulate the move. How do you simulate-and-rollback cleanly? Two approaches — copy the board, or apply+undo — which and why?
3. Checkmate and stalemate share most of their computation. Write the shared helper's signature and describe how each is derived from it.
4. `MoveCommand.undo` for a capture must restore the captured piece *to its square*. Where does it store that piece, and when is it captured?
5. Sliding pieces (rook/bishop/queen) share "walk in a direction until blocked." How do you avoid duplicating that logic across three classes?
6. Show, in two sentences each, what the composition (Strategy) version buys and costs versus the inheritance version.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Piece {
        <<abstract>>
        +color: Color
        +has_moved: bool
        +candidate_moves(board, pos)*
        +symbol()*
    }
    class SlidingPiece {
        <<abstract>>
        +directions()*
        +candidate_moves(board, pos)
    }
    class King
    class Knight
    class Pawn
    class Queen
    class Rook
    class Bishop
    class Board
    class MoveValidator
    class MoveCommand
    class Game
    Piece <|-- King
    Piece <|-- Knight
    Piece <|-- Pawn
    Piece <|-- SlidingPiece
    SlidingPiece <|-- Queen
    SlidingPiece <|-- Rook
    SlidingPiece <|-- Bishop
    Game o-- Board
    Game o-- MoveValidator
    Game o-- "many" MoveCommand
```

Note the intermediate `SlidingPiece` — a second layer of the hierarchy that removes duplication among queen/rook/bishop (they differ only in *directions*). This is a Template Method: `candidate_moves` is shared; `directions()` is the hook.

### Interaction Modeling (Mermaid sequence) — self-check rejection

```mermaid
sequenceDiagram
    participant G as Game
    participant V as MoveValidator
    participant B as Board
    G->>V: is_legal(move)
    V->>B: pseudo-legal? (piece.candidate_moves contains 'to')
    V->>B: apply(move) [temporary]
    V->>V: is_in_check(mover_color)?
    V->>B: undo(move)
    alt king in check after move
        V-->>G: illegal (self-check)
    else safe
        V-->>G: legal
    end
```

### Design Decisions

1. **Pseudo-legal in pieces, self-check in validator.** Pieces stay pure geometry+blocking. Injecting whole-game state into pieces to make them fully legal would couple every piece to the game and duplicate the self-check rule six times.
2. **`SlidingPiece` template.** Queen/Rook/Bishop differ only by direction vectors → one `candidate_moves` in the base, a `directions()` hook per subclass. DRY without over-abstracting.
3. **Simulate via apply+undo using `MoveCommand`.** We reuse the *same* command machinery for simulation and for real moves — one code path, less to get wrong, and it naturally restores captured pieces.
4. **`Board.move` returns the captured piece**, which `MoveCommand` stores for undo (mirrors the editor's `delete` returning removed text — same reversibility principle).
5. **Validator is injected into `Game` (DI)** so you can unit-test it in isolation and swap rule variants.

### Python Implementation

```python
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
```

### Tests

```python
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
```

### Code Walkthrough

- **`SlidingPiece`** implements the shared "walk until blocked" loop once; `Rook/Bishop/Queen` supply only `directions()`. Adding no new duplication is the payoff of the two-level hierarchy.
- **`MoveValidator.is_legal`** does the three-step check: pseudo-legal → simulate with `MoveCommand.execute` → `is_in_check` → `undo`. Reusing the command for simulation means captures are restored automatically by `undo`.
- **`is_in_check`** scans every enemy piece's `candidate_moves` for the king's square — a direct encoding of "the king is attacked." This is why check is board-level: it needs *all* pieces.
- **`status`** derives checkmate/stalemate from one predicate pair: `in_check` and `has_legal_moves`. Checkmate = check ∧ no moves; stalemate = ¬check ∧ no moves.
- **`test_self_check_is_illegal`** encodes a pin: the bishop shields the king from a rook; moving it is rejected because the simulated position leaves the king in check. **`test_move_and_undo_restores_capture`** proves the command restores the captured pawn.

### Senior-Level Discussion — inheritance vs composition, in depth

Here's the **composition alternative** so we can measure it:

```python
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
```

**What composition buys:** you *could* recombine movement behaviors at runtime (a "fairy chess" piece that moves like a rook+knight = compose two strategies), and `isinstance` checks disappear in favor of injected behavior. If the requirement were "support user-defined custom pieces with arbitrary movement combos," composition wins decisively.

**What it costs here:** for *standard* chess, it adds an indirection and a parallel class-explosion (six strategy classes instead of six piece classes) with *no* recombination ever happening — a knight is always a knight. You also lose the natural `isinstance(p, King)` used by `find_king`, forcing a role tag anyway. It's pattern-for-pattern's-sake.

**The decision, stated the way a senior would in the room:** "Default is composition. I apply four tests — closed/small type set (yes, six, fixed), behavioral vs data variation (behavioral), identity == behavior (a piece's type *is* its movement), runtime swapping needed (no). All four favor inheritance, so I use it. If the spec added custom/fairy pieces with recombinable movement, I'd flip to the Strategy version — and I'd point to that exact requirement as the trigger." That — considering both, choosing on criteria, and naming the requirement that would flip the choice — is the senior signal, not the choice itself.

### Trade-offs

- **Board representation:** 2D list is clear and O(1) access; a 1D array of 64 or bitboards are faster and enable engine-grade move generation, at readability cost. For LLD, 2D list is right.
- **Pseudo-legal + simulate** is O(pieces) per legality check and O(pieces²)-ish for `legal_moves`/checkmate. Fine for correctness and interviews; an engine would use attack maps and incremental updates.
- **Undo via Command** cleanly handles capture and `has_moved`; extending to castling/en passant/promotion means capturing more state (rook move, en-passant pawn square, promoted-from type) — the design already localizes that in `MoveCommand`.

### Refactoring Exercise

1. Add **castling** as a compound move: validate rights (`has_moved` on king+rook, path clear, king not moving through check) and make `MoveCommand.undo` reverse both pieces.
2. Add **pawn promotion**: on reaching the last rank, replace the pawn; ensure `undo` restores a pawn.
3. Add **en passant**: track the last move on `Game`; capture the passed pawn; undo restores it to its square.
4. Implement the **composition/Strategy** version end-to-end and run the same test suite. Report LOC and any place you had to re-introduce a type tag — then write two sentences defending which you'd ship.
5. Add **threefold-repetition** draw detection (needs a position-hash history on `Game`).

### Interview Questions

1. Why pseudo-legal moves in pieces, with self-check filtering in the validator? What couples if you don't split them?
2. How do you simulate a move to test for self-check, and why reuse `MoveCommand` for it?
3. Derive checkmate and stalemate from a shared predicate. What's the shared computation?
4. What state must `MoveCommand` capture to undo a capture? A castling? A promotion?
5. Defend inheritance for pieces against an interviewer pushing Strategy. What requirement would make you switch?
6. What's the complexity of your checkmate check, and how would an engine make it faster?
7. Why is `is_in_check` on the board/validator and not on `King`?

</details>
