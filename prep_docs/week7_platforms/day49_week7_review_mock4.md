# Day 49 — Week 7 Review + Mock Interview #4

> Week 7 · Day 49 · Estimated 90–120 min
> Prereq: Days 43–48. This is a **consolidation + timed mock** day.
> Part 1: review quiz over the week's platforms and patterns. Part 2: a timed 60-minute mock — **"Design a Social Media Feed system"** — scored on the 12-axis rubric.

---

## Learning Objective

By the end of this lesson you will be able to:

- Self-assess mastery of Week 7 (ride sharing, food delivery, chat, notifications, cross-cutting patterns) via a quiz.
- Run a **timed 60-minute LLD** on a *new* platform you haven't been walked through — a feed system — proving transfer, not memorization.
- Score yourself honestly on the 12-axis rubric and extract concrete next practice.

---

## Mental Model

> **You've now designed four platforms. The feed is a fifth you've never seen — but it's made of the same primitives: entities with lifecycles, pluggable strategies (ranking), event fan-out (Observer), and a fan-out-on-write vs fan-out-on-read concurrency trade-off. If your reflexes are trained, the feed should feel familiar even though it's new.**

The whole point of Week 7 was transferable structure. The mock is the test: can you apply the pipeline to an unseen prompt under time pressure?

---

## Why This Matters

**In interviews.** The feed is a real, common senior prompt (Twitter/Instagram feed). It has a famous design fork — **fan-out on write vs fan-out on read** — that separates candidates who parrot from those who reason about read/write ratios and celebrity users. This mock rehearses exactly that.

**In real systems.** Ranking as a Strategy, feed generation as an event-driven fan-out, and the push/pull trade-off are the actual architecture of every feed product.

---

## Part 1 — Review Quiz

Answer in `exercises/day49.md` or in chat. **Don't peek at Part 2's solution until you've done the mock.**

### Conceptual

1. Ride sharing: state the concurrency invariant for driver reservation and where it's enforced. Why per-driver lock over a global one?
2. Grid vs quadtree for driver location — when does each win? Why do update-heavy streams favor the grid?
3. Food delivery: why keep `Cart` and `Order` distinct, and what does snapshotting price at checkout prevent?
4. When should a delivery agent be assigned, and what are the two failure modes of getting the timing wrong?
5. Chat: Mediator or Observer for a group room? Where does the *other* pattern also legitimately appear?
6. Why must message delivery state be per-recipient? Give the group scenario that breaks a single flag.
7. Notifications: map each of the five patterns to the one requirement that justifies it.
8. Why is retry a Decorator rather than a method on each channel adapter?
9. State the "delete test" for defending a pattern against "over-engineered."
10. Give one example each of: a pattern that would be soup, and a missing pattern worth adding.

### Rapid pattern recognition (name it or say "none")

11. "Vendors for SMS keep changing; unify their SDKs." → ?
12. "Push fails → SMS → Email." → ?
13. "Dashboard + audit + analytics all react to order shipped." → ?
14. "Fares distance-based now, surge-based later, chosen at runtime." → ?
15. "Trip transitions must reject illegal moves." → ?
16. "We call one provider in one place, forever." → ?
17. "Group members must not reference each other." → ?
18. "Wrap a flaky call with 3 retries + backoff, without editing it." → ?

<details>
<summary><strong>Quiz answer key — open after attempting</strong></summary>

