# backend/models/chat_session.py
"""
chat_session.py

Chat session creation and history lookup -- powers the
"click on a repo in history, read the old conversation" flow.
"""
from db import get_connection


def create_session(user_id: int, repository_id: int, title: str | None = None) -> int:
    conn = get_connection()

    row = conn.execute(
        """
        INSERT INTO chat_sessions (user_id, repository_id, title)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (user_id, repository_id, title),
    ).fetchone()

    conn.commit()
    conn.close()

    return row["id"]


def get_session(session_id: int, user_id: int):
    """
    Returns the session row only if it belongs to this user --
    prevents one user from reading another user's conversation
    by guessing a session_id.
    """
    conn = get_connection()

    row = conn.execute(
        "SELECT * FROM chat_sessions WHERE id = %s AND user_id = %s",
        (session_id, user_id),
    ).fetchone()

    conn.close()
    return row


def list_sessions_for_user(user_id: int):
    """
    Returns every session for this user, newest first, joined with
    the repository name -- this is what populates the history list.
    """
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT
            cs.id AS session_id,
            cs.title,
            cs.created_at,
            r.id AS repository_id,
            r.name AS repository_name
        FROM chat_sessions cs
        JOIN repositories r ON r.id = cs.repository_id
        WHERE cs.user_id = %s
        ORDER BY cs.created_at DESC
        """,
        (user_id,),
    ).fetchall()

    conn.close()
    return rows


def list_conversations(session_id: int):
    """
    Returns every question/answer pair for a session, oldest first --
    what the user sees when they reopen a past conversation.
    """
    conn = get_connection()

    rows = conn.execute(
        """
        SELECT question, answer, sources_json, created_at
        FROM conversations
        WHERE session_id = %s
        ORDER BY created_at ASC
        """,
        (session_id,),
    ).fetchall()

    conn.close()
    return rows