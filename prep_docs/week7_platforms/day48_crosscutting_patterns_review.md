# Day 48 — Cross-Cutting Pattern Review

> Week 7 · Day 48 · Estimated 90–120 min
> Prereq: Days 43–47.
> A synthesis day. We revisit **Observer**, **Adapter**, and **Chain of Responsibility** as they appeared across the week's platforms, learn *when to combine* patterns, and — critically — attack the **pattern-soup anti-pattern**. Refactoring drills + pattern-recognition drills.

---

## Learning Objective

By the end of this lesson you will be able to:

- Recognize the *invariant structure* of Observer, Adapter, and Chain of Responsibility independent of the domain they appear in.
- Decide when combining patterns is *coherent* vs when it's soup.
- Refactor over-patterned code back to simplicity, and under-patterned code up to the right abstraction — in both directions.
- Perform fast **pattern recognition**: given a requirement, name the pattern (or say "no pattern needed").

---

## Mental Model

> **A pattern is a named response to a specific force in the design. If you can't name the force, you don't need the pattern. This week's platforms are a Rosetta Stone: the same three patterns appeared in wildly different domains because the same forces recurred.**

Patterns are *not* vocabulary to sprinkle. Each is a compression of a recurring problem→solution pair. The senior engineer works backward: *feel the force* (variation, incompatible interfaces, sequential fallback, event fan-out) → *name the pattern* → *apply the minimum*. The junior works forward: knows patterns → looks for places to use them → creates soup.

---

## Why This Matters

**In interviews.** After you've used five patterns in the notification system, a good interviewer pushes back: "Isn't this over-engineered?" The candidate who can *defend each pattern by its force* and *volunteer which ones to drop if a requirement disappears* signals seniority. The candidate who can only say "it's more flexible" signals cargo-culting.

**In real systems.** Pattern soup is a real maintenance tax: indirection with no payoff, factories that build one thing, strategies with one implementation, observers no one reads. Recognizing and removing it is as valuable as adding the right pattern.

---

## Concept

### The three patterns, abstracted from their domains

#### Observer — "many things react to one thing changing"

| Where this week | Subject | Observers |
|---|---|---|
| Ride sharing | `Trip` state change | rider app, driver app, analytics |
| Food delivery | `Order` state change | customer, restaurant dashboard, agent |
| Chat | presence change; message delivery | clients, read-receipt UI |
| Notification | domain event | the notification observer |

**Invariant structure:** a *subject* holds a list of *observers* and calls a uniform callback on each when its state changes. **Force:** the set of reactors changes independently of the subject, and the subject must not depend on them.

**Smell that means you don't need it:** exactly one observer that never changes → just call it directly.

#### Adapter — "I have the wrong-shaped interface"

| Where this week | Incompatible thing | Unified as |
|---|---|---|
| Notification | Email/SMS/Push SDKs (`send_email`/`text`/`notify`) | `Channel.send` |
| Ride sharing | routing/payment third-party APIs | `RoutingService`/`PaymentService` |
| Chat | websocket vs push transport | `Transport.deliver` |

**Invariant structure:** a class implements the interface the client wants and translates calls to the interface the adaptee has. **Force:** you must use a component whose interface you can't change and it doesn't match your abstraction.

**Smell that means you don't need it:** the thing already matches your interface → no adapter, just use it.

#### Chain of Responsibility — "try handlers in order until one takes it"

| Where this week | Chain | Terminal |
|---|---|---|
| Notification | Push → SMS → Email fallback | first success |
| (general) | validation/auth middleware | first rejection |

**Invariant structure:** each handler decides to handle or delegate to the next. **Force:** the set/order of handlers varies, and handlers should be independently addable/reorderable.

**Smell that means you don't need it:** fixed, tiny, order-stable set with no per-handler "should I handle?" logic → a `for` loop is clearer.

### When combining patterns is coherent

Combining is justified when each pattern answers a *different* force and the composition has a clear seam:

- **Notification system: Adapter + Decorator + Chain + Observer + priority queue.** Each answers a distinct force (interface mismatch / cross-cutting retry / ordered fallback / event fan-out / concurrency). They compose along clean boundaries: an Adapter *is-a* Channel, a Decorator *wraps* a Channel, the Chain *holds* Channels. This is coherent layering.
- **Ride sharing: Strategy + State + Observer.** Matching varies (Strategy), lifecycle is a guarded graph (State), events fan out (Observer). Orthogonal forces, orthogonal patterns.

The test: **can you draw the patterns as non-overlapping responsibilities?** If yes, coherent. If they fight over the same responsibility, soup.

### The anti-pattern: pattern soup

Signs you're cooking soup:
1. **Factory that builds one product.** No variation → just call the constructor.
2. **Strategy with a single implementation** and no plausible second → inline it.
3. **Observer with one hardcoded observer** → direct call.
4. **Decorator stack that's always the same** → fold into one class.
5. **Chain of Responsibility of length 2, fixed** → `if/else` or a short loop.
6. **Abstract base classes with a single subclass** created "for future flexibility" that never comes.
7. **Indirection you can't explain by naming a force.**

