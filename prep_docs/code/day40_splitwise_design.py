"""Auto-extracted runnable code from day40_splitwise_design.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Protocol
import uuid


@dataclass(frozen=True)
class User:
    user_id: str
    name: str
    email: str = ""


@dataclass(frozen=True)
class Split:
    user: User
    amount: Decimal


class SplitStrategy(Protocol):
    def compute(self, amount: Decimal, participants: list[User],
                params: dict) -> list[Split]: ...


class EqualSplit:
    def compute(self, amount, participants, params=None):
        n = len(participants)
        base = (amount / n).quantize(Decimal("0.01"))
        splits = [Split(p, base) for p in participants]
        # give the leftover cents to the first participant (money conserved)
        remainder = amount - base * n
        if remainder:
            first = splits[0]
            splits[0] = Split(first.user, first.amount + remainder)
        return splits


class ExactSplit:
    def compute(self, amount, participants, params):
        amounts = params["amounts"]  # dict[User, Decimal]
        total = sum(amounts.values())
        if total != amount:
            raise ValueError(f"exact splits {total} != total {amount}")
        return [Split(p, amounts[p]) for p in participants]


class PercentageSplit:
    def compute(self, amount, participants, params):
        pcts = params["percentages"]  # dict[User, Decimal] summing to 100
        if sum(pcts.values()) != Decimal("100"):
            raise ValueError("percentages must sum to 100")
        return [Split(p, (amount * pcts[p] / 100).quantize(Decimal("0.01")))
                for p in participants]


@dataclass
class Expense:
    expense_id: str
    payer: User
    amount: Decimal
    participants: list[User]
    strategy: SplitStrategy
    params: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    def splits(self) -> list[Split]:
        return self.strategy.compute(self.amount, self.participants, self.params)