1. Invariant: **a driver is offered/reserved to at most one active request at a time**; enforced in `Driver.reserve()` as an atomic check-and-set under the driver's lock. Per-driver locks serialize only contention on the *same* driver, preserving parallelism across drivers; a global lock serializes all reservations city-wide.
2. Grid: O(1) update/query, simple, wastes space in sparse areas, hot-spots in dense; quadtree: adapts to density but costly updates. Update-heavy driver streams favor the grid because cheap updates dominate.
3. Cart is mutable/pre-commitment; Order is a committed record with a *price snapshot*. Snapshotting prevents a menu price change mid-checkout from altering a placed order.
4. Assign near readiness (PREPARING/READY). Too early → agent idles at the restaurant; too late → food gets cold waiting for an agent.
5. Group room is **Mediator** (peers route through the room). **Observer** also appears for presence changes and read-receipt/delivery fan-out.
6. Per-recipient because in a group, one member can have READ while another is still SENT/DELIVERED; a single flag can't represent divergent progress.
7. Adapter→heterogeneous SDKs; Strategy→channel selection; Decorator→retry/backoff; Chain of Responsibility→fallback order; Observer→domain event triggers.
8. Decorator lets you choose retry per channel and compose (retry + circuit-breaker + logging) without duplicating retry in every adapter; keeps adapters single-responsibility.
9. Delete test: "if requirement R vanished, this pattern would vanish cleanly; R is real, so the pattern is load-bearing."
10. Soup: a Factory/Strategy with one implementation, or an Observer with one fixed observer. Missing: `if provider == ...` chains → Adapter + Strategy.
11. Adapter (+Strategy). 12. Chain of Responsibility (or loop if fixed). 13. Observer. 14. Strategy. 15. State. 16. None. 17. Mediator. 18. Decorator.

</details>

---

## Part 2 — Mock Interview #4 (Timed, 60 min): Design a Social Media Feed

**Instructions:** Set a timer. Follow the 60-minute rubric from `MOCK_INTERVIEW_RUBRIC.md`. Work on paper/whiteboard/editor. **Do not read the solution until your 60 minutes are up.** The interviewer prompt is intentionally vague.

> **Interviewer:** "Design the backend object model for a social media feed. A user opens the app and sees a feed of posts from people they follow, most relevant first. Users can post, follow/unfollow, like, and comment."

### Phase guide (60-min round)

| Phase | Time | What to produce |
|---|---|---|
| Clarification | 0:00–3:00 | Scale? read/write ratio? celebrities? ranking? real-time? |
| Requirements + Use Cases | 3:00–8:00 | Functional list, core flows |
| Entities + Responsibilities | 8:00–15:00 | User, Post, Follow, Feed, Like, Comment; ownership |
| Class Design | 15:00–22:00 | Relationships, interfaces, diagram |
| Core Implementation | 22:00–40:00 | Python: post, follow, feed generation, ranking Strategy |
| Interactions + Edge Cases | 40:00–48:00 | Fan-out sequence, celebrity user, unfollow mid-scroll |
| Extensibility | 48:00–52:00 | New ranking algo, new post type, stories |
| Concurrency | 52:00–56:00 | Concurrent posts + reads; fan-out under threads |
| Trade-offs | 56:00–60:00 | Fan-out on write vs read; ranking; caching |

Mid-mock curveball (introduce at ~35:00, as a real interviewer would): *"One user has 40 million followers. Does your design still work?"*

<details>
<summary><strong>SOLUTION / Model answer — open only after your 60 minutes</strong></summary>

### Clarification (what a strong candidate asks)

- Scale & read/write ratio? (Feeds are **read-heavy**; this drives fan-out choice.)
- Celebrity users with millions of followers? (Breaks naive fan-out-on-write.)
- Ranking: chronological or relevance-scored? Pluggable? (**Strategy**.)
- Real-time push or pull-on-open? (Pull-on-open for LLD; note push.)
- Post types: text/image/video? (Model as a base `Post`, extensible.)
- Bound out: media storage, auth, sharding — acknowledge, then focus on the object model.

> **Bounded scope:** Users follow users. Users create `Post`s. A `Feed` for a user aggregates posts from followees, ranked by a pluggable `RankingStrategy` (default: reverse-chronological; alt: engagement score). Likes and comments attach to posts. **Fan-out on write** with a **fan-out-on-read fallback for celebrity users** (hybrid). In-memory; concurrency-safe timelines.

### Class Modeling (Mermaid)

