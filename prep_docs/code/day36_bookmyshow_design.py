"""Auto-extracted runnable code from day36_bookmyshow_design.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional, Protocol
import uuid


class SeatCategory(Enum):
    PLATINUM = "platinum"
    GOLD = "gold"
    SILVER = "silver"


class SeatState(Enum):
    AVAILABLE = "available"
    LOCKED = "locked"
    BOOKED = "booked"


@dataclass(frozen=True)
class Seat:
    """Physical seat — immutable, one instance per screen position."""
    seat_id: str
    row: str
    category: SeatCategory


@dataclass
class ShowSeat:
    """Availability of one seat for one show — the only contended state."""
    seat: Seat
    state: SeatState = SeatState.AVAILABLE
    locked_by_user_id: Optional[str] = None
    lock_expiry: Optional[datetime] = None

    def is_available(self, now: Optional[datetime] = None) -> bool:
        now = now or datetime.now()
        if self.state == SeatState.AVAILABLE:
            return True
        # An expired lock is effectively available again.
        return (
            self.state == SeatState.LOCKED
            and self.lock_expiry is not None
            and now > self.lock_expiry
        )


@dataclass(frozen=True)
class Movie:
    movie_id: str
    title: str
    duration_minutes: int
    language: str = "en"


class Screen:
    def __init__(self, screen_id: str, seats: list[Seat]):
        self.screen_id = screen_id
        self.seats = seats


class Theater:
    def __init__(self, theater_id: str, name: str, city: str):
        self.theater_id = theater_id
        self.name = name
        self.city = city
        self.screens: list[Screen] = []


class PricingStrategy(Protocol):
    def price(self, show: "Show", seat: Seat) -> float: ...


class CategoryPricing:
    """Simplest strategy: flat price per category."""
    def __init__(self, table: dict[SeatCategory, float]):
        self._table = table

    def price(self, show: "Show", seat: Seat) -> float:
        return self._table[seat.category]


class WeekendSurgePricing:
    """Wraps a base strategy, adds a multiplier on weekends."""
    def __init__(self, base: PricingStrategy, multiplier: float = 1.2):
        self._base = base
        self._multiplier = multiplier

    def price(self, show: "Show", seat: Seat) -> float:
        base = self._base.price(show, seat)
        is_weekend = show.start_time.weekday() >= 5
        return base * self._multiplier if is_weekend else base


class Show:
    """Inventory boundary — owns ShowSeats. (Locking added in Day 37.)"""
    def __init__(self, show_id: str, movie: Movie, screen: Screen,
                 start_time: datetime, pricing: PricingStrategy):
        self.show_id = show_id
        self.movie = movie
        self.screen = screen
        self.start_time = start_time
        self.pricing = pricing
        self.show_seats: dict[str, ShowSeat] = {
            s.seat_id: ShowSeat(s) for s in screen.seats
        }

    def price_of(self, seat_id: str) -> float:
        return self.pricing.price(self, self.show_seats[seat_id].seat)
