"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day05_solid_srp.py   (executes embedded tests via a no-dep shim)
"""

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


# --- minimal no-dependency test shim (auto-appended for standalone running) ---
if __name__ == "__main__":
    import sys, types, traceback, inspect
    _g = dict(globals())
    _tests = [(_n,_f) for _n,_f in _g.items()
              if _n.startswith("test_") and callable(_f)]
    if not _tests:
        print("module imported OK (no test_ functions found).")
    else:
        _passed=_failed=0
        for _n,_f in _tests:
            try:
                if len(inspect.signature(_f).parameters)==0:
                    _f()
                    _passed+=1; print(f"PASS {_n}")
                else:
                    print(f"SKIP {_n} (needs fixtures)")
            except Exception:
                _failed+=1; print(f"FAIL {_n}"); traceback.print_exc()
        print(f"\n{_passed} passed, {_failed} failed")
        sys.exit(1 if _failed else 0)
