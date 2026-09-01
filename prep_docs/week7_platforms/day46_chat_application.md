# Day 46 — Chat Application: Full LLD

> Week 7 · Day 46 · Estimated 120–150 min
> Prereq: Days 43–45, Week 3 (Observer), Week 4 (concurrency).
> Full pipeline. Two new patterns earn their place: **Mediator** (chat rooms decouple senders from receivers) and **Observer** (delivery/presence fan-out). Message delivery states: SENT → DELIVERED → READ.

---

## Learning Objective

By the end of this lesson you will be able to:

- Model 1:1 and group conversations with one abstraction (`Conversation`) rather than two.
- Justify **Mediator** for group chat: participants talk *through* the room, never directly to each other.
- Model **message delivery states** (SENT → DELIVERED → READ) and per-recipient delivery in groups.
- Model **online/offline presence** and route delivery accordingly (deliver now vs queue for later).
- Reason about **concurrency**: concurrent sends into one conversation, ordering, and thread-safe fan-out.

---

## Mental Model

> **A chat room is a Mediator: senders publish to the room, and the room decides who receives what. Presence decides delivery timing. The message's own state machine tracks how far it got to each recipient.**

Without a mediator, N participants means N×N direct references — a coupling explosion. The `Conversation`/room sits in the middle: a sender hands it a message, and *it* fans out to members. Add a member and no sender changes.

Three moving parts:
1. **Routing (Mediator):** who gets this message? The conversation knows its members.
2. **Timing (Presence):** deliver immediately (online) or enqueue for later (offline).
3. **Tracking (delivery State):** per recipient, the message moves SENT → DELIVERED → READ.

---

## Why This Matters

**In interviews.** "Design WhatsApp/Slack" tests whether you can pick the *right* pattern for decoupling. Many candidates reach for Observer everywhere; the senior insight is that **group chat is specifically Mediator** (many-to-many coordination through a hub), while **delivery/presence fan-out is Observer** (one subject, many watchers). Distinguishing them is the signal. Read receipts also probe whether you modeled delivery as a per-recipient state, not a single boolean.

**In real systems.** Mediator-through-a-hub is exactly how message brokers, event buses, and room servers decouple producers from consumers. Presence + queue-for-offline is the store-and-forward pattern behind every messaging backend.

---

## Concept — the pipeline

### Stage 0: Clarify

- 1:1 and group? (Both — unify under `Conversation`.)
- Delivery guarantees — at-least-once, ordering? (In-order per conversation; deliver-or-queue.)
- Read receipts / typing indicators? (Read receipts yes; typing noted as extensibility via presence/events.)
- Presence: online/offline/away? (Online/offline for now.)
- Persistence, media, encryption? (Out of scope; text messages, in-memory.)

> **Bounded scope:** Users have presence (ONLINE/OFFLINE). `Conversation` unifies 1:1 (2 members) and group (N members). Sending goes *through* the conversation (Mediator), which fans out to members. Online members receive immediately; offline members' messages queue in an `Inbox` for delivery on reconnect. Each message tracks **per-recipient** delivery state SENT→DELIVERED→READ. Concurrency-safe fan-out. In-memory. Transport (websocket/push) is an injected interface, stubbed.

### Stage 1: Use Cases

1. User sends a message to a conversation → delivered to all other members (online now, queued if offline).
2. Offline member reconnects → queued messages delivered; states advance to DELIVERED.
3. Recipient opens conversation → messages marked READ; sender sees read receipts.
4. Create a group; add/remove members.
5. Presence change (online↔offline) → observers notified; queued delivery flushed on online.
6. Concurrent sends into the same conversation → consistent, ordered per conversation.

### Stage 2: Entities

- **User** (id, name, `Presence`)
- **Presence** (enum: ONLINE, OFFLINE)
- **Message** (id, sender, conversation, body, timestamp, per-recipient `DeliveryState`)
- **DeliveryState** (enum/State: SENT, DELIVERED, READ) — tracked per recipient
- **Conversation** (id, members, message history) — the **Mediator**
- **Inbox** (per-user queue of undelivered messages) — offline buffer
- **PresenceObserver** / **DeliveryObserver** (Observer)

Behavioral abstractions:
- **Transport** (deliver(user, message) — websocket/push, stubbed)
- **ChatServer / ConversationRegistry** (creates conversations, tracks users)

### Stage 3: Responsibilities

