from fastapi.testclient import TestClient

from app.main import create_app
from tests.ws_helpers import drain_join_handshake, drain_peer_join_notices


def test_ws_join_and_history() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws:
        join_ack = ws.receive_json()
        history = ws.receive_json()
        presence = ws.receive_json()
    assert join_ack["type"] == "join_ack"
    assert join_ack["payload"]["presence"]["online_count"] == 1
    assert history["type"] == "history"
    assert history["payload"]["messages"] == []
    assert presence["type"] == "presence"
    assert presence["payload"]["online_count"] == 1


def test_ws_invalid_room_returns_error() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=bad%20room&user=Guest-0001") as ws:
        event = ws.receive_json()
    assert event["type"] == "error"
    assert event["payload"]["reason"] == "invalid_room"


def test_ws_new_message_broadcast_to_peer_in_same_room() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws1:
        drain_join_handshake(ws1)
        with client.websocket_connect("/ws?room=lobby&user=Guest-0002") as ws2:
            drain_join_handshake(ws2)
            drain_peer_join_notices(ws1)
            ws1.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "lobby",
                        "user": "ignored",
                        "content": "hello peers",
                        "client_msg_id": "m1",
                    },
                }
            )
            sender_evt = ws1.receive_json()
            peer_evt = ws2.receive_json()
    assert sender_evt["type"] == "new_message"
    assert peer_evt["type"] == "new_message"
    assert sender_evt["payload"]["content"] == "hello peers"
    assert peer_evt["payload"]["content"] == "hello peers"
    assert sender_evt["payload"]["message_id"] == peer_evt["payload"]["message_id"]


def test_ws_rate_limited_rejection() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws:
        drain_join_handshake(ws)
        for index in range(3):
            ws.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "lobby",
                        "user": "Guest-0001",
                        "content": f"msg-{index}",
                        "client_msg_id": f"m{index}",
                    },
                }
            )
            event = ws.receive_json()
            assert event["type"] == "new_message"
        ws.send_json(
            {
                "type": "send_message",
                "payload": {
                    "room": "lobby",
                    "user": "Guest-0001",
                    "content": "one-too-many",
                    "client_msg_id": "m-overflow",
                },
            }
        )
        rejected = ws.receive_json()
    assert rejected["type"] == "message_rejected"
    assert rejected["payload"]["reason"] == "rate_limited"


def test_sensitive_word_is_rejected_for_sender_only() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws1:
        drain_join_handshake(ws1)
        with client.websocket_connect("/ws?room=lobby&user=Guest-0002") as ws2:
            drain_join_handshake(ws2)
            drain_peer_join_notices(ws1)
            ws1.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "lobby",
                        "user": "Guest-0001",
                        "content": "contains badword",
                        "client_msg_id": "m1",
                    },
                }
            )
            event = ws1.receive_json()
            assert event["type"] == "message_rejected"
            assert event["payload"]["reason"] == "contains_banned_words"
            ws2.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "lobby",
                        "user": "Guest-0002",
                        "content": "peer-check",
                        "client_msg_id": "m2",
                    },
                }
            )
            peer_event = ws2.receive_json()
            assert peer_event["type"] == "new_message"
            assert peer_event["payload"]["content"] == "peer-check"
            assert "badword" not in peer_event["payload"]["content"]