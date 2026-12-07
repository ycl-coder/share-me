import re

from app.models import normalize_guest_name, validate_room_name


def test_validate_room_name() -> None:
    assert validate_room_name("room-1")
    assert validate_room_name("room_1")
    assert not validate_room_name("")
    assert not validate_room_name("a" * 31)
    assert not validate_room_name("bad room")


def test_normalize_guest_name() -> None:
    user = normalize_guest_name("guest")
    assert re.fullmatch(r"Guest-[A-Za-z0-9]{4}", user)