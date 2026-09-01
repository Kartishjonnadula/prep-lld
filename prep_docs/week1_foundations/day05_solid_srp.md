# DAY 5 — SOLID: Single Responsibility Principle

> Week 1 · Phase 1 (Foundations) · Prereq: Day 4 · Est. 45–60 min

---

## 1. Learning Objective

By the end of today you should be able to state SRP precisely (**"one reason to change,"**
not "one method"), detect god classes by the *actors* they serve, and refactor a bloated
class into cohesive collaborators without over-splitting into anemic fragments.

---

## 2. Mental Model

SRP is misquoted as "a class should do one thing." The sharper formulation (Uncle Bob):

> **A class should have only one reason to change — it should be responsible to a single
> actor.**

An **actor** is a source of change requests: the security team changes auth rules, the
marketing team changes email templates, the ops team changes logging. If one class serves
three actors, three unrelated teams can force edits to the same file — merge conflicts,
accidental breakage, fear of touching it.

**Cohesion** is the flip side: the degree to which the parts of a class belong together.
High cohesion = every field and method serves the same responsibility. A god class has
*low* cohesion — its methods cluster into unrelated groups.

> Detection heuristic: *"If I describe this class, do I need the word 'and'?"* "Handles
> auth **and** profiles **and** email **and** logging" = four responsibilities.

---

## 3. Why This Matters in Senior Interviews

The `UserManager`/`UserService` god class is the single most common thing candidates
produce under time pressure. Interviewers plant it deliberately (in refactoring rounds) or
watch you create it (in design rounds).

- **Junior signal:** one class accretes every user-related verb; changing email logic
  risks breaking auth.
- **Senior signal:** identifies the *actors*, splits along change axes, and keeps a thin
  orchestrator. Crucially, the senior candidate **doesn't over-split** into meaningless
  one-line classes — they balance SRP against cohesion.

---

## 4. Concept

### 4.1 "One reason to change" in practice

Ask: **which teams/actors would ever ask me to modify this class?** Group methods by the
actor they answer to. Each group is a candidate class.

### 4.2 Symptoms of SRP violation

- The class imports wildly unrelated modules (`smtplib`, `bcrypt`, `logging`, an ORM).
- Method names cluster: `authenticate/verify_password` vs `update_profile/get_avatar` vs
  `send_welcome_email` vs `log_event`.
- Tests need heavy mocking because one method drags in unrelated dependencies.
- Every feature touches this file.

### 4.3 Refactoring a god class

1. **Cluster** methods and fields by responsibility/actor.
2. **Extract** each cluster into a focused class with its own dependencies.
3. **Inject** those collaborators into a thin coordinator (or let callers use them
   directly). The coordinator *orchestrates*; it doesn't *implement*.
4. **Guard against over-splitting:** don't create a class per method. If two clusters
   always change together and share state, they may be one responsibility.

### 4.4 SRP vs. the anemic model (tension with Day 1–2)

SRP tells you to separate *unrelated* concerns. Day 2 told you to keep behavior *with its
data*. These aren't in conflict: keep the *domain* behavior on the entity (`user.change_password`
still validates), but move *cross-cutting infrastructure* (sending email, writing logs,
hashing implementation) into dedicated services. The entity owns its invariants; services
own their infrastructure.

---

## 5. Guided Reasoning — YOUR TURN

You inherit this god class:

```python
class UserManager:
    def register(self, email, password): ...        # hashes pw, saves, sends welcome email, logs
    def authenticate(self, email, password): ...     # verifies hash, logs attempt
    def change_password(self, user_id, new_pw): ...  # hashes, saves, logs
    def update_profile(self, user_id, name, bio): ...# saves, logs
    def get_avatar_url(self, user_id): ...
    def send_welcome_email(self, email): ...          # smtp
    def send_password_reset(self, email): ...         # smtp
    def log_event(self, message): ...                 # writes to file
    def _hash(self, pw): ...                           # bcrypt
    def _save(self, user): ...                         # ORM
```

Answer in `exercises/day05_srp.md` or in chat:

1. List the distinct **actors/reasons to change** represented here. Map each method to one.
2. Propose the set of classes you'd extract. For each, one-line responsibility.
3. Where does **password hashing** belong — on the `User` entity, or a separate service?
   Argue it (this is the SRP-vs-encapsulation tension).
4. Show one place where you might be **tempted to over-split**, and why you'd resist.

I'll critique before revealing the refactor.

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

## 6. Class Modeling

Four actors emerge: **Security** (auth/hashing), **Product/Profile** (profile data),
**Comms/Marketing** (emails), **Ops** (logging). Persistence is a fifth cross-cutting
concern. We keep `User` as a real entity (guards its own state), and extract infrastructure
into focused services injected into an orchestrating `RegistrationService`/`AuthService`.

