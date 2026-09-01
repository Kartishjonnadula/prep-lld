# DAY 19 — Vending Machine (Full LLD Problem)

> Week 3 · Phase 3 (Patterns) · Prereq: Day 18 (State) · Est. 90 min

---

## 1. Learning Objective

Design a **vending machine** end-to-end using the full LLD pipeline. This is the canonical
State-pattern application. You'll clarify vague requirements, model entities, produce a
state diagram + class diagram + sequence diagram, implement in Python, and discuss
concurrency and trade-offs.

The interviewer's real question: *"Can you model a stateful, event-driven system cleanly
without an if/elif swamp?"*

---

## 2. Mental Model

A vending machine is a **finite state machine with money and inventory.** The user drives
it through events (insert coin, select product, dispense), and the machine's response to
each event depends entirely on which state it's in.

**Analogy — an ATM, or any kiosk.** The physical buttons are always there, but pressing
"dispense" does nothing until you've paid, and inserting money does nothing if the item is
sold out. The machine's *mode* gates what each action does.

> Core tension: the same user actions (`insert_coin`, `select_product`, `dispense`) must
> behave completely differently depending on state — the exact shape State solves.

---

## 3. Why This Matters in Senior Interviews

Vending machine is a top-5 LLD question. It tests:

- **State modeling** — Idle, HasMoney, Dispensing, OutOfStock, and their transitions.
- **Money handling correctness** — change calculation, refunds, insufficient funds.
- **Inventory as a separate concern** — not tangled into the state machine.
- **Restraint** — you need State; you might use Strategy for change-making; you do *not*
  need a dozen patterns.

The failure mode is a giant `process(event)` method with nested `if state == ... and
action == ...`. The senior distributes behavior across state objects.

---

## 4. The Problem (Intentionally Vague)

> "Design a vending machine."

Clarify before designing.

---

## 5. Guided Reasoning — YOUR TURN

### 5a. Requirements Clarification

Answer these first:

1. What payment types — coins only, notes, cards? Multiple currencies?
2. Does it give change? What if it can't make exact change?
3. How many product slots? Fixed or configurable? Multiple items per slot?
4. What happens on selecting a sold-out item?
5. Can the user cancel and get a refund mid-transaction?
6. Is there an admin/maintenance mode (restock, collect cash)?
7. Concurrency — can two users interact at once? (Usually no — one physical machine.)

### 5b. Entities & Responsibilities

1. List every entity. For each, one line of responsibility.
2. Where does the *state* live — in the machine or in separate state objects?
3. Who owns inventory? Who owns the cash/coin balance?
4. Is change-making (which coins to return for $0.75) a candidate for Strategy?

### 5c. State Machine

1. Enumerate the states. What events cause each transition?
2. What happens to inserted money if the user cancels? If the item is out of stock?
3. Draw the state transition diagram before coding.

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Requirements (Clarified)

| # | Question | Decision |
|---|---|---|
| R1 | Payment | Coins only (5, 10, 25, 100 cents). Extensible to notes. |
| R2 | Change | Yes; if exact change impossible, reject and refund. |
| R3 | Slots | Configurable slots, each with product + quantity + price. |
| R4 | Sold out | Selecting sold-out item is rejected; money retained. |
| R5 | Cancel | Yes; full refund of inserted money. |
| R6 | Admin | Restock + collect cash via admin methods (out of the FSM). |
| R7 | Concurrency | Single-user physical machine; guard with a lock for safety. |

### Use Cases

1. **Insert money** — accumulate balance.
2. **Select product** — validate stock + funds; dispense or reject.
3. **Dispense** — release product, return change, reset to idle.
4. **Cancel** — refund inserted money, return to idle.
5. **Restock** (admin) — refill slots.
6. **Collect cash** (admin) — empty the coin box.

### Entities and Responsibilities

| Entity | Responsibility |
|---|---|
| `Coin` (Enum) | Denominations and their cent values |
| `Product` | Name + price (immutable value) |
| `Slot` | One product + quantity |
| `Inventory` | Manages slots; check stock, decrement |
| `CashBox` | Tracks coins held; make change; add/remove coins |
| `VendingState` | Interface: insert_coin, select, dispense, cancel (State) |
| `IdleState`, `HasMoneyState`, `DispensingState`, `OutOfStockState` | Concrete states |
| `VendingMachine` | Context: holds state, balance, inventory, cashbox |

