"""Auto-extracted runnable code from day01_object_mental_model.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import List
import itertools


@dataclass(frozen=True)
class Money:
    """Value object. Currency in integer cents to avoid float errors."""
    cents: int

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValueError("Money cannot be negative")

    def add(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def multiply(self, factor: int) -> "Money":
        if factor < 0:
            raise ValueError("factor must be non-negative")
        return Money(self.cents * factor)

    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


class Size(Enum):
    SMALL = auto()
    MEDIUM = auto()
    LARGE = auto()


class OrderStatus(Enum):
    OPEN = auto()
    PAID = auto()
    READY = auto()
    COMPLETED = auto()


@dataclass(frozen=True)
class MenuItem:
    """Immutable catalog entry. Shared across orders; carries no per-order state."""
    name: str
    base_price: Money
    size: Size = Size.MEDIUM


@dataclass
class OrderLine:
    """Binds a MenuItem to a quantity within a single order."""
    item: MenuItem
    quantity: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:
            raise ValueError("quantity must be positive")

    def subtotal(self) -> Money:
        return self.item.base_price.multiply(self.quantity)


_order_ids = itertools.count(1)


class Order:
    """Aggregate root: owns its lines, guards its own status lifecycle."""

    def __init__(self) -> None:
        self._id: int = next(_order_ids)
        self._lines: List[OrderLine] = []
        self._status: OrderStatus = OrderStatus.OPEN

    @property
    def id(self) -> int:
        return self._id

    @property
    def status(self) -> OrderStatus:
        return self._status

    def add_line(self, item: MenuItem, quantity: int) -> None:
        if self._status is not OrderStatus.OPEN:
            raise RuntimeError("cannot modify an order that is no longer OPEN")
        self._lines.append(OrderLine(item, quantity))

    def total(self) -> Money:
        total = Money(0)
        for line in self._lines:
            total = total.add(line.subtotal())
        return total

    def mark_paid(self) -> None:
        if self._status is not OrderStatus.OPEN:
            raise RuntimeError(f"cannot pay from {self._status.name}")
        if not self._lines:
            raise RuntimeError("cannot pay for an empty order")
        self._status = OrderStatus.PAID

    def mark_ready(self) -> None:
        if self._status is not OrderStatus.PAID:
            raise RuntimeError("order must be PAID before it can be READY")
        self._status = OrderStatus.READY

    def complete(self) -> None:
        if self._status is not OrderStatus.READY:
            raise RuntimeError("order must be READY before completion")
        self._status = OrderStatus.COMPLETED

latte = MenuItem("Latte", Money(550))
muffin = MenuItem("Muffin", Money(325))

order = Order()
order.add_line(latte, 2)
order.add_line(muffin, 1)
print(order.total())        # $14.25
order.mark_paid()
order.mark_ready()
print(order.status.name)    # READY
