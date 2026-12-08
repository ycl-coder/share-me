from pathlib import Path

from app.filter import SensitiveWordFilter, load_banned_words
from app.rate_limit import RateLimiter


def test_load_banned_words_from_file(tmp_path: Path) -> None:
    path = tmp_path / "words.txt"
    path.write_text("badword\nSpamLink\n\nabuse\n", encoding="utf-8")
    words = load_banned_words(path)
    assert words == {"badword", "spamlink", "abuse"}
    checker = SensitiveWordFilter.from_file(path)
    assert checker.contains_banned_words("click SPAMLINK now")


def test_sensitive_word_filter_case_insensitive() -> None:
    checker = SensitiveWordFilter({"badword"})
    assert checker.contains_banned_words("this has BADWORD inside")
    assert not checker.contains_banned_words("clean message")


def test_rate_limiter_three_per_second() -> None:
    limiter = RateLimiter(max_events=3, window_seconds=1.0)
    now = 100.0
    assert limiter.allow("c1", now)
    assert limiter.allow("c1", now + 0.1)
    assert limiter.allow("c1", now + 0.2)
    assert not limiter.allow("c1", now + 0.3)
    assert limiter.allow("c1", now + 1.1)


def test_rate_limiter_evict_removes_key() -> None:
    limiter = RateLimiter(max_events=3, window_seconds=1.0)
    now = 100.0
    assert limiter.allow("gone", now)
    assert limiter.allow("gone", now + 0.1)
    assert limiter.allow("gone", now + 0.2)
    assert not limiter.allow("gone", now + 0.3)
    limiter.evict("gone")
    assert limiter.allow("gone", now + 0.35)