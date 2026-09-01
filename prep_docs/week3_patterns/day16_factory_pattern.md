# DAY 16 — The Factory Family (Simple Factory · Factory Method · Abstract Factory)

> Week 3 · Phase 3 (Patterns) · Prereq: Day 15 (Strategy), OCP/DIP · Est. 60–75 min

---

## 1. Learning Objective

By the end of today you should be able to spot **object creation logic scattered across a
codebase** (`if type == "email": ... elif ...` repeated everywhere), understand the three
escalating answers — **Simple Factory → Factory Method → Abstract Factory** — and, crucially,
know that in Python most "factories" are **a dict or a callable**, not a class hierarchy.

You should be able to defend *which* member of the family fits a given problem, and when
none of them is needed.

---

## 2. Mental Model

A factory is **a single place that knows how to build things, so the rest of the code
doesn't have to.** Callers say *what* they want, not *how* to construct it.

**Analogy — ordering a coffee.** You say "flat white." You don't grind beans, measure
water, or steam milk. The barista (factory) encapsulates the *construction knowledge*. If
the recipe changes, only the barista changes — every customer's order code stays the same.

> Factory answers: **"How do I stop the `new`/constructor calls from leaking the concrete
> type into every caller?"**

The three variants are just *how much* you want to encapsulate:

- **Simple Factory** — one function/method returns one of several concrete types by key.
- **Factory Method** — a *subclass* decides which product to create (creation is a hook).
- **Abstract Factory** — a factory that creates a whole *family* of related products that
  must be used together.

---

## 3. Why This Matters in Senior Interviews

Direct instantiation (`EmailSender()`) is fine — until the *decision of which class* is
duplicated. When an interviewer sees the same `if channel == "SMS"` ladder in the signup
flow, the password-reset flow, and the marketing flow, they're testing whether you:

- centralize creation (DRY + DIP: callers depend on an abstraction), and
- **avoid over-engineering** — they *love* when a candidate says "in Python this is just a
  registry dict; I don't need an `AbstractCreator` class."

Naming the right variant *and* knowing when it's overkill is the senior signal.

---

## 4. Concept

### The scenario: a notification system

You must send notifications over `EMAIL`, `SMS`, and `PUSH`. Each has its own class:

```python
class EmailNotification:
    def send(self, to: str, msg: str) -> None: ...
class SMSNotification:
    def send(self, to: str, msg: str) -> None: ...
class PushNotification:
    def send(self, to: str, msg: str) -> None: ...
```

### The naive design (creation scattered)

```python
# in signup.py
if channel == "EMAIL":
    n = EmailNotification()
elif channel == "SMS":
    n = SMSNotification()
elif channel == "PUSH":
    n = PushNotification()
n.send(user.contact, "Welcome!")

# in password_reset.py  -> the SAME ladder, copy-pasted
# in order_confirmation.py -> AGAIN
```

### Where it hurts

- **The `if/elif` ladder is duplicated** across every call site. Add `WHATSAPP` → edit N files.
- Every call site now **imports every concrete class** — tight coupling, hard to mock.
- Construction details (an `EmailNotification` needs an SMTP config; `SMS` needs a Twilio
  client) **leak into business logic** that shouldn't care.

The problem: **the decision "which concrete class" is entangled with business flows.**

### The abstraction

Introduce a common interface (`Notifier`) and one place that maps a key → a constructed
`Notifier`. Callers depend on `Notifier`, receive one from the factory, and never name a
concrete class.

---

## 5. Guided Reasoning — YOUR TURN

1. **The interface first.** What single method do all notifiers share? Write the `Protocol`.

2. **Simple Factory shape.** Sketch a `create_notifier(channel: str) -> Notifier`. What
   happens to *this* function when you add WhatsApp? Is that an OCP violation, and does it
   matter that it's now localized to one place?

3. **The Pythonic collapse.** Could `create_notifier` be a `dict[str, type[Notifier]]`
   instead of an `if/elif`? What do you gain? How would a class *register itself* into
   that dict so adding a channel touches zero existing code?

4. **When do you need Factory Method?** Imagine a `ReportExporter` base class whose
   subclasses (`PDFExporter`, `CSVExporter`) each know which `Document` object to build.
   Why might the *creation* belong in a subclass hook rather than a central function?

5. **When Abstract Factory?** Suppose you support a `DarkTheme` and `LightTheme`, each
   needing a matching `Button`, `Checkbox`, and `Scrollbar` that must not be mixed. Why is
   a single "create one product" factory insufficient here?

