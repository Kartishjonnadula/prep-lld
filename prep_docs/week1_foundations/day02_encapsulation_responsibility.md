# DAY 2 — Encapsulation & Responsibility Placement

> Week 1 · Phase 1 (Foundations) · Prereq: Day 1 · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should be able to decide **where a piece of behavior lives** by
asking *"who owns the data and the invariants this behavior depends on?"* — and you
should be able to defend that placement against an interviewer pushing you toward a god
service. You'll internalize **tell, don't ask** deeply enough to spot violations on sight.

---

## 2. Mental Model

Think of an object as a **cell with a membrane**. Inside the membrane are the object's
state and the rules (invariants) that state must always satisfy. The membrane is the
public interface — the only legal way in or out.

**Encapsulation is not "make fields private."** That's the mechanism. The *purpose* is:
**no external code can put the object into an invalid state.** A `BankAccount` whose
balance can go negative only because some `TransferService` reached in and subtracted a
number has no membrane — it's just a bag of data with a lock painted on.

> Encapsulation question: *"Can any caller, using only my public methods, break one of my
> invariants?"* If yes, the membrane leaks.

---

## 3. Why This Matters in Senior Interviews

The most common mid-level failure: an **anemic domain model** — data classes with public
getters/setters plus a fat `Service` that contains all the logic. It compiles, it works,
and it screams "I think procedurally."

- **Junior signal:** `account.set_balance(account.get_balance() - amount)` scattered across services.
- **Senior signal:** `account.withdraw(amount)` — the account guards its own overdraft rule;
  the service *orchestrates*, it doesn't *compute*.

Interviewers deliberately introduce a "transfer between two accounts" requirement because
it forces the hard question: **transfer touches two objects — where does it live?**

---

## 4. Concept

### 4.1 Information hiding

Expose *what* an object does, hide *how*. Callers depend on the interface, not the
representation. If you change `balance` from a float to a `Money` value object, no caller
should break.

### 4.2 Invariant protection

An invariant is a rule that must hold at all times between method calls. For an account:
`balance >= 0` (no overdraft), `currency is fixed`, `balance changes only via deposit/withdraw`.
The object must make it *impossible* for a caller to violate these using the public API.

### 4.3 Tell, don't ask (deep version)

There are two anti-patterns:

- **Ask-then-act:** `if account.get_balance() >= amt: account.set_balance(...)`. The
  decision logic lives *outside* the object that owns the data. Two callers can race; the
  rule can be applied inconsistently.
- **Feature envy:** a method in class A that spends most of its time reading fields of
  class B. That method wants to live in B.

Tell-don't-ask says: **send a command; let the object decide.** `account.withdraw(amt)`
either succeeds or raises — the *rule* stays with the *data*.

### 4.4 Where does behavior between two objects live?

When behavior spans objects (transfer between accounts), you have three placements:

1. On one of the participants (`from_account.transfer_to(to, amount)`).
2. On a coordinating object that owns neither's internals (`TransferService`).
3. Split: each account guards its own invariant (`withdraw`/`deposit`); a coordinator
   sequences them and owns the *cross-cutting* concern (atomicity, logging).

The senior answer is usually **3** — and knowing *why* is the lesson.

---

## 5. Guided Reasoning — YOUR TURN

Requirement:

> **"Build a bank account system that supports deposit, withdraw, and transfer between
> two accounts. Overdrafts are not allowed."**

Answer in `exercises/day02_bank_account.md` or in chat:

1. List the invariants a single `Account` must protect. For each, how does the public API
   make it **impossible** to violate?
2. **Who owns `transfer`?** Consider all three placements above. Pick one and justify it.
   What does your choice do about **atomicity** (money must not vanish if the deposit half
   fails after the withdraw half)?
3. Show a concrete **tell-don't-ask violation** for this system, then rewrite it correctly.
4. Should `balance` have a public setter? A public getter? Argue each separately.

I'll critique before revealing the model.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

`Account` guards its own balance invariant. `TransferService` orchestrates a two-account
operation and owns the *cross-cutting* concerns (atomicity boundary, audit). `Money` is
reused from Day 1 as a value object.

```mermaid
classDiagram
    class Money {
        +int cents
        +add(Money) Money
        +subtract(Money) Money
        +is_negative() bool
    }
    class Account {
        -AccountId id
        -Money _balance
        +deposit(Money) None
        +withdraw(Money) None
        +balance() Money
    }
    class InsufficientFundsError {
        <<exception>>
    }
    class TransferService {
        +transfer(Account, Account, Money) None
    }

    Account --> Money : holds
    TransferService ..> Account : orchestrates
    Account ..> InsufficientFundsError : raises
```

`TransferService` has a **dashed dependency** on `Account`: it uses the public API only.
It never touches `_balance`. That's the whole point — the coordinator has no privileged
access.

---

## 7. Interaction Modeling

Transfer = withdraw from source, then deposit to destination, inside one atomic boundary.
Each account enforces its own rule; the service sequences and guarantees atomicity.

```mermaid
sequenceDiagram
    participant Client
    participant TransferService
    participant Source as Account (src)
    participant Dest as Account (dst)

    Client->>TransferService: transfer(src, dst, $50)
    TransferService->>Source: withdraw($50)
    alt insufficient funds
        Source-->>TransferService: raise InsufficientFundsError
        TransferService-->>Client: propagate (no money moved)
    else ok
        Source-->>TransferService: ok (balance guarded internally)
        TransferService->>Dest: deposit($50)
        Dest-->>TransferService: ok
        TransferService-->>Client: success
    end
```

