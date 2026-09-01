# Day 40 — Splitwise: Design Phase

> Week 6 · Advanced Domains
> Design-only day. We run the front half of the pipeline: requirements → entities → diagrams. The two senior hooks: **Strategy** for split types (Equal/Exact/Percentage) and the **debt-simplification** algorithm (minimize the number of settle-up transactions). Implementation is Day 41.

---

## Learning Objective

By the end you can:

- Clarify a vague "design Splitwise" prompt into precise requirements.
- Model `User`, `Group`, `Expense`, `Split`, `Balance`, `Transaction` with clean boundaries.
- Justify **Strategy** for split computation (Equal / Exact / Percentage) instead of a `type` enum + `if/else`.
- Explain the **balance sheet** as a directed graph of who-owes-whom and how expenses mutate it.
- Understand the **debt-simplification** problem: reduce the settlement graph to the minimum number of transactions.
- Draw a class diagram and expense-splitting sequence diagram.

---

## Mental Model

Splitwise is a **ledger that maintains a net-balance graph**.

- Every `Expense` is: one payer put down `amount`, and a set of participants each *owe* a share. The shares are computed by a **split policy** (equal, exact amounts, percentages).
- The system's state is a **balance graph**: a directed weighted edge `A → B: $x` means "A owes B $x." Adding an expense mutates edges; settling up removes/reduces them.
- Two representations of balance: **pairwise** (A owes B, B owes C, ...) or **net per user** (A: −30, B: +50, C: −20 where sum = 0). Net balances drive **simplification** — you don't need to preserve who-paid-for-what to settle debts optimally.
- **Debt simplification** = given net balances, produce the fewest transfers that zero everyone out. It's a min-cash-flow problem (NP-hard optimally, but a greedy heuristic is what real Splitwise uses and what interviewers want).

**One line:** expenses feed a split policy that mutates a net-balance graph; settlement is min-transaction cash flow over that graph.

---

## Why This Matters

- Splitwise is a **top LLD prompt** and the canonical **Strategy** showcase — split types are a textbook "same operation, varying algorithm" that *justifies* the pattern (vs. teaching Strategy in the abstract).
- The **balance graph + net balances** modeling separates candidates who think in entities from those who think in **invariants** (sum of net balances is always 0).
- **Debt simplification** injects a real algorithm into an OOD problem — the two-in-one signal interviewers prize. Getting "greedy min-cash-flow, not provably optimal" right shows maturity.
- Concurrency (two expenses added to a group at once) revisits the shared-mutable-state theme, tying Week 6 together.

---

## Concept

### Step 1 — Requirements clarification

Functional:
- Users; **groups** of users (trip, apartment). Non-group ("friend") expenses too.
- Add an **expense**: payer, total amount, participants, **split type** (equal / exact / percentage).
- View **balances**: "you owe X", "Y owes you", per-group and overall.
- **Settle up**: record a payment that reduces a balance.
- **Simplify debts**: minimize the number of transfers to settle a group.
- Multiple payers? (Advanced — one payer for the core; mention multi-payer.)

Non-functional:
- **Balances always consistent** — sum of net balances = 0 (money is conserved). Hard invariant.
- **No lost updates** under concurrent expense additions.
- **Extensible** split types (add "shares"/"adjustment" without touching existing code).
- Auditability — keep the expense history, not just net balances.

Scope we'll assume: users + groups, single payer per expense, three split strategies, per-group balance sheet, settle-up, greedy debt simplification, single-process concurrency.

### Step 2 — Use cases

- Alice pays $90 dinner, split **equally** among Alice/Bob/Carol → Bob owes Alice 30, Carol owes Alice 30.
- Bob pays $50, split **exact** (Bob $20, Carol $30) → net balances update.
- Group asks to **simplify**: instead of 4 scattered debts, output the minimum transfers.
- Carol **settles up** $30 to Alice → edge reduced/removed.

### Step 3 — Entities & responsibilities

