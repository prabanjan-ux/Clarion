import os
import re

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from config import CLONE_BASE_DIR
from models.repository import get_repository_by_id, get_repository_by_user_and_name
from services.migration.report_builder import build_report

migration_bp = Blueprint("migration", __name__)

FIELDS = ("repository", "package", "current_version", "target_version")
PACKAGE_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,98}[A-Za-z0-9])?")
SAFE_VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+!-]{0,99}")


def _repository_record(value, user_id: int) -> dict | None:
    if isinstance(value, int) and not isinstance(value, bool):
        repository = get_repository_by_id(value)
        return repository if repository and repository["user_id"] == user_id else None
    if not isinstance(value, str):
        return None
    if value.isdecimal():
        repository = get_repository_by_id(int(value))
        if repository:
            return repository if repository["user_id"] == user_id else None
    return get_repository_by_user_and_name(user_id, value)


def _validated_versions(current: str, target: str) -> tuple[str, str]:
    if not SAFE_VERSION.fullmatch(current) or not SAFE_VERSION.fullmatch(target):
        raise ValueError("Enter valid current and target package versions.")
    try:
        current_version = Version(current)
        target_version = Version(target)
    except InvalidVersion as error:
        raise ValueError("Enter valid PEP 440 package versions.") from error
    if target_version <= current_version:
        raise ValueError("Target version must be newer than the current version.")
    return str(current_version), str(target_version)


@migration_bp.route("/report", methods=["POST"])
@jwt_required()
def report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "JSON body is required."}), 400
    repository_value = data.get("repository")
    package_value = data.get("package")
    current_value = data.get("current_version")
    target_value = data.get("target_version")
    if not (
        isinstance(repository_value, (str, int))
        and not isinstance(repository_value, bool)
        and isinstance(package_value, str)
        and PACKAGE_NAME.fullmatch(package_value)
        and isinstance(current_value, str)
        and isinstance(target_value, str)
    ):
        return jsonify({"success": False, "error": f"Required fields: {', '.join(FIELDS)}."}), 400

    user_id = int(get_jwt_identity())
    repository = _repository_record(repository_value, user_id)
    if not repository or not re.fullmatch(r"[A-Za-z0-9_-]+", repository["name"]):
        return jsonify({"success": False, "error": "Repository not found. Clone it first."}), 404

    try:
        current, target = _validated_versions(current_value, target_value)
    except ValueError as error:
        return jsonify({"success": False, "error": str(error)}), 400

    package = canonicalize_name(package_value)
    base_path = os.path.realpath(CLONE_BASE_DIR)
    path = os.path.realpath(os.path.join(base_path, repository["name"]))
    if (
        os.path.islink(os.path.join(base_path, repository["name"]))
        or os.path.commonpath((base_path, path)) != base_path
        or not os.path.isdir(path)
    ):
        return jsonify({"success": False, "error": "Repository files are unavailable. Clone it first."}), 404

    try:
        report_data = build_report(path, package, current, target)
        return jsonify({
            "success": True,
            "repository": repository["name"],
            "repository_id": repository["id"],
            **report_data,
        }), 200
    except ValueError as error:
        return jsonify({"success": False, "error": str(error)}), 400
    except Exception:
        current_app.logger.exception("Migration report failed")
        return jsonify({"success": False, "error": "Could not build the report. Check the package and versions."}), 502
