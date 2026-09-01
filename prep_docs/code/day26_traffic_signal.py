"""Auto-extracted runnable code from day26_traffic_signal.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Dict, Optional, Protocol
import threading


class SignalColor(Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


class SignalState(ABC):
    @abstractmethod
    def color(self) -> SignalColor: ...
    @abstractmethod
    def duration(self) -> float: ...
    @abstractmethod
    def next_state(self) -> "SignalState": ...


class GreenState(SignalState):
    def __init__(self, green=30.0, yellow=5.0, red=30.0):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.GREEN
    def duration(self): return self._g
    def next_state(self): return YellowState(self._g, self._y, self._r)


class YellowState(SignalState):
    def __init__(self, green, yellow, red):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.YELLOW
    def duration(self): return self._y
    def next_state(self): return RedState(self._g, self._y, self._r)


class RedState(SignalState):
    def __init__(self, green, yellow, red):
        self._g, self._y, self._r = green, yellow, red
    def color(self): return SignalColor.RED
    def duration(self): return self._r
    def next_state(self): return GreenState(self._g, self._y, self._r)


class Observer(Protocol):
    def on_signal_change(self, signal: "TrafficSignal", color: SignalColor) -> None: ...


class TrafficSignal:
    def __init__(self, name: str, initial: Optional[SignalState] = None) -> None:
        self.name = name
        self._state: SignalState = initial or RedState(30, 5, 30)
        self._observers: List[Observer] = []
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()
        self._running = False

    def add_observer(self, o: Observer) -> None:
        self._observers.append(o)

    def color(self) -> SignalColor:
        with self._lock:
            return self._state.color()

    def start(self) -> None:
        with self._lock:
            self._running = True
            self._arm_locked()
        self._notify(self.color())

    def _arm_locked(self) -> None:
        """Must hold lock. Schedule the next transition."""
        if not self._running:
            return
        self._timer = threading.Timer(self._state.duration(), self._transition)
        self._timer.daemon = True
        self._timer.start()

    def _transition(self) -> None:
        with self._lock:
            if not self._running:
                return
            self._state = self._state.next_state()
            new_color = self._state.color()
            self._arm_locked()
        self._notify(new_color)             # notify OUTSIDE the lock

    def _notify(self, color: SignalColor) -> None:
        for o in self._observers:
            o.on_signal_change(self, color)

    def set_state(self, state: SignalState) -> None:
        """Used by Intersection for coordinated phase control."""
        with self._lock:
            if self._timer:
                self._timer.cancel()
            self._state = state
            new_color = self._state.color()
        self._notify(new_color)

    def stop(self) -> None:
        with self._lock:
            self._running = False
            if self._timer:
                self._timer.cancel()        # no zombie transitions


class PedestrianSignal:
    def __init__(self, crossing_road: str) -> None:
        self.crossing_road = crossing_road
        self.walk = False
    def on_signal_change(self, signal: TrafficSignal, color: SignalColor) -> None:
        # Pedestrians cross when the vehicle signal is RED.
        self.walk = (color == SignalColor.RED)


class AuditLogger:
    def __init__(self): self.events: List[str] = []
    def on_signal_change(self, signal: TrafficSignal, color: SignalColor) -> None:
        self.events.append(f"{signal.name}->{color.value}")


class Intersection:
    """Owns the safety invariant: no two axes green simultaneously.
    Sequences NS and EW with an all-red clearance."""
    def __init__(self, all_red_clearance: float = 2.0) -> None:
        self._signals: Dict[str, TrafficSignal] = {}
        self._clearance = all_red_clearance
        self._lock = threading.Lock()

    def add_signal(self, axis: str, signal: TrafficSignal) -> None:
        self._signals[axis] = signal

    def grant_green(self, axis: str) -> None:
        """Set target axis green ONLY after forcing all others to red."""
        with self._lock:
            for a, sig in self._signals.items():
                if a != axis:
                    sig.set_state(RedState(30, 5, 30))
            # (In production: wait clearance interval here before granting green)
            self._signals[axis].set_state(GreenState(30, 5, 30))

    def stop(self) -> None:
        for sig in self._signals.values():
            sig.stop()
