# DAY 17 — Deck of Cards (Full LLD Problem)

> Week 3 · Phase 3 (Patterns) · Prereq: Days 15–16 (Strategy, Factory) · Est. 75–90 min

---

## 1. Learning Objective

Design a **flexible card game framework** that supports multiple games (Blackjack, Poker,
etc.) from scratch. You'll practice the full LLD pipeline — requirements clarification,
entities, responsibilities, relationships, patterns **only when justified** — and produce
a working Python system with Mermaid diagrams.

This is your first full LLD problem in Pattern Week. Apply Strategy and Factory where they
earn their keep; leave them out where they don't.

---

## 2. Mental Model

A deck of cards is deceptively simple. Most candidates rush to `Card` and `Deck` and
stop. The senior skill is asking: **"What varies across games?"** That question drives
every design choice.

**Analogy — a chess set.** The pieces (cards) are the same across variants, but the *rules
for legal moves* (game rules) differ. The board (deck/table) is infrastructure; the game
logic is the interchangeable brain.

> Core design tension: **shared infrastructure (cards, decks, hands, dealing) vs.
> game-specific behavior (scoring, turn order, winning conditions).**

---

## 3. Why This Matters in Senior Interviews

Deck-of-cards is a *classic* LLD question at FAANG. It tests:

- **Entity identification** under ambiguity (do you model `Shoe`, `Hand`, `Dealer`?).
- **Extension axis recognition** — the interviewer usually asks "make it support Poker
  *and* Blackjack." If your design hard-codes Blackjack rules into `Deck`, you fail.
- **Pattern restraint** — you need Strategy for rules and Factory for decks, but you do
  *not* need Observer, Singleton, or an abstract factory just because you know them.

---

## 4. The Problem (Intentionally Vague)

> "Design an object-oriented system to model a deck of cards that can support various
> card games."

That's it. Start by asking questions to narrow scope.

---

## 5. Guided Reasoning — YOUR TURN

### 5a. Requirements Clarification

Write down answers to these (before reading the solution):

1. What kinds of cards? Standard 52-card deck only, or also Uno/Tarot/custom decks?
2. Which games must be supported at launch? At least two different ones?
3. Does the system run a full game loop (turns, win detection) or just model the deck?
4. Is there multiplayer? How many players?
5. Do we model betting/wagering?
6. Are jokers included? Configurable?
7. Is shuffling required? What algorithm?

### 5b. Entities & Responsibilities

After your requirements are clear, list:

1. **Every candidate entity** (noun extraction). For each one, one sentence of
   responsibility.
2. **Which entity owns the deck state** (card order, remaining cards)?
3. **Who knows the scoring rules?** Is it the `Card`, the `Hand`, or a separate `GameRule`
   object? What changes across games?
4. **Is `Dealer` a `Player`?** Does it need to be a separate class? Why or why not?

### 5c. Pattern Decisions

1. Rules vary by game and can be swapped → does this sound like Strategy?
2. Building a standard 52-card deck, a Pinochle 48-card deck, or a custom deck → is this
   a factory problem?
3. Dealing cards one-at-a-time from the top → is there a standard interface for this?
   (Hint: `__iter__`.)

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Requirements (Clarified)

| # | Question | Decision |
|---|---|---|
| R1 | Card types | Standard 52-card (French) deck. Support extension to custom decks. |
| R2 | Games | Blackjack and Poker at launch; framework supports adding games. |
| R3 | Game loop | Full: deal, play turns, evaluate winner. |
| R4 | Players | 2–8 players; one may be a dealer (Blackjack). |
| R5 | Betting | Out of scope — focus on cards and rules. |
| R6 | Jokers | Configurable per deck factory. |
| R7 | Shuffle | Fisher-Yates (Python `random.shuffle`). |

### Use Cases

1. **Create game** — select game type, number of players.
2. **Shuffle & deal** — deck shuffled, initial hands dealt per game rules.
3. **Play turn** — player takes action (hit/stand for BJ; bet/fold for Poker).
4. **Evaluate hand** — score a hand per game-specific rules.
5. **Determine winner** — compare hands, declare result.

