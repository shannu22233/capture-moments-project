import os


class Config:
    """Application configuration structured for easy local & future AWS extension."""

    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SECRET_KEY = os.environ.get("CAPTUREMOMENTS_SECRET_KEY", "dev-capturemoments-local-secret-key-2026")
    DATABASE_PATH = os.environ.get("CAPTUREMOMENTS_DB_PATH", os.path.join(BASE_DIR, "capturemoments.db"))
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "svg"}
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload

    # Cookie & Session Security
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Future AWS Configuration Placeholders (unused locally)
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "sqlite")  # Future: "dynamodb"
    NOTIFICATION_BACKEND = os.environ.get("NOTIFICATION_BACKEND", "local")  # Future: "sns"
