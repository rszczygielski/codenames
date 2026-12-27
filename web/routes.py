from __future__ import annotations

from pathlib import Path
import re
import smtplib

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)

from codenames import BoardService

web_bp = Blueprint("web", __name__)

MAX_BOARDS_PER_REQUEST = 20
BATCH_ID_PATTERN = re.compile(r"^\d{8}_\d{6}_[0-9a-f]{4}$")


def _get_service() -> BoardService:
    return current_app.config["BOARD_SERVICE"]


def _resolve_batch_dir(batch_id: str) -> Path:
    """Safely resolves a batch directory and rejects invalid or missing batch IDs."""
    if not BATCH_ID_PATTERN.match(batch_id):
        abort(404)
    batch_dir = Path(current_app.config["OUTPUT_DIR"]) / batch_id
    if not batch_dir.is_dir():
        abort(404)
    return batch_dir


@web_bp.get("/")
def index() -> str:
    return render_template("index.html", batch=None)


@web_bp.post("/generate")
def generate() -> str | Response:
    mode = request.form.get("mode", "classic").strip().lower()
    delivery = request.form.get("delivery", "download").strip().lower()
    rotate_side_b = request.form.get("rotate_side_b") == "on"

    if mode not in ("classic", "duet"):
        flash("Invalid game mode selected.", "error")
        return redirect(url_for("web.index"))

    if delivery not in ("download", "email", "both"):
        flash("Invalid delivery option selected.", "error")
        return redirect(url_for("web.index"))

    raw_count = request.form.get("count", "1").strip()
    if not raw_count.isdigit() or not (1 <= int(raw_count) <= MAX_BOARDS_PER_REQUEST):
        flash(f"Board count must be between 1 and {MAX_BOARDS_PER_REQUEST}.", "error")
        return redirect(url_for("web.index"))
    count = int(raw_count)

    # Collect and validate email inputs before generating files
    recipients_raw = request.form.get("recipients", "").strip()
    email_a = request.form.get("email_a", "").strip()
    email_b = request.form.get("email_b", "").strip()

    if delivery in ("email", "both"):
        if mode == "duet" and not email_a and not email_b:
            flash("Enter at least one player email address for Duet delivery.", "error")
            return redirect(url_for("web.index"))
        if mode == "classic" and not recipients_raw:
            flash("Enter at least one recipient email address.", "error")
            return redirect(url_for("web.index"))

    service = _get_service()
    batch = service.generate_batch(
        mode=mode,
        count=count,
        save_images=True,
        rotate_side_b=rotate_side_b,
    )

    if delivery in ("email", "both"):
        try:
            if mode == "duet":
                sent_summary = service.send_duet_batch(batch, email_a=email_a, email_b=email_b)
                flash("Email sent: " + " | ".join(sent_summary), "success")
            else:
                recipients = [addr.strip() for addr in recipients_raw.split(",") if addr.strip()]
                sent_to = service.send_classic_batch(batch, recipients)
                flash(
                    f"Sent {len(batch.files)} Classic board(s) to: {', '.join(sent_to)}",
                    "success",
                )
        except ValueError as exc:
            flash(f"Email configuration error: {exc}", "error")
        except smtplib.SMTPAuthenticationError:
            flash(
                "SMTP authentication failed. Verify SMTP_EMAIL and SMTP_PASSWORD in .env "
                "(use an App Password for Gmail/iCloud).",
                "error",
            )
        except (smtplib.SMTPException, OSError) as exc:
            flash(f"Failed to send email: {exc}", "error")

    # Show download buttons only if download was requested (prevents accidental peeking)
    template_batch = None
    if delivery in ("download", "both"):
        template_batch = {
            "batch_id": batch.batch_id,
            "mode": batch.mode,
            "files": [p.name for p in batch.files],
            "side_a_files": [p.name for p in batch.side_a_files],
            "side_b_files": [p.name for p in batch.side_b_files],
        }
        flash(f"Generated {len(batch.files)} PNG file(s) ready for download.", "success")

    return render_template("index.html", batch=template_batch)


@web_bp.get("/download/<batch_id>/<filename>")
def download_file(batch_id: str, filename: str) -> Response:
    batch_dir = _resolve_batch_dir(batch_id)
    if Path(filename).name != filename or not filename.endswith(".png"):
        abort(404)
    return send_from_directory(batch_dir, filename, as_attachment=True)


@web_bp.get("/download/<batch_id>/zip")
def download_zip(batch_id: str) -> Response:
    batch_dir = _resolve_batch_dir(batch_id)
    service = _get_service()
    try:
        zip_buffer = service.build_zip_buffer(batch_dir)
    except FileNotFoundError:
        abort(404)

    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"codenames_{batch_id}.zip",
    )