| Entity | Responsibility |
|---|---|
| `User` | Identity (id, name, email). |
| `Group` | A set of users + its own `BalanceSheet` + expense history. |
| `Expense` | Payer, total amount, participants, a `SplitStrategy`, timestamp. |
| `Split` | One participant's owed share of an expense (`user`, `amount`). |
| `SplitStrategy` | Computes `list[Split]` from (amount, participants, params). Strategy. |
| `BalanceSheet` | The net-balance graph; `apply(expense)`, `settle(from,to,amt)`, `net_balances()`, `who_owes_whom()`. |
| `Transaction` | A settle-up record (from, to, amount, timestamp). |
| `DebtSimplifier` | Given net balances, return the minimal set of `Transaction`s to settle. |
| `ExpenseService` | Orchestrates: build splits → apply to balance sheet (concurrency guard here). |

### Step 4 — Relationships

- `Group` **1—\*** `User` (membership); `Group` **1—1** `BalanceSheet`; `Group` **1—\*** `Expense` (history).
- `Expense` **\*—1** payer `User`; `Expense` **1—\*** `Split`; `Expense` **1—1** `SplitStrategy`.
- `Split` **\*—1** `User`.
- `BalanceSheet` holds the graph; `DebtSimplifier` reads net balances and emits `Transaction`s.

### Step 5 — Split strategies (why Strategy, not an enum)

