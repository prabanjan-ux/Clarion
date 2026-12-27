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

# --- Local MySQL + Auth ---

MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
MYSQL_USER = os.environ.get("MYSQL_USER", "root")
MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "clarion")

if not MYSQL_DATABASE:
    raise RuntimeError(
        "MYSQL_DATABASE is not set. Add it to your .env file."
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

# --- Migration reports ---

GEMINI_MIGRATION_MODEL = os.environ.get("GEMINI_MIGRATION_MODEL", "gemini-3.5-flash-lite")

GEMINI_MAX_CALLS = int(os.environ.get("GEMINI_MAX_CALLS", "8"))

MIGRATION_MAX_JOBS_PER_USER = int(os.environ.get("MIGRATION_MAX_JOBS_PER_USER", "2"))
