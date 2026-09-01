# Day 10 — SOLID: Dependency Inversion Principle (DIP) + Dependency Injection

> Week 2 · Day 10 · Estimated 60–90 min
> Prereq: Days 08–09. This is the principle that ties the whole SOLID story together and makes your code *testable*.

---

## Learning Objective

By the end of this lesson you will be able to:

- State the Dependency Inversion Principle and explain what is being *inverted*.
- Distinguish **DIP** (a design principle about direction of dependencies) from **DI** (dependency injection, a technique) from **IoC** (inversion of control, the broader pattern).
- Refactor a class that `new`s its own collaborators into one that receives abstractions via **constructor injection**.
- Explain, concretely, why DIP makes code testable (no more monkeypatching a real database).
- Know when a DI container/framework is justified and when it's overkill (usually overkill).

---

## Mental Model

> **High-level policy should not be a hostage to low-level detail. Both should meet in the middle at an abstraction — a plug-and-socket interface that neither side owns exclusively.**

Picture a lamp and a wall socket. The lamp (high-level: "provide light") does not solder itself directly to the copper in the wall (low-level: "230V AC mains"). Both depend on the *socket standard* — an abstraction. You can swap the lamp for a phone charger, or rewire the house from mains to solar, and neither cares, because both were built against the socket, not against each other.

DIP is: **stop wiring your business logic directly to a specific database / HTTP client / file system. Wire both to an interface.** The "inversion" is that the low-level module (MySQL) now depends on an interface *owned by the high-level policy*, reversing the traditional top-down dependency arrow.

---

## Why This Matters

**In interviews.** DIP is the difference between "I'd use a database" and "I'd depend on a `Repository` abstraction and inject a concrete implementation." The second answer unlocks everything interviewers probe next: "How do you test this without a real DB?" "How do you support Postgres *and* DynamoDB?" "How do you add caching?" All of these are trivial *if and only if* you inverted the dependency. A candidate who hardcodes `MySQLDatabase()` inside `OrderService` has painted themselves into a corner they'll spend the rest of the interview apologizing for.

**In real systems.** Direct dependencies on concretes are the #1 reason code is untestable. If `OrderService.__init__` does `self.db = MySQLDatabase("prod-host")`, then *every* unit test of order logic needs a running MySQL — slow, flaky, and coupled to infra. DIP lets you inject an in-memory fake in tests and the real thing in production, with identical business code.

**For extensibility (OCP payoff).** DIP is *how you actually achieve* the Open/Closed Principle. Want to switch storage engines, add a read-through cache, or route to a different backend per tenant? If everything depends on a `Repository` interface, you add a new implementation and change *one wiring line*. If everything `new`s MySQL, you edit every call site.

---

## Concept

### 1. The statement (two clauses)

Robert Martin:

> **(a)** *High-level modules should not depend on low-level modules. Both should depend on abstractions.*
> **(b)** *Abstractions should not depend on details. Details should depend on abstractions.*

- **High-level module** = policy, business logic (e.g., `OrderService`: "place an order, charge the customer, save it").
- **Low-level module** = mechanism, detail (e.g., `MySQLDatabase`, `StripeClient`, `SmtpMailer`).
- **Abstraction** = an interface capturing *what* the high level needs, expressed in the high level's vocabulary (`OrderRepository.save(order)`, not `MySQLDatabase.execute(sql)`).

### 2. What is being *inverted*?

The **direction of the source-code dependency**, relative to the naive design.

Naive (dependency points from policy → detail):

```
OrderService  ───depends on───▶  MySQLDatabase
(high-level)                     (low-level)
```

Inverted (both point at the abstraction; the arrow from detail now points *up*):

```
OrderService  ───▶  OrderRepository  ◀───  MySQLOrderRepository
(high-level)        (abstraction,          (low-level detail
                     owned by policy)        depends on abstraction)
```

Note *who owns the interface*: the **high-level policy** defines `OrderRepository` in terms of *its* needs. The low-level MySQL code implements it. The abstraction belongs to the client, not the provider — this is the crux and what people miss.

### 3. DIP vs DI vs IoC — don't conflate them

