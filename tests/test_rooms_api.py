from fastapi.testclient import TestClient

from app.main import create_app
from tests.ws_helpers import drain_join_handshake


def test_rooms_api_empty_initially() -> None:
    client = TestClient(create_app())
    response = client.get("/api/rooms")
    assert response.status_code == 200
    assert response.json() == {"rooms": []}


def test_rooms_api_lists_active_rooms_with_counts() -> None:
    client = TestClient(create_app())
    with client.websocket_connect("/ws?room=lobby&user=Guest-0001") as ws1:
        drain_join_handshake(ws1)
        with client.websocket_connect("/ws?room=lobby&user=Guest-0002") as ws2:
            drain_join_handshake(ws2)
            with client.websocket_connect("/ws?room=office&user=Guest-0003") as ws3:
                drain_join_handshake(ws3)
                response = client.get("/api/rooms")
                assert response.status_code == 200
                rooms = {item["name"]: item for item in response.json()["rooms"]}
                assert rooms["lobby"]["online_count"] == 2
                assert rooms["office"]["online_count"] == 1
                assert len(rooms["lobby"]["members"]) == 2
