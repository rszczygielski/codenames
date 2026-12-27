from __future__ import annotations

from enum import Enum


class TileType(Enum):
    """Represents a single key-card tile with terminal and RGB styling."""

    RED = ("R", "\033[41;97m", (209, 52, 56))
    BLUE = ("B", "\033[44;97m", (42, 108, 189))
    GREEN = ("G", "\033[42;97m", (58, 157, 79))
    ASSASSIN = ("X", "\033[40;97m", (34, 34, 38))
    NEUTRAL = ("-", "\033[43;30m", (217, 198, 165))

    def __init__(self, symbol: str, ansi_code: str, rgb: tuple[int, int, int]) -> None:
        self.symbol = symbol
        self.ansi_code = ansi_code
        self.rgb = rgb

    def format_terminal(self, use_colors: bool = True) -> str:
        """Formats the tile for console output."""
        if not use_colors:
            return f"[{self.symbol}]"
        return f"{self.ansi_code} {self.symbol} \033[0m"