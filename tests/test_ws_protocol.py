from fastapi.testclient import TestClient

from app.main import create_app


def test_ws_join_and_history() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws:
        join_ack = ws.receive_json()
        history = ws.receive_json()
    assert join_ack["type"] == "join_ack"
    assert history["type"] == "history"
    assert history["payload"]["messages"] == []


def test_sensitive_word_is_rejected_for_sender_only() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws1:
        ws1.receive_json()
        ws1.receive_json()
        with client.websocket_connect("/ws?room=lobby&user=Guest-0002") as ws2:
            ws2.receive_json()
            ws2.receive_json()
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