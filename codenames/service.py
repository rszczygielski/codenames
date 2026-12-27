from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import io
from pathlib import Path
import secrets
import zipfile

from .boards import Board
from .factory import BoardFactory
from .mailer import BoardEmailSender, EmailConfig
from .renderer import BoardImageRenderer
from .words import WordBoard, WordListRepository


@dataclass(frozen=True)
class GeneratedBatch:
    """Represents a batch of generated boards and their optional PNG files."""

    batch_id: str
    mode: str
    batch_dir: Path | None
    boards: list[Board]
    files: list[Path]

    @property
    def side_a_files(self) -> list[Path]:
        return [path for path in self.files if path.stem.endswith("_side_A")]

    @property
    def side_b_files(self) -> list[Path]:
        return [path for path in self.files if path.stem.endswith("_side_B")]


class BoardService:
    """
    Application service coordinating board generation, PNG rendering,
    ZIP archiving, word boards, and email delivery for both CLI and Web interfaces.
    """

    def __init__(
        self,
        output_dir: Path,
        env_file: Path,
        data_dir: Path | None = None,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.env_file = Path(env_file)
        self.data_dir = (
            Path(data_dir) if data_dir is not None else self.output_dir.parent / "data"
        )
        self.word_repo = WordListRepository(self.data_dir)

    def list_wordlists(self) -> list[str]:
        """Lists available word dictionary files."""
        return self.word_repo.list_available()

    def generate_word_board(self, wordlist: str = "wordlist_pl.txt") -> WordBoard:
        """Draws 25 unique words from the specified wordlist."""
        pool = self.word_repo.load(wordlist)
        return WordBoard.from_words(pool, source=wordlist)

    def generate_batch(
        self,
        mode: str,
        count: int,
        save_images: bool = True,
        rotate_side_b: bool = True,
    ) -> GeneratedBatch:
        """Generates one or more boards and optionally saves them as PNG files."""
        normalized_mode = mode.strip().lower()
        if count < 1:
            raise ValueError("Board count must be at least 1.")

        batch_id = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(2)}"
        batch_dir = self.output_dir / batch_id if save_images else None
        renderer = BoardImageRenderer(output_dir=batch_dir) if batch_dir else None

        boards: list[Board] = []
        saved_files: list[Path] = []
        kwargs = {"rotate_side_b": rotate_side_b} if normalized_mode == "duet" else {}

        for idx in range(1, count + 1):
            board = BoardFactory.create(normalized_mode, **kwargs)
            boards.append(board)

            if renderer is not None:
                base_name = f"{normalized_mode}_{idx:02d}"
                saved_files.extend(renderer.save_board(board, base_filename=base_name))

        return GeneratedBatch(
            batch_id=batch_id,
            mode=normalized_mode,
            batch_dir=batch_dir,
            boards=boards,
            files=saved_files,
        )

    @staticmethod
    def build_zip_buffer(batch_dir: Path) -> io.BytesIO:
        """Packages all PNG files from a batch directory into an in-memory ZIP archive."""
        png_files = sorted(batch_dir.glob("*.png"))
        if not png_files:
            raise FileNotFoundError(f"No PNG files found in {batch_dir}")

        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
            for file_path in png_files:
                archive.write(file_path, arcname=file_path.name)

        buffer.seek(0)
        return buffer

    def send_classic_batch(self, batch: GeneratedBatch, recipients: list[str]) -> list[str]:
        """Sends all Classic PNG boards to the specified recipient(s)."""
        cleaned = [addr.strip() for addr in recipients if addr.strip()]
        if not cleaned:
            raise ValueError("At least one recipient email address is required.")

        sender = self._create_sender()
        sender.send_boards(
            recipients=cleaned,
            subject=f"Codenames Classic ({len(batch.files)} board(s))",
            body="Attached are the generated Codenames Classic key card(s).",
            image_paths=batch.files,
        )
        return cleaned

    def send_duet_batch(
        self,
        batch: GeneratedBatch,
        email_a: str = "",
        email_b: str = "",
    ) -> list[str]:
        """Sends Player A and Player B key cards separately to prevent peeking."""
        email_a = email_a.strip()
        email_b = email_b.strip()
        if not email_a and not email_b:
            raise ValueError("Provide at least one player email address.")

        sender = self._create_sender()
        summary: list[str] = []

        if email_a and batch.side_a_files:
            sender.send_boards(
                recipients=[email_a],
                subject=f"Codenames Duet - Player A ({len(batch.side_a_files)} board(s))",
                body="Attached are your Player A key card(s). Do not share with Player B!",
                image_paths=batch.side_a_files,
            )
            summary.append(f"Player A ({len(batch.side_a_files)} file(s)) -> {email_a}")

        if email_b and batch.side_b_files:
            sender.send_boards(
                recipients=[email_b],
                subject=f"Codenames Duet - Player B ({len(batch.side_b_files)} board(s))",
                body="Attached are your Player B key card(s). Do not share with Player A!",
                image_paths=batch.side_b_files,
            )
            summary.append(f"Player B ({len(batch.side_b_files)} file(s)) -> {email_b}")

        return summary

    def _create_sender(self) -> BoardEmailSender:
        config = EmailConfig.from_env(self.env_file)
        return BoardEmailSender(config)


