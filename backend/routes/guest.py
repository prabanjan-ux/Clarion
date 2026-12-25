# backend/routes/guest.py
"""
guest.py

Unauthenticated free-trial flow: lets a visitor ask a limited number
of questions against one pre-seeded public demo repository before
being asked to register.

Attempt count lives in Flask's signed session cookie -- not a
database table -- so a guest can't inflate it by editing client-side
state; forging it would require the server's secret key.
"""
from flask import Blueprint, request, jsonify, session

from config import GUEST_QUESTION_LIMIT
from db import get_connection
from services.repository_qa_service import RepositoryQAService

guest_bp = Blueprint("guest", __name__)

qa_service = RepositoryQAService()


def _get_public_repository():
    """
    Returns the single seeded public demo repository row, or None if
    it hasn't been seeded yet.
    """
    conn = get_connection()

    row = conn.execute(
        "SELECT id, name FROM repositories WHERE is_public = TRUE LIMIT 1"
    ).fetchone()

    conn.close()
    return row


@guest_bp.route("/demo-repo", methods=["GET"])
def demo_repo():
    """
    GET /routes/guest/demo-repo

    Tells the caller which repository the guest flow is pointed at,
    and how many free questions they have left.
    """
    repo = _get_public_repository()

    if repo is None:
        return jsonify({
            "success": False,
            "error": "No public demo repository has been seeded yet.",
        }), 404

    attempts_used = session.get("guest_attempts", 0)

    return jsonify({
        "success": True,
        "repository_id": repo["id"],
        "repository_name": repo["name"],
        "attempts_used": attempts_used,
        "attempts_remaining": max(0, GUEST_QUESTION_LIMIT - attempts_used),
    }), 200


@guest_bp.route("/chat", methods=["POST"])
def guest_chat():
    """
    POST /routes/guest/chat
    Body: { "question": "..." }

    No auth required. Enforces GUEST_QUESTION_LIMIT questions per
    browser session against the fixed public demo repository. Guest
    conversations are NOT persisted -- there's no user_id to attach
    them to, and they're meant to be throwaway by design.
    """
    attempts_used = session.get("guest_attempts", 0)

    if attempts_used >= GUEST_QUESTION_LIMIT:
        return jsonify({
            "success": False,
            "error": "Free trial limit reached. Please register to continue.",
            "limit_reached": True,
        }), 403

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body is missing."}), 400

    question = data.get("question")

    if not question or not isinstance(question, str):
        return jsonify({
            "success": False,
            "error": "Field 'question' is required and must be a string.",
        }), 400

    repo = _get_public_repository()

    if repo is None:
        return jsonify({
            "success": False,
            "error": "No public demo repository has been seeded yet.",
        }), 404

    try:
        result = qa_service.ask(
            repository_id=repo["id"],
            question=question.strip(),
        )
    except FileNotFoundError as e:
        return jsonify({"success": False, "error": str(e)}), 404
    except Exception as e:
        return jsonify({"success": False, "error": f"An internal error occurred: {str(e)}"}), 500

    session["guest_attempts"] = attempts_used + 1

    result["attempts_used"] = session["guest_attempts"]
    result["attempts_remaining"] = max(0, GUEST_QUESTION_LIMIT - session["guest_attempts"])

    return jsonify(result), 200