| Term | What it is | Example |
|---|---|---|
| **DIP** | A *principle*: depend on abstractions, invert the direction. | "OrderService depends on `OrderRepository`, not `MySQLDatabase`." |
| **DI (Dependency Injection)** | A *technique* to supply dependencies from outside rather than creating them inside. | `OrderService(repo)` — repo passed in. |
| **IoC (Inversion of Control)** | The broad *pattern* where a framework/caller controls flow & wiring, not your code. | A web framework instantiates your handler and hands it deps. |

DI is the usual *mechanism* by which you *achieve* DIP. You can honor DIP without a DI framework — plain constructor arguments are DI. You do **not** need a container.

### 4. Forms of injection

- **Constructor injection** (preferred): dependencies passed to `__init__`, stored as fields. Object is always in a valid, fully-wired state. Immutable-ish. This is the default.
- **Setter/property injection**: `service.repo = repo` after construction. Use only for genuinely optional deps; risks half-constructed objects.
- **Method injection**: pass the dependency to the specific method that needs it. Use when the dependency varies per call.

Prefer constructor injection unless you have a specific reason.

### 5. Where does the wiring happen?

Someone must still `new` the concrete `MySQLOrderRepository` and hand it to `OrderService`. That happens at the **composition root** — the single outermost place (main, app factory, DI container config) where the object graph is assembled. Business code stays free of concrete constructors; all the `new`ing is concentrated at the edge.

### 6. The Python angle

Python's dynamic nature lets people "cheat" DIP with monkeypatching (`unittest.mock.patch("module.MySQLDatabase")`). It works, but it's fragile: tests couple to import paths, break on refactors, and hide the real design smell. **Proper DIP + injection makes monkeypatching unnecessary** — you just pass a fake. Use `Protocol` or `ABC` for the abstraction; use `dataclass` or a plain `__init__` for constructor injection.

---

## Guided Reasoning — answer these before opening the solution

Work in `exercises/day10_dip.md` or in chat.

**The exercise:** Here is the offending code.

```python
class MySQLDatabase:
    def __init__(self):
        self.conn = connect("mysql://prod-host:3306/orders")  # real connection!
    def insert_order(self, order: dict) -> int:
        # ... executes SQL, returns new id
        ...

class OrderService:
    def __init__(self):
        self.db = MySQLDatabase()          # ← hardcoded concrete, connects on init

    def place_order(self, customer_id: int, items: list) -> int:
        total = sum(i["price"] * i["qty"] for i in items)
        order = {"customer_id": customer_id, "items": items, "total": total}
        return self.db.insert_order(order)
```

1. **Enumerate the problems.** List everything wrong with `OrderService` from a DIP/testing/extensibility standpoint. There are at least five distinct issues.

2. **Try to test it — out loud.** Write (in words) how you'd unit-test `place_order`'s total-calculation logic *as written*. What do you have to do? Why is that bad?

3. **Design the abstraction.** What should the interface be called and what methods should it have? In *whose* vocabulary — MySQL's or the order domain's? Should it be `execute(sql)` or `save(order)`? Why does that choice matter?

4. **Invert.** Redraw the dependency arrows. Who owns the interface? Where does `MySQLDatabase` sit now? Draw the class diagram.

5. **Inject.** Rewrite `OrderService.__init__`. What's the parameter, what's its type, and what does the composition root look like?

6. **Now extend without modifying.** With the inverted design, how do you (a) add a Postgres backend, (b) add a read-through cache, (c) test order logic with zero infrastructure? Which existing code changes in each case?

7. **The trap question.** Is putting `Protocol`/`ABC` in front of your database *always* right? When is directly depending on a concrete class actually fine? (Hint: think about stable vs volatile dependencies.)

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling

Introduce `OrderRepository` — an abstraction owned by the domain, expressed in domain terms (`save(order) -> OrderId`). `OrderService` depends on it. Concrete adapters (`MySQLOrderRepository`, `InMemoryOrderRepository`) implement it and depend *on the abstraction*, not the other way around.

