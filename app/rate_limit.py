from collections import defaultdict, deque


class RateLimiter:
    def __init__(self, max_events: int = 3, window_seconds: float = 1.0) -> None:
        self._max_events = max_events
        self._window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, now_seconds: float) -> bool:
        bucket = self._events[key]
        cutoff = now_seconds - self._window_seconds
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self._max_events:
            return False
        bucket.append(now_seconds)
        return True

    def evict(self, key: str) -> None:
        """Remove rate-limit state for a disconnected connection key."""
        self._events.pop(key, None)