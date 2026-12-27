from __future__ import annotations

from typing import Any

from .boards import Board, ClassicBoard, DuetBoard


class BoardFactory:
    """Factory responsible for instantiating boards by game mode."""

    _MODES: dict[str, type[Board]] = {
        "classic": ClassicBoard,
        "duet": DuetBoard,
    }

    @classmethod
    def create(cls, mode: str, **kwargs: Any) -> Board:
        key = mode.strip().lower()
        if key not in cls._MODES:
            available = ", ".join(cls._MODES.keys())
            raise ValueError(f"Unknown mode '{mode}'. Available modes: {available}.")
        return cls._MODES[key](**kwargs)