```mermaid
classDiagram
    class OrderService {
        -repo: OrderRepository
        +place_order(customer_id, items) OrderId
    }
    class OrderRepository {
        <<interface>>
        +save(order: Order) OrderId
        +get(order_id: OrderId) Order
    }
    class MySQLOrderRepository {
        +save(order) OrderId
        +get(order_id) Order
    }
    class InMemoryOrderRepository {
        +save(order) OrderId
        +get(order_id) Order
    }

    OrderService --> OrderRepository : depends on (abstraction)
    OrderRepository <|.. MySQLOrderRepository : implements
    OrderRepository <|.. InMemoryOrderRepository : implements
```

The arrows from the two repositories point *up* to the interface — that is the inversion. Before, `OrderService`'s arrow pointed *down* to `MySQLDatabase`.

### Interaction Modeling

Wiring happens once, at the composition root; business flow never touches a concrete constructor.

```mermaid
sequenceDiagram
    participant Main as Composition Root (main/app factory)
    participant Repo as MySQLOrderRepository
    participant Svc as OrderService

    Main->>Repo: MySQLOrderRepository(conn)
    Main->>Svc: OrderService(repo=Repo)
    Note over Main,Svc: wiring done ONCE at the edge

    participant Client
    Client->>Svc: place_order(cust, items)
    Svc->>Svc: compute total (pure logic)
    Svc->>Repo: save(order)
    Repo-->>Svc: order_id
    Svc-->>Client: order_id
```

### Design Decisions

**Answers to the guided questions.**

- **Q1 — the problems.** (1) *Hardcoded concrete* — `OrderService` is welded to MySQL; can't swap backends. (2) *Untestable* — can't test order logic without a live MySQL. (3) *Side effect in constructor* — `MySQLDatabase()` opens a real connection just to construct the service. (4) *Leaky abstraction / wrong vocabulary* — service knows about a DB at all; ideally it speaks "save an order." (5) *OCP violation* — adding Postgres or caching means editing `OrderService`. (6) *Hidden dependency* — you can't tell from the signature that this needs a DB; it's smuggled in. (7) *No seam for cross-cutting concerns* (retry, metrics, cache).

- **Q2 — testing as written.** You'd have to either stand up a real/dockerized MySQL (slow, flaky, infra-coupled) or monkeypatch `MySQLDatabase` via `mock.patch("orders.MySQLDatabase")` (fragile: couples the test to the import path, breaks on refactor, and doesn't test the real wiring). Both are bad. The total-calc logic is *pure* and should be testable in microseconds with zero infra — but the design forbids it.

- **Q3 — the abstraction.** Call it `OrderRepository` with domain methods `save(order) -> OrderId`, `get(order_id) -> Order`. Vocabulary must be the **domain's**, not MySQL's — `save(order)`, never `execute(sql)`. If the interface leaks SQL, you haven't inverted anything; you've just renamed MySQL. The whole point is that the high-level policy defines the contract in *its own* terms and the DB adapter translates.

- **Q4 — the inversion.** As diagrammed: `OrderService → OrderRepository ← MySQLOrderRepository`. The **domain owns** `OrderRepository`. `MySQLOrderRepository` lives in the infrastructure layer and depends *upward* on the abstraction.

- **Q5 — injection.** `def __init__(self, repo: OrderRepository): self._repo = repo`. Constructor injection. The composition root does `OrderService(MySQLOrderRepository(conn))`. Tests do `OrderService(InMemoryOrderRepository())`.

- **Q6 — extend without modifying.** (a) *Postgres:* write `PostgresOrderRepository(OrderRepository)`, change one wiring line. `OrderService` untouched. (b) *Cache:* write a `CachingOrderRepository(OrderRepository)` that wraps another `OrderRepository` (Decorator!) — `OrderService` untouched. (c) *Test:* inject `InMemoryOrderRepository`. In all three, `OrderService` (the high-level policy) does **not** change. That's OCP delivered by DIP.

