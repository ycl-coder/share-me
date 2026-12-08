from pathlib import Path


def test_readme_has_run_and_test_instructions() -> None:
    content = Path("README.md").read_text(encoding="utf-8")
    assert "uvicorn app.main:app --reload" in content
    assert "uvicorn app.main:app --host 0.0.0.0 --port 8000" in content
    assert "pytest -v" in content
    assert "Known Limitations" in content
    assert "announcement" in content
    assert "react" in content