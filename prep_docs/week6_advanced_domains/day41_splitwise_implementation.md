# Day 41 — Splitwise: Implementation

> Week 6 · Advanced Domains
> We build the design from Day 40: split strategies, the balance sheet, the greedy **debt-simplification** (minimize transactions), concurrency for concurrent expense additions, and a test suite anchored on the `sum(net) == 0` invariant.

---

## Learning Objective

By the end you can:

- Implement `EqualSplit`, `ExactSplit`, `PercentageSplit` with cent-accurate `Decimal` math and validation.
- Implement a `BalanceSheet` that applies expenses, records settlements, and preserves `sum(net) == 0`.
- Implement the **greedy min-cash-flow** debt simplifier and reason about its ≤ n−1 bound.
- Make concurrent expense additions safe with a lock on the balance sheet, and test it.
- Write tests that prove the conservation invariant under random expense sequences.

---

## Mental Model

The whole system is a **pure function pipeline with one guarded mutation**:

```
Expense --(SplitStrategy.compute)--> list[Split] --(BalanceSheet.apply, under lock)--> net-balance graph
net-balance graph --(DebtSimplifier.simplify, pure)--> minimal list[Transaction]
```

Everything except `BalanceSheet.apply/settle` is a pure function of its inputs → easy to test in isolation. The single mutable, contended thing is the net-balance dict, so exactly one lock protects exactly one object. Keep the critical section tiny (compute splits *before* taking the lock; only the arithmetic + invariant check happen inside it).

---

## Why This Matters