### Entities and Responsibilities

| Entity | Responsibility |
|---|---|
| `Suit` (Enum) | Hearts, Diamonds, Clubs, Spades |
| `Rank` (Enum) | Ace–King, with configurable value ranges |
| `Card` | Immutable value: suit + rank |
| `Deck` | Ordered collection of cards; shuffle, deal, reset |
| `Hand` | Cards held by one player; add/remove/show |
| `Player` | Identity, hand, game actions (hit, stand, fold…) |
| `GameRule` | Scoring, valid actions per state, winner evaluation (Strategy) |
| `DeckFactory` | Creates different deck configurations (Factory) |
| `Game` | Orchestrates loop: deal → turns → evaluation |

### Class Modeling

```mermaid
classDiagram
    class Suit {
        <<enum>>
        HEARTS
        DIAMONDS
        CLUBS
        SPADES
    }
    class Rank {
        <<enum>>
        ACE
        TWO ... KING
    }
    class Card {
        +suit Suit
        +rank Rank
    }
    class Deck {
        -cards list~Card~
        +shuffle()
        +deal() Card
        +remaining() int
        +reset(cards)
        +__iter__()
    }
    class Hand {
        -cards list~Card~
        +add(card)
        +clear()
        +cards() list~Card~
    }
    class Player {
        +name str
        +hand Hand
    }
    class GameRule {
        <<interface>>
        +hand_score(hand) int
        +is_bust(hand) bool
        +initial_deal_count() int
        +valid_actions(hand, context) list
        +determine_winner(players) Player
    }
    class BlackjackRule
    class PokerRule
    class DeckFactory {
        <<interface>>
        +create() Deck
    }
    class StandardDeckFactory
    class Game {
        -players list~Player~
        -deck Deck
        -rule GameRule
        +play()
    }

    Card --> Suit
    Card --> Rank
    Deck o-- Card
    Hand o-- Card
    Player *-- Hand
    GameRule <|.. BlackjackRule
    GameRule <|.. PokerRule
    DeckFactory <|.. StandardDeckFactory
    Game --> Deck
    Game --> GameRule
    Game o-- Player
```

### Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Factory as StandardDeckFactory
    participant Game
    participant Deck
    participant Rule as BlackjackRule
    participant P1 as Player1
    participant P2 as Player2

    Client->>Factory: create()
    Factory-->>Client: Deck(52 cards)
    Client->>Game: Game(deck, rule, [p1,p2])
    Client->>Game: play()
    Game->>Deck: shuffle()
    loop initial deal (2 cards each)
        Game->>Deck: deal()
        Deck-->>Game: Card
        Game->>P1: hand.add(card)
    end
    Game->>Rule: hand_score(p1.hand)
    Rule-->>Game: 18
    Game->>Rule: valid_actions(p1.hand, ctx)
    Rule-->>Game: [HIT, STAND]
    Note over Game: player turn loop
    Game->>Rule: determine_winner([p1, p2])
    Rule-->>Game: p1
