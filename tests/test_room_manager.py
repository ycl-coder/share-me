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


def test_message_store_isolates_history_per_room() -> None:
    store = MessageStore()
    store.append(
        "lobby",
        ChatMessage(
            message_id="lobby-1",
            room="lobby",
            user="Guest-0001",
            content="hello lobby",
            server_timestamp="2026-01-01T00:00:00+00:00",
        ),
    )
    store.append(
        "office",
        ChatMessage(
            message_id="office-1",
            room="office",
            user="Guest-0002",
            content="hello office",
            server_timestamp="2026-01-01T00:01:00+00:00",
        ),
    )
    lobby_recent = store.recent("lobby")
    office_recent = store.recent("office")
    assert len(lobby_recent) == 1
    assert len(office_recent) == 1
    assert lobby_recent[0].message_id == "lobby-1"
    assert office_recent[0].message_id == "office-1"
    assert store.recent("unknown") == []


def test_room_manager_join_leave_and_cleanup() -> None:
    manager = RoomManager()
    manager.join("lobby", "Guest-0001", "c1")
    manager.join("lobby", "Guest-0002", "c2")
    assert sorted(manager.members("lobby")) == ["Guest-0001", "Guest-0002"]
    manager.leave("lobby", "c1")
    manager.leave("lobby", "c2")
    assert manager.active_rooms() == []


def test_room_manager_leave_returns_remaining_members() -> None:
    manager = RoomManager()
    manager.join("lobby", "Guest-0001", "c1")
    manager.join("lobby", "Guest-0002", "c2")
    remaining = manager.leave("lobby", "c1")
    assert remaining == ["Guest-0002"]
    assert sorted(manager.members("lobby")) == ["Guest-0002"]
    assert manager.active_rooms() == ["lobby"]


def test_room_manager_summaries_and_presence() -> None:
    manager = RoomManager()
    manager.join("lobby", "Guest-0001", "c1")
    manager.join("office", "Guest-0002", "c2")
    summaries = manager.summaries()
    assert summaries == [
        {
            "name": "lobby",
            "online_count": 1,
            "members": ["Guest-0001"],
        },
        {
            "name": "office",
            "online_count": 1,
            "members": ["Guest-0002"],
        },
    ]
    assert manager.presence("lobby")["online_count"] == 1
    assert manager.online_count("office") == 1