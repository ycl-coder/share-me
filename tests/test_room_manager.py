from app.message_store import MessageStore
from app.models import ChatMessage
from app.room_manager import RoomManager


def test_message_store_caps_to_50() -> None:
    store = MessageStore(limit=50)
    for i in range(52):
        store.append(
            "lobby",
            ChatMessage(
                message_id=str(i),
                room="lobby",
                user="Guest-0001",
                content=f"m{i}",
                server_timestamp="2026-01-01T00:00:00+00:00",
            ),
        )
    recent = store.recent("lobby")
    assert len(recent) == 50
    assert recent[0].message_id == "2"
    assert recent[-1].message_id == "51"


def test_room_manager_join_leave_and_cleanup() -> None:
    manager = RoomManager()
    manager.join("lobby", "Guest-0001", "c1")
    manager.join("lobby", "Guest-0002", "c2")
    assert sorted(manager.members("lobby")) == ["Guest-0001", "Guest-0002"]
    manager.leave("lobby", "c1")
    manager.leave("lobby", "c2")
    assert manager.active_rooms() == []