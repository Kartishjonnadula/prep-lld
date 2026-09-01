# Day 25 — ATM Machine: Full LLD

> Week 4 · Intermediate + Concurrency
> Full pipeline. Two patterns earn their place here: **State** (the ATM's lifecycle) and **Chain of Responsibility** (cash dispensing). We critique your `atm.py`.

---

## Learning Objective

By the end you can:

- Model the ATM as an explicit **State machine** (`IDLE → CARD_INSERTED → PIN_ENTERED → TRANSACTION → IDLE`) instead of a flag soup.
- Apply **Chain of Responsibility** to cash dispensing (₂₀₀ → ₁₀₀ → ₅₀ → ₁₀ / 100s→50s→20s→10s) and explain why CoR beats a hardcoded greedy loop.
- Separate the ATM (a device/session) from the Account/Bank (the money system of record).
- Reason about the **critical concurrency question**: two ATMs debiting the same account — where's the race, and where does the lock actually belong?
- Critique your `atm.py` against these principles.

---

## Mental Model

An ATM is **two machines wearing one cabinet**:

1. **A session state machine.** The device walks through a strict lifecycle. In each state only certain actions are legal: you can't enter a PIN before inserting a card; you can't withdraw before authentication. **State pattern** makes illegal transitions impossible by construction rather than by scattered `if self.pin_ok and self.card_in:` checks.

2. **A cash-dispensing pipeline.** "Give me ₹3,760" is decomposed across denominations. Each denomination handler dispenses as many notes as it can, then passes the remainder down the chain. **Chain of Responsibility** models this pass-the-remainder flow, and — crucially — lets you reorder/insert denominations without touching the others.

And behind the device sits the **bank/account** — the real source of truth for money, where the concurrency danger lives.

---

## Why This Matters

- ATM is a **classic State-pattern interview**. The trap is modeling state with booleans (`card_inserted`, `pin_verified`, `in_transaction`) — which produces `2^n` implicit states, most illegal. State pattern makes the legal states explicit and finite.
- Cash dispensing is the **textbook Chain of Responsibility** — one of the few places CoR is genuinely the right tool rather than pattern-for-pattern's-sake.
- The "two ATMs, one account" question is a **real concurrency/consistency** problem (double-spend). It's where interviewers separate people who *say* "add a lock" from people who know *what* to lock and *where the invariant lives*.
- It cleanly separates **device concerns** (session, card reader, dispenser) from **domain concerns** (account balance, transaction ledger) — a reusable modeling instinct.

---

## Concept

### Step 1 — Requirements clarification

- Auth model: card + PIN only, or biometric/OTP? (Assume card + PIN.)
- Transactions: withdraw, deposit, balance inquiry, transfer? (Assume withdraw + balance for the core; deposit as extension.)
- Denominations: which notes? (Assume 100, 50, 20, 10 — per prompt; adaptable.)
- Dispensing rule: minimize note count (greedy largest-first)? Must exactly satisfy the amount or fail atomically?
- Limits: per-transaction, daily, insufficient ATM cash, insufficient account balance?
- Concurrency: shared accounts across ATMs? Network partition to the bank?
- Failure/rollback: card retained after N wrong PINs? Partial dispense forbidden (all-or-nothing)?

### Step 2 — Use cases

- Insert card → enter PIN → authenticated → select withdraw → enter amount → ATM checks account balance + its own cash → dispenses notes → debits account → ejects card.
- Wrong PIN 3× → card retained, session reset to IDLE.
- Amount not dispensable by available denominations → reject *before* debiting (atomicity).

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `ATM` | Holds current `ATMState`, delegates user actions to it |
| `ATMState` (State) | Legal actions per phase; returns next state |
| `CardReader` | Read/eject/retain card |
| `Card` / `Account` | Card identifies account; Account holds balance (source of truth) |
| `Bank` | Authenticates, authorizes debit atomically, keeps ledger |
| `CashDispenser` | Orchestrates the denomination chain; tracks note inventory |
| `NoteDispenser` (CoR handler) | Dispense as many of one denomination as possible, pass remainder on |
| `Transaction` | A record: type, amount, timestamp, result |

### Step 4 — State pattern

States: `IdleState`, `CardInsertedState`, `PinEnteredState` (authenticated), `TransactionState`. Each exposes only the operations valid in that phase; invalid calls raise or are no-ops. Transitions are returned by the state.

### Step 5 — Chain of Responsibility for cash

Handlers ordered largest-first: `200 → 100 → 50 → 10`. Each computes `notes = min(remaining // value, available_of_this_note)`, decrements the remaining amount, and delegates the rest to the next handler. **Two-phase**: first a *dry run* (`can_dispense`) to verify the amount is fully satisfiable with current inventory; only then the *commit* that actually decrements inventory and debits the account. This gives all-or-nothing dispensing.

### Step 6 — Concurrency: two ATMs, one account

The danger is the classic **read-modify-write** on balance:
```
ATM-1: read balance=1000 ; ATM-2: read balance=1000
ATM-1: check 1000>=800 ok ; ATM-2: check 1000>=800 ok
ATM-1: write balance=200 ; ATM-2: write balance=200   ← ₹1600 dispensed from ₹1000!
```
The fix is **not** a lock in the ATM. The ATM is just a client. The invariant "balance never goes negative" lives on the **Account/Bank** — so the atomic check-and-debit must happen there, under a **per-account lock** (or a DB transaction / compare-and-swap / `UPDATE ... WHERE balance >= amount`). Per-account, not global, so unrelated accounts don't contend.

---

## Guided Reasoning

Answer before opening the solution.

1. Enumerate the ATM's legal states and the legal action(s) in each. How many *illegal* boolean combinations does a `(card_inserted, pin_verified, in_transaction)` flag model allow, and how does State pattern eliminate them?
2. Why is Chain of Responsibility a better fit for cash dispensing than a single greedy `for denom in denoms:` loop? What future change does CoR make cheap?
3. Dispensing must be **all-or-nothing**. Design the two-phase flow. Why can't you dispense-as-you-go and roll back?
4. Where exactly is the race when two ATMs withdraw from one account? Show the interleaving. Which object owns the invariant, and where does the lock belong — ATM, or Account/Bank?
5. Why should the lock be **per-account** and not one global lock? What does per-account cost you (memory, lock lifecycle)?
6. Amount = ₹3,760 with notes {200,100,50,10}. Trace the chain. What if inventory has only two ₹200 notes?
7. Should `ATM` know about `Bank` directly, or through an interface? Why does that matter for testing?
8. Add a "transfer between accounts" transaction. Two accounts, two locks — how do you avoid deadlock?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class ATMState {
        <<interface>>
        +insert_card(atm, card) ATMState
        +enter_pin(atm, pin) ATMState
        +select_withdraw(atm, amount) ATMState
        +eject_card(atm) ATMState
    }
    class IdleState
    class CardInsertedState
    class PinEnteredState
    class TransactionState
    class ATM {
        -state: ATMState
        -bank: Bank
        -dispenser: CashDispenser
        -current_card: Optional~Card~
        +insert_card(card)
        +enter_pin(pin)
        +withdraw(amount)
        +eject_card()
    }
    class Bank {
        +authenticate(card, pin) bool
        +withdraw(account_id, amount) bool
    }
    class Account {
        -balance: int
        -lock: RLock
        +try_debit(amount) bool
    }
    class CashDispenser {
        -chain: NoteDispenser
        +can_dispense(amount) bool
        +dispense(amount) dict
    }
    class NoteDispenser {
        <<abstract>>
        -next: NoteDispenser
        -value: int
        -count: int
        +set_next(h)
        +can_dispense(amount) bool
        +dispense(amount, plan)
    }
    class Note200
    class Note100
    class Note50
    class Note10
    ATMState <|.. IdleState
    ATMState <|.. CardInsertedState
    ATMState <|.. PinEnteredState
    ATMState <|.. TransactionState
    ATM o-- ATMState
    ATM o-- Bank
    ATM o-- CashDispenser
    Bank o-- "many" Account
    CashDispenser o-- NoteDispenser
    NoteDispenser <|-- Note200
    NoteDispenser <|-- Note100
    NoteDispenser <|-- Note50
    NoteDispenser <|-- Note10
    NoteDispenser --> NoteDispenser : next
```

### Interaction Modeling (Mermaid sequence)

```mermaid
sequenceDiagram
    participant U as User
    participant A as ATM
    participant S as ATMState
    participant B as Bank
    participant Acc as Account
    participant D as CashDispenser

    U->>A: insert_card(card)
    A->>S: insert_card -> CardInsertedState
    U->>A: enter_pin(1234)
    A->>B: authenticate(card, pin)
    B-->>A: ok -> PinEnteredState
    U->>A: withdraw(800)
    A->>S: select_withdraw -> TransactionState
    A->>D: can_dispense(800)?
    D-->>A: yes (dry run over chain)
    A->>B: withdraw(account_id, 800)
    B->>Acc: try_debit(800)  %% atomic under account lock
    Acc-->>B: true
    B-->>A: authorized
    A->>D: dispense(800)  %% commit: decrement inventory
    D-->>A: {200:4}
    A->>S: eject_card -> IdleState
```

### Design Decisions

1. **State pattern, states as objects returning the next state.** Illegal actions (PIN before card) are handled by the state itself (raise/no-op), not by the ATM.
2. **Two-phase dispensing.** `can_dispense` (dry run over the chain, mutates nothing) → then the atomic account debit → then `dispense` (commit, decrements inventory). Guarantees all-or-nothing and never dispenses cash the account can't cover.
3. **Invariant lives on `Account`.** `Account.try_debit` does check-and-debit under the account's own lock and returns `False` if insufficient. The ATM never mutates balance directly.
4. **Per-account `RLock`**, not a global lock → unrelated accounts don't contend.
5. **CoR handlers own only their denomination.** Adding ₹500 = insert one handler; no other handler changes (Open/Closed).
6. **`Bank` is an interface seam** so the ATM can be tested with a fake bank (no real network).

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Optional
import threading


# ---------- Domain: money source of truth ----------
class Account:
    def __init__(self, account_id: str, balance: int) -> None:
        self.account_id = account_id
        self._balance = balance
        self._lock = threading.RLock()

    def try_debit(self, amount: int) -> bool:
        """Atomic check-and-debit. Returns False if insufficient. THE invariant."""
        with self._lock:
            if amount <= 0 or amount > self._balance:
                return False
            self._balance -= amount
            return True

    def balance(self) -> int:
        with self._lock:
            return self._balance


class Bank:
    def __init__(self) -> None:
        self._accounts: Dict[str, Account] = {}
        self._pins: Dict[str, str] = {}

    def add_account(self, acc: Account, pin: str) -> None:
        self._accounts[acc.account_id] = acc
        self._pins[acc.account_id] = pin

    def authenticate(self, account_id: str, pin: str) -> bool:
        return self._pins.get(account_id) == pin

    def withdraw(self, account_id: str, amount: int) -> bool:
        acc = self._accounts.get(account_id)
        return acc is not None and acc.try_debit(amount)


# ---------- Chain of Responsibility: cash dispensing ----------
class NoteDispenser(ABC):
    def __init__(self, value: int, count: int) -> None:
        self.value = value
        self.count = count
        self._next: Optional["NoteDispenser"] = None

    def set_next(self, nxt: "NoteDispenser") -> "NoteDispenser":
        self._next = nxt
        return nxt

    def can_dispense(self, amount: int, inventory: Dict[int, int]) -> bool:
        """Dry run: does the chain fully satisfy `amount`? Mutates nothing."""
        take = min(amount // self.value, inventory.get(self.value, self.count))
        remaining = amount - take * self.value
        if remaining == 0:
            return True
        if self._next is None:
            return False
        return self._next.can_dispense(remaining, inventory)

    def dispense(self, amount: int, plan: Dict[int, int]) -> int:
        """Commit: fill `plan`, decrement own count, return remaining."""
        take = min(amount // self.value, self.count)
        if take:
            plan[self.value] = take
            self.count -= take
        remaining = amount - take * self.value
        if remaining and self._next:
            return self._next.dispense(remaining, plan)
        return remaining


class Note200(NoteDispenser):
    def __init__(self, count): super().__init__(200, count)
class Note100(NoteDispenser):
    def __init__(self, count): super().__init__(100, count)
class Note50(NoteDispenser):
    def __init__(self, count): super().__init__(50, count)
class Note10(NoteDispenser):
    def __init__(self, count): super().__init__(10, count)


class CashDispenser:
    def __init__(self, head: NoteDispenser) -> None:
        self._head = head
        self._lock = threading.Lock()

    def _inventory(self) -> Dict[int, int]:
        inv, node = {}, self._head
        while node:
            inv[node.value] = node.count
            node = node._next
        return inv

    def can_dispense(self, amount: int) -> bool:
        if amount % 10 != 0:
            return False
        with self._lock:
            return self._head.can_dispense(amount, self._inventory())

    def dispense(self, amount: int) -> Dict[int, int]:
        with self._lock:
            if not self._head.can_dispense(amount, self._inventory()):
                raise ValueError("cannot dispense amount")
            plan: Dict[int, int] = {}
            self._head.dispense(amount, plan)
            return plan


# ---------- State pattern: ATM session ----------
class ATMState(ABC):
    def insert_card(self, atm: "ATM", card: str) -> "ATMState":
        raise RuntimeError("invalid action in this state")
    def enter_pin(self, atm: "ATM", pin: str) -> "ATMState":
        raise RuntimeError("invalid action in this state")
    def withdraw(self, atm: "ATM", amount: int) -> "ATMState":
        raise RuntimeError("invalid action in this state")
    def eject_card(self, atm: "ATM") -> "ATMState":
        return IdleState()


class IdleState(ATMState):
    def insert_card(self, atm, card):
        atm.current_account = card
        return CardInsertedState()


class CardInsertedState(ATMState):
    def enter_pin(self, atm, pin):
        if atm.bank.authenticate(atm.current_account, pin):
            return PinEnteredState()
        atm.pin_attempts += 1
        if atm.pin_attempts >= 3:
            atm.current_account = None
            return IdleState()              # card retained
        return self


class PinEnteredState(ATMState):
    def withdraw(self, atm, amount):
        if not atm.dispenser.can_dispense(amount):
            return self                     # reject before debiting
        if not atm.bank.withdraw(atm.current_account, amount):
            return self                     # insufficient balance
        atm.last_dispensed = atm.dispenser.dispense(amount)
        return TransactionState()


class TransactionState(ATMState):
    def eject_card(self, atm):
        atm.current_account = None
        atm.pin_attempts = 0
        return IdleState()


class ATM:
    def __init__(self, bank: Bank, dispenser: CashDispenser) -> None:
        self.bank = bank
        self.dispenser = dispenser
        self.state: ATMState = IdleState()
        self.current_account: Optional[str] = None
        self.pin_attempts = 0
        self.last_dispensed: Dict[int, int] = {}

    def insert_card(self, card): self.state = self.state.insert_card(self, card)
    def enter_pin(self, pin):    self.state = self.state.enter_pin(self, pin)
    def withdraw(self, amount):  self.state = self.state.withdraw(self, amount)
    def eject_card(self):        self.state = self.state.eject_card(self)
```

### Code Walkthrough

- **`ATMState` base raises on every action**; each concrete state overrides only the legal ones. Calling `withdraw` in `IdleState` raises — illegal transitions impossible by construction.
- **`can_dispense` vs `dispense`** = dry run vs commit. `can_dispense` uses a snapshot inventory and mutates nothing; `dispense` runs only after the balance is confirmed and it's safe to decrement notes.
- **`Account.try_debit`** is the whole concurrency story in three lines: check-and-debit under the account lock. The double-spend interleaving can't happen because both threads serialize on that account's lock.
- **Per-account lock** (in `Account`, not `Bank` or `ATM`) → only contending on the *same* account.
- **Order in `PinEnteredState.withdraw`:** dispensable? → debit account (atomic) → dispense notes. If the debit fails, no notes leave. If dispense could fail, we already proved `can_dispense` first, so it won't.

### Senior Discussion

- **"Why not just booleans for state?"** `(card_inserted, pin_verified, in_transaction)` = 8 combos, only ~4 legal; every method guards with compound `if`s that drift out of sync. State pattern encodes exactly the legal states and transitions.
- **Where the lock goes** is the senior signal: **on the Account**, because that's where the "balance ≥ 0" invariant lives. Putting a lock in the ATM is wrong — two ATMs are two clients; the shared resource is the account.
- **Production reality:** the real atomic op is a DB `UPDATE accounts SET balance = balance - :amt WHERE id = :id AND balance >= :amt` (compare-and-swap). The `RLock` is the in-process model of that.
- **Transfer + deadlock:** locking two accounts requires a global ordering (e.g., by account_id) to avoid the classic A→B / B→A deadlock.
- **CoR restraint:** CoR is right *here* because handlers genuinely pass a remainder and the set is meant to be extensible. Don't reach for CoR when a simple loop suffices.

### Critique of your `atm.py`

What you did **well**:
- ✅ You reached for **Chain of Responsibility** for note dispensing — correct instinct, and the right pattern for this sub-problem.
- ✅ `NoteDispenser` ABC with `set_next_chain`, `can_dispense`, `dispense` is the right CoR shape.
- ✅ You wired the chain: `disp200 → disp100 → disp50`. Good.

What's **broken / weak**:
- ❌ **Every `can_dispense`/`dispense` is `pass`** — the chain has structure but no behavior. The actual algorithm (take `min(amount//value, count)`, pass remainder) is missing. This is the core logic; implement it (see solution).
- ❌ **Constructor bug:** `NoteDispenser200.__init__(self, num_notes, note_val)` ignores its args and hardcodes `super().__init__(20, 200)`. Same in `Note50`. So callers *think* they set counts but can't. Either honor the args or don't accept them.
- ❌ **No two-phase (dry-run) dispensing** → you can't guarantee all-or-nothing. You'll dispense partial cash then discover you can't complete the amount.
- ❌ **No State pattern, no ATM session, no Account/Bank** — the whole session lifecycle and the money-source-of-truth are absent. The prompt's centerpiece (State + the two-ATMs concurrency question) isn't modeled.
- ❌ **No concurrency handling** — no account lock, so the double-spend race is wide open.
- ❌ **`print_notes` as the only observable behavior** — replace with a real dispense that returns a `{denom: count}` plan.
- ❌ Naming: `set_next_chain` is fine, but denominations should be data-driven (a list of `(value, count)`) rather than a class per note if you want easy extensibility — though a class-per-handler is acceptable CoR style.

Refactor target: implement the CoR algorithm, fix the constructors, add the dry-run phase, then build the `ATMState` hierarchy + `Account.try_debit` with a per-account lock, and wire `ATM → Bank → Account`.

### Refactoring Exercise

1. **Implement the CoR bodies** (`can_dispense`, `dispense`) and fix the constructor bug so counts are honored.
2. **Add the dry-run/commit two-phase** and prove all-or-nothing with a test where the amount is unsatisfiable.
3. **Build the State machine** (`Idle→CardInserted→PinEntered→Transaction`) and add a test that calling `withdraw` before `enter_pin` raises.
4. **Add `Account.try_debit` + per-account lock**; write a concurrent test with two ATMs hitting one account and assert the balance never goes negative and total dispensed ≤ initial balance.
5. **Add transfer** with ordered two-account locking; write a test that concurrent A→B and B→A transfers never deadlock.

### Interview Questions

1. Why State pattern over boolean flags? How many illegal combos does the flag model allow?
2. Why Chain of Responsibility for dispensing? What change does it make cheap?
3. Design all-or-nothing dispensing. Why two phases?
4. Two ATMs, one account — show the race. Which object owns the invariant? Where's the lock?
5. Why per-account and not global locking? What's the cost?
6. Trace dispensing ₹3,760 with limited ₹200 inventory.
7. Should the ATM know Bank concretely or via interface? Testing impact?
8. Add transfer between accounts — how do you avoid deadlock?

</details>
