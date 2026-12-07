from pathlib import Path


def test_readme_has_run_and_test_instructions() -> None:
    content = Path("README.md").read_text(encoding="utf-8")
    assert "uvicorn app.main:app --reload" in content
    assert "pytest -v" in content
    assert "Known Limitations" in content