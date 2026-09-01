# Day 14 — Tic-Tac-Toe (Full Pipeline) + Week 2 Review

> Week 2 · Day 14 · Estimated 90–120 min
> Prereq: Days 08–13. Second full LLD pipeline run — smaller domain, so you can hold the *whole* pipeline in your head at once. Then a Week 2 consolidation review.

---

## Learning Objective

By the end of this lesson you will be able to:

- Run the complete LLD pipeline on Tic-Tac-Toe: **Requirements → Use Cases → Entities → Responsibilities → Relationships → Interfaces → Class Diagram → Sequence Diagram → (patterns only if justified) → Python → Tests → Trade-offs**.
- Design a **generalizable board game** (NxN, K-in-a-row) rather than a hardcoded 3x3 toy — the senior move.
- Consolidate Week 2 (LSP, ISP, DIP, coupling/cohesion, UML, the parking-lot pipeline) via quiz, design drill, code review, and pattern recognition.

---

## Mental Model

> **Tic-Tac-Toe looks trivial, so the interviewer is really asking: can you resist hardcoding? A senior designs the 3x3 game as an instance of "N-in-a-row on an NxN board with P players," with win-checking that's O(1) per move, not O(N²) rescans.**

The trap is the naive `if board[0][0]==board[1][1]==board[2][2]` win check. The senior insight: track running counts per row/column/diagonal and decide victory in O(1) on each move. That single design choice separates candidates.

---

## Why This Matters

**In interviews.** Tic-Tac-Toe (and its cousins Connect-4, chess-clock, Battleship) tests whether you generalize and whether you separate concerns (board state vs game rules vs turn management vs I/O). The O(1) win-check is a classic "did you actually think?" probe.

**In real systems.** The pattern — a state machine with move validation, turn management, and win/terminal detection — is the skeleton of any turn-based system: workflow engines, approval flows, game servers. The habit of "generalize the dimensions, isolate the rules" is what you carry forward.

---

## Concept — the pipeline, briskly

### Requirements (clarify the "trivial" prompt)

"Design Tic-Tac-Toe." Ask:
- Fixed 3x3, or general NxN with K-in-a-row? (Design general; default 3/3.)
- 2 players or P players with distinct symbols?
- Human-vs-human only, or pluggable AI player? (→ hints at a `Player` abstraction / Strategy for move selection.)
- Do we detect draws? Undo? Score across games?
- CLI, GUI, or just a library API? (Keep I/O out of the core — DIP.)

**Bounded scope:** NxN board (default 3), K-in-a-row to win (default N), 2+ players each with a `Mark`, human move input via an injected interface (so AI can be dropped in later), detect win + draw, O(1) win detection. I/O separated from game logic.

### Use Cases
1. Start a game with a board size, win-length, and players.
2. A player makes a move at (row, col) → validated, applied, checked for win/draw.
3. Query game status (in-progress / won-by-X / draw).
4. (Edge) Reject illegal moves (occupied cell, out of bounds, out of turn).

### Entities
- `Mark` (enum: X, O, … / or per-player symbol) and `Player` (name, mark; possibly a move-choosing strategy).
- `Cell` / or a plain 2D grid inside `Board`.
- `Board` — holds grid, applies marks, owns O(1) win-detection counters.
- `Game` — orchestrates turns, current player, terminal state.
- `GameStatus` (enum: IN_PROGRESS, WIN, DRAW).

### Responsibilities
| Responsibility | Owner |
|---|---|
| Store grid, place a mark, validate cell | `Board` |
| Decide win in O(1) after a move | `Board` (running counters) |
| Track whose turn / advance turn | `Game` |
| Enforce rules & terminal state | `Game` |
| Choose a move (human/AI) | `Player` / injected `MoveStrategy` |

### Relationships
- `Game` **composition** `Board` (board dies with the game).
- `Game` **aggregation** `Player` (players outlive a single game).
- `Board` uses `Mark`; `Game` uses `GameStatus`.

### Patterns — justified?
- **Only if pluggable AI is required**, a `MoveStrategy` (Strategy) for `HumanMove` vs `AIMove` is justified. If human-only, *don't* introduce it — YAGNI. We'll show it as an optional extension, not the core.
- No other pattern has present pain. State machine is implicit in `GameStatus`; no need to formalize a State pattern for 3 states.

### The O(1) win-check insight
Maintain, per player mark: `row_counts[r]`, `col_counts[c]`, `diag`, `anti_diag`. On placing mark `m` at `(r,c)`, increment that mark's counters; if any reaches `K`, that player wins. No board rescans.

---

## Guided Reasoning — answer before opening the solution

Work in `exercises/day14_tictactoe.md` or in chat.

