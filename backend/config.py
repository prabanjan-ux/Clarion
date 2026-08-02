# backend/config.py
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parent / ".env")

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError(
        "GEMINI_API_KEY is not set. Add it to a .env file in the project "
        "root or export it as an environment variable."
    )

STORAGE_BASE_DIR = os.environ.get("STORAGE_BASE_DIR", "storage/repositories")

CLONE_BASE_DIR = os.environ.get("CLONE_BASE_DIR", "storage/clones")

# --- New: Postgres + Auth ---

DATABASE_URL = os.environ.get("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError(
        "DATABASE_URL is not set. Add your Neon connection string to .env."
    )

JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY")

if not JWT_SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY is not set. Add it to your .env file."
    )

JWT_ACCESS_TOKEN_EXPIRES_DAYS = int(
    os.environ.get("JWT_ACCESS_TOKEN_EXPIRES_DAYS", "7")
)

GUEST_QUESTION_LIMIT = int(os.environ.get("GUEST_QUESTION_LIMIT", "5"))