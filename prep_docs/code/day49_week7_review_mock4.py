"""Auto-extracted runnable code from day49_week7_review_mock4.md.
Source of truth is the lesson markdown; this is for hands-on running.
"""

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
