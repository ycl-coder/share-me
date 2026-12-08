from pathlib import Path


def test_message_alignment_and_precheck_hooks() -> None:
    js = Path("static/chat.js").read_text(encoding="utf-8")
    css = Path("static/style.css").read_text(encoding="utf-8")
    assert "mine" in js and "theirs" in js
    assert ".message-list li.mine" in css
    assert "banned_words.txt" in js
    assert "containsBannedWords" in js or "bannedWords" in js