| Responsibility | Owner | Rationale |
|---|---|---|
| Track membership & fan out | `Conversation` (Mediator) | Central hub decouples senders from receivers. |
| Deliver-or-queue per member | `Conversation` + `Inbox` | Timing decision lives with routing. |
| Track how far a message got | `Message` per-recipient state | Read receipts need per-recipient state. |
| Hold offline messages | `Inbox` | Store-and-forward buffer. |
| Track & broadcast presence | `User` + `PresenceObserver` | Presence changes fan out via Observer. |
| Flush inbox on reconnect | `ChatServer` on presence ONLINE | Coordinator ties presence→delivery. |
| Actually push bytes | `Transport` (injected) | Boundary, stubbed. |

### Stage 4: Relationships

- `Conversation` **aggregation** `User` (members it references, doesn't own).
- `Conversation` **composition** `Message` history.
- `Message` **association** `User` (sender); **composition** a map recipient→`DeliveryState`.
- `User` **composition** `Inbox`; `User` **has-a** `Presence`.
- `ChatServer` **association** `Transport`, and holds users/conversations.

### Stage 5: Patterns justified

- **Mediator — `Conversation`.** Group chat is many-to-many. Direct references would be O(N²) coupling; the conversation mediates. This is the textbook Mediator motivation. Justified.
- **Observer — presence & delivery.** Presence changes and delivery-state changes have interested watchers (other clients, read-receipt UI). One subject, many observers. Justified and *distinct* from Mediator (see Senior Discussion).
- **State (light) — message delivery.** SENT→DELIVERED→READ is a small forward-only progression; a State machine or a guarded enum both work. We use a guarded enum with legal-transition checks (State classes would be over-engineering for 3 forward states — a restraint signal).
- **Avoid**: no Command, no Strategy here — nothing varies algorithmically.

---

## Guided Reasoning (answer before opening the solution)

1. Why unify 1:1 and group under one `Conversation` instead of two classes? What's the 1:1 special-case cost if you don't?
2. Group chat: Mediator or Observer? Defend your choice. Could you argue it's both? Where does each apply?
3. Why must delivery state be tracked **per recipient** rather than one state on the message? Give the group-chat scenario that breaks a single flag.
4. An offline user has 200 queued messages and comes online. Whose responsibility is flushing, and in what order must they arrive?
5. Two users send into the same group at nearly the same time. What must be true about ordering and about the fan-out data structures under threads?
6. Why is SENT→DELIVERED→READ modeled as forward-only with guarded transitions rather than free assignment? What bug does the guard prevent?
7. Where does the actual network push live so that swapping websockets for push notifications changes one class?

---

<details>
<summary><strong>SOLUTION — open only after attempting</strong></summary>

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class Presence {
        <<enum>>
        ONLINE
        OFFLINE
    }
    class DeliveryStatus {
        <<enum>>
        SENT
        DELIVERED
        READ
    }
    class User {
        +str id
        +str name
        +Presence presence
        +Inbox inbox
        +add_presence_observer(o)
        +set_presence(p)
    }
    class Inbox {
        -Queue queue
        +put(message)
        +drain() list
    }
    class Message {
        +str id
        +User sender
        +str body
        +datetime ts
        -dict recipient_status
        +mark_delivered(user)
        +mark_read(user)
        +status_for(user) DeliveryStatus
    }
    class Conversation {
        +str id
        -list members
        -list history
        -Lock lock
        +add_member(u)
        +remove_member(u)
        +send(sender, body) Message
    }
    class Transport {
        <<interface>>
        +deliver(user, message)
    }
    class PresenceObserver {
        <<interface>>
        +on_presence_change(user, presence)
    }
    class ChatServer {
        -Transport transport
        +register(user)
        +create_conversation(members) Conversation
        +on_presence_change(user, presence)
    }

    User *-- Inbox
    User --> Presence
    Conversation o-- User
    Conversation *-- Message
    Message --> User
    Message --> DeliveryStatus
    ChatServer --> Transport
    ChatServer ..|> PresenceObserver
    Conversation --> Transport
```

### Interaction Modeling (Mermaid sequence) — group send with mixed presence

```mermaid
sequenceDiagram
    actor Alice
    participant Conv as Conversation (Mediator)
    participant Bob as Bob (ONLINE)
    participant Carol as Carol (OFFLINE)
    participant CInbox as Carol.Inbox
    participant Transport

    Alice->>Conv: send("hi team")
    Conv->>Conv: create Message(SENT per recipient)
    Conv->>Transport: deliver(Bob, msg)
    Transport-->>Conv: ok
    Conv->>Bob: (received) mark_delivered(Bob)
    Conv->>CInbox: put(msg)  // Carol offline -> queue
    Note over Carol: later reconnects
    Carol->>Conv: (ChatServer) presence ONLINE -> flush
    CInbox-->>Carol: drain() in order
    Carol->>Conv: mark_delivered(Carol)
    Carol->>Conv: open -> mark_read(Carol)
    Conv-->>Alice: read receipt (observer)
```

### Design Decisions

1. **One `Conversation` for 1:1 and group.** A 1:1 chat is just a conversation with two members. No special-casing; group features (add member) degrade gracefully. Avoids duplicated delivery logic.
2. **Conversation is the Mediator.** `send(sender, body)` fans out to `members - {sender}`. Senders never hold references to receivers. Add/remove members without touching any sender.
3. **Per-recipient delivery state.** `Message` holds a `dict[user_id -> DeliveryStatus]`. In a group, Bob can have READ while Carol is still SENT. A single flag couldn't express that.
4. **Presence decides timing.** Online → `Transport.deliver` now and mark DELIVERED. Offline → `Inbox.put`; delivered when they reconnect. The routing hub owns this decision.
5. **Guarded forward-only delivery transitions.** `mark_delivered` only from SENT; `mark_read` only from DELIVERED. Prevents a race from regressing READ→SENT or skipping states.
6. **Per-conversation lock.** Concurrent sends into the same conversation serialize appends to history and fan-out, guaranteeing per-conversation ordering. Different conversations proceed in parallel.
7. **Transport injected.** Websocket vs push vs in-memory test double is one swap.

### Python Implementation

```python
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
```

### Code Walkthrough

- **`Conversation.send`** is the Mediator core: compute recipients (`members - sender`), create the `Message` with per-recipient SENT status, append to history, then fan out. Online → transport + `mark_delivered`; offline → `inbox.put`. The whole method is under the conversation lock so concurrent sends serialize and history stays ordered.
- **`Message`** holds `dict[user_id -> DeliveryStatus]`. `mark_delivered`/`mark_read` are guarded and idempotent — a duplicate delivery won't crash, and you can't regress READ→SENT. Its own lock guards concurrent receipt updates.
- **`Inbox`** uses a `queue.Queue` so FIFO order is preserved for offline delivery; `drain` pulls everything in order on reconnect.
- **`User.set_presence`** flips presence and notifies `PresenceObserver`s — `ChatServer` is one, and it flushes the inbox when the user goes ONLINE.
- **`Transport`** is injected; `InMemoryTransport` is the test double. Swapping to websockets means one new class.

### Tests

```python
import pytest


def _server():
    t = InMemoryTransport()
    return ChatServer(t), t


def test_group_send_online_and_offline():
    server, _ = _server()
    alice, bob, carol = User("a", "Alice"), User("b", "Bob"), User("c", "Carol")
    for u in (alice, bob, carol): server.register(u)
    bob.set_presence(Presence.ONLINE)   # carol stays offline
    conv = server.create_conversation([alice, bob, carol])

    msg = conv.send(alice, "hi team")
    assert msg.status_for(bob) == DeliveryStatus.DELIVERED  # online
    assert msg.status_for(carol) == DeliveryStatus.SENT     # queued
    assert msg in bob.received


def test_offline_user_gets_queued_on_reconnect():
    server, _ = _server()
    alice, carol = User("a", "Alice"), User("c", "Carol")
    server.register(alice); server.register(carol)
    conv = server.create_conversation([alice, carol])

    msg = conv.send(alice, "you were offline")
    assert msg.status_for(carol) == DeliveryStatus.SENT
    carol.set_presence(Presence.ONLINE)   # triggers flush
    assert msg.status_for(carol) == DeliveryStatus.DELIVERED
    assert msg in carol.received


def test_read_receipt_is_per_recipient():
    server, _ = _server()
    alice, bob, carol = User("a", "Alice"), User("b", "Bob"), User("c", "Carol")
    for u in (alice, bob, carol): server.register(u); u.set_presence(Presence.ONLINE)
    conv = server.create_conversation([alice, bob, carol])
    msg = conv.send(alice, "read me")

    msg.mark_read(bob)
    assert msg.status_for(bob) == DeliveryStatus.READ
    assert msg.status_for(carol) == DeliveryStatus.DELIVERED  # unaffected
    assert not msg.all_read()
    msg.mark_read(carol)
    assert msg.all_read()


def test_illegal_read_before_delivered_raises():
    alice, carol = User("a", "Alice"), User("c", "Carol")
    msg = Message(alice, "conv-x", "hi", [carol])
    with pytest.raises(IllegalDeliveryTransition):
        msg.mark_read(carol)     # still SENT, never delivered


def test_ordering_preserved_under_concurrent_sends():
    import threading
    server, _ = _server()
    alice, bob = User("a", "Alice"), User("b", "Bob")
    server.register(alice); server.register(bob)
    bob.set_presence(Presence.ONLINE)
    conv = server.create_conversation([alice, bob])

    def spam(prefix):
        for i in range(50):
            conv.send(alice, f"{prefix}-{i}")

    t1 = threading.Thread(target=spam, args=("x",))
    t2 = threading.Thread(target=spam, args=("y",))
    t1.start(); t2.start(); t1.join(); t2.join()
    # history is consistent: no lost/duplicated messages
    assert len(conv.history) == 100
    assert len(bob.received) == 100
```

### Senior Discussion

- **Mediator vs Observer — the crisp distinction.** *Mediator* coordinates **peers** that would otherwise reference each other (participants in a room → the room routes). *Observer* is **one subject, many passive watchers** (a message's delivery state → read-receipt UI; a user's presence → clients). Group chat is Mediator; presence/receipt fan-out is Observer. Using both, each where it fits, is the senior signal — not forcing one everywhere.
- **Ordering guarantees.** Per-conversation lock gives total order within a conversation. Across conversations there's no global order (nor should there be). Real systems use per-conversation sequence numbers instead of a lock to scale, but the guarantee is the same.
- **At-least-once vs exactly-once.** Our `mark_delivered` is idempotent, so a retried delivery is safe — the pragmatic at-least-once + idempotent-consumer approach real systems use.
- **Scaling the fan-out.** For huge groups you wouldn't loop synchronously under a lock; you'd enqueue delivery jobs to a thread pool / message broker. The Mediator boundary stays; only the delivery mechanism changes — which is the point of the seam.
- **Presence accuracy.** Real presence uses heartbeats/timeouts; "OFFLINE" is inferred from missed pings. We model the state; the detection is a transport concern.

### Refactoring Exercise

Given a `send_message(sender, recipients, body)` that loops and calls `socket.send()` directly, uses a single boolean `msg.delivered`, and has no room object:

1. Introduce `Conversation` as Mediator; senders publish to it.
2. Replace the boolean with per-recipient `DeliveryStatus`.
3. Add `Presence` and route offline messages to an `Inbox`.
4. Extract `socket.send` behind `Transport`.
5. Add `PresenceObserver` so reconnect flushes the inbox.

Name the coupling problem each step removes.

### Interview Questions

1. Is group chat Mediator or Observer? Defend it. Where does the *other* pattern also apply?
2. Why per-recipient delivery state? Show the group scenario a single boolean can't represent.
3. A user comes online with 500 queued messages. Who flushes them and in what order?
4. Two users send into one group simultaneously. What guarantees ordering, and what's the scaling limit of your approach?
5. Why is `mark_delivered` idempotent, and why does that matter for retries?
6. Swap websockets for push notifications. What changes?
7. How would you add typing indicators without touching the message flow?
8. How would you shard conversations across servers while preserving per-conversation ordering?

</details>

---

## Definition of Done (Day 46)

- [ ] 1:1 and group unified under `Conversation`; Mediator justified over N×N coupling.
- [ ] Per-recipient delivery state (SENT→DELIVERED→READ) with guarded, idempotent transitions.
- [ ] Presence-based deliver-now vs queue-for-offline; reconnect flush in order.
- [ ] Per-conversation locking gives ordered, consistent concurrent sends (test passes).
- [ ] You can articulate Mediator vs Observer crisply.
- [ ] Weak area logged in `DESIGN_JOURNAL.md`.

Next: **Day 47 — Notification System**, the pluggable-channels finale: Strategy/Adapter, Chain of Responsibility fallback, retry Decorator, rate limiting, priority queue, thread pool.
