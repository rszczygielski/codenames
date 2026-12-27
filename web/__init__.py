from __future__ import annotations

import os
from pathlib import Path
import secrets

from dotenv import load_dotenv
from flask import Flask

from codenames import BoardService

from .routes import web_bp
from .table_routes import table_bp

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app() -> Flask:
    """Application factory for the Codenames Web UI."""
    env_file = PROJECT_ROOT / ".env"
    output_dir = PROJECT_ROOT / "output"
    data_dir = PROJECT_ROOT / "data"
    load_dotenv(dotenv_path=env_file)

    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(16)
    app.config["OUTPUT_DIR"] = output_dir
    app.config["BOARD_SERVICE"] = BoardService(
        output_dir=output_dir,
        env_file=env_file,
        data_dir=data_dir,
    )

    app.register_blueprint(web_bp)
    app.register_blueprint(table_bp)
    return app
