class SensitiveWordFilter:
    def __init__(self, words: set[str]) -> None:
        self._words = {word.lower() for word in words if word.strip()}

    def contains_banned_words(self, text: str) -> bool:
        normalized = text.strip().lower()
        return any(word in normalized for word in self._words)