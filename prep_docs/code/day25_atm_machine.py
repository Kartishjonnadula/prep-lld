"""Auto-extracted runnable code from day25_atm_machine.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
