"""
Збирає всі змінні оточення в одному місці (один виклик load_dotenv()),
формує рядок підключення до PostgreSQL і зберігає шлях до старого flsite.db у корені проєкту:
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.pool import NullPool

# Корінь проєкту (на рівень вище папки app/)
BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


class Config:
    """Базова конфігурація додатка Flask."""

    DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
    SECRET_KEY = os.getenv("APP_SECRET_KEY", "dev-secret-key-change-me")

    # Стара база SQLite (лежить у корені проєкту поруч із run.py)
    DATABASE = str(BASE_DIR / "flsite.db")

    # PostgreSQL (Supabase) для SQLAlchemy та Flask-Migrate
    DB_USER = os.getenv("user")
    DB_PASSWORD = os.getenv("password")
    DB_HOST = os.getenv("host")
    DB_PORT = os.getenv("port", "5432")
    DB_NAME = os.getenv("dbname")

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?sslmode=require"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "poolclass": NullPool,
        "pool_pre_ping": True,
    }

    # Supabase Storage
    SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
    SUPABASE_KEY = os.getenv("SUPABASE_SECRET_KEY", "abc")
    SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "product_photos")

    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
