from __future__ import annotations

from pathlib import Path
import smtplib

from codenames import BoardService, DuetBoard, GeneratedBatch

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


def handle_email_delivery(service: BoardService, batch: GeneratedBatch) -> None:
    """Prompts for recipient addresses and dispatches the batch via BoardService."""
    try:
        if batch.mode == "duet":
            print("\nEnter emails for Duet players (leave blank to skip a side):")
            email_a = input("  Player A email: ").strip()
            email_b = input("  Player B email: ").strip()
            sent = service.send_duet_batch(batch, email_a=email_a, email_b=email_b)
            for entry in sent:
                print(f"Sent: {entry}")
        else:
            raw_recipients = input(
                "\nEnter recipient email(s) (comma-separated for both Spymasters): "
            ).strip()
            recipients = [addr.strip() for addr in raw_recipients.split(",") if addr.strip()]
            sent_to = service.send_classic_batch(batch, recipients)
            print(f"Sent {len(batch.files)} board(s) to: {', '.join(sent_to)}")
    except ValueError as exc:
        print(f"\nEmail skipped/configuration error: {exc}")
    except smtplib.SMTPAuthenticationError:
        print(
            "\nSMTP authentication failed. Check SMTP_EMAIL and SMTP_PASSWORD in .env "
            "(for Gmail/iCloud, use an App Password)."
        )
    except (smtplib.SMTPException, OSError) as exc:
        print(f"\nFailed to send email: {exc}")


def main() -> None:
    print("=== Codenames Board Generator (CLI) ===")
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

    service = BoardService(output_dir=OUTPUT_DIR, env_file=ENV_FILE)
    batch = service.generate_batch(
        mode=mode,
        count=count,
        save_images=output_mode in ("image", "both"),
    )

    if output_mode in ("terminal", "both"):
        for idx, board in enumerate(batch.boards, start=1):
            print(f"\n--- Board #{idx} ---")
            if isinstance(board, DuetBoard):
                board.display_terminal(side=duet_terminal_side)
            else:
                board.display_terminal()

    if batch.files and batch.batch_dir is not None:
        print(f"\nSaved {len(batch.files)} PNG file(s) to: {batch.batch_dir}")
        for path in batch.files:
            print(f"  - {path.name}")

        if prompt_yes_no("\nSend generated PNGs via email?", default=False):
            handle_email_delivery(service, batch)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nCancelled by user.")

