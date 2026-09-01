# Day 34 — Snake & Ladder: Full LLD + Critique of Your Existing Code

> Week 5 · Command & Interactions
> A complete pipeline pass on Snake & Ladder — deceptively simple, which is exactly why interviewers use it to test *modeling discipline*. Then we thoroughly critique your existing code at `snake_and_ladder.py` (and its duplicate `sanke_and_ladder.py`), turning real bugs into design lessons.

---

## Learning Objective

By the end you can:

- Run the full pipeline on a "simple" game and resist the urge to skip modeling.
- Model `Board`, `Snake`, `Ladder`, `Player`, `Dice`, `Game` with honest responsibilities.
- Spot the classic bugs: overshoot handling, exact-landing rule, snake/ladder chaining, win/turn logic, and the `defaultdict` occupancy trap.
- Critique your own code the way a senior reviewer would — bug by bug, with the fix and the underlying principle.

---

## Mental Model

Snake & Ladder is **a turn loop over a board of position-transforms.** A snake and a ladder are the *same abstraction* — "if you land on X, you go to Y" — differing only in direction. Seeing that unifies the model and kills half the special-casing. The board is a map from square → destination; the game is a loop; the dice is a strategy.

---

## Why This Matters

Easy problems expose sloppy habits. Candidates race to code and produce off-by-one overshoot bugs, snakes stored so that "no snake here" is ambiguous, and win conditions that fire on the wrong turn. A senior treats the simple problem with the same discipline as a hard one — and *that discipline is what's being measured*. Reviewing your own working-but-flawed code is also the single highest-leverage way to level up.

---

## The Pipeline

### 1. Requirements (clarify)

- Board size (default 100)? Start at 0 or 1?
- **Exact landing rule:** must you roll the exact number to land on the final square, or does any roll ≥ finish win? (Common variants differ — ask.)
- One die or two? Roll-again on a 6?
- Number of players? Win = first to finish, or play until all but one finish (ranking)?
- Can a snake's tail land on a ladder's bottom (chaining)? Usually **no** by rule — but the board must forbid overlaps.
- Deterministic dice for testing?

**Assumptions:** 100 squares, start at position 0, **exact landing required** (overshoot = stay), single die, first to finish wins (we'll also support ranking), no chaining, injectable dice.

### 2. Use Cases

- Set up a board with validated snakes and ladders (no overlaps, valid directions).
- On a turn: roll, advance, apply overshoot rule, apply snake/ladder transform, check win.
- Rotate turns among players.
- Declare winner(s) / rankings and end the game.

### 3. Entities & Responsibilities

| Entity | Responsibility | Does NOT do |
|---|---|---|
| `Board` | Own size + a map of square→destination (snakes and ladders unified); resolve a landing square to a final square. | Roll dice; manage turns. |
| `Jump` (or `Snake`/`Ladder`) | Value object: `start`, `end`; a ladder has end>start, a snake end<start. | Know about players. |
| `Player` | Identity + current position. | Move itself by game rules. |
| `Dice` | Produce a roll (Strategy — injectable for testing/variants). | Know the board. |
| `Game` | Orchestrate the turn loop, apply rules via the board, detect wins, track order. | Encode square→destination map. |

### 4. Relationships

- `Board` **has** a collection of `Jump`s, indexed by start square.
- `Game` **has-a** `Board`, a `Dice`, and an ordered collection of `Player`s.
- `Player` holds only its position; the `Game` mutates it through defined steps.

### 5. Interfaces

- `Dice.roll() -> int` (abstract; `StandardDice`, `FixedDice` for tests).
- `Board.resolve(square) -> int` (apply any jump at that square; return final square).
- `Board.next_position(current, roll) -> int` (apply overshoot rule, then resolve jump).
- `Game.play_turn(player) -> TurnResult`.

### 6. Patterns (only what's justified)

- **Strategy for `Dice`** — enables deterministic tests and rule variants (two dice, loaded die) without touching `Game`. This is the one genuinely useful pattern here.
- **Value Object** for `Jump`/position — immutable, validated at construction.
- We deliberately **don't** add State/Observer/Command — the problem doesn't demand them. (An "undo last turn" requirement *would* justify Command; note that as an extension.)

---

## Guided Reasoning (answer before opening the solution)

1. Why unify `Snake` and `Ladder` into one `Jump` abstraction? What special-casing disappears?
2. State the exact-landing rule as an equation on `current + roll` vs `board_size`. What are the three cases (win / overshoot / normal)?
3. Should "no snake/ladder at square X" be represented by `None`, a missing key, or a sentinel? Why does the choice matter for correctness?
4. Where does the win check belong, and *when* in the turn must it run relative to applying a jump? Can you win by landing on a ladder bottom that lifts you to 100?
5. Why inject `Dice` rather than call `random` inside `Game`? Write the two test scenarios this unlocks.
6. The turn loop rotates players. If the win condition is "first to finish," what's the exact loop-exit condition, and how does it differ for "rank all players"?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Dice {
        <<interface>>
        +roll() int
    }
    class StandardDice {
        -count: int
        +roll() int
    }
    class FixedDice {
        -rolls: list~int~
        +roll() int
    }
    class Jump {
        +start: int
        +end: int
        +is_snake() bool
        +is_ladder() bool
    }
    class Board {
        -size: int
        -jumps: dict~int, int~
        +resolve(square) int
        +next_position(current, roll) int
    }
    class Player {
        +name: str
        +position: int
    }
    class Game {
        -board: Board
        -dice: Dice
        -players: list~Player~
        -finished: list~Player~
        +play_turn(player) TurnResult
        +play() list~Player~
    }
    Dice <|.. StandardDice
    Dice <|.. FixedDice
    Board o-- "many" Jump
    Game o-- Board
    Game o-- Dice
    Game o-- "many" Player
