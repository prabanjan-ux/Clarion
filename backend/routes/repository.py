# backend/routes/repository.py
import os

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from config import STORAGE_BASE_DIR
from models.chat_session import delete_sessions_for_repository
from models.repository import (
    delete_repository_record,
    get_repository_by_user_and_name,
    get_repository_by_id,
    mark_repository_indexed,
    list_repositories_for_user,
)
from services.github_service import clone_path, clone_repository, _rmtree
from services.repository_index_service import RepositoryIndexService

repository_bp = Blueprint("repository", __name__)

index_service = RepositoryIndexService()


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

    success, result, repository_id = clone_repository(github_url, user_id)

    if not success:
        return jsonify({"success": False, "error": result}), 500

    repository_name = result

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

    record = get_repository_by_user_and_name(user_id, repository_name)
    repository_path = clone_path(user_id, record["id"]) if record else None

    if not repository_path or not os.path.isdir(repository_path):
        return jsonify({
            "success": False,
            "error": f"Repository '{repository_name}' has not been cloned yet. "
                     f"Call /routes/repository/clone first.",
        }), 404

    repository_id = record["id"]

    try:
        index_service.index_repository(repository_path, repository_id)
    except Exception as e:
        return jsonify({"success": False, "error": f"Indexing failed: {str(e)}"}), 500

    mark_repository_indexed(repository_id)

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
    rows = list_repositories_for_user(user_id)

    return jsonify({
        "success": True,
        "repositories": [
            {
                "repository_id": row["id"],
                "name": row["name"],
                "source_url": row["source_url"],
                "indexed_at": row["indexed_at"],
                "status": "indexed" if row["indexed_at"] else "cloned, not yet indexed",
            }
            for row in rows
        ],
    }), 200


@repository_bp.route("/<int:repository_id>", methods=["DELETE"])
@jwt_required()
def delete_repository(repository_id: int):
    user_id = int(get_jwt_identity())
    repository = get_repository_by_id(repository_id)

    if repository is None:
        return jsonify({"success": False, "error": "Repository not found."}), 404
    if repository.get("is_public"):
        return jsonify({
            "success": False,
            "error": "The public demo repository cannot be deleted.",
        }), 403
    if repository["user_id"] != user_id:
        return jsonify({"success": False, "error": "Repository not found."}), 404

    try:
        clone_folder = clone_path(user_id, repository_id)
        index_folder = os.path.join(STORAGE_BASE_DIR, str(repository_id))
        for folder in (clone_folder, index_folder):
            if os.path.exists(folder):
                _rmtree(folder)

        delete_sessions_for_repository(repository_id)
        delete_repository_record(repository_id)
    except OSError as error:
        return jsonify({
            "success": False,
            "error": f"Failed to delete repository data: {error}",
        }), 500

    return jsonify({
        "success": True,
        "message": "Repository deleted successfully.",
    }), 200
