from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import random


class WordListRepository:
    """Loads, cleans, and lists word dictionaries stored in the data directory."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)

    def list_available(self) -> list[str]:
        """Returns sorted filenames of all .txt wordlists in data_dir."""
        if not self.data_dir.is_dir():
            return []
        return sorted(path.name for path in self.data_dir.glob("*.txt") if path.is_file())

    def load(self, filename: str = "wordlist_pl.txt") -> list[str]:
        """
        Reads a wordlist file and normalizes entries:
        - strips whitespace and skips blank/comment lines
        - replaces underscores with spaces
        - converts to uppercase and deduplicates while preserving order
        """
        if Path(filename).name != filename or not filename.endswith(".txt"):
            raise ValueError(f"Invalid wordlist filename: '{filename}'")

        file_path = self.data_dir / filename
        if not file_path.is_file():
            raise FileNotFoundError(
                f"Wordlist '{filename}' not found in {self.data_dir}."
            )

        seen: set[str] = set()
        cleaned: list[str] = []

        for raw_line in file_path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue

            normalized = " ".join(line.replace("_", " ").split()).upper()
            if normalized and normalized not in seen:
                seen.add(normalized)
                cleaned.append(normalized)

        return cleaned


@dataclass(frozen=True)
class WordBoard:
    """Represents a 5x5 Codenames word grid drawn from a wordlist."""

    GRID_SIZE = 5
    TOTAL_WORDS = GRID_SIZE * GRID_SIZE

    words: list[str]
    source: str = ""

    @classmethod
    def from_words(cls, word_pool: list[str], source: str = "") -> WordBoard:
        if len(word_pool) < cls.TOTAL_WORDS:
            raise ValueError(
                f"Wordlist must contain at least {cls.TOTAL_WORDS} unique words "
                f"(found {len(word_pool)})."
            )
        selected = random.sample(word_pool, cls.TOTAL_WORDS)
        return cls(words=selected, source=source)

    @property
    def grid(self) -> list[list[str]]:
        return [
            self.words[i : i + self.GRID_SIZE]
            for i in range(0, len(self.words), self.GRID_SIZE)
        ]

    def to_dict(self) -> dict[str, object]:
        return {
            "source": self.source,
            "words": self.words,
            "grid": self.grid,
        }
