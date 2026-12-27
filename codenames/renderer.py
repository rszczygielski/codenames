from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

from .boards import Board, BoardView
from .models import TileType


class BoardImageRenderer:
    """Renders Board objects into high-contrast PNG key-card images."""

    BACKGROUND_COLOR = (26, 28, 34)
    CARD_BORDER_COLOR = (52, 56, 68)
    HEADER_TEXT_COLOR = (235, 238, 245)
    ASSASSIN_MARK_COLOR = (235, 235, 240)

    def __init__(
        self,
        output_dir: Path | str,
        tile_size: int = 120,
        gap: int = 14,
        padding: int = 48,
        header_height: int = 56,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.tile_size = tile_size
        self.gap = gap
        self.padding = padding
        self.header_height = header_height

    def save_board(self, board: Board, base_filename: str) -> list[Path]:
        """
        Renders all views of the given board and saves them as PNG files.
        Returns a list of saved file paths (1 file for Classic, 2 for Duet).
        """
        self.output_dir.mkdir(parents=True, exist_ok=True)
        saved_paths: list[Path] = []

        for view in board.get_views():
            image = self._render_view(view)
            file_path = self.output_dir / f"{base_filename}{view.file_suffix}.png"
            image.save(file_path, format="PNG", optimize=True)
            saved_paths.append(file_path)

        return saved_paths

    def _render_view(self, view: BoardView) -> Image.Image:
        grid_size = len(view.grid)
        grid_px = grid_size * self.tile_size + (grid_size - 1) * self.gap
        width = grid_px + 2 * self.padding
        height = grid_px + 2 * self.padding + self.header_height

        image = Image.new("RGB", (width, height), self.BACKGROUND_COLOR)
        draw = ImageDraw.Draw(image)

        # Draw subtle outer frame
        draw.rounded_rectangle(
            [10, 10, width - 10, height - 10],
            radius=22,
            outline=self.CARD_BORDER_COLOR,
            width=3,
        )

        # Draw centered header title
        font = self._load_font(size=24)
        text_bbox = draw.textbbox((0, 0), view.title, font=font)
        text_w = text_bbox[2] - text_bbox[0]
        text_h = text_bbox[3] - text_bbox[1]
        text_x = (width - text_w) // 2
        text_y = (self.header_height + 24 - text_h) // 2
        draw.text((text_x, text_y), view.title, fill=self.HEADER_TEXT_COLOR, font=font)

        # Draw team/mode indicator bars on all 4 sides around the grid
        grid_top = self.padding + self.header_height
        self._draw_indicator_bars(draw, width, height, grid_top, grid_px, view.accent_color)

        # Draw the 5x5 tile grid
        for row_idx, row in enumerate(view.grid):
            for col_idx, tile in enumerate(row):
                x0 = self.padding + col_idx * (self.tile_size + self.gap)
                y0 = grid_top + row_idx * (self.tile_size + self.gap)
                x1 = x0 + self.tile_size
                y1 = y0 + self.tile_size

                draw.rounded_rectangle(
                    [x0, y0, x1, y1],
                    radius=14,
                    fill=tile.rgb,
                    outline=(18, 19, 24),
                    width=2,
                )

                # Draw an unmistakable 'X' on Assassin tiles
                if tile == TileType.ASSASSIN:
                    margin = int(self.tile_size * 0.28)
                    draw.line(
                        [(x0 + margin, y0 + margin), (x1 - margin, y1 - margin)],
                        fill=self.ASSASSIN_MARK_COLOR,
                        width=9,
                    )
                    draw.line(
                        [(x1 - margin, y0 + margin), (x0 + margin, y1 - margin)],
                        fill=self.ASSASSIN_MARK_COLOR,
                        width=9,
                    )

        return image

    def _draw_indicator_bars(
        self,
        draw: ImageDraw.ImageDraw,
        width: int,
        height: int,
        grid_top: int,
        grid_px: int,
        color: tuple[int, int, int],
    ) -> None:
        """Draws colored indicator bars on the card edges like official key cards."""
        bar_len = grid_px // 3
        bar_thick = 10
        cx = width // 2
        cy = grid_top + grid_px // 2

        # Top & bottom bars
        draw.rounded_rectangle(
            [cx - bar_len // 2, grid_top - 22, cx + bar_len // 2, grid_top - 22 + bar_thick],
            radius=5,
            fill=color,
        )
        draw.rounded_rectangle(
            [cx - bar_len // 2, height - 28, cx + bar_len // 2, height - 28 + bar_thick],
            radius=5,
            fill=color,
        )
        # Left & right bars
        draw.rounded_rectangle(
            [20, cy - bar_len // 2, 20 + bar_thick, cy + bar_len // 2],
            radius=5,
            fill=color,
        )
        draw.rounded_rectangle(
            [width - 20 - bar_thick, cy - bar_len // 2, width - 20, cy + bar_len // 2],
            radius=5,
            fill=color,
        )

    @staticmethod
    def _load_font(size: int) -> ImageFont.ImageFont | ImageFont.FreeTypeFont:
        """Loads a scalable default font with fallback for older Pillow versions."""
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return ImageFont.load_default()