```mermaid
classDiagram
    class User {
        +str id
        +str name
        +set following
        +set followers
        +Timeline timeline
        +follow(user)
        +unfollow(user)
    }
    class Post {
        +str id
        +User author
        +str content
        +datetime ts
        +int like_count
        +list comments
    }
    class Comment {
        +User author
        +str text
        +datetime ts
    }
    class Timeline {
        -list post_ids
        -Lock lock
        +add(post)
        +recent(n) list
    }
    class RankingStrategy {
        <<interface>>
        +rank(viewer, posts) list
    }
    class ChronologicalRanking
    class EngagementRanking
    class FeedService {
        -RankingStrategy ranking
        -int celebrity_threshold
        +post(author, content) Post
        +get_feed(user, n) list
        -_is_celebrity(user) bool
    }
    class FeedObserver {
        <<interface>>
        +on_new_post(post)
    }

    User --> Timeline
    User o-- User : follows
    Post --> User : author
    Post *-- Comment
    FeedService --> RankingStrategy
    RankingStrategy <|.. ChronologicalRanking
    RankingStrategy <|.. EngagementRanking
    FeedService o-- FeedObserver
```

### Interaction Modeling (Mermaid sequence) — post with hybrid fan-out

```mermaid
sequenceDiagram
    actor Author
    participant FS as FeedService
    participant Post
    participant FollowerTL as Follower Timelines

    Author->>FS: post("hello")
    FS->>Post: create Post
    alt author is NOT a celebrity
        FS->>FollowerTL: fan-out on WRITE (push post_id to each follower)
    else author IS a celebrity
        Note over FS: skip fan-out; followers pull at read time
    end
    FS-->>Author: Post

    Note over FS: later, a viewer opens the app
    participant Viewer
    Viewer->>FS: get_feed(viewer, 20)
    FS->>FollowerTL: read viewer's pushed timeline
    FS->>FS: merge in fresh posts from any celebrity followees (pull)
    FS->>FS: RankingStrategy.rank(viewer, merged)
    FS-->>Viewer: ranked feed
```

### Design Decisions

1. **Hybrid fan-out (the key insight).** Fan-out **on write** for normal users: when they post, push the post id into each follower's `Timeline` — reads are then cheap (feed is precomputed). But a celebrity with 40M followers would trigger 40M writes per post → catastrophic. So for celebrities, fan-out **on read**: don't push; instead, at feed-read time, *pull* the celebrity's recent posts and merge. This is the industry-standard hybrid.
2. **Ranking as Strategy.** `ChronologicalRanking` vs `EngagementRanking` are interchangeable; `FeedService` never hardcodes order. This is the seam for ranking experiments.
3. **Timeline is per-user, lock-guarded.** Concurrent posts fanning into the same follower's timeline must not corrupt it.
4. **Observer for new posts (optional real-time).** A `FeedObserver` can push to connected clients; the pull path works without it.
5. **Post owns its comments/likes.** Comments are composed into the post; like_count is a guarded counter.

### Python Implementation