```

### Design Decisions

- **`Card` is a frozen dataclass.** Cards are immutable value objects — two aces of spades
  are equal. No behavior beyond identity.
- **`GameRule` is Strategy.** The game loop is constant (deal → turns → evaluate); only
  scoring, bust logic, and winner evaluation change per game. Strategy lets us add a new
  game by writing one new class.
- **`DeckFactory` is Factory.** A Blackjack shoe (6×52) vs a Poker deck (52) vs Pinochle
  (48) differ in composition. Factory encapsulates which cards go in.
- **`Deck.__iter__` for dealing.** The iterator protocol gives a natural one-card-at-a-time
  interface and integrates with Python idioms like `next(deck)`.
- **No `Dealer` class.** The dealer in Blackjack is a `Player` with a specific strategy
  (`dealer_action` in `BlackjackRule`). Over-modeling a separate `Dealer` class adds
  coupling with no benefit.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Protocol, Iterator
import random


# ---- Value Objects ----

class Suit(Enum):
    HEARTS = auto()
    DIAMONDS = auto()
    CLUBS = auto()
    SPADES = auto()


class Rank(Enum):
    ACE = 1
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13


@dataclass(frozen=True)
class Card:
    suit: Suit
    rank: Rank

    def __str__(self) -> str:
        return f"{self.rank.name.title()} of {self.suit.name.title()}"


# ---- Collections ----

class Deck:
    def __init__(self, cards: list[Card]) -> None:
        self._cards = list(cards)
        self._original = list(cards)

    def shuffle(self) -> None:
        random.shuffle(self._cards)

    def deal(self) -> Card:
        if not self._cards:
            raise RuntimeError("Deck is empty")
        return self._cards.pop()

    def remaining(self) -> int:
        return len(self._cards)

    def reset(self) -> None:
        self._cards = list(self._original)

    def __iter__(self) -> Iterator[Card]:
        return self

    def __next__(self) -> Card:
        if not self._cards:
            raise StopIteration
        return self._cards.pop()


@dataclass
class Hand:
    _cards: list[Card] = field(default_factory=list)

    def add(self, card: Card) -> None:
        self._cards.append(card)

    def clear(self) -> None:
        self._cards.clear()

    @property
    def cards(self) -> list[Card]:
        return list(self._cards)

    def __len__(self) -> int:
        return len(self._cards)

    def __str__(self) -> str:
        return ", ".join(str(c) for c in self._cards)


# ---- Player ----

@dataclass
class Player:
    name: str
    hand: Hand = field(default_factory=Hand)


# ---- Strategy: GameRule ----

class GameRule(Protocol):
    def hand_score(self, hand: Hand) -> int: ...
    def is_bust(self, hand: Hand) -> bool: ...
    def initial_deal_count(self) -> int: ...
    def determine_winner(self, players: list[Player]) -> Player | None: ...


class BlackjackRule:
    """Blackjack: closest to 21 without going over. Ace = 1 or 11."""

    def hand_score(self, hand: Hand) -> int:
        total = 0
        aces = 0
        for card in hand.cards:
            if card.rank == Rank.ACE:
                aces += 1
                total += 11
            elif card.rank.value >= 10:
                total += 10
            else:
                total += card.rank.value
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    def is_bust(self, hand: Hand) -> bool:
        return self.hand_score(hand) > 21

    def initial_deal_count(self) -> int:
        return 2

    def determine_winner(self, players: list[Player]) -> Player | None:
        eligible = [
            (p, self.hand_score(p.hand))
            for p in players
            if not self.is_bust(p.hand)
        ]
        if not eligible:
            return None
        return max(eligible, key=lambda t: t[1])[0]


# ---- Factory: DeckFactory ----

class DeckFactory(Protocol):
    def create(self) -> Deck: ...


class StandardDeckFactory:
    """Creates a standard 52-card deck."""
    def create(self) -> Deck:
        cards = [Card(suit, rank) for suit in Suit for rank in Rank]
        return Deck(cards)


class BlackjackShoeFactory:
    """Creates a 6-deck shoe for casino Blackjack."""
    def __init__(self, num_decks: int = 6) -> None:
        self._num_decks = num_decks

    def create(self) -> Deck:
        single = [Card(suit, rank) for suit in Suit for rank in Rank]
        cards = single * self._num_decks
        return Deck(cards)


# ---- Game Orchestrator ----

class Game:
    def __init__(
        self,
        players: list[Player],
        deck: Deck,
        rule: GameRule,
    ) -> None:
        self._players = players
        self._deck = deck
        self._rule = rule

    def deal_initial(self) -> None:
        count = self._rule.initial_deal_count()
        for _ in range(count):
            for player in self._players:
                card = self._deck.deal()
                player.hand.add(card)

    def show_hands(self) -> None:
        for p in self._players:
            score = self._rule.hand_score(p.hand)
            bust = " (BUST)" if self._rule.is_bust(p.hand) else ""
            print(f"  {p.name}: [{p.hand}] = {score}{bust}")

    def play(self) -> Player | None:
        self._deck.shuffle()
        self.deal_initial()
        print("=== Hands dealt ===")
        self.show_hands()
        winner = self._rule.determine_winner(self._players)
        print(f"\nWinner: {winner.name if winner else 'No one (all bust)'}")
        return winner


# ---- Demo ----

if __name__ == "__main__":
    factory = StandardDeckFactory()
    deck = factory.create()
    players = [Player("Alice"), Player("Bob")]
    rule = BlackjackRule()
    game = Game(players, deck, rule)
    game.play()
```

