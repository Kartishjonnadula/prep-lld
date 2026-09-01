"""Auto-extracted runnable code from day24_elevator_system.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional, Set
import threading
import queue


class Direction(Enum):
    UP = 1
    DOWN = -1
    IDLE = 0


@dataclass
class Request:
    source_floor: int
    direction: Direction = Direction.IDLE
    target_floor: Optional[int] = None      # None => hall call

    def is_hall_call(self) -> bool:
        return self.target_floor is None


class Door:
    def __init__(self) -> None:
        self._open = False
    def open(self) -> None: self._open = True
    def close(self) -> None: self._open = False
    @property
    def is_open(self) -> bool: return self._open


class ElevatorState(ABC):
    @abstractmethod
    def step(self, e: "Elevator") -> "ElevatorState": ...
    @abstractmethod
    def name(self) -> str: ...
    def direction(self) -> Direction: return Direction.IDLE


class IdleState(ElevatorState):
    def name(self) -> str: return "IDLE"
    def step(self, e: "Elevator") -> "ElevatorState":
        if not e.stops:
            return self
        target = min(e.stops)               # simple pick; strategy can override
        if target > e.current_floor:
            return MovingUpState()
        if target < e.current_floor:
            return MovingDownState()
        e.arrive_at(e.current_floor)        # already here
        return self


class _MovingState(ElevatorState):
    _delta: int
    _dir: Direction
    def direction(self) -> Direction: return self._dir
    def step(self, e: "Elevator") -> "ElevatorState":
        if not e.stops:
            return IdleState()
        e.current_floor += self._delta
        if e.current_floor in e.stops:
            e.arrive_at(e.current_floor)
        return self if e.stops else IdleState()


class MovingUpState(_MovingState):
    _delta = 1; _dir = Direction.UP
    def name(self) -> str: return "MOVING_UP"


class MovingDownState(_MovingState):
    _delta = -1; _dir = Direction.DOWN
    def name(self) -> str: return "MOVING_DOWN"


class MaintenanceState(ElevatorState):
    def name(self) -> str: return "MAINTENANCE"
    def step(self, e: "Elevator") -> "ElevatorState":
        return self                          # ignores everything until cleared


class Elevator:
    def __init__(self, elevator_id: int, current_floor: int = 1) -> None:
        self.id = elevator_id
        self.current_floor = current_floor
        self.door = Door()
        self.stops: Set[int] = set()
        self._state: ElevatorState = IdleState()
        self._lock = threading.RLock()

    def add_stop(self, floor: int) -> None:
        with self._lock:
            self.stops.add(floor)

    def arrive_at(self, floor: int) -> None:
        self.door.open()
        self.stops.discard(floor)
        self.door.close()

    def step(self) -> None:
        with self._lock:
            self._state = self._state.step(self)

    def direction(self) -> Direction:
        return self._state.direction()

    def enter_maintenance(self) -> Set[int]:
        with self._lock:
            self._state = MaintenanceState()
            orphaned, self.stops = self.stops, set()
            return orphaned

    @property
    def state_name(self) -> str:
        return self._state.name()


class SchedulingStrategy(ABC):
    @abstractmethod
    def select_elevator(self, elevators: List[Elevator], req: Request) -> Optional[Elevator]: ...


class FCFSStrategy(SchedulingStrategy):
    def select_elevator(self, elevators, req):
        candidates = [e for e in elevators if e.state_name != "MAINTENANCE"]
        return candidates[0] if candidates else None


class LookStrategy(SchedulingStrategy):
    """Prefer an elevator already moving toward the request in the same direction;
    else nearest idle."""
    def select_elevator(self, elevators, req):
        best, best_dist = None, float("inf")
        for e in elevators:
            if e.state_name == "MAINTENANCE":
                continue
            d = e.direction()
            suitable = (
                d == Direction.IDLE
                or (d == req.direction and self._on_the_way(e, req))
            )
            if suitable:
                dist = abs(e.current_floor - req.source_floor)
                if dist < best_dist:
                    best, best_dist = e, dist
        return best

    @staticmethod
    def _on_the_way(e: Elevator, req: Request) -> bool:
        if req.direction == Direction.UP:
            return e.current_floor <= req.source_floor
        return e.current_floor >= req.source_floor


class ElevatorController:
    def __init__(self, elevators: List[Elevator], strategy: SchedulingStrategy) -> None:
        self._elevators = elevators
        self._strategy = strategy
        self._queue: "queue.Queue[Request]" = queue.Queue()
        self._lock = threading.Lock()       # fleet-level assignment lock

    def submit(self, req: Request) -> None:
        self._queue.put(req)

    def _assign_pending(self) -> None:
        while not self._queue.empty():
            req = self._queue.get()
            with self._lock:                # controller lock FIRST (ordering rule)
                elevator = self._strategy.select_elevator(self._elevators, req)
            if elevator is None:
                self._queue.put(req)        # no one free; retry next tick
                return
            floor = req.source_floor if req.is_hall_call() else req.target_floor
            elevator.add_stop(floor)        # acquires elevator lock (never held with controller lock)

    def tick(self) -> None:
        self._assign_pending()
        for e in self._elevators:
            e.step()

    def set_maintenance(self, elevator_id: int) -> None:
        for e in self._elevators:
            if e.id == elevator_id:
                orphaned = e.enter_maintenance()
                for floor in orphaned:      # reassign
                    self.submit(Request(source_floor=floor))