6. **When is NO factory the right call?** If there's one product type, or callers already
   hold the concrete instance via DI, is a factory pulling its weight?

---

<details>
<summary><b>SOLUTION — open only after attempting.</b></summary>

### Class Modeling

```mermaid
classDiagram
    class Notifier {
        <<interface>>
        +send(to, msg) None
    }
    class EmailNotifier
    class SMSNotifier
    class PushNotifier
    Notifier <|.. EmailNotifier
    Notifier <|.. SMSNotifier
    Notifier <|.. PushNotifier

    class NotifierFactory {
        -registry dict
        +register(key, cls)
        +create(key) Notifier
    }
    NotifierFactory ..> Notifier : creates
```

Abstract Factory (family) shape:

```mermaid
classDiagram
    class GUIFactory {
        <<interface>>
        +create_button() Button
        +create_checkbox() Checkbox
    }
    class DarkFactory
    class LightFactory
    GUIFactory <|.. DarkFactory
    GUIFactory <|.. LightFactory
    DarkFactory ..> DarkButton
    DarkFactory ..> DarkCheckbox
    LightFactory ..> LightButton
    LightFactory ..> LightCheckbox
```

### Interaction Modeling

```mermaid
sequenceDiagram
    participant Flow as SignupFlow
    participant Factory as NotifierFactory
    participant N as EmailNotifier

    Flow->>Factory: create("EMAIL")
    Factory->>Factory: registry["EMAIL"]
    Factory->>N: EmailNotifier(smtp_cfg)
    Factory-->>Flow: Notifier
    Flow->>N: send(to, "Welcome!")
    N-->>Flow: ok
```

The `SignupFlow` never imports `EmailNotifier`. It asks the factory and works against the
`Notifier` interface only.

### Design Decisions

- **Registry over `if/elif`.** A dict-based registry is open for extension: new classes
  register themselves; the factory never changes. This is the Pythonic Simple Factory.
- **`Protocol` for the product interface.** Notifiers need not inherit a base — structural
  typing keeps them decoupled.
- **Abstract Factory only for product *families*.** We reserve it for the theme case where
  products must be consistent; using it for a single product is over-engineering.

### Python Implementation

#### Simple Factory — the Pythonic registry

```python
from __future__ import annotations
from typing import Protocol, Callable


class Notifier(Protocol):
    def send(self, to: str, msg: str) -> None: ...


class _Registry:
    def __init__(self) -> None:
        self._factories: dict[str, Callable[[], Notifier]] = {}

    def register(self, key: str, factory: Callable[[], Notifier]) -> None:
        self._factories[key] = factory

    def create(self, key: str) -> Notifier:
        try:
            return self._factories[key]()
        except KeyError:
            raise ValueError(f"Unknown channel: {key!r}")


notifiers = _Registry()


# Concrete products register themselves — zero edits to the factory on add.
class EmailNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[email] {to}: {msg}")

class SMSNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[sms] {to}: {msg}")

class PushNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[push] {to}: {msg}")

notifiers.register("EMAIL", EmailNotifier)
notifiers.register("SMS", SMSNotifier)
notifiers.register("PUSH", PushNotifier)


# Every call site is now trivial and coupling-free:
def signup(channel: str, contact: str) -> None:
    notifiers.create(channel).send(contact, "Welcome!")
```

A decorator makes registration self-documenting:

```python
def channel(key: str):
    def deco(cls):
        notifiers.register(key, cls)
        return cls
    return deco

@channel("WHATSAPP")
class WhatsAppNotifier:
    def send(self, to: str, msg: str) -> None:
        print(f"[wa] {to}: {msg}")
# Adding WhatsApp touched ZERO existing code.
```

#### Factory Method — subclass decides the product

Use when the *creator* has a workflow and only the product varies per subclass.

```python
from abc import ABC, abstractmethod

class ReportExporter(ABC):
    def export(self, data: dict) -> bytes:
        doc = self._create_document()      # the factory method (a hook)
        doc.add_data(data)
        return doc.render()

    @abstractmethod
    def _create_document(self) -> "Document": ...

class PDFExporter(ReportExporter):
    def _create_document(self) -> "Document":
        return PDFDocument()

class CSVExporter(ReportExporter):
    def _create_document(self) -> "Document":
        return CSVDocument()
```

The `export` template lives in the base; each subclass only answers "which document?"
This is Factory *Method* (a virtual creation hook), distinct from a standalone factory.

#### Abstract Factory — a consistent family

