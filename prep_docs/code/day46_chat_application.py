"""Auto-extracted runnable code (largest impl block) from the matching lesson.
Run:  python3 day46_chat_application.py   (executes embedded tests via a no-dep shim)
"""

from __future__ import annotations
from abc import ABC, abstractmethod
from enum import Enum
from dataclasses import dataclass, field
import threading
import queue
import itertools
import datetime as dt


class Presence(Enum):
    ONLINE = "online"
    OFFLINE = "offline"


class DeliveryStatus(Enum):
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"


class IllegalDeliveryTransition(Exception):
    pass


class Inbox:
    """Store-and-forward buffer for an offline user (FIFO preserves order)."""
    def __init__(self):
        self._q: "queue.Queue[Message]" = queue.Queue()

    def put(self, message: "Message") -> None:
        self._q.put(message)

    def drain(self) -> list["Message"]:
        out: list["Message"] = []
        while not self._q.empty():
            out.append(self._q.get())
        return out


class PresenceObserver(ABC):
    @abstractmethod
    def on_presence_change(self, user: "User", presence: Presence) -> None: ...


class User:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name
        self.presence = Presence.OFFLINE
        self.inbox = Inbox()
        self.received: list[Message] = []      # what the client has shown
        self._observers: list[PresenceObserver] = []
        self._lock = threading.Lock()

    def add_presence_observer(self, obs: PresenceObserver) -> None:
        self._observers.append(obs)

    def set_presence(self, presence: Presence) -> None:
        with self._lock:
            self.presence = presence
        for obs in self._observers:
            obs.on_presence_change(self, presence)

    def deliver_now(self, message: "Message") -> None:
        self.received.append(message)

    def __repr__(self): return f"User({self.id})"


class Message:
    _ids = itertools.count(1)

    def __init__(self, sender: User, conversation_id: str, body: str,
                 recipients: list[User]):
        self.id = f"msg-{next(self._ids)}"
        self.sender = sender
        self.conversation_id = conversation_id
        self.body = body
        self.ts = dt.datetime.utcnow()
        self._status: dict[str, DeliveryStatus] = {
            r.id: DeliveryStatus.SENT for r in recipients
        }
        self._lock = threading.Lock()

    def status_for(self, user: User) -> DeliveryStatus:
        return self._status[user.id]

    def mark_delivered(self, user: User) -> None:
        with self._lock:
            cur = self._status[user.id]
            if cur != DeliveryStatus.SENT:
                if cur == DeliveryStatus.READ:
                    return  # already ahead; idempotent
                raise IllegalDeliveryTransition(
                    f"delivered from {cur} for {user.id}")
            self._status[user.id] = DeliveryStatus.DELIVERED

    def mark_read(self, user: User) -> None:
        with self._lock:
            cur = self._status[user.id]
            if cur == DeliveryStatus.READ:
                return
            if cur != DeliveryStatus.DELIVERED:
                raise IllegalDeliveryTransition(
                    f"read from {cur} for {user.id}")
            self._status[user.id] = DeliveryStatus.READ

    def all_read(self) -> bool:
        return all(s == DeliveryStatus.READ for s in self._status.values())


class Transport(ABC):
    @abstractmethod
    def deliver(self, user: User, message: Message) -> bool: ...


class InMemoryTransport(Transport):
    def deliver(self, user: User, message: Message) -> bool:
        user.deliver_now(message)
        return True


class Conversation:
    """MEDIATOR: senders publish here; the room routes to members."""
    def __init__(self, id: str, members: list[User], transport: Transport):
        self.id = id
        self._members = list(members)
        self._transport = transport
        self.history: list[Message] = []
        self._lock = threading.Lock()

    def add_member(self, user: User) -> None:
        with self._lock:
            if user not in self._members:
                self._members.append(user)

    def remove_member(self, user: User) -> None:
        with self._lock:
            if user in self._members:
                self._members.remove(user)

    def members(self) -> list[User]:
        with self._lock:
            return list(self._members)

    def send(self, sender: User, body: str) -> Message:
        with self._lock:                       # per-conversation ordering
            recipients = [m for m in self._members if m.id != sender.id]
            msg = Message(sender, self.id, body, recipients)
            self.history.append(msg)
            for r in recipients:
                if r.presence == Presence.ONLINE:
                    if self._transport.deliver(r, msg):
                        msg.mark_delivered(r)
                else:
                    r.inbox.put(msg)           # store-and-forward
            return msg


class ChatServer(PresenceObserver):
    """Coordinator: registry + flushes inboxes on reconnect."""
    def __init__(self, transport: Transport):
        self._transport = transport
        self._users: dict[str, User] = {}
        self._conversations: dict[str, Conversation] = {}
        self._counter = itertools.count(1)

    def register(self, user: User) -> None:
        self._users[user.id] = user
        user.add_presence_observer(self)

    def create_conversation(self, members: list[User]) -> Conversation:
        cid = f"conv-{next(self._counter)}"
        conv = Conversation(cid, members, self._transport)
        self._conversations[cid] = conv
        return conv

    def on_presence_change(self, user: User, presence: Presence) -> None:
        if presence == Presence.ONLINE:
            for msg in user.inbox.drain():     # in-order flush
                if self._transport.deliver(user, msg):
                    msg.mark_delivered(user)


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
