from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_DIR = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env")


def _flag(name: str, default: str = "false") -> bool:
    return os.environ.get(name, default).strip().lower() in {"1", "true", "yes", "on"}


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        if _flag("COOKIE_SECURE", "false"):
            raise RuntimeError("DATABASE_URL must be a Postgres URL when COOKIE_SECURE is true. SQLite is for local development only.")
        return f"sqlite:///{(BACKEND_DIR / 'data' / 'blindspot.db').as_posix()}"
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://") :]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://") :]
    if _flag("COOKIE_SECURE", "false") and url.startswith("sqlite"):
        raise RuntimeError("SQLite is for local development only. Set DATABASE_URL to Postgres when COOKIE_SECURE is true.")
    return url


class Settings:
    jwt_secret: str = os.environ.get("JWT_SECRET", "dev-only-change-me")
    cookie_secure: bool = _flag("COOKIE_SECURE", "false")
    google_client_id: str = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
    database_url: str = _database_url()
    upload_dir: Path = Path(os.environ.get("UPLOAD_DIR", BACKEND_DIR / "data" / "uploads"))
    ground_truth: Path = Path(os.environ.get("GROUND_TRUTH", REPO_DIR / "data" / "ground_truth.jsonl"))
    tasks_json: Path = REPO_DIR / "web" / "public" / "data" / "tasks.json"
    screens_dir: Path = REPO_DIR / "web" / "public" / "screens"
    access_minutes: int = 15
    refresh_days: int = 7
    image_days: int = 30


settings = Settings()
