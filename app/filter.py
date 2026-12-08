from pathlib import Path


def load_banned_words(path: Path) -> set[str]:
    if not path.exists():
        return set()
    words: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        word = line.strip().lower()
        if word and not word.startswith("#"):
            words.add(word)
    return words


class SensitiveWordFilter:
    def __init__(self, words: set[str]) -> None:
        self._words = {word.lower() for word in words if word.strip()}

    @classmethod
    def from_file(cls, path: Path) -> "SensitiveWordFilter":
        return cls(load_banned_words(path))

    def contains_banned_words(self, text: str) -> bool:
        normalized = text.strip().lower()
        return any(word in normalized for word in self._words)

    def words(self) -> set[str]:
        return set(self._words)