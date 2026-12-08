from pathlib import Path


def test_index_contains_room_and_message_sections() -> None:
    html = Path("static/index.html").read_text(encoding="utf-8")
    assert 'id="room-name"' in html
    assert 'id="message-list"' in html
    assert 'id="message-input"' in html
    assert 'id="send-button"' in html
    assert 'id="room-list"' in html
    assert 'id="member-list"' in html
    assert 'id="online-count"' in html
    assert 'id="skin-select"' in html
    assert 'id="announcement-marquee"' in html
    assert 'id="announcement-text"' in html


def test_chat_js_dual_check_precheck_before_send() -> None:
    """Client mirrors banned-word list and blocks send before WebSocket payload."""
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert "loadBannedWords" in js
    assert "containsBannedWords" in js
    assert "contains_banned_words" in js
    assert "activeUser" in js


def test_chat_js_reaction_and_announcement_handlers() -> None:
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert "sendReact" in js
    assert "enqueueAnnouncement" in js
    assert "pumpAnnouncement" in js
    assert "react_rejected" in js