```python
from typing import Protocol

class Button(Protocol):
    def render(self) -> str: ...
class Checkbox(Protocol):
    def render(self) -> str: ...

class GUIFactory(Protocol):
    def create_button(self) -> Button: ...
    def create_checkbox(self) -> Checkbox: ...

class DarkButton:
    def render(self) -> str: return "■ dark button"
class DarkCheckbox:
    def render(self) -> str: return "☑ dark checkbox"

class DarkFactory:
    def create_button(self) -> Button: return DarkButton()
    def create_checkbox(self) -> Checkbox: return DarkCheckbox()

class LightButton:
    def render(self) -> str: return "□ light button"
class LightCheckbox:
    def render(self) -> str: return "☐ light checkbox"

class LightFactory:
    def create_button(self) -> Button: return LightButton()
    def create_checkbox(self) -> Checkbox: return LightCheckbox()

def build_ui(factory: GUIFactory) -> None:
    # Guaranteed a consistent theme — can't mix a dark button with a light checkbox.
    print(factory.create_button().render())
    print(factory.create_checkbox().render())

build_ui(DarkFactory())
```

#### Builder — brief: complex construction

Factories choose *which* object. **Builder** assembles *one complex* object step by step
when the constructor would otherwise take 12 args. Python often prefers keyword args /
dataclasses, but Builder shines for stepwise, validated, or fluent construction:

```python
from dataclasses import dataclass, field

@dataclass
class Pizza:
    size: str = "M"
    toppings: list[str] = field(default_factory=list)
    cheese: bool = True

class PizzaBuilder:
    def __init__(self) -> None:
        self._p = Pizza()
    def size(self, s: str) -> "PizzaBuilder":
        self._p.size = s; return self
    def add(self, t: str) -> "PizzaBuilder":
        self._p.toppings.append(t); return self
    def no_cheese(self) -> "PizzaBuilder":
        self._p.cheese = False; return self
    def build(self) -> Pizza:
        return self._p

pizza = PizzaBuilder().size("L").add("mushroom").add("olive").no_cheese().build()
```

### Code Walkthrough

- The `_Registry` **is** Simple Factory. The `if/elif` is gone; extension is a dict insert.
- The `@channel` decorator lets classes self-register at import time — new channel, no core edit.
- Factory Method puts the choice in a **subclass hook** because the *algorithm* (`export`)
  is shared but the *product* differs per subclass — a function factory can't express that
  cleanly.
- Abstract Factory groups `create_button` + `create_checkbox` so a *theme* is chosen once
  and everything downstream is guaranteed consistent.

### Senior Discussion

- **Prefer the smallest.** 90% of interview "factory" needs are the registry dict. Reach
  for Factory Method only when a base-class template must defer creation to subclasses.
  Reach for Abstract Factory only for genuine product families with consistency constraints.
- **Factory + DIP.** The real value is inverting the dependency: business code depends on
  `Notifier`, not on `EmailNotifier`. The factory is the seam where the concrete type is decided.
- **Testing.** With a registry you register a `FakeNotifier` in tests — no monkeypatching
  of imports across modules.
- **Over-engineering trap.** An `AbstractNotifierFactory` with one implementation is a
  classic "pattern for pattern's sake." Say so if you see it.

### Refactoring Exercise

```python
# scattered creation across a payments module
def process(payment_type, amount):
    if payment_type == "CARD":
        gw = StripeGateway(api_key=CONFIG["stripe"])
    elif payment_type == "PAYPAL":
        gw = PayPalGateway(client_id=CONFIG["pp_id"], secret=CONFIG["pp_secret"])
    elif payment_type == "UPI":
        gw = UpiGateway(vpa=CONFIG["vpa"])
    return gw.charge(amount)
# ...and the same ladder appears in refund() and in subscribe()
```

Tasks:
1. Define a `PaymentGateway` `Protocol`.
2. Build a registry factory that encapsulates the *construction config* per gateway, so
   `process`, `refund`, and `subscribe` all call `gateways.create("CARD")`.
3. Show that adding `APPLE_PAY` touches only new code.
4. Decide: is this Simple Factory or Abstract Factory? Justify.

### Interview Questions

1. "Distinguish Simple Factory, Factory Method, and Abstract Factory with a one-line
   trigger for each."
2. "In Python, why is a registry dict often superior to a `FactoryMethod` class hierarchy?"
3. "When does Abstract Factory earn its keep over a simple factory?"
4. "How does a factory support the Dependency Inversion Principle?"
5. "Difference between a Factory and a Builder? Give a scenario for each."
6. "A PR adds an `AbstractLoggerFactory` with a single concrete implementation. What do you
   say in review?"

</details>
