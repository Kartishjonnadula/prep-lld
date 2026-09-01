"""Auto-extracted runnable code from day07_week1_review.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

class Library:
    def __init__(self):
        self.members = {}
        self.books = {}

    def borrow(self, member_id, book_id):
        m = self.members[member_id]
        if m["type"] == "premium":
            limit = 10
        else:
            limit = 5
        if len(m["borrowed"]) < limit:
            m["borrowed"].append(book_id)
            self.books[book_id]["available"] = False
            print("borrowed")
        else:
            print("limit reached")

    def fine(self, member_id):
        m = self.members[member_id]
        total = 0
        for b in m["borrowed"]:
            days = self.books[b]["days_over"]
            if m["type"] != "premium":
                total += days * 50
        return total

from abc import ABC, abstractmethod

class FinePolicy(ABC):
    @abstractmethod
    def fine_for(self, days_overdue: int) -> "Money": ...

class PerDayFine(FinePolicy):
    def __init__(self, per_day_cents: int): self.per_day = per_day_cents
    def fine_for(self, days_overdue: int) -> "Money":
        return Money(max(0, days_overdue) * self.per_day)

class FirstWeekFreeFine(FinePolicy):
    def __init__(self, per_day_cents: int): self.per_day = per_day_cents
    def fine_for(self, days_overdue: int) -> "Money":
        chargeable = max(0, days_overdue - 7)
        return Money(chargeable * self.per_day)
