from fastapi.testclient import TestClient

from app.main import create_app


def _join(ws):
    ack = ws.receive_json()
    ws.receive_json()
    ws.receive_json()
    return ack["payload"]["user"]


def test_react_flower_broadcasts_announcement_across_rooms() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=u1") as wa:
        user_a = _join(wa)
        with client.websocket_connect("/ws?room=b&user=u2") as wb:
            user_b = _join(wb)
            wa.send_json(
                {
                    "type": "react",
                    "payload": {"kind": "flower", "target_user": user_b},
                }
            )
            ann_a = wa.receive_json()
            ann_b = wb.receive_json()
    assert ann_a["type"] == "announcement"
    assert ann_b["type"] == "announcement"
    assert ann_a["payload"]["kind"] == "flower"
    assert ann_a["payload"]["from_user"] == user_a
    assert ann_a["payload"]["target_user"] == user_b
    assert "花" in ann_a["payload"]["text"]


def test_react_self_rejected() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=u1") as wa:
        user_a = _join(wa)
        wa.send_json(
            {"type": "react", "payload": {"kind": "like", "target_user": user_a}}
        )
        event = wa.receive_json()
    assert event["type"] == "react_rejected"
    assert event["payload"]["reason"] == "self_target"


def test_react_offline_rejected() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=u1") as wa:
        _join(wa)
        wa.send_json(
            {
                "type": "react",
                "payload": {"kind": "like", "target_user": "Guest-zzzz"},
            }
        )
        event = wa.receive_json()
    assert event["type"] == "react_rejected"
    assert event["payload"]["reason"] == "target_offline"


def test_react_invalid_kind_rejected() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=u1") as wa:
        _join(wa)
        with client.websocket_connect("/ws?room=b&user=u2") as wb:
            user_b = _join(wb)
            wa.send_json(
                {
                    "type": "react",
                    "payload": {"kind": "poke", "target_user": user_b},
                }
            )
            event = wa.receive_json()
    assert event["type"] == "react_rejected"
    assert event["payload"]["reason"] == "invalid_kind"


def test_react_rate_limited() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=a&user=u1") as wa:
        _join(wa)
        with client.websocket_connect("/ws?room=b&user=u2") as wb:
            user_b = _join(wb)
            for _ in range(2):
                wa.send_json(
                    {
                        "type": "react",
                        "payload": {"kind": "like", "target_user": user_b},
                    }
                )
                assert wa.receive_json()["type"] == "announcement"
                assert wb.receive_json()["type"] == "announcement"
            wa.send_json(
                {
                    "type": "react",
                    "payload": {"kind": "like", "target_user": user_b},
                }
            )
            event = wa.receive_json()
    assert event["type"] == "react_rejected"
    assert event["payload"]["reason"] == "rate_limited"