- **Q7 — the trap.** No, not *always*. DIP pays off for **volatile** dependencies (things likely to change or that hurt tests: databases, network clients, clocks, randomness, external APIs). For **stable** dependencies (the standard library `math`, a pure value object, `datetime` used trivially) an interface adds indirection for no benefit — YAGNI. The rule: *invert dependencies on things that are volatile or that make testing hard; depend directly on things that are stable and pure.* A senior distinguishes these instead of interface-ifying everything.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import NewType

OrderId = NewType("OrderId", int)


@dataclass(frozen=True)
class Order:
    customer_id: int
    items: tuple[dict, ...]
    total: float


# --- Abstraction: owned by the DOMAIN, in domain vocabulary -----------------
class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order) -> OrderId: ...

    @abstractmethod
    def get(self, order_id: OrderId) -> Order: ...


# --- High-level policy: depends ONLY on the abstraction ---------------------
class OrderService:
    def __init__(self, repo: OrderRepository) -> None:   # constructor injection
        self._repo = repo

    def place_order(self, customer_id: int, items: list[dict]) -> OrderId:
        total = sum(i["price"] * i["qty"] for i in items)   # pure business logic
        order = Order(customer_id=customer_id, items=tuple(items), total=total)
        return self._repo.save(order)


# --- Low-level details: depend UPWARD on the abstraction --------------------
class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._store: dict[int, Order] = {}
        self._next_id = 1

    def save(self, order: Order) -> OrderId:
        oid = OrderId(self._next_id)
        self._store[oid] = order
        self._next_id += 1
        return oid

    def get(self, order_id: OrderId) -> Order:
        return self._store[order_id]


class MySQLOrderRepository(OrderRepository):
    def __init__(self, connection) -> None:      # connection injected too!
        self._conn = connection

    def save(self, order: Order) -> OrderId:
        cur = self._conn.cursor()
        cur.execute(
            "INSERT INTO orders (customer_id, total) VALUES (%s, %s)",
            (order.customer_id, order.total),
        )
        self._conn.commit()
        return OrderId(cur.lastrowid)

    def get(self, order_id: OrderId) -> Order:
        cur = self._conn.cursor()
        cur.execute("SELECT customer_id, total FROM orders WHERE id=%s", (order_id,))
        row = cur.fetchone()
        return Order(customer_id=row[0], items=(), total=row[1])


# --- A cross-cutting concern added WITHOUT touching OrderService ------------
class CachingOrderRepository(OrderRepository):
    """Decorator: wraps any OrderRepository, adds a read cache."""
    def __init__(self, inner: OrderRepository) -> None:
        self._inner = inner
        self._cache: dict[int, Order] = {}

    def save(self, order: Order) -> OrderId:
        return self._inner.save(order)

    def get(self, order_id: OrderId) -> Order:
        if order_id not in self._cache:
            self._cache[order_id] = self._inner.get(order_id)
        return self._cache[order_id]


# --- Composition root: the ONE place that knows the concretes ---------------
def build_production_service(connection) -> OrderService:
    repo = CachingOrderRepository(MySQLOrderRepository(connection))
    return OrderService(repo)

def build_test_service() -> OrderService:
    return OrderService(InMemoryOrderRepository())
```

### Code Walkthrough

- **`OrderRepository` (ABC)** is the abstraction, in domain terms. It has no idea SQL exists.
- **`OrderService`** takes `repo` in its constructor and stores it. Its `place_order` is now *pure business logic + one `save` call*. Notice there is no connection, no host, no SQL anywhere.
- **`InMemoryOrderRepository`** is a real, first-class implementation used in tests — not a mock. It behaves like a repository, deterministically, in-process.
- **`MySQLOrderRepository`** takes its *connection* injected too (DIP all the way down — even it doesn't hardcode `connect(...)`).
- **`CachingOrderRepository`** is a Decorator: it *is* an `OrderRepository` and *wraps* one. This is how you add caching with `OrderService` completely untouched — the OCP payoff, enabled purely by DIP.
- **Composition root** (`build_*`) is the only code that names concretes. Everything above it is testable and swappable.

### Test — the payoff

```python
def test_place_order_computes_total_with_zero_infra():
    svc = build_test_service()                 # in-memory, no DB
    oid = svc.place_order(
        customer_id=42,
        items=[{"price": 10.0, "qty": 2}, {"price": 5.0, "qty": 1}],
    )
    repo = InMemoryOrderRepository()            # (or capture from a spy)
    # simplest: inject a repo we hold a reference to
    repo2 = InMemoryOrderRepository()
    svc2 = OrderService(repo2)
    oid2 = svc2.place_order(42, [{"price": 10.0, "qty": 2}])
    assert repo2.get(oid2).total == 20.0        # pure logic verified, microseconds