```

### Interaction Modeling (Mermaid sequence) — one turn

```mermaid
sequenceDiagram
    participant G as Game
    participant D as Dice
    participant B as Board
    participant P as Player

    G->>D: roll()
    D-->>G: r
    G->>B: next_position(P.position, r)
    Note over B: if current+r > size: return current (overshoot, exact-landing)
    Note over B: elif current+r == size: return size (win)
    Note over B: else resolve(current+r) -> apply jump
    B-->>G: new_position
    G->>P: position = new_position
    alt new_position == size
        G->>G: mark player finished
    end
```

### Design Decisions

1. **Unify snakes and ladders as `Jump`.** Both are "square X sends you to square Y." One `dict[int,int]` (`jumps`) holds all of them; a ladder has `end>start`, a snake `end<start`. This deletes every "if snake … elif ladder …" branch and the possibility of a square being *both*.
2. **`jumps` is a plain dict; absence means "no jump."** Not a `defaultdict(lambda: None)`. A `defaultdict` *silently creates keys on read* — checking `jumps[square]` inserts `square` with `None`, mutating the board during a read and corrupting overlap checks. Plain-dict `jumps.get(square)` is read-only and unambiguous.
3. **Exact-landing rule lives in `Board.next_position`.** Three cases: `current+roll > size` → stay (overshoot); `== size` → win; `< size` → resolve any jump. Centralizing it means the game loop never re-derives the rule.
4. **`Dice` is a Strategy, injected.** `StandardDice` for play, `FixedDice` for deterministic tests and for variant rules — `Game` is untouched by dice policy.
5. **Board validates at construction:** jump starts/ends in range, no square is both a start twice, no overlaps between snake tails and ladder bottoms (per our "no chaining" rule). Fail fast on an illegal board.
6. **Win detection in `Game`, after the jump resolves.** You *can* win by landing on a ladder that ends on `size` — because `resolve` runs before the win check. Order matters.

### Python Implementation

```python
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
```

### Tests

```python
def test_ladder_lifts_player():
    board = Board(100, [Jump(3, 22)])
    game = Game(board, FixedDice([3]), [Player("A"), Player("B")])
    p = game._players[0]
    res = game.play_turn(p)
    assert res.new_position == 22 and p.position == 22

def test_snake_drops_player():
    board = Board(100, [Jump(17, 4)])
    game = Game(board, FixedDice([17]), [Player("A"), Player("B")])
    p = Player("X", position=0)
    # roll 17 not possible with a real die, but FixedDice lets us test the transform
    assert board.next_position(0, 17) == 4

def test_overshoot_exact_landing():
    board = Board(100, [])
    assert board.next_position(98, 5) == 98     # 103 > 100 -> stay
    assert board.next_position(98, 2) == 100    # exact win
    assert board.next_position(50, 3) == 53     # normal

def test_win_via_ladder_to_100():
    board = Board(100, [Jump(97, 100)])
    assert board.next_position(94, 3) == 100     # land 97 -> ladder -> 100 -> win

def test_board_rejects_chaining():
    try:
        Board(100, [Jump(3, 22), Jump(22, 40)])   # ladder ends where another starts
        assert False, "should reject chaining"
    except ValueError:
        pass

def test_full_game_terminates_with_ranking():
    board = Board(20, [Jump(2, 18)])              # small board for speed
    game = Game(board, StandardDice(1),
                [Player("A"), Player("B"), Player("C")])
    ranking = game.play()
    assert len(ranking) == 3                       # everyone ranked


if __name__ == "__main__":
    for fn in [test_ladder_lifts_player, test_snake_drops_player,
               test_overshoot_exact_landing, test_win_via_ladder_to_100,
               test_board_rejects_chaining, test_full_game_terminates_with_ranking]:
        fn(); print(f"{fn.__name__} ✓")
