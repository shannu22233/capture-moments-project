"""CaptureMoments — Flask Application Entry Point."""

import logging
import os
from flask import Flask, jsonify, render_template, request

from config import Config
from backend.routes_api import api_bp
from backend.routes_pages import pages_bp
from database.seed import seed_database_if_empty


def create_app(test_config: dict = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    logging.basicConfig(level=logging.INFO)

    # Initialize SQLite schema & seed initial sample data if empty
    seed_database_if_empty(app.config["DATABASE_PATH"])

    @app.template_filter("inr")
    def format_inr(value) -> str:
        try:
            amount = int(round(float(value or 0)))
        except (TypeError, ValueError):
            amount = 0
        s = str(abs(amount))
        if len(s) > 3:
            last3 = s[-3:]
            rest = s[:-3]
            parts = []
            while len(rest) > 2:
                parts.insert(0, rest[-2:])
                rest = rest[:-2]
            if rest:
                parts.insert(0, rest)
            formatted = ",".join(parts) + "," + last3
        else:
            formatted = s
        return f"-₹{formatted}" if amount < 0 else f"₹{formatted}"

    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    @app.errorhandler(404)
    def not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return render_template("index.html", featured_photographers=[]), 404

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=True)