1. **Generalize.** How do you parameterize for NxN and K-in-a-row? What must change in win-detection vs a hardcoded 3x3?
2. **O(1) win check.** Design the counter scheme. What counters do you keep, when do you update them, and how do you detect the anti-diagonal cell `(r, c)` membership?
3. **Separation of concerns.** Which class owns win-detection — `Board` or `Game`? Why? Where does *input/output* live, and how do you keep it out of the core (DIP)?
4. **Player abstraction.** If AI players may be added later, where does move-selection go? Is Strategy justified *now*? Argue YAGNI vs future-proofing.
5. **Illegal moves.** Enumerate every illegal move and decide: return value vs exception for each.
6. **Draw detection.** How do you detect a draw in O(1) (without scanning for empties each time)?
7. **Class + sequence diagrams.** Sketch both (a full move including win-check).
8. **Tests.** List the tests: row/col/diag/anti-diag win, draw, illegal moves, turn alternation.

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling

```mermaid
classDiagram
    class Mark {
        <<enumeration>>
        X
        O
    }
    class GameStatus {
        <<enumeration>>
        IN_PROGRESS
        WIN
        DRAW
    }
    class Player {
        +name: str
        +mark: Mark
    }
    class Board {
        -size: int
        -win_len: int
        -_grid: list~list~
        -_row: dict
        -_col: dict
        -_diag: dict
        -_anti: dict
        -_moves: int
        +place(mark, r, c) bool  "returns True if this move wins"
        +is_full() bool
        +is_valid(r, c) bool
    }
    class Game {
        -players: list~Player~
        -board: Board
        -_turn: int
        -status: GameStatus
        +move(r, c) GameStatus
        +current_player() Player
    }

    Game "1" *-- "1" Board : composition
    Game "1" o-- "2..*" Player : aggregation
    Board ..> Mark
    Game ..> GameStatus
    Player --> Mark
```

### Interaction Modeling — one move

```mermaid
sequenceDiagram
    actor P as Current Player
    participant G as Game
    participant B as Board

    P->>G: move(r, c)
    activate G
    alt not IN_PROGRESS
        G-->>P: error (game over)
    else in progress
        G->>B: is_valid(r, c)
        alt invalid
            B-->>G: false
            G-->>P: raise IllegalMove
        else valid
            G->>B: place(mark, r, c)
            B->>B: update row/col/diag counters
            B-->>G: won?  (True/False)
            alt won
                G->>G: status = WIN
            else board full
                G->>G: status = DRAW
            else
                G->>G: advance turn
            end
            G-->>P: status
        end
    end
    deactivate G
```

### Design Decisions

