"""Shared helpers for WebSocket integration tests."""


def drain_join_handshake(ws) -> None:
    """Consume join_ack and history events after a successful /ws connect."""
    ws.receive_json()
    ws.receive_json()