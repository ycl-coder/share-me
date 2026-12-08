from pathlib import Path


def test_skin_selector_and_persistence_contract() -> None:
    html = Path("static/index.html").read_text(encoding="utf-8")
    js = Path("static/chat.js").read_text(encoding="utf-8")
    assert 'id="skin-select"' in html
    assert 'value="default"' in html
    assert 'value="ide"' in html
    assert 'value="word"' in html
    assert "shareme.skin" in js
    assert "dataset.skin" in js
    assert "function normalizeSkin" in js
    assert "function applySkin" in js