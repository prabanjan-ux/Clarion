# backend/models/user.py
"""
user.py

User creation and lookup, with bcrypt password hashing.
"""
import bcrypt

from db import get_connection


def create_user(username: str, password: str) -> int:
    password_hash = bcrypt.hashpw(
        password.encode("utf-8"), bcrypt.gensalt()
    ).decode("utf-8")

    conn = get_connection()

    row = conn.execute(
        """
        INSERT INTO users (username, password_hash)
        VALUES (%s, %s)
        RETURNING id
        """,
        (username, password_hash),
    ).fetchone()

    conn.commit()
    conn.close()

    return row["id"]


def get_user_by_username(username: str):
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM users WHERE username = %s", (username,)
    ).fetchone()

    conn.close()
    return row


def get_user_by_id(user_id: int):
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM users WHERE id = %s", (user_id,)
    ).fetchone()

    conn.close()
    return row


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(
        password.encode("utf-8"), password_hash.encode("utf-8")
    )