### State Transition Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> HasMoney : insert_coin
    Idle --> OutOfStock : (all slots empty)
    HasMoney --> HasMoney : insert_coin
    HasMoney --> Dispensing : select_product (funds ok, in stock)
    HasMoney --> HasMoney : select_product (insufficient funds)
    HasMoney --> Idle : cancel (refund)
    Dispensing --> Idle : dispense complete (return change)
    Dispensing --> OutOfStock : (that was last item, all empty)
    OutOfStock --> Idle : restock (admin)
```

### Class Modeling

```mermaid
classDiagram
    class Coin {
        <<enum>>
        NICKEL = 5
        DIME = 10
        QUARTER = 25
        DOLLAR = 100
    }
    class Product {
        +name str
        +price int
    }
    class Slot {
        +product Product
        +quantity int
        +is_empty() bool
    }
    class Inventory {
        -slots dict
        +get_product(code) Product
        +has_stock(code) bool
        +dispense(code)
        +restock(code, product, qty)
        +all_empty() bool
    }
    class CashBox {
        -coins dict
        +add(coins)
        +can_make_change(amount) bool
        +make_change(amount) list~Coin~
    }
    class VendingState {
        <<interface>>
        +insert_coin(ctx, coin)
        +select_product(ctx, code)
        +dispense(ctx)
        +cancel(ctx)
    }
    class IdleState
    class HasMoneyState
    class DispensingState
    class OutOfStockState
    class VendingMachine {
        -state VendingState
        -balance int
        -selected_code str
        -inventory Inventory
        -cashbox CashBox
        +insert_coin(coin)
        +select_product(code)
        +cancel()
    }

    VendingState <|.. IdleState
    VendingState <|.. HasMoneyState
    VendingState <|.. DispensingState
    VendingState <|.. OutOfStockState
    VendingMachine --> VendingState
    VendingMachine *-- Inventory
    VendingMachine *-- CashBox
    Inventory *-- Slot
    Slot --> Product
```

### Interaction Modeling

```mermaid
sequenceDiagram
    participant User
    participant VM as VendingMachine
    participant Idle as IdleState
    participant Has as HasMoneyState
    participant Inv as Inventory
    participant Cash as CashBox

    User->>VM: insert_coin(QUARTER)
    VM->>Idle: insert_coin(vm, QUARTER)
    Idle->>VM: balance += 25; set_state(HasMoney)
    User->>VM: insert_coin(QUARTER)
    VM->>Has: insert_coin(vm, QUARTER)
    Has->>VM: balance += 25 (=50)
    User->>VM: select_product("A1")
    VM->>Has: select_product(vm, "A1")
    Has->>Inv: has_stock("A1")
    Inv-->>Has: true
    Has->>Has: price=50, balance=50 ok
    Has->>Cash: can_make_change(0)
    Cash-->>Has: true
    Has->>Inv: dispense("A1")
    Has->>VM: return product + change; set_state(Idle)
    VM-->>User: product, change=[]
