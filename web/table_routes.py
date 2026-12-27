from __future__ import annotations

from flask import Blueprint, Response, current_app, jsonify, render_template, request

from codenames import BoardService

table_bp = Blueprint("table", __name__)


def _get_service() -> BoardService:
    return current_app.config["BOARD_SERVICE"]


@table_bp.get("/table")
def table_view() -> str:
    service = _get_service()
    wordlists = service.list_wordlists()
    selected = request.args.get("wordlist", "").strip()

    if not wordlists:
        return render_template(
            "table.html",
            wordlists=[],
            selected_wordlist="",
            initial_words=[],
            error_message=(
                f"No .txt wordlists found in '{service.data_dir}'. "
                "Place wordlist_pl.txt there and refresh the page."
            ),
        )

    if selected not in wordlists:
        selected = "wordlist_pl.txt" if "wordlist_pl.txt" in wordlists else wordlists[0]

    try:
        board = service.generate_word_board(selected)
        return render_template(
            "table.html",
            wordlists=wordlists,
            selected_wordlist=selected,
            initial_words=board.words,
            error_message=None,
        )
    except (FileNotFoundError, ValueError) as exc:
        return render_template(
            "table.html",
            wordlists=wordlists,
            selected_wordlist=selected,
            initial_words=[],
            error_message=str(exc),
        )


@table_bp.get("/api/table/new")
def api_new_table() -> tuple[Response, int] | Response:
    service = _get_service()
    wordlists = service.list_wordlists()
    if not wordlists:
        return jsonify({"error": "No wordlists available in data/ directory."}), 404

    requested = request.args.get("wordlist", "").strip()
    wordlist = requested if requested in wordlists else wordlists[0]

    try:
        board = service.generate_word_board(wordlist)
    except (FileNotFoundError, ValueError) as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(board.to_dict())
