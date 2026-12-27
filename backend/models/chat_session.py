# backend/models/chat_session.py
"""
chat_session.py

Local JSON-backed chat session and conversation history store.
"""
import json
import os
import threading
from datetime import datetime, timezone

from config import STORAGE_BASE_DIR
from models.repository import get_repository_by_id

_LOCK = threading.Lock()


def _sessions_path() -> str:
    return os.path.join(STORAGE_BASE_DIR, "sessions.json")


def _conversations_path(session_id: int) -> str:
    return os.path.join(STORAGE_BASE_DIR, "conversations", f"{session_id}.json")


def _load_sessions_unlocked() -> dict:
    path = _sessions_path()
    if not os.path.exists(path):
        return {"next_id": 1, "sessions": []}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json_atomic(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    os.replace(tmp_path, path)


def create_session(user_id: int, repository_id: int, title: str | None = None) -> int:
    if title is not None:
        title = title.strip()
        if len(title) > 60:
            title = f"{title[:57].rstrip()}..."
        title = title or None

    with _LOCK:
        data = _load_sessions_unlocked()
        session_id = data["next_id"]
        data["next_id"] = session_id + 1
        data["sessions"].append({
            "id": session_id,
            "user_id": user_id,
            "repository_id": repository_id,
            "title": title,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        _write_json_atomic(_sessions_path(), data)
        return session_id


def get_session(session_id: int, user_id: int) -> dict | None:
    """
    Returns the session row only if it belongs to this user --
    prevents one user from reading another user's conversation
    by guessing a session_id.
    """
    with _LOCK:
        data = _load_sessions_unlocked()
        for sess in data["sessions"]:
            if sess["id"] == session_id and sess["user_id"] == user_id:
                return dict(sess)
        return None


def list_sessions_for_user(user_id: int) -> list[dict]:
    """
    Returns every session for this user, newest first, joined with
    the repository name -- this is what populates the history list.
    """
    with _LOCK:
        data = _load_sessions_unlocked()
        user_sessions = [
            dict(s) for s in data["sessions"] if s["user_id"] == user_id
        ]

    user_sessions.sort(key=lambda s: s["created_at"], reverse=True)

    result = []
    for sess in user_sessions:
        repo = get_repository_by_id(sess["repository_id"])
        title = sess["title"]
        if title is None:
            conversations = list_conversations(sess["id"])
            title = conversations[0].get("question") if conversations else None
        result.append({
            "session_id": sess["id"],
            "title": title or "New chat",
            "created_at": sess["created_at"],
            "repository_id": sess["repository_id"],
            "repository_name": repo["name"] if repo else "Unknown",
        })
    return result


def list_conversations(session_id: int) -> list[dict]:
    """
    Returns every question/answer pair for a session, oldest first --
    what the user sees when they reopen a past conversation.
    """
    with _LOCK:
        path = _conversations_path(session_id)
        if not os.path.exists(path):
            return []
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)


def delete_sessions_for_repository(repository_id: int) -> None:
    with _LOCK:
        data = _load_sessions_unlocked()
        deleted_sessions = [
            session for session in data["sessions"]
            if session["repository_id"] == repository_id
        ]
        if not deleted_sessions:
            return

        for session in deleted_sessions:
            path = _conversations_path(session["id"])
            if os.path.exists(path):
                os.remove(path)

        data["sessions"] = [
            session for session in data["sessions"]
            if session["repository_id"] != repository_id
        ]
        _write_json_atomic(_sessions_path(), data)


def save_conversation(
    session_id: int,
    question: str,
    answer: str,
    sources: list,
) -> None:
    with _LOCK:
        path = _conversations_path(session_id)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                turns = json.load(f)
        else:
            turns = []

        turns.append({
            "question": question,
            "answer": answer,
            "sources_json": json.dumps(sources),
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
        _write_json_atomic(path, turns)