```

### Design Decisions

- **State pattern for the machine.** Idle/HasMoney/Dispensing/OutOfStock each own their
  reactions to the four events. No `if state ==` ladder.
- **Inventory and CashBox are separate collaborators**, not tangled into states. SRP:
  states orchestrate; inventory tracks stock; cashbox tracks money and makes change.
- **Balance lives in the context**, not the state, because it must persist across
  transitions (Idle→HasMoney→Dispensing).
- **Change-making could be a Strategy** (greedy vs. exact-optimal). We use greedy in
  `CashBox` but note the seam.
- **Admin operations bypass the FSM** — restock and collect are not user events.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
import threading


class Coin(Enum):
    NICKEL = 5
    DIME = 10
    QUARTER = 25
    DOLLAR = 100


class VendingError(Exception):
    pass


@dataclass(frozen=True)
class Product:
    name: str
    price: int  # cents


@dataclass
class Slot:
    product: Product
    quantity: int

    def is_empty(self) -> bool:
        return self.quantity <= 0


class Inventory:
    def __init__(self) -> None:
        self._slots: dict[str, Slot] = {}

    def add_slot(self, code: str, product: Product, quantity: int) -> None:
        self._slots[code] = Slot(product, quantity)

    def get_product(self, code: str) -> Product:
        if code not in self._slots:
            raise VendingError(f"Invalid code: {code}")
        return self._slots[code].product

    def has_stock(self, code: str) -> bool:
        return code in self._slots and not self._slots[code].is_empty()

    def dispense(self, code: str) -> Product:
        if not self.has_stock(code):
            raise VendingError(f"Out of stock: {code}")
        slot = self._slots[code]
        slot.quantity -= 1
        return slot.product

    def restock(self, code: str, product: Product, quantity: int) -> None:
        self._slots[code] = Slot(product, quantity)

    def all_empty(self) -> bool:
        return all(s.is_empty() for s in self._slots.values())


class CashBox:
    def __init__(self) -> None:
        self._coins: dict[Coin, int] = {c: 0 for c in Coin}

    def add(self, coin: Coin, count: int = 1) -> None:
        self._coins[coin] += count

    def can_make_change(self, amount: int) -> bool:
        return self._greedy(amount) is not None

    def make_change(self, amount: int) -> list[Coin]:
        change = self._greedy(amount)
        if change is None:
            raise VendingError("Cannot make exact change")
        for c in change:
            self._coins[c] -= 1
        return change

    def _greedy(self, amount: int) -> list[Coin] | None:
        remaining = amount
        result: list[Coin] = []
        avail = dict(self._coins)
        for coin in sorted(Coin, key=lambda c: c.value, reverse=True):
            while remaining >= coin.value and avail[coin] > 0:
                remaining -= coin.value
                avail[coin] -= 1
                result.append(coin)
        return result if remaining == 0 else None

    def collect(self) -> dict[Coin, int]:
        collected = dict(self._coins)
        self._coins = {c: 0 for c in Coin}
        return collected


# ---- State interface ----

class VendingState(ABC):
    @abstractmethod
    def insert_coin(self, ctx: VendingMachine, coin: Coin) -> None: ...
    @abstractmethod
    def select_product(self, ctx: VendingMachine, code: str) -> None: ...
    @abstractmethod
    def dispense(self, ctx: VendingMachine) -> Product | None: ...
    @abstractmethod
    def cancel(self, ctx: VendingMachine) -> list[Coin]: ...
    @property
    @abstractmethod
    def name(self) -> str: ...


class IdleState(VendingState):
    name = "IDLE"

    def insert_coin(self, ctx: VendingMachine, coin: Coin) -> None:
        ctx.balance += coin.value
        ctx.cashbox.add(coin)
        ctx.set_state(HasMoneyState())

    def select_product(self, ctx: VendingMachine, code: str) -> None:
        raise VendingError("Insert money first")

    def dispense(self, ctx: VendingMachine) -> Product | None:
        raise VendingError("Nothing selected")

    def cancel(self, ctx: VendingMachine) -> list[Coin]:
        return []


class HasMoneyState(VendingState):
    name = "HAS_MONEY"

    def insert_coin(self, ctx: VendingMachine, coin: Coin) -> None:
        ctx.balance += coin.value
        ctx.cashbox.add(coin)

    def select_product(self, ctx: VendingMachine, code: str) -> None:
        if not ctx.inventory.has_stock(code):
            raise VendingError(f"Out of stock: {code}")
        product = ctx.inventory.get_product(code)
        if ctx.balance < product.price:
            raise VendingError(
                f"Insufficient funds: need {product.price}, have {ctx.balance}"
            )
        change_due = ctx.balance - product.price
        if change_due > 0 and not ctx.cashbox.can_make_change(change_due):
            raise VendingError("Cannot make change; please use exact amount or cancel")
        ctx.selected_code = code
        ctx.set_state(DispensingState())

    def dispense(self, ctx: VendingMachine) -> Product | None:
        raise VendingError("Select a product first")

    def cancel(self, ctx: VendingMachine) -> list[Coin]:
        refund = ctx.balance
        ctx.balance = 0
        ctx.set_state(IdleState())
        # In a real machine, refund is dispensed physically; simplified here.
        return [Coin.QUARTER] * (refund // 25)  # illustrative


class DispensingState(VendingState):
    name = "DISPENSING"

    def insert_coin(self, ctx: VendingMachine, coin: Coin) -> None:
        raise VendingError("Please wait, dispensing")

    def select_product(self, ctx: VendingMachine, code: str) -> None:
        raise VendingError("Please wait, dispensing")

    def dispense(self, ctx: VendingMachine) -> Product | None:
        product = ctx.inventory.dispense(ctx.selected_code)
        change_due = ctx.balance - product.price
        ctx.last_change = ctx.cashbox.make_change(change_due) if change_due else []
        ctx.balance = 0
        ctx.selected_code = None
        if ctx.inventory.all_empty():
            ctx.set_state(OutOfStockState())
        else:
            ctx.set_state(IdleState())
        return product

    def cancel(self, ctx: VendingMachine) -> list[Coin]:
        raise VendingError("Cannot cancel while dispensing")


class OutOfStockState(VendingState):
    name = "OUT_OF_STOCK"

    def insert_coin(self, ctx: VendingMachine, coin: Coin) -> None:
        raise VendingError("Machine is out of stock")

    def select_product(self, ctx: VendingMachine, code: str) -> None:
        raise VendingError("Machine is out of stock")

    def dispense(self, ctx: VendingMachine) -> Product | None:
        raise VendingError("Machine is out of stock")

    def cancel(self, ctx: VendingMachine) -> list[Coin]:
        return []


# ---- Context ----

class VendingMachine:
    def __init__(self) -> None:
        self.inventory = Inventory()
        self.cashbox = CashBox()
        self.balance = 0
        self.selected_code: str | None = None
        self.last_change: list[Coin] = []
        self._state: VendingState = IdleState()
        self._lock = threading.RLock()

    def set_state(self, state: VendingState) -> None:
        self._state = state

    @property
    def status(self) -> str:
        return self._state.name

    def insert_coin(self, coin: Coin) -> None:
        with self._lock:
            self._state.insert_coin(self, coin)

    def select_product(self, code: str) -> None:
        with self._lock:
            self._state.select_product(self, code)

    def dispense(self) -> Product | None:
        with self._lock:
            return self._state.dispense(self)

    def cancel(self) -> list[Coin]:
        with self._lock:
            return self._state.cancel(self)

    # ---- Admin (outside the FSM) ----
    def restock(self, code: str, product: Product, quantity: int) -> None:
        with self._lock:
            self.inventory.restock(code, product, quantity)
            if isinstance(self._state, OutOfStockState):
                self.set_state(IdleState())


# ---- Demo ----

if __name__ == "__main__":
    vm = VendingMachine()
    vm.inventory.add_slot("A1", Product("Cola", 50), 2)
    # seed cashbox so change is possible
    for _ in range(10):
        vm.cashbox.add(Coin.QUARTER)

    print(vm.status)                    # IDLE
    vm.insert_coin(Coin.QUARTER)        # -> HAS_MONEY
    vm.insert_coin(Coin.QUARTER)        # balance 50
    vm.select_product("A1")             # -> DISPENSING
    product = vm.dispense()             # dispense + change
    print(f"Dispensed: {product.name}, change: {vm.last_change}")
    print(vm.status)                    # IDLE
```