```python
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import threading
import itertools
import datetime as dt


@dataclass
class Comment:
    author_id: str
    text: str
    ts: dt.datetime = field(default_factory=dt.datetime.utcnow)


class Post:
    _ids = itertools.count(1)

    def __init__(self, author: "User", content: str):
        self.id = f"post-{next(self._ids)}"
        self.author = author
        self.content = content
        self.ts = dt.datetime.utcnow()
        self._likes: set[str] = set()
        self.comments: list[Comment] = []
        self._lock = threading.Lock()

    def like(self, user_id: str) -> None:
        with self._lock:
            self._likes.add(user_id)

    def comment(self, user_id: str, text: str) -> None:
        with self._lock:
            self.comments.append(Comment(user_id, text))

    @property
    def like_count(self) -> int:
        return len(self._likes)

    def engagement_score(self) -> float:
        age_hours = max(0.5, (dt.datetime.utcnow() - self.ts).total_seconds() / 3600)
        return (self.like_count * 2 + len(self.comments) * 3) / age_hours


class Timeline:
    """Per-user precomputed feed (fan-out-on-write target)."""
    def __init__(self):
        self._post_ids: list[str] = []
        self._lock = threading.Lock()

    def add(self, post_id: str) -> None:
        with self._lock:
            self._post_ids.append(post_id)

    def recent(self, n: int) -> list[str]:
        with self._lock:
            return list(reversed(self._post_ids[-n:]))


class User:
    def __init__(self, id: str, name: str):
        self.id = id
        self.name = name
        self.following: set[str] = set()
        self.followers: set[str] = set()
        self.timeline = Timeline()
        self.authored: list[Post] = []
        self._lock = threading.Lock()

    def follow(self, other: "User") -> None:
        with self._lock:
            self.following.add(other.id)
        with other._lock:
            other.followers.add(self.id)

    def unfollow(self, other: "User") -> None:
        with self._lock:
            self.following.discard(other.id)
        with other._lock:
            other.followers.discard(self.id)


class RankingStrategy(ABC):
    @abstractmethod
    def rank(self, viewer: User, posts: list[Post]) -> list[Post]: ...


class ChronologicalRanking(RankingStrategy):
    def rank(self, viewer: User, posts: list[Post]) -> list[Post]:
        return sorted(posts, key=lambda p: p.ts, reverse=True)


class EngagementRanking(RankingStrategy):
    def rank(self, viewer: User, posts: list[Post]) -> list[Post]:
        return sorted(posts, key=lambda p: p.engagement_score(), reverse=True)


class FeedObserver(ABC):
    @abstractmethod
    def on_new_post(self, post: Post) -> None: ...


class FeedService:
    def __init__(self, ranking: RankingStrategy,
                 celebrity_threshold: int = 100_000):
        self.ranking = ranking
        self.celebrity_threshold = celebrity_threshold
        self._users: dict[str, User] = {}
        self._posts: dict[str, Post] = {}
        self._observers: list[FeedObserver] = []

    def register(self, user: User) -> None:
        self._users[user.id] = user

    def add_observer(self, obs: FeedObserver) -> None:
        self._observers.append(obs)

    def _is_celebrity(self, user: User) -> bool:
        return len(user.followers) >= self.celebrity_threshold

    def post(self, author: User, content: str) -> Post:
        post = Post(author, content)
        self._posts[post.id] = post
        author.authored.append(post)
        if not self._is_celebrity(author):
            # fan-out on WRITE: push into each follower's timeline
            for follower_id in author.followers:
                follower = self._users.get(follower_id)
                if follower:
                    follower.timeline.add(post.id)
        # celebrity: skip; followers pull at read time
        for obs in self._observers:
            obs.on_new_post(post)
        return post

    def get_feed(self, user: User, n: int = 20) -> list[Post]:
        # 1) precomputed timeline (from non-celebrity followees, fan-out-on-write)
        ids = user.timeline.recent(n * 2)
        posts = [self._posts[i] for i in ids if i in self._posts]
        # 2) fan-out on READ: pull recent posts from celebrity followees
        for followee_id in user.following:
            followee = self._users.get(followee_id)
            if followee and self._is_celebrity(followee):
                posts.extend(followee.authored[-n:])
        # 3) rank & trim
        ranked = self.ranking.rank(user, posts)
        # de-dup preserving order
        seen, out = set(), []
        for p in ranked:
            if p.id not in seen:
                seen.add(p.id); out.append(p)
        return out[:n]
```

### Code Walkthrough

- **`FeedService.post`** branches on `_is_celebrity`: normal authors push into follower timelines (write-time cost, cheap reads); celebrities skip (avoid the 40M-write storm). This *is* the hybrid.
- **`get_feed`** reads the precomputed timeline **and** pulls celebrity followees' recent posts, merges, ranks via the injected Strategy, de-dupes, trims. Reads pay a small pull cost only for the few celebrities a user follows.
- **`RankingStrategy`** is injected; swap `Chronological` for `Engagement` with no `FeedService` change — the experiment seam.
- **Locks** on `Timeline`, `Post`, and `User` sets make concurrent posts/follows/reads safe.
- **`FeedObserver`** provides the optional real-time push path without complicating the pull path.

### Tests (illustrative)

