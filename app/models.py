import random
import re
import string
from datetime import datetime, timezone

from pydantic import BaseModel, Field

ROOM_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,30}$")


class ChatEnvelope(BaseModel):
    type: str
    payload: dict


class ChatMessage(BaseModel):
    message_id: str
    room: str
    user: str
    content: str = Field(min_length=1, max_length=500)
    server_timestamp: str
    mentions: list[str] = Field(default_factory=list)


def validate_room_name(room: str) -> bool:
    return bool(ROOM_PATTERN.fullmatch(room))


def normalize_guest_name(raw: str) -> str:
    _ = raw
    suffix = "".join(random.choices(string.ascii_letters + string.digits, k=4))
    return f"Guest-{suffix}"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()