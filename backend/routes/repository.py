# backend/routes/repository.py
import os

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from config import CLONE_BASE_DIR
from db import get_connection
from services.github_service import clone_repository
from services.repository_index_service import RepositoryIndexService

repository_bp = Blueprint("repository", __name__)

index_service = RepositoryIndexService()


def _get_or_create_repository(user_id: int, name: str, source_url: str | None) -> int:
    """
    Upserts a row in `repositories` scoped to this user, returns its id.
    """
    conn = get_connection()

    row = conn.execute(
        "SELECT id FROM repositories WHERE user_id = %s AND name = %s",
        (user_id, name),
    ).fetchone()

    if row is not None:
        conn.close()
        return row["id"]

    row = conn.execute(
        """
        INSERT INTO repositories (user_id, name, source_url)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (user_id, name, source_url),
    ).fetchone()

    conn.commit()
    conn.close()

    return row["id"]


@repository_bp.route("/clone", methods=["POST"])
@jwt_required()
def clone():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body is missing."}), 400

    github_url = data.get("github_url")

    if not github_url:
        return jsonify({"success": False, "error": "GitHub URL is required."}), 400

    if not github_url.startswith("https://github.com/"):
        return jsonify({"success": False, "error": "Invalid GitHub URL."}), 400

    success, result = clone_repository(github_url)

    if not success:
        return jsonify({"success": False, "error": result}), 500

    repository_name = result
    repository_id = _get_or_create_repository(user_id, repository_name, github_url)

    return jsonify({
        "success": True,
        "repository": repository_name,
        "repository_id": repository_id,
        "message": "Repository cloned successfully.",
    }), 200


@repository_bp.route("/index", methods=["POST"])
@jwt_required()
def index():
    """
    POST /routes/repository/index
    Body: { "repository": "GitRepo" }
    """
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"success": False, "error": "Request body is missing."}), 400

    repository_name = data.get("repository")

    if not repository_name or not isinstance(repository_name, str):
        return jsonify({
            "success": False,
            "error": "Field 'repository' is required and must be a string.",
        }), 400

    repository_path = os.path.join(CLONE_BASE_DIR, repository_name)

    if not os.path.isdir(repository_path):
        return jsonify({
            "success": False,
            "error": f"Repository '{repository_name}' has not been cloned yet. "
                     f"Call /routes/repository/clone first.",
        }), 404

    repository_id = _get_or_create_repository(user_id, repository_name, None)

    try:
        index_service.index_repository(repository_path, repository_id)
    except Exception as e:
        return jsonify({"success": False, "error": f"Indexing failed: {str(e)}"}), 500

    conn = get_connection()
    conn.execute(
        "UPDATE repositories SET indexed_at = NOW() WHERE id = %s",
        (repository_id,),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "repository": repository_name,
        "repository_id": repository_id,
        "message": "Repository indexed successfully.",
    }), 200


@repository_bp.route("/list", methods=["GET"])
@jwt_required()
def list_repositories():
    """
    GET /routes/repository/list

    Returns every repository the logged-in user has cloned/indexed,
    newest first -- powers the "Your Repos" sidebar section.
    """
    user_id = int(get_jwt_identity())

    conn = get_connection()

    rows = conn.execute(
        """
        SELECT id, name, source_url, indexed_at
        FROM repositories
        WHERE user_id = %s
        ORDER BY id DESC
        """,
        (user_id,),
    ).fetchall()

    conn.close()

    return jsonify({
        "success": True,
        "repositories": [
            {
                "repository_id": row["id"],
                "name": row["name"],
                "source_url": row["source_url"],
                "indexed_at": row["indexed_at"].isoformat() if row["indexed_at"] else None,
                "status": "indexed" if row["indexed_at"] else "cloned, not yet indexed",
            }
            for row in rows
        ],
    }), 200