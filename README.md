# Codenames Board Generator

A modular, object-oriented Python generator for **Codenames** key-card boards supporting both **Classic** and **Duet** modes. Generate high-contrast PNG key cards, download them individually or as ZIP archives, view them directly in the terminal, or dispatch them via SMTP email without spoiling your partner's board.

## Features

* **Classic Mode:** Generates official 5×5 key cards (9 starting-team tiles, 8 second-team tiles, 1 black assassin, 7 neutral bystanders) with edge indicator bars showing which team starts.
* **Duet Mode:** Generates synchronized Player A and Player B key cards following official cross-side rules (9 green agents, 3 black assassins, and 13 neutrals per side; 15 unique agents and 1 shared assassin total).
* **180° Tabletop Rotation:** Side B is rotated 180° by default to match physical tabletop seating where players sit across from each other (configurable for same-screen play).
* **Dual Interfaces, Shared Core:**
  * **CLI (`main.py`):** Interactive terminal interface with ANSI-colored grids, batch PNG generation, and email delivery.
  * **Flask Web UI (`run_web.py`):** Clean, responsive web interface supporting single PNG downloads, batch `.zip` downloads, and spoiler-free email delivery.
* **Spoiler-Free Email Delivery:** Sends Classic boards to Spymasters or splits Duet boards so Player A receives only `side_A` and Player B receives only `side_B`. Credentials are kept out of version control via `.env`.

## Project Structure

```text
codenames_generator/
├── main.py                  # CLI entry point
├── run_web.py               # Flask Web UI entry point
├── requirements.txt         # Project dependencies (Pillow, python-dotenv, Flask)
├── .env.example             # SMTP configuration template
├── .gitignore               # Ignores .env, .venv, output/, and caches
├── output/                  # Auto-created directory for generated PNG batches
├── codenames/               # Core domain logic (framework-agnostic)
│   ├── __init__.py
│   ├── models.py            # TileType enum (terminal ANSI & RGB styling)
│   ├── boards.py            # Abstract Board, ClassicBoard, DuetBoard
│   ├── factory.py           # BoardFactory
│   ├── renderer.py          # Pillow PNG key-card renderer
│   ├── mailer.py            # SMTP EmailConfig & BoardEmailSender
│   └── service.py           # Shared BoardService (batching, ZIP, email)
└── web/                     # Decoupled Flask web module
    ├── __init__.py          # App factory (create_app)
    ├── routes.py            # HTTP endpoints (generate, download PNG/ZIP)
    ├── static/
    │   └── style.css
    └── templates/
        ├── base.html
        └── index.html
```

## Quick Start

### 1. Clone and set up the environment

```bash
git clone https://github.com/rszczygielski/codenames.git
cd codenames
python3 -m venv .venv
source .venv/bin/activate  # On Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
```

### 2. Configure Email (Optional)

If you want to send generated PNGs via email, copy `.env.example` to `.env` and fill in your SMTP credentials:

```bash
cp .env.example .env
```

Example `.env` for Gmail:

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=465
SMTP_EMAIL=your.email@gmail.com
SMTP_PASSWORD=your16charapppassword
```

> **Note for Gmail / iCloud users:** Standard account passwords are rejected by SMTP. Enable 2-Step Verification and generate an **App Password**, then paste it into `SMTP_PASSWORD` without spaces. Both SSL (`465`) and STARTTLS (`587`) ports are supported automatically.

## Usage

### Terminal (CLI)

```bash
python main.py
```

Follow the interactive prompts to choose the game mode (`Classic` or `Duet`), number of boards, output format (terminal, PNG, or both), and optional email delivery.

### Web Interface (Flask)

```bash
python run_web.py
```

Open **`http://localhost:5000`** in your browser. From the web UI you can:
* Generate up to 20 boards per batch in Classic or Duet mode.
* Toggle 180° rotation for Duet Side B.
* Download individual PNGs or the entire batch as a `.zip` file.
* Send boards via email only (hiding download links on screen to prevent accidental peeking).

## Tech Stack

* **Python 3.10+**
* **Pillow** — high-contrast PNG key-card rendering
* **Flask** — lightweight web interface
* **python-dotenv** — environment-based SMTP configuration