### Code Walkthrough

- **Four state classes** each implement all four events. Illegal events raise
  `VendingError` — no state silently misbehaves.
- **`select_product` in `HasMoneyState`** does the heavy validation: stock, funds, *and*
  whether change is even possible (a subtle real-world constraint). Only then does it
  transition to `DispensingState`.
- **`DispensingState.dispense`** is the only place inventory is decremented and change is
  made — the transaction commit point. It then decides Idle vs OutOfStock.
- **`VendingMachine` is the context**: it holds cross-state data (balance, selected code)
  and delegates each event to the current state. The `RLock` guards against concurrent
  access.
- **Admin `restock`** lives outside the FSM and can rescue the machine from
  `OutOfStockState`.

### Concurrency

A physical machine is single-user, but the code may run on a server or handle a
maintenance thread restocking while a user transacts. The `RLock` on every public method
ensures atomic transitions — you can't have coin insertion interleave with dispensing.
`RLock` (reentrant) is chosen so that if a public method calls another public method, it
won't deadlock on itself.

### Trade-offs

- **State pattern vs. transition table:** With 4 states × 4 events = 16 cells, the table
  would be compact, but the *behavior* per cell (validation, change-making, side effects)
  is rich — so state objects win here. This is exactly the "states carry behavior" case
  from Day 18.
- **Greedy change vs. optimal:** Greedy fails for pathological denomination sets. For
  standard coins it's fine; the `_greedy` method is a Strategy seam if you need DP-based
  optimal change.
- **Balance in context vs. state:** Keeping balance in the context couples all states to
  it, but the alternative (passing balance between states) is worse. Acceptable trade-off.

### Refactoring Exercise

1. Extract change-making into a `ChangeStrategy` `Protocol` with `GreedyChange` and
   `OptimalChange` (DP) implementations. Inject into `CashBox`.
2. Add a `MaintenanceState` (admin key inserted) that blocks all user events and enables
   restock/collect. Wire the transitions.
3. Add note support (`Coin` → `Money` with notes). What changes? What doesn't?
4. Write tests: exact-change purchase, over-payment with change, insufficient funds,
   sold-out selection, cancel with refund, buy last item → OutOfStock.

### Interview Questions

1. "Why State pattern here rather than a big `process(event)` method?"
2. "Where do you check whether the machine can make change, and why there?"
3. "What's the transaction commit point? What must be atomic?"
4. "How do you handle the machine running out of change (not stock)?"
5. "Is the vending machine single-threaded? Where would concurrency bugs arise?"
6. "How would you add a card reader without rewriting the state machine?"
7. "Balance lives in the context, not the states. Defend that choice."

</details>