```

### Code Walkthrough

- `Board.next_position` is the rules engine: overshoot → stay, exact → win, else resolve a jump. `test_overshoot_exact_landing` pins all three branches.
- `resolve` uses `self._jumps.get(square, square)` — a *read-only* lookup returning the square unchanged if no jump. Contrast the `defaultdict` trap below.
- `Jump` validation in `Board._add` fails fast on out-of-range, self-jumps, duplicate starts, and chaining. `test_board_rejects_chaining` proves it.
- `Game.play` returns a *ranking* (finish order), a strict superset of "who won first" — `test_full_game_terminates_with_ranking` asserts termination and complete ranking.
- `FixedDice` makes every rule testable deterministically — the payoff of injecting the dice Strategy.

### Senior-Level Discussion — critique of your existing code

Your `snake_and_ladder.py` (and the byte-identical `sanke_and_ladder.py`) *runs*, which is a fine start. But a senior review finds these issues, each tied to a principle:

**1. `defaultdict(lambda: None)` for snakes/ladders — the core bug.**
```python
snakes = defaultdict(lambda: None)
...
if self.board.snakes[new_position]:   # <-- READ that MUTATES the dict
```
Reading `snakes[new_position]` on a `defaultdict` *inserts* `new_position: None` into the dict. So during play the snakes/ladders maps silently grow, and your generation-time check `if random_start not in snakes.keys()` becomes unreliable if any read happened first. **Fix:** plain `dict` + `.get(pos)`. *Principle: reads must not mutate; make "absence" explicit and side-effect-free.*

**2. Snakes and ladders are duplicated abstractions.**
You maintain two dicts and two branches (`if snakes… elif ladders…`). They're the same concept. **Fix:** unify into one `jumps` map / `Jump` value object. *Principle: DRY — one abstraction for one idea removes whole branches.*

**3. No overshoot / exact-landing rule.**
```python
if new_position == self.board.size:  win
if new_position < self.board.size:   move
# new_position > size: falls through, player silently NOT moved, but also no rule stated
```
The overshoot case isn't handled deliberately — it happens to "work" because you only assign position when `< size`, but the intent is invisible and a future edit will break it. **Fix:** an explicit three-case `next_position`. *Principle: encode rules explicitly; don't rely on fall-through.*

**4. Snake/ladder applied even on the winning square, and after a partial guard.**
After the `new_position < size` block you check snakes/ladders using `new_position` regardless of whether the player actually moved there — so on overshoot you still index the maps with a square the player never reached, and (bug #1) mutate the dict. **Fix:** resolve the jump inside `next_position`, only for the square actually landed on.

**5. Win/turn logic is tangled and off-by-one on ranking.**
```python
if len(self.winner) == (self.total_players - 1):
    self.game_end = True
```
Mixing "append to winner" with position mutation in the same branch, plus `continue` skipping the re-enqueue, makes the loop hard to reason about. The last player is never ranked. **Fix:** separate `play_turn` (pure move + result) from `play` (loop + ranking), and rank the final player. *Principle: SRP — one method, one job.*

**6. `Dice` isn't injectable as an abstraction; randomness is untestable.**
`Dice` is concrete and `Game` can't be tested deterministically. **Fix:** `Dice` interface + `FixedDice`. *Principle: depend on abstractions (DIP); make effects injectable for tests.*

**7. Minor: naming/typos and encapsulation.**
`claimber`, `Name` param, public mutable attributes, `pos` unused. `Player.get_position/set_position` exist but the game bypasses them and mutates `position` directly — pick one and be consistent. *Principle: consistency and clarity are correctness, at scale.*

**8. Duplicate file `sanke_and_ladder.py` is byte-identical to `snake_and_ladder.py`.** Dead duplicate → delete one. *Principle: a single source of truth; duplicated files drift.*

The redesign above fixes all eight. Note none of this needed new patterns — just honest modeling. That restraint *is* the senior answer.

### Refactoring Exercise

1. Delete the duplicate `sanke_and_ladder.py` after confirming it's identical (it is). Keep one source of truth.
2. Add **roll-again-on-6** as a variant: where does it go — `Game.play_turn` or a `TurnPolicy` Strategy? Justify.
3. Add **undo last turn**. Now Command *is* justified — model `MoveTurnCommand` capturing the pre-turn position, and add an undo. Note how the earlier "no Command needed" decision flips *only when the requirement appears*.
4. Make the board **immutable and shareable** across games; add a `BoardBuilder` that random-generates a valid, chain-free board (fixing the generation bugs in your original).
5. Add a `GameObserver` (e.g., a scoreboard/logger) — but first argue whether Observer is *justified* here or premature.

### Interview Questions

1. Why unify snakes and ladders into one abstraction? What branches disappear?
2. Explain the `defaultdict(lambda: None)` bug precisely — what does reading a missing key do?
3. State the exact-landing rule as three cases. Where does it live and why?
4. Can you win by landing on a ladder? What ordering guarantees it?
5. Why inject `Dice`? Give two tests it makes possible.
6. When would Command become justified for this game? What triggers the change?
7. Your original mixes move + win + ranking in one loop body. How would you separate concerns, and what bug does that fix?

</details>