- This is where design meets **numerical correctness**: money bugs (float drift, lost cents) are unacceptable and interviewers probe them. `Decimal` + explicit remainder handling is the mark of someone who's shipped financial code.
- The **greedy simplifier** is a real algorithm inside an OOD problem — implementing it cleanly and stating its heuristic nature is a strong senior signal.
- The **conservation invariant as a property test** demonstrates test maturity beyond example-based tests.
- Concurrency here reinforces the Week 6 theme (guard the one shared mutable object; keep the critical section small; don't hold the lock during pure computation).

---

## Concept

### Step 1 — Split strategies, precisely

- **Equal:** `base = round(amount/n, cents)`; distribute the leftover cents deterministically (first participant) so `sum == amount`.
- **Exact:** caller supplies amounts; **reject** if they don't sum to the total.
- **Percentage:** caller supplies percentages; **reject** if they don't sum to 100; compute shares then fix any rounding remainder against the payer.

### Step 2 — BalanceSheet.apply

For an expense with payer P, total A, and splits `{u: share_u}`:
```
net[P] += A                 # payer fronted the whole amount
for u, share in splits:     # everyone (incl. payer) consumes their share
    net[u] -= share
```
Because `sum(shares) == A`, the net change sums to 0 → invariant preserved. Assert it.

### Step 3 — settle_up

A settlement is a real payment from debtor D to creditor C of amount x:
```
net[D] += x     # D owes less (their negative moves toward 0)
net[C] -= x     # C is owed less
```
Sum change = 0. Record a `Transaction` for the audit log.

### Step 4 — Debt simplification (greedy min-cash-flow)

```
creditors = max-heap of (net > 0)
debtors   = max-heap of (|net| for net < 0)
while both non-empty:
    take largest creditor c and largest debtor d
    t = min(c.amt, d.amt)
    emit Transaction(d.user -> c.user, t)
    reduce both by t; push back whoever still has > 0
```
Each iteration zeroes at least one party (the smaller side) → at most `n−1` transfers. Not provably minimal, but standard and near-optimal.

### Step 5 — Concurrency

Two threads add expenses to the same group. Each does `net[x] += ...` — a read-modify-write, **not** atomic in CPython (LOAD/ADD/STORE, GIL released between bytecodes → lost update). Guard `apply`/`settle` with the sheet's `Lock`. Compute splits *outside* the lock (pure, no shared state); only the dict arithmetic + assertion run inside.

---

## Guided Reasoning

Answer before opening the solution.

1. Why is `net[u] -= share` unsafe without a lock even under the GIL? Name the three bytecodes.
2. Should split computation happen inside or outside the lock? Justify by what state it touches.
3. Prove `BalanceSheet.apply` preserves `sum(net) == 0` given `sum(shares) == amount`.
4. In greedy simplification, why does each transfer reduce the participant count by at least one, giving ≤ n−1 transfers?
5. Construct a case where greedy is *not* the minimum number of transfers. What do you tell the interviewer?
6. For $100 split equally 3 ways, show the exact three `Decimal` shares your `EqualSplit` produces and confirm they sum to $100.00.
7. Write the property test: generate random expenses, apply them, assert what? Why is this stronger than example tests?
8. How do you test the concurrency guard *deterministically* rather than "run it a lot and hope"?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class SplitStrategy {
        <<interface>>
        +compute(amount, participants, params) list~Split~
    }
    class EqualSplit
    class ExactSplit
    class PercentageSplit
    class Split {
        +User user
        +Decimal amount
    }
    class BalanceSheet {
        -Dict~str,Decimal~ _net
        -Dict~str,User~ _users
        -Lock _lock
        +apply(payer, splits) void
        +settle(frm, to, amount) Transaction
        +net_balances() Dict
        +assert_conserved() void
    }
    class Transaction {
        +User frm
        +User to
        +Decimal amount
    }
    class DebtSimplifier {
        +simplify(net) list~Transaction~
    }
    class ExpenseService {
        -BalanceSheet sheet
        +add_expense(payer, amount, participants, strategy, params) Expense
        +settle_up(frm, to, amount) Transaction
        +simplify() list~Transaction~
    }
    SplitStrategy <|.. EqualSplit
    SplitStrategy <|.. ExactSplit
    SplitStrategy <|.. PercentageSplit
    ExpenseService --> BalanceSheet
    ExpenseService --> SplitStrategy
    ExpenseService --> DebtSimplifier
    BalanceSheet ..> Transaction
    DebtSimplifier ..> Transaction
```

### Interaction Modeling (Mermaid sequence) — concurrent adds

```mermaid
sequenceDiagram
    participant T1 as Thread 1
    participant T2 as Thread 2
    participant ES as ExpenseService
    participant BS as BalanceSheet (Lock)

    par
        T1->>ES: add_expense(...)   %% splits computed lock-free
        ES->>BS: apply(payer1, splits1)
        activate BS
        Note over BS: acquire lock -> net += ... -> assert -> release
        deactivate BS
    and
        T2->>ES: add_expense(...)
        ES->>BS: apply(payer2, splits2)
        activate BS
        Note over BS: waits for lock, then applies -> no lost update
        deactivate BS
    end
```

### Design Decisions

1. **Compute splits outside the lock.** Pure, touches no shared state; keeps the critical section to arithmetic + assertion.
2. **One `Lock` on `BalanceSheet`.** The only shared mutable object; single lock, no deadlock possible (one lock).
3. **`Decimal` everywhere; deterministic remainder.** Cent-accurate, reproducible.
4. **`assert_conserved()` after every mutation** (in tests / debug). The invariant is the safety net.
5. **`DebtSimplifier` pure + heap-based greedy.** Deterministic tie-breaking (by user id) for reproducible output.

### Python Implementation

```python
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
```

### Code Walkthrough

- `apply`'s critical section is 3 lines of arithmetic + an assertion — the split computation (potentially expensive validation) already happened lock-free in `add_expense`.
- `_bump` centralizes every net mutation; `apply` and `settle` are the only callers → one place owns the invariant.
- `EqualSplit`/`PercentageSplit` push the rounding remainder onto the first participant so `sum(splits) == amount` exactly → `apply`'s bump of the payer by `sum(splits)` equals the total, and the conservation assertion holds.
- `DebtSimplifier` uses two heaps and negates amounts (Python's `heapq` is a min-heap) with `user_id` as a deterministic tie-breaker, so the output is reproducible across runs (important for tests).
- Money is `Decimal` from input to output; `sum(..., Decimal("0"))` seeds the accumulator as `Decimal`, never `int`/`float`.

### Tests

```python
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
```

### Concurrency

- **The bug without the lock:** `net[u] -= share` is LOAD `net[u]`, subtract, STORE. Two threads both LOAD the same old value; one STORE overwrites the other → lost update, and `sum(net) != 0`. The `test_concurrent_expense_additions` asserts the payer's net is *exactly* `1500.00` — with a lost update it would be less, and the test fails.
- **Why the lock is enough and safe:** one lock, one object, no nested locking → no deadlock. The critical section does no I/O and no user code (splits precomputed), so it's microseconds — contention is negligible.
- **Distributed note:** across servers the in-process lock becomes a DB transaction (`UPDATE balances SET net = net + ? WHERE user = ?` is atomic per row; the whole expense wraps in a transaction) or optimistic version columns. The `assert_conserved()` becomes a DB constraint / reconciliation job.

### Senior Discussion

- **Remainder policy is a product decision.** First-participant is deterministic and simple; some apps round the *payer's* share so the payer eats the odd cent. Whatever you pick, `sum(splits) == amount` must be an invariant, tested.
- **Greedy vs optimal transactions:** the property test proves *correctness* (everyone settles); it does *not* prove *minimality*. State that greedy gives ≤ n−1 and is what production uses; optimal is NP-hard and not worth it.
- **Audit vs projection:** `expenses` is the source of truth; net balances are a cached projection you could rebuild by replaying expenses. That replay is a great disaster-recovery and test oracle (`replay(expenses)` must equal live `net`).
- **Float would fail these tests.** `0.1 + 0.2 != 0.3` in float; `Decimal` is why `assert net == Decimal("30.00")` holds. Never use float for money — volunteer this.

### Refactoring Exercise

1. Implement `SharesSplit(shares: dict[User,int])` and add it to the test matrix; confirm zero edits to existing strategies.
2. Add `ExpenseService.rebuild()` that recomputes net balances by replaying `self.expenses`, and a test asserting it equals the live sheet (the projection/oracle idea).
3. Replace the module-level assertion with a property-based test using `hypothesis` generating random split types + amounts; assert conservation.
4. Shard `BalanceSheet` by group and benchmark concurrent adds across 8 groups vs a single global lock.
5. Add negative-amount / zero-participant guards to `add_expense` and test the rejections.

### Interview Questions

1. Why is `net[u] -= x` unsafe without a lock? Name the bytecodes and the lost-update sequence.
2. Should split computation be inside or outside the critical section? Why?
3. Prove `apply` preserves `sum(net) == 0`.
4. Walk your greedy simplifier and justify the ≤ n−1 bound.
5. Give a case where greedy isn't minimal; what do you tell the interviewer?
6. Show the three Decimal shares for $100/3 and confirm they sum to $100.00.
7. What does your property test assert, and why is it stronger than example tests?
8. How does the in-process lock translate to a multi-server deployment?

</details>
