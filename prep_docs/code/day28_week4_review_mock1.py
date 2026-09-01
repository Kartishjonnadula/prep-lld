"""Auto-extracted runnable code from day28_week4_review_mock1.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date, timedelta
from enum import Enum
from typing import List, Optional, Dict
import threading


class ItemStatus(Enum):
    AVAILABLE = "AVAILABLE"
    LOANED = "LOANED"
    RESERVED = "RESERVED"


@dataclass
class Book:
    isbn: str
    title: str
    authors: List[str] = field(default_factory=list)


class BookItem:
    def __init__(self, barcode: str, book: Book) -> None:
        self.barcode = barcode
        self.book = book
        self._status = ItemStatus.AVAILABLE
        self._lock = threading.Lock()

    def try_checkout(self) -> bool:
        with self._lock:                       # atomic check-then-act
            if self._status != ItemStatus.AVAILABLE:
                return False
            self._status = ItemStatus.LOANED
            return True

    def checkin(self) -> None:
        with self._lock:
            self._status = ItemStatus.AVAILABLE

    @property
    def status(self) -> ItemStatus:
        with self._lock:
            return self._status


@dataclass
class Loan:
    item: BookItem
    member: "Member"
    due_date: date
    returned_on: Optional[date] = None


class FineStrategy(ABC):
    @abstractmethod
    def compute(self, loan: Loan, today: date) -> int: ...


class PerDayFine(FineStrategy):
    def __init__(self, per_day: int = 2, grace: int = 0) -> None:
        self._per_day, self._grace = per_day, grace
    def compute(self, loan: Loan, today: date) -> int:
        end = loan.returned_on or today
        overdue = (end - loan.due_date).days - self._grace
        return max(0, overdue) * self._per_day


class Member:
    def __init__(self, member_id: str, max_loans: int = 5) -> None:
        self.id = member_id
        self.max_loans = max_loans
        self.loans: List[Loan] = []
    def can_borrow(self) -> bool:
        active = [l for l in self.loans if l.returned_on is None]
        return len(active) < self.max_loans
    def on_available(self, item: BookItem) -> None:      # Observer hook
        pass  # notify member (email/push) — decoupled from Library


class Library:
    def __init__(self, fine_strategy: FineStrategy, loan_days: int = 14) -> None:
        self._items: Dict[str, BookItem] = {}
        self._holds: Dict[str, List[Member]] = {}
        self._fine = fine_strategy
        self._loan_days = loan_days

    def add_item(self, item: BookItem) -> None:
        self._items[item.barcode] = item

    def borrow(self, member: Member, barcode: str) -> Optional[Loan]:
        item = self._items[barcode]
        if not member.can_borrow():
            raise RuntimeError("loan limit reached")
        if not item.try_checkout():             # closes the last-copy race
            self._holds.setdefault(item.book.isbn, []).append(member)
            return None
        loan = Loan(item, member, date.today() + timedelta(days=self._loan_days))
        member.loans.append(loan)
        return loan

    def return_item(self, barcode: str) -> int:
        item = self._items[barcode]
        item.checkin()
        # fulfill next hold (Observer)
        queue = self._holds.get(item.book.isbn, [])
        if queue:
            nxt = queue.pop(0)
            nxt.on_available(item)
        return 0
