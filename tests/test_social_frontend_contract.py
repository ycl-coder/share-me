from pathlib import Path


def test_message_alignment_and_precheck_hooks() -> None:
    js = Path("static/chat.js").read_text(encoding="utf-8")
    css = Path("static/style.css").read_text(encoding="utf-8")
    assert "mine" in js and "theirs" in js
    assert ".message-list li.mine" in css
    assert "banned_words.txt" in js
    assert "containsBannedWords" in js or "bannedWords" in js


def test_mention_ui_hooks_exist() -> None:
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert 'id="mention-popup"' in html
    assert "mention-popup" in js
    assert "renderMentionCandidates" in js or "showMentionPopup" in js
    assert "highlightMentions" in js or "mention" in js


def test_tab_title_flash_hooks_exist() -> None:
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert "visibilitychange" in js
    assert "有新消息" in js
    assert "document.hidden" in js


def test_reaction_and_marquee_hooks_exist() -> None:
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert 'id="announcement-marquee"' in html
    assert 'data-kind="like"' in js or "flower" in js
    assert '"type": "react"' in js or 'type: "react"' in js or "type: 'react'" in js
    assert "announcement" in js