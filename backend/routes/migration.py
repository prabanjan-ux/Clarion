"""Package version migration reports, built in the background."""
import logging
import os

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from pydantic import ValidationError

from models.repository import get_repository_by_id
from services.github_service import clone_path
from services.migration import jobs
from services.migration.errors import MigrationError
from services.migration.package_diff import validate_request
from services.migration.report_builder import build_report
from services.migration.schemas import QueuedResponse, ReportRequest, ReportResponse

migration_bp = Blueprint("migration", __name__)
log = logging.getLogger(__name__)


def _error(message: str, status: int):
    return jsonify({"success": False, "error": message}), status


@migration_bp.route("/reports", methods=["POST"])
@jwt_required()
def create_report():
    try:
        body = ReportRequest.model_validate(request.get_json(silent=True))
    except ValidationError as error:
        fields = sorted({str(e["loc"][0]) for e in error.errors() if e["loc"]})
        return _error("Invalid or missing fields: " + (", ".join(fields) or "JSON body"), 400)
    user_id = int(get_jwt_identity())
    repository = get_repository_by_id(body.repository_id)
    if not repository or repository["user_id"] != user_id:
        return _error("Repository not found.", 404)
    path = clone_path(user_id, repository["id"])
    if not os.path.isdir(path) or os.path.islink(path):
        return _error("Repository files are unavailable. Clone it again.", 404)
    try:
        package, current, target = validate_request(
            body.package, body.current_version, body.target_version)
        meta = {"package": package, "current_version": current, "target_version": target}
        report_id = jobs.submit(user_id, meta, lambda progress: build_report(
            path, package, current, target, progress=progress))
    except MigrationError as error:
        return _error(str(error), error.status)
    except Exception:
        log.exception("Could not queue a migration report")
        return _error("Could not reach the package index. Try again.", 502)
    return jsonify(QueuedResponse(report_id=report_id).model_dump()), 202


@migration_bp.route("/reports/<report_id>", methods=["GET"])
@jwt_required()
def get_report(report_id):
    state = jobs.load(report_id, int(get_jwt_identity()))
    if state is None:
        return _error("Report not found.", 404)
    state.pop("user_id", None)
    return jsonify(ReportResponse.model_validate(state).model_dump()), 200
