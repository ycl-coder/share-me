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
