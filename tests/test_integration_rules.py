import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.rate_limit import RateLimiter


def drain_join_handshake(ws) -> None:
    ws.receive_json()
    ws.receive_json()


def test_invalid_room_rejected() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=bad%20room&user=Guest-0001") as ws:
        event = ws.receive_json()
        assert event["type"] == "error"
        assert event["payload"]["reason"] == "invalid_room"


def test_cross_room_isolation() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=Guest-0001") as wa:
        drain_join_handshake(wa)
        with client.websocket_connect("/ws?room=b&user=Guest-0002") as wb:
            drain_join_handshake(wb)
            wa.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "a",
                        "user": "Guest-0001",
                        "content": "hello",
                        "client_msg_id": "x1",
                    },
                }
            )
            event_a = wa.receive_json()
            assert event_a["type"] == "new_message"
            assert event_a["payload"]["content"] == "hello"
            wb.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "b",
                        "user": "Guest-0002",
                        "content": "only-b",
                        "client_msg_id": "x2",
                    },
                }
            )
            event_b = wb.receive_json()
            assert event_b["type"] == "new_message"
            assert event_b["payload"]["content"] == "only-b"


@pytest.mark.parametrize(
    "content",
    ["", " ", "x" * 501],
    ids=["empty", "whitespace_only", "over_500_chars"],
)
def test_invalid_content_rejected(content: str) -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=rules&user=Guest-0001") as ws:
        drain_join_handshake(ws)
        ws.send_json(
            {
                "type": "send_message",
                "payload": {
                    "room": "rules",
                    "user": "Guest-0001",
                    "content": content,
                    "client_msg_id": "bad-content",
                },
            }
        )
        rejected = ws.receive_json()
    assert rejected["type"] == "message_rejected"
    assert rejected["payload"]["reason"] == "invalid_content"


def test_history_capped_at_50(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(RateLimiter, "allow", lambda self, key, now: True)
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=histcap&user=Guest-0001") as ws:
        drain_join_handshake(ws)
        for index in range(52):
            ws.send_json(
                {
                    "type": "send_message",
                    "payload": {
                        "room": "histcap",
                        "user": "Guest-0001",
                        "content": f"msg-{index}",
                        "client_msg_id": f"h{index}",
                    },
                }
            )
            event = ws.receive_json()
            assert event["type"] == "new_message"
    with client.websocket_connect("/ws?room=histcap&user=Guest-0002") as ws2:
        join_ack = ws2.receive_json()
        history = ws2.receive_json()
    assert join_ack["type"] == "join_ack"
    assert history["type"] == "history"
    messages = history["payload"]["messages"]
    assert len(messages) == 50
    assert messages[0]["content"] == "msg-2"
    assert messages[-1]["content"] == "msg-51"