Three algorithms share a signature but differ in computation:
- **EqualSplit:** `amount / n` each; handle the remainder cents (assign leftover to the payer or first participants — don't lose a penny).
- **ExactSplit:** caller gives each participant's exact amount; **validate** they sum to the total.
- **PercentageSplit:** caller gives percentages; **validate** they sum to 100; share = `amount × pct/100`.

Each is a `SplitStrategy.compute(amount, participants, params) -> list[Split]`. Adding **SharesSplit** ("2 shares for Bob, 1 for Carol") is a new class — zero edits elsewhere (Open/Closed). A `type` enum + `if/elif` would force editing the splitter every time a split type is added, and would tangle three unrelated validation rules into one method.

### Step 6 — The balance graph & the conservation invariant

- Represent as **net balance per user**: `dict[user, Decimal]`, positive = owed to them, negative = they owe. **Invariant: `sum(values) == 0`** after every operation (money is conserved). This is the assertion that catches most bugs.
- Applying an expense: payer's net `+= (amount − payer_own_share)`; each other participant's net `−= their_share`. (Equivalently, payer `+= amount`, everyone including payer `−= their_share`.)
- Pairwise "who owes whom" is derived from nets when needed; storing nets is simpler and is exactly what simplification consumes.

### Step 7 — Debt simplification (minimize transactions)

Given net balances summing to 0:
- Split into **creditors** (net > 0) and **debtors** (net < 0).
- **Greedy:** repeatedly match the largest debtor with the largest creditor, transfer `min(|debtor|, creditor)`, reduce both, drop whoever hits 0. Each transfer zeroes at least one party → at most `n−1` transactions.
- This is a **heuristic**, not provably minimal (true minimum is NP-hard — subset-sum flavored). Real Splitwise uses this greedy approach; state that trade-off explicitly.

Result: from N tangled pairwise debts to ≤ N−1 clean transfers.

---

## Guided Reasoning

Answer before opening the solution.

1. Why is split-type a **Strategy** and not an `enum` + `if/elif`? Name a concrete new split type and show the diff (one new class vs. editing a method).
2. State the balance-sheet invariant that must hold after *every* expense and settlement. Why is it your best test assertion?
3. Alice pays $90 split equally among 3. Write the exact net-balance changes for Alice/Bob/Carol.
4. $100 split equally among 3 → $33.33 each leaves a penny. How do you avoid losing/creating money? Whose problem is the remainder?
5. For ExactSplit and PercentageSplit, what validation must run before mutating any balance, and what happens if it fails?
6. Describe the greedy debt-simplification algorithm. Why does each transfer zero at least one person, giving ≤ n−1 transfers?
7. Is the greedy result provably minimal? If not, what's the honest thing to say in an interview?
8. Two expenses are added to the same group concurrently. Where's the lost-update risk, and what's the concurrency boundary? (Design it; implement in Day 41.)

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class User {
        +str user_id
        +str name
        +str email
    }
    class Group {
        +str group_id
        +str name
        +List~User~ members
        +BalanceSheet balance_sheet
        +List~Expense~ expenses
    }
    class Expense {
        +str expense_id
        +User payer
        +Decimal amount
        +List~User~ participants
        +SplitStrategy strategy
        +datetime created_at
        +splits() List~Split~
    }
    class Split {
        +User user
        +Decimal amount
    }
    class SplitStrategy {
        <<interface>>
        +compute(amount, participants, params) List~Split~
    }
    class EqualSplit
    class ExactSplit
    class PercentageSplit
    class BalanceSheet {
        -Dict~str,Decimal~ _net
        -Lock _lock
        +apply(expense) void
        +settle(frm, to, amount) Transaction
        +net_balances() Dict
        +who_owes_whom() List
    }
    class Transaction {
        +User frm
        +User to
        +Decimal amount
        +datetime at
    }
    class DebtSimplifier {
        +simplify(net_balances) List~Transaction~
    }
    class ExpenseService {
        +add_expense(group, payer, amount, participants, strategy, params) Expense
        +settle_up(group, frm, to, amount) Transaction
        +simplify(group) List~Transaction~
    }

    Group "1" *-- "*" User
    Group "1" *-- "1" BalanceSheet
    Group "1" o-- "*" Expense
    Expense "*" --> "1" User : payer
    Expense "1" *-- "*" Split
    Expense --> SplitStrategy
    SplitStrategy <|.. EqualSplit
    SplitStrategy <|.. ExactSplit
    SplitStrategy <|.. PercentageSplit
    Split --> User
    BalanceSheet ..> Transaction
    DebtSimplifier ..> Transaction
    ExpenseService --> Group
    ExpenseService --> DebtSimplifier
```

### Interaction Modeling (Mermaid sequence) — add expense

```mermaid
sequenceDiagram
    actor Alice
    participant ES as ExpenseService
    participant Strat as SplitStrategy (Equal)
    participant BS as BalanceSheet (Lock)

    Alice->>ES: add_expense(group, Alice, $90, [Alice,Bob,Carol], Equal)
    ES->>Strat: compute($90, [A,B,C])
    Strat-->>ES: [A:$30, B:$30, C:$30]
    ES->>BS: apply(expense)
    activate BS
    Note over BS: acquire lock
    BS->>BS: net[A] += 90 - 30 = +60
    BS->>BS: net[B] -= 30 ; net[C] -= 30
    BS->>BS: assert sum(net) == 0
    Note over BS: release lock
    deactivate BS
    BS-->>ES: ok
    ES-->>Alice: Expense recorded (B owes A 30, C owes A 30)
```

### Interaction Modeling (Mermaid sequence) — simplify

```mermaid
sequenceDiagram
    actor User
    participant ES as ExpenseService
    participant BS as BalanceSheet
    participant DS as DebtSimplifier

    User->>ES: simplify(group)
    ES->>BS: net_balances()
    BS-->>ES: {A:+60, B:-30, C:-20, D:-10}
    ES->>DS: simplify({A:+60, B:-30, C:-20, D:-10})
    DS->>DS: greedy match largest debtor <-> largest creditor
    DS-->>ES: [B->A 30, C->A 20, D->A 10]  (3 transfers, was 3 debts here)
    ES-->>User: minimal settlement plan
```

### Design Decisions

1. **Strategy for splits.** Three genuinely different algorithms + validations behind one interface. New split types are new classes (Open/Closed). This is the *justified* Strategy — the reason Splitwise is the pattern's poster child.
2. **Net-balance representation** (`dict[user, Decimal]`) over pairwise storage. Simpler state, direct input to simplification, and the `sum == 0` invariant is trivially checkable.
3. **`Decimal` for money**, never float. Cent-accurate; remainder handled explicitly in `EqualSplit`.
4. **`BalanceSheet` owns mutation + the lock.** Every balance change funnels through `apply`/`settle` — one place to enforce the invariant and one place to guard concurrency (Day 41).
5. **`DebtSimplifier` is a pure function** of net balances — no side effects, trivially testable, swappable heuristic.
6. **Keep expense history** (`Group.expenses`) separate from net balances for audit; balances are a derived, cached projection.

### Python Implementation (design skeleton — full logic + concurrency in Day 41)

```python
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
```

### Code Walkthrough

- `Split` and `User` are `frozen` value objects — hashable, comparable, safe as dict keys.
- `EqualSplit` quantizes to cents and assigns the remainder to the first participant, so `sum(splits) == amount` exactly (Reasoning Q4 — no penny lost).
- `ExactSplit`/`PercentageSplit` **validate before returning** — an invalid expense never reaches the balance sheet (Reasoning Q5). Validation lives with the strategy that owns the rule, not smeared across a splitter.
- `Expense.splits()` delegates to its injected strategy — the expense doesn't know *how* it's split, only *that* it can be. That's the DI + Strategy seam.
- Money is `Decimal` throughout. `BalanceSheet.apply` (Day 41) will do: `net[payer] += amount`; for each split `net[split.user] -= split.amount`; then `assert sum(net.values()) == 0`.

### Senior Discussion

- **Why not a `split_type` enum?** Because each type has different *inputs* (equal: none; exact: amounts; percentage: pcts) and different *validation*. An enum forces a fat method with three input shapes and three validations tangled together — the exact code that breaks Open/Closed. Strategy gives each its own class, inputs, and tests.
- **Pairwise vs net balances:** net loses "who paid for what" but that history lives in `Group.expenses`. For *settling*, net is sufficient and optimal to simplify. Storing pairwise debts (A→B, B→C) makes simplification harder and risks inconsistency. Choose net + audit log.
- **Simplification is a heuristic:** the true minimum-transactions problem is NP-hard (reduces to set-partition). Greedy largest-debtor/creditor gives ≤ n−1 transfers, which is what Splitwise ships. Say "greedy, near-optimal, ≤ n−1" — claiming provable optimality is a red flag.
- **The invariant is the test:** after any op, `sum(net) == 0`. Property-test it against random expense sequences; it catches remainder bugs, float creep, and apply-order bugs instantly.

### Refactoring Exercise (design-level; code in Day 41)

1. Sketch `SharesSplit` ("Bob 2 shares, Carol 1 share of $90 → 60/30"). Confirm it's a new class with zero edits to existing strategies.
2. Sketch **multi-payer** support (two people paid parts of one bill). What changes in `Expense` and `apply`? Does the invariant still hold?
3. Decide where remainder-cent policy lives (payer vs first participant vs round-robin). Argue one.
4. Define the exact signature of `DebtSimplifier.simplify(net) -> list[Transaction]` and its post-condition (applying all returned transfers zeroes every net balance).

### Interview Questions

1. Why Strategy for split types? Show the one-class diff for adding a new type vs. editing an enum branch.
2. What invariant holds after every expense/settlement, and why is it your best test?
3. $100 equally among 3 — how do you avoid losing a cent, and whose share absorbs it?
4. Compare net-balance vs pairwise-debt storage. Which do you pick and why?
5. Explain greedy debt simplification and its ≤ n−1 bound.
6. Is minimal-transactions optimal with greedy? What's the honest characterization?
7. Where do exact/percentage validations live, and what happens on failure?
8. Two concurrent expenses on one group — where's the lost update, and what's your concurrency boundary?

</details>
