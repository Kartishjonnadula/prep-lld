# Day 32 — Chess: Design Phase

> Week 5 · Command & Interactions
> Chess is the interview where **inheritance is actually the right call** — and where you must prove you know *why*, not just reach for it. Full design pipeline, class + sequence diagrams, and a careful decision on Strategy vs inheritance for piece movement. No full implementation today (Day 33).

---

## Learning Objective

By the end you can:

- Run the pipeline on chess and defend a `Piece` hierarchy as a case where inheritance *is* justified.
- Separate "how a piece moves" (per type) from "is this move legal *right now*" (board/game state).
- Decide between a `Piece` inheritance tree and a Strategy-per-piece design, with explicit criteria.
- Model check/checkmate detection as a *board-level* concern, not a piece concern.
- Produce class and move-validation sequence diagrams that hold up under pushback.

---

## Mental Model

Chess is **a board of typed pieces, plus a rulebook that layers global constraints on top of each piece's local movement.** A piece knows its *candidate* moves (a bishop moves diagonally); the *board and game* decide whether a candidate is *legal* (path clear, not self-check, right turn, castling rights). Keep "local movement shape" and "global legality" in different places and chess stays clean; conflate them and it becomes spaghetti.

---

## Why This Matters

Every "inheritance vs composition" lecture ends with "prefer composition." Chess is where a senior engineer says "…but here inheritance earns its keep, and here's the test I applied." Being able to articulate *when* the default flips is a stronger signal than reciting the default. Chess also forces the local-movement-vs-global-legality separation — a recurring modeling skill (candidate generation vs constraint checking shows up in schedulers, path planners, and rule engines).

---

## The Pipeline

### 1. Requirements (clarify first)

Prompt: *"Design a chess game."* Ask:

- **Scope:** enforce full rules (legal-move validation, check, checkmate, stalemate)? Or just track a board and let players self-police?
- **Special moves:** castling, en passant, pawn promotion — in scope?
- **Draw conditions:** stalemate, threefold repetition, fifty-move rule, insufficient material?
- **Undo:** can players take back moves? (→ Command / move history)
- **Players:** human vs human? AI? clocks/timers?
- **Persistence:** save/load games (PGN)?

**Assumptions this session:** two human players, full legal-move validation including check/checkmate/stalemate, special moves in scope, undo required, no AI, no clock. State them.

### 2. Use Cases

- Start a new game (standard initial position).
- A player selects a piece and a destination; system validates and applies the move.
- System detects check, checkmate, and stalemate after each move.
- Handle special moves: castling, en passant, promotion.
- Undo the last move (and restore captured pieces / rights).
- Report game status and whose turn it is.

### 3. Entities & Responsibilities

| Entity | Responsibility | Does NOT do |
|---|---|---|
| `Board` | Hold the 8×8 grid of squares/pieces; place/move/remove pieces; query occupancy. | Decide turn order; detect checkmate alone. |
| `Piece` (abstract) | Know its color and generate its *candidate* moves given a board + position. | Know whose turn it is; know about check. |
| `King/Queen/Rook/Bishop/Knight/Pawn` | Encode the specific movement rules for that type. | Enforce turn/check rules. |
| `Move` | Value object: from-square, to-square, piece, captured piece, flags (castle/en-passant/promotion). | Mutate the board. |
| `Player` | Identity + color; owns nothing structurally special. | Validate moves. |
| `MoveValidator` / `Game` | Apply *global* legality: correct turn, path clear (delegated), does the move leave own king in check, castling rights, en passant window. | Encode per-piece geometry. |
| `Game` | Orchestrate turns, history, status (check/checkmate/stalemate), undo. | Encode piece geometry. |
| `MoveCommand` | Encapsulate an applied move for undo (Command). | Validate legality. |

### 4. Relationships

- `Board` **has** 64 squares, each holding an optional `Piece`.
- `Piece` is the base; concrete types **inherit** and override `candidate_moves`.
- `Game` **has-a** `Board`, two `Player`s, a `MoveValidator`, and a history of `MoveCommand`s.
- `MoveCommand` **references** the `Board` and a `Move` (receiver + data).
- Check/checkmate detection is a `Game`/`Board` collaboration over all pieces.

### 5. The central decision — inheritance vs Strategy for pieces

Two candidate designs:

**A) `Piece` inheritance tree.** `King`, `Queen`, … each override `candidate_moves(board, pos)`.

**B) `Piece` (concrete) + `MovementStrategy` composition.** One `Piece` class holds a `MovementStrategy` (Bishop-strategy, Knight-strategy, …).