```mermaid
classDiagram
    class User {
        -UserId id
        -str email
        -str _password_hash
        -Profile profile
        +verify_password(str, PasswordHasher) bool
        +change_password(str, PasswordHasher) None
        +update_profile(str, str) None
    }
    class Profile {
        +str name
        +str bio
        +str avatar_url
    }
    class PasswordHasher {
        <<interface>>
        +hash(str) str
        +verify(str, str) bool
    }
    class UserRepository {
        <<interface>>
        +save(User) None
        +get(UserId) User
        +get_by_email(str) User
    }
    class EmailService {
        +send_welcome(str) None
        +send_password_reset(str) None
    }
    class AuditLog {
        +record(str) None
    }
    class RegistrationService {
        -UserRepository repo
        -PasswordHasher hasher
        -EmailService email
        -AuditLog log
        +register(str, str) User
    }
    class AuthService {
        -UserRepository repo
        -PasswordHasher hasher
        -AuditLog log
        +authenticate(str, str) bool
    }

    User *-- Profile
    RegistrationService ..> UserRepository
    RegistrationService ..> PasswordHasher
    RegistrationService ..> EmailService
    RegistrationService ..> AuditLog
    AuthService ..> UserRepository
    AuthService ..> PasswordHasher
    AuthService ..> AuditLog
    User ..> PasswordHasher
```

Each class now has **one reason to change**: swap the hashing algorithm → `PasswordHasher`
only; change the email provider → `EmailService` only; change the DB → `UserRepository`
only.

---

## 7. Interaction Modeling

```mermaid
sequenceDiagram
    participant Client
    participant Reg as RegistrationService
    participant User
    participant Hasher as PasswordHasher
    participant Repo as UserRepository
    participant Email as EmailService
    participant Log as AuditLog

    Client->>Reg: register("a@b.com", "pw")
    Reg->>User: new User(email); change_password("pw", hasher)
    User->>Hasher: hash("pw")
    Hasher-->>User: "$2b$..."
    Reg->>Repo: save(user)
    Reg->>Email: send_welcome("a@b.com")
    Reg->>Log: record("registered a@b.com")
    Reg-->>Client: User
```

The orchestrator sequences focused collaborators; no single class does hashing *and*
emailing *and* logging.

---

## 8. Design Decisions

1. **Hashing lives behind a `PasswordHasher` interface, invoked by `User`.** The *policy*
   ("a password change must be hashed, never stored plaintext") is a `User` invariant, so
   `User.change_password` requires a hasher and stores only the hash. But the *algorithm*
   (bcrypt vs argon2) is a separate reason to change → separate class. This resolves the
   SRP-vs-encapsulation tension: entity owns the rule, service owns the mechanism.

2. **`UserRepository` is an interface (Repository pattern preview).** Persistence changes
   independently of domain logic; injecting it enables in-memory testing.

3. **`EmailService` and `AuditLog` are separate** because Comms and Ops are distinct
   actors. Marketing rewrites email copy without ever touching auth.

4. **Thin orchestrators, not a mega-service.** `RegistrationService`/`AuthService`
   coordinate; they hold no domain state and implement no infrastructure.

5. **We did NOT split `Profile` into `NameService`/`BioService`.** Name and bio always
   change together and belong to the same actor — over-splitting would add ceremony with
   no benefit. SRP is bounded by cohesion.

---

## 9. Python Implementation

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Optional
import itertools


class PasswordHasher(ABC):
    @abstractmethod
    def hash(self, plaintext: str) -> str: ...
    @abstractmethod
    def verify(self, plaintext: str, hashed: str) -> bool: ...


class SimpleHasher(PasswordHasher):
    """Stand-in for bcrypt/argon2. The *only* place hashing can change."""
    def hash(self, plaintext: str) -> str:
        return f"hashed::{plaintext}"
    def verify(self, plaintext: str, hashed: str) -> bool:
        return hashed == self.hash(plaintext)


@dataclass
class Profile:
    name: str = ""
    bio: str = ""
    avatar_url: str = ""


_user_ids = itertools.count(1)


class User:
    """Entity: owns its identity, credentials invariant, and profile."""
    def __init__(self, email: str) -> None:
        self._id: int = next(_user_ids)
        self._email = email
        self._password_hash: Optional[str] = None
        self.profile = Profile()

    @property
    def id(self) -> int:
        return self._id

    @property
    def email(self) -> str:
        return self._email

    def change_password(self, new_plaintext: str, hasher: PasswordHasher) -> None:
        if len(new_plaintext) < 8:
            raise ValueError("password too short")
        # invariant: we never store plaintext
        self._password_hash = hasher.hash(new_plaintext)

    def verify_password(self, plaintext: str, hasher: PasswordHasher) -> bool:
        if self._password_hash is None:
            return False
        return hasher.verify(plaintext, self._password_hash)

    def update_profile(self, name: str, bio: str) -> None:
        self.profile.name = name
        self.profile.bio = bio


