from __future__ import annotations

from datetime import datetime
from pathlib import Path
import smtplib

from codenames import (
    BoardEmailSender,
    BoardFactory,
    BoardImageRenderer,
    DuetBoard,
    EmailConfig,
)

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "output"
ENV_FILE = PROJECT_ROOT / ".env"


def prompt_choice(prompt: str, valid_options: dict[str, str]) -> str:
    """Prompts the user until a valid menu key is entered."""
    while True:
        choice = input(prompt).strip()
        if choice in valid_options:
            return valid_options[choice]
        allowed = ", ".join(valid_options.keys())
        print(f"Invalid option. Please enter one of: {allowed}.")


def prompt_positive_int(prompt: str) -> int:
    """Prompts the user for a positive integer."""
    while True:
        raw = input(prompt).strip()
        if raw.isdigit() and int(raw) > 0:
            return int(raw)
        print("Please enter a valid number greater than 0.")


def prompt_yes_no(prompt: str, default: bool = False) -> bool:
    """Prompts the user for a yes/no confirmation."""
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        raw = input(f"{prompt} {suffix}: ").strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("Please answer 'y' or 'n'.")


def send_generated_boards(mode: str, generated_files: list[Path]) -> None:
    """Loads SMTP settings from .env and dispatches generated PNGs via email."""
    try:
        config = EmailConfig.from_env(ENV_FILE)
    except ValueError as exc:
        print(f"\nEmail configuration error: {exc}")
        print(f"Copy .env.example to {ENV_FILE.name} and fill in your SMTP credentials.")
        return

    sender = BoardEmailSender(config)

    try:
        if mode == "duet":
            side_a_files = [p for p in generated_files if p.stem.endswith("_side_A")]
            side_b_files = [p for p in generated_files if p.stem.endswith("_side_B")]

            print("\nEnter emails for Duet players (leave blank to skip a side):")
            email_a = input("  Player A email: ").strip()
            email_b = input("  Player B email: ").strip()

            if email_a and side_a_files:
                sender.send_boards(
                    recipients=[email_a],
                    subject=f"Codenames Duet - Player A ({len(side_a_files)} board(s))",
                    body="Attached are your Player A key card(s). Do not share with Player B!",
                    image_paths=side_a_files,
                )
                print(f"Sent {len(side_a_files)} Side A file(s) to {email_a}.")

            if email_b and side_b_files:
                sender.send_boards(
                    recipients=[email_b],
                    subject=f"Codenames Duet - Player B ({len(side_b_files)} board(s))",
                    body="Attached are your Player B key card(s). Do not share with Player A!",
                    image_paths=side_b_files,
                )
                print(f"Sent {len(side_b_files)} Side B file(s) to {email_b}.")

            if not email_a and not email_b:
                print("No recipient emails provided. Skipping email delivery.")
        else:
            raw_recipients = input(
                "\nEnter recipient email(s) (comma-separated for both Spymasters): "
            ).strip()
            recipients = [addr.strip() for addr in raw_recipients.split(",") if addr.strip()]
            if not recipients:
                print("No recipient emails provided. Skipping email delivery.")
                return

            sender.send_boards(
                recipients=recipients,
                subject=f"Codenames Classic ({len(generated_files)} board(s))",
                body="Attached are the generated Codenames Classic key card(s).",
                image_paths=generated_files,
            )
            print(f"Sent {len(generated_files)} board(s) to: {', '.join(recipients)}.")
    except smtplib.SMTPAuthenticationError:
        print(
            "\nSMTP authentication failed. Check SMTP_EMAIL and SMTP_PASSWORD in .env "
            "(for Gmail/iCloud, use an App Password instead of your account password)."
        )
    except (smtplib.SMTPException, OSError) as exc:
        print(f"\nFailed to send email: {exc}")


def main() -> None:
    print("=== Codenames Board Generator ===")
    print("Game modes:")
    print("  1 - Classic (1 assassin, 2 team colors)")
    print("  2 - Duet (3 assassins, 1 color - synchronized Player A & B)")
    mode = prompt_choice("Select mode (1/2): ", {"1": "classic", "2": "duet"})

    count = prompt_positive_int("How many boards do you want to generate? ")

    print("\nOutput options:")
    print("  1 - Terminal only")
    print("  2 - PNG images only")
    print("  3 - Both terminal and PNG images")
    output_mode = prompt_choice(
        "Select output (1/2/3): ",
        {"1": "terminal", "2": "image", "3": "both"},
    )

    duet_terminal_side = "both"
    if mode == "duet" and output_mode in ("terminal", "both"):
        raw_side = input("Terminal view for Duet (A / B / both) [both]: ").strip().upper()
        duet_terminal_side = raw_side if raw_side in ("A", "B") else "both"

    renderer = BoardImageRenderer(output_dir=OUTPUT_DIR)
    batch_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    generated_files: list[Path] = []

    for idx in range(1, count + 1):
        board = BoardFactory.create(mode)

        if output_mode in ("terminal", "both"):
            print(f"\n--- Board #{idx} ---")
            if isinstance(board, DuetBoard):
                board.display_terminal(side=duet_terminal_side)
            else:
                board.display_terminal()

        if output_mode in ("image", "both"):
            base_name = f"{mode}_{batch_id}_{idx:02d}"
            paths = renderer.save_board(board, base_filename=base_name)
            generated_files.extend(paths)

    if generated_files:
        print(f"\nSaved {len(generated_files)} PNG file(s) to: {OUTPUT_DIR}")
        for path in generated_files:
            print(f"  - {path.name}")

        if prompt_yes_no("\nSend generated PNGs via email?", default=False):
            send_generated_boards(mode, generated_files)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled by user.")
