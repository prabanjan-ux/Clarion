import os
import re

from flask import Blueprint, current_app, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from config import CLONE_BASE_DIR
from models.repository import get_repository_by_user_and_name
from services.migration.report_builder import build_report

migration_bp = Blueprint("migration", __name__)

FIELDS = ("repository", "package", "current_version", "target_version")
SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+!-]{0,99}")


@migration_bp.route("/report", methods=["POST"])
@jwt_required()
def report():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"success": False, "error": "JSON body is required."}), 400
    values = [data.get(field) for field in FIELDS]
    if not all(isinstance(value, str) and SAFE.fullmatch(value) for value in values):
        return jsonify({"success": False, "error": f"Required fields: {', '.join(FIELDS)}."}), 400

    repository, package, current, target = values
    path = os.path.join(CLONE_BASE_DIR, repository)
    if not get_repository_by_user_and_name(int(get_jwt_identity()), repository) or not os.path.isdir(path):
        return jsonify({"success": False, "error": "Repository not found. Clone it first."}), 404

    try:
        return jsonify({"success": True, **build_report(path, package, current, target)}), 200
    except ValueError as error:
        return jsonify({"success": False, "error": str(error)}), 400
    except Exception:
        current_app.logger.exception("Migration report failed")
        return jsonify({"success": False, "error": "Could not build the report. Check the package and versions."}), 502
