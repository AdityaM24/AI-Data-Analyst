"""
Cache Manager
=============
Simple TTL-based in-memory cache for repeated query results.
Prevents duplicate LLM calls and database hits for identical questions
within the TTL window.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class _CacheEntry:
    value:      Any
    created_at: float = field(default_factory=time.monotonic)


class QueryCache:
    """
    Lightweight TTL cache keyed on question hash.

    Usage::

        cache = QueryCache(ttl_seconds=300)
        key = cache.make_key("Top products this month")
        result = cache.get(key)
        if result is None:
            result = expensive_computation()
            cache.set(key, result)
    """

    def __init__(self, ttl_seconds: int = 300):
        self._store: dict[str, _CacheEntry] = {}
        self.ttl    = ttl_seconds
        self._hits  = 0
        self._misses = 0

    # Public API
    @staticmethod
    def make_key(question: str) -> str:
        """SHA-256 hash of the lower-cased, stripped question text."""
        normalized = question.strip().lower()
        return hashlib.sha256(normalized.encode()).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        """Return cached value if it exists and hasn't expired, else None."""
        entry = self._store.get(key)
        if entry is None:
            self._misses += 1
            return None
        if time.monotonic() - entry.created_at > self.ttl:
            del self._store[key]
            self._misses += 1
            return None
        self._hits += 1
        return entry.value

    def set(self, key: str, value: Any) -> None:
        """Store a value under the given key."""
        self._store[key] = _CacheEntry(value=value)

    def invalidate(self, key: str) -> None:
        """Remove a specific key from the cache."""
        self._store.pop(key, None)

    def clear(self) -> None:
        """Flush the entire cache."""
        self._store.clear()
        self._hits = 0
        self._misses = 0

    def stats(self) -> dict:
        """Return cache statistics."""
        return {
            "size":   len(self._store),
            "hits":   self._hits,
            "misses": self._misses,
            "ttl_s":  self.ttl,
        }

    def evict_expired(self) -> int:
        """Remove all expired entries. Returns count removed."""
        now = time.monotonic()
        expired = [k for k, v in self._store.items() if now - v.created_at > self.ttl]
        for k in expired:
            del self._store[k]
        return len(expired)


# Module-level singleton
query_cache = QueryCache(ttl_seconds=int(__import__("os").getenv("CACHE_TTL_SECONDS", "300")))
