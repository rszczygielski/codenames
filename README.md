# Codenames Board Generator & Interactive Table

A modular, object-oriented Python application for **Codenames** supporting both **Classic** and **Duet** modes. Generate high-contrast PNG key cards, download them individually or as ZIP archives, view them directly in the terminal, dispatch them via SMTP email without spoiling your partner's board, or play without physical word cards using the built-in **Interactive Table**.

## Features

- **Classic Mode Key Cards:** Generates official 5×5 key cards (9 starting-team tiles, 8 second-team tiles, 1 black assassin, 7 neutral bystanders) with edge indicator bars showing which team starts.
- **Duet Mode Key Cards:** Generates synchronized Player A and Player B key cards following official cross-side rules (9 green agents, 3 black assassins, and 13 neutrals per side; 15 unique agents and 1 shared assassin total).
- **180° Tabletop Rotation:** Duet Side B is rotated 180° by default to match physical tabletop seating where players sit across from each other (configurable for same-screen play).
- **Interactive Tabletop Word Board (`/table`):**
  - **Double-Sided 5×5 Grid:** Each word is displayed on both halves of the tile, with the top text rotated 180° so players sitting across a tablet or laptop can read the board naturally.
  - **Duet & Classic Marking:** Touch-friendly modal prevents accidental misclicks. Supports Red/Blue/Neutral/Assassin covers in Classic mode, and Green Agent, Assassin, plus edge-mounted **Neutral A / Neutral B** badges in Duet mode (keeping the word readable for the other player).
  - **Duet Time Token Tracker:** Built-in interactive 9-token turn counter with quick `-1 Turn`, `+1`, and `Reset (9)` controls.
  - **Tabletop Quality of Life:** Multi-step **Undo**, **Fullscreen** toggle, instant word redraw via JSON API (`/api/table/new`), and automatic `localStorage` persistence so accidental refreshes never wipe an active game.
- **Custom Wordlists (`data/`):** Drop any UTF-8 `.txt` wordlist (one word per line) into the `data/` directory. Words are automatically cleaned (underscores converted to spaces, uppercased, deduplicated, `#` comments ignored) and selectable directly in the UI.
- **Dual Interfaces, Shared Core:**
  - **CLI (`main.py`):** Interactive terminal interface with ANSI-colored grids, per-side Duet previews, batch PNG generation, and email delivery.
  - **Flask Web UI (`run_web.py`):** Responsive multi-page web interface built with Flask Blueprints, listening on `0.0.0.0:5000` for easy access from tablets and phones over local Wi-Fi or a Tailscale mesh network.
- **Spoiler-Free Email Delivery:** Sends Classic boards to Spymasters or splits Duet boards so Player A receives only `side_A` and Player B receives only `side_B`. Credentials stay out of version control via `.env`.

## Project Structure

```text
codenames_generator/
├── main.py                      # CLI entry point
├── run_web.py                   # Flask Web UI entry point
├── requirements.txt             # Project dependencies (Pillow, python-dotenv, Flask)
├── .env.example                 # SMTP configuration template
├── .gitignore                   # Ignores .env, .venv, output/, and caches
├── data/                        # Word dictionaries (.txt, one word per line)
│   └── wordlist_pl.txt          # Default Polish wordlist
├── output/                      # Auto-created directory for generated PNG batches
├── codenames/                   # Core domain logic (framework-agnostic)
│   ├── __init__.py
│   ├── models.py                # TileType enum (terminal ANSI & RGB styling)
│   ├── boards.py                # Abstract Board, ClassicBoard, DuetBoard
│   ├── factory.py               # BoardFactory
│   ├── words.py                 # WordListRepository & WordBoard (5x5 word drawer)
│   ├── renderer.py              # Pillow PNG key-card renderer
│   ├── mailer.py                # SMTP EmailConfig & BoardEmailSender
│   └── service.py               # Shared BoardService (batches, word boards, ZIP, email)
└── web/                         # Decoupled Flask web module
    ├── __init__.py              # App factory (create_app)
    ├── routes.py                # Key Generator endpoints (/, /generate, /download)
    ├── table_routes.py          # Interactive Table endpoints (/table, /api/table/new)
    ├── static/
    │   ├── style.css            # Base layout, navigation, and Key Generator styles
    │   ├── table.css            # 5x5 word grid, 180° text rotation, and modal styles
    │   └── table.js             # Modular InteractiveWordTable class + localStorage + Undo
    └── templates/
        ├── base.html            # Shared layout with top navigation bar
        ├── index.html           # Key Generator page (/)
        ├── table.html           # Interactive Table page (/table)
        └── components/
            └── word_grid.html   # Reusable 5x5 grid container
```

