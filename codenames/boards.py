from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
import random

from .models import TileType


@dataclass(frozen=True)
class BoardView:
    """Renderable representation of a single key-card side."""

    title: str
    grid: list[list[TileType]]
    accent_color: tuple[int, int, int]
    file_suffix: str = ""


class Board(ABC):
    """Abstract base class for Codenames key-card boards."""

    GRID_SIZE = 5

    def __init__(self) -> None:
        self.generate()

    @abstractmethod
    def generate(self) -> None:
        """Generates a randomized tile layout according to mode rules."""

    @abstractmethod
    def display_terminal(self, use_colors: bool = True) -> None:
        """Prints the board to the terminal."""

    @abstractmethod
    def get_views(self) -> list[BoardView]:
        """Returns all renderable views (1 for Classic, 2 for Duet)."""

    @classmethod
    def _to_grid(cls, tiles: list[TileType]) -> list[list[TileType]]:
        """Converts a flat list of 25 tiles into a 5x5 grid."""
        return [
            tiles[i : i + cls.GRID_SIZE]
            for i in range(0, len(tiles), cls.GRID_SIZE)
        ]

    @staticmethod
    def _print_grid(grid: list[list[TileType]], use_colors: bool = True) -> None:
        for row in grid:
            print(" ".join(tile.format_terminal(use_colors) for tile in row))
            print()


class ClassicBoard(Board):
    """
    Classic 5x5 board:
    - 1 assassin (black)
    - 9 tiles for the starting team (red or blue)
    - 8 tiles for the second team
    - 7 neutral bystanders
    """

    def __init__(self) -> None:
        self.starting_team: TileType = TileType.RED
        self.grid: list[list[TileType]] = []
        super().__init__()

    def generate(self) -> None:
        self.starting_team = random.choice([TileType.RED, TileType.BLUE])
        second_team = (
            TileType.BLUE if self.starting_team == TileType.RED else TileType.RED
        )

        tiles = (
            [self.starting_team] * 9
            + [second_team] * 8
            + [TileType.ASSASSIN] * 1
            + [TileType.NEUTRAL] * 7
        )
        random.shuffle(tiles)
        self.grid = self._to_grid(tiles)

    def display_terminal(self, use_colors: bool = True) -> None:
        starter_name = self.starting_team.name
        print(f"\n=== CODENAMES: CLASSIC ({starter_name} STARTS) ===\n")
        self._print_grid(self.grid, use_colors)
        print("Legend: [R] Red | [B] Blue | [X] Assassin | [-] Neutral\n")

    def get_views(self) -> list[BoardView]:
        return [
            BoardView(
                title=f"CLASSIC - {self.starting_team.name} STARTS",
                grid=self.grid,
                accent_color=self.starting_team.rgb,
            )
        ]


class DuetBoard(Board):
    """
    Duet 5x5 board with two synchronized key-card sides (Player A and Player B).
    Each side contains exactly 9 green agents, 3 black assassins, and 13 neutrals,
    preserving official cross-side relationships (15 unique agents total).

    By default, Side B is rotated 180 degrees to match physical tabletop play
    where players sit across from each other.
    """

    def __init__(self, rotate_side_b: bool = True) -> None:
        self.rotate_side_b = rotate_side_b
        self.side_a: list[list[TileType]] = []
        self.side_b: list[list[TileType]] = []
        super().__init__()

    def generate(self) -> None:
        # Official distribution of (Side A, Side B) tile pairs across 25 spaces
        pairs = (
            [(TileType.GREEN, TileType.GREEN)] * 3         # 3 shared agents
            + [(TileType.GREEN, TileType.NEUTRAL)] * 5     # 5 agents only for A
            + [(TileType.NEUTRAL, TileType.GREEN)] * 5     # 5 agents only for B
            + [(TileType.GREEN, TileType.ASSASSIN)] * 1    # agent for A, assassin for B
            + [(TileType.ASSASSIN, TileType.GREEN)] * 1    # assassin for A, agent for B
            + [(TileType.ASSASSIN, TileType.ASSASSIN)] * 1 # 1 shared assassin
            + [(TileType.ASSASSIN, TileType.NEUTRAL)] * 1  # assassin only for A
            + [(TileType.NEUTRAL, TileType.ASSASSIN)] * 1  # assassin only for B
            + [(TileType.NEUTRAL, TileType.NEUTRAL)] * 7
        )
        random.shuffle(pairs)

        self.side_a = self._to_grid([pair[0] for pair in pairs])
        grid_b = self._to_grid([pair[1] for pair in pairs])
        self.side_b = self._rotate_180(grid_b) if self.rotate_side_b else grid_b

    @staticmethod
    def _rotate_180(grid: list[list[TileType]]) -> list[list[TileType]]:
        """Rotates a 2D grid by 180 degrees for opposite-side seating."""
        return [list(reversed(row)) for row in reversed(grid)]

    def display_terminal(self, use_colors: bool = True, side: str = "both") -> None:
        orientation = "opposite seating (180 deg)" if self.rotate_side_b else "same orientation"
        print(f"\n=== CODENAMES: DUET ({orientation}) ===\n")
        if side in ("A", "both"):
            print("--- Player A View ---")
            self._print_grid(self.side_a, use_colors)
        if side in ("B", "both"):
            print("--- Player B View ---")
            self._print_grid(self.side_b, use_colors)
        print("Legend: [G] Agent (Green) | [X] Assassin (Black) | [-] Neutral\n")

    def get_views(self) -> list[BoardView]:
        return [
            BoardView(
                title="DUET - PLAYER A",
                grid=self.side_a,
                accent_color=TileType.GREEN.rgb,
                file_suffix="_side_A",
            ),
            BoardView(
                title="DUET - PLAYER B",
                grid=self.side_b,
                accent_color=TileType.GREEN.rgb,
                file_suffix="_side_B",
            ),
        ]