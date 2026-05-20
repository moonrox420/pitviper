from flask import Flask

from pitviper_bp import pitviper_bp

"""
app.py - Minimal Flask application to serve the PitViper blueprint

Usage:
1. Make sure pitviper_bp.py is in the same directory.
2. Set the two environment variables first:
   PITVIPER_PATH          → path to your pitviper clone
   PITVIPER_PROJECT_ROOT  → path to the project you want to analyze
3. Run: python app.py
4. Test: curl http://127.0.0.1:5000/api/status
"""


app = Flask(__name__)

# Register the corrected PitViper blueprint
app.register_blueprint(pitviper_bp, url_prefix="/api")


@app.route("/")

def index():
    return {
        "message": "PitViper Flask API is running",
        "endpoints": [
            "POST /api/search",
            "GET  /api/symbols?q=query",
            "POST /api/explain",
            "GET  /api/status",
        ],
    }


if __name__ == "__main__":
    # For development only. Use gunicorn/uwsgi in production.
    app.run(host="127.0.0.1", port=5000, debug=True)