Because `withdraw` raises *before* `deposit` runs, a failed source withdrawal never
credits the destination. The service's job is to make the pair atomic (in a real system,
inside a DB transaction or with a lock ordering discipline — see Day 22+).

---

## 8. Design Decisions

1. **`Account.withdraw` owns the overdraft invariant.** The rule `balance >= 0` lives with
   the data it constrains. No caller can subtract directly.

2. **No public setter for balance.** A setter would let any caller bypass the invariant.
   Balance changes *only* through `deposit`/`withdraw`.

3. **Getter for balance: yes, but read-only and returning an immutable `Money`.** Reading
   is safe; it can't corrupt state. We return a value object, not the internal reference.

4. **Transfer lives in a coordinator, not on `Account`.** If `Account.transfer_to(other)`
   existed, `Account` would need to know about *other accounts* and about *atomicity/audit*
   — concerns beyond "guard my own balance." That's feature creep and a future SRP
   violation (Day 5). We keep `Account` focused; `TransferService` owns the cross-cutting
   concern.

5. **Atomicity is the service's responsibility.** `withdraw` before `deposit`, and any
   failure aborts before money is created. Real systems wrap this in a transaction.

---

## 9. Python Implementation

```python
from __future__ import annotations

from dataclasses import dataclass
import itertools


class InsufficientFundsError(Exception):
    """Raised when a withdrawal would overdraw the account."""


@dataclass(frozen=True)
class Money:
    cents: int

    def add(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

    def subtract(self, other: "Money") -> "Money":
        return Money(self.cents - other.cents)

    def is_negative(self) -> bool:
        return self.cents < 0

    def __str__(self) -> str:
        return f"${self.cents / 100:.2f}"


_account_ids = itertools.count(1)


class Account:
    """Guards its own balance invariant: balance >= 0 at all times."""

    def __init__(self, opening_balance: Money = Money(0)) -> None:
        if opening_balance.is_negative():
            raise ValueError("opening balance cannot be negative")
        self._id: int = next(_account_ids)
        self._balance: Money = opening_balance

    @property
    def id(self) -> int:
        return self._id

    def balance(self) -> Money:
        # read-only accessor returning an immutable value object
        return self._balance

    def deposit(self, amount: Money) -> None:
        if amount.is_negative() or amount.cents == 0:
            raise ValueError("deposit must be positive")
        self._balance = self._balance.add(amount)

    def withdraw(self, amount: Money) -> None:
        if amount.is_negative() or amount.cents == 0:
            raise ValueError("withdrawal must be positive")
        remaining = self._balance.subtract(amount)
        if remaining.is_negative():
            raise InsufficientFundsError(
                f"balance {self._balance} < withdrawal {amount}"
            )
        self._balance = remaining


class TransferService:
    """Orchestrates a two-account transfer. Uses only the public Account API."""

    def transfer(self, source: Account, dest: Account, amount: Money) -> None:
        if source.id == dest.id:
            raise ValueError("cannot transfer to the same account")
        # Withdraw first: if it raises, nothing has moved.
        source.withdraw(amount)
        try:
            dest.deposit(amount)
        except Exception:
            # Compensate: put the money back so it never vanishes.
            source.deposit(amount)
            raise
```

Demo:

```python
a = Account(Money(10000))   # $100.00
b = Account(Money(0))
svc = TransferService()

svc.transfer(a, b, Money(3000))
print(a.balance(), b.balance())   # $70.00 $30.00

svc.transfer(a, b, Money(99999))  # raises InsufficientFundsError; balances unchanged
```

---

## 10. Code Walkthrough

- **`Account._balance` is private** and only mutated inside `deposit`/`withdraw`, both of
  which validate. There is *no path* through the public API to a negative balance.
- **`withdraw` computes the result first, checks the invariant, then commits.** This
  "check before commit" avoids leaving the object in a bad intermediate state.
- **`TransferService.transfer` uses the compensation pattern:** if the deposit half fails,
  it refunds the source. In a real system this would be a DB transaction; the *shape* of
  the reasoning (atomic or compensate) is what matters here.
- The service **never reads `_balance`** — no ask-then-act. It tells `withdraw` to happen
  and lets the account enforce the rule.

---

## 11. Senior-Level Discussion

1. Two concurrent transfers touch the same account. Where does the race live, and how do
   you make `withdraw` atomic without holding a global lock? (Day 22 concurrency.)
2. Compensation isn't truly atomic — the refund could also fail. How do real banks handle
   this? (Ledgers, idempotency, eventual consistency.)
3. Would you ever put `transfer_to` on `Account`? What requirement would justify it?
4. `balance()` returns current state — is that an "ask"? When is a read a legitimate query
   vs. a smell?

---

## 12. Refactoring Exercise

You inherit this code:

```python
def transfer(src, dst, amount):
    if src.balance >= amount:
        src.balance -= amount
        dst.balance += amount
        log.write(f"moved {amount}")
    else:
        print("failed")
```

List every encapsulation and tell-don't-ask violation you can find (there are at least
five). Then rewrite it against the `Account`/`TransferService` model above. Put your list
and rewrite in `exercises/day02_bank_account.md`.

---

## 13. Interview Questions

1. "Where does transfer logic belong — on an account or in a service? Defend it."
2. "Your `Account` has `get_balance`/`set_balance`. What's wrong with that?"
3. "Define an invariant of `Account` and prove your API can't violate it."
4. "Explain 'tell, don't ask' with an example from this system."
5. "How do you keep a transfer atomic when the second leg can fail?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
