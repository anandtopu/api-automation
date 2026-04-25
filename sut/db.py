"""In-memory data store for the SUT.

Deliberately not SQLite — keeping it pure-Python avoids cross-platform file
locking issues during parallel test runs and makes the SUT trivially
restartable. Real systems use a real DB; this one doesn't need to.
"""

from __future__ import annotations

import threading
from itertools import count
from typing import Any


class InMemoryStore:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._users: dict[int, dict[str, Any]] = {}
        self._posts: dict[int, dict[str, Any]] = {}
        self._user_ids = count(1)
        self._post_ids = count(1)
        self._seed()

    def _seed(self) -> None:
        # Stable seed data so deterministic GET-by-id tests always pass on a fresh boot.
        self.create_user({"name": "Alice", "email": "alice@example.com", "role": "admin"})
        self.create_user({"name": "Bob", "email": "bob@example.com", "role": "user"})

    # ── Users ──
    def create_user(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            uid = next(self._user_ids)
            user = {"id": uid, **payload}
            self._users[uid] = user
            return user

    def get_user(self, uid: int) -> dict[str, Any] | None:
        return self._users.get(uid)

    def list_users(self) -> list[dict[str, Any]]:
        return list(self._users.values())

    def update_user(self, uid: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        with self._lock:
            if uid not in self._users:
                return None
            self._users[uid].update(payload)
            return self._users[uid]

    def delete_user(self, uid: int) -> bool:
        with self._lock:
            return self._users.pop(uid, None) is not None

    # ── Posts (used to demonstrate nested resources) ──
    def create_post(self, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            pid = next(self._post_ids)
            post = {"id": pid, **payload}
            self._posts[pid] = post
            return post

    def list_posts(self, author_id: int | None = None) -> list[dict[str, Any]]:
        if author_id is None:
            return list(self._posts.values())
        return [p for p in self._posts.values() if p.get("author_id") == author_id]

    def reset(self) -> None:
        """Wipe + reseed. Exposed via /admin/reset for test-controlled isolation."""
        with self._lock:
            self._users.clear()
            self._posts.clear()
            self._user_ids = count(1)
            self._post_ids = count(1)
            self._seed()


store = InMemoryStore()
