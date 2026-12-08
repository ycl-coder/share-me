from pathlib import Path


def test_chat_js_skips_rejoin_when_same_room_open() -> None:
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert "readyState === WebSocket.OPEN" in js
    assert "已在该房间" in js
    assert "function connectRoom" in js