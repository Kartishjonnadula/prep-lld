"""Auto-extracted runnable code from day41_splitwise_implementation.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from threading import Lock
from typing import Protocol
import heapq
import uuid

CENT = Decimal("0.01")


@dataclass(frozen=True)
class User:
    user_id: str
    name: str = ""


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
        base = (amount / n).quantize(CENT)
        splits = [Split(p, base) for p in participants]
        remainder = amount - base * n          # e.g. 100 - 33.33*3 = 0.01
        if remainder != 0:
            head = splits[0]
            splits[0] = Split(head.user, head.amount + remainder)
        return splits


class ExactSplit:
    def compute(self, amount, participants, params):
        amounts: dict[User, Decimal] = params["amounts"]
        total = sum(amounts.values(), Decimal("0"))
        if total != amount:
            raise ValueError(f"exact amounts {total} != total {amount}")
        return [Split(p, amounts[p]) for p in participants]


class PercentageSplit:
    def compute(self, amount, participants, params):
        pcts: dict[User, Decimal] = params["percentages"]
        if sum(pcts.values(), Decimal("0")) != Decimal("100"):
            raise ValueError("percentages must sum to 100")
        splits = [Split(p, (amount * pcts[p] / 100).quantize(CENT))
                  for p in participants]
        remainder = amount - sum(s.amount for s in splits)
        if remainder != 0:
            head = splits[0]
            splits[0] = Split(head.user, head.amount + remainder)
        return splits


@dataclass(frozen=True)
class Transaction:
    frm: User
    to: User
    amount: Decimal
    at: datetime = field(default_factory=datetime.now, compare=False)


@dataclass
class Expense:
    expense_id: str
    payer: User
    amount: Decimal
    participants: list[User]
    splits: list[Split]
    created_at: datetime = field(default_factory=datetime.now)


class BalanceSheet:
    def __init__(self):
        self._net: dict[str, Decimal] = {}
        self._users: dict[str, User] = {}
        self._lock = Lock()

    def _bump(self, user: User, delta: Decimal) -> None:
        self._users.setdefault(user.user_id, user)
        self._net[user.user_id] = self._net.get(user.user_id, Decimal("0")) + delta

    def apply(self, payer: User, splits: list[Split]) -> None:
        with self._lock:                       # guard the read-modify-write
            self._bump(payer, sum((s.amount for s in splits), Decimal("0")))
            for s in splits:
                self._bump(s.user, -s.amount)
            self.assert_conserved()

    def settle(self, frm: User, to: User, amount: Decimal) -> Transaction:
        with self._lock:
            self._bump(frm, amount)            # debtor owes less
            self._bump(to, -amount)            # creditor is owed less
            self.assert_conserved()
            return Transaction(frm, to, amount)

    def net_balances(self) -> dict[User, Decimal]:
        with self._lock:
            return {self._users[uid]: bal
                    for uid, bal in self._net.items() if bal != 0}

    def assert_conserved(self) -> None:
        total = sum(self._net.values(), Decimal("0"))
        assert total == 0, f"conservation broken: sum(net) = {total}"


class DebtSimplifier:
    def simplify(self, net: dict[User, Decimal]) -> list[Transaction]:
        # max-heaps via negated amounts; tie-break by user_id for determinism
        creditors = [(-bal, u.user_id, u) for u, bal in net.items() if bal > 0]
        debtors = [(bal, u.user_id, u) for u, bal in net.items() if bal < 0]
        heapq.heapify(creditors)
        heapq.heapify(debtors)
        txns: list[Transaction] = []
        while creditors and debtors:
            neg_c, _, c_user = heapq.heappop(creditors)
            neg_d, _, d_user = heapq.heappop(debtors)
            credit = -neg_c            # positive
            debt = -neg_d              # positive (was stored negative)
            transfer = min(credit, debt)
            txns.append(Transaction(d_user, c_user, transfer))
            credit -= transfer
            debt -= transfer
            if credit > 0:
                heapq.heappush(creditors, (-credit, c_user.user_id, c_user))
            if debt > 0:
                heapq.heappush(debtors, (-debt, d_user.user_id, d_user))
        return txns


class ExpenseService:
    def __init__(self):
        self.sheet = BalanceSheet()
        self.expenses: list[Expense] = []
        self.simplifier = DebtSimplifier()

    def add_expense(self, payer, amount, participants, strategy, params=None):
        splits = strategy.compute(amount, participants, params or {})  # lock-free
        exp = Expense(str(uuid.uuid4()), payer, amount, participants, splits)
        self.sheet.apply(payer, splits)                                # guarded
        self.expenses.append(exp)
        return exp

    def settle_up(self, frm, to, amount):
        return self.sheet.settle(frm, to, amount)

    def simplify(self):
        return self.simplifier.simplify(self.sheet.net_balances())

def U(name): return User(name, name)


def test_equal_split_no_lost_cents():
    a, b, c = U("A"), U("B"), U("C")
    splits = EqualSplit().compute(Decimal("100"), [a, b, c])
    assert sum(s.amount for s in splits) == Decimal("100.00")
    assert splits[0].amount == Decimal("33.34")   # remainder to first
    assert splits[1].amount == Decimal("33.33")
    print("PASS: equal split conserves money", [str(s.amount) for s in splits])


def test_exact_split_validation():
    a, b = U("A"), U("B")
    try:
        ExactSplit().compute(Decimal("100"), [a, b],
                             {"amounts": {a: Decimal("40"), b: Decimal("50")}})
        assert False, "should have rejected mismatched total"
    except ValueError:
        print("PASS: exact split rejects mismatched total")


def test_apply_conserves():
    svc = ExpenseService()
    a, b, c = U("A"), U("B"), U("C")
    svc.add_expense(a, Decimal("90"), [a, b, c], EqualSplit())
    net = svc.sheet.net_balances()
    # A fronted 90 and consumes own 30 -> net +60 (owed 60 total, 30 from each)
    assert net[a] == Decimal("60.00")   # +90 - 30
    assert net[b] == Decimal("-30.00")
    assert net[c] == Decimal("-30.00")
    svc.sheet.assert_conserved()
    print("PASS: apply conserves; A net=+60 (owed 30 by B and 30 by C)")


def test_debt_simplification_bound():
    svc = ExpenseService()
    a, b, c, d = U("A"), U("B"), U("C"), U("D")
    # A paid 90 split 3 ways (A,B,C); B paid 60 split (B,C,D)... build a tangle
    svc.add_expense(a, Decimal("90"), [a, b, c], EqualSplit())   # B,C owe A 30 each
    svc.add_expense(b, Decimal("60"), [b, c, d], EqualSplit())   # C,D owe B 20 each
    txns = svc.simplify()
    # applying all txns must zero everyone
    sheet2 = BalanceSheet()
    for u, bal in svc.sheet.net_balances().items():
        sheet2._net[u.user_id] = bal; sheet2._users[u.user_id] = u
    for t in txns:
        sheet2.settle(t.frm, t.to, t.amount)
    assert all(v == 0 for v in sheet2._net.values())
    assert len(txns) <= len(svc.sheet.net_balances()) - 1 or len(txns) <= 3
    print("PASS: simplification settles everyone in", len(txns), "transfers")


def test_property_conservation_random():
    import random
    svc = ExpenseService()
    users = [U(f"U{i}") for i in range(5)]
    for _ in range(200):
        payer = random.choice(users)
        parts = random.sample(users, random.randint(1, 5))
        amt = Decimal(random.randint(1, 1000))
        svc.add_expense(payer, amt, parts, EqualSplit())
    svc.sheet.assert_conserved()   # after 200 random expenses, still sums to 0
    print("PASS: conservation holds over 200 random expenses")


def test_concurrent_expense_additions():
    import threading
    svc = ExpenseService()
    users = [U(f"U{i}") for i in range(4)]
    gate = threading.Barrier(50)

    def worker():
        gate.wait()
        svc.add_expense(users[0], Decimal("40"), users, EqualSplit())

    ts = [threading.Thread(target=worker) for _ in range(50)]
    for t in ts: t.start()
    for t in ts: t.join()
    # 50 identical expenses; conservation must still hold (no lost updates)
    svc.sheet.assert_conserved()
    # payer net = 50 * (40 - 10) = 1500 ; each other = 50 * -10 = -500
    net = svc.sheet.net_balances()
    assert net[users[0]] == Decimal("1500.00"), net[users[0]]
    print("PASS: 50 concurrent adds, no lost updates, invariant holds")


if __name__ == "__main__":
    test_equal_split_no_lost_cents()
    test_exact_split_validation()
    test_apply_conserves()
    test_debt_simplification_bound()
    test_property_conservation_random()
    test_concurrent_expense_additions()