Apply the criteria:

- **Is the set of types small, stable, and closed?** Chess has exactly six piece types, fixed for centuries. Inheritance's rigidity (adding a type touches a hierarchy) is a *non-issue* — nothing gets added.
- **Do types differ in *behavior* or just *data*?** They differ in behavior (movement geometry). That's what polymorphism is for.
- **Do you need to swap behavior at runtime, or vary it independently of type?** No — a knight is always a knight. Strategy shines when behavior varies *independently* of the object's identity (e.g., a document's sort order). A piece's movement *is* its identity.
- **Would a piece ever need multiple varying behaviors?** No. When an object has *one* axis of behavioral variation that equals its type, inheritance is the honest model.

**Verdict:** inheritance for piece types. Strategy would add an indirection layer that buys nothing here — a textbook case of pattern-for-pattern's-sake. (We'll *contrast* by showing the Strategy version in Day 33 and measuring the difference.) The senior point: **you chose inheritance deliberately, having considered composition and rejected it on stated criteria.**

Note the subtle split we still keep: piece geometry (inheritance) vs global legality (Game/Validator, composition). We use *both* tools, each where it fits.

### 6. Patterns that earn their place

- **Inheritance/Template polymorphism** — piece movement (justified above).
- **Command** — `MoveCommand` for undo (captures captured piece + rights).
- **Value Object** — `Move`, `Position` (immutable, comparable).
- We deliberately **avoid** Strategy for pieces — showing restraint is the lesson.

---

## Guided Reasoning (answer before opening the solution)

1. State the exact criteria under which inheritance beats composition, then apply each to chess pieces. Where would the answer flip to Strategy?
2. A bishop can "move diagonally," but is blocked by pieces and can't leave its king in check. Which of these belongs on `Bishop`, and which on the `Game`/`Validator`? Draw the boundary.
3. Why is check/checkmate detection a board-level responsibility and not something a `King` computes about itself?
4. `MoveCommand.undo` must restore more than the moved piece's position. List everything it must capture for a correct undo (think capture, castling, en passant, promotion).
5. Is `Move` a mutable entity or an immutable value object? What breaks if it's mutable and stored in history?
6. Design the validation sequence: what's the order of checks when a player attempts a move, and which check is the most expensive (so should run last)?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Color {
        <<enum>>
        WHITE
        BLACK
    }
    class Position {
        +row: int
        +col: int
    }
    class Piece {
        <<abstract>>
        +color: Color
        +has_moved: bool
        +candidate_moves(board, pos) list~Position~
        +symbol() str
    }
    class King
    class Queen
    class Rook
    class Bishop
    class Knight
    class Pawn
    class Board {
        -grid: list~list~Optional~Piece~~~
        +piece_at(pos) Optional~Piece~
        +place(piece, pos)
        +move(frm, to) Optional~Piece~
        +find_king(color) Position
        +all_pieces(color) list
    }
    class Move {
        +frm: Position
        +to: Position
        +piece: Piece
        +captured: Optional~Piece~
        +is_castle: bool
        +is_en_passant: bool
        +promotion: Optional~str~
    }
    class MoveValidator {
        +is_legal(game, move) bool
        +leaves_king_in_check(board, move, color) bool
        +is_in_check(board, color) bool
    }
    class MoveCommand {
        -board: Board
        -move: Move
        +execute()
        +undo()
    }
    class Player {
        +name: str
        +color: Color
    }
    class Game {
        -board: Board
        -players: list~Player~
        -turn: Color
        -history: list~MoveCommand~
        -validator: MoveValidator
        +make_move(frm, to) bool
        +undo()
        +status() GameStatus
    }
    Piece <|-- King
    Piece <|-- Queen
    Piece <|-- Rook
    Piece <|-- Bishop
    Piece <|-- Knight
    Piece <|-- Pawn
    Board o-- "0..64" Piece
    Move --> Piece
    MoveCommand --> Board
    MoveCommand --> Move
    Game o-- Board
    Game o-- "2" Player
    Game o-- MoveValidator
    Game o-- "many" MoveCommand
    Game --> Color : turn
