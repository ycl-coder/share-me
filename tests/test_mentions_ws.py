from fastapi.testclient import TestClient

from app.main import create_app
from app.room_manager import RoomManager
from tests.ws_helpers import drain_peer_join_notices


def test_normalize_mentions_keeps_online_room_members_only() -> None:
    manager = RoomManager()
    manager.join("lobby", "Guest-aaaa", "c1")
    manager.join("lobby", "Guest-bbbb", "c2")
    assert manager.normalize_mentions(
        "lobby", ["Guest-bbbb", "Guest-zzzz", "Guest-bbbb"]
    ) == ["Guest-bbbb"]
    assert manager.is_user_online("Guest-aaaa")
    assert not manager.is_user_online("Guest-zzzz")


def test_ws_send_message_includes_normalized_mentions() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=a") as ws1:
        ack1 = ws1.receive_json()
        ws1.receive_json()
        ws1.receive_json()
        user1 = ack1["payload"]["user"]
        assert ack1["type"] == "join_ack"
        with client.websocket_connect("/ws?room=lobby&user=b") as ws2:
            ack2 = ws2.receive_json()
            ws2.receive_json()
            ws2.receive_json()
            user2 = ack2["payload"]["user"]
            assert ack2["type"] == "join_ack"
            drain_peer_join_notices(ws1)
            ws1.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "lobby",
                        "user": user1,
                        "content": f"hi @{user2}",
                        "client_msg_id": "m1",
                        "mentions": [user2, "Guest-zzzz"],
                    },
                }
            )
            event = ws1.receive_json()
    assert event["type"] == "new_message"
    assert event["payload"]["mentions"] == [user2]