Pattern soup costs: more files, more indirection, harder debugging (stack traces through six wrappers), and a false sense of flexibility. YAGNI is the antidote — add the pattern when the *second* case actually arrives, if you've kept the seam clean.

---

## Guided Reasoning (answer before opening the solution)

1. For each of Observer, Adapter, CoR, state the **force** in one sentence — no domain words.
2. Give a real example from this week where **Observer would be soup** (one observer, never changes). What do you do instead?
3. The notification system stacks Adapter + Decorator + Chain. Draw their responsibilities as three non-overlapping boxes. Do they overlap anywhere?
4. You see `class PricingStrategyFactory` that returns `FlatPricing()` always — the only strategy. Is this soup? What do you do, and what would make it *not* soup later?
5. When is a `for channel in channels: if channel.send(): break` *better* than a Chain of Responsibility class? Be specific about the crossover point.
6. A teammate wraps every class in a Decorator "for logging." Diagnose: pattern or soup? What's the coherent alternative for cross-cutting logging?
7. Given: "our payment provider changed from Stripe to Adyen and their APIs differ." Name the pattern and the ~5 lines of structure.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling — the abstracted patterns (Mermaid)

```mermaid
classDiagram
    class Subject {
        -list observers
        +attach(o)
        +detach(o)
        +notify(event)
    }
    class Observer {
        <<interface>>
        +update(subject, event)
    }
    Subject o-- Observer

    class Target {
        <<interface>>
        +request()
    }
    class Adapter {
        -Adaptee adaptee
        +request()
    }
    class Adaptee {
        +specific_request()
    }
    Target <|.. Adapter
    Adapter o-- Adaptee

    class Handler {
        <<interface>>
        -Handler next
        +handle(req)
    }
    Handler o-- Handler
```

### Interaction Modeling — coherent combination (Mermaid sequence)

```mermaid
sequenceDiagram
    participant Event
    participant Observer
    participant Chain
    participant Decorator as RetryingChannel
    participant Adapter as PushAdapter
    participant SDK

    Event->>Observer: state changed
    Observer->>Chain: deliver(notification)
    Chain->>Decorator: send()  (first handler)
    Decorator->>Adapter: send() (attempt with backoff)
    Adapter->>SDK: notify()  (translate interface)
    SDK-->>Adapter: fail
    Adapter-->>Decorator: False
    Decorator-->>Chain: False (retries exhausted)
    Note over Chain: fall back to next handler
```

Notice each participant owns *one* responsibility: Observer = react to event, Chain = ordered fallback, Decorator = retry, Adapter = interface translation. Non-overlapping — that's coherence.

### Design Decisions (the meta-decisions)

1. **Name the force before the pattern.** Every pattern in Week 7 was introduced only after stating the force (variation, mismatch, fallback, fan-out). Reproduce that discipline in interviews: say the force out loud.
2. **Prefer the loop until the chain earns its keep.** We used a real `ChannelChain` because fallback order is configurable and channels may gain "should I handle?" logic. If neither were true, a loop wins.
3. **Combine along `is-a`/`has-a` seams.** Adapter *is-a* Channel; Decorator *has-a* Channel and *is-a* Channel; Chain *has* Channels. Clean layering, no responsibility overlap.
4. **Delete-driven design.** The strongest test of a pattern is: "if requirement X vanished, would this pattern vanish cleanly?" If yes, it's load-bearing, not soup.

### Python — the two-directional refactors

#### Direction A: remove soup (over-patterned → simple)

**Before (soup):**

```python
class GreetingStrategy(ABC):
    @abstractmethod
    def greet(self, name): ...

class EnglishGreeting(GreetingStrategy):        # the only strategy
    def greet(self, name): return f"Hello, {name}"

class GreetingStrategyFactory:                  # factory for one product
    def create(self): return EnglishGreeting()

class GreetingService:
    def __init__(self):
        self._strategy = GreetingStrategyFactory().create()
        self._observers = [ConsoleObserver()]   # one hardcoded observer
    def run(self, name):
        msg = self._strategy.greet(name)
        for o in self._observers:
            o.update(msg)
```

**After (honest):**

```python
class GreetingService:
    def run(self, name: str) -> str:
        msg = f"Hello, {name}"
        print(msg)          # the one observer was just this
        return msg
```

We removed a factory (no variation), a strategy (one impl), and an observer (one, fixed). If a *second* greeting language or a *second* sink ever appears, reintroduce Strategy/Observer *then* — the change is local because the method is small.

#### Direction B: add the missing pattern (under-patterned → right abstraction)

**Before (rigid):**

```python
def charge(provider, amount, token):
    if provider == "stripe":
        return stripe.PaymentIntent.create(amount=amount, source=token)
    elif provider == "adyen":
        return adyen.payments({"amount": amount, "paymentMethod": token})
    elif provider == "braintree":
        return braintree.Transaction.sale({"amount": amount, "nonce": token})
    # every new provider edits this function -> OCP violation
```

**After (Adapter + Strategy):**