class UserRepository(ABC):
    @abstractmethod
    def save(self, user: User) -> None: ...
    @abstractmethod
    def get_by_email(self, email: str) -> Optional[User]: ...


class InMemoryUserRepository(UserRepository):
    def __init__(self) -> None:
        self._by_email: Dict[str, User] = {}
    def save(self, user: User) -> None:
        self._by_email[user.email] = user
    def get_by_email(self, email: str) -> Optional[User]:
        return self._by_email.get(email)


class EmailService:
    def send_welcome(self, email: str) -> None:
        print(f"[email] welcome -> {email}")
    def send_password_reset(self, email: str) -> None:
        print(f"[email] reset -> {email}")


class AuditLog:
    def record(self, message: str) -> None:
        print(f"[audit] {message}")


class RegistrationService:
    """Thin orchestrator. Holds no domain state, implements no infrastructure."""
    def __init__(self, repo: UserRepository, hasher: PasswordHasher,
                 email: EmailService, log: AuditLog) -> None:
        self._repo, self._hasher, self._email, self._log = repo, hasher, email, log

    def register(self, email: str, password: str) -> User:
        if self._repo.get_by_email(email) is not None:
            raise ValueError("email already registered")
        user = User(email)
        user.change_password(password, self._hasher)
        self._repo.save(user)
        self._email.send_welcome(email)
        self._log.record(f"registered {email}")
        return user


class AuthService:
    def __init__(self, repo: UserRepository, hasher: PasswordHasher, log: AuditLog) -> None:
        self._repo, self._hasher, self._log = repo, hasher, log

    def authenticate(self, email: str, password: str) -> bool:
        user = self._repo.get_by_email(email)
        ok = user is not None and user.verify_password(password, self._hasher)
        self._log.record(f"auth {'ok' if ok else 'fail'} for {email}")
        return ok
```

Demo:

```python
repo, hasher, email, log = InMemoryUserRepository(), SimpleHasher(), EmailService(), AuditLog()
reg = RegistrationService(repo, hasher, email, log)
auth = AuthService(repo, hasher, log)

reg.register("a@b.com", "supersecret")
print(auth.authenticate("a@b.com", "supersecret"))  # True
print(auth.authenticate("a@b.com", "wrong"))         # False
```

---

## 10. Code Walkthrough

- **`User` kept its domain behavior** (`change_password` enforces "never plaintext" and
  length rules). SRP did *not* make it anemic — it still owns its invariants.
- **`PasswordHasher`, `UserRepository`, `EmailService`, `AuditLog`** each answer to one
  actor. Swapping bcrypt → argon2 touches one class.
- **Services are injected** (DI): tests use `InMemoryUserRepository` + `SimpleHasher`; prod
  uses real ones. No method drags in `smtplib` unless email is actually used.
- **`RegistrationService` orchestrates** but contains no hashing/email/logging logic — it
  *tells* collaborators.

---

## 11. Senior-Level Discussion

1. Is `RegistrationService` itself at risk of becoming a new god class? What would you do
   when it accretes "register, invite, bulk-import, SSO-provision"?
2. Should the welcome email be sent *synchronously* inside `register`, or published as an
   event? What SRP/coupling argument favors events?
3. `User.change_password` takes a `hasher` argument. Alternative: inject the hasher into
   `User`. Trade-offs?
4. How do you keep from over-splitting? What's your concrete rule for "these two belong
   together"?

---

## 12. Refactoring Exercise

Take the original `UserManager` and:

1. Write the actor-to-method mapping table.
2. Extract the classes above and delete `UserManager`.
3. Add a `password reset` flow *without* modifying `AuthService` or `User` — which class
   changes, and does that prove SRP is working?

Put your answer in `exercises/day05_srp.md`.

---

## 13. Interview Questions

1. "State the Single Responsibility Principle precisely. What's an 'actor'?"
2. "Here's a `UserManager` god class — identify the violations and refactor live."
3. "How do you avoid over-applying SRP and ending up with anemic one-line classes?"
4. "Password hashing: on the entity or in a service? Defend your placement."
5. "How does SRP interact with 'keep behavior next to data' from encapsulation?"

</details>

---

## Commands

`Continue` · `Review` · `Mock interview` · `Give me the solution` · `Why?` · `Skip`