## Quick Start

### 1. Clone and set up the environment

```bash
git clone [https://github.com/rszczygielski/codenames.git](https://github.com/rszczygielski/codenames.git)
cd codenames
python3 -m venv .venv
source .venv/bin/activate  # On Windows (Git Bash): source .venv/Scripts/activate
pip install -r requirements.txt
```

### 2. Add a Wordlist (for the Interactive Table)

Place at least one `.txt` file containing 25+ words (one per line, UTF-8) inside the `data/` directory, e.g. `data/wordlist_pl.txt`.

- Underscores (`_`) are automatically rendered as spaces.
- Blank lines, duplicates, and lines starting with `#` are ignored.
- Adding multiple `.txt` files to `data/` automatically enables a wordlist selector dropdown on `/table`.

### 3. Configure Email & Flask (Optional)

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

# Optional: persistent secret key for Flask flash messages
FLASK_SECRET_KEY=change-me-to-a-random-string
```

> **Note for Gmail / iCloud users:** Standard account passwords are rejected by SMTP. Enable 2-Step Verification and generate an **App Password**, then paste it into `SMTP_PASSWORD` without spaces. Both SSL (`465`) and STARTTLS (`587`) ports are supported automatically.

## Usage

### Terminal (CLI)

```bash
python main.py
```

Follow the interactive prompts to choose the game mode (`Classic` or `Duet`), number of boards, output format (terminal, PNG, or both), Duet terminal view (`A`, `B`, or `both`), and optional email delivery.

### Web Interface (Flask)

```bash
python run_web.py
```

Open **`http://localhost:5000`** in your browser (or **`http://<LAN_OR_TAILSCALE_IP>:5000`** from a tablet or phone on the same network). The web app is split into modular pages:

1. **Key Generator (`/`):**
   - Generate up to 20 boards per batch in Classic or Duet mode.
   - Toggle 180° rotation for Duet Side B.
   - Download individual PNGs or the entire batch as a `.zip` archive.
   - Send boards via email only (hiding download links on screen to prevent accidental peeking).

2. **Interactive Table (`/table`):**
   - Place a tablet or laptop in the center of the table and switch between **Duet** and **Classic** modes.
   - Tap any word card to mark it as a team agent, assassin, or (in Duet) a **Neutral A / Neutral B** bystander badge without hiding the word from the other player.
   - Track remaining turns with the 9-token bar, undo mistakes, toggle fullscreen, or draw fresh words anytime with **New Words** (`GET /api/table/new`).

## Roadmap

- [ ] **Integrated Full Game Mode (`/game`):** Unified tabletop session pairing a 5×5 word board with synchronized Classic/Duet key cards and optional automatic turn/hit verification.
- [ ] **QR Code Key Sharing:** Per-player QR codes linking directly to private key-card views (`/game/<id>/key/A` and `/B`) alongside email delivery as a fallback.
- [ ] **Zero-Trace Email Mode:** Option to delete generated PNGs from `output/` immediately after SMTP delivery.
- [ ] **Default Player Presets:** Optional saved recipient emails in `.env` for faster setup.
- [ ] **Container Deployment:** `Dockerfile` and `docker-compose.yml` with Gunicorn for self-hosted servers.

## Tech Stack

- **Python 3.10+**
- **Pillow** — high-contrast PNG key-card rendering
- **Flask** — lightweight modular web interface using Blueprints
- **Vanilla JavaScript & CSS Grid** — responsive interactive tabletop board with zero frontend build step
- **python-dotenv** — environment-based SMTP and Flask configuration