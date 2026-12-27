from __future__ import annotations

from dataclasses import dataclass
from email.message import EmailMessage
import os
from pathlib import Path
import smtplib

from dotenv import load_dotenv


@dataclass(frozen=True)
class EmailConfig:
    """SMTP credentials and connection settings loaded from environment variables."""

    host: str
    port: int
    email: str
    password: str

    @classmethod
    def from_env(cls, env_path: Path | None = None) -> EmailConfig:
        """Loads SMTP configuration from a .env file and system environment."""
        load_dotenv(dotenv_path=env_path)

        host = os.getenv("SMTP_HOST", "").strip()
        port_raw = os.getenv("SMTP_PORT", "465").strip()
        email = os.getenv("SMTP_EMAIL", "").strip()
        password = os.getenv("SMTP_PASSWORD", "").strip()

        missing = [
            name
            for name, value in (
                ("SMTP_HOST", host),
                ("SMTP_EMAIL", email),
                ("SMTP_PASSWORD", password),
            )
            if not value
        ]
        if missing:
            vars_list = ", ".join(missing)
            raise ValueError(
                f"Missing required email configuration in .env: {vars_list}"
            )

        if not port_raw.isdigit():
            raise ValueError(f"Invalid SMTP_PORT value: '{port_raw}'")

        return cls(
            host=host,
            port=int(port_raw),
            email=email,
            password=password,
        )


class BoardEmailSender:
    """Sends generated PNG key-card boards as email attachments via SMTP."""

    def __init__(self, config: EmailConfig, timeout: int = 30) -> None:
        self.config = config
        self.timeout = timeout

    def send_boards(
        self,
        recipients: list[str],
        subject: str,
        body: str,
        image_paths: list[Path],
    ) -> None:
        """Builds and sends an email with PNG board attachments."""
        cleaned_recipients = [addr.strip() for addr in recipients if addr.strip()]
        if not cleaned_recipients:
            raise ValueError("At least one valid recipient email address is required.")
        if not image_paths:
            raise ValueError("No PNG files provided to attach.")

        message = EmailMessage()
        message["From"] = self.config.email
        message["To"] = ", ".join(cleaned_recipients)
        message["Subject"] = subject
        message.set_content(body)

        for path in image_paths:
            if not path.is_file():
                raise FileNotFoundError(f"Attachment not found: {path}")
            message.add_attachment(
                path.read_bytes(),
                maintype="image",
                subtype="png",
                filename=path.name,
            )

        self._deliver(message)

    def _deliver(self, message: EmailMessage) -> None:
        """Connects to the SMTP server using SSL (port 465) or STARTTLS (e.g. 587)."""
        if self.config.port == 465:
            with smtplib.SMTP_SSL(
                self.config.host, self.config.port, timeout=self.timeout
            ) as server:
                server.login(self.config.email, self.config.password)
                server.send_message(message)
        else:
            with smtplib.SMTP(
                self.config.host, self.config.port, timeout=self.timeout
            ) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self.config.email, self.config.password)
                server.send_message(message)


