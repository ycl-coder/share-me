from collections import defaultdict, deque

from app.models import ChatMessage


class MessageStore:
    def __init__(self, limit: int = 50) -> None:
        self._limit = limit
        self._messages: dict[str, deque[ChatMessage]] = defaultdict(
            lambda: deque(maxlen=self._limit)
        )

    def append(self, room: str, msg: ChatMessage) -> None:
        self._messages[room].append(msg)

    def recent(self, room: str) -> list[ChatMessage]:
        return list(self._messages.get(room, []))