- **Q1 — generalize.** Parameterize `Board(size=N, win_len=K)`. Hardcoded 3x3 checks 8 fixed lines; general version can't. So we switch to per-line running counters keyed by player, checking `>= K` after each move.
- **Q2 — O(1) counters.** Per mark, keep `row[r]`, `col[c]`, one `diag` (cells where `r == c`), one `anti` (cells where `r + c == size - 1`). On `place(mark, r, c)`: increment `row[r]`, `col[c]`; if `r==c` increment `diag`; if `r+c==size-1` increment `anti`. If any incremented counter `== win_len` (for `K==N`; for `K<N` you'd need windowed counts along the line — noted as an extension), that mark wins. Anti-diagonal membership test is exactly `r + c == size - 1`.
- **Q3 — separation.** **`Board` owns win-detection** (it owns the grid and counters; `place` returns whether the move won). `Game` owns *turn management and terminal status* — it doesn't rescan the board. **I/O lives outside both**: the core exposes `Game.move(r,c)` returning a status; a separate CLI/driver reads input and calls it. That keeps the core testable with no console (DIP: depend on an input source abstraction if you want AI/human interchangeability).
- **Q4 — Player/Strategy.** If AI is *required*, introduce a `MoveStrategy` interface (`choose_move(board) -> (r,c)`) injected into `Player`; `HumanMoveStrategy` reads input, `AIMoveStrategy` computes. If human-only is the scope, **don't** add it (YAGNI) — but *mention* it as the extension point. Correct senior answer: "core doesn't need it; here's exactly where it plugs in when required."
- **Q5 — illegal moves.** Out-of-bounds, occupied cell, game already over, (optionally) out-of-turn if callers can pass a player. Decision: raise a typed `IllegalMove` exception for programmer/protocol errors (occupied, out of bounds, game over) — these are exceptional and shouldn't be silently swallowed. Return the resulting `GameStatus` on success.
- **Q6 — draw in O(1).** Track a `_moves` counter; the board is full when `_moves == size*size`. If a move doesn't win and the board is now full → DRAW. No scan.
- **Q7 —** diagrams above.
- **Q8 —** tests below.

### Python Implementation

```python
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
```

### Code Walkthrough

- **`Board.place`** is the O(1) heart: increment 2–4 counters, compare to `win_len`, return the win boolean. No rescans.
- **`is_full`** via `_moves` counter → O(1) draw detection.
- **`Game.move`** enforces terminal state and validity (raising `IllegalMove`), delegates win-detection to the board, and only advances the turn when the game continues. Turn rotates with `% len(players)` — already generalized to P players.
- **I/O is absent** from the core — a CLI would just loop reading input and calling `game.move`. That's the DIP boundary.
- **Generalization**: `Board(4, 4)` or 5 players work with zero code changes. The `K < N` windowed case is explicitly noted as the one extension needed.

### Tests

```python
import pytest

def new_game(size=3):
    return Game([Player("A", Mark.X), Player("B", Mark.O)], size=size)

def test_row_win():
    g = new_game()
    g.move(0, 0)  # X
    g.move(1, 0)  # O
    g.move(0, 1)  # X
    g.move(1, 1)  # O
    assert g.move(0, 2) is GameStatus.WIN   # X completes row 0
    assert g.winner.mark is Mark.X

def test_col_win():
    g = new_game()
    for x_col, o_col in [(0, 1), (0, 1)]:
        g.move(0, x_col); g.move(0, o_col)  # placeholder
    # explicit column win:
    g = new_game()
    g.move(0, 0); g.move(0, 1)
    g.move(1, 0); g.move(1, 1)
    assert g.move(2, 0) is GameStatus.WIN   # X column 0

def test_diagonal_win():
    g = new_game()
    g.move(0, 0); g.move(0, 1)
    g.move(1, 1); g.move(0, 2)
    assert g.move(2, 2) is GameStatus.WIN   # X main diagonal

def test_anti_diagonal_win():
    g = new_game()
    g.move(0, 2); g.move(0, 0)
    g.move(1, 1); g.move(1, 0)
    assert g.move(2, 0) is GameStatus.WIN   # X anti-diagonal

def test_draw():
    g = new_game()
    # X O X / X O O / O X X  → full, no winner
    moves = [(0,0),(0,1),(0,2),(1,1),(1,0),(1,2),(2,1),(2,0),(2,2)]
    status = None
    for r, c in moves:
        status = g.move(r, c)
    assert status is GameStatus.DRAW

def test_illegal_occupied():
    g = new_game()
    g.move(1, 1)
    with pytest.raises(IllegalMove):
        g.move(1, 1)

def test_illegal_out_of_bounds():
    g = new_game()
    with pytest.raises(IllegalMove):
        g.move(5, 5)

def test_move_after_game_over_raises():
    g = new_game()
    g.move(0,0); g.move(1,0); g.move(0,1); g.move(1,1); g.move(0,2)  # X wins
    with pytest.raises(IllegalMove):
        g.move(2, 2)

def test_turn_alternates():
    g = new_game()
    assert g.current_player().mark is Mark.X
    g.move(0, 0)
    assert g.current_player().mark is Mark.O
```

Run: `pytest -q`.

### Trade-offs

- **Counters vs rescans:** O(1) per move vs O(N²) rescans. Counters cost O(N) memory per player — a good trade at any real N.
- **`K < N` (Connect-style):** the simple counter equality no longer works; you need windowed run-length tracking per line. Noted as the single extension.
- **Exceptions vs return codes for illegal moves:** exceptions keep the happy-path signature clean (`move -> GameStatus`) and make misuse loud; a `Result` type would suit a networked API where the caller must branch on failure without try/except.

### Optional extension — pluggable players (Strategy, only if required)

```python
from abc import ABC, abstractmethod

class MoveStrategy(ABC):
    @abstractmethod
    def choose_move(self, board: Board) -> tuple[int, int]: ...

# HumanMoveStrategy reads input; AIMoveStrategy computes (e.g., minimax).
# Inject into Player; Game.move stays unchanged. Introduce ONLY when AI is in scope.
```

</details>

---

## Week 2 Review

### A. Concept quiz (answer, then check against Days 08–13)

1. State LSP in terms of pre/postconditions. Which does `Penguin.fly()` (raising) violate?
2. What's the ISP→LSP causal link? How does a fat interface *cause* an LSP violation?
3. What exactly is "inverted" in DIP, and who owns the abstraction?
4. Difference between DIP, DI, and IoC?
5. Composition vs aggregation — the one-sentence deciding test?
6. Association vs dependency in a class diagram — field vs method-local?
7. Name coupling types worst→best; cohesion types worst→best.
8. Why is a `Ticket` that constructs its own `PricingStrategy` wrong on *two* SOLID principles?
9. Where's the check-then-act race in parking allocation, and the minimal fix?
10. Why does the GIL not remove the need for a lock in `park_vehicle`?

### B. Design drill (30 min, timed)

> **Design a coffee-vending machine.** Vague on purpose. Run the pipeline: clarify → use cases → entities → responsibilities → relationships → interfaces → class diagram → one sequence diagram. Identify *at most one* justified pattern and defend it (hint: drink recipes / pricing may justify Strategy; a coin/state flow may tempt State — decide if the pain is real). Do **not** over-pattern.

### C. Code review (find the defects)

```python
class ReportGenerator:
    def __init__(self):
        self.db = PostgresDB("prod")          # ?
    def generate(self, kind):                  # ?
        data = self.db.query("SELECT ...")
        if kind == "pdf":
            return self._pdf(data)
        elif kind == "csv":
            return self._csv(data)
    def email_report(self, report, to):        # ?
        SmtpClient().send(to, report)
```
List every SOLID / coupling / cohesion issue and give the fix. (Expected: DIP violation — hardcoded `PostgresDB` and `SmtpClient`; SRP — generation + emailing in one class; OCP/control-coupling — the `kind` flag ladder should be Strategy or polymorphic formatters; missing return for unknown `kind`.)

### D. Pattern recognition

For each scenario, name the pattern *only if the pain justifies it*, else say "no pattern needed yet":
1. Fees computed by several interchangeable schemes selectable at runtime. → *(Strategy)*
2. A single façade hiding floors/spots from callers. → *(Facade — emergent, don't force)*
3. Three static game states (in-progress/win/draw). → *(No pattern — an enum suffices; State is overkill)*
4. Adding a read-cache in front of a repository without touching callers. → *(Decorator, enabled by DIP)*
5. "We might need a plugin system someday." → *(No pattern — YAGNI until the requirement is real)*

<details>
<summary><strong>SOLUTION — Week 2 review answers</strong></summary>

**A. Quiz.** 1: postcondition (base promises normal return; subtype throws). 2: a fat interface forces implementers to stub methods they can't fulfill → those stubs throw/no-op → LSP violation; ISP prevents it by never handing a class an unfulfillable method. 3: the *direction of source dependency* — the low-level detail now depends on an abstraction *owned by the high-level policy*. 4: DIP = principle (depend on abstractions), DI = technique (supply deps from outside), IoC = framework controls flow/wiring. 5: "If I destroy the whole, must the part die too?" yes→composition, no→aggregation. 6: field/persistent reference→association; method-local/param→dependency. 7: coupling worst→best: content, common, control, stamp, data; cohesion worst→best: coincidental, logical, temporal, procedural, communicational, sequential, functional. 8: DIP (hardcodes a concrete strategy) + SRP (a data record now owns pricing policy). 9: between `find_spot()` and `spot.park()` two gates can grab the same spot; minimal fix = one lock around find+occupy. 10: the GIL protects single bytecodes, not compound check-then-act sequences, so you still need explicit locking.

**B. Design drill.** No single answer; strong solutions: entities `Drink`/`Recipe`, `Inventory`, `PaymentProcessor`, `VendingMachine` (coordinator). Strategy justified if drink pricing/recipes vary. State *may* be justified for the coin→dispense→change flow if it's genuinely complex; if it's 3 linear steps, an enum is enough — say so. Over-patterning is the trap.

**C. Code review.** DIP: `PostgresDB`/`SmtpClient` hardcoded → inject `Repository`/`Mailer` abstractions. SRP: generation *and* emailing in one class → split `ReportGenerator` from `ReportSender`. OCP/control coupling: `kind` if/elif → inject a `ReportFormatter` (Strategy) or a `{kind: formatter}` registry. Bug: unknown `kind` returns `None` silently → raise or use a typed result. Testability: currently needs a real DB/SMTP → after DIP, inject fakes.

**D. Pattern recognition.** 1 Strategy ✅. 2 Facade (emergent, don't force). 3 No pattern — enum. 4 Decorator (DIP-enabled). 5 No pattern — YAGNI.

</details>

---

### Definition of Done (Day 14 + Week 2)

- [ ] Tic-Tac-Toe designed via the full pipeline and implemented generally (NxN, P players) with O(1) win/draw detection.
- [ ] All Tic-Tac-Toe tests pass (row/col/diag/anti-diag/draw/illegal/turn/after-over).
- [ ] Week 2 quiz answered and checked; design drill attempted timed; code review defects found; pattern-recognition justified (including the "no pattern needed" cases).
- [ ] You can articulate the recurring Week 2 theme: **depend on abstractions, keep responsibilities cohesive, and introduce patterns only when present pain demands them.**

**Next:** Week 3 — Design Patterns, introduced through problems that hurt without them (Factory, Builder, Observer, Decorator, State, Command…), never as vocabulary.
