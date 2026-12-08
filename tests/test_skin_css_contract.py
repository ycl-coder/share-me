from pathlib import Path


def test_skin_css_overrides_exist() -> None:
    css = Path("static/style.css").read_text(encoding="utf-8")
    assert 'body[data-skin="ide"]' in css
    assert 'body[data-skin="word"]' in css
    assert "--bg" in css