"""Auto-extracted runnable code from day17_deck_of_cards.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
