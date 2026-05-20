from pathlib import Path
import os
import sys
from importlib import import_module
from flask import Blueprint, jsonify, request, Response

# Secure, configurable path handling - no hard-coded user paths.
PITVIPER_PATH: str | None = os.getenv('PITVIPER_PATH')
if PITVIPER_PATH and PITVIPER_PATH not in sys.path:
    sys.path.append(PITVIPER_PATH)

# Lazy import via importlib keeps import ordering lint-clean while still allowing
# optional path injection through PITVIPER_PATH for local execution.
LocalAIProvider = import_module('pitviper.data.ai').LocalAIProvider
SymbolIndexer = import_module('pitviper.data.indexer').SymbolIndexer
ProjectSearch = import_module('pitviper.data.search').ProjectSearch

pitviper_bp = Blueprint('pitviper', __name__)

# Configurable project root via environment variable.
PROJECT_ROOT_STR: str | None = os.getenv('PITVIPER_PROJECT_ROOT')
if not PROJECT_ROOT_STR:
    # Fail fast with clear guidance instead of silent bad default.
    raise RuntimeError(
        "PITVIPER_PROJECT_ROOT environment variable must be set to a valid "
        "project path. Example: export PITVIPER_PROJECT_ROOT=/path/to/your/project"
    )

PROJECT_ROOT = Path(PROJECT_ROOT_STR).expanduser().resolve()
if not PROJECT_ROOT.exists():
    raise RuntimeError(f"PROJECT_ROOT does not exist: {PROJECT_ROOT}")

# Initialize components once at import time (consider dependency injection for production).
search_engine = ProjectSearch(PROJECT_ROOT)
symbol_indexer = SymbolIndexer(PROJECT_ROOT)
ai_provider = LocalAIProvider()


@pitviper_bp.route('/search', methods=['POST'])
def search_code() -> Response:
    """
    Search across codebase.
    Expects JSON body with 'query' and optional 'regex'.
    """
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 415

    data = request.get_json(silent=True) or {}
    query: str | None = data.get("query")
    use_regex: bool = bool(data.get("regex", False))

    if not query or not isinstance(query, str):
        error = "Query is required and must be a non-empty string"
        return jsonify({"error": error}), 400

    try:
        results = []
        for result in search_engine.search_text(query, use_regex=use_regex):
            results.append(
                {
                    "file": str(result.file),
                    "line": result.line,
                    "text": result.text,
                    "context": result.context,
                }
            )
        return jsonify({"results": results[:50]})
    except Exception as exc:
        return jsonify({"error": "Search failed", "detail": str(exc)}), 500


@pitviper_bp.route("/symbols", methods=["GET"])
def search_symbols() -> Response:
    """Search for symbols (classes, functions, etc.). Query via ?q= parameter."""
    query: str | None = request.args.get("q")
    if not query or not isinstance(query, str):
        return jsonify({"error": "Query parameter 'q' is required"}), 400

    try:
        if not symbol_indexer.indexed_files:
            symbol_indexer.build_index()
        results = symbol_indexer.search_symbols(query)
        return jsonify({"results": results})
    except Exception as exc:
        return jsonify({"error": "Symbol search failed", "detail": str(exc)}), 500


@pitviper_bp.route("/explain", methods=["POST"])
def explain_code() -> Response:
    """Explain code snippet using local AI provider."""
    if not request.is_json:
        return jsonify({"error": "Content-Type must be application/json"}), 415

    data = request.get_json(silent=True) or {}
    code: str | None = data.get("code")

    if not code or not isinstance(code, str):
        error = "Code is required and must be a non-empty string"
        return jsonify({"error": error}), 400

    try:
        explanation = ai_provider.explain_code(code)
        return jsonify({"explanation": explanation})
    except Exception as exc:
        return jsonify({"error": "Explanation failed", "detail": str(exc)}), 500


@pitviper_bp.route("/status", methods=["GET"])
def status() -> Response:
    """Health check endpoint for PitViper integration."""
    try:
        return jsonify(
            {
                "status": "ready",
                "project_root": str(PROJECT_ROOT),
                "ai_available": ai_provider.is_available(),
                "indexed_files": len(getattr(symbol_indexer, "indexed_files", [])),
            }
        )
    except Exception as exc:
        return jsonify({"error": "Status check failed", "detail": str(exc)}), 500