### Code Walkthrough

- **`Card` is frozen.** Two `Card(Suit.HEARTS, Rank.ACE)` instances are equal (`==`) and
  hashable. This is a pure value object — no behavior, no mutation.
- **`Deck` is an iterator.** You can `for card in deck:` or `next(deck)`. Dealing is just
  popping from the list. `reset()` restores the original order for replaying.
- **`Hand` exposes a copy** via `@property cards`. The caller can read but not mutate the
  internal list — the `Hand` guards its invariant.
- **`BlackjackRule`** encodes all Blackjack-specific logic: ace-as-11-or-1, bust > 21,
  winner = highest non-bust. Writing `PokerRule` with hand-ranking logic is the exercise.
- **`Game` orchestrates** but delegates all scoring/winner decisions to the injected rule.
  It never names `Blackjack` — swapping to Poker changes one constructor argument.
- **`StandardDeckFactory` vs `BlackjackShoeFactory`** show that factory earns its place:
  the composition logic (52 vs 312 cards, jokers or not) is non-trivial and varies.

### Senior Discussion

- **Why not inherit `Game` per game type?** Because the only variation is the *rule*, not
  the orchestration. Strategy over inheritance: compose the varying part, inherit only if
  the *skeleton* differs.
- **Where would Observer help?** If we need to notify a UI or a logging service when a card
  is dealt, Observer on `Deck.deal()` (emit an event) keeps `Deck` decoupled from display.
  But we don't add it now — YAGNI until we actually need it.
- **Thread safety.** `Deck.deal()` is not thread-safe. If multiple coroutines deal
  concurrently (e.g., an online game server), wrap with a `Lock` or use an `asyncio.Queue`.
- **Extension: Trump cards.** Uno has colors and special cards (Skip, Reverse). `Rank`
  would become a generic `CardValue`, and `Suit` → `CardColor`. The framework accommodates
  this because `GameRule` doesn't hard-code `Rank` enums — it receives `Hand` and
  interprets the cards per its own rules.

### Refactoring Exercise

1. **Implement `PokerRule`:** score hands using standard poker hand rankings (pair, two
   pair, three of a kind, straight, flush, full house, four of a kind, straight flush).
   Start with just pair detection and high card.
2. **Add a `JokerCard`:** Modify the factory to optionally include 2 jokers. How does
   `BlackjackRule` handle them? Is `Card` still sufficient or do you need a new type?
3. **Add a turn loop to `Game`:** For Blackjack, loop asking each player "hit or stand?"
   (model as `Action` enum). The game should stop asking a player who is bust.
4. **Write tests:** Test `BlackjackRule.hand_score` with: soft 17 (Ace+6), hard 17
   (10+7), bust (10+10+5), blackjack (Ace+King).

### Interview Questions

1. "Why is `Card` a frozen dataclass and not a regular class?"
2. "How does your design support adding a new card game without modifying existing code?"
3. "Where do Blackjack-specific rules live? Why not inside `Card` or `Deck`?"
4. "If I wanted a 6-deck shoe for casino Blackjack, what changes? What doesn't?"
5. "Your `Deck` is both a collection and an iterator. Is that a good idea? What happens
   if two loops try to iterate the same deck?"
6. "How would you add a GUI that updates when cards are dealt, without modifying `Deck`?"

</details>
