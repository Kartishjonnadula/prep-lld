"""Auto-extracted runnable code from day19_vending_machine.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
