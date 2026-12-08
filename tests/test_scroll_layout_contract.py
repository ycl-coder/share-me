"""CSS contract: message list scrolls inside the grid; composer stays pinned."""
from __future__ import annotations

import re
from pathlib import Path


def _rule_bodies(css: str, selector: str) -> list[str]:
    """Return declaration bodies for each rule block whose selector list includes selector."""
    bodies: list[str] = []
    for match in re.finditer(r"([^{]+)\{([^}]*)\}", css):
        parts = [part.strip() for part in match.group(1).split(",")]
        if selector in parts:
            bodies.append(match.group(2))
    return bodies


def _any_block_has_all(css: str, selector: str, *needles: str) -> bool:
    bodies = _rule_bodies(css, selector)
    if not bodies:
        return False
    return any(all(needle in body for needle in needles) for body in bodies)


def test_message_list_is_internally_scrollable() -> None:
    css = Path("static/style.css").read_text(encoding="utf-8")
    assert "#message-list" in Path("static/index.html").read_text(encoding="utf-8") or ".message-list" in css

    assert _any_block_has_all(
        css,
        ".chat-stage",
        "grid-template-rows: auto 1fr auto",
        "height: calc(100vh - 2rem)",
        "overflow: hidden",
    ), ".chat-stage must use a fixed three-row grid with constrained height"

    assert _any_block_has_all(
        css,
        ".chat-body",
        "min-height: 0",
        "overflow: hidden",
    ), ".chat-body must allow the middle row to shrink and clip overflow"

    assert _any_block_has_all(
        css,
        ".message-list",
        "overflow-y: auto",
        "min-height: 0",
        "height: 100%",
    ), ".message-list must scroll internally within the grid cell"

    assert _any_block_has_all(
        css,
        ".composer",
        "flex-shrink: 0",
    ), ".composer must not shrink out of the bottom grid row"


def test_disguise_skins_keep_chat_body_on_flexible_row() -> None:
    """IDE/Word show .skin-chrome as a fourth grid child; middle row must stay 1fr."""
    css = Path("static/style.css").read_text(encoding="utf-8")
    for skin in ("ide", "word"):
        selector = f'body[data-skin="{skin}"] .chat-stage'
        assert _any_block_has_all(
            css,
            selector,
            "grid-template-rows: auto auto 1fr auto",
        ), (
            f"{skin} skin must use a four-row grid so .chat-body keeps the flexible row "
            "when .skin-chrome is display:block"
        )
        assert _any_block_has_all(
            css,
            f'body[data-skin="{skin}"] .skin-chrome',
            "display: block",
        ), f"{skin} skin must show decorative chrome without breaking scroll layout"

    assert _any_block_has_all(
        css,
        ".chat-body",
        "min-height: 0",
        "overflow: hidden",
    ), ".chat-body overflow chain must remain intact for disguise skins"