```

### Interaction Modeling (Mermaid sequence) — make a move with full validation

```mermaid
sequenceDiagram
    participant P as Player
    participant G as Game
    participant V as MoveValidator
    participant B as Board
    participant Pc as Piece (e.g., Bishop)

    P->>G: make_move(from, to)
    G->>G: is it this player's turn?
    alt wrong turn
        G-->>P: reject
    end
    G->>B: piece_at(from) -> Pc
    G->>Pc: candidate_moves(B, from)
    Pc-->>G: [reachable squares]  %% local geometry + blocking
    G->>V: is 'to' in candidates & path clear?
    G->>V: leaves_king_in_check(B, move, color)?
    V->>B: simulate move
    V->>B: is_in_check(color)?  %% scan opponent attacks on king
    B-->>V: false
    V-->>G: legal
    G->>B: apply move (place/capture)
    G->>G: push MoveCommand to history; flip turn
    G->>V: is opponent in check / checkmate / stalemate?
    G-->>P: move applied + status
```

### Design Decisions

1. **Inheritance for pieces — deliberately.** Six fixed types, each differing in *behavior* (movement geometry), no runtime swapping, behavior == identity. All four criteria point to inheritance; Strategy would be indirection with no payoff. We *considered and rejected* composition on stated grounds — that's the senior move.
2. **Local vs global split.** `Piece.candidate_moves` handles geometry *and* blocking (it needs the board to stop at obstacles). Everything else — turn order, self-check, castling rights, en passant window, checkmate — is `Game`/`MoveValidator`. This keeps each piece ignorant of the rest of the rulebook (SRP + low coupling).
3. **Check/checkmate is board-level.** "Is the king in check" = does any opponent piece attack the king's square — a scan over all opponent pieces' candidate moves. A `King` can't compute that about itself without knowing the whole board, so the responsibility belongs to `Board`/`Validator`. Checkmate = in check AND no legal move removes the check → requires simulating candidate moves and re-checking; a global search.
4. **`Move` and `Position` are immutable value objects.** History stores them; if they were mutable, a later mutation would silently corrupt the record and break undo. Immutability makes them safe to share and compare.
5. **`MoveCommand` for undo** captures the captured piece, the mover's previous `has_moved`, castling rook movement, en passant captured pawn, and promotion original type — everything needed to reverse exactly. (Detailed in Day 33.)
6. **Validation order is cheap-to-expensive.** Turn check (O(1)) → candidate membership + path (O(k)) → self-check simulation (O(pieces), the expensive one) runs last. Don't simulate a self-check for a move that isn't even geometrically legal.

### Senior-Level Discussion

- **The inheritance defense is the whole interview.** Say it explicitly: "I default to composition, but the criteria — closed small type set, behavioral (not data) variation, identity == behavior, no runtime swap — all favor inheritance here, so I'm using it deliberately." An interviewer probing "why not Strategy?" is testing whether you can defend the *exception* to the default. Then note we still *compose* the validator and command — we use both tools where each fits.
- **Local movement vs global legality** is the reusable modeling idea: candidate generation is local and per-type; constraint checking is global and stateful. This exact split appears in path planners (neighbors vs collision-check) and rule engines (rule firing vs conflict resolution).
- **Why not put `is_legal` on `Piece`?** Because legality depends on *other* pieces and game state (self-check, turn, rights). Piece would need a back-reference to the whole game — high coupling, and every piece would re-implement global rules. Centralizing in `Validator` keeps pieces small and rules in one place (DRY).
- **Special moves stress the model.** Castling is a two-piece move with rights and path constraints; en passant depends on the *immediately prior* move; promotion changes a piece's type. These are the details that separate a real design from a toy — mention that `Game` must track "last move" (for en passant) and per-piece `has_moved` (for castling), and that `MoveCommand` must reverse all of it.

### Refactoring Exercise

1. Write the Strategy-based alternative on paper: `Piece` with an injected `MovementStrategy`. Enumerate exactly what you gained and lost vs the inheritance tree. Conclude which you'd ship and defend it in two sentences.
2. Add "threefold repetition" draw detection. Where does the responsibility live, and what state must `Game` retain?
3. Model castling as a `MacroCommand`/compound move (king + rook). What rights must be captured for undo?
4. En passant depends on the previous move. Add the minimal state to `Game` and to `Move` to support it, and describe how `MoveCommand.undo` restores the captured pawn.

### Interview Questions

1. Chess pieces — inheritance or composition? Give the criteria and apply them. When would you flip to Strategy?
2. A bishop moves diagonally but is blocked and can't self-check. Which rule lives where, and why?
3. Why is checkmate detection a board/game responsibility and not the king's?
4. What must `MoveCommand.undo` restore for a capturing move? For castling? For en passant? For promotion?
5. Why are `Move` and `Position` value objects? What bug appears if `Move` is mutable and stored in history?
6. Give the validation order for a move attempt, cheapest to most expensive, and justify it.
7. Where would you put "whose turn is it" — on `Board`, `Piece`, or `Game`? Why?

</details>
