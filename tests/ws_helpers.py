"""Shared helpers for WebSocket integration tests."""


def drain_join_handshake(ws) -> None:
    """Consume join_ack, history, and presence after a successful /ws connect."""
    join_ack = ws.receive_json()
    history = ws.receive_json()
    presence = ws.receive_json()
    assert join_ack["type"] == "join_ack"
    assert history["type"] == "history"
    assert presence["type"] == "presence"


def drain_peer_join_notices(ws) -> None:
    """Consume user_joined and presence delivered to an existing room peer."""
    joined = ws.receive_json()
    presence = ws.receive_json()
    assert joined["type"] == "user_joined"
    assert presence["type"] == "presence"