```python
def _svc(ranking=None):
    return FeedService(ranking or ChronologicalRanking(), celebrity_threshold=3)

def test_fanout_on_write_normal_user():
    svc = _svc()
    alice, bob = User("a", "A"), User("b", "B")
    svc.register(alice); svc.register(bob)
    bob.follow(alice)
    p = svc.post(alice, "hi")
    feed = svc.get_feed(bob)
    assert p in feed

def test_celebrity_uses_fanout_on_read():
    svc = _svc()
    celeb = User("c", "Celeb")
    followers = [User(f"f{i}", f"F{i}") for i in range(4)]  # >= threshold 3
    svc.register(celeb)
    for f in followers:
        svc.register(f); f.follow(celeb)
    assert svc._is_celebrity(celeb)
    p = svc.post(celeb, "big news")
    # not pushed to timelines (fan-out on write skipped)
    assert followers[0].timeline.recent(10) == []
    # but appears at read time via pull
    assert p in svc.get_feed(followers[0])

def test_ranking_strategy_swappable():
    svc = _svc(EngagementRanking())
    a, viewer = User("a", "A"), User("v", "V")
    svc.register(a); svc.register(viewer); viewer.follow(a)
    p1 = svc.post(a, "low"); p2 = svc.post(a, "high")
    p2.like("x"); p2.like("y"); p2.comment("z", "nice")
    feed = svc.get_feed(viewer)
    assert feed[0] is p2   # higher engagement ranks first
```

### Trade-offs (the money discussion)

- **Fan-out on write:** fast reads (precomputed), expensive writes, wasted work for inactive followers, and **fatal for celebrities** (write amplification). 
- **Fan-out on read:** cheap writes, expensive reads (merge many timelines at request time), better for celebrities/inactive users.
- **Hybrid (chosen):** write-fan-out for the common case, read-fan-out for celebrities. Industry standard. The `celebrity_threshold` is the tuning knob.
- **Ranking:** chronological is simple and predictable; engagement ranking drives retention but needs care (feedback loops, freshness decay). Strategy keeps it swappable.
- **Caching:** hot timelines cached; invalidation on new post. Out of LLD scope but name it.
- **Concurrency:** per-object locks here; at scale you'd shard timelines and use append-only logs / async fan-out workers (a thread pool or message queue), preserving the same object seams.

### Self-Scoring — 12-Axis Rubric

Score yourself 1–10 on each; be harsh.

| Axis | Score /10 | Evidence to look for |
|---|---|---|
| Requirements Understanding | | Asked about scale, read/write ratio, celebrities |
| Object Modeling | | User/Post/Timeline/Feed cleanly separated |
| Responsibilities | | Feed generation in FeedService, ranking isolated |
| Abstraction | | RankingStrategy interface, injected |
| SOLID Adherence | | OCP on ranking; SRP on Timeline |
| Patterns (usage + restraint) | | Strategy justified; no soup |
| Interaction Design | | Fan-out sequence correct for both paths |
| Python Implementation | | Runs; locks present; de-dup |
| Concurrency Awareness | | Timeline/Post locks; async fan-out noted |
| Extensibility | | New ranking/post type without core edits |
| Communication | | Named the fan-out fork explicitly |
| Senior-Level Signal | | Spotted celebrity problem before the curveball |

**Overall: ___ / 10.** Use the scoring guidelines in `MOCK_INTERVIEW_RUBRIC.md`.

### Post-Mock Feedback (fill in)

- **What you did well:**
- **What was weak:**
- **What an interviewer would worry about:**
- **How to improve:**
- **One thing to practice next:**

</details>

---

## Definition of Done (Day 49)

- [ ] Review quiz completed and self-checked against the key.
- [ ] 60-minute timed mock completed *without* peeking; the celebrity/fan-out fork was reasoned about.
- [ ] Self-scored on the 12-axis rubric with written feedback.
- [ ] Weakest 2 axes logged in `DESIGN_JOURNAL.md` for spaced-repetition review.
- [ ] `PROGRESS.md` updated: Week 7 complete.

**Week 7 complete.** You've designed five platforms and can defend pattern choices with the delete-test. Next up: **Week 8 — System-level OOD + final mocks.**