```python
from abc import ABC, abstractmethod

class PaymentGateway(ABC):
    @abstractmethod
    def charge(self, amount: float, token: str) -> str: ...

class StripeAdapter(PaymentGateway):
    def charge(self, amount, token):
        r = stripe.PaymentIntent.create(amount=amount, source=token)
        return r.id

class AdyenAdapter(PaymentGateway):
    def charge(self, amount, token):
        r = adyen.payments({"amount": amount, "paymentMethod": token})
        return r["pspReference"]

class PaymentService:
    def __init__(self, gateway: PaymentGateway):   # inject; Strategy selection
        self._gateway = gateway
    def pay(self, amount: float, token: str) -> str:
        return self._gateway.charge(amount, token)
```

Adding a provider = new adapter, zero edits to `PaymentService`. The force (incompatible SDKs + runtime selection) justifies Adapter + Strategy.

### Code Walkthrough

- **Direction A** shows the courage to *delete*. Three patterns removed because none had a second case. The result is fewer files and a stack trace one frame deep.
- **Direction B** shows adding Adapter (interface translation for three mismatched SDKs) and Strategy (inject which gateway). The `if/elif` was the smell: every new provider edited a shared function.
- The judgment axis is symmetric: seniors move *both* directions depending on the forces present.

### Pattern-recognition drills (answers)

For each requirement, name the pattern (or "none"):

1. "We must support Email, SMS, and Push, and vendors change." → **Adapter** (+ Strategy to select).
2. "If push fails, try SMS, then email." → **Chain of Responsibility** (or a loop if fixed/simple).
3. "Retry a flaky send 3× with backoff, without changing the sender." → **Decorator**.
4. "The dashboard, the audit log, and analytics all update when an order ships." → **Observer**.
5. "Fares are distance-based today, may be surge-based tomorrow, selectable at runtime." → **Strategy**.
6. "A trip can be matched, started, completed; illegal transitions must be rejected." → **State**.
7. "We call `stripe.create()` in exactly one place and will never change provider." → **none** (don't wrap it).
8. "We need one shared config object across the app." → **none/DI** (avoid Singleton; inject it).
9. "Group members must not reference each other directly." → **Mediator**.
10. "Build a `Pizza` with 8 optional toppings in readable code." → **Builder** (only if the ctor is genuinely unwieldy; else keyword args).

### Senior Discussion

- **The "delete test" is the best pattern defense.** In a mock, when challenged "isn't this over-engineered?", answer: "If we drop requirement R, this pattern drops cleanly; since R is real, the pattern is load-bearing." That reframes flexibility as *earned*.
- **Cross-cutting concerns (logging, metrics, auth) are Decorator/Middleware territory** — not "wrap every class." Apply at the boundary (one decorator around the channel, one middleware around the request), not everywhere.
- **Factories only when construction varies.** A factory that always returns one type is a constructor with extra steps. Factories pay off with families of products or config-driven selection.
- **Observer's hidden cost:** debugging "who reacted to this event?" is hard when observers are many and dynamic. Keep the event contract explicit and log fan-out in dev.
- **Combining ≠ stacking.** Coherent combination means orthogonal responsibilities layered cleanly (Adapter/Decorator/Chain). Soup means multiple patterns fighting over the same responsibility or added without a force.

### Refactoring Exercise

You inherit `NotificationManagerFactorySingletonProvider` (yes, really):

```python
class NotificationManagerFactorySingletonProvider:
    _instance = None
    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    def create_manager(self):
        return NotificationManager(
            strategy=EmailStrategyFactory().create(),   # only email exists
            observers=[LoggingObserver()],               # only logger
            decorators=[NoOpDecorator()],                # does nothing
        )
```

Tasks:
1. Identify every soup smell (name each pattern misused).
2. Refactor to the simplest thing that satisfies *current* requirements.
3. Then state the *single* requirement that would justify re-adding each removed pattern.
4. Contrast with the notification system (Day 47): why is *that* five-pattern design not soup?

### Interview Questions

1. State the force behind Observer, Adapter, and CoR without using any domain nouns.
2. Show me a place in this week's code where a pattern would be soup, and what you'd write instead.
3. My colleague added a `PricingStrategyFactory` with one strategy. Coach them.
4. When is a for-loop better than Chain of Responsibility? Where's the crossover?
5. How do you defend a five-pattern design against "over-engineered"?
6. Cross-cutting logging: where does it go, and which pattern (if any)?
7. Give the delete-test for the retry Decorator in the notification system.

</details>

---

## Definition of Done (Day 48)

- [ ] You can state the force behind Observer, Adapter, and CoR domain-independently.
- [ ] You completed both refactor directions: removed soup and added a missing pattern.
- [ ] You passed the 10 pattern-recognition drills, including the "none" cases.
- [ ] You can apply the delete-test to defend or reject any pattern.
- [ ] Weak area logged in `DESIGN_JOURNAL.md`.

Next: **Day 49 — Week 7 Review + Mock Interview #4** (Design a Social Media Feed, timed, scored).
