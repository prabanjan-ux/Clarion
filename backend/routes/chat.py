# backend/routes/chat.py
import json

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from db import get_connection
from models.chat_session import (
    get_session,
    list_sessions_for_user,
    list_conversations,
)
from services.repository_qa_service import RepositoryQAService

chat_bp = Blueprint("chat", __name__)

qa_service = RepositoryQAService()

# How many past turns to feed back into the prompt when a session is
# resumed. Capped to avoid unbounded prompt growth / Gemini token cost
# on long-running sessions.
HISTORY_TURN_LIMIT = 6


def _resolve_repository_id(user_id: int, repository_name: str) -> int | None:
    conn = get_connection()
    row = conn.execute(
        "SELECT id FROM repositories WHERE user_id = %s AND name = %s",
        (user_id, repository_name),
    ).fetchone()
    conn.close()
    return row["id"] if row else None


def _get_or_create_session(user_id: int, repository_id: int, session_id: int | None) -> int:
    conn = get_connection()

    if session_id is not None:
        row = conn.execute(
            """
            SELECT id FROM chat_sessions
            WHERE id = %s AND user_id = %s AND repository_id = %s
            """,
            (session_id, user_id, repository_id),
        ).fetchone()
        if row is not None:
            conn.close()
            return row["id"]

    row = conn.execute(
        """
        INSERT INTO chat_sessions (user_id, repository_id)
        VALUES (%s, %s)
        RETURNING id
        """,
        (user_id, repository_id),
    ).fetchone()
    conn.commit()
    conn.close()

    return row["id"]


def _save_conversation(session_id: int, question: str, answer: str, sources: list):
    conn = get_connection()
    conn.execute(
        """
        INSERT INTO conversations (session_id, question, answer, sources_json)
        VALUES (%s, %s, %s, %s)
        """,
        (session_id, question, answer, json.dumps(sources)),
    )
    conn.commit()
    conn.close()


@chat_bp.route("/chat", methods=["POST"])
@jwt_required()
def chat():
    """
    POST /routes/chat
    Body:
    {
        "repository": "flask",
        "question": "How does Flask start the server?",
        "session_id": 12   # optional -- omit to start a new conversation
    }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body must be valid JSON."}), 400

    repository = data.get("repository")
    question = data.get("question")
    session_id = data.get("session_id")

    if not repository or not isinstance(repository, str):
        return jsonify({
            "success": False,
            "error": "Field 'repository' is required and must be a string.",
        }), 400

    if not question or not isinstance(question, str):
        return jsonify({
            "success": False,
            "error": "Field 'question' is required and must be a string.",
        }), 400

    repository_id = _resolve_repository_id(user_id, repository.strip())

    if repository_id is None:
        return jsonify({
            "success": False,
            "error": f"Repository '{repository}' not found for this user.",
        }), 404

    try:
        # Resolve/create the session FIRST so its prior turns (if any)
        # can be fetched before generating the new answer.
        resolved_session_id = _get_or_create_session(user_id, repository_id, session_id)

        past_turns = list_conversations(resolved_session_id)

        history = [
            {"question": turn["question"], "answer": turn["answer"]}
            for turn in past_turns[-HISTORY_TURN_LIMIT:]
        ]

        result = qa_service.ask(
            repository_id=repository_id,
            question=question.strip(),
            history=history,
        )

        _save_conversation(
            resolved_session_id,
            question.strip(),
            result["answer"],
            result["sources"],
        )

        result["session_id"] = resolved_session_id

        return jsonify(result), 200

    except FileNotFoundError as e:
        return jsonify({"success": False, "error": str(e)}), 404

    except Exception as e:
        return jsonify({
            "success": False,
            "error": f"An internal error occurred: {str(e)}",
        }), 500


@chat_bp.route("/chat/sessions", methods=["GET"])
@jwt_required()
def sessions():
    """
    GET /routes/chat/sessions

    Returns every past conversation session for the logged-in user,
    newest first -- powers a "history" list in the UI, grouped by
    which repository each session belongs to.
    """
    user_id = int(get_jwt_identity())

    sessions_list = list_sessions_for_user(user_id)

    return jsonify({
        "success": True,
        "sessions": [
            {
                "session_id": row["session_id"],
                "title": row["title"],
                "created_at": row["created_at"].isoformat(),
                "repository_id": row["repository_id"],
                "repository_name": row["repository_name"],
            }
            for row in sessions_list
        ],
    }), 200


@chat_bp.route("/chat/sessions/<int:session_id>", methods=["GET"])
@jwt_required()
def session_history(session_id: int):
    """
    GET /routes/chat/sessions/<session_id>

    Returns every question/answer pair for one session, oldest first --
    what the user sees when they reopen a past conversation.
    """
    user_id = int(get_jwt_identity())

    # Ownership check -- prevents user A from reading user B's session
    # just by guessing a session_id.
    session_row = get_session(session_id, user_id)

    if session_row is None:
        return jsonify({
            "success": False,
            "error": "Session not found.",
        }), 404

    conversations = list_conversations(session_id)

    return jsonify({
        "success": True,
        "session_id": session_id,
        "messages": [
            {
                "question": row["question"],
                "answer": row["answer"],
                "sources": json.loads(row["sources_json"]) if row["sources_json"] else [],
                "created_at": row["created_at"].isoformat(),
            }
            for row in conversations
        ],
    }), 200