def test_caching_repo_reads_inner_once():
    inner = InMemoryOrderRepository()
    cached = CachingOrderRepository(inner)
    oid = cached.save(Order(1, (), 9.0))
    assert cached.get(oid).total == 9.0
    assert cached.get(oid).total == 9.0         # served from cache 2nd time
```

No `mock.patch`, no Docker, no network. That is the entire argument for DIP in one test.

### Senior-Level Discussion

1. **Who should own the repository interface — the domain or the infra layer?** (The domain. It's defined in the domain's language; infra implements it. This is the "ports and adapters"/hexagonal insight.)
2. **DI frameworks (e.g., `dependency-injector`, `injector`) — worth it?** (Usually not for LLD-scale apps. Plain constructor injection + a composition-root function is enough. Frameworks earn their keep only with large object graphs, scoped lifetimes, or heavy config. Prefer explicitness.)
3. **Where's the line between DIP-worthy and over-abstraction?** (Volatile/impure deps: yes. Stable/pure deps: no. Don't wrap `math.sqrt` in an interface.)
4. **Constructor injection vs service locator.** Why is `OrderService(repo)` better than `OrderService()` that calls `ServiceLocator.get(OrderRepository)` internally? (Service locator hides dependencies, defeats the "honest signature" benefit, and re-introduces global coupling.)
5. **How does DIP interact with the Decorator and Strategy patterns?** (Both *require* DIP: a decorator wraps the abstraction; a strategy is injected as the abstraction. We used Decorator for caching above.)

### Refactoring Exercise

This `NotificationService` is a DIP disaster. Refactor it.

```python
class NotificationService:
    def __init__(self):
        self.mailer = SmtpMailer("smtp.company.com", 587)   # hardcoded
        self.sms = TwilioClient(api_key="live_key_123")     # hardcoded + secret!
        self.logger = FileLogger("/var/log/notif.log")      # hardcoded path

    def notify(self, user, message):
        self.mailer.send(user.email, message)
        self.sms.send(user.phone, message)
        self.logger.write(f"notified {user.id}")
```

**Task:** (a) Identify every hardcoded dependency and why each hurts. (b) Define abstractions (`Mailer`, `SmsSender`, `Logger` — or a single `Channel` protocol; argue which). (c) Constructor-inject them. (d) Build a composition root. (e) Write a test that verifies `notify` calls all channels using in-memory fakes — no real SMTP/Twilio. (f) Bonus: refactor to a `list[Channel]` so adding a Slack channel needs zero changes to `notify` (OCP via DIP).

### Interview Questions

1. State DIP. What exactly is inverted, and who owns the abstraction?
2. Difference between DIP, DI, and IoC?
3. Refactor `OrderService` that `new`s `MySQLDatabase` to depend on an abstraction. (This exact exercise.)
4. How does DIP make code testable? Walk me through a test before and after.
5. When would you *not* introduce an interface? (Stable/pure deps.)
6. Do you need a DI container? When is it justified?
7. How do DIP, OCP, and the Decorator pattern relate? (DIP enables OCP; Decorator is a DIP-enabled extension mechanism.)

</details>

---

### Definition of Done (Day 10)

- [ ] You refactored `OrderService` to depend on `OrderRepository` via constructor injection.
- [ ] You can articulate what is inverted and who owns the interface.
- [ ] You wrote a test for order logic with zero infrastructure (in-memory repo, no mocks).
- [ ] You can name when *not* to invert (stable/pure dependencies).

**Next:** Day 11 — Coupling & Cohesion + UML. We name the forces DIP has been fighting and learn to draw the diagrams you